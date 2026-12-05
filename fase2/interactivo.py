"""Modalidad interactiva: el cliente ajusta el carrito sugerido con ✔ y ✘.

Este archivo es SOLO la capa de pantalla. Toda la lógica (qué se acepta, qué
se rechaza, qué se sugiere, cuánto cuesta) la decide `ajustar_carrito` de la
versión elegida (docs/especificacion_interactiva_v2.md, secciones 3 y 9).
Aquí solo se lee lo que hace el cliente, se arma la lista de `Ajuste` y se
muestra el resultado.

    cd fase2
    python interactivo.py --correo cliente.demo@example.com --fecha 2026-09-15 --version imperativa
    python interactivo.py --correo cliente.demo@example.com --fecha 2026-09-15 --version oo --terminal

Por defecto abre una página local (solo en 127.0.0.1). Con --terminal, todo
ocurre en la consola. Sin --crear no se escribe nada en la tienda: "Confirmar
pedido" solo muestra lo que se crearía.

Decisiones de esta capa (no están en la especificación):
- La página usa formularios POST sin JavaScript y responde con una
  redirección (303) a la página principal, para que recargar el navegador no
  repita la última acción.
- Además de ✔/✘ en las sugerencias, hay un selector "Agregar un producto"
  con todo el catálogo, porque la acción `agregar` también vale para
  productos que nadie sugirió.
- El botón + no se desactiva al llegar al stock: el rechazo lo explica
  `ajustar_carrito` con su mensaje.
- Con --crear, el borrador se crea una sola vez por sesión, aunque se pulse
  "Confirmar" de nuevo.
"""

from __future__ import annotations

import argparse
import dataclasses
import html
import secrets
import sys
import threading
import urllib.parse
import webbrowser
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))

from demo import clp  # noqa: E402  (mismo formato de montos que la demo)
from src.comun import tienda_api  # noqa: E402
from src.comun.modelos import (  # noqa: E402
    Ajuste, Cliente, Contexto, Producto, ResultadoAjuste, ResultadoCarrito,
)
from src.funcional import carrito as funcional  # noqa: E402
from src.imperativo import carrito as imperativo  # noqa: E402
from src.oo import carrito as oo  # noqa: E402

# Nombre en la línea de comandos -> (nombre para mostrar, módulo con armar_carrito y ajustar_carrito)
VERSIONES = {
    "imperativa": ("Imperativa", imperativo),
    "oo": ("Orientada a objetos", oo),
    "funcional": ("Funcional", funcional),
}


# --------------------------------------------------------------------------
# Sesión: el estado de la pantalla
# --------------------------------------------------------------------------
# Lo único que se guarda entre acciones es la lista de ajustes. El carrito no
# se guarda: se recalcula entero con ajustar_carrito(ctx, propuesta, ajustes)
# cada vez, como pide la especificación (sección 3.6).

