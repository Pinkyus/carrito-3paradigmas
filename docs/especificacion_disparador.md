# Especificación del componente: carrito de reposición por evento o estado

Este documento es el contexto que se le entrega al agente de IA en **cada** prompt de las tres versiones. Fija las reglas con la
precisión necesaria para que las tres implementaciones produzcan exactamente el mismo carrito. Las firmas y los tipos de entrada y
salida están en `fase2/src/comun/modelos.py`; los datos de prueba, en `fase2/src/comun/datos_prueba.py`.

> **Regla de lectura.** Si una regla de abajo y lo que produce el código no coinciden, el código está mal hasta demostrar lo contrario.
> Si una regla es ambigua, se corrige aquí primero y después en las tres versiones.

---

## 1. Qué hace

Dado un `Contexto` (fecha, cliente con su historial, catálogo con stock, un evento opcional y los topes del carrito), decide si
corresponde armar un carrito sugerido y, si corresponde, lo arma, le aplica promociones y explica por qué cada producto está ahí.

Se dispara por dos vías que pueden darse juntas:

- **Por evento:** una ocasión (por ejemplo `"navidad"`) coincide con productos etiquetados para ella.
- **Por estado:** el cliente tiene un producto recurrente cuyo ciclo de recompra venció y ese producto está en stock. Combina tres
  fuentes de estado: el historial del cliente, el inventario y las etiquetas del catálogo.

La función tiene la misma firma en los tres paradigmas:

```python
armar_carrito(ctx: Contexto) -> ResultadoCarrito
```

## 2. Constantes

| Constante | Valor | Significado |
|---|---|---|
| `CICLO_DIAS` | 30 | Días desde la última compra a partir de los cuales un producto recurrente se considera **vencido** |
| `PROXIMO_DIAS` | 24 | Desde aquí y antes del ciclo, un producto recurrente está **próximo a vencer** |
| `RECENCIA_DIAS` | 14 | Una compra más reciente que esto penaliza repetir el producto |
| `STOCK_BAJO` | 6 | Con este stock o menos, quedan "últimas unidades" |
| `UMBRAL_ENVIO` | 25000 | Monto desde el cual se bonifica el envío |
| `DESCUENTO_ENVIO` | 3990 | Valor del envío bonificado |
| `PCT_PACK` | 5 | Porcentaje del pack de reposición |
| `PCT_EVENTO` | 10 | Porcentaje del descuento por evento |

Todos los montos son enteros en pesos chilenos. **Los porcentajes se calculan con división entera**: `base * pct // 100`. Nada de
flotantes: es lo que permite que las tres versiones coincidan exactamente.

## 3. Definiciones previas

- **Disponible:** producto con `stock > 0`.
- **Compra válida:** una `Compra` con fecha menor o igual a `ctx.fecha`. Una compra con fecha posterior es un dato inválido y se
  **ignora por completo**: no cuenta como última compra, ni para las categorías del historial, ni penaliza.
- **Última compra de un SKU:** la `Compra` válida de ese SKU con la fecha más reciente en `cliente.historial`. Si hay dos con la misma
  fecha más reciente, gana **la que aparece más tarde en el historial**.
- **`dias(sku)`:** `(ctx.fecha - fecha de la última compra del sku).days`. Si el SKU nunca se compró, no existe.
- **Recurrente:** producto con la etiqueta `"recurrente"`.
- **Vencido:** recurrente con `dias(sku)` definido y `>= 30`.
- **Próximo:** recurrente con `dias(sku)` definido y `24 <= dias < 30`.
- **De evento:** `ctx.evento` no es `None` y está entre las `etiquetas` del producto.
- **Categorías del historial:** las categorías de los SKU comprados que existen en el catálogo (con o sin stock).
- **Línea de reposición:** una línea cuyo producto es vencido o próximo.

**Precondición:** el catálogo no tiene SKU repetidos. No se valida ni se trata ese caso.

## 4. Los seis pasos

### Paso 1 — Disparador

Se dispara si ocurre **al menos una** de estas condiciones. Si no ocurre ninguna, devuelve `NO_DISPARADO` y termina.

1. **Estado:** existe un producto **disponible** y **vencido**.
2. **Evento:** `ctx.evento` no es `None` y existe un producto **disponible** de ese evento.

Un producto "próximo" **no** dispara por sí solo; solo sube de puntaje si el carrito se dispara por otra razón.

### Paso 2 — Candidatos

Los productos disponibles del catálogo.

### Paso 3 — Puntuación

Cada candidato recibe un puntaje en dos etapas.

**Puntaje base** (se suman los que apliquen):

| Criterio | Puntos |
|---|---|
| Vencido | +40 |
| Próximo | +20 |
| De evento | +25 |
| Su categoría está en las del historial | +15 |

