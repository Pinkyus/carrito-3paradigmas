"""Puente entre la tienda Shopify y el componente.

Este módulo es lo único que sabe que existe una tienda. Las tres versiones del
carrito trabajan sobre `Producto`, `Cliente` y `Contexto` (ver modelos.py),
nunca sobre el JSON de Shopify. Así el componente se prueba sin red y toda la
traducción queda en un solo archivo.

Qué hace, de arriba hacia abajo:

1. Credenciales: lee SHOPIFY_STORE, SHOPIFY_CLIENT_ID y SHOPIFY_CLIENT_SECRET
   del archivo .env (o de las variables de entorno). Nunca las imprime.
2. `ApiShopify`: pide el token (flujo client credentials) y envía consultas
   GraphQL. Maneja los errores: tienda mal escrita, credenciales rechazadas,
   token vencido, límite de tasa y tiempo agotado.
3. Traducción: `obtener_catalogo`, `obtener_cliente` y `armar_contexto` leen la
   tienda y devuelven los tipos del componente.
4. Escritura: `crear_borrador` crea un borrador de pedido con el carrito. Es la
   ÚNICA función que modifica la tienda.

Limitaciones conocidas (también en fase2/INTEGRACION.md):
- La fecha de una compra es la fecha de `Order.processedAt` en la zona horaria
  de la tienda (`shop.ianaTimezone`, por ejemplo America/Santiago), no en UTC.
  Así, un pedido procesado a las 22:00 de Chile cuenta para ese mismo día. Si
  la zona no se puede obtener, se usa UTC y se avisa; en ese caso un pedido
  nocturno puede quedar con la fecha del día siguiente.
- Sin el permiso `read_all_orders`, Shopify solo entrega los pedidos de los
  últimos 60 días (ver docs/mapeo_shopify.md).
- El stock es `ProductVariant.inventoryQuantity`, la cantidad total vendible
  sumando todas las ubicaciones.
"""

from __future__ import annotations

import json
import os
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import date, datetime, timezone, tzinfo
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Callable
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .modelos import Cliente, Compra, Contexto, Producto, ResultadoCarrito

# --------------------------------------------------------------------------
# Constantes
# --------------------------------------------------------------------------

API_VERSION = "2026-10"

# Raíz del repositorio: comun -> src -> fase2 -> raíz.
RAIZ_REPO = Path(__file__).resolve().parents[3]
ENV_POR_DEFECTO = RAIZ_REPO / ".env"

CLAVES = ("SHOPIFY_STORE", "SHOPIFY_CLIENT_ID", "SHOPIFY_CLIENT_SECRET")

TAMANO_PAGINA = 100          # máximo de elementos que pedimos por página
TIEMPO_MAXIMO = 30           # segundos de espera por cada petición HTTP
REINTENTOS_TASA = 5          # veces que se reintenta si la API pide esperar

ETIQUETA_BORRADOR = "carrito-sugerido"


class ErrorTienda(Exception):
    """Error al hablar con la tienda. El mensaje nunca contiene secretos."""


RESPUESTA_INESPERADA = "Respuesta inesperada de Shopify: no trae los datos pedidos."


# --------------------------------------------------------------------------
# Avisos
# --------------------------------------------------------------------------
# Los datos raros de la tienda (variante sin SKU, SKU repetido, etc.) no
# detienen el programa: se descartan o corrigen y se avisa. Quien llama puede
# pasar una lista para juntar los avisos; si no la pasa, se imprimen en stderr.

def _avisar(avisos: list[str] | None, texto: str) -> None:
    if avisos is None:
        print(f"aviso: {texto}", file=sys.stderr)
    else:
        avisos.append(texto)


# --------------------------------------------------------------------------
# 1. Credenciales
# --------------------------------------------------------------------------

