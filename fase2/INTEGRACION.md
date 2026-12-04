# Integración con la tienda Shopify

`integrar.py` conecta las tres versiones del carrito con una tienda Shopify de desarrollo. Lee el catálogo y el historial del
cliente, arma el `Contexto`, ejecuta el carrito y, solo si se pide con `--crear`, deja el resultado en la tienda como borrador
de pedido.

Toda la comunicación con Shopify está en `src/comun/tienda_api.py`. Las tres versiones no saben que existe una tienda.

## 1. Instalación

Desde la raíz del repositorio, en PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Para hablar con Shopify, la integración usa solo la biblioteca estándar (`urllib`). Sí necesita el paquete `tzdata`, que ya está
en `requirements.txt`: en Windows, sin él, `zoneinfo` no conoce ninguna zona horaria.

## 2. Credenciales

Hacen falta tres valores de la app creada en el Dev Dashboard de Shopify:

| Variable | Qué es |
|---|---|
| `SHOPIFY_STORE` | Identificador de la tienda (`mitienda` o `mitienda.myshopify.com`), no su nombre visible |
| `SHOPIFY_CLIENT_ID` | Client ID de la app |
| `SHOPIFY_CLIENT_SECRET` | Client secret de la app |

Se leen del archivo `.env` de la raíz del repositorio. Si una variable de entorno con el mismo nombre está definida, gana sobre el
archivo. Para usar un `.env` que esté en otra carpeta, se agrega `--env RUTA`. El archivo `.env` está en `.gitignore`: **nunca
se sube al repositorio**. El programa nunca imprime estos valores ni el token.

El token se pide con el flujo *client credentials* y vive solo en memoria. Si la tienda lo rechaza por vencido (HTTP 401), se pide
uno nuevo una vez. La app necesita los permisos `read_products`, `read_inventory`, `read_customers` y `read_orders`. Para
`--crear` también necesita `write_draft_orders`.

## 3. Uso

Desde la carpeta `fase2`:

```powershell
..\.venv\Scripts\python.exe integrar.py --correo cliente.demo@example.com --fecha 2026-12-10 --evento navidad --presupuesto 45000 --version todas
```

| Opción | Significado |
|---|---|
| `--correo` | Correo del cliente en la tienda (obligatorio) |
| `--fecha` | Fecha que se simula como "hoy", `AAAA-MM-DD` (obligatorio) |
| `--evento` | Evento de calendario, por ejemplo `navidad`. Omitido o vacío significa sin evento. En Windows PowerShell 5.1 hay que omitirlo: `--evento ""` no funciona, porque PowerShell descarta el texto vacío |
| `--presupuesto` | Tope del carrito en CLP. Shopify no lo guarda. Por defecto 45000 |
| `--version` | `imperativa`, `oo`, `funcional` o `todas` (por defecto `todas`) |
| `--max-items`, `--max-por-categoria` | Topes del carrito (6 y 2 por defecto) |
| `--crear` | Crea **un** borrador de pedido. Sin esta opción el programa solo lee |
| `--env` | Ruta del archivo `.env` |

La fecha y el evento no vienen de la tienda: los entrega quien ejecuta el programa. Así se puede simular el 10 de diciembre sin
alterar los datos de la tienda.

Con `--version todas` se ejecutan las tres versiones y se comparan con `ResultadoCarrito.clave()`. Si difieren, el programa lo
muestra, no crea nada y termina con código 1. Códigos de salida: 0 correcto, 1 las versiones difieren, 2 error de la tienda o de
los argumentos.

### El borrador (`--crear`)

- Tiene una línea por producto del carrito, con el motivo como atributo personalizado `motivo`.
- Lleva **un solo** descuento a nivel de pedido, de monto fijo igual a `resultado.descuento`. Su título son los nombres de las
  promociones.