class Sesion:
    def __init__(
        self,
        cliente: Cliente,
        catalogo: tuple[Producto, ...],
        fecha: date,
        version: str,
        correo: str,
        api: tienda_api.ApiShopify | None = None,
        crear: bool = False,
    ) -> None:
        self.cliente_base = cliente          # sin presupuesto todavía
        self.catalogo = catalogo
        self.fecha = fecha
        self.version = version
        self.nombre_version, modulo = VERSIONES[version]
        self.armar = modulo.armar_carrito
        self.ajustar = modulo.ajustar_carrito
        self.correo = correo
        self.api = api
        self.crear = crear

        self.ctx: Contexto | None = None     # existe después de iniciar()
        self.propuesta: ResultadoCarrito | None = None
        self.ajustes: list[Ajuste] = []
        self.confirmacion: dict | None = None
        self.error: str | None = None

    @property
    def iniciada(self) -> bool:
        return self.ctx is not None

    @property
    def bloqueada(self) -> bool:
        """El borrador ya se creó, o se intentó crear y no se sabe si quedó en la tienda."""
        return self.confirmacion is not None and bool(
            self.confirmacion.get("creado") or self.confirmacion.get("intentado"))

    def iniciar(self, evento: str | None, presupuesto: int) -> None:
        """Arma la propuesta con el evento y el presupuesto que dio el cliente."""
        if self.bloqueada:
            return                           # como en aplicar(): no se arma otro pedido
        evento = evento.replace("﻿", "").strip() if evento else None
        cliente = dataclasses.replace(self.cliente_base, presupuesto=presupuesto)
        self.ctx = Contexto(self.fecha, cliente, self.catalogo, evento or None)
        self.propuesta = self.armar(self.ctx)
        self.ajustes = []
        self.confirmacion = None

    def estado(self) -> ResultadoAjuste:
        """El carrito actual: la lista COMPLETA de ajustes, entregada entera."""
        assert self.ctx is not None and self.propuesta is not None
        return self.ajustar(self.ctx, self.propuesta, tuple(self.ajustes))

    def aplicar(self, ajuste: Ajuste) -> None:
        if self.bloqueada:
            return                           # el pedido ya se creó (o se intentó): no se ajusta más
        self.ajustes.append(ajuste)
        self.confirmacion = None             # una simulación anterior ya no vale

    def producto(self, sku: str) -> Producto | None:
        return next((p for p in self.catalogo if p.sku == sku), None)

    def confirmar(self) -> dict:
        """Sin --crear, describe lo que se crearía. Con --crear, crea UN borrador."""
        if self.bloqueada:
            return self.confirmacion         # nunca se crea un segundo borrador
        carrito = self.estado().carrito
        if not carrito.disparado or not carrito.lineas:
            self.confirmacion = {"creado": False, "vacio": True, "carrito": carrito}
            return self.confirmacion
        if not self.crear or self.api is None:
            self.confirmacion = {"creado": False, "vacio": False, "carrito": carrito}
            return self.confirmacion
        avisos: list[str] = []
        try:
            borrador = tienda_api.crear_borrador(self.api, carrito, self.correo, self.catalogo, avisos)
        except Exception:
            # La mutación pudo llegar a Shopify aunque la respuesta fallara: no se reintenta.
            self.confirmacion = {"creado": False, "intentado": True, "vacio": False, "carrito": carrito}
            raise
        self.confirmacion = {"creado": True, "vacio": False, "carrito": carrito,
                             "borrador": borrador, "avisos": avisos}
        return self.confirmacion


AVISO_INTENTADO = ("No se sabe si se creó el borrador: revisa los borradores en Shopify "
                   "antes de reintentar.")


def cargar_sesion(args: argparse.Namespace, api: tienda_api.ApiShopify | None = None,
                  avisos: list[str] | None = None) -> Sesion:
    """Lee cliente y catálogo de la tienda (solo lectura) y arma la sesión."""
    if api is None:
        api = tienda_api.ApiShopify.desde_env(args.env)
    cliente = tienda_api.obtener_cliente(api, args.correo, 0, avisos)
    catalogo = tienda_api.obtener_catalogo(api, avisos)
    return Sesion(cliente, catalogo, args.fecha, args.version, args.correo, api, args.crear)


# --------------------------------------------------------------------------
# Página local (http.server, sin JavaScript)
# --------------------------------------------------------------------------

def e(texto) -> str:
    """Escapa cualquier texto antes de ponerlo en el HTML (nombres, etiquetas, mensajes)."""
    return html.escape(str(texto), quote=True)


