"""Versión IMPERATIVA del carrito por evento o estado.

Implementa `armar_carrito(ctx) -> ResultadoCarrito` según las reglas de
docs/especificacion_disparador.md. Los comentarios citan la sección o el paso de
la especificación que implementa cada bloque.

Decisiones vigentes (sección 8 de la especificación) y dónde se aplican:

  A  empate de fecha: gana la última del historial  -> indexar_ultimas_compras (`>=`)
  B  catálogo sin SKU duplicados; precondición, NO se valida
  C  compra futura: se ignora                        -> indexar_ultimas_compras
  D  porcentajes sobre la suma, una sola división    -> paso 5
  E  `sort` en el lugar con una clave                -> paso 4
  F  cantidades y precios positivos; precondición, NO se valida
  G  la condición decide la promoción, no el monto   -> paso 5 (se nombra aunque sea 0)
  H  el evento se compara literal con las etiquetas  -> pasos 1 y 3
  I  topes enteros >= 0, comparación `>=`            -> paso 4 (con 0 no entra nada)
  J  disparo y selección son independientes          -> paso 4.3 (NO_DISPARADO si no hay líneas)
  K  se permite recorrer todo aunque el carrito esté lleno; esta versión NO lo hace:
     corta con `break` al llegar a `max_items` (el resultado es el mismo)

Reglas del paradigma que esta versión respeta, porque son las que se defienden
en el informe:

  SÍ   estado mutable, asignación, bucles y condicionales explícitos,
       procedimientos simples.
  NO   clases propias, map/filter/reduce, comprehensions, expresiones
       generadoras ni lambdas.

Cómo está organizado el archivo:

  - Constantes de la sección 2, a nivel de módulo.
  - Cinco procedimientos auxiliares. Ninguno modifica sus parámetros: solo
    leen, y a lo sumo construyen y devuelven una estructura local.
  - `armar_carrito`, donde vive el estado mutable. Los seis pasos van uno tras
    otro sobre acumuladores que se van modificando (`puntaje`, `lineas`,
    `subtotal`, `descuento`, ...). Esa es la forma que el análisis comparativo
    contrasta con las otras dos versiones.

El único punto donde se pasa una función como argumento es
`puntuados.sort(key=clave_orden)`. Es una decisión explícita (decisión E):
`sort` ordena la lista en el lugar, no crea otra.

Qué es mutable y qué no:

  - Las ENTRADAS no se modifican. `Contexto`, `Cliente`, `Producto` y `Compra`
    son dataclasses congeladas y este archivo nunca les asigna nada.
  - El índice `ultimas` (sku -> Compra) es un dict que se llena UNA vez, en una
    sola pasada por el historial; después solo se consulta. Lo mismo vale para
    `categoria_de` y `categorias_historial`.
  - Las listas `candidatos` y `puntuados` se construyen con `append`;
    `puntuados` además se ordena en el lugar. Cada ficha (dict) no cambia
    después de creada.
  - El carrito en construcción (`lineas`, `subtotal`, `lineas_por_categoria`,
    los cuatro acumuladores del paso 5, `descuento`, `promociones`) se modifica
    vuelta a vuelta. Todo es local a `armar_carrito` y sale como tuplas dentro
    de un `ResultadoCarrito` inmutable.

Limitaciones conocidas:

  - `armar_carrito` tiene unas 273 líneas y 32 variables locales (contando el
    parámetro `ctx`, según `co_varnames`).
  - Ningún paso se prueba por separado: son bloques dentro de una sola
    función, y las pruebas solo ven el resultado final.
  - `NO_DISPARADO` sale de dos lugares (no disparó / disparó pero nada pasó las
    restricciones) y no distingue cuál fue.
  - Las precondiciones B, F e I no se validan. Con datos inválidos el resultado
    es absurdo sin aviso (SKU repetido da dos líneas iguales, precio 0 da una
    línea gratis, cantidad 0 da una línea de 0 unidades) o lanza `TypeError`
    (stock None). Las asegura la capa de integración, `comun/tienda_api.py`.
  - `dias` se calcula dos veces por producto (pasos 1 y 3), a cambio de que
    cada paso se lea por sí solo.

Pruebas, desde la carpeta fase2:

    pytest -k imperativa -v
    pytest tests/test_propiedades_imperativa.py -v

Prompts de esta versión: prompts/imperativo.md
"""

