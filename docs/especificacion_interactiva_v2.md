# Especificación de la modalidad interactiva, versión 2: ajustes y complementos

> **Estado (23-nov-2026):** implementada en las tres versiones (`ajustar_carrito`) y en `fase2/interactivo.py`. Es la versión vigente; la versión 1
> (`especificacion_interactiva.md`) quedó descartada. Las dudas de implementación que surgieron están en la decisión P.

Reemplaza a `docs/especificacion_interactiva.md` (versión 1) si el equipo la aprueba; hasta entonces la versión 1 sigue siendo la
alternativa más simple. Complementa a `docs/especificacion_disparador.md`, que sigue siendo la fuente de verdad del carrito
automático (`armar_carrito` no cambia). Estado: borrador del asistente de organización; ningún agente lo ha usado y los resultados
de la sección 7 los calculó el asistente con un script aparte (no es código del proyecto).

> **Regla de lectura.** Igual que en el documento principal: si una regla y el código no coinciden, el código está mal hasta
> demostrar lo contrario. Si una regla es ambigua, se corrige aquí primero y después en las tres versiones.

## 1. Qué hace

Después de la propuesta automática, el cliente la modifica con una lista ordenada de ajustes. Hay cuatro acciones:

- **quitar** una línea del carrito;
- **cambiar** la cantidad de una línea;
- **agregar** un producto del catálogo;
- **descartar** una sugerencia (para que no vuelva a aparecer).

El sistema, a su vez, **sugiere complementos**: si el carrito tiene un producto que declara un complemento (por ejemplo, una
cafetera que pide café) y ese complemento no está en el carrito, lo propone. En la pantalla cada sugerencia se acepta con un ✔
(que produce un `agregar`) o se rechaza con una ✘ (que produce un `descartar`).

```python
ajustar_carrito(ctx: Contexto, propuesta: ResultadoCarrito, ajustes: tuple[Ajuste, ...]) -> ResultadoAjuste
```

La firma es la misma en los tres paradigmas y la función vive en el mismo `carrito.py` de cada versión. La propuesta puede ser
`NO_DISPARADO`: el cliente puede construir un carrito desde cero con `agregar` (decisión Q).

## 2. Tipos nuevos (van en `fase2/src/comun/modelos.py`)

```python
@dataclass(frozen=True)
class Ajuste:
    accion: str                  # "quitar", "cambiar", "agregar" o "descartar"
    sku: str
    cantidad: int | None = None  # "cambiar" la exige; en "agregar", None equivale a 1; "quitar" y "descartar" la ignoran

@dataclass(frozen=True)
class Sugerencia:
    sku: str                     # producto que se sugiere agregar (siempre con cantidad 1)
    origen: str                  # SKU de la línea que lo pide

@dataclass(frozen=True)
class ResultadoAjuste:
    carrito: ResultadoCarrito
    rechazos: tuple[str, ...] = ()           # un texto por ajuste rechazado, en el orden en que se rechazaron
    sugerencias: tuple[Sugerencia, ...] = () # sobre el carrito final, en el orden definido en 3.5
```

`ResultadoAjuste` necesita un `clave()` que combine la de `ResultadoCarrito` con los rechazos y las sugerencias **en su orden** (no se
ordenan: el orden de los ajustes y de las sugerencias es parte del comportamiento).

## 3. Reglas

Se procesan los ajustes **uno por uno, en el orden dado**, sobre las líneas actuales (al inicio, las de la propuesta; vacías si es
`NO_DISPARADO`). Cada ajuste se acepta o se rechaza entero; uno rechazado no cambia nada y el procesamiento sigue.

### 3.1 Quitar

1. El SKU no está en las líneas: rechazar con `quitar {sku}: el producto no está en el carrito`.
2. En otro caso, sacar la línea. Las demás conservan su orden.

### 3.2 Cambiar cantidad

Se comprueba **en este orden** y se rechaza con el primer mensaje que corresponda:

1. El SKU no está en las líneas: `cambiar {sku}: el producto no está en el carrito`.
2. `cantidad < 1`: `cambiar {sku}: la cantidad debe ser al menos 1`. (Para sacar un producto se usa `quitar`.)
3. `cantidad > stock` en `ctx.catalogo`: `cambiar {sku}: la cantidad {cantidad} supera el stock ({stock})`.
4. El subtotal resultante supera `ctx.cliente.presupuesto`: `cambiar {sku}: el subtotal {nuevo} supera el presupuesto ({presupuesto})`.
5. En otro caso, la línea queda con la cantidad nueva (si es igual a la actual, se acepta y no cambia nada).

### 3.3 Agregar

`cantidad` ausente equivale a 1. Se comprueba **en este orden** y se rechaza con el primer mensaje que corresponda:

1. El SKU no está en `ctx.catalogo`: `agregar {sku}: el producto no existe en el catálogo`.
2. El SKU ya está en las líneas: `agregar {sku}: el producto ya está en el carrito`. (Para modificar unidades se usa `cambiar`.)
3. `cantidad < 1`: `agregar {sku}: la cantidad debe ser al menos 1`.
4. `cantidad > stock`: `agregar {sku}: la cantidad {cantidad} supera el stock ({stock})`. Un producto sin stock se rechaza aquí.
5. Ya hay `ctx.max_items` líneas o más: `agregar {sku}: el carrito ya tiene el máximo de productos ({max_items})`.
6. La categoría del producto ya tiene `ctx.max_por_categoria` líneas o más: `agregar {sku}: la categoría {categoria} ya tiene el máximo de productos ({max_por_categoria})`.
7. `subtotal actual + precio * cantidad > presupuesto`: `agregar {sku}: el subtotal {nuevo} supera el presupuesto ({presupuesto})`.
8. En otro caso, se agrega **al final** una línea con `precio_unitario` del catálogo y este `motivo`:
   - `complemento de {origen}` si alguna línea actual pide este SKU (ver 3.5), donde `origen` es la **primera** línea, en el orden
     actual, que lo pide;
   - `agregado por el cliente` en otro caso.

Las comparaciones de topes son `>=` ("ya hay al menos ese número"), como en la decisión I.

### 3.4 Qué no cambia y qué se recalcula

- `precio_unitario` y `motivo` de las líneas existentes se conservan; el motivo no incluye la cantidad, así que sigue siendo cierto.
- Una línea agregada **no** lleva los textos de "reposición", "afín", etc. del paso 6, aunque su producto sea vencido o próximo (decisión R).
- Después de procesar todos los ajustes se aplica de nuevo el **paso 5** del documento principal sobre las líneas finales, con las
  mismas reglas, el mismo orden y la misma división entera. Qué líneas son "de reposición" y "de evento" se decide con las definiciones
  de la sección 3 del documento principal evaluadas con `ctx` y el SKU; **nunca se deduce del texto del `motivo`**. Por eso un
  producto agregado por el cliente cuenta para el pack si es vencido o próximo, y para el descuento por evento si es del evento.
- Si no quedan líneas, el carrito final es `NO_DISPARADO`. Si quedan, `disparado` es verdadero aunque la propuesta fuera
  `NO_DISPARADO`. Los rechazos se conservan en ambos casos.

### 3.5 Complementos y sugerencias

Un producto **declara** un complemento con una etiqueta de la forma `complemento:{SKU}` (por ejemplo `complemento:CAF-001`). Puede tener
varias. Son datos de la tienda, no del código, y el carrito automático las ignora (no son `"recurrente"` ni un evento).

Las sugerencias del carrito final se calculan así, recorriendo las líneas **en su orden** y, dentro de cada línea, sus etiquetas **en
su orden**:

1. Para cada etiqueta `complemento:{SKU}`, sea `X` el SKU.
2. Se **omite** si `X` ya está en las líneas, si ya se sugirió desde una línea anterior (gana el primer origen), si `X` no está en el
   catálogo o si `X` fue **descartado** por un ajuste `descartar` (sección 3.6).
3. Se **omite** si agregar `X` con cantidad 1 sería rechazado por las comprobaciones 4 a 7 de la sección 3.3 sobre las líneas finales
   (sin stock, tope de ítems, tope por categoría o presupuesto). Solo se sugiere lo que el cliente podría agregar de verdad.