Si el puntaje base es 0, el producto **queda fuera**: no tiene ninguna razón para estar en el carrito.

**Modificadores** (solo para los que tienen puntaje base mayor que 0):

| Criterio | Puntos |
|---|---|
| Stock menor o igual a 6 | +10 |
| Comprado hace menos de 14 días | −20 |

Si el puntaje final es menor o igual a 0, el producto queda fuera. Que el stock bajo sea solo un modificador y no una razón propia
es deliberado: sin esa condición, cualquier producto escaso entra al carrito aunque no tenga relación con el cliente.

### Paso 4 — Selección con restricciones

1. Ordenar los candidatos por **puntaje descendente**, luego **precio ascendente**, luego **SKU ascendente**. El orden total
   evita que el resultado dependa del orden del catálogo.
2. Recorrerlos en ese orden, con subtotal en 0, sin líneas y un contador de líneas por categoría. Para cada candidato:
   1. Si ya hay `ctx.max_items` líneas, **terminar** el recorrido.
   2. Calcular la **cantidad**: si es vencido o próximo, `min(cantidad de su última compra, stock)`; en otro caso, `1`.
   3. Si su categoría ya tiene `ctx.max_por_categoria` líneas, **saltarlo** y seguir con el siguiente.
   4. Si `subtotal + precio * cantidad > cliente.presupuesto`, **saltarlo** y seguir con el siguiente.
   5. En otro caso, agregarlo y sumar al subtotal y al contador de su categoría.
3. Si no quedó ninguna línea, devolver `NO_DISPARADO`.

Se **salta**, no se corta, cuando un producto no cabe en el presupuesto: uno más barato que venga después todavía puede entrar.

### Paso 5 — Promociones

Se aplican **en este orden**, acumulando el descuento. Cada una agrega su nombre a `promociones` si se aplicó.

| Orden | Nombre | Condición | Descuento |
|---|---|---|---|
| 1 | `pack-reposicion` | Hay al menos 2 líneas de reposición | `PCT_PACK` % del subtotal de esas líneas, calculado **una sola vez** sobre la suma (no línea por línea) |
| 2 | `descuento-evento` | Hay `ctx.evento` y al menos 1 línea de ese evento | `PCT_EVENTO` % del subtotal de esas líneas, calculado **una sola vez** sobre la suma |
| 3 | `envio-gratis` | `subtotal - descuento acumulado >= UMBRAL_ENVIO` | `DESCUENTO_ENVIO` fijo |

La tercera depende de las dos anteriores, y por eso el orden es parte de la regla. Una línea puede pertenecer a dos grupos (por
ejemplo, un producto vencido que además es de evento) y entonces entra en ambos descuentos.

`total = subtotal - descuento`.

### Paso 6 — Explicación

El `motivo` de cada línea junta, **en este orden** y separados por `" · "` (espacio, punto medio, espacio), los textos que apliquen:

| Condición | Texto exacto |
|---|---|
| Vencido | `reposición: última compra hace {dias} días` |
| Próximo | `reposición próxima: última compra hace {dias} días` |
| De evento | `evento: {evento}` |
| Categoría en el historial | `afín a tu historial: {categoria}` |
| Stock menor o igual a 6 | `últimas unidades: quedan {stock}` |

Los textos deben coincidir carácter por carácter, porque `ResultadoCarrito.clave()` compara los motivos y el test de equivalencia
falla ante cualquier diferencia.

## 5. Invariantes

Se verifican en `fase2/tests/test_equivalencia.py` y deben cumplirse en cualquier caso:

- No hay SKU repetidos.
- Hay como máximo `ctx.max_items` líneas.
- `subtotal - descuento == total`.
- `total <= cliente.presupuesto`.
- Toda línea tiene motivo, es de un producto disponible y su cantidad no supera el stock.
- Si `disparado` es falso, no hay líneas y el total es 0.
- Dos ejecuciones con el mismo contexto dan el mismo resultado.

## 6. Casos de aceptación

Resultados esperados para los casos de `datos_prueba.py` (fechas en el contexto; presupuesto del cliente en la columna 2).