from __future__ import annotations

from ..comun.modelos import (
    NO_DISPARADO,
    Contexto,
    LineaCarrito,
    ResultadoAjuste,
    ResultadoCarrito,
    Sugerencia,
)


# --------------------------------------------------------------------------
# Constantes (especificación, sección 2)
# --------------------------------------------------------------------------
# Van a nivel de módulo y con los mismos nombres de la especificación para que
# cualquier número del código se pueda rastrear hasta la tabla de la sección 2.

CICLO_DIAS = 30          # días desde la última compra para considerar "vencido"
PROXIMO_DIAS = 24        # desde aquí y antes del ciclo, "próximo a vencer"
RECENCIA_DIAS = 14       # una compra más reciente que esto penaliza
STOCK_BAJO = 6           # con este stock o menos, "últimas unidades"
UMBRAL_ENVIO = 25000     # monto desde el cual se bonifica el envío
DESCUENTO_ENVIO = 3990   # valor del envío bonificado
PCT_PACK = 5             # porcentaje del pack de reposición
PCT_EVENTO = 10          # porcentaje del descuento por evento

# Estas dos no están en la sección 2: son textos fijos de las secciones 3 y 6.
# Se nombran para no repetir el literal en varios lugares del archivo.
ETIQUETA_RECURRENTE = "recurrente"
SEPARADOR_MOTIVO = " · "

# Los tres valores que puede devolver `estado_de_reposicion`. Se nombran para
# que los pasos 1 y 3 comparen contra una constante y no contra un texto suelto
# que se podría escribir mal en uno de los dos lugares.
ESTADO_VENCIDO = "vencido"
ESTADO_PROXIMO = "proximo"
ESTADO_NINGUNO = "ninguno"


# --------------------------------------------------------------------------
# Procedimientos auxiliares
# --------------------------------------------------------------------------
# Son funciones simples, sin clases, y ninguna modifica sus parámetros. Se
# extrae lo que usan dos pasos (`dias_desde_ultima_compra` y
# `estado_de_reposicion`), lo que `sort` necesita como función (`clave_orden`)
# y dos tareas con reglas propias que alargarían el cuerpo principal
# (`indexar_ultimas_compras` y `construir_motivo`). El resto queda en línea
# dentro de `armar_carrito` para que los seis pasos se lean uno tras otro.

def indexar_ultimas_compras(historial, fecha):
    """Devuelve un dict sku -> Compra con la última compra VÁLIDA de cada SKU.

    Implementa dos definiciones de la sección 3:
      - Compra válida: fecha menor o igual a `fecha`. Las posteriores son datos
        inválidos y se ignoran por completo (decisión C).
      - Última compra: la de fecha más reciente; si hay empate de fecha, gana la
        que aparece más tarde en el historial (decisión A).

    No modifica `historial`; crea y devuelve un dict nuevo.
    """
    ultimas = {}
    for compra in historial:
        # Decisión C: una compra futura no existe para el componente. Al
        # descartarla aquí, ningún otro paso tiene que volver a preguntarlo.
        if compra.fecha > fecha:
            continue

        if compra.sku not in ultimas:
            # Primera compra válida que vemos de este SKU.
            ultimas[compra.sku] = compra
        elif compra.fecha >= ultimas[compra.sku].fecha:
            # Decisión A: el `>=` (y no `>`) hace que, con la misma fecha, la
            # compra que viene después en el historial reemplace a la anterior.
            ultimas[compra.sku] = compra

    return ultimas


def dias_desde_ultima_compra(sku, ultimas, fecha):
    """Devuelve `dias(sku)` de la sección 3, o None si el SKU nunca se compró.

    Se usa en el paso 1 y en el paso 3. Es una sola función para que ambos
    pasos no puedan discrepar sobre cuántos días pasaron. Solo lee.
    """
    if sku not in ultimas:
        return None
    # Nunca es negativo: `ultimas` solo contiene compras con fecha <= `fecha`.
    return (fecha - ultimas[sku].fecha).days