def leer_credenciales(ruta_env: Path | str | None = None) -> dict[str, str]:
    """Junta las tres credenciales desde el archivo .env y el entorno.

    Si una variable de entorno está definida, gana sobre el archivo (así se
    puede cambiar un valor sin editar el .env). El archivo puede no existir si
    todo viene del entorno. Los mensajes de error nombran las claves que faltan,
    nunca sus valores.
    """
    ruta = Path(ruta_env) if ruta_env else ENV_POR_DEFECTO
    valores: dict[str, str] = {}

    if ruta.exists():
        for linea in ruta.read_text(encoding="utf-8-sig").splitlines():
            linea = linea.strip()
            if not linea or linea.startswith("#") or "=" not in linea:
                continue
            clave, _, valor = linea.partition("=")
            valor = valor.strip()
            # Quita comillas alrededor del valor: CLAVE="abc" -> abc
            if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "'\"":
                valor = valor[1:-1]
            valores[clave.strip()] = valor

    for clave in CLAVES:
        if os.environ.get(clave):
            valores[clave] = os.environ[clave]

    faltan = [c for c in CLAVES if not valores.get(c)]
    if faltan:
        donde = ruta.name if ruta.exists() else f"{ruta} (no existe)"
        raise ErrorTienda(
            f"Faltan credenciales: {', '.join(faltan)}. Defínelas en {donde} "
            "o como variables de entorno."
        )
    return {c: valores[c] for c in CLAVES}


def dominio_tienda(tienda: str) -> str:
    """Normaliza SHOPIFY_STORE a 'nombre.myshopify.com'.

    Acepta 'tallerlepra', 'tallerlepra.myshopify.com' o la URL completa. El
    dominio de la tienda no es secreto, así que sí puede aparecer en mensajes.
    """
    tienda = tienda.strip().lower()
    for prefijo in ("https://", "http://"):
        if tienda.startswith(prefijo):
            tienda = tienda[len(prefijo):]
    tienda = tienda.split("/")[0]
    if not tienda.endswith(".myshopify.com"):
        tienda += ".myshopify.com"
    nombre = tienda[: -len(".myshopify.com")]
    if not nombre or not all(c.isalnum() or c == "-" for c in nombre):
        raise ErrorTienda(
            "SHOPIFY_STORE no es válido: debe ser el identificador de la tienda "
            "(letras, números y guiones), por ejemplo 'tallerlepra'."
        )
    return tienda


# --------------------------------------------------------------------------
# 2. Transporte HTTP
# --------------------------------------------------------------------------
# Toda la red pasa por UNA función: `transporte(url, cuerpo, cabeceras)`, que
# devuelve (código HTTP, texto de la respuesta, cabeceras de la respuesta).
# Las pruebas reemplazan esta función por una falsa y así nunca tocan la red.

@dataclass
class Respuesta:
    estado: int
    texto: str
    cabeceras: dict[str, str]


Transporte = Callable[[str, bytes, dict[str, str]], Respuesta]


def transporte_urllib(url: str, cuerpo: bytes, cabeceras: dict[str, str]) -> Respuesta:
    """Hace un POST real con la biblioteca estándar."""
    peticion = urllib.request.Request(url, data=cuerpo, headers=cabeceras, method="POST")
    host = urllib.parse.urlsplit(url).netloc
    try:
        with urllib.request.urlopen(peticion, timeout=TIEMPO_MAXIMO) as r:
            return Respuesta(r.status, r.read().decode("utf-8"), dict(r.headers))
    except urllib.error.HTTPError as e:
        # Un 4xx o 5xx no es una excepción para nosotros: lo decide quien llama.
        texto = e.read().decode("utf-8", errors="replace")
        return Respuesta(e.code, texto, dict(e.headers or {}))
    except urllib.error.URLError as e:
        if isinstance(e.reason, TimeoutError):
            raise ErrorTienda(f"Tiempo agotado ({TIEMPO_MAXIMO} s) esperando a {host}.") from None
        if isinstance(e.reason, socket.gaierror):
            raise ErrorTienda(
                f"No se encontró la tienda {host}. Revisa SHOPIFY_STORE."
            ) from None
        raise ErrorTienda(f"No se pudo conectar con {host}: {e.reason}") from None
    except TimeoutError:   # en Python 3.10+, socket.timeout es TimeoutError
        raise ErrorTienda(f"Tiempo agotado ({TIEMPO_MAXIMO} s) esperando a {host}.") from None


def _leer_json(r: Respuesta) -> dict:
    try:
        return json.loads(r.texto) if r.texto else {}
    except json.JSONDecodeError:
        return {}


# --------------------------------------------------------------------------
# 2. Cliente de la API GraphQL Admin
# --------------------------------------------------------------------------