ESTILO = """
body{font-family:system-ui,Segoe UI,Arial,sans-serif;max-width:860px;margin:24px auto;padding:0 16px;color:#1d1d1f;background:#fafafa}
h1{font-size:1.4rem;margin-bottom:4px} .sub{color:#555;margin-top:0}
.caja{background:#fff;border:1px solid #ddd;border-radius:8px;padding:16px;margin:16px 0}
table{width:100%;border-collapse:collapse} th,td{padding:8px 6px;border-bottom:1px solid #eee;text-align:left;vertical-align:middle}
td.num,th.num{text-align:right;white-space:nowrap} .motivo{color:#555;font-size:.9rem}
form{display:inline} button{font-size:1rem;padding:4px 10px;border-radius:6px;border:1px solid #888;background:#fff;cursor:pointer}
button:disabled{opacity:.35;cursor:not-allowed}
.ok{border-color:#1a7f37;color:#1a7f37} .no{border-color:#b42318;color:#b42318}
.principal{background:#1d4ed8;color:#fff;border-color:#1d4ed8;padding:8px 16px}
.sugerencias{background:#f3f7ff;border-top:2px dashed #9db3e8} .sugerencias td{color:#333}
.rechazo{background:#fff4f2;border-left:4px solid #b42318;padding:8px 12px;margin:6px 0}
.aviso{background:#fffbe6;border-left:4px solid #b7791f;padding:8px 12px;margin:6px 0}
.exito{background:#ecfdf3;border-left:4px solid #1a7f37;padding:8px 12px}
.totales td{border:none;padding:4px 6px} label{margin-right:12px}
input,select{font-size:1rem;padding:4px}
"""


def _form(token: str, ruta: str, campos: dict, boton: str, etiqueta: str,
          clase: str = "", desactivado: bool = False) -> str:
    ocultos = "".join(f'<input type="hidden" name="{e(k)}" value="{e(v)}">' for k, v in campos.items())
    dis = " disabled" if desactivado else ""
    return (f'<form method="post" action="{ruta}"><input type="hidden" name="token" value="{e(token)}">'
            f'{ocultos}<button class="{clase}" aria-label="{e(etiqueta)}" title="{e(etiqueta)}"{dis}>'
            f'{e(boton)}</button></form>')