def estado_de_reposicion(producto, dias):
    """Clasifica un producto según la sección 3: devuelve ESTADO_VENCIDO,
    ESTADO_PROXIMO o ESTADO_NINGUNO.

    Es el único lugar del archivo donde están escritas las condiciones de
    "vencido" y "próximo". La usan el paso 1 (disparador) y el paso 3
    (puntuación), de modo que no pueden discrepar: si cambia un umbral, cambia
    para los dos. `dias` es el valor que devuelve `dias_desde_ultima_compra`
    (None si el SKU nunca se compró). Solo lee sus parámetros.
    """
    # Solo un producto recurrente puede estar vencido o próximo.
    if ETIQUETA_RECURRENTE not in producto.etiquetas:
        return ESTADO_NINGUNO
    # Sin una compra válida no hay días que contar.
    if dias is None:
        return ESTADO_NINGUNO
    # Vencido: desde CICLO_DIAS en adelante. Se pregunta primero, así el
    # siguiente `if` ya sabe que dias < CICLO_DIAS y solo mira el piso.
    if dias >= CICLO_DIAS:
        return ESTADO_VENCIDO
    # Próximo: PROXIMO_DIAS <= dias < CICLO_DIAS.
    if dias >= PROXIMO_DIAS:
        return ESTADO_PROXIMO
    return ESTADO_NINGUNO


def clave_orden(ficha):
    """Clave del ordenamiento del paso 4: puntaje descendente, precio
    ascendente, SKU ascendente.

    El puntaje va negado porque `sort` ordena de menor a mayor: así el puntaje
    más alto queda primero sin invertir el orden del precio ni del SKU.
    """
    producto = ficha["producto"]
    return (-ficha["puntaje"], producto.precio, producto.sku)


def construir_motivo(ficha, evento):
    """Arma el texto del paso 6 para una ficha ya puntuada.

    Los `if` van en el mismo orden que la tabla del paso 6 y los textos son los
    exactos de la especificación: el test compara los motivos carácter por
    carácter. Solo lee la ficha. La llama el paso 4 al agregar cada línea.
    """
    producto = ficha["producto"]
    partes = []

    if ficha["vencido"]:
        partes.append("reposición: última compra hace " + str(ficha["dias"]) + " días")
    if ficha["proximo"]:
        partes.append("reposición próxima: última compra hace " + str(ficha["dias"]) + " días")
    if ficha["de_evento"]:
        partes.append("evento: " + evento)
    if ficha["afin"]:
        partes.append("afín a tu historial: " + producto.categoria)
    if ficha["stock_bajo"]:
        partes.append("últimas unidades: quedan " + str(producto.stock))

    # La recencia no tiene texto en la tabla del paso 6, así que no aparece.
    return SEPARADOR_MOTIVO.join(partes)


# --------------------------------------------------------------------------
# Punto de entrada
# --------------------------------------------------------------------------

