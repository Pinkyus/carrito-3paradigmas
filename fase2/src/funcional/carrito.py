"""Versión FUNCIONAL del carrito por evento o estado.

Reglas que esta versión debe respetar, porque son las que se defienden en el
informe:

  SÍ   funciones puras (mismo resultado ante los mismos argumentos y sin
       efectos secundarios), inmutabilidad, funciones de orden superior y
       comprehensions. Cada paso recibe un estado y devuelve uno nuevo.
  NO   modificar estructuras existentes (append, asignación sobre elementos,
       sort en el lugar), bucles que acumulen en variables externas, clases con
       estado mutable. Python no es un lenguaje funcional puro: la asignación
       local dentro de una función está permitida, la mutación de datos
       recibidos o compartidos no.

Idea central del diseño: el `Contexto` se transforma una sola vez en una tupla
de `Senales` (una por producto del catálogo). Todo lo demás —si se dispara, el
puntaje, la cantidad, el motivo— se DERIVA de esas señales con funciones puras.
Las reglas no están escritas como condicionales encadenados sino como TABLAS
inmutables de pares (predicado, valor): agregar una regla es agregar una fila
EDITANDO ESTE ARCHIVO (ver las limitaciones 1 a 3 más abajo).

Los dos pasos con estado (la selección y las promociones) son un `reduce`
cada uno: una función pura recibe el estado anterior y un elemento, y devuelve
el estado siguiente. El estado nunca se modifica; se reemplaza.

LIMITACIONES CONOCIDAS DEL DISEÑO (comprobadas ejecutando; se documentan):

  1. `armar_carrito` no acepta tablas distintas: `puntuar` llama a
     `puntaje_final` sin tabla y `armar_carrito` llama a `aplicar_promociones`
     sin tabla. Además los valores por defecto de los parámetros quedan fijados
     al definir cada función: reasignar desde fuera `REGLAS_BASE` o
     `PROMOCIONES` no cambia nada. Para usar otras tablas sin editar este
     archivo hay que recomponer el recorrido a mano.
  2. `REGLAS_BASE` y `FRAGMENTOS` están acopladas y nada lo exige. Un criterio
     base nuevo necesita también su fila en `FRAGMENTOS`; si falta, un producto
     que entre solo por ese criterio sale con motivo vacío, lo que rompe el
     invariante "toda línea tiene motivo".
  3. Las dos fábricas de promociones cubren solo dos formas: porcentaje sobre
     un grupo de líneas y monto fijo desde un neto. Una promoción con otra
     forma (por ejemplo, "monto fijo desde N líneas") necesita un `Promocion`
     escrito a mano con sus dos funciones, o una fábrica nueva.
  4. `frozen=True` no congela el contenido de los campos: las funciones de
     `Promocion` admiten atributos nuevos (el módulo no lo hace), y
     `Producto.etiquetas` es tupla solo por declaración; si la integración pasa
     una lista, queda una lista dentro de `Senales`.
  5. El reductor de selección es, en el fondo, un bucle con estado. Lo que
     cambia respecto de la versión imperativa es que el estado es un valor
     explícito que entra y sale de una función y se reemplaza en vez de
     modificarse; el bucle no desaparece. Sus tres retornos tempranos se leen
     como código imperativo.
  6. Trabajo repetido y código que el punto de entrada no usa: `grupo(sel)` se
     calcula dos veces por cada promoción de porcentaje (en la condición y en
     el monto), y `vias_disparadas` no la llama `armar_carrito`.
  7. La pureza se sostiene por disciplina y por las pruebas, no por el
     lenguaje: Python no la verifica ni impide reasignar un nombre de módulo.
  8. Rendimiento: la última compra sale de un índice (`ultimas_compras`), no de
     recorrer el historial por producto. Con 2000 x 5000 bajó de 544 a 13,5 ms;
     sigue unas 4 veces más lenta que la imperativa (medir_rendimiento.py).

Prompts de esta versión: prompts/funcional.md
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import reduce
from types import MappingProxyType
from typing import Callable, Mapping

from ..comun.modelos import (
    NO_DISPARADO,
    Compra,
    Contexto,
    LineaCarrito,
    Producto,
    ResultadoCarrito,
)


# --------------------------------------------------------------------------
# Constantes (sección 2 de la especificación, con los mismos nombres)
# --------------------------------------------------------------------------
# Son enteros a nivel de módulo que nunca se reasignan: no son "variables
# globales que cambian", son nombres para valores fijos.

CICLO_DIAS = 30          # días desde la última compra para considerar VENCIDO un recurrente
PROXIMO_DIAS = 24        # desde aquí y antes del ciclo, el recurrente está PRÓXIMO a vencer
RECENCIA_DIAS = 14       # una compra más reciente que esto penaliza repetir el producto
STOCK_BAJO = 6           # con este stock o menos quedan "últimas unidades"
UMBRAL_ENVIO = 25000     # monto desde el cual se bonifica el envío
DESCUENTO_ENVIO = 3990   # valor del envío bonificado
PCT_PACK = 5             # porcentaje del pack de reposición
PCT_EVENTO = 10          # porcentaje del descuento por evento

# Etiqueta del catálogo que marca un producto como recurrente (sección 3).
ETIQUETA_RECURRENTE = "recurrente"

# Separador de los fragmentos del motivo (paso 6): espacio, punto medio, espacio.
SEPARADOR_MOTIVO = " · "


# --------------------------------------------------------------------------
# Estructuras inmutables
# --------------------------------------------------------------------------
# Se usan dataclasses con frozen=True y no NamedTuple por tres motivos:
#   1. Una NamedTuple sigue siendo una tupla: se puede indexar, desempaquetar y
#      concatenar con `+`. Como este módulo concatena tuplas para construir
#      resultados, un `estado + algo` escrito por error daría una tupla suelta
#      sin fallar. Con una dataclass eso es un error inmediato.
#   2. Es coherente con comun/modelos.py, que ya usa dataclasses congeladas.
#   3. El acceso es solo por nombre, que es lo que hace legibles los predicados.
# frozen=True solo congela los campos, no lo que contienen. Por eso ningún campo
# guarda listas, diccionarios ni conjuntos mutables: solo enteros, booleanos,
# textos, tuplas y otras estructuras congeladas. Hay dos excepciones a esa
# garantía (limitación 4 del encabezado): `Promocion` guarda funciones, y
# `Senales.producto` apunta a un `Producto` cuyo campo `etiquetas` es una tupla
# solo por declaración.

@dataclass(frozen=True)
class Senales:
    """Todo lo que las reglas necesitan saber de UN producto en UN contexto.

    Se calcula una sola vez por producto (ver `analizador`). Cada campo
    booleano responde a una definición de la sección 3 de la especificación,
    de modo que las tablas de reglas solo tienen que leer el campo.
    """

    producto: Producto
    ultima: Compra | None    # última compra VÁLIDA de este SKU; None si nunca se compró
    dias: int | None         # días desde esa compra; None si nunca se compró ("no existe")
    disponible: bool         # stock > 0
    vencido: bool            # recurrente con dias definido y dias >= CICLO_DIAS
    proximo: bool            # recurrente con dias definido y PROXIMO_DIAS <= dias < CICLO_DIAS
    de_evento: bool          # hay evento (no es None) y está entre las etiquetas del producto
    afin: bool               # su categoría está entre las categorías del historial
    stock_bajo: bool         # stock <= STOCK_BAJO
    reciente: bool           # comprado hace menos de RECENCIA_DIAS días


@dataclass(frozen=True)
class Candidato:
    """Un producto que sobrevivió a la puntuación (paso 3).

    Lleva sus señales completas para que los pasos siguientes (selección,
    promociones, motivo) puedan derivar lo que necesiten sin volver a mirar el
    contexto ni guardar nada aparte.
    """

    senales: Senales
    puntaje: int             # puntaje final, siempre mayor que 0
    cantidad: int            # unidades sugeridas (regla del paso 4.2.2)


@dataclass(frozen=True)
class EstadoSeleccion:
    """El estado que viaja por el `reduce` de la selección (paso 4).

    Es lo que en la versión imperativa serían tres variables que cambian
    dentro del bucle. Aquí es un valor: cada candidato aceptado produce un
    EstadoSeleccion NUEVO y el anterior queda intacto.

    `por_categoria` es una tupla de pares (categoría, cantidad de líneas) y no
    un diccionario, porque un diccionario dentro de una dataclass congelada
    seguiría siendo modificable. El orden de los pares es el de aparición de
    cada categoría, que es determinista; de todos modos solo se consulta, nunca
    llega al resultado.
    """

    elegidos: tuple[Candidato, ...]
    subtotal: int
    por_categoria: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class Promocion:
    """Una promoción descrita como DATOS: un nombre y dos funciones puras.

    `condicion` decide si se aplica y `monto` cuánto descuenta. Ambas reciben
    la selección final y el descuento acumulado por las promociones anteriores
    (envío gratis lo necesita). Están separadas por la decisión G: la condición
    decide si el nombre se registra, aunque el monto resulte 0.

    Limitación: los dos últimos campos son funciones. `frozen=True` impide
    reasignar el campo, pero no congela el objeto función, que admite atributos
    nuevos. Este módulo nunca lo hace; aun así no es inmutabilidad estricta.
    """

    nombre: str
    condicion: Callable[[EstadoSeleccion, int], bool]
    monto: Callable[[EstadoSeleccion, int], int]


@dataclass(frozen=True)
class EstadoPromos:
    """El estado que viaja por el `reduce` de las promociones (paso 5)."""

    descuento: int               # descuento acumulado hasta aquí
    nombres: tuple[str, ...]     # promociones aplicadas, en orden de aplicación


# Alias de tipos para las tablas de reglas. Un predicado es una función pura
# que mira las señales de un producto y responde sí o no.
Predicado = Callable[[Senales], bool]
# Un formateador produce el texto de un fragmento del motivo. Recibe también el
# evento porque el texto "evento: {evento}" lo necesita y no vive en Senales.
# Solo `texto_evento` usa ese parámetro; los otros cuatro formateadores lo
# reciben y lo ignoran, para que todas las filas de FRAGMENTOS tengan la misma
# firma.
Formateador = Callable[[Senales, "str | None"], str]


# --------------------------------------------------------------------------
# Predicados
# --------------------------------------------------------------------------
# Funciones mínimas, una por condición. Existen como funciones con nombre (y no
# como lambdas dentro de las tablas) para que cada fila de una tabla se lea como
# una frase de la especificación. Las seis primeras solo devuelven un campo de
# Senales: son envoltorios triviales, y ese es su único propósito.

def es_vencido(s: Senales) -> bool:
    """Recurrente cuyo ciclo de recompra ya venció."""
    return s.vencido


def es_proximo(s: Senales) -> bool:
    """Recurrente próximo a vencer."""
    return s.proximo


def es_de_evento(s: Senales) -> bool:
    """Producto etiquetado con el evento del contexto."""
    return s.de_evento


def es_afin(s: Senales) -> bool:
    """Su categoría está entre las del historial del cliente."""
    return s.afin


def tiene_stock_bajo(s: Senales) -> bool:
    """Quedan últimas unidades."""
    return s.stock_bajo


def es_reciente(s: Senales) -> bool:
    """El cliente lo compró hace menos de RECENCIA_DIAS días."""
    return s.reciente


def es_de_reposicion(s: Senales) -> bool:
    """Línea de reposición (sección 3): el producto es vencido o próximo."""
    return s.vencido or s.proximo


def dispara_por_estado(s: Senales) -> bool:
    """Paso 1, condición 1: producto disponible y vencido."""
    return s.disponible and s.vencido


def dispara_por_evento(s: Senales) -> bool:
    """Paso 1, condición 2: producto disponible y del evento.

    `de_evento` ya incluye que el evento no sea None, así que no hace falta
    volver a mirar el contexto.
    """
    return s.disponible and s.de_evento


# --------------------------------------------------------------------------
# Formateadores del motivo (textos exactos del paso 6)
# --------------------------------------------------------------------------

def texto_vencido(s: Senales, evento: str | None) -> str:
    return f"reposición: última compra hace {s.dias} días"


def texto_proximo(s: Senales, evento: str | None) -> str:
    return f"reposición próxima: última compra hace {s.dias} días"


def texto_evento(s: Senales, evento: str | None) -> str:
    # Con evento "" el texto queda "evento: " (termina en espacio): es la
    # plantilla aplicada literalmente, y así lo fija test_bordes.py.
    return f"evento: {evento}"


def texto_afin(s: Senales, evento: str | None) -> str:
    return f"afín a tu historial: {s.producto.categoria}"


def texto_stock_bajo(s: Senales, evento: str | None) -> str:
    return f"últimas unidades: quedan {s.producto.stock}"


# --------------------------------------------------------------------------
# Tablas de reglas
# --------------------------------------------------------------------------
# Tuplas de tuplas (predicado, valor). Son tuplas y no listas a propósito: una
# lista a nivel de módulo sería estado global que cualquiera podría modificar.
# (La tupla no se puede modificar; el NOMBRE sí se podría reasignar desde otro
# módulo, y Python no lo impide.)
#
# "Una regla nueva es una fila nueva" es cierto HASTA AQUÍ:
#   - Sí: editando este archivo, una regla con una forma ya prevista es una
#     fila y ninguna función cambia.
#   - No: sin editar este archivo no hay cómo pasarle una tabla distinta a
#     `armar_carrito` (limitación 1 del encabezado).
#   - No: un criterio base nuevo son DOS filas, una en REGLAS_BASE y otra en
#     FRAGMENTOS (limitación 2).
#   - No: una promoción con forma nueva necesita además sus propias funciones
#     (limitación 3).

# Paso 1. El valor es el nombre de la vía; solo sirve para explicar por qué se
# disparó. "Próximo" no aparece: un próximo no dispara por sí solo.
# El nombre solo lo lee `vias_disparadas`, que `armar_carrito` no usa: no llega
# a ningún resultado.
DISPARADORES: tuple[tuple[Predicado, str], ...] = (
    (dispara_por_estado, "estado"),
    (dispara_por_evento, "evento"),
)

# Paso 3, primera etapa. Se suman los puntos de todas las filas que apliquen.
# CUIDADO: cada criterio de esta tabla debe tener su fila en FRAGMENTOS. Si se
# agrega uno aquí y no allá, un producto que entre solo por él sale con motivo
# vacío. Nada en el código lo comprueba.
REGLAS_BASE: tuple[tuple[Predicado, int], ...] = (
    (es_vencido, 40),
    (es_proximo, 20),
    (es_de_evento, 25),
    (es_afin, 15),
)

# Paso 3, segunda etapa. Solo se miran si el puntaje base es mayor que 0.
MODIFICADORES: tuple[tuple[Predicado, int], ...] = (
    (tiene_stock_bajo, 10),
    (es_reciente, -20),
)

# Paso 6. El ORDEN de las filas es el orden de los textos en el motivo.
# Debe cubrir todos los criterios de REGLAS_BASE (ver el aviso de esa tabla).
FRAGMENTOS: tuple[tuple[Predicado, Formateador], ...] = (
    (es_vencido, texto_vencido),
    (es_proximo, texto_proximo),
    (es_de_evento, texto_evento),
    (es_afin, texto_afin),
    (tiene_stock_bajo, texto_stock_bajo),
)


# --------------------------------------------------------------------------
# Lectura del historial (definiciones de la sección 3)
# --------------------------------------------------------------------------

def compras_validas(historial: tuple[Compra, ...], fecha) -> tuple[Compra, ...]:
    """Las compras con fecha menor o igual a la del contexto, en su orden original.

    Decisión C: una compra con fecha posterior es un dato inválido y se ignora
    por completo. Filtrar aquí, una sola vez, garantiza que ninguna función
    posterior la vea: ni como última compra, ni para las categorías del
    historial, ni para la penalización de recencia.
    """
    return tuple(c for c in historial if c.fecha <= fecha)


def ultimas_compras(validas: tuple[Compra, ...]) -> Mapping[str, Compra]:
    """Índice de solo lectura SKU -> última compra válida, construido UNA sola vez.

    Reemplaza a una búsqueda que recorría todo el historial por cada producto
    (costo productos x compras). Decisión A: con la misma fecha más reciente gana
    la que aparece más tarde. Por eso se ordena por (fecha, posición) y la
    comprehension deja, para cada SKU, la ÚLTIMA que ve. Decisión C: recibe solo
    compras válidas. Devuelve un MappingProxyType (vista de solo lectura): el dict
    se crea en la expresión, nadie más lo referencia y nunca se modifica después.
    """
    ordenadas = sorted(enumerate(validas), key=lambda par: (par[1].fecha, par[0]))
    return MappingProxyType({c.sku: c for _, c in ordenadas})


def categorias_historial(validas: tuple[Compra, ...],
                         catalogo: tuple[Producto, ...]) -> frozenset[str]:
    """Categorías de los SKU comprados que existen en el catálogo, con o sin stock.

    Devuelve un frozenset porque solo se consulta por pertenencia. Nunca se
    recorre para producir salida, así que su orden de iteración (que no está
    garantizado) no puede llegar al resultado.
    """
    comprados = frozenset(c.sku for c in validas)
    return frozenset(p.categoria for p in catalogo if p.sku in comprados)


# --------------------------------------------------------------------------
# Del contexto a las señales
# --------------------------------------------------------------------------

def analizador(ctx: Contexto) -> Callable[[Producto], Senales]:
    """Función de ORDEN SUPERIOR: devuelve la función Producto -> Senales.

    Calcula una sola vez lo común a todos los productos (compras válidas, índice
    de últimas compras y categorías) y lo captura en la clausura, que no usa
    nonlocal ni global: llamarla dos veces con el mismo producto da lo mismo.
    Todo lo capturado es de solo lectura, salvo lo dicho en la limitación 4.
    """
    validas = compras_validas(ctx.cliente.historial, ctx.fecha)
    ultimas = ultimas_compras(validas)
    categorias = categorias_historial(validas, ctx.catalogo)

    def senales_de(p: Producto) -> Senales:
        ultima = ultimas.get(p.sku)   # None si el SKU nunca se compró
        dias = None if ultima is None else (ctx.fecha - ultima.fecha).days
        recurrente = ETIQUETA_RECURRENTE in p.etiquetas
        return Senales(
            producto=p,
            ultima=ultima,
            dias=dias,
            disponible=p.stock > 0,
            vencido=recurrente and dias is not None and dias >= CICLO_DIAS,
            proximo=recurrente and dias is not None and PROXIMO_DIAS <= dias < CICLO_DIAS,
            # Se compara con None y no por veracidad: el evento "" es un evento
            # (test_bordes.py). La comparación con las etiquetas es literal
            # (decisión H): no hay lista de eventos permitidos.
            de_evento=ctx.evento is not None and ctx.evento in p.etiquetas,
            afin=p.categoria in categorias,
            stock_bajo=p.stock <= STOCK_BAJO,
            # Vale para cualquier producto con última compra, recurrente o no.
            reciente=dias is not None and dias < RECENCIA_DIAS,
        )

    return senales_de


def calcular_senales(ctx: Contexto) -> tuple[Senales, ...]:
    """Las señales de todos los productos del catálogo, en el orden del catálogo.

    `map` devuelve un iterador que se agota al recorrerlo una vez. Las señales
    se usan dos veces (para el disparador y para los candidatos), así que se
    materializan en una tupla antes de salir de aquí.
    """
    return tuple(map(analizador(ctx), ctx.catalogo))


# --------------------------------------------------------------------------
# Paso 1 — Disparador
# --------------------------------------------------------------------------

def vias_disparadas(senales: tuple[Senales, ...],
                    disparadores: tuple[tuple[Predicado, str], ...] = DISPARADORES,
                    ) -> tuple[str, ...]:
    """Nombres de las vías que se cumplen, en el orden de la tabla.

    Orden superior: recibe los predicados como datos. Una vía se cumple si
    ALGÚN producto satisface su predicado (`any` sobre un generador). El valor
    por defecto es una tupla, no una lista: es inmutable y compartirlo entre
    llamadas es seguro. Ese valor por defecto queda fijado al definir la
    función: reasignar después el nombre DISPARADORES no lo cambia.

    `armar_carrito` NO usa esta función (usa `se_dispara`). Existe para poder
    explicar por qué se disparó un carrito, por ejemplo en una verificación.
    """
    return tuple(nombre for predicado, nombre in disparadores
                 if any(predicado(s) for s in senales))


def se_dispara(senales: tuple[Senales, ...],
               disparadores: tuple[tuple[Predicado, str], ...] = DISPARADORES) -> bool:
    """Paso 1: verdadero si se cumple al menos una vía de disparo.

    Con catálogo vacío no hay señales, `any` sobre vacío es falso y el
    resultado es falso sin tratar el caso aparte.
    """
    return any(predicado(s) for predicado, _ in disparadores for s in senales)


# --------------------------------------------------------------------------
# Paso 2 — Candidatos
# --------------------------------------------------------------------------

def disponibles(senales: tuple[Senales, ...]) -> tuple[Senales, ...]:
    """Paso 2: las señales de los productos con stock mayor que 0."""
    return tuple(filter(lambda s: s.disponible, senales))


# --------------------------------------------------------------------------
# Paso 3 — Puntuación en dos etapas
# --------------------------------------------------------------------------

def puntaje_base(s: Senales,
                 reglas: tuple[tuple[Predicado, int], ...] = REGLAS_BASE) -> int:
    """Primera etapa: suma de los puntos de las reglas base que aplican.

    Acepta otra tabla como argumento, pero `puntuar` no se la pasa: dentro de
    `armar_carrito` siempre se usa REGLAS_BASE (limitación 1 del encabezado).
    """
    return sum(puntos for predicado, puntos in reglas if predicado(s))


def puntaje_final(s: Senales,
                  reglas: tuple[tuple[Predicado, int], ...] = REGLAS_BASE,
                  modificadores: tuple[tuple[Predicado, int], ...] = MODIFICADORES,
                  ) -> int:
    """Puntaje en dos etapas. Devuelve 0 si el producto no tiene razón para entrar.

    El puntaje base DECIDE si el producto queda: con base 0 se devuelve 0 sin
    mirar los modificadores. Es deliberado (paso 3): sin esa condición, un
    producto escaso (+10 por stock bajo) entraría al carrito aunque no tenga
    ninguna relación con el cliente. Los modificadores solo ajustan después.
    """
    base = puntaje_base(s, reglas)
    if base == 0:
        return 0
    return base + sum(puntos for predicado, puntos in modificadores if predicado(s))


def cantidad_sugerida(s: Senales) -> int:
    """Unidades a sugerir (regla 4.2.2).

    Si es de reposición (vencido o próximo), lo que compró la última vez sin
    pasar del stock; en otro caso, 1. Se calcula aquí y no durante la selección
    porque depende solo de las señales, no del estado del carrito.

    Supuesto implícito: un producto de reposición siempre tiene última compra.
    Es cierto para las Senales que construye `analizador` (vencido y próximo
    exigen `dias` definido), pero esta función no lo comprueba: con unas
    Senales armadas a mano que lo incumplan, fallaría.
    """
    if es_de_reposicion(s):
        return min(s.ultima.cantidad, s.producto.stock)
    return 1


def puntuar(senales: tuple[Senales, ...]) -> tuple[Candidato, ...]:
    """Paso 3: convierte señales en candidatos y descarta los de puntaje <= 0.

    El generador interno calcula el puntaje una sola vez por producto y lo
    empareja con sus señales; la expresión generadora externa filtra y
    construye.

    `puntuados` es un generador perezoso: se agota al recorrerlo. Aquí se
    consume una sola vez, en la línea siguiente, y por eso no se materializa en
    tupla. Si alguna vez se usara dos veces, la segunda saldría vacía.

    Limitación: llama a `puntaje_final` sin tablas, así que siempre puntúa con
    REGLAS_BASE y MODIFICADORES. No hay forma de pasarle otras.
    """
    puntuados = ((s, puntaje_final(s)) for s in senales)
    return tuple(Candidato(senales=s, puntaje=p, cantidad=cantidad_sugerida(s))
                 for s, p in puntuados if p > 0)


# --------------------------------------------------------------------------
# Paso 4.1 — Orden total
# --------------------------------------------------------------------------

def ordenar(candidatos: tuple[Candidato, ...]) -> tuple[Candidato, ...]:
    """Puntaje descendente, luego precio ascendente, luego SKU ascendente.

    `sorted` no toca su argumento: construye una lista nueva, que se convierte
    en tupla de inmediato. El puntaje se niega para que una sola clave
    ascendente exprese los tres criterios. Como el SKU es único en el catálogo
    (decisión B), el orden es total y no depende del orden del catálogo.
    """
    return tuple(sorted(
        candidatos,
        key=lambda c: (-c.puntaje, c.senales.producto.precio, c.senales.producto.sku),
    ))


# --------------------------------------------------------------------------
# Paso 4.2 — Selección con restricciones (reduce sobre un estado inmutable)
# --------------------------------------------------------------------------

# Estado con que empieza el recorrido: sin líneas, subtotal 0, sin conteos.
# Es inmutable, así que compartirlo entre todas las llamadas es seguro.
ESTADO_INICIAL = EstadoSeleccion(elegidos=(), subtotal=0, por_categoria=())


def importe(c: Candidato) -> int:
    """Lo que suma un candidato al subtotal: precio por cantidad."""
    return c.senales.producto.precio * c.cantidad


def lineas_en_categoria(por_categoria: tuple[tuple[str, int], ...], categoria: str) -> int:
    """Cuántas líneas tiene ya una categoría; 0 si todavía no aparece.

    `sum` sobre los pares que coinciden: si no hay ninguno, la suma vacía es 0
    y no hace falta un caso aparte.
    """
    return sum(n for cat, n in por_categoria if cat == categoria)


def con_una_linea_mas(por_categoria: tuple[tuple[str, int], ...],
                      categoria: str) -> tuple[tuple[str, int], ...]:
    """Una tupla NUEVA de conteos con una línea más en la categoría dada.

    No toca la tupla recibida. Si la categoría ya está, se reconstruyen los
    pares con ese conteo incrementado; si no, se concatena un par nuevo.
    """
    if any(cat == categoria for cat, _ in por_categoria):
        return tuple((cat, n + 1 if cat == categoria else n) for cat, n in por_categoria)
    return por_categoria + ((categoria, 1),)


def reductor_seleccion(max_items: int, max_por_categoria: int, presupuesto: int,
                       ) -> Callable[[EstadoSeleccion, Candidato], EstadoSeleccion]:
    """Función de ORDEN SUPERIOR: fabrica el paso de la selección.

    Recibe los tres límites y devuelve la función (estado, candidato) -> estado
    que `reduce` aplica a cada candidato. Los límites quedan capturados en la
    clausura, de modo que el reductor tiene exactamente la firma que `reduce`
    espera y no necesita mirar el contexto.

    "Saltar" un candidato es devolver EL MISMO objeto de estado recibido: no se
    crea nada y el recorrido sigue con el siguiente. Por eso un producto que no
    cabe en el presupuesto no impide que entre uno más barato que venga después.

    Hasta dónde es funcional: `paso` es pura, pero plegada con `reduce` es un
    bucle con estado. La diferencia con la versión imperativa no es que el
    bucle desaparezca, sino que el estado es un valor explícito que se
    reemplaza: se puede probar un paso aislado y el estado anterior queda
    intacto. Los tres `if ... return` de `paso` se leen como los `continue` y
    `break` de un bucle imperativo; se dejaron así porque siguen el orden de
    las comprobaciones de la especificación.
    """

    def paso(estado: EstadoSeleccion, c: Candidato) -> EstadoSeleccion:
        categoria = c.senales.producto.categoria

        # 4.2.1 Tope de ítems. La especificación dice "terminar"; un reduce no
        # puede cortar, así que desde que el carrito se llena todos los
        # candidatos restantes devuelven el estado intacto (decisión K). El
        # resultado es el mismo porque la cantidad de líneas nunca baja.
        # Se compara con >= (decisión I): con max_items 0 no entra nada.
        if len(estado.elegidos) >= max_items:
            return estado

        # 4.2.2 La cantidad ya viene calculada en el candidato (cantidad_sugerida).

        # 4.2.3 Tope por categoría: se salta, no se corta. También con >=.
        if lineas_en_categoria(estado.por_categoria, categoria) >= max_por_categoria:
            return estado

        # 4.2.4 Presupuesto: se salta solo si lo SUPERA (> estricto); un
        # subtotal exactamente igual al presupuesto entra.
        if estado.subtotal + importe(c) > presupuesto:
            return estado

        # 4.2.5 Entra: se construye un estado nuevo. Los tres campos son
        # valores nuevos; la concatenación de tuplas crea otra tupla. Se copian
        # las tuplas, no los candidatos: la tupla nueva apunta a los mismos
        # objetos. El costo crece con el número de líneas, acotado por max_items.
        return EstadoSeleccion(
            elegidos=estado.elegidos + (c,),
            subtotal=estado.subtotal + importe(c),
            por_categoria=con_una_linea_mas(estado.por_categoria, categoria),
        )

    return paso


def seleccionar(candidatos: tuple[Candidato, ...],
                paso: Callable[[EstadoSeleccion, Candidato], EstadoSeleccion],
                ) -> EstadoSeleccion:
    """Paso 4.2: pliega los candidatos ya ordenados sobre el estado inicial.

    `reduce` hace de bucle: aplica `paso` al estado y al primer candidato, luego
    al resultado y al segundo, y así hasta el final. `takewhile` no serviría
    porque corta en el primer rechazo, y aquí hay que saltar y seguir.
    """
    return reduce(paso, candidatos, ESTADO_INICIAL)


# --------------------------------------------------------------------------
# Paso 5 — Promociones (reduce sobre la tabla de promociones)
# --------------------------------------------------------------------------

def promo_porcentaje(nombre: str, pct: int, pertenece: Predicado, minimo: int) -> Promocion:
    """Fábrica (ORDEN SUPERIOR): promoción de "pct % sobre un grupo de líneas".

    El grupo son las líneas cuyo producto cumple `pertenece`. La promoción se
    aplica si el grupo tiene al menos `minimo` líneas.

    Decisión D: el porcentaje se calcula UNA sola vez sobre la suma del grupo,
    con división entera. Calcularlo línea por línea y sumar da otro resultado
    (caso 7: 524 contra 523).

    Trabajo repetido: `grupo(sel)` se calcula dos veces por promoción, una en
    `condicion` y otra en `monto`. No afecta el resultado (es una función pura
    sobre los mismos datos); solo recorre los elegidos dos veces.
    """

    def grupo(sel: EstadoSeleccion) -> tuple[Candidato, ...]:
        return tuple(c for c in sel.elegidos if pertenece(c.senales))

    def condicion(sel: EstadoSeleccion, acumulado: int) -> bool:
        return len(grupo(sel)) >= minimo

    def monto(sel: EstadoSeleccion, acumulado: int) -> int:
        return sum(importe(c) for c in grupo(sel)) * pct // 100

    return Promocion(nombre=nombre, condicion=condicion, monto=monto)


def promo_monto_fijo(nombre: str, umbral: int, descuento: int) -> Promocion:
    """Fábrica (ORDEN SUPERIOR): descuento fijo si el neto alcanza un umbral.

    El neto es el subtotal menos el descuento que ya acumularon las promociones
    anteriores. Por eso la posición de esta promoción en la tabla importa.

    Solo cubre la condición "el neto alcanza un umbral". Un monto fijo con otra
    condición (por ejemplo, "desde 3 líneas") no se puede construir con esta
    fábrica ni con `promo_porcentaje`.
    """

    def condicion(sel: EstadoSeleccion, acumulado: int) -> bool:
        return sel.subtotal - acumulado >= umbral

    def monto(sel: EstadoSeleccion, acumulado: int) -> int:
        return descuento

    return Promocion(nombre=nombre, condicion=condicion, monto=monto)


# Tabla de promociones. El ORDEN ES PARTE DE LA REGLA: envío gratis mide el
# neto después de los otros dos descuentos, así que debe ir al final. Una
# promoción nueva es una fila nueva en la posición que le corresponda, y
# ninguna función cambia, SOLO si tiene una de las dos formas que cubren las
# fábricas y se agrega editando este archivo. Con otra forma hay que escribir
# un Promocion a mano con sus dos funciones; y `armar_carrito` no acepta una
# tabla distinta desde fuera (limitaciones 1 y 3 del encabezado).
# La de evento no necesita mirar ctx.evento: `de_evento` solo es verdadero si
# hay evento, y con mínimo 1 exige al menos una línea de ese evento.
PROMOCIONES: tuple[Promocion, ...] = (
    promo_porcentaje("pack-reposicion", PCT_PACK, es_de_reposicion, 2),
    promo_porcentaje("descuento-evento", PCT_EVENTO, es_de_evento, 1),
    promo_monto_fijo("envio-gratis", UMBRAL_ENVIO, DESCUENTO_ENVIO),
)

# Estado con que empieza el recorrido de promociones.
SIN_PROMOCIONES = EstadoPromos(descuento=0, nombres=())


def aplicar_promociones(sel: EstadoSeleccion,
                        promociones: tuple[Promocion, ...] = PROMOCIONES) -> EstadoPromos:
    """Paso 5: pliega las promociones en orden, acumulando descuento y nombres.

    ORDEN SUPERIOR: las promociones llegan como datos. Cada paso recibe el
    estado que dejó la promoción anterior, y de ahí sale el descuento acumulado
    que la siguiente puede consultar.

    Acepta otra tabla como segundo argumento, pero `armar_carrito` no se la
    pasa. El valor por defecto queda fijado al definir la función: reasignar
    después el nombre PROMOCIONES no cambia lo que se aplica.
    """

    def paso(estado: EstadoPromos, promo: Promocion) -> EstadoPromos:
        # Si la condición no se cumple, el estado pasa intacto a la siguiente.
        if not promo.condicion(sel, estado.descuento):
            return estado
        # Decisión G: se cumple la condición, entonces el nombre se registra
        # aunque el monto sea 0.
        return EstadoPromos(
            descuento=estado.descuento + promo.monto(sel, estado.descuento),
            nombres=estado.nombres + (promo.nombre,),
        )

    return reduce(paso, promociones, SIN_PROMOCIONES)


# --------------------------------------------------------------------------
# Paso 6 — Motivo (se deriva de las señales; no se guarda en ningún lado)
# --------------------------------------------------------------------------

def motivo(s: Senales, evento: str | None,
           fragmentos: tuple[tuple[Predicado, Formateador], ...] = FRAGMENTOS) -> str:
    """Une con " · " los textos de los fragmentos que aplican, en el orden de la tabla.

    Si ningún fragmento aplica devuelve el texto vacío. Con las tablas actuales
    no ocurre para una línea del carrito, porque todo criterio de REGLAS_BASE
    tiene su fragmento; ocurriría con un criterio base nuevo sin fila en
    FRAGMENTOS (limitación 2 del encabezado).
    """
    return SEPARADOR_MOTIVO.join(texto(s, evento)
                                 for predicado, texto in fragmentos if predicado(s))


def a_linea(c: Candidato, evento: str | None) -> LineaCarrito:
    """Convierte un candidato elegido en la línea de salida.

    El motivo se calcula recién aquí, a partir de las señales que el candidato
    lleva consigo: durante la selección no se guardó ningún texto.
    """
    return LineaCarrito(
        sku=c.senales.producto.sku,
        cantidad=c.cantidad,
        precio_unitario=c.senales.producto.precio,
        motivo=motivo(c.senales, evento),
    )


def construir_resultado(sel: EstadoSeleccion, promos: EstadoPromos,
                        evento: str | None) -> ResultadoCarrito:
    """Arma el ResultadoCarrito a partir de los dos estados finales.

    Si la selección no dejó ninguna línea, el resultado es NO_DISPARADO
    (paso 4.3): se disparó, pero nada cupo. Las líneas y las promociones son
    tuplas.
    """
    if not sel.elegidos:
        return NO_DISPARADO
    return ResultadoCarrito(
        disparado=True,
        lineas=tuple(a_linea(c, evento) for c in sel.elegidos),
        subtotal=sel.subtotal,
        descuento=promos.descuento,
        total=sel.subtotal - promos.descuento,
        promociones=promos.nombres,
    )


# --------------------------------------------------------------------------
# Punto de entrada
# --------------------------------------------------------------------------

def armar_carrito(ctx: Contexto) -> ResultadoCarrito:
    """Punto de entrada. Misma firma en los tres paradigmas.

    Es solo composición: cada nombre local se asigna una única vez y guarda
    el resultado de un paso, que es la entrada del siguiente. No lee el reloj
    ni ningún dato fuera de `ctx` y de las tablas de este módulo: mismo
    contexto, mismo resultado.

    Limitación: la firma es fija (la comparten los tres paradigmas) y no hay
    forma de pasarle otras tablas de reglas o de promociones. Siempre usa
    DISPARADORES, REGLAS_BASE, MODIFICADORES, PROMOCIONES y FRAGMENTOS tal como
    están definidas en este archivo.
    """
    # Las señales se calculan una vez y alimentan todos los pasos.
    senales = calcular_senales(ctx)

    # Paso 1: si ninguna vía de disparo se cumple, no hay carrito.
    if not se_dispara(senales):
        return NO_DISPARADO

    # Pasos 2, 3 y 4.1: disponibles -> puntuados -> ordenados.
    candidatos = ordenar(puntuar(disponibles(senales)))

    # Paso 4.2: reduce de selección con los topes y el presupuesto del contexto.
    seleccion = seleccionar(
        candidatos,
        reductor_seleccion(ctx.max_items, ctx.max_por_categoria, ctx.cliente.presupuesto),
    )

    # Paso 5: reduce de promociones sobre la selección final. Con una selección
    # vacía ninguna condición se cumple, así que no hace falta un caso aparte.
    promos = aplicar_promociones(seleccion)

    # Pasos 4.3 y 6: NO_DISPARADO si no quedó ninguna línea; si no, el resultado
    # con sus motivos.
    return construir_resultado(seleccion, promos, ctx.evento)


# ==========================================================================
# MODALIDAD INTERACTIVA: ajustar_carrito (docs/especificacion_interactiva_v2.md)
# ==========================================================================
# El cliente modifica la propuesta con una lista ordenada de ajustes. Igual que
# la selección y las promociones, es un `reduce`: un estado inmutable
# (líneas, rechazos, descartados) pasa por una función pura, un ajuste a la vez.
# `armar_carrito` no cambia: todo lo de esta sección está debajo de ella, para
# no mover ninguna línea que citen las pruebas existentes. Por eso los tipos
# nuevos se importan aquí y no en el encabezado.

from dataclasses import replace  # noqa: E402  (construye una copia con campos cambiados)

from ..comun.modelos import Ajuste, ResultadoAjuste, Sugerencia  # noqa: E402

PREFIJO_COMPLEMENTO = "complemento:"   # etiqueta con que un producto declara un complemento (3.5)


@dataclass(frozen=True)
class EstadoAjuste:
    """El estado que viaja por el `reduce` de los ajustes.

    `lineas` y `rechazos` son tuplas porque su orden es parte del resultado.
    `descartados` es un frozenset porque solo se consulta por pertenencia: por
    eso el orden de los `descartar` no importa (3.6), y su orden de iteración
    nunca llega al resultado.
    """

    lineas: tuple[LineaCarrito, ...]
    rechazos: tuple[str, ...]
    descartados: frozenset[str]


@dataclass(frozen=True)
class Intento:
    """Lo que necesita una comprobación para decidir si un ajuste se acepta.

    Agrupa los datos en un solo valor para que todas las comprobaciones tengan
    la misma firma (Intento -> mensaje o None) y puedan vivir en una tabla.
    `producto` es None si el SKU no existe en el catálogo.
    """

    ctx: Contexto
    lineas: tuple[LineaCarrito, ...]
    sku: str
    cantidad: int
    producto: Producto | None


Comprobacion = Callable[[Intento], "str | None"]


# --------------------------------------------------------------------------
# Lecturas sobre las líneas (todas puras; ninguna modifica la tupla recibida)
# --------------------------------------------------------------------------

def indice_catalogo(catalogo: tuple[Producto, ...]) -> Mapping[str, Producto]:
    """Índice de solo lectura SKU -> Producto. Los SKU son únicos (decisión B)."""
    return MappingProxyType({p.sku: p for p in catalogo})


def subtotal_de(lineas: tuple[LineaCarrito, ...]) -> int:
    """Suma de precio_unitario * cantidad de las líneas, antes de descuentos."""
    return sum(l.precio_unitario * l.cantidad for l in lineas)


def linea_de(lineas: tuple[LineaCarrito, ...], sku: str) -> LineaCarrito | None:
    """La línea de un SKU, o None si no está en el carrito."""
    return next((l for l in lineas if l.sku == sku), None)


def complementos_de(producto: Producto) -> tuple[str, ...]:
    """Los SKU que un producto declara como complemento, en el orden de sus etiquetas."""
    return tuple(e[len(PREFIJO_COMPLEMENTO):] for e in producto.etiquetas
                 if e.startswith(PREFIJO_COMPLEMENTO))


def lineas_de_categoria(intento: Intento) -> int:
    """Cuántas líneas actuales son de la categoría del producto del intento.

    La categoría de cada línea se lee del catálogo de `ctx`, no de la línea
    (LineaCarrito no la guarda).
    """
    productos = indice_catalogo(intento.ctx.catalogo)
    return sum(1 for l in intento.lineas
               if l.sku in productos
               and productos[l.sku].categoria == intento.producto.categoria)


def primer_rechazo(comprobaciones: tuple[Comprobacion, ...], intento: Intento) -> str | None:
    """El mensaje de la PRIMERA comprobación que falla, o None si pasan todas.

    Función de ORDEN SUPERIOR: recibe las comprobaciones como datos. El
    generador es perezoso y `next` se detiene en el primer mensaje, así que se
    respeta el orden de la especificación y no se evalúa ninguna comprobación
    posterior (alguna supone que las anteriores pasaron).
    """
    return next((m for m in (c(intento) for c in comprobaciones) if m is not None), None)


# --------------------------------------------------------------------------
# Tablas de comprobaciones (secciones 3.1, 3.2 y 3.3, en su orden)
# --------------------------------------------------------------------------
# Cada fila es una función pura Intento -> mensaje o None. Los textos son los
# exactos de la especificación. Las de tope de ítems, de categoría y de
# presupuesto DUPLICAN las del paso 4 (`reductor_seleccion`): no se reutiliza
# aquel `paso` porque no dice por qué rechaza y porque el orden de 3.3 es otro
# (el stock se mira antes que los topes).

def _no_esta(accion: str) -> Comprobacion:
    """Fábrica (ORDEN SUPERIOR): rechaza si el SKU no está en las líneas."""
    return lambda i: (None if linea_de(i.lineas, i.sku) is not None
                      else f"{accion} {i.sku}: el producto no está en el carrito")


def _cantidad_minima(accion: str) -> Comprobacion:
    """Fábrica: rechaza una cantidad menor que 1."""
    return lambda i: (None if i.cantidad >= 1
                      else f"{accion} {i.sku}: la cantidad debe ser al menos 1")


def _stock(accion: str) -> Comprobacion:
    """Fábrica: rechaza una cantidad mayor que el stock del catálogo."""
    return lambda i: (None if i.cantidad <= i.producto.stock
                      else f"{accion} {i.sku}: la cantidad {i.cantidad} supera el stock "
                           f"({i.producto.stock})")


def _subtotal_cambiado(i: Intento) -> int:
    """Subtotal si la línea del SKU pasara a la cantidad del intento."""
    return subtotal_de(tuple(replace(l, cantidad=i.cantidad) if l.sku == i.sku else l
                             for l in i.lineas))


def _subtotal_agregado(i: Intento) -> int:
    """Subtotal si se agregara el producto del intento con su cantidad."""
    return subtotal_de(i.lineas) + i.producto.precio * i.cantidad


def _presupuesto(accion: str, nuevo_subtotal: Callable[[Intento], int]) -> Comprobacion:
    """Fábrica: rechaza si el subtotal resultante supera el presupuesto (> estricto)."""
    def comprobar(i: Intento) -> str | None:
        nuevo = nuevo_subtotal(i)
        presupuesto = i.ctx.cliente.presupuesto
        return (None if nuevo <= presupuesto
                else f"{accion} {i.sku}: el subtotal {nuevo} supera el presupuesto ({presupuesto})")
    return comprobar


def _existe(i: Intento) -> str | None:
    return (None if i.producto is not None
            else f"agregar {i.sku}: el producto no existe en el catálogo")


def _ya_esta(i: Intento) -> str | None:
    return (None if linea_de(i.lineas, i.sku) is None
            else f"agregar {i.sku}: el producto ya está en el carrito")


def _tope_items(i: Intento) -> str | None:
    # >= como en la decisión I: "ya hay al menos ese número de líneas".
    return (None if len(i.lineas) < i.ctx.max_items
            else f"agregar {i.sku}: el carrito ya tiene el máximo de productos "
                 f"({i.ctx.max_items})")


def _tope_categoria(i: Intento) -> str | None:
    return (None if lineas_de_categoria(i) < i.ctx.max_por_categoria
            else f"agregar {i.sku}: la categoría {i.producto.categoria} ya tiene el máximo "
                 f"de productos ({i.ctx.max_por_categoria})")


COMPROBACIONES_QUITAR: tuple[Comprobacion, ...] = (_no_esta("quitar"),)

COMPROBACIONES_CAMBIAR: tuple[Comprobacion, ...] = (
    _no_esta("cambiar"),
    _cantidad_minima("cambiar"),
    _stock("cambiar"),
    _presupuesto("cambiar", _subtotal_cambiado),
)

COMPROBACIONES_AGREGAR: tuple[Comprobacion, ...] = (
    _existe,                                   # 1
    _ya_esta,                                  # 2
    _cantidad_minima("agregar"),               # 3
    _stock("agregar"),                         # 4
    _tope_items,                               # 5
    _tope_categoria,                           # 6
    _presupuesto("agregar", _subtotal_agregado),   # 7
)

# Las comprobaciones 4 a 7 de agregar, que la sección 3.5 exige para sugerir.
# Es un corte de la MISMA tupla: si cambia una regla de agregar, cambia aquí.
COMPROBACIONES_SUGERIBLE: tuple[Comprobacion, ...] = COMPROBACIONES_AGREGAR[3:7]


# --------------------------------------------------------------------------
# Las cuatro acciones: (estado, ajuste, productos) -> estado nuevo
# --------------------------------------------------------------------------

def _intento(ctx: Contexto, productos: Mapping[str, Producto], estado: EstadoAjuste,
             ajuste: Ajuste, cantidad: int) -> Intento:
    return Intento(ctx=ctx, lineas=estado.lineas, sku=ajuste.sku, cantidad=cantidad,
                   producto=productos.get(ajuste.sku))


def rechazar(estado: EstadoAjuste, mensaje: str) -> EstadoAjuste:
    """Un estado nuevo con las mismas líneas y un rechazo más AL FINAL (orden de llegada)."""
    return replace(estado, rechazos=estado.rechazos + (mensaje,))


def motivo_agregado(lineas: tuple[LineaCarrito, ...], productos: Mapping[str, Producto],
                    sku: str) -> str:
    """Motivo de una línea agregada (3.3.8 y decisión R).

    `complemento de {origen}` con la PRIMERA línea actual que pide el SKU; si
    ninguna lo pide, `agregado por el cliente`. No mira los descartados (3.6).
    """
    origen = next((l.sku for l in lineas
                   if l.sku in productos and sku in complementos_de(productos[l.sku])), None)
    return "agregado por el cliente" if origen is None else f"complemento de {origen}"


def aplicar_quitar(ctx, productos, estado: EstadoAjuste, ajuste: Ajuste) -> EstadoAjuste:
    """3.1: saca la línea; las demás conservan su orden (comprehension que filtra)."""
    mensaje = primer_rechazo(COMPROBACIONES_QUITAR, _intento(ctx, productos, estado, ajuste, 0))
    if mensaje is not None:
        return rechazar(estado, mensaje)
    return replace(estado, lineas=tuple(l for l in estado.lineas if l.sku != ajuste.sku))


def aplicar_cambiar(ctx, productos, estado: EstadoAjuste, ajuste: Ajuste) -> EstadoAjuste:
    """3.2: la línea queda con la cantidad nueva, en su misma posición."""
    intento = _intento(ctx, productos, estado, ajuste, ajuste.cantidad)
    mensaje = primer_rechazo(COMPROBACIONES_CAMBIAR, intento)
    if mensaje is not None:
        return rechazar(estado, mensaje)
    return replace(estado, lineas=tuple(
        replace(l, cantidad=ajuste.cantidad) if l.sku == ajuste.sku else l
        for l in estado.lineas))


def aplicar_agregar(ctx, productos, estado: EstadoAjuste, ajuste: Ajuste) -> EstadoAjuste:
    """3.3: una línea nueva AL FINAL, con el precio del catálogo y su motivo."""
    cantidad = 1 if ajuste.cantidad is None else ajuste.cantidad
    mensaje = primer_rechazo(COMPROBACIONES_AGREGAR,
                             _intento(ctx, productos, estado, ajuste, cantidad))
    if mensaje is not None:
        return rechazar(estado, mensaje)
    producto = productos[ajuste.sku]
    nueva = LineaCarrito(sku=producto.sku, cantidad=cantidad, precio_unitario=producto.precio,
                         motivo=motivo_agregado(estado.lineas, productos, producto.sku))
    return replace(estado, lineas=estado.lineas + (nueva,))


def aplicar_descartar(ctx, productos, estado: EstadoAjuste, ajuste: Ajuste) -> EstadoAjuste:
    """3.6: se acepta siempre; solo agrega el SKU al conjunto (nuevo) de descartados."""
    return replace(estado, descartados=estado.descartados | {ajuste.sku})


# Tabla acción -> función, de solo lectura. Una acción desconocida es una
# precondición (decisión P): la búsqueda lanza KeyError y no se valida.
ACCIONES: Mapping[str, Callable[..., EstadoAjuste]] = MappingProxyType({
    "quitar": aplicar_quitar,
    "cambiar": aplicar_cambiar,
    "agregar": aplicar_agregar,
    "descartar": aplicar_descartar,
})


def reductor_ajustes(ctx: Contexto) -> Callable[[EstadoAjuste, Ajuste], EstadoAjuste]:
    """Función de ORDEN SUPERIOR: fabrica el paso del `reduce` de los ajustes.

    Captura el contexto y un índice de solo lectura del catálogo, y despacha
    cada ajuste a su función por la tabla ACCIONES.
    """
    productos = indice_catalogo(ctx.catalogo)

    def paso(estado: EstadoAjuste, ajuste: Ajuste) -> EstadoAjuste:
        return ACCIONES[ajuste.accion](ctx, productos, estado, ajuste)

    return paso


# --------------------------------------------------------------------------
# Después de los ajustes: sugerencias y promociones
# --------------------------------------------------------------------------

def sugerencias_de(ctx: Contexto, estado: EstadoAjuste) -> tuple[Sugerencia, ...]:
    """3.5: complementos que se podrían agregar, en orden de línea y de etiqueta.

    La comprehension recorre los pares (línea, SKU pedido) en orden y filtra
    los que ya están, no existen, fueron descartados o no pasarían las
    comprobaciones 4 a 7 de agregar con cantidad 1. La deduplicación se queda
    con la PRIMERA aparición mirando el prefijo de la tupla: no se modifica
    nada para recordar lo ya visto. Los filtros no dependen del origen, así que
    filtrar antes o después de deduplicar da lo mismo.
    """
    productos = indice_catalogo(ctx.catalogo)
    pedidos = tuple(
        Sugerencia(sku=x, origen=l.sku)
        for l in estado.lineas if l.sku in productos
        for x in complementos_de(productos[l.sku])
        if linea_de(estado.lineas, x) is None
        and x in productos
        and x not in estado.descartados
        and primer_rechazo(COMPROBACIONES_SUGERIBLE,
                           Intento(ctx, estado.lineas, x, 1, productos[x])) is None
    )
    return tuple(s for i, s in enumerate(pedidos)
                 if s.sku not in frozenset(p.sku for p in pedidos[:i]))


def seleccion_de_lineas(ctx: Contexto, lineas: tuple[LineaCarrito, ...]) -> EstadoSeleccion:
    """Las líneas finales como un EstadoSeleccion, para reutilizar el paso 5.

    Cada línea lleva las Senales de su SKU calculadas con `ctx` (sección 3.4):
    así "de reposición" y "de evento" salen de las definiciones de la sección 3
    del documento principal, NUNCA del texto del motivo. El puntaje se deja en
    0 porque las promociones no lo leen (el comentario de Candidato dice que es
    mayor que 0: aquí no lo es). `por_categoria` se calcula con la misma función
    del paso 4, aunque las promociones tampoco lo leen.
    """
    senales = MappingProxyType({s.producto.sku: s for s in calcular_senales(ctx)})
    elegidos = tuple(Candidato(senales=senales[l.sku], puntaje=0, cantidad=l.cantidad)
                     for l in lineas)
    return EstadoSeleccion(
        elegidos=elegidos,
        subtotal=subtotal_de(lineas),
        por_categoria=reduce(lambda pc, c: con_una_linea_mas(pc, c.senales.producto.categoria),
                             elegidos, ()),
    )


def carrito_final(ctx: Contexto, lineas: tuple[LineaCarrito, ...]) -> ResultadoCarrito:
    """Aplica de nuevo el paso 5 (el mismo `reduce` y la misma tabla PROMOCIONES).

    Sin líneas es NO_DISPARADO; con líneas, `disparado` es verdadero aunque la
    propuesta no lo fuera (3.4). Las líneas conservan su motivo: por eso no se
    reutiliza `construir_resultado`, que los recalcula.
    """
    if not lineas:
        return NO_DISPARADO
    seleccion = seleccion_de_lineas(ctx, lineas)
    promos = aplicar_promociones(seleccion)
    return ResultadoCarrito(
        disparado=True,
        lineas=lineas,
        subtotal=seleccion.subtotal,
        descuento=promos.descuento,
        total=seleccion.subtotal - promos.descuento,
        promociones=promos.nombres,
    )


def ajustar_carrito(ctx: Contexto, propuesta: ResultadoCarrito,
                    ajustes: tuple[Ajuste, ...]) -> ResultadoAjuste:
    """Punto de entrada de la modalidad interactiva. Misma firma en los tres paradigmas.

    Composición: un `reduce` de los ajustes desde las líneas de la propuesta,
    y del estado final se derivan el carrito (con el paso 5) y las sugerencias.
    `propuesta` debe venir de armar_carrito(ctx) (decisión N, no se valida).
    """
    inicial = EstadoAjuste(lineas=propuesta.lineas, rechazos=(), descartados=frozenset())
    final = reduce(reductor_ajustes(ctx), ajustes, inicial)
    return ResultadoAjuste(
        carrito=carrito_final(ctx, final.lineas),
        rechazos=final.rechazos,
        sugerencias=sugerencias_de(ctx, final),
    )