4. En otro caso se agrega `Sugerencia(sku=X, origen=SKU de la línea)`.

### 3.6 Descartar una sugerencia

`descartar {sku}` marca el SKU como descartado **para el resto del procesamiento de esa lista de ajustes**. Se **acepta siempre** (no tiene
rechazos) y no cambia las líneas ni las promociones. Efectos:

- Un SKU descartado no se vuelve a sugerir (sección 3.5, paso 2), aunque su origen siga en el carrito.
- No impide agregarlo a mano: `agregar` sobre un SKU descartado se comprueba igual que cualquier otro, y si pasa, el motivo es el
  que corresponda (`complemento de {origen}` si alguna línea lo pide).
- No importa si el SKU existe, está en el carrito o fue sugerido alguna vez: se acepta igual y no tiene otro efecto.
- El orden no importa: descartar antes de que exista la sugerencia tiene el mismo efecto que descartar después.

Como `ajustar_carrito` no guarda estado entre llamadas, quien llama (el programa interactivo) conserva la lista completa de ajustes,
incluidos los `descartar`, y la entrega entera cada vez.

## 4. Decisiones nuevas

| | Decisión |
|---|---|
| L | (Cambia respecto de la versión 1.) El cliente **sí** puede agregar productos del catálogo, con las mismas restricciones que el paso 4. |
| M | Un ajuste que no se puede aplicar se rechaza con un texto, no lanza excepción. |
| N | `propuesta` debe ser lo que devolvió `armar_carrito(ctx)` con el mismo `ctx`. Precondición, no se valida. |
| O | Las promociones se calculan solo sobre el estado final; el resultado es el mismo que si se recalcularan tras cada ajuste. |
| P | Una acción distinta de `"quitar"`, `"cambiar"`, `"agregar"` y `"descartar"`, o una `cantidad` que no sea entera, es una precondición y no se valida (misma política que la decisión F). **Comprobado el 23-nov por el redactor de 5.1 y 5.2: las versiones se comportan distinto ante estos datos inválidos.** Una acción desconocida se ignora sin rechazo en la imperativa y lanza `KeyError` en la OO y en la funcional; `cambiar` sin cantidad lanza `TypeError` en las tres (comprobado el 5-dic con las tres versiones). Por eso `interactivo.py` rechaza `cambiar` sin cantidad antes de llamar a `ajustar_carrito`. Las pruebas de equivalencia no cubren estos casos. |
| Q | Se puede agregar sobre una propuesta `NO_DISPARADO` (carrito desde cero). Los rechazos de `quitar` y `cambiar` siguen aplicando: no hay líneas. |
| R | El motivo de una línea agregada es solo `complemento de {origen}` o `agregado por el cliente`; no recibe los textos de reposición, aunque sí cuenta para las promociones (sección 3.4). |
| S | Las sugerencias siempre son de cantidad 1 y de un solo nivel: los complementos de un complemento se sugieren cuando el complemento ya está en el carrito, no antes. |
| U | Rechazar una sugerencia (✘) es un ajuste `descartar`, no un estado escondido en la pantalla: así la lógica de las tres versiones decide qué se sugiere y se puede probar y comparar. |
| T | (23-nov: según el agente de ShopifyC, Shopify guarda las etiquetas con los dos puntos y las mayúsculas; PRE-001 y MOL-001 → `complemento:CAF-001`, FIL-001 → `complemento:CAF-002`; el asistente no lo comprobó por su cuenta. Falta confirmar que `tienda_api.py` las entregue como `etiquetas`: el código lee `tags`, pero no se ejecutó con esas etiquetas.) Las etiquetas `complemento:{SKU}` viven en la tienda. Que Shopify acepte ese formato de etiqueta y que `tienda_api.py` las entregue como `etiquetas` **no está comprobado**. |

## 5. Invariantes

Valen para el carrito del `ResultadoAjuste`, además de los de la sección 5 del documento principal:

