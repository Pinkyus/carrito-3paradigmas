# Mapeo del componente a la API de Shopify

Qué dice la documentación oficial de Shopify sobre cada dato que el componente necesita, y qué falta para conectarlo. Todo se leyó
el 12-nov-2026 en `shopify.dev` (versión de API **2026-10**) a través de agentes de lectura web.

**Marcas de confianza.** Cada afirmación lleva una de estas marcas:

- **[L]** confirmado en texto literal de la documentación.
- **[R]** vino solo de un resumen intermedio de las páginas largas. **No tomarlo como verificado:** en varias páginas ese resumen
  contradecía el texto literal.
- **[NE]** no encontrado: se buscó y no apareció en lo leído. No significa que no exista.

---

## 1. Resumen: ¿es compatible?

**Sí, con trabajo de traducción, y con tres puntos que cambian el diseño.** Los datos que el componente necesita existen en
Shopify, pero no con la forma de nuestros tipos. La traducción se concentra en `fase2/src/comun/tienda_api.py`.

| Punto | Qué pasa |
|---|---|
| **Historial limitado a 60 días** | Por defecto, la API solo da los pedidos de los últimos 60 días **[L]**. Nuestros casos de prueba usan compras de hace 65, 76, 112 y 151 días. Sin el permiso `read_all_orders`, un producto cuya última compra fue hace más de 60 días no aparece en el historial. |
| **No hay un topic de "carrito abandonado"** | Existen `checkouts/create` y `checkouts/update`, pero no uno de abandono **[NE]**. Nuestro `evento` por fecha (Navidad) tampoco es un evento de Shopify: lo origina nuestro programa. |
| **El carrito se arma con `variantId`, no con SKU** | Nuestro `Producto` solo guarda el SKU. Hay que guardar también el identificador de variante para poder crear el pedido. |

## 2. Datos de entrada: del catálogo

| Nuestro campo | En Shopify | Marca |
|---|---|---|
| `Producto.sku` | `ProductVariant.sku`, de tipo `String` **que puede ser nulo** | [L] |
| `Producto.nombre` | `Product.title`, `String!` | [R] |
| `Producto.precio` | `ProductVariant.price`, de tipo `Money!`, en la moneda por defecto de la tienda. No se pudo confirmar cómo se serializa el escalar `Money` | [L] el campo; [NE] el formato |
| `Producto.categoria` | `Product.productType`, `String!`; o las colecciones: `Product.collections`, `CollectionConnection!` | [R] `productType`; [L] `collections` |
| `Producto.etiquetas` | `Product.tags`, lista no nula de textos | [R] |
| `Producto.stock` | Es **por ubicación**: `ProductVariant.inventoryItem` → `InventoryItem.inventoryLevels` → `InventoryLevel.quantities(names: [...])`. También existe `ProductVariant.inventoryQuantity` (`Int`, "cantidad total vendible") | [L] la cadena y `inventoryQuantity` |
| Estados de stock | Se mencionan `available`, `on_hand`, `incoming` y `committed`. La lista completa y la estructura de `InventoryQuantity` están en otra página que no se leyó | [L] los nombres citados; [NE] la lista completa |
| Permisos | `read_products` para productos y variantes; `read_inventory` para `InventoryLevel` | [L] |

Notas: `InventoryItem.variant` está marcado como obsoleto (usar `variants`) **[L]**. Un producto puede tener varias variantes, cada una con su
SKU y su precio, así que `Producto` equivale a una **variante**, no a un producto de Shopify. Una variante sin SKU no se puede usar y hay
que descartarla.

## 3. Datos de entrada: del cliente

| Nuestro campo | En Shopify | Marca |
|---|---|---|
| `Cliente.historial` | `Customer.orders`, `OrderConnection!`, con paginación (`first`, `last`, `after`, `before`, `reverse`) y filtro `query` (por ejemplo `created_at`, `processed_at`) | [L] |
| `Compra.fecha` | `Order.createdAt`, `DateTime!`, fijada al completar el checkout. También existe `processedAt` | [L] `createdAt`; [R] `processedAt` |
| `Compra.sku`, `Compra.cantidad` | `Order.lineItems` → `LineItem.sku` (`String`, **nulable**) y `LineItem.quantity` (`Int!`, incluye devueltas y eliminadas) | [L] |
| Cantidad real comprada | `LineItem.currentQuantity` descuenta devueltas y eliminadas | [L] |
| Permisos | `read_orders` y `read_customers`. Para pedidos de más de 60 días, `read_all_orders` | [L] |
| `Cliente.presupuesto` | **No existe en Shopify.** Es una entrada nuestra | |

Dos cosas que la documentación no resolvió: si el límite de 60 días también aplica a `Customer.orders` **[NE]**, y qué exige la política de
datos protegidos de clientes **[NE]**. Las páginas advierten que Shopify puede restringir los permisos de apps sin un uso legítimo
de los datos.