def armar_carrito(ctx: Contexto) -> ResultadoCarrito:
    """Punto de entrada. Misma firma en los tres paradigmas.

    Un bloque de código por paso, en este orden:

      Preparación       índices del historial y del catálogo (sección 3).
      1. Disparador     bucle con bandera sobre el catálogo; si no dispara,
                        `return NO_DISPARADO`.
      2. Candidatos     bucle sobre ctx.catalogo que conserva los de stock > 0.
      3. Puntuación     bucle que acumula puntos en una variable y deja una
                        ficha por cada candidato que sobrevive.
      4. Restricciones  `sort` en el lugar y bucle con `break` (tope de ítems)
                        y `continue` (categoría llena o presupuesto), sobre
                        un carrito y acumuladores mutables.
      5. Promociones    tres `if` secuenciales sobre el descuento acumulado.
      6. Explicación    el motivo se arma dentro del paso 4, al agregar cada
                        línea; al final se construye el ResultadoCarrito.
    """

    # ----------------------------------------------------------------------
    # Preparación (sección 3)
    # ----------------------------------------------------------------------
    # No es un paso nuevo: son las definiciones previas calculadas una sola
    # vez, para que los pasos siguientes consulten en lugar de recalcular.

    # Última compra válida de cada SKU (decisiones A y C resueltas adentro).
    ultimas = indexar_ultimas_compras(ctx.cliente.historial, ctx.fecha)

    # Índice sku -> categoría de TODO el catálogo, con o sin stock: la sección
    # 3 dice que un producto agotado igual aporta su categoría al historial.
    # Es seguro indexar por SKU porque el catálogo no tiene duplicados
    # (precondición, decisión B).
    categoria_de = {}
    for producto in ctx.catalogo:
        categoria_de[producto.sku] = producto.categoria

    # Categorías del historial. Se recorre `ultimas` y no el historial crudo
    # porque `ultimas` ya dejó fuera las compras inválidas: así una compra
    # futura tampoco aporta su categoría (decisión C). Un SKU comprado que ya
    # no existe en el catálogo no aporta nada.
    categorias_historial = set()
    for sku in ultimas:
        if sku in categoria_de:
            categorias_historial.add(categoria_de[sku])

    # ----------------------------------------------------------------------
    # Paso 1 — Disparador
    # ----------------------------------------------------------------------
    # Bandera que parte en falso y se enciende con la primera condición que se
    # cumpla. Basta una, así que se corta el recorrido con `break`.
    dispara = False
    for producto in ctx.catalogo:
        # Ambas vías exigen un producto disponible.
        if producto.stock <= 0:
            continue

        # Vía estado: disponible y vencido. Un producto "próximo" no dispara
        # por sí solo, por eso solo se compara contra ESTADO_VENCIDO.
        dias = dias_desde_ultima_compra(producto.sku, ultimas, ctx.fecha)
        if estado_de_reposicion(producto, dias) == ESTADO_VENCIDO:
            dispara = True
            break

        # Vía evento: se compara con `is not None` y no por veracidad, porque
        # la regla dice "no es None".
        if ctx.evento is not None and ctx.evento in producto.etiquetas:
            dispara = True
            break

    if not dispara:
        return NO_DISPARADO

    # ----------------------------------------------------------------------
    # Paso 2 — Candidatos
    # ----------------------------------------------------------------------
    # Los productos disponibles. Se usa `stock > 0`, que es la definición de la
    # sección 3, y no `stock != 0`: un stock negativo tampoco es disponible.
    candidatos = []
    for producto in ctx.catalogo:
        if producto.stock > 0:
            candidatos.append(producto)

    # ----------------------------------------------------------------------
    # Paso 3 — Puntuación
    # ----------------------------------------------------------------------
    # Por cada candidato se acumula el puntaje en una variable que se reinicia
    # en cada vuelta. Los que sobreviven quedan en `puntuados` como una ficha:
    # un dict simple con el producto, su puntaje y las banderas ya calculadas.
    # Guardar las banderas evita volver a evaluar "vencido", "de evento", etc.
    # en los pasos 4, 5 y 6, donde un recálculo distinto rompería la
    # equivalencia.
    puntuados = []
    for producto in candidatos:
        puntaje = 0
        dias = dias_desde_ultima_compra(producto.sku, ultimas, ctx.fecha)

        # Banderas de la sección 3. Vencido y próximo salen de la misma
        # clasificación que usa el paso 1; son excluyentes porque el auxiliar
        # devuelve un solo estado.
        estado = estado_de_reposicion(producto, dias)
        vencido = estado == ESTADO_VENCIDO
        proximo = estado == ESTADO_PROXIMO
        de_evento = ctx.evento is not None and ctx.evento in producto.etiquetas
        afin = producto.categoria in categorias_historial
        stock_bajo = producto.stock <= STOCK_BAJO

        # Puntaje base: cuatro `if` independientes (no `elif`), porque se suman
        # todos los criterios que apliquen.
        if vencido:
            puntaje = puntaje + 40
        if proximo:
            puntaje = puntaje + 20
        if de_evento:
            puntaje = puntaje + 25
        if afin:
            puntaje = puntaje + 15

        # Sin puntaje base el producto no tiene ninguna razón para estar en el
        # carrito. Se descarta ANTES de los modificadores: el stock bajo no es
        # una razón propia y no puede rescatarlo.
        if puntaje == 0:
            continue

        # Modificadores, solo para los que tienen puntaje base mayor que 0.
        if stock_bajo:
            puntaje = puntaje + 10
        # Recencia: aplica a cualquier producto comprado, no solo a los
        # recurrentes. Si nunca se compró (dias es None) no penaliza.
        if dias is not None and dias < RECENCIA_DIAS:
            puntaje = puntaje - 20

        # Tras los modificadores, un puntaje menor o igual a 0 queda fuera.
        if puntaje <= 0:
            continue

        ficha = {
            "producto": producto,
            "puntaje": puntaje,
            "dias": dias,
            "vencido": vencido,
            "proximo": proximo,
            "de_evento": de_evento,
            "afin": afin,
            "stock_bajo": stock_bajo,
        }
        puntuados.append(ficha)

    # ----------------------------------------------------------------------
    # Paso 4 — Selección con restricciones (y paso 6 — Explicación)
    # ----------------------------------------------------------------------
    # Orden total: puntaje descendente, precio ascendente, SKU ascendente. Se
    # ordena la misma lista en el lugar (decisión E): `sort` la muta, no crea
    # una copia ni encadena transformaciones. Como el catálogo no tiene SKU
    # repetidos (decisión B), el resultado no depende del orden del catálogo.
    puntuados.sort(key=clave_orden)

    # Estado mutable del carrito en construcción.
    lineas = []                  # las LineaCarrito ya aceptadas
    subtotal = 0                 # suma de precio * cantidad de lo aceptado
    lineas_por_categoria = {}    # categoría -> cuántas líneas tiene

    # Acumuladores para el paso 5. Se llenan aquí, mientras se agrega cada
    # línea, para que las promociones no tengan que volver a recorrer el
    # carrito ni volver a decidir qué línea es de reposición o de evento.
    n_reposicion = 0             # líneas cuyo producto es vencido o próximo
    subtotal_reposicion = 0      # cuánto suman esas líneas
    n_evento = 0                 # líneas cuyo producto es del evento
    subtotal_evento = 0          # cuánto suman esas líneas

    for ficha in puntuados:
        producto = ficha["producto"]

        # 4.2.1 — Tope de ítems: se TERMINA el recorrido. Con el carrito lleno
        # ya no puede entrar nadie más, así que no tiene sentido seguir.
        if len(lineas) >= ctx.max_items:
            break

        # 4.2.2 — Cantidad. Una reposición repite lo que el cliente compró la
        # última vez, sin pasarse del stock; cualquier otro producto entra con
        # una unidad. La asignación seguida del `if` equivale al
        # `min(cantidad de su última compra, stock)` de la especificación. Si
        # es vencido o próximo, `dias` existe y por lo tanto el SKU está en
        # `ultimas`.
        es_reposicion = ficha["vencido"] or ficha["proximo"]
        if es_reposicion:
            cantidad = ultimas[producto.sku].cantidad
            if cantidad > producto.stock:
                cantidad = producto.stock
        else:
            cantidad = 1

        # 4.2.3 — Tope por categoría: se SALTA este producto y se sigue,
        # porque uno de otra categoría que venga después todavía puede entrar.
        if producto.categoria not in lineas_por_categoria:
            lineas_por_categoria[producto.categoria] = 0
        if lineas_por_categoria[producto.categoria] >= ctx.max_por_categoria:
            continue

        # 4.2.4 — Presupuesto: también se SALTA, no se corta. Uno más barato
        # que venga después todavía puede caber. La comparación es `>`
        # estricta: un producto que deja el subtotal justo en el presupuesto
        # sí entra.
        importe = producto.precio * cantidad
        if subtotal + importe > ctx.cliente.presupuesto:
            continue

        # 4.2.5 — Entra al carrito. Paso 6: el motivo se arma en este mismo
        # momento, a partir de las banderas que dejó la puntuación.
        motivo = construir_motivo(ficha, ctx.evento)
        lineas.append(LineaCarrito(producto.sku, cantidad, producto.precio, motivo))

        subtotal = subtotal + importe
        lineas_por_categoria[producto.categoria] = lineas_por_categoria[producto.categoria] + 1

        # Dos `if` independientes y no `elif`: una línea puede ser de
        # reposición y además de evento, y entonces cuenta en los dos grupos.
        if es_reposicion:
            n_reposicion = n_reposicion + 1
            subtotal_reposicion = subtotal_reposicion + importe
        if ficha["de_evento"]:
            n_evento = n_evento + 1
            subtotal_evento = subtotal_evento + importe

    # 4.3 — Disparó, pero ningún producto pasó las restricciones.
    if len(lineas) == 0:
        return NO_DISPARADO

    # ----------------------------------------------------------------------
    # Paso 5 — Promociones
    # ----------------------------------------------------------------------
    # Tres `if` secuenciales, en el orden de la especificación y sin `elif`:
    # no son alternativas, se pueden aplicar las tres. Cada una suma al mismo
    # `descuento` y agrega su nombre a `promociones`.
    descuento = 0
    promociones = []

    # 1. pack-reposicion. El porcentaje se calcula UNA sola vez sobre la suma
    # de las líneas de reposición, con división entera (decisión D). Hacerlo
    # línea por línea puede perder un peso (caso 7: 524 contra 523).
    if n_reposicion >= 2:
        descuento = descuento + subtotal_reposicion * PCT_PACK // 100
        promociones.append("pack-reposicion")

    # 2. descuento-evento. Mismo criterio: una división sobre la suma. Si
    # `n_evento` es mayor que 0 es porque `ctx.evento` no es None, pero la
    # condición se escribe completa, tal como está en la especificación.
    if ctx.evento is not None and n_evento >= 1:
        descuento = descuento + subtotal_evento * PCT_EVENTO // 100
        promociones.append("descuento-evento")

    # 3. envio-gratis. Lee el `descuento` que dejaron las dos anteriores: por
    # eso el orden de los `if` es parte de la regla y no un detalle.
    if subtotal - descuento >= UMBRAL_ENVIO:
        descuento = descuento + DESCUENTO_ENVIO
        promociones.append("envio-gratis")

    total = subtotal - descuento

    # ----------------------------------------------------------------------
    # Paso 6 — Resultado
    # ----------------------------------------------------------------------
    # Los motivos ya quedaron dentro de cada línea en el paso 4. Las listas
    # mutables se convierten a tuplas solo aquí, al salir: el estado mutable
    # es interno a la función y el resultado que se entrega es inmutable, como
    # exige el contrato común de `modelos.py`.
    return ResultadoCarrito(
        disparado=True,
        lineas=tuple(lineas),
        subtotal=subtotal,
        descuento=descuento,
        total=total,
        promociones=tuple(promociones),
    )