def pagina(sesion: Sesion, token: str) -> str:
    """Toda la página como texto HTML. Función pura: fácil de probar."""
    c = sesion.cliente_base
    partes = [
        '<!doctype html><html lang="es"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        f"<title>Carrito sugerido</title><style>{ESTILO}</style></head><body>",
        "<h1>Carrito sugerido</h1>",
        f'<p class="sub">{e(c.nombre)} · fecha {e(sesion.fecha.isoformat())} · versión {e(sesion.nombre_version)}'
        f'{" · <strong>modo CREAR</strong>" if sesion.crear else " · simulación (no escribe en la tienda)"}</p>',
    ]
    if sesion.error:
        partes.append(f'<div class="rechazo" role="alert">{e(sesion.error)}</div>')

    if not sesion.iniciada:
        partes.append(
            '<div class="caja"><form method="post" action="/iniciar">'
            f'<input type="hidden" name="token" value="{e(token)}">'
            '<p><label>Evento (opcional): <input name="evento" placeholder="por ejemplo navidad"></label></p>'
            '<p><label>Presupuesto en pesos: <input name="presupuesto" inputmode="numeric" required></label></p>'
            '<button class="principal">Armar mi carrito</button></form></div></body></html>'
        )
        return "".join(partes)

    ctx = sesion.ctx
    r = sesion.estado()
    carrito = r.carrito
    partes.append(f'<p class="sub">Evento: {e(ctx.evento or "ninguno")} · presupuesto {e(clp(ctx.cliente.presupuesto))}</p>')

    for texto in r.rechazos:
        partes.append(f'<div class="rechazo" role="status">No se pudo: {e(texto)}</div>')

    bloqueado = sesion.bloqueada
    partes.append('<div class="caja"><table><thead><tr><th>Producto</th><th class="num">Precio</th>'
                  '<th class="num">Cantidad</th><th class="num">Subtotal</th><th></th></tr></thead><tbody>')
    if not carrito.lineas:
        partes.append('<tr><td colspan="5">El carrito está vacío.</td></tr>')
    for l in carrito.lineas:
        p = sesion.producto(l.sku)
        nombre = p.nombre if p else l.sku
        menos = _form(token, "/ajuste", {"accion": "cambiar", "sku": l.sku, "cantidad": l.cantidad - 1},
                      "−", f"Quitar una unidad de {nombre}", desactivado=l.cantidad <= 1 or bloqueado)
        mas = _form(token, "/ajuste", {"accion": "cambiar", "sku": l.sku, "cantidad": l.cantidad + 1},
                    "+", f"Agregar una unidad de {nombre}", desactivado=bloqueado)
        quitar = _form(token, "/ajuste", {"accion": "quitar", "sku": l.sku},
                       "✘", f"Quitar {nombre} del carrito", "no", desactivado=bloqueado)
        partes.append(
            f'<tr><td><strong>{e(nombre)}</strong> <small>({e(l.sku)})</small>'
            f'<div class="motivo">{e(l.motivo)}</div></td>'
            f'<td class="num">{e(clp(l.precio_unitario))}</td>'
            f'<td class="num">{menos} {e(l.cantidad)} {mas}</td>'
            f'<td class="num">{e(clp(l.precio_unitario * l.cantidad))}</td><td>{quitar}</td></tr>'
        )

    # Sugerencias: DENTRO del carrito, debajo de las líneas; no suman al total.
    if r.sugerencias and not bloqueado:
        partes.append('<tr class="sugerencias"><th colspan="5">Te sugerimos <small>(no suma al total hasta que lo aceptes)</small></th></tr>')
        for s in r.sugerencias:
            p = sesion.producto(s.sku)
            o = sesion.producto(s.origen)
            nombre = p.nombre if p else s.sku
            si = _form(token, "/ajuste", {"accion": "agregar", "sku": s.sku}, "✔", f"Aceptar {nombre}", "ok")
            no = _form(token, "/ajuste", {"accion": "descartar", "sku": s.sku}, "✘", f"Rechazar {nombre}", "no")
            partes.append(
                f'<tr class="sugerencias"><td>{e(nombre)} <small>({e(s.sku)})</small>'
                f'<div class="motivo">complementa a {e(o.nombre if o else s.origen)}</div></td>'
                f'<td class="num">{e(clp(p.precio)) if p else ""}</td><td class="num">1</td><td></td>'
                f'<td>{si} {no}</td></tr>'
            )
    partes.append("</tbody></table>")

    partes.append('<table class="totales">')
    partes.append(f'<tr><td>Subtotal</td><td class="num">{e(clp(carrito.subtotal))}</td></tr>')
    if carrito.descuento:
        partes.append(f'<tr><td>Descuento ({e(", ".join(carrito.promociones))})</td>'
                      f'<td class="num">{e(clp(-carrito.descuento))}</td></tr>')
    partes.append(f'<tr><td><strong>Total</strong></td><td class="num"><strong>{e(clp(carrito.total))}</strong></td></tr></table>')

    if not bloqueado:
        partes.append(_form(token, "/confirmar", {}, "Confirmar pedido", "Confirmar pedido", "principal"))
    partes.append("</div>")

    if not bloqueado:
        opciones = "".join(
            f'<option value="{e(p.sku)}">{e(p.nombre)} ({e(p.sku)}) · {e(clp(p.precio))}</option>'
            for p in sesion.catalogo
        )
        partes.append(
            '<div class="caja"><form method="post" action="/ajuste">'
            f'<input type="hidden" name="token" value="{e(token)}"><input type="hidden" name="accion" value="agregar">'
            f'<label>Agregar un producto: <select name="sku">{opciones}</select></label>'
            '<label>Cantidad: <input name="cantidad" value="1" size="3" inputmode="numeric"></label>'
            '<button aria-label="Agregar el producto elegido">Agregar</button></form></div>'
        )

    if sesion.confirmacion:
        partes.append(_html_confirmacion(sesion.confirmacion))
    partes.append("</body></html>")
    return "".join(partes)


def _html_confirmacion(conf: dict) -> str:
    if conf.get("vacio"):
        return '<div class="caja aviso" role="status">El carrito está vacío: no hay pedido que confirmar.</div>'
    if conf.get("intentado"):
        return f'<div class="caja rechazo" role="alert">{e(AVISO_INTENTADO)}</div>'
    carrito = conf["carrito"]
    lineas = "".join(f"<li>{e(l.sku)} × {e(l.cantidad)} — {e(l.motivo)}</li>" for l in carrito.lineas)
    if not conf.get("creado"):
        return ('<div class="caja aviso" role="status"><strong>Simulación:</strong> no se escribió nada en la tienda. '
                f'Con --crear se crearía un borrador con:<ul>{lineas}</ul>'
                f'Descuento {e(clp(carrito.descuento))} · total {e(clp(carrito.total))}</div>')
    b = conf["borrador"]
    enlace = (f'<a href="{e(b.enlace_pago)}" target="_blank" rel="noopener noreferrer">Ir al pago</a>'
              if b.enlace_pago else "(Shopify no entregó enlace de pago)")
    avisos = "".join(f'<div class="aviso">{e(a)}</div>' for a in conf.get("avisos", []))
    return (f'<div class="caja exito" role="status"><strong>Pedido creado</strong> como borrador {e(b.nombre)}. '
            f'Total en Shopify {e(clp(b.total))}. {enlace}<ul>{lineas}</ul></div>{avisos}')