- Lleva la etiqueta `carrito-sugerido`, el correo del cliente y una nota.
- El programa muestra el id, el nombre (`#D…`), el total que calculó Shopify y el enlace de pago (`invoiceUrl`).
- Si el total de Shopify no es igual a `resultado.total`, el programa avisa. Puede pasar si la tienda suma impuestos o envío.
- **El subtotal de Shopify no es nuestro `subtotal`.** En el borrador `#D2` (caso 1, creado el 21-nov-2026), Shopify devolvió
  `subtotalPriceSet` = 22784, es decir, el monto **ya descontado**. Nuestro `ResultadoCarrito.subtotal` es 28750, el monto antes
  del descuento. Devolvió además `totalDiscountsSet` = 5966 y `totalPriceSet` = 22784. Por eso el programa compara solo el
  total (`totalPriceSet` frente a `resultado.total`) y nunca los subtotales. Esto se observó en un borrador con un único
  descuento a nivel de pedido y sin impuestos ni envío; no está comprobado para otros casos.

### Modalidad interactiva (`interactivo.py`)

El cliente ajusta la propuesta: quita líneas, cambia cantidades, agrega productos y acepta (✔) o rechaza (✘) los complementos
sugeridos. `interactivo.py` es solo la capa de pantalla. Las reglas están en `ajustar_carrito`, la función de cada versión
(`docs/especificacion_interactiva_v2.md`). El programa guarda la lista completa de ajustes y se la entrega entera a esa función
después de cada acción.

**Página local** (modalidad por defecto). Desde `fase2`:

```powershell
..\.venv\Scripts\python.exe interactivo.py --correo cliente.demo@example.com --fecha 2026-09-15 --version imperativa
```

- Se abre el navegador en `http://127.0.0.1:PUERTO/`. El programa elige un puerto libre y lo muestra. Con `--no-abrir`, la
  dirección se copia a mano.
- Primero se escribe el evento (puede quedar vacío) y el presupuesto. Shopify no guarda el presupuesto.
- En el carrito:
  - **✘** en una línea la quita.
  - **−** y **+** cambian la cantidad. El **−** está desactivado cuando la cantidad es 1; para sacar el producto se usa ✘.
  - El bloque **"Te sugerimos"**, debajo de las líneas, no suma al total. **✔** agrega la sugerencia y **✘** la descarta.
  - Si una acción no se puede hacer, la página muestra un mensaje rojo con el motivo.
  - Abajo hay un selector para agregar cualquier producto del catálogo.
- **Confirmar pedido.** Sin `--crear`, muestra lo que se crearía y no escribe en la tienda. Con `--crear`, crea **un** borrador
  con las líneas del carrito final y muestra el enlace de pago; las sugerencias que no se aceptaron no van al pedido.
- Se termina con **Ctrl+C** en la consola.
- **Seguridad de la página:**
  - Escucha solo en `127.0.0.1` y rechaza otro nombre de host.
  - Cada formulario lleva un token aleatorio de la sesión y el servidor lo verifica.
  - Todo texto que viene de la tienda (nombres, etiquetas, categorías) se escapa con `html.escape`.
  - No hay JavaScript, CDN ni recursos externos, así que la página funciona sin internet.
  - Las credenciales nunca aparecen en la página ni en el registro de la consola.

**Terminal** (`--terminal`). El mismo flujo en la consola:

```powershell
..\.venv\Scripts\python.exe interactivo.py --correo cliente.demo@example.com --fecha 2026-09-15 --version oo --terminal
```

| Escribir | Efecto |
|---|---|
| Enter o `s` | Acepta la sugerencia que se pregunta (la primera pendiente) |
| `n` | Rechaza esa sugerencia |
| `quitar SKU` | Saca un producto |
| `cantidad SKU N` | Cambia la cantidad |
| `agregar SKU [N]` | Agrega un producto del catálogo |
| `listo` | Confirma el pedido (con `--crear`, crea el borrador) |
| `salir` | Termina sin confirmar |

La terminal usa texto simple, sin ✔ ni ✘, porque en Windows PowerShell 5.1 esos símbolos pueden verse mal según la fuente de la
consola.