# --------------------------------------------------------------------------
# Modalidad interactiva (docs/especificacion_interactiva_v2.md)
# --------------------------------------------------------------------------
# `armar_carrito` no cambia. `ajustar_carrito` aplica la lista de ajustes del
# cliente sobre la propuesta con un bucle que muta, en variables locales, la
# lista de líneas, el subtotal, la lista de rechazos y el conjunto de SKU
# descartados. Las entradas no se modifican: las líneas son LineaCarrito
# congeladas y "cambiar" reemplaza la línea entera en su posición.
#
# Duplicación declarada (sección 8 de la especificación interactiva): el
# paso 5 y las comprobaciones de topes del paso 4 están escritos dentro de
# `armar_carrito`, y sacarlos de ahí cambiaría su lógica. Por eso
# `calcular_promociones` repite el paso 5 y `motivo_de_rechazo` repite los
# topes (4.2.3 y 4.2.4) más la comprobación de stock.

PREFIJO_COMPLEMENTO = "complemento:"


def motivo_de_rechazo(producto, cantidad, lineas, subtotal, ctx, producto_de):
    """Comprobaciones 4 a 7 de la sección 3.3, en ese orden.

    Devuelve el texto del rechazo SIN el prefijo "agregar {sku}: ", o None si
    el producto se puede agregar. La usan `agregar` y las sugerencias (3.5,
    paso 3), para que ambas decidan igual qué cabe. Solo lee.
    """
    # 4. Stock. Un producto sin stock se rechaza aquí.
    if cantidad > producto.stock:
        return ("la cantidad " + str(cantidad) + " supera el stock ("
                + str(producto.stock) + ")")

    # 5. Tope de ítems, con `>=` como la decisión I.
    if len(lineas) >= ctx.max_items:
        return ("el carrito ya tiene el máximo de productos ("
                + str(ctx.max_items) + ")")

    # 6. Tope por categoría. Se cuentan las líneas actuales de la misma
    # categoría; una línea cuyo SKU no está en el catálogo no cuenta
    # (precondición N: no debería ocurrir).
    en_categoria = 0
    for linea in lineas:
        if linea.sku in producto_de and producto_de[linea.sku].categoria == producto.categoria:
            en_categoria = en_categoria + 1
    if en_categoria >= ctx.max_por_categoria:
        return ("la categoría " + producto.categoria
                + " ya tiene el máximo de productos ("
                + str(ctx.max_por_categoria) + ")")

    # 7. Presupuesto, con `>` estricta como en 4.2.4.
    nuevo = subtotal + producto.precio * cantidad
    if nuevo > ctx.cliente.presupuesto:
        return ("el subtotal " + str(nuevo) + " supera el presupuesto ("
                + str(ctx.cliente.presupuesto) + ")")

    return None