def entero(texto: str | None) -> int | None:
    try:
        return int(str(texto).strip())
    except (TypeError, ValueError):
        return None


def crear_servidor(sesion: Sesion, puerto: int = 0) -> tuple[HTTPServer, str]:
    """Servidor solo en 127.0.0.1. Con puerto 0, el sistema elige uno libre."""
    token = secrets.token_urlsafe(24)       # uno por sesión; va en cada formulario

    class Manejador(BaseHTTPRequestHandler):
        def _host_valido(self) -> bool:
            # Evita que otra página use un nombre de dominio que apunte a
            # 127.0.0.1 (DNS rebinding): solo se acepta el host local.
            host = (self.headers.get("Host") or "").split(":")[0]
            return host in ("127.0.0.1", "localhost")

        def _responder(self, codigo: int, cuerpo: str) -> None:
            datos = cuerpo.encode("utf-8")
            self.send_response(codigo)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(datos)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Content-Security-Policy",
                             "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'")
            self.end_headers()
            self.wfile.write(datos)

        def do_GET(self) -> None:
            if not self._host_valido():
                return self._responder(400, "Host no permitido")
            if self.path not in ("/", "/index.html"):
                return self._responder(404, "No existe")
            self._responder(200, pagina(sesion, token))

        def do_POST(self) -> None:
            if not self._host_valido():
                return self._responder(400, "Host no permitido")
            largo = entero(self.headers.get("Content-Length")) or 0
            if not 0 <= largo <= 10_000:          # negativo: read() esperaría hasta que el cliente cierre
                return self._responder(413, "Formulario demasiado grande")
            campos = urllib.parse.parse_qs(self.rfile.read(largo).decode("utf-8", "replace"))
            dato = lambda k: (campos.get(k) or [""])[0]  # noqa: E731
            if not secrets.compare_digest(dato("token").encode(), token.encode()):  # en bytes: un str no ASCII lanza TypeError
                return self._responder(403, "Formulario no válido: recarga la página.")

            sesion.error = None
            try:
                if self.path == "/iniciar":
                    presupuesto = entero(dato("presupuesto"))
                    if presupuesto is None or presupuesto < 0:
                        sesion.error = "El presupuesto debe ser un número entero de pesos, sin puntos."
                    else:
                        sesion.iniciar(dato("evento"), presupuesto)
                elif self.path == "/ajuste" and sesion.iniciada:
                    accion, sku = dato("accion"), dato("sku")
                    cantidad = entero(dato("cantidad")) if dato("cantidad") else None
                    if accion not in ("quitar", "cambiar", "agregar", "descartar") or not sku:
                        sesion.error = "Acción no válida."
                    elif cantidad is None and (accion == "cambiar" or (accion == "agregar" and dato("cantidad"))):
                        # Precondición P: las versiones no validan la cantidad; sin ella, "cambiar" las rompe.
                        sesion.error = "La cantidad debe ser un número entero."
                    else:
                        sesion.aplicar(Ajuste(accion, sku, cantidad))
                elif self.path == "/confirmar" and sesion.iniciada:
                    sesion.confirmar()
                else:
                    return self._responder(404, "No existe")
            except tienda_api.ErrorTienda as ex:
                sesion.error = f"Error de la tienda: {ex}"
            except Exception as ex:  # sin esto el navegador queda sin respuesta
                sesion.error = f"Error inesperado ({type(ex).__name__}): la acción no se completó."
            # Redirección: recargar la página no repite la acción.
            self.send_response(303)
            self.send_header("Location", "/")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, formato: str, *args) -> None:
            # Solo método y ruta; el token viaja en el cuerpo y nunca se registra.
            print(f"  [{self.command} {self.path}]", file=sys.stderr)

    servidor = HTTPServer(("127.0.0.1", puerto), Manejador)
    url = f"http://127.0.0.1:{servidor.server_address[1]}/"
    return servidor, url


