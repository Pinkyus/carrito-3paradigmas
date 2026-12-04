# Especificación de la modalidad interactiva (BORRADOR para aprobar)

Complementa a `docs/especificacion_disparador.md`, que sigue siendo la fuente de verdad del carrito automático. Este documento
define la segunda modalidad que pide el índice del informe (secciones 4.2 y 6.2): **el cliente ajusta la propuesta**. Estado:
borrador del asistente de organización; ningún agente lo ha usado todavía y los resultados de la sección 6 los calculó el asistente
con un script aparte (no es código del proyecto).

> **Regla de lectura.** Igual que en el documento principal: si una regla y el código no coinciden, el código está mal hasta
> demostrar lo contrario. Si una regla es ambigua, se corrige aquí primero y después en las tres versiones.

## 1. Qué hace

Primero el sistema arma la propuesta (`armar_carrito`, sin cambios). Después el cliente la modifica con una lista ordenada de
ajustes. Solo hay dos acciones:

- **quitar** una línea de la propuesta;
- **cambiar** la cantidad de una línea de la propuesta.

No se pueden agregar productos nuevos (decisión L). Tras los ajustes se recalculan las promociones y se devuelve el carrito final
junto con la lista de ajustes que se rechazaron y por qué.

```python
ajustar_carrito(ctx: Contexto, propuesta: ResultadoCarrito, ajustes: tuple[Ajuste, ...]) -> ResultadoAjuste
```

La firma es la misma en los tres paradigmas. No se pide un nuevo módulo: la función vive en el mismo `carrito.py` de cada versión.

## 2. Tipos nuevos (van en `fase2/src/comun/modelos.py`)

```python
@dataclass(frozen=True)
class Ajuste:
    accion: str                  # "quitar" o "cambiar"
    sku: str
    cantidad: int | None = None  # solo para "cambiar"

@dataclass(frozen=True)
class ResultadoAjuste:
    carrito: ResultadoCarrito
    rechazos: tuple[str, ...] = ()   # un texto por ajuste rechazado, en el orden en que se rechazaron
```

`ResultadoAjuste` necesita un `clave()` igual al de `ResultadoCarrito`, con los rechazos incluidos **en su orden** (no se ordenan,
porque el orden de los ajustes es parte del comportamiento).

## 3. Reglas

Se procesan los ajustes **uno por uno, en el orden dado**, sobre las líneas actuales. Cada ajuste se acepta o se rechaza entera; un
ajuste rechazado no cambia nada y el procesamiento sigue con el siguiente.

### 3.1 Quitar

1. Si el SKU no está en las líneas actuales: **rechazar** con `quitar {sku}: el producto no está en el carrito`.
2. En otro caso, sacar esa línea. Las demás conservan su orden.

### 3.2 Cambiar cantidad

Las comprobaciones se hacen **en este orden** y se rechaza con el primer mensaje que corresponda:

1. El SKU no está en las líneas actuales: `cambiar {sku}: el producto no está en el carrito`.
2. `cantidad < 1`: `cambiar {sku}: la cantidad debe ser al menos 1`. (Para sacar un producto se usa `quitar`; no hay dos formas de
   hacer lo mismo.)
3. `cantidad > stock` del producto en `ctx.catalogo`: `cambiar {sku}: la cantidad {cantidad} supera el stock ({stock})`.
4. El subtotal que resultaría de aplicar el cambio supera `ctx.cliente.presupuesto`:
   `cambiar {sku}: el subtotal {nuevo} supera el presupuesto ({presupuesto})`. Se compara el **subtotal**, no el total con
   descuentos, igual que en el paso 4 del carrito automático.
5. En otro caso, la línea queda con la cantidad nueva. Si la cantidad nueva es igual a la actual, también se acepta y no cambia
   nada.

### 3.3 Qué no cambia

- El `precio_unitario` y el `motivo` de cada línea se conservan tal cual. El motivo **no incluye** la cantidad, así que sigue
  siendo verdadero.