| # | Caso | Pres. | Resultado esperado |
|---|---|---|---|
| 0 | reposición cliente recurrente (15-sep) | 45000 | Dispara por estado. `FIL-001` ×2 a 2490: *reposición: última compra hace 65 días · afín a tu historial: despensa*. `CAF-001` ×1 a 12990: *reposición próxima: última compra hace 26 días · afín a tu historial: despensa*. Subtotal 17970, descuento 898 (`pack-reposicion`), total **17072**. |
| 1 | evento navidad con historial (10-dic) | 45000 | Dispara por ambas vías. `FIL-001` ×2 (151 días), `CAF-001` ×1 (112 días), `CHO-001` ×1 y `PAN-001` ×1 (*evento: navidad*). Subtotal 28750, descuento 5966 (`pack-reposicion` 898, `descuento-evento` 1078, `envio-gratis` 3990), total **22784**. |
| 2 | sin historial ni evento | 30000 | `NO_DISPARADO`. |
| 3 | evento navidad, presupuesto 2000 | 2000 | `NO_DISPARADO`: dispara, pero ningún producto cabe. |
| 4 | catálogo vacío | 45000 | `NO_DISPARADO`. |
| 5 | compra reciente (café hace 5 días) | 45000 | Dispara por estado. `FIL-001` ×2 y `MER-001` ×1. `CAF-001` queda fuera por la penalización de recencia. Subtotal y total **8470**, sin promociones. |
| 6 | tope de ítems en 1 | 45000 | Solo `FIL-001` ×2. Total **4980**. |
| 7 | descuento sobre la suma, no por línea | 45000 | Dispara por estado. `CAF-002` ×1 a 4990 y `TE-001` ×1 a 5490, ambos *reposición: última compra hace 76 días · afín a tu historial: despensa*. Subtotal 10480, descuento **524** (`pack-reposicion`), total **9956**. Calculado por línea daría 523. |
| 8 | dos compras del mismo SKU el mismo día | 45000 | Dispara por estado. `FIL-001` ×**3** (gana la última del historial, que compró 3; si ganara la primera sería ×1) y `MER-001` ×1. Subtotal y total **10960**, sin promociones. |
| 9 | compra con fecha futura | 45000 | Dispara por estado, porque la compra de `CAF-001` del 20-sep se ignora y queda la del 1-jul (76 días). `CAF-001` ×1 y `FIL-001` ×1. Subtotal y total **15480**, sin promociones. Si la compra futura se tomara como la última, el carrito ni se dispararía. |

Qué ejercita cada caso: el 0 usa la señal "próximo" y una promoción; el 1 las tres promociones y el límite por categoría; el 2, 3 y 4
las salidas sin carrito; el 5 la penalización de recencia; el 6 el tope de ítems; el 7 distingue calcular el porcentaje sobre la suma
de las líneas de calcularlo línea por línea, que los otros casos no distinguen.

Los resultados de estos casos están codificados en `fase2/tests/test_casos_esperados.py`, que prueba cada versión por separado
(`cd fase2 && pytest tests/test_casos_esperados.py -v`). No hace falta que las otras versiones existan para verificar una.

> Estos resultados salen de un borrador de referencia que escribí fuera del repositorio, solo para comprobar que las reglas son
> consistentes entre sí. No es código del proyecto. Si una versión generada por la IA difiere, verifiquen contra las reglas de la
> sección 4 antes de decidir cuál está equivocada: puede ser el código o puede ser este documento.

## 7. Dónde cada paradigma tiene que decidir algo distinto

Estas son las tensiones de diseño que hacen que las tres versiones no sean copias. Son lo que hay que analizar en el informe.

| Paso | Imperativo | Orientado a objetos | Funcional |
|---|---|---|---|
| 1. Disparador | Cadena de condicionales sobre el contexto | Un objeto por vía (estado, evento) con el mismo mensaje `aplica` | Predicados pequeños combinados con `any` |
| 3. Puntuación | Bucle que acumula puntos en una variable | Un `Criterio` por regla (`CriterioVencido`, `CriterioProximo`, `CriterioEvento`, `CriterioAfinidad`, `ModificadorStockBajo` y `ModificadorRecencia`), sumados por polimorfismo | Suma de funciones puras con `sum` y comprehensions |
| 4. Selección | `continue` y `break` sobre un carrito mutable | Objetos `Restriccion` (`TopeDeItems`, `TopePorCategoria` y `TopeDePresupuesto`) que consultan al `CarritoEnConstruccion` | Un `reduce` sobre un estado inmutable `(líneas, subtotal, contador)`; `takewhile` no sirve, porque salta en vez de cortar |
| 5. Promociones | `if` secuenciales sobre el descuento acumulado | Una subclase de `Promocion` por regla | `reduce` sobre la lista de promociones, pasando el estado a la siguiente |
| 6. Explicación | Se arma el texto mientras se agrega la línea | Cada regla aporta su fragmento | Se deriva del estado final, sin guardarlo en ningún lado |

El paso 4 es el más revelador: las restricciones de saltar-sin-cortar obligan a la versión funcional a llevar un estado a través
del recorrido, y ahí es donde la diferencia con las otras dos deja de ser cosmética.

## 8. Decisiones ya cerradas

Surgieron de las ambigüedades que detectó el agente en `P-IMP-01` y se resolvieron en `P-IMP-02`.