- Sin ajustes y con una propuesta disparada, devuelve un carrito con la misma `clave()` que la propuesta, sin rechazos.
- Sin SKU repetidos; como máximo `max_items` líneas; `subtotal - descuento == total` y `total <= presupuesto`.
- Toda cantidad es mayor o igual que 1 y no supera el stock.
- Ninguna sugerencia apunta a un SKU que ya está en el carrito ni a uno descartado, y toda sugerencia es agregable (pasaría las comprobaciones 4 a 7).
- `descartar` nunca cambia las líneas, las promociones ni el total.
- Dos ejecuciones con las mismas entradas dan el mismo resultado; `ctx` y `propuesta` no se modifican.
- Rechazos + ajustes aceptados = número de ajustes.

## 6. Datos de prueba

Para no cambiar los 10 casos existentes, los ejemplos usan **el mismo catálogo de `datos_prueba.py` con estas tres etiquetas
agregadas**, en un catálogo aparte (por ejemplo `CATALOGO_COMPLEMENTOS`):

| Producto | Etiqueta agregada |
|---|---|
| `PRE-001` (menaje, 24990, stock 4) | `complemento:CAF-001` |
| `MOL-001` (menaje, 18990, stock 2) | `complemento:CAF-001` |
| `TAZ-001` (menaje, 8990, stock 15) | `complemento:TE-001` |

Las etiquetas nuevas no cambian el carrito automático de ningún caso, porque la regla solo lee `"recurrente"` y el evento.

## 7. Casos de aceptación (calculados a mano)

Stock usado: `CAF-001` 40, `PRE-001` 4, `TE-001` 25. Base: **caso 0** (propuesta `FIL-001` ×2 y `CAF-001` ×1; subtotal 17970, descuento
898, total 17072; presupuesto 45000; `max_items` 6; `max_por_categoria` 2).

**Con éxito**

| # | Ajustes | Carrito final | Sugerencias |
|---|---|---|---|
| H1 | agregar `PRE-001` | `FIL-001` ×2, `CAF-001` ×1, `PRE-001` ×1 (*agregado por el cliente*). Subtotal 42960. `pack-reposicion` 898; 42960 − 898 = 42062 ≥ 25000, así que `envio-gratis` 3990. Descuento 4888, total **38072** | ninguna (`CAF-001` ya está) |
| H3 | quitar `CAF-001`, agregar `PRE-001` | `FIL-001` ×2 y `PRE-001` ×1. Subtotal 29970. Una sola línea de reposición: sin pack. 29970 ≥ 25000: `envio-gratis`. Descuento 3990, total **25980** | `CAF-001` pedido por `PRE-001` (cabe: 29970 + 12990 = 42960 ≤ 45000) |
| H4 | quitar `CAF-001`, agregar `PRE-001`, agregar `CAF-001` | `FIL-001` ×2, `PRE-001` ×1 y `CAF-001` ×1 (*complemento de PRE-001*). Subtotal 42960. `CAF-001` cuenta como reposición (próximo, 26 días): pack 898 y envío 3990. Descuento 4888, total **38072** | ninguna |
| H2 | **caso 2** (`NO_DISPARADO`, presupuesto 30000): agregar `PRE-001` | `PRE-001` ×1, `disparado` verdadero. Subtotal y total **24990**, sin promociones (24990 < 25000) | ninguna: `CAF-001` no cabe (24990 + 12990 = 37980 > 30000) |

**Descartar sugerencias** (✘)

| # | Ajustes | Carrito final | Sugerencias |
|---|---|---|---|
| H5 | quitar `CAF-001`, agregar `PRE-001`, descartar `CAF-001` | igual que H3: `FIL-001` ×2 y `PRE-001` ×1, total **25980** | ninguna (el café fue descartado, aunque `PRE-001` lo sigue pidiendo) |
| H6 | quitar `CAF-001`, agregar `PRE-001`, descartar `CAF-001`, agregar `CAF-001` | igual que H4: total **38072**; `CAF-001` con motivo *complemento de PRE-001* (descartar no impide agregarlo a mano) | ninguna |
| H7 | descartar `ZZZ-999` (SKU inexistente) | igual que la propuesta, total **17072** | ninguna; no hay rechazo |

**Rechazos** (el carrito queda igual que la propuesta, total 17072, salvo R6)