def primer_origen(sku, lineas, producto_de):
    """SKU de la PRIMERA línea, en el orden actual, que pide `sku` como
    complemento; None si ninguna lo pide (sección 3.3, paso 8). Solo lee."""
    buscada = PREFIJO_COMPLEMENTO + sku
    for linea in lineas:
        if linea.sku not in producto_de:
            continue
        for etiqueta in producto_de[linea.sku].etiquetas:
            if etiqueta == buscada:
                return linea.sku
    return None


def calcular_promociones(ctx, lineas, producto_de):
    """Paso 5 del documento principal sobre las líneas finales (sección 3.4).

    Qué línea es "de reposición" o "de evento" se decide con las definiciones
    de la sección 3 evaluadas con `ctx` y el SKU, nunca leyendo el motivo.
    Devuelve (subtotal, descuento, promociones como lista). Solo lee.
    """
    ultimas = indexar_ultimas_compras(ctx.cliente.historial, ctx.fecha)

    subtotal = 0
    n_reposicion = 0
    subtotal_reposicion = 0
    n_evento = 0
    subtotal_evento = 0
    for linea in lineas:
        importe = linea.precio_unitario * linea.cantidad
        subtotal = subtotal + importe

        # Un SKU que no está en el catálogo no es de reposición ni de evento
        # (precondición N: no debería ocurrir).
        if linea.sku not in producto_de:
            continue
        producto = producto_de[linea.sku]
        dias = dias_desde_ultima_compra(linea.sku, ultimas, ctx.fecha)
        estado = estado_de_reposicion(producto, dias)
        if estado == ESTADO_VENCIDO or estado == ESTADO_PROXIMO:
            n_reposicion = n_reposicion + 1
            subtotal_reposicion = subtotal_reposicion + importe
        if ctx.evento is not None and ctx.evento in producto.etiquetas:
            n_evento = n_evento + 1
            subtotal_evento = subtotal_evento + importe

    # Los mismos tres `if` del paso 5, en el mismo orden (decisiones D y G).
    descuento = 0
    promociones = []
    if n_reposicion >= 2:
        descuento = descuento + subtotal_reposicion * PCT_PACK // 100
        promociones.append("pack-reposicion")
    if ctx.evento is not None and n_evento >= 1:
        descuento = descuento + subtotal_evento * PCT_EVENTO // 100
        promociones.append("descuento-evento")
    if subtotal - descuento >= UMBRAL_ENVIO:
        descuento = descuento + DESCUENTO_ENVIO
        promociones.append("envio-gratis")

    return subtotal, descuento, promociones