# --------------------------------------------------------------------------
# Modo terminal
# --------------------------------------------------------------------------
# Texto simple, sin ✔ ni ✘: en Windows PowerShell 5.1 esos símbolos pueden
# verse como "?" o como otros caracteres, según la fuente de la consola.

AYUDA = """Comandos:
  Enter o s        aceptar la sugerencia que se pregunta
  n                rechazar esa sugerencia
  quitar SKU       sacar un producto del carrito
  cantidad SKU N   cambiar la cantidad de un producto
  agregar SKU [N]  agregar un producto del catálogo
  listo            confirmar el pedido
  salir            terminar sin confirmar"""


def texto_carrito(sesion: Sesion) -> str:
    r = sesion.estado()
    filas = ["", "Carrito:"]
    if not r.carrito.lineas:
        filas.append("  (vacío)")
    for l in r.carrito.lineas:
        filas.append(f"  {l.sku:<9} x{l.cantidad:<3} {clp(l.precio_unitario):>9}   {l.motivo}")
    filas.append(f"  subtotal {clp(r.carrito.subtotal):>10}")
    if r.carrito.descuento:
        filas.append(f"  descuento{clp(-r.carrito.descuento):>10}   {', '.join(r.carrito.promociones)}")
    filas.append(f"  total    {clp(r.carrito.total):>10}")
    if r.sugerencias:
        filas.append("  Te sugerimos (no suma al total):")
        for s in r.sugerencias:
            p = sesion.producto(s.sku)
            filas.append(f"    {s.sku:<9} {p.nombre if p else ''} {clp(p.precio) if p else ''}  (complementa a {s.origen})")
    for t in r.rechazos:
        filas.append(f"  No se pudo: {t}")
    return "\n".join(filas)


def interpretar(linea: str, sesion: Sesion) -> Ajuste | str | None:
    """Traduce una orden del teclado a un Ajuste, a 'listo'/'salir', o None si no se entiende."""
    partes = linea.strip().split()
    sugerencias = sesion.estado().sugerencias
    if not partes or partes[0].lower() in ("s", "si", "sí"):
        return Ajuste("agregar", sugerencias[0].sku) if sugerencias else None
    orden = partes[0].lower()
    if orden == "n" and len(partes) == 1:
        return Ajuste("descartar", sugerencias[0].sku) if sugerencias else None
    if orden in ("listo", "salir"):
        return orden
    if orden == "quitar" and len(partes) == 2:
        return Ajuste("quitar", partes[1].upper())
    if orden == "cantidad" and len(partes) == 3 and entero(partes[2]) is not None:
        return Ajuste("cambiar", partes[1].upper(), entero(partes[2]))
    if orden == "agregar" and len(partes) in (2, 3):
        cant = entero(partes[2]) if len(partes) == 3 else None
        if len(partes) == 3 and cant is None:
            return None
        return Ajuste("agregar", partes[1].upper(), cant)
    return None