| # | Ajustes | Rechazo |
|---|---|---|
| R1 | agregar `PRE-001` ×5 | `agregar PRE-001: la cantidad 5 supera el stock (4)` |
| R2 | agregar `FIL-001` | `agregar FIL-001: el producto ya está en el carrito` |
| R3 | agregar `ZZZ-999` | `agregar ZZZ-999: el producto no existe en el catálogo` |
| R4 | agregar `TE-001` | `agregar TE-001: la categoría despensa ya tiene el máximo de productos (2)` |
| R5 | agregar `PRE-001` ×2 | `agregar PRE-001: el subtotal 67950 supera el presupuesto (45000)` |
| R6 | **caso 6** (`max_items` 1, carrito `FIL-001` ×2, total 4980): agregar `MER-001` | `agregar MER-001: el carrito ya tiene el máximo de productos (1)` |
| R7 | agregar `PRE-001` ×0 | `agregar PRE-001: la cantidad debe ser al menos 1` |

Los casos de quitar y cambiar cantidad de la versión 1 (A a G, I y J de `especificacion_interactiva.md`) siguen valiendo; sus resultados
no dependen de los complementos.

Qué ejercita cada caso: H1, que agregar recalcula promociones y el pack cuenta al producto agregado si es de reposición; H3, la
sugerencia; H4, el motivo de complemento; H2, que se puede construir desde cero y que una sugerencia que no cabe en el presupuesto
no se muestra; R1 a R7, el orden de las comprobaciones de la sección 3.3 (R6 prueba que el tope de ítems se mira antes que el de
categoría).

## 8. Cómo se ve en cada paradigma (para el análisis del informe)

| Paso | Imperativo | Orientado a objetos | Funcional |
|---|---|---|---|
| Aplicar los ajustes | Bucle que muta la lista de líneas y la de rechazos | Un objeto por acción (`Quitar`, `Cambiar`, `Agregar`) con el mismo mensaje `aplicar` | `reduce` sobre los ajustes con un estado inmutable `(líneas, rechazos)` |
| Comprobaciones de `agregar` | Cadena de `if` con `continue` | Cada comprobación es una `Restriccion`, reutilizando las del paso 4 | Predicados puros combinados en orden |
| Complementos | Bucle doble sobre líneas y etiquetas | Un objeto `Complemento` que la línea consulta | Comprehension con filtro y deduplicación sin mutar |
| Promociones | Reutiliza el paso 5 | Reutiliza las clases `Promocion` | Reutiliza el `reduce` del paso 5 |

Las comprobaciones 4 a 7 de `agregar` repiten las del paso 4 del carrito automático. Si algún agente necesita duplicarlas, hay que
decirlo y decidir si se extraen a una función compartida dentro de su versión.

## 9. Cómo se usa (modalidad interactiva del programa)

- **Las sugerencias se muestran dentro de la vista del carrito**, debajo de las líneas, en un bloque aparte rotulado "Te sugerimos" que
  **no suma al total**. Cada sugerencia lleva dos controles: **✔ aceptar** (produce `agregar`) y **✘ rechazar** (produce `descartar`).
  En una terminal son una sola tecla (Enter o `s` para ✔, `n` para ✘); en la página local son botones.
- Además, cada línea del carrito tiene su ✘ para quitarla y controles − / + para cambiar la cantidad (producen `quitar` y `cambiar`).
- El programa conserva la lista completa de ajustes y la entrega entera a `ajustar_carrito` cada vez; tras cada acción se muestra de nuevo
  el carrito, los rechazos y las sugerencias pendientes.
- La lectura de órdenes y la impresión viven fuera de las tres versiones, en un script compartido, para que no cuenten como
  diferencias de paradigma.
- Al confirmar con `listo`, la integración crea el borrador de pedido con las líneas del carrito final. No cambia.

## 10. Qué queda fuera

- Complementos en cadena o con cantidades distintas de 1 (decisión S).
- Validar la precondición N.
- Cambiar presupuesto, evento o topes durante el ajuste: para eso se vuelve a llamar a `armar_carrito`.
- Comprobado en Shopify: nada de esto. Las etiquetas `complemento:{SKU}` y los productos "cafetera" y "café" etiquetados hay que crearlos en la
  tienda (decisión T).