class ApiShopify:
    """Pide el token y envía consultas GraphQL a la Admin API.

    El token solo vive en memoria (`self._token`). Si la tienda responde 401
    (token vencido o revocado), se pide uno nuevo una sola vez y se reintenta.
    """

    def __init__(
        self,
        credenciales: dict[str, str],
        transporte: Transporte = transporte_urllib,
        esperar: Callable[[float], None] = time.sleep,
        version: str = API_VERSION,
    ) -> None:
        self.dominio = dominio_tienda(credenciales["SHOPIFY_STORE"])
        self._client_id = credenciales["SHOPIFY_CLIENT_ID"]
        self._client_secret = credenciales["SHOPIFY_CLIENT_SECRET"]
        self._token: str | None = None
        self._transporte = transporte
        self._esperar = esperar          # time.sleep; en las pruebas, una función que no espera
        self.version = version

    @classmethod
    def desde_env(cls, ruta_env: Path | str | None = None) -> "ApiShopify":
        return cls(leer_credenciales(ruta_env))

    def __repr__(self) -> str:
        # Sin credenciales ni token, por si alguien imprime el objeto.
        return f"<ApiShopify {self.dominio} api={self.version}>"

    # -- token ---------------------------------------------------------------

    def _pedir_token(self) -> None:
        cuerpo = urllib.parse.urlencode({
            "grant_type": "client_credentials",
            "client_id": self._client_id,
            "client_secret": self._client_secret,
        }).encode()
        r = self._transporte(
            f"https://{self.dominio}/admin/oauth/access_token",
            cuerpo,
            {"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"},
        )
        datos = _leer_json(r)
        if r.estado == 404:
            raise ErrorTienda(f"La tienda {self.dominio} no existe. Revisa SHOPIFY_STORE.")
        if r.estado != 200 or "access_token" not in datos:
            # Solo se muestra el código de error de Shopify (por ejemplo
            # "invalid_client" o "shop_not_permitted"), nunca el cuerpo
            # completo ni lo que enviamos.
            codigo = datos.get("error") if isinstance(datos.get("error"), str) else "sin detalle"
            raise ErrorTienda(
                f"La tienda rechazó las credenciales (HTTP {r.estado}, {codigo}). "
                "Revisa SHOPIFY_CLIENT_ID y SHOPIFY_CLIENT_SECRET, y que la tienda "
                "pertenezca a la misma organización que la app."
            )
        self._token = datos["access_token"]

    # -- consultas -----------------------------------------------------------

    def graphql(self, consulta: str, variables: dict | None = None) -> dict:
        """Envía una consulta o mutación y devuelve `data`.

        Reintenta, esperando, cuando la API indica que se superó el límite de
        tasa (HTTP 429 o error GraphQL con código THROTTLED).
        """
        if self._token is None:
            self._pedir_token()

        url = f"https://{self.dominio}/admin/api/{self.version}/graphql.json"
        cuerpo = json.dumps({"query": consulta, "variables": variables or {}}).encode()
        ya_renovo_token = False

        for intento in range(REINTENTOS_TASA + 1):
            r = self._transporte(url, cuerpo, {
                "Content-Type": "application/json",
                "Accept": "application/json",
                "X-Shopify-Access-Token": self._token or "",
            })
            datos = _leer_json(r)

            if r.estado == 401 and not ya_renovo_token:
                # El token venció o fue revocado: se pide otro y se repite.
                self._pedir_token()
                ya_renovo_token = True
                continue
            if r.estado in (401, 403):
                raise ErrorTienda(
                    f"La tienda negó el acceso (HTTP {r.estado}). Revisa los permisos "
                    "(scopes) de la app."
                )
            if r.estado == 404:
                raise ErrorTienda(
                    f"No existe la API {self.version} en {self.dominio} (HTTP 404)."
                )
            if r.estado == 429 or _fue_limitado(datos):
                if intento == REINTENTOS_TASA:
                    break
                self._esperar(_segundos_de_espera(r, datos, intento))
                continue
            if r.estado >= 500:
                raise ErrorTienda(f"Error del servidor de Shopify (HTTP {r.estado}). Intenta más tarde.")
            if r.estado != 200:
                raise ErrorTienda(f"Respuesta inesperada de Shopify (HTTP {r.estado}).")
            if datos.get("errors"):
                mensajes = "; ".join(
                    str(e.get("message", e)) if isinstance(e, dict) else str(e)
                    for e in (datos["errors"] if isinstance(datos["errors"], list) else [datos["errors"]])
                )
                raise ErrorTienda(f"Error en la consulta GraphQL: {mensajes[:500]}")
            if not isinstance(datos.get("data"), dict):
                raise ErrorTienda(RESPUESTA_INESPERADA)
            return datos["data"]

        raise ErrorTienda(
            f"Se superó el límite de tasa de la API y no se liberó tras {REINTENTOS_TASA} reintentos."
        )