## 4. El evento

| Lo que necesitamos | Lo que ofrece Shopify |
|---|---|
| Un pedido nuevo | Topic `orders/create` **[L]** |
| Carrito creado o modificado | Topics `carts/create`, `carts/update` **[L]** |
| Checkout creado o modificado | Topics `checkouts/create`, `checkouts/update` **[L]**. Su contenido incluye `abandoned_checkout_url` y `completed_at`; deducir un abandono desde ahí es una inferencia, no algo documentado |
| Carrito abandonado | Topic propio **[NE]** |
| Pedido pagado, producto actualizado, stock actualizado | `orders/paid`, `products/update` e `inventory_levels/update` figuran solo en resúmenes **[R]**; verificarlos antes de usarlos |
| Fecha u ocasión (Navidad) | No es un evento de Shopify. Lo dispara nuestro programa con un calendario |

**Consecuencia para el diseño:** el disparador por estado (reposición vencida) se evalúa cuando llega un `orders/create` o en una revisión
periódica, y el disparador por evento de calendario no necesita webhook. Shopify mismo recomienda no depender solo de webhooks y
reconciliar consultando la API con filtros de `updated_at` **[L]**.

### Cómo llegan y qué cuidar **[L]**

- **Verificación:** cabecera `X-Shopify-Hmac-Sha256`, un HMAC-SHA256 del **cuerpo crudo** calculado con el secreto de la app, comparado en base64 y con
  una comparación de tiempo constante. Hay que capturar el cuerpo antes de cualquier lectura de JSON.
- **Respuesta:** un 200 rápido. Plazo de conexión de 1 segundo y total de 5; lo recomendado es encolar y responder.
- **Reintentos:** 8 en las 4 horas siguientes. Tras 8 fallos seguidos, las suscripciones creadas por la API se eliminan.
- **Duplicados y orden:** pueden llegar duplicados y sin orden garantizado. `X-Shopify-Webhook-Id` identifica cada entrega y sirve para la
  idempotencia; `X-Shopify-Event-Id` es común a las entregas de una misma acción. Para ordenar, `X-Shopify-Triggered-At` o `updated_at`.
- **Suscripción:** por archivo `shopify.app.toml` o por la mutación `webhookSubscriptionCreate`.

## 5. Salida: cómo entregar el carrito a la tienda

| Opción | Qué permite | Marca |
|---|---|---|
| **Borrador de pedido** (`draftOrderCreate`, Admin API) | Líneas con `variantId` y `quantity`; `appliedDiscount` con `valueType` (`PERCENTAGE` o `FIXED_AMOUNT`), `value`, `title` y `description`; `shippingLine` con `title` y `price`. Permiso: `write_draft_orders` | [L] nombres vistos en ejemplos; la mitad de la página llegó resumida |
| **Carrito de Storefront** (`cartCreate`) | `lines` con `merchandiseId` y `quantity`, `discountCodes`, y devuelve `checkoutUrl`. **No fija precios ni descuentos por línea**: el precio lo da la tienda | [L] |
| **Código de descuento** (`discountCodeBasicCreate`) | Porcentaje como decimal (`0.1` es 10 %) o monto fijo; exige `write_discounts` | [L] los ejemplos; [R] el resto |

**Para este proyecto se sugiere el borrador de pedido**, porque el programa externo fija las líneas y el descuento directamente, sin crear
códigos en la tienda. No se pudo confirmar el campo `invoiceUrl` para entregar el enlace de pago **[NE]**; la página menciona
`draftOrderInvoiceSend` como forma de enviar la factura.

Pendientes de esta parte:
- **Envío gratis:** no se encontró una mutación específica **[NE]**. Mientras tanto, nuestro `envio-gratis` se puede representar como un
  `FIXED_AMOUNT` o con `shippingLine` en cero; ambos están sin verificar.
- **Varios descuentos:** no está claro si un borrador admite varios `appliedDiscount` a nivel de pedido. Lo seguro es enviar **un solo descuento** con el total
  de `ResultadoCarrito.descuento` y poner los nombres de las promociones en `title` o `description`.

## 6. Credenciales y límites

- **Token de acceso:** el camino recomendado es crear una app en el **Dev Dashboard** y usar el flujo de *client credentials*: se pide el token por
  `POST https://{tienda}.myshopify.com/admin/oauth/access_token` con `client_id` y `client_secret`. El token dura 24 horas **[L]**.
- **Restricción importante:** ese flujo solo funciona si la tienda es de **la misma organización del Dev Dashboard**. Una tienda creada desde
  el panel de administración da el error `shop_not_permitted`; hay que crearla desde la sección "Dev stores" **[L]**.