**Complementos.** Un producto declara su complemento con una etiqueta `complemento:SKU` en Shopify. En esta tienda, `PRE-001` y
`MOL-001` llevan `complemento:CAF-001`, y `FIL-001` lleva `complemento:CAF-002`. `tienda_api.py` entrega esas etiquetas tal cual en
`Producto.etiquetas`; lo comprobé en vivo el 23-nov-2026.

## 4. Cómo se traducen los datos

| Componente | Shopify |
|---|---|
| `Producto` | Una **variante** activa (`productVariants`, solo productos con `status` `ACTIVE`) |
| `sku`, `precio`, `stock` | `ProductVariant.sku`, `price` (convertido a entero) y `inventoryQuantity` (total de todas las ubicaciones) |
| `nombre`, `categoria`, `etiquetas` | `Product.title`, `productType` y `tags` |
| `variant_id` | `ProductVariant.id` |
| `Cliente` | Búsqueda exacta `customers(query: "email:\"…\"")` y luego `customer.orders` |
| `Compra.fecha` | `Order.processedAt`, convertido a la zona horaria de la tienda (`shop.ianaTimezone`) |
| `Compra.cantidad` | `LineItem.currentQuantity` (descuenta devoluciones), no `quantity` |

Validaciones que hace `tienda_api.py`, porque las tres versiones no las hacen. Ninguna detiene el programa: cada caso se descarta
o se corrige y se muestra un aviso.

- Variante sin SKU: se descarta.
- SKU repetido: se conserva el primero.
- Precio no entero o menor o igual a 0: se descarta.
- Stock sin dato (`null`, inventario sin seguimiento) o negativo: se usa 0.
- Línea de pedido sin SKU: se ignora. Línea devuelta por completo (`currentQuantity` 0): no cuenta como compra.

## 5. Limitaciones conocidas

- **Fecha de compra en la zona de la tienda.** `processedAt` es un instante en UTC. El programa consulta la zona horaria de la
  tienda (`shop { ianaTimezone }`, que en esta tienda es `America/Santiago`), convierte el instante a esa zona con `zoneinfo` y
  toma la fecha local. Así, un pedido procesado a las 22:00 en Chile cuenta para ese mismo día, aunque en UTC ya sea el siguiente.
  Se usa `processedAt` y no `createdAt` porque `createdAt` siempre es el momento real de creación y no se puede fijar. Por eso
  los pedidos de prueba, cargados después, no lo tienen en su fecha histórica.
- **Si la zona no se puede obtener**, se usa UTC y se muestra un aviso. Pasa si la consulta falla o si `zoneinfo` no conoce el
  nombre de la zona. En ese caso vuelve el problema anterior: un pedido nocturno puede quedar con la fecha del día siguiente.
- **Windows necesita `tzdata`.** Windows no trae la base de datos de zonas horarias que usa `zoneinfo`. Sin el paquete `tzdata`
  (incluido en `requirements.txt`), todas las zonas fallan y el programa calcula en UTC con un aviso.
- **La zona es la de la tienda, no la del cliente.** Un cliente que compra desde otra zona horaria tiene sus fechas en la hora de
  la tienda.
- **Historial de 60 días.** Sin el permiso `read_all_orders`, Shopify entrega solo los pedidos recientes (ver
  `docs/mapeo_shopify.md`).
- **Orden del historial.** Las compras se ordenan por `processedAt`. Las de un mismo momento conservan el orden en que las
  entregó Shopify.
- **Más de 100 líneas en un pedido.** Se leen las primeras 100 y se muestra un aviso.
- **Límite de tasa.** Ver la sección 6.

## 6. Límites de tasa de la API (para el informe de la Fase 1)

La API GraphQL Admin no limita por número de peticiones: limita por **costo**. Cada consulta cuesta puntos y la tienda tiene un
cupo que se rellena a un ritmo fijo. Cada respuesta informa lo que costó en `extensions.cost`.

**Lo observado en respuestas reales.** Lo medí el 21-nov-2026 en la tienda `tiendalepra223.myshopify.com`, con la API 2026-10 y
las consultas de solo lectura de `tienda_api.py`.