def _fue_limitado(datos: dict) -> bool:
    """¿La respuesta dice que se acabó el cupo de la API?

    Se reconoce por un error GraphQL con `extensions.code == "THROTTLED"`.
    No comprobado: la página de límites de Shopify leída el 21-nov-2026 no
    nombra ese código; es el que se observa en la práctica. Por eso también se
    reintenta ante un HTTP 429.
    """
    errores = datos.get("errors")
    if not isinstance(errores, list):
        return False
    return any(
        isinstance(e, dict) and (e.get("extensions") or {}).get("code") == "THROTTLED"
        for e in errores
    )


def _segundos_de_espera(r: Respuesta, datos: dict, intento: int) -> float:
    """Cuánto esperar antes de reintentar.

    1. Si Shopify manda la cabecera Retry-After, se respeta.
    2. Si la respuesta trae `extensions.cost` (documentado), se espera lo justo
       para que el cupo se rellene: (costo pedido - disponible) / ritmo.
    3. Si no, espera exponencial: 1, 2, 4, 8... segundos.
    """
    for clave, valor in r.cabeceras.items():
        if clave.lower() == "retry-after":
            try:
                return max(float(valor), 0.5)
            except ValueError:
                break
    costo = (datos.get("extensions") or {}).get("cost") or {}
    estado = costo.get("throttleStatus") or {}
    try:
        faltan = float(costo["requestedQueryCost"]) - float(estado["currentlyAvailable"])
        return max(faltan / float(estado["restoreRate"]), 0.5)
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return float(2 ** intento)


def _paginar(api: ApiShopify, consulta: str, variables: dict, ruta: tuple[str, ...]) -> list[dict]:
    """Recorre todas las páginas de una conexión GraphQL y junta sus nodos.

    `ruta` indica dónde está la conexión dentro de `data`, por ejemplo
    ("productVariants",) o ("customer", "orders"). La consulta debe aceptar la
    variable `$despues` y pedir `pageInfo { hasNextPage endCursor }`.
    """
    nodos: list[dict] = []
    despues = None
    while True:
        datos = api.graphql(consulta, {**variables, "despues": despues})
        conexion = datos
        for paso in ruta:
            conexion = conexion.get(paso) if conexion else None
        if conexion is None:
            return nodos
        try:
            nodos.extend(conexion["nodes"])
            info = conexion["pageInfo"]
            if not info["hasNextPage"]:
                return nodos
            despues = info["endCursor"]
        except (KeyError, TypeError):
            raise ErrorTienda(RESPUESTA_INESPERADA) from None


# --------------------------------------------------------------------------
# 3. Lectura: catálogo
# --------------------------------------------------------------------------
# Se piden las VARIANTES directamente (una lista plana, una sola paginación),
# porque un `Producto` del componente equivale a una variante de Shopify.
# El estado del producto (ACTIVE, DRAFT, ARCHIVED) se filtra aquí en Python.

CONSULTA_VARIANTES = """
query Variantes($despues: String) {
  productVariants(first: %d, after: $despues) {
    pageInfo { hasNextPage endCursor }
    nodes {
      id
      sku
      price
      inventoryQuantity
      product { title productType tags status }
    }
  }
}
""" % TAMANO_PAGINA


def a_pesos(monto) -> int | None:
    """Convierte un monto de Shopify ("12990.0") a un entero de pesos.

    Shopify entrega el dinero como texto decimal. En CLP no hay centavos, así
    que un valor con decimales distintos de cero es un dato inválido: se
    devuelve None y quien llama decide qué hacer.
    """
    try:
        valor = Decimal(str(monto))
    except (InvalidOperation, ValueError):
        return None
    if valor != valor.to_integral_value():
        return None
    return int(valor)