- **Apps personalizadas del panel de administración:** la documentación indica que ya no se pueden crear **[L]**.
- **Cabecera:** el token va en `X-Shopify-Access-Token` **[L]**.
- **Límites de la API GraphQL:** costo por consulta con un bucket que se rellena a 100 puntos por segundo en el plan estándar; una sola consulta no puede
  pasar de 1.000 puntos **[L]**. La API REST es heredada desde octubre de 2024 y Shopify recomienda GraphQL **[L]**. Para una demo estos límites no deberían molestar.
- **Pagos de prueba en una tienda de desarrollo:** **[NE]**. Ninguna página leída lo trata y hay que buscarlo en una página específica.

## 7. Qué hay que cambiar en el proyecto

| Cambio | Dónde | Por qué |
|---|---|---|
| Agregar un identificador de variante opcional a `Producto` | `fase2/src/comun/modelos.py` | El borrador de pedido necesita `variantId`. Es un campo con valor por defecto, así que no rompe las tres versiones; conviene hacerlo antes de generar el código de las demás |
| Decidir cómo se calcula `stock` | `tienda_api.py` | Es por ubicación: sumar las ubicaciones o usar `inventoryQuantity` |
| Descartar variantes y líneas sin SKU | `tienda_api.py` | El SKU puede ser nulo |
| Decidir de dónde sale el `presupuesto` | Especificación | Shopify no lo trae |
| Solicitar `read_all_orders` o reducir la ventana de reposición | Especificación o permisos | Con 60 días de historial, un ciclo de 30 días solo ve compras de entre 30 y 60 días |
| Convertir el precio a entero | `tienda_api.py` | El componente trabaja en pesos enteros |

## 8. Referencias (formato APA 7 del Manual FCFM)

Páginas de documentación oficial. Ninguna muestra fecha de actualización, por eso van con `s.f.`. El apartado de lectura indica qué parte llegó literal.

| Referencia | Lectura |
|---|---|
| Shopify. (s.f.). *Customer*. Shopify developer documentation (API version 2026-10). https://shopify.dev/docs/api/admin-graphql/latest/objects/Customer | Parcial |
| Shopify. (s.f.). *InventoryItem*. Shopify developer documentation (API version 2026-10). https://shopify.dev/docs/api/admin-graphql/latest/objects/InventoryItem | Completa |
| Shopify. (s.f.). *InventoryLevel*. Shopify developer documentation (API version 2026-10). https://shopify.dev/docs/api/admin-graphql/latest/objects/InventoryLevel | Completa |
| Shopify. (s.f.). *LineItem*. Shopify developer documentation (API version 2026-10). https://shopify.dev/docs/api/admin-graphql/latest/objects/LineItem | Completa |
| Shopify. (s.f.). *Order*. Shopify developer documentation (API version 2026-10). https://shopify.dev/docs/api/admin-graphql/latest/objects/Order | Parcial |
| Shopify. (s.f.). *Product*. Shopify developer documentation (API version 2026-10). https://shopify.dev/docs/api/admin-graphql/latest/objects/Product | Parcial |
| Shopify. (s.f.). *ProductVariant*. Shopify developer documentation (API version 2026-10). https://shopify.dev/docs/api/admin-graphql/latest/objects/ProductVariant | Parcial |
| Shopify. (s.f.). *About webhooks*. Shopify developer documentation. https://shopify.dev/docs/apps/build/webhooks | Completa |
| Shopify. (s.f.). *Webhooks reference* (API version 2026-10). Shopify developer documentation. https://shopify.dev/docs/api/webhooks | Parcial |
| Shopify. (s.f.). *GraphQL Admin API rate limits*. Shopify developer documentation. https://shopify.dev/docs/apps/build/apis/graphql-admin/rate-limits | Completa |
| Shopify. (s.f.). *draftOrderCreate*. Shopify developer documentation (API version 2026-10). https://shopify.dev/docs/api/admin-graphql/latest/mutations/draftOrderCreate | Parcial |
| Shopify. (s.f.). *cartCreate*. Shopify developer documentation. https://shopify.dev/docs/api/storefront/latest/mutations/cartCreate | Completa |
| Shopify. (s.f.). *Authentication and authorization*. Shopify developer documentation. https://shopify.dev/docs/apps/build/authentication-authorization | Completa |

Al llevar estas referencias al informe, pasar a orden alfabético con sangría francesa de 1,27 cm. Escriban el título tal como aparece en cada página.
Como el autor es la propia organización, la regla del manual (pág. 15) es escribir su nombre completo en la lista de referencias.

**Antes de citar una afirmación [R] en el informe, hay que abrir la página y comprobarla.** Las páginas largas (`Product`, `Order`, la lista de webhooks) se leyeron solo en
parte, y los agentes de lectura informaron que parte de sus resúmenes contradecía el texto literal.