def ajustar_carrito(ctx, propuesta, ajustes):
    """Aplica los ajustes del cliente a la propuesta (especificación
    interactiva v2, sección 3). Misma firma en los tres paradigmas.

    Precondiciones que NO se validan: `propuesta` es lo que devolvió
    `armar_carrito(ctx)` (decisión N); la acción es una de las cuatro y la
    cantidad es entera (decisión P). Una acción desconocida hoy no hace nada y
    no produce rechazo.
    """
    # Índice sku -> Producto del catálogo (decisión B: sin duplicados).
    producto_de = {}
    for producto in ctx.catalogo:
        producto_de[producto.sku] = producto

    # Estado mutable, local a esta función. Al inicio, las líneas de la
    # propuesta (vacías si es NO_DISPARADO, decisión Q).
    lineas = []
    subtotal = 0
    for linea in propuesta.lineas:
        lineas.append(linea)
        subtotal = subtotal + linea.precio_unitario * linea.cantidad
    rechazos = []
    descartados = set()

    # Los ajustes se procesan uno por uno, en orden; uno rechazado no cambia
    # nada y se sigue con el siguiente (`continue`).
    for ajuste in ajustes:
        sku = ajuste.sku

        # Posición de la línea con este SKU, o -1 si no está.
        posicion = -1
        indice = 0
        while indice < len(lineas):
            if lineas[indice].sku == sku:
                posicion = indice
                break
            indice = indice + 1

        # 3.6 Descartar: se acepta siempre y no toca las líneas.
        if ajuste.accion == "descartar":
            descartados.add(sku)
            continue

        # 3.1 Quitar.
        if ajuste.accion == "quitar":
            if posicion == -1:
                rechazos.append("quitar " + sku + ": el producto no está en el carrito")
                continue
            quitada = lineas[posicion]
            del lineas[posicion]
            subtotal = subtotal - quitada.precio_unitario * quitada.cantidad
            continue

        # 3.2 Cambiar cantidad: comprobaciones en el orden de la especificación.
        if ajuste.accion == "cambiar":
            cantidad = ajuste.cantidad
            if posicion == -1:
                rechazos.append("cambiar " + sku + ": el producto no está en el carrito")
                continue
            if cantidad < 1:
                rechazos.append("cambiar " + sku + ": la cantidad debe ser al menos 1")
                continue
            stock = producto_de[sku].stock
            if cantidad > stock:
                rechazos.append("cambiar " + sku + ": la cantidad " + str(cantidad)
                                + " supera el stock (" + str(stock) + ")")
                continue
            actual = lineas[posicion]
            nuevo = (subtotal - actual.precio_unitario * actual.cantidad
                     + actual.precio_unitario * cantidad)
            if nuevo > ctx.cliente.presupuesto:
                rechazos.append("cambiar " + sku + ": el subtotal " + str(nuevo)
                                + " supera el presupuesto ("
                                + str(ctx.cliente.presupuesto) + ")")
                continue
            # Precio y motivo se conservan (3.4); solo cambia la cantidad.
            lineas[posicion] = LineaCarrito(sku, cantidad, actual.precio_unitario, actual.motivo)
            subtotal = nuevo
            continue

        # 3.3 Agregar: comprobaciones 1 a 3 aquí, 4 a 7 en `motivo_de_rechazo`.
        if ajuste.accion == "agregar":
            cantidad = ajuste.cantidad
            if cantidad is None:
                cantidad = 1
            if sku not in producto_de:
                rechazos.append("agregar " + sku + ": el producto no existe en el catálogo")
                continue
            if posicion != -1:
                rechazos.append("agregar " + sku + ": el producto ya está en el carrito")
                continue
            if cantidad < 1:
                rechazos.append("agregar " + sku + ": la cantidad debe ser al menos 1")
                continue
            producto = producto_de[sku]
            rechazo = motivo_de_rechazo(producto, cantidad, lineas, subtotal, ctx, producto_de)
            if rechazo is not None:
                rechazos.append("agregar " + sku + ": " + rechazo)
                continue

            # 8. Se agrega al final. Decisión R: el motivo es solo uno de estos dos.
            origen = primer_origen(sku, lineas, producto_de)
            if origen is not None:
                motivo = "complemento de " + origen
            else:
                motivo = "agregado por el cliente"
            lineas.append(LineaCarrito(sku, cantidad, producto.precio, motivo))
            subtotal = subtotal + producto.precio * cantidad
            continue

        # Acción desconocida (decisión P): precondición no validada. Hoy se
        # ignora: no cambia nada y no produce rechazo.

    # 3.5 Sugerencias sobre el carrito final: bucle doble sobre las líneas y
    # sus etiquetas, en su orden. Gana el primer origen.
    en_carrito = set()
    for linea in lineas:
        en_carrito.add(linea.sku)
    sugerencias = []
    sugeridos = set()
    for linea in lineas:
        if linea.sku not in producto_de:
            continue
        for etiqueta in producto_de[linea.sku].etiquetas:
            if not etiqueta.startswith(PREFIJO_COMPLEMENTO):
                continue
            pedido = etiqueta[len(PREFIJO_COMPLEMENTO):]
            if pedido in en_carrito or pedido in sugeridos:
                continue
            if pedido not in producto_de or pedido in descartados:
                continue
            # Solo se sugiere lo que el cliente podría agregar de verdad.
            if motivo_de_rechazo(producto_de[pedido], 1, lineas, subtotal, ctx, producto_de) is not None:
                continue
            sugerencias.append(Sugerencia(pedido, linea.sku))
            sugeridos.add(pedido)

    # 3.4 Promociones recalculadas solo sobre el estado final (decisión O).
    if len(lineas) == 0:
        carrito = NO_DISPARADO
    else:
        subtotal, descuento, promociones = calcular_promociones(ctx, lineas, producto_de)
        carrito = ResultadoCarrito(
            disparado=True,
            lineas=tuple(lineas),
            subtotal=subtotal,
            descuento=descuento,
            total=subtotal - descuento,
            promociones=tuple(promociones),
        )

    return ResultadoAjuste(
        carrito=carrito,
        rechazos=tuple(rechazos),
        sugerencias=tuple(sugerencias),
    )