def variante_a_producto(nodo: dict, avisos: list[str] | None = None) -> Producto | None:
    """Traduce una variante de Shopify a `Producto`, o None si no sirve.

    Aquí se validan las precondiciones que las tres versiones del carrito NO
    validan: SKU presente, precio entero mayor que 0, stock entero (nunca None)
    y etiquetas como tupla.
    """
    sku = (nodo.get("sku") or "").strip()
    producto = nodo["product"]
    titulo = producto["title"]

    if not sku:
        _avisar(avisos, f"se descarta una variante de '{titulo}' porque no tiene SKU")
        return None

    precio = a_pesos(nodo.get("price"))
    if precio is None or precio <= 0:
        _avisar(avisos, f"se descarta {sku}: el precio {nodo.get('price')!r} no es un entero mayor que 0")
        return None

    stock = nodo.get("inventoryQuantity")
    if stock is None:
        # Pasa cuando la variante no tiene seguimiento de inventario. No
        # sabemos cuántas hay, así que se trata como no disponible.
        _avisar(avisos, f"{sku} no informa stock (inventario sin seguimiento): se usa 0")
        stock = 0
    elif stock < 0:
        # Shopify permite stock negativo si se vendió de más.
        _avisar(avisos, f"{sku} tiene stock negativo ({stock}): se usa 0")
        stock = 0

    return Producto(
        sku=sku,
        nombre=titulo,
        categoria=producto.get("productType") or "",
        precio=precio,
        stock=int(stock),
        etiquetas=tuple(producto.get("tags") or ()),
        variant_id=nodo["id"],
    )


def obtener_catalogo(api: ApiShopify, avisos: list[str] | None = None) -> tuple[Producto, ...]:
    """Devuelve los productos ACTIVOS de la tienda, uno por variante."""
    nodos = _paginar(api, CONSULTA_VARIANTES, {}, ("productVariants",))

    catalogo: list[Producto] = []
    vistos: set[str] = set()
    for nodo in nodos:
        if nodo["product"].get("status") != "ACTIVE":
            continue                       # borradores y archivados no se venden
        p = variante_a_producto(nodo, avisos)
        if p is None:
            continue
        if p.sku in vistos:
            _avisar(avisos, f"el SKU {p.sku} está repetido: se conserva el primero y se ignora '{p.nombre}'")
            continue
        vistos.add(p.sku)
        catalogo.append(p)
    return tuple(catalogo)


# --------------------------------------------------------------------------
# 3. Lectura: cliente e historial
# --------------------------------------------------------------------------

CONSULTA_CLIENTE = """
query BuscarCliente($q: String!) {
  customers(first: 2, query: $q) {
    nodes { id displayName }
  }
}
"""

CONSULTA_PEDIDOS = """
query Pedidos($id: ID!, $despues: String) {
  customer(id: $id) {
    orders(first: %d, after: $despues) {
      pageInfo { hasNextPage endCursor }
      nodes {
        name
        processedAt
        lineItems(first: 100) {
          pageInfo { hasNextPage }
          nodes { sku quantity currentQuantity }
        }
      }
    }
  }
}
""" % TAMANO_PAGINA


CONSULTA_ZONA = "{ shop { ianaTimezone } }"


def zona_de_la_tienda(api: ApiShopify, avisos: list[str] | None = None) -> tzinfo:
    """Zona horaria de la tienda, por ejemplo ZoneInfo('America/Santiago').

    Si no se puede obtener (la consulta falla, la tienda no informa zona o
    `zoneinfo` no conoce el nombre), se usa UTC y se avisa. Que la zona falte
    no es motivo para detener el programa: solo afecta a los pedidos hechos
    cerca de la medianoche.
    """
    try:
        nombre = api.graphql(CONSULTA_ZONA)["shop"]["ianaTimezone"]
    except (ErrorTienda, KeyError, TypeError):
        _avisar(avisos, "no se pudo obtener la zona horaria de la tienda: las fechas de compra se calculan en UTC")
        return timezone.utc
    try:
        return ZoneInfo(nombre)
    except (ZoneInfoNotFoundError, ValueError, TypeError):
        # En Windows esto pasa si no está instalado el paquete tzdata.
        _avisar(avisos, f"zoneinfo no conoce la zona {nombre!r} (¿falta tzdata?): las fechas de compra se calculan en UTC")
        return timezone.utc