| | Decisión |
|---|---|
| A | Con dos compras del mismo SKU en la misma fecha más reciente, gana la última del historial. |
| B | El catálogo no tiene SKU duplicados; es una precondición y no se valida. |
| C | Una compra con fecha posterior a `ctx.fecha` es un dato inválido: se ignora y no penaliza. |
| D | Los porcentajes se calculan sobre la suma de los subtotales y se dividen una sola vez. |
| E | El ordenamiento del paso 4 puede usar `sort` en el lugar con una clave; no hace falta escribirlo a mano. Es una decisión de implementación de la versión imperativa y no cambia el resultado. |
| F | Las cantidades de compra y los precios son positivos (`cantidad >= 1`). Es una precondición y no se valida. |
| G | Una promoción se aplica cuando se cumple su **condición**, aunque su descuento resulte 0: el nombre se agrega a `promociones` igual. La condición decide, no el monto. |
| H | El evento se compara literalmente con las etiquetas. No hay un conjunto de eventos permitidos: si `ctx.evento` coincide con una etiqueta de otro uso (por ejemplo `"recurrente"`), esos productos cuentan como de evento. |
| I | Los topes `max_items` y `max_por_categoria` son enteros mayores o iguales que 0 (precondición, no se valida). La comparación es "ya hay **al menos** ese número de líneas" (`>=`): con 0 no entra ninguna línea. |
| J | El disparo y la selección son independientes. El carrito puede no contener el producto que lo disparó (por ejemplo, el vencido no cabe en el presupuesto y entra solo uno afín). Solo es `NO_DISPARADO` si no queda ninguna línea. |
| K | El paso 4 puede implementarse recorriendo todos los candidatos aunque el carrito ya esté lleno (por ejemplo, con un `reduce` que devuelve el estado sin cambios): es una decisión de implementación que no altera el resultado. |

Las decisiones I, J y K surgieron en el diseño de la versión funcional; las versiones imperativa y orientada a objetos ya las cumplían (comprobado ejecutándolas). Desde el 14-nov tienen prueba propia en `fase2/tests/test_decisiones.py`, parametrizada sobre las tres versiones y con los valores calculados a mano por el agente funcional: I con los topes en 0, J con el vencido que no cabe en el presupuesto, y K con el caso 1 y `max_items` 2 y 3. Las propuso el asistente de organización, y las pruebas no son una fuente independiente de la especificación.

Las decisiones F, G y H surgieron en el diseño de la versión orientada a objetos. La versión imperativa ya se comportaba así (G y H comprobadas ejecutándola), de modo que no cambia ningún resultado esperado. G y H tienen prueba propia en `fase2/tests/test_decisiones.py` (desde el 14-nov). **La decisión F (cantidades y precios positivos) sigue sin prueba propia**: es una precondición que no se valida, y las tres versiones se comportan distinto ante datos inválidos (por ejemplo, un SKU repetido que llega a entrar dos veces al carrito lanza `ValueError` en la versión OO y se acepta en la funcional).

## 9. Contrato con la tienda (Shopify)

Fijado antes de generar el código de las tres versiones, para no cambiar el contrato compartido después. Detalle en `docs/mapeo_shopify.md`.

| Tema | Decisión |
|---|---|
| Identificador de variante | `Producto` tiene un campo opcional `variant_id`. Las tres versiones **no lo usan**: solo lo lee la integración para crear el borrador de pedido |
| Presupuesto | Es una **entrada** del contexto (`cliente.presupuesto`); Shopify no lo provee. La integración lo recibe como parámetro o lo toma de una configuración |
| Historial | Las reglas suponen que el historial trae las compras de **todo el período**. Con los permisos por defecto Shopify solo entrega 60 días; si no se obtiene `read_all_orders`, la integración entrega ese historial acotado y los resultados dependen de él. La lógica del componente no cambia |
| Variantes sin SKU | La integración las descarta; el componente nunca recibe un producto sin SKU |

## 10. Decisiones que quedan abiertas al equipo

1. **Los valores numéricos son propuestos.** Cambiar un umbral o un porcentaje es válido, pero obliga a recalcular la tabla de la
   sección 6.
2. **Cómo llega el evento desde la tienda.** Aquí `evento` es un texto en el `Contexto`. Qué evento real de la plataforma lo produce
   (carrito abandonado, fecha del calendario, otro) se decide con la documentación de la API, y lo traduce `comun/tienda_api.py`.
3. **Si se quiere agregar "margen" como criterio.** Se descartó porque el modelo `Producto` no tiene costo. Agregarlo exige ampliar
   `modelos.py` y la API.
4. **Cambio respecto de la propuesta inicial del plan.** La "ventana estacional" ya no es una condición aparte: se modela como el
   evento. El estado queda definido por historial, inventario y etiquetas del catálogo.