| Consulta | `requestedQueryCost` | `actualQueryCost` | `currentlyAvailable` después |
|---|---|---|---|
| Catálogo (`productVariants`, 100 por página) | 20 | 5 | 1995 |
| Buscar cliente por correo | 3 | 3 | 1997 |
| Pedidos del cliente con sus líneas (100 pedidos × 100 líneas) | 111 | 5 | 1995 |

En las tres respuestas, `throttleStatus` informó `maximumAvailable` = **2000** y `restoreRate` = **100** puntos por segundo.

Cómo se leen estos datos:

- **Costo pedido y costo real.** Shopify reserva el costo pedido (`requestedQueryCost`), calculado con los tamaños máximos de
  página. Después devuelve la diferencia con el costo real (`actualQueryCost`). Con 12 productos y 3 pedidos, el costo real es
  mucho menor que el pedido.
- **Cupo de la tienda.** La documentación leída en la Fase 1 habla de un cupo que se rellena a 100 puntos por segundo en el plan
  estándar ([mapeo_shopify.md](../docs/mapeo_shopify.md), sección 6). El ritmo de 100 coincide con lo observado. El máximo de 2000
  es lo que informó esta tienda de desarrollo. **No comprobado** si es el mismo en una tienda de pago.
- **Holgura.** Una ejecución completa de `integrar.py` consume unos 13 puntos reales de un cupo de 2000. Para esta demostración,
  el límite no debería alcanzarse.
- **Sin cabeceras.** En estas respuestas no vino ninguna cabecera HTTP de límite (`Retry-After` u otra). Toda la información de
  costo viene en el cuerpo.

**Qué hace el programa si se alcanza el límite** (`ApiShopify.graphql`). Reintenta hasta 5 veces. Antes de cada reintento espera:

1. lo que indique `Retry-After`, si viene;
2. si no, `(requestedQueryCost - currentlyAvailable) / restoreRate` segundos, con un mínimo de 0,5;
3. si tampoco hay datos de costo, 1, 2, 4, 8 y 16 segundos.

**No comprobado.** Nunca se alcanzó el límite, así que nada de esto se ha visto en una respuesta real:

- la forma exacta de la respuesta cuando se agota el cupo. El programa reconoce un error GraphQL con
  `extensions.code = "THROTTLED"`, pero ese código no aparece en la documentación leída;
- si en ese caso se usa HTTP 429. La documentación lo asocia solo a otro límite, el de creación de variantes en tiendas con más de
  500.000 variantes;
- si Shopify envía `Retry-After`.

Los reintentos solo están probados con respuestas simuladas (`tests/test_tienda_api.py`).

## 7. Pruebas

```powershell
..\.venv\Scripts\python.exe -m pytest
```

`tests/test_tienda_api.py` no usa la red: reemplaza el transporte HTTP por una tienda simulada. Comprueba lo siguiente:

- El mapeo del catálogo.
- Que la fecha sale de `processedAt` y la cantidad de `currentQuantity`.
- La paginación.
- El payload del borrador.
- Que sin `--crear` no se envía ninguna mutación.
- Los errores: tienda mal escrita, credenciales rechazadas, token vencido, límite de tasa y tiempo agotado.

`tests/test_interactivo.py` tampoco usa la red. Levanta la página local en un hilo con una tienda simulada y la recorre con
`http.client`, como lo haría un navegador, usando la versión imperativa. El recorrido es: agregar `PRE-001`, quitar el café
(aparecen dos sugerencias), descartar `CAF-002`, aceptar el café y bajar los filtros a 1. Comprueba lo siguiente:

- Que las tres versiones dan el mismo carrito final con esos ajustes.
- Que confirmar sin `--crear` no envía ninguna mutación, y que con `--crear` se crea un solo borrador, sin las sugerencias no
  aceptadas.
- Que un nombre de producto con `<script>` se escapa.
- Que se rechazan los formularios sin token y las peticiones con otro nombre de host.
- Que el modo terminal produce la misma lista de ajustes.