def fecha_local(texto: str, zona: tzinfo = timezone.utc) -> date:
    """Fecha de un instante de Shopify vista en `zona`.

    '2026-07-13T01:00:00Z' en America/Santiago (UTC-4 en julio) son las 21:00
    del 12 de julio, así que devuelve date(2026, 7, 12). En UTC devolvería el 13.
    """
    momento = datetime.fromisoformat(texto.replace("Z", "+00:00"))
    if momento.tzinfo is None:
        momento = momento.replace(tzinfo=timezone.utc)
    return momento.astimezone(zona).date()


def pedidos_a_historial(
    pedidos: list[dict], avisos: list[str] | None = None, zona: tzinfo = timezone.utc
) -> tuple[Compra, ...]:
    """Una `Compra` por cada línea de pedido con SKU.

    - La fecha sale de `processedAt`, no de `createdAt` (ver el docstring del
      módulo), convertida a la zona horaria `zona` de la tienda.
    - La cantidad es `currentQuantity` (descuenta devoluciones y líneas
      eliminadas), no `quantity`. Una línea devuelta por completo queda en 0
      y no cuenta como compra.
    - Las compras quedan ordenadas por momento de proceso, de la más antigua a
      la más reciente. Si dos líneas comparten fecha, conservan el orden en que
      vinieron (la ordenación de Python es estable).
    """
    filas: list[tuple[str, Compra]] = []
    for pedido in pedidos:
        if pedido["lineItems"]["pageInfo"]["hasNextPage"]:
            _avisar(avisos, f"el pedido {pedido['name']} tiene más de 100 líneas: solo se leen las primeras 100")
        fecha = fecha_local(pedido["processedAt"], zona)
        for linea in pedido["lineItems"]["nodes"]:
            sku = (linea.get("sku") or "").strip()
            if not sku:
                continue                   # sin SKU no se puede reponer
            cantidad = linea["currentQuantity"]
            if cantidad <= 0:
                _avisar(avisos, f"en {pedido['name']}, {sku} fue devuelto o eliminado: no cuenta como compra")
                continue
            filas.append((pedido["processedAt"], Compra(sku=sku, fecha=fecha, cantidad=cantidad)))

    filas.sort(key=lambda fila: datetime.fromisoformat(fila[0].replace("Z", "+00:00")))
    return tuple(compra for _, compra in filas)


def _correo_valido(correo: str) -> bool:
    # Validación mínima, para no romper la sintaxis de búsqueda de Shopify.
    # También cualquier espacio en blanco y "*" (comodín de la búsqueda).
    return "@" in correo and not any(c.isspace() or c in "\"'\\:()*" for c in correo)


def obtener_cliente(
    api: ApiShopify, correo: str, presupuesto: int, avisos: list[str] | None = None
) -> Cliente:
    """Busca al cliente por correo y arma su `Cliente` con el historial.

    El presupuesto no existe en Shopify: lo entrega quien llama.
    """
    correo = correo.strip()
    if not _correo_valido(correo):
        raise ErrorTienda(f"El correo {correo!r} no es válido.")
    if presupuesto < 0:
        raise ErrorTienda("El presupuesto no puede ser negativo.")

    # Entre comillas: la documentación indica que así la búsqueda es exacta.
    try:
        encontrados = api.graphql(CONSULTA_CLIENTE, {"q": f'email:"{correo}"'})["customers"]["nodes"]
    except (KeyError, TypeError):
        raise ErrorTienda(RESPUESTA_INESPERADA) from None
    if not encontrados:
        raise ErrorTienda(f"No hay un cliente con el correo {correo} en la tienda.")
    if len(encontrados) > 1:
        _avisar(avisos, f"hay más de un cliente con el correo {correo}: se usa el primero")
    nodo = encontrados[0]

    pedidos = _paginar(api, CONSULTA_PEDIDOS, {"id": nodo["id"]}, ("customer", "orders"))
    zona = zona_de_la_tienda(api, avisos)
    return Cliente(
        id=nodo["id"],
        nombre=nodo.get("displayName") or correo,
        presupuesto=presupuesto,
        historial=pedidos_a_historial(pedidos, avisos, zona),
    )