def modo_terminal(sesion: Sesion, leer_crudo: Callable[[str], str] = input,
                  escribir: Callable[[str], None] = print) -> int:
    def leer(pregunta: str) -> str:
        # PowerShell, al pasar texto por una tubería, puede anteponer la marca
        # invisible U+FEFF (BOM). Sin quitarla, "navidad" no coincide con la
        # etiqueta navidad. Se quita de todo lo que se lee.
        return leer_crudo(pregunta).replace("﻿", "")

    evento = leer("Evento (Enter = sin evento): ")
    while True:
        presupuesto = entero(leer("Presupuesto en pesos (sin puntos): "))
        if presupuesto is not None and presupuesto >= 0:
            break
        escribir("  Escribe un número entero, por ejemplo 45000.")
    sesion.iniciar(evento, presupuesto)
    escribir(f"Evento: {sesion.ctx.evento or 'ninguno'} · presupuesto {clp(presupuesto)}")
    escribir(AYUDA)
    while True:
        escribir(texto_carrito(sesion))
        sugerencias = sesion.estado().sugerencias
        if sugerencias:
            s = sugerencias[0]
            pregunta = f"¿Agregar {s.sku} (complementa a {s.origen})? [Enter/s = sí, n = no, o un comando]: "
        else:
            pregunta = "Comando (listo para confirmar): "
        orden = interpretar(leer(pregunta), sesion)
        if orden == "salir":
            escribir("Sin confirmar. No se escribió nada en la tienda.")
            return 0
        if orden == "listo":
            try:
                conf = sesion.confirmar()
            except tienda_api.ErrorTienda as ex:
                escribir(f"Error de la tienda: {ex}")
                escribir(AVISO_INTENTADO)
                return 2
            escribir(texto_confirmacion(conf))
            return 0
        if orden is None:
            escribir("  No entendí. " + AYUDA)
            continue
        sesion.aplicar(orden)


def texto_confirmacion(conf: dict) -> str:
    if conf.get("vacio"):
        return "El carrito está vacío: no hay pedido que confirmar."
    c = conf["carrito"]
    lineas = "\n".join(f"  {l.sku} x{l.cantidad}  {l.motivo}" for l in c.lineas)
    if not conf.get("creado"):
        return (f"Simulación: no se escribió nada en la tienda. Con --crear se crearía un borrador con:\n"
                f"{lineas}\n  descuento {clp(c.descuento)} · total {clp(c.total)}")
    b = conf["borrador"]
    extra = "".join(f"\n  aviso: {a}" for a in conf.get("avisos", []))
    return (f"Pedido creado como borrador {b.nombre} ({b.id}). Total en Shopify {clp(b.total)}.\n"
            f"  Enlace de pago: {b.enlace_pago or '(Shopify no lo entregó)'}\n{lineas}{extra}")


# --------------------------------------------------------------------------
# Programa
# --------------------------------------------------------------------------

def leer_argumentos(argv: list[str] | None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Carrito sugerido interactivo (✔ aceptar, ✘ rechazar).")
    ap.add_argument("--correo", required=True)
    ap.add_argument("--fecha", required=True, type=date.fromisoformat, help="AAAA-MM-DD")
    ap.add_argument("--version", choices=list(VERSIONES), required=True)
    ap.add_argument("--env", default=None, help="ruta del .env (por defecto, el de la raíz)")
    ap.add_argument("--crear", action="store_true",
                    help="al confirmar, crea UN borrador en la tienda. Sin esta opción no se escribe nada")
    ap.add_argument("--terminal", action="store_true", help="usar la consola en vez de la página local")
    ap.add_argument("--no-abrir", action="store_true", help="no abrir el navegador automáticamente")
    return ap.parse_args(argv)


def main(argv: list[str] | None = None, api: tienda_api.ApiShopify | None = None) -> int:
    args = leer_argumentos(argv)
    avisos: list[str] = []
    try:
        sesion = cargar_sesion(args, api, avisos)
    except tienda_api.ErrorTienda as ex:
        print(f"Error: {ex}", file=sys.stderr)
        return 2
    for a in avisos:
        print(f"aviso: {a}")
    print(f"Tienda {sesion.api.dominio if sesion.api else '-'} · {sesion.cliente_base.nombre} · "
          f"{len(sesion.catalogo)} productos · versión {sesion.nombre_version} · "
          f"{'modo CREAR' if args.crear else 'simulación (no escribe en la tienda)'}")

    if args.terminal:
        return modo_terminal(sesion)

    servidor, url = crear_servidor(sesion)
    print(f"Abre {url} en el navegador. Ctrl+C para terminar.")
    if not args.no_abrir:
        threading.Timer(0.5, webbrowser.open, args=(url,)).start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nTerminado.")
    finally:
        servidor.server_close()
    return 0


if __name__ == "__main__":
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