- No se vuelven a aplicar `max_items` ni `max_por_categoria`: como no se agregan productos, no pueden empeorar.
- El orden de las líneas es el de la propuesta.

### 3.4 Promociones del carrito final

Después de procesar todos los ajustes se aplica de nuevo el **paso 5** del documento principal sobre las líneas que quedaron, con
las mismas reglas, el mismo orden y la misma división entera. Para saber qué líneas son "de reposición" y "de evento" se usan las
definiciones de la sección 3 del documento principal evaluadas con `ctx` (vencido, próximo, de evento). **No se deduce del texto
del `motivo`.** `subtotal` y `total` se recalculan igual que allí.

### 3.5 Carrito que queda vacío

Si no quedan líneas, el carrito final es `NO_DISPARADO` (igual que el paso 4.3 del documento principal). Los rechazos que hubo se
conservan en el resultado.

## 4. Decisiones nuevas

| | Decisión |
|---|---|
| L | Solo existen las acciones quitar y cambiar cantidad. Agregar un producto nuevo queda fuera de alcance: exigiría volver a decidir tope de ítems, tope por categoría y motivo, y cambia el carácter de "ajustar" a "armar". Es una proyección para el informe. |
| M | Un ajuste que no se puede aplicar se rechaza con un texto, no lanza excepción. Así las tres versiones no dependen de cómo cada paradigma maneja errores, y el resultado se puede comparar. |
| N | `propuesta` debe ser lo que devolvió `armar_carrito(ctx)` con el mismo `ctx`. Es una precondición y no se valida. Si `propuesta` es `NO_DISPARADO`, cualquier ajuste se rechaza por el motivo 1 y el resultado es `NO_DISPARADO`. |
| O | Las promociones se calculan solo sobre el estado final, no después de cada ajuste. El resultado es el mismo porque ninguna regla de ajuste depende de las promociones. |
| P | Una acción distinta de `"quitar"` y `"cambiar"`, o un `cantidad` que no sea entero, es una precondición y no se valida (misma política que la decisión F). |

## 5. Invariantes

Valen para el carrito de `ResultadoAjuste`, además de los del documento principal (sección 5):

- Sin ajustes, `ajustar_carrito` devuelve un carrito con la misma `clave()` que la propuesta y sin rechazos.
- Los SKU del resultado son un subconjunto de los de la propuesta, sin repetidos.
- `subtotal - descuento == total` y `total <= cliente.presupuesto`.
- Toda cantidad es mayor o igual que 1 y no supera el stock.
- Dos ejecuciones con las mismas entradas dan el mismo resultado, y `ctx` y `propuesta` no se modifican.
- El número de rechazos más el de ajustes aceptados es igual al número de ajustes.

## 6. Casos de aceptación (calculados a mano)

Todos parten de la propuesta del caso de `datos_prueba.py` indicado. Stock usado: `CAF-001` 40, `FIL-001` 50.

**Caso 0** (propuesta: `FIL-001` ×2 a 2490 y `CAF-001` ×1 a 12990; subtotal 17970, descuento 898, total 17072; presupuesto 45000).

| # | Ajustes | Carrito final | Rechazos |
|---|---|---|---|
| A | quitar `CAF-001` | `FIL-001` ×2. Subtotal 4980, descuento 0, total **4980**, sin promociones (queda 1 sola línea de reposición) | ninguno |
| B | cambiar `CAF-001` a 3 | `FIL-001` ×2 y `CAF-001` ×3. Subtotal 43950. `pack-reposicion` = 43950·5//100 = 2197; 43950 − 2197 = 41753 ≥ 25000, así que se suma `envio-gratis` 3990. Descuento 6187, total **37763** | ninguno |
| C | cambiar `CAF-001` a 4 | igual que la propuesta (total **17072**) | `cambiar CAF-001: el subtotal 56940 supera el presupuesto (45000)` |
| D | cambiar `CAF-001` a 41 | igual que la propuesta | `cambiar CAF-001: la cantidad 41 supera el stock (40)` (el stock se mira antes que el presupuesto, aunque 41 unidades también lo superarían) |
| E | cambiar `FIL-001` a 0 | igual que la propuesta | `cambiar FIL-001: la cantidad debe ser al menos 1` |
| F | quitar `XYZ-999` | igual que la propuesta | `quitar XYZ-999: el producto no está en el carrito` |