def armar_contexto(
    api: ApiShopify,
    correo: str,
    fecha: date,
    evento: str | None,
    presupuesto: int,
    max_items: int = 6,
    max_por_categoria: int = 2,
    avisos: list[str] | None = None,
) -> Contexto:
    """Une catálogo y cliente en el `Contexto` que reciben las tres versiones.

    `fecha` y `evento` no vienen de la tienda: los decide quien llama. Así se
    puede simular, por ejemplo, el 10 de diciembre sin falsificar datos.
    """
    return Contexto(
        fecha=fecha,
        cliente=obtener_cliente(api, correo, presupuesto, avisos),
        catalogo=obtener_catalogo(api, avisos),
        evento=evento,
        max_items=max_items,
        max_por_categoria=max_por_categoria,
    )


# --------------------------------------------------------------------------
# 4. Escritura: borrador de pedido
# --------------------------------------------------------------------------

MUTACION_BORRADOR = """
mutation CrearBorrador($input: DraftOrderInput!) {
  draftOrderCreate(input: $input) {
    draftOrder {
      id
      name
      invoiceUrl
      totalPriceSet { shopMoney { amount currencyCode } }
    }
    userErrors { field message }
  }
}
"""


def armar_entrada_borrador(
    resultado: ResultadoCarrito, correo: str, catalogo: tuple[Producto, ...]
) -> dict:
    """Arma el `DraftOrderInput` sin enviarlo (así se puede probar solo).

    - Una línea por `LineaCarrito`. `LineaCarrito` no trae el id de la
      variante, así que se busca por SKU en el catálogo.
    - El motivo de cada línea va como atributo personalizado "motivo".
    - UN solo descuento a nivel de pedido, de monto fijo, igual a
      `resultado.descuento`, con los nombres de las promociones como título.
    """
    if not resultado.disparado or not resultado.lineas:
        raise ErrorTienda("El carrito está vacío: no hay nada que crear.")

    por_sku = {p.sku: p for p in catalogo}
    lineas = []
    for linea in resultado.lineas:
        producto = por_sku.get(linea.sku)
        if producto is None or not producto.variant_id:
            raise ErrorTienda(f"El SKU {linea.sku} no está en el catálogo de la tienda: no se crea el borrador.")
        lineas.append({
            "variantId": producto.variant_id,
            "quantity": linea.cantidad,
            "customAttributes": [{"key": "motivo", "value": linea.motivo}],
        })

    entrada: dict = {
        "email": correo,
        "tags": [ETIQUETA_BORRADOR],
        "note": "Carrito sugerido por el componente del taller.",
        "lineItems": lineas,
    }
    if resultado.descuento > 0:
        entrada["appliedDiscount"] = {
            "valueType": "FIXED_AMOUNT",
            "value": float(resultado.descuento),
            "title": ", ".join(resultado.promociones) or "descuento",
        }
    return entrada


@dataclass(frozen=True)
class Borrador:
    id: str
    nombre: str
    total: int
    enlace_pago: str | None


def crear_borrador(
    api: ApiShopify,
    resultado: ResultadoCarrito,
    correo: str,
    catalogo: tuple[Producto, ...],
    avisos: list[str] | None = None,
) -> Borrador:
    """Crea UN borrador de pedido en la tienda. ESTA FUNCIÓN ESCRIBE."""
    entrada = armar_entrada_borrador(resultado, correo, catalogo)
    respuesta = api.graphql(MUTACION_BORRADOR, {"input": entrada})

    try:
        datos = respuesta["draftOrderCreate"]
        if datos["userErrors"]:
            detalle = "; ".join(f"{e.get('field')}: {e.get('message')}" for e in datos["userErrors"])
            raise ErrorTienda(f"Shopify no creó el borrador: {detalle}")
        borrador = datos["draftOrder"]
        total = a_pesos(borrador["totalPriceSet"]["shopMoney"]["amount"])
        id_, nombre = borrador["id"], borrador["name"]
    except (KeyError, TypeError):
        raise ErrorTienda("Shopify respondió sin los datos del borrador: revisa en la tienda si se creó.") from None
    if total is None:
        raise ErrorTienda("Shopify devolvió un total con decimales, inesperado en CLP.")
    if total != resultado.total:
        # Puede pasar si la tienda suma impuestos o envío al borrador.
        _avisar(avisos, f"el total de Shopify ({total}) difiere del calculado por el carrito ({resultado.total})")

    return Borrador(
        id=id_,
        nombre=nombre,
        total=total,
        enlace_pago=borrador.get("invoiceUrl"),
    )