**Caso 1** (propuesta: `FIL-001` ×2, `CAF-001` ×1, `CHO-001` ×1 a 2790 y `PAN-001` ×1 a 7990; subtotal 28750, descuento 5966, total
22784; presupuesto 45000).

| # | Ajustes | Carrito final | Rechazos |
|---|---|---|---|
| G | quitar `CHO-001`, quitar `CHO-001` | `FIL-001` ×2, `CAF-001` ×1 y `PAN-001` ×1. Subtotal 25960. `pack-reposicion` 898 y `descuento-evento` 799 (10 % de 7990). 25960 − 1697 = 24263 < 25000, así que **desaparece `envio-gratis`**. Descuento 1697, total **24263** | `quitar CHO-001: el producto no está en el carrito` (el segundo) |
| I | quitar `FIL-001`, `CAF-001`, `CHO-001` y `PAN-001` | `NO_DISPARADO` | ninguno |
| J | (sin ajustes) | idéntico a la propuesta, total **22784** | ninguno |

Qué ejercita cada caso: A, el pack que desaparece al quedar una sola línea de reposición; B, que las promociones se recalculan y
que `envio-gratis` puede aparecer; C, D y E, el orden de las comprobaciones; F, el SKU inexistente; G, que quitar un producto puede
hacer perder una promoción que dependía del umbral, y que un rechazo no detiene el procesamiento; I, el carrito vacío; J, la
invariante de "sin ajustes".

## 7. Cómo se ve en cada paradigma (para el análisis del informe)

| Paso | Imperativo | Orientado a objetos | Funcional |
|---|---|---|---|
| Aplicar los ajustes | Bucle que muta una lista de líneas y una lista de rechazos | Un objeto por acción (`Quitar`, `CambiarCantidad`) con el mismo mensaje `aplicar`, sobre un objeto `Carrito` | `reduce` sobre los ajustes con un estado inmutable `(líneas, rechazos)` |
| Rechazos | `if` con `continue` | Cada acción valida sus propias precondiciones | Función pura que devuelve el estado sin cambios más el rechazo |
| Promociones | Reutiliza el paso 5 ya escrito | Reutiliza las clases `Promocion` | Reutiliza el `reduce` del paso 5 |

La modalidad **reutiliza el paso 5** de cada versión. Si algún agente necesita duplicarlo para poder llamarlo, hay que decirlo y
decidir si se extrae como función aparte.

## 8. Cómo se usa (modalidad interactiva del programa)

- El programa muestra la propuesta (líneas, motivos, promociones, total) y acepta órdenes sencillas: `quitar FIL-001`,
  `cantidad CAF-001 3` y `listo`. Cada orden produce un `Ajuste`; después de cada una se vuelve a mostrar el carrito y los rechazos.
- La lógica es solo `ajustar_carrito`. La lectura de órdenes y la impresión viven fuera de las tres versiones, en un script
  compartido, para que no cuenten como diferencias de paradigma.
- La integración con Shopify no cambia: el borrador de pedido se crea con las líneas del carrito final.

## 9. Qué queda fuera (y se declara)

- Agregar productos (decisión L).
- Validar la precondición N: si alguien pasa una `propuesta` que no corresponde al `ctx`, el resultado no está definido.
- Cambiar el presupuesto, el evento o los topes durante el ajuste: para eso se vuelve a llamar a `armar_carrito`.
