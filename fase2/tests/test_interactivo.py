"""Pruebas de interactivo.py, SIN red.

Una tienda simulada (transporte HTTP falso) entrega el catálogo de
datos_prueba con las etiquetas `complemento:` que tiene la tienda real, y el
historial del cliente recurrente. El servidor de la página local se levanta en
un hilo y se recorre con http.client, como lo haría un navegador.
"""

from __future__ import annotations

import http.client
import json
import re
import threading
import urllib.parse

import pytest

import interactivo
from src.comun import tienda_api as t
from src.comun.datos_prueba import CATALOGO, CLIENTE_RECURRENTE
from src.comun.modelos import Ajuste

# Etiquetas de complemento como están en la tienda real (comprobado en vivo el 23-nov-2026).
COMPLEMENTOS = {
    "PRE-001": ("complemento:CAF-001",),
    "MOL-001": ("complemento:CAF-001",),
    "FIL-001": ("complemento:CAF-002",),
}
NOMBRE_PELIGROSO = '<script>alert("x")</script> Taza'


def _nodos_catalogo() -> list[dict]:
    nodos = []
    for i, p in enumerate(CATALOGO, 1):
        nodos.append({
            "id": f"gid://V/{i}", "sku": p.sku, "price": f"{p.precio}.0", "inventoryQuantity": p.stock,
            "product": {"title": p.nombre, "productType": p.categoria,
                        "tags": sorted(p.etiquetas + COMPLEMENTOS.get(p.sku, ())), "status": "ACTIVE"},
        })
    # Sin stock: no entra al carrito automático ni se sugiere, pero sí aparece
    # en el selector "Agregar un producto", donde se prueba el escapado.
    nodos.append({"id": "gid://V/99", "sku": "XSS-001", "price": "1000", "inventoryQuantity": 0,
                  "product": {"title": NOMBRE_PELIGROSO, "productType": "<b>menaje</b>",
                              "tags": ["<i>regalo</i>"], "status": "ACTIVE"}})
    return nodos


def _pedidos() -> list[dict]:
    # Un pedido por compra del historial, a mediodía de Santiago (16:00 UTC).
    return [{
        "name": f"#{1000 + i}", "processedAt": f"{c.fecha.isoformat()}T16:00:00Z",
        "lineItems": {"pageInfo": {"hasNextPage": False},
                      "nodes": [{"sku": c.sku, "quantity": c.cantidad, "currentQuantity": c.cantidad}]},
    } for i, c in enumerate(CLIENTE_RECURRENTE.historial)]


class TiendaSimulada:
    def __init__(self):
        self.consultas: list[str] = []

    @property
    def mutaciones(self) -> list[str]:
        return [q for q in self.consultas if q.lstrip().startswith("mutation")]

    def __call__(self, url, cuerpo, cabeceras):
        if url.endswith("/admin/oauth/access_token"):
            return t.Respuesta(200, json.dumps({"access_token": "tok"}), {})
        q = json.loads(cuerpo)["query"]
        self.consultas.append(q)
        pagina = lambda nodos: {"pageInfo": {"hasNextPage": False, "endCursor": None}, "nodes": nodos}  # noqa: E731
        if "productVariants" in q:
            datos = {"productVariants": pagina(_nodos_catalogo())}
        elif "customers(" in q:
            datos = {"customers": {"nodes": [{"id": "gid://Customer/1", "displayName": "Cliente Demo"}]}}
        elif "customer(id" in q:
            datos = {"customer": {"orders": pagina(_pedidos())}}
        elif "ianaTimezone" in q:
            datos = {"shop": {"ianaTimezone": "America/Santiago"}}
        elif "draftOrderCreate" in q:
            datos = {"draftOrderCreate": {"userErrors": [], "draftOrder": {
                "id": "gid://DraftOrder/7", "name": "#D7", "invoiceUrl": "https://tienda.example/pago/abc",
                "totalPriceSet": {"shopMoney": {"amount": "0", "currencyCode": "CLP"}}}}}
        else:
            raise AssertionError(f"consulta inesperada: {q[:40]}")
        return t.Respuesta(200, json.dumps({"data": datos}), {})


CRED = {"SHOPIFY_STORE": "simulada", "SHOPIFY_CLIENT_ID": "id", "SHOPIFY_CLIENT_SECRET": "secreto-x"}


def nueva_sesion(version="imperativa", crear=False) -> tuple[interactivo.Sesion, TiendaSimulada]:
    tienda = TiendaSimulada()
    api = t.ApiShopify(CRED, transporte=tienda)
    args = interactivo.leer_argumentos(
        ["--correo", "cliente.demo@example.com", "--fecha", "2026-09-15", "--version", version]
        + (["--crear"] if crear else []))
    return interactivo.cargar_sesion(args, api, []), tienda


# Recorrido de la prueba (caso 0: propuesta FIL-001 ×2 y CAF-001 ×1):
#  1. agregar PRE-001                -> la prensa entra al carrito
#  2. ✘ en la línea CAF-001 (quitar) -> aparecen sugerencias: CAF-002 (por FIL-001) y CAF-001 (por PRE-001)
#  3. ✘ en la sugerencia CAF-002     -> descartar
#  4. ✔ en la sugerencia del café    -> agregar CAF-001, "complemento de PRE-001"
#  5. − en FIL-001                   -> cambiar a 1
AJUSTES_RECORRIDO = (
    Ajuste("agregar", "PRE-001", 1),
    Ajuste("quitar", "CAF-001"),
    Ajuste("descartar", "CAF-002"),
    Ajuste("agregar", "CAF-001"),
    Ajuste("cambiar", "FIL-001", 1),
)


# --------------------------------------------------------------------------
# Servidor en un hilo + cliente HTTP
# --------------------------------------------------------------------------

class Navegador:
    def __init__(self, sesion):
        self.servidor, url = interactivo.crear_servidor(sesion)
        self.puerto = self.servidor.server_address[1]
        self.hilo = threading.Thread(target=self.servidor.serve_forever, daemon=True)
        self.hilo.start()
        self.token = None

    def cerrar(self):
        self.servidor.shutdown()
        self.servidor.server_close()

    def get(self, host=None) -> tuple[int, str]:
        c = http.client.HTTPConnection("127.0.0.1", self.puerto, timeout=5)
        c.request("GET", "/", headers={"Host": host or f"127.0.0.1:{self.puerto}"})
        r = c.getresponse()
        cuerpo = r.read().decode("utf-8")
        c.close()
        m = re.search(r'name="token" value="([^"]+)"', cuerpo)
        if m:
            self.token = m.group(1)
        return r.status, cuerpo

    def post(self, ruta, campos: dict, token: str | None = "usar") -> int:
        if token == "usar":
            token = self.token
        datos = dict(campos)
        if token is not None:
            datos["token"] = token
        cuerpo = urllib.parse.urlencode(datos)
        c = http.client.HTTPConnection("127.0.0.1", self.puerto, timeout=5)
        c.request("POST", ruta, body=cuerpo, headers={
            "Content-Type": "application/x-www-form-urlencoded", "Host": f"127.0.0.1:{self.puerto}"})
        r = c.getresponse()
        r.read()
        c.close()
        return r.status


@pytest.fixture
def navegador_imperativo():
    sesion, tienda = nueva_sesion("imperativa")
    nav = Navegador(sesion)
    yield nav, sesion, tienda
    nav.cerrar()


def test_recorrido_completo_en_la_pagina(navegador_imperativo):
    nav, sesion, tienda = navegador_imperativo

    estado, html_ = nav.get()
    assert estado == 200 and "Armar mi carrito" in html_
    assert nav.post("/iniciar", {"evento": "", "presupuesto": "45000"}) == 303

    _, html_ = nav.get()
    assert "FIL-001" in html_ and "CAF-001" in html_ and "$17.072" in html_   # propuesta del caso 0

    # 1. agregar PRE-001 desde el selector
    assert nav.post("/ajuste", {"accion": "agregar", "sku": "PRE-001", "cantidad": "1"}) == 303
    # 2. ✘ en la línea del café
    assert nav.post("/ajuste", {"accion": "quitar", "sku": "CAF-001"}) == 303
    _, html_ = nav.get()
    assert "Te sugerimos" in html_
    bloque = html_[html_.index("Te sugerimos"):]
    assert 'aria-label="Aceptar Café de grano 1 kg"' in bloque
    assert 'aria-label="Rechazar Café molido 250 g"' in bloque
    # El − de PRE-001 (cantidad 1) está desactivado; el de FIL-001 (cantidad 2) no.
    assert re.search(r'aria-label="Quitar una unidad de Prensa francesa 600 ml"[^>]*disabled', html_)
    assert not re.search(r'aria-label="Quitar una unidad de Filtros de papel x100"[^>]*disabled', html_)
    # 3. ✘ en la sugerencia CAF-002  4. ✔ en la sugerencia del café  5. − en los filtros
    assert nav.post("/ajuste", {"accion": "descartar", "sku": "CAF-002"}) == 303
    assert nav.post("/ajuste", {"accion": "agregar", "sku": "CAF-001"}) == 303
    assert nav.post("/ajuste", {"accion": "cambiar", "sku": "FIL-001", "cantidad": "1"}) == 303

    assert tuple(sesion.ajustes) == AJUSTES_RECORRIDO   # la lista completa, en orden
    final = sesion.estado()
    lineas = {l.sku: (l.cantidad, l.motivo) for l in final.carrito.lineas}
    assert lineas["PRE-001"] == (1, "agregado por el cliente")
    assert lineas["CAF-001"] == (1, "complemento de PRE-001")
    assert lineas["FIL-001"][0] == 1
    assert "CAF-002" not in lineas and final.sugerencias == ()

    # Confirmar sin --crear: muestra lo que se crearía y no escribe en la tienda.
    assert nav.post("/confirmar", {}) == 303
    _, html_ = nav.get()
    assert "Simulación" in html_ and "no se escribió nada en la tienda" in html_
    assert tienda.mutaciones == []


def test_las_tres_versiones_dan_el_mismo_carrito_final():
    claves = []
    for version in interactivo.VERSIONES:
        sesion, _ = nueva_sesion(version)
        sesion.iniciar("", 45000)
        for a in AJUSTES_RECORRIDO:
            sesion.aplicar(a)
        claves.append(sesion.estado().clave())
    assert claves[0] == claves[1] == claves[2]


def test_html_escapa_texto_de_la_tienda(navegador_imperativo):
    nav, sesion, _ = navegador_imperativo
    nav.get()
    nav.post("/iniciar", {"evento": "<b>navidad</b>", "presupuesto": "45000"})
    _, html_ = nav.get()
    assert "<script>alert" not in html_
    assert "&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt; Taza" in html_
    assert "<b>navidad</b>" not in html_ and "&lt;b&gt;navidad&lt;/b&gt;" in html_
    # El secreto de la app no aparece en la página.
    assert "secreto-x" not in html_


def test_sin_token_valido_no_se_aplica_nada(navegador_imperativo):
    nav, sesion, _ = navegador_imperativo
    nav.get()
    nav.post("/iniciar", {"evento": "", "presupuesto": "45000"})
    assert nav.post("/ajuste", {"accion": "quitar", "sku": "FIL-001"}, token="otro") == 403
    assert nav.post("/ajuste", {"accion": "quitar", "sku": "FIL-001"}, token=None) == 403
    assert nav.post("/ajuste", {"accion": "quitar", "sku": "FIL-001"}, token="ñ") == 403
    assert sesion.ajustes == []


def test_host_ajeno_se_rechaza(navegador_imperativo):
    nav, _, _ = navegador_imperativo
    estado, _ = nav.get(host="evil.example:80")
    assert estado == 400


def test_content_length_negativo_se_rechaza(navegador_imperativo):
    nav, _, _ = navegador_imperativo
    c = http.client.HTTPConnection("127.0.0.1", nav.puerto, timeout=5)
    c.putrequest("POST", "/ajuste", skip_host=True)
    c.putheader("Host", f"127.0.0.1:{nav.puerto}")
    c.putheader("Content-Length", "-1")
    c.endheaders()
    r = c.getresponse()
    c.close()
    assert r.status == 413


def test_escucha_solo_en_localhost(navegador_imperativo):
    nav, _, _ = navegador_imperativo
    assert nav.servidor.server_address[0] == "127.0.0.1"
    assert nav.puerto != 0


def test_rechazos_se_muestran_como_mensajes(navegador_imperativo):
    nav, sesion, _ = navegador_imperativo
    nav.get()
    nav.post("/iniciar", {"evento": "", "presupuesto": "45000"})
    nav.post("/ajuste", {"accion": "agregar", "sku": "PRE-001", "cantidad": "5"})
    _, html_ = nav.get()
    assert "No se pudo: agregar PRE-001: la cantidad 5 supera el stock (4)" in html_


def test_cambiar_sin_cantidad_se_rechaza_y_la_pagina_sigue_viva(navegador_imperativo):
    nav, sesion, _ = navegador_imperativo
    nav.get()
    nav.post("/iniciar", {"evento": "", "presupuesto": "45000"})
    assert nav.post("/ajuste", {"accion": "cambiar", "sku": "FIL-001"}) == 303
    assert sesion.ajustes == []
    estado, html_ = nav.get()
    assert estado == 200 and "La cantidad debe ser un número entero." in html_


def test_error_inesperado_responde_y_se_muestra(navegador_imperativo, monkeypatch):
    nav, sesion, _ = navegador_imperativo
    nav.get()
    nav.post("/iniciar", {"evento": "", "presupuesto": "45000"})

    def falla():
        raise RuntimeError("x")

    monkeypatch.setattr(sesion, "confirmar", falla)
    assert nav.post("/confirmar", {}) == 303
    _, html_ = nav.get()
    assert "Error inesperado (RuntimeError)" in html_


def test_con_crear_un_solo_borrador_con_el_carrito_final():
    sesion, tienda = nueva_sesion("imperativa", crear=True)
    nav = Navegador(sesion)
    try:
        nav.get()
        nav.post("/iniciar", {"evento": "", "presupuesto": "45000"})
        nav.post("/ajuste", {"accion": "quitar", "sku": "CAF-001"})
        nav.post("/ajuste", {"accion": "agregar", "sku": "PRE-001"})   # deja sugerido el café, sin aceptarlo
        assert nav.post("/confirmar", {}) == 303
        nav.post("/confirmar", {})                                     # segunda vez: no crea otro
        _, html_ = nav.get()
    finally:
        nav.cerrar()
    assert len(tienda.mutaciones) == 1
    sesion.iniciar("navidad", 45000)                                   # tampoco se reinicia
    assert sesion.ctx.evento is None and sesion.confirmacion["creado"]
    assert "Pedido creado" in html_ and "#D7" in html_ and "https://tienda.example/pago/abc" in html_
    enviado = sesion.confirmacion["carrito"]
    assert {l.sku for l in enviado.lineas} == {"FIL-001", "PRE-001"}   # la sugerencia no aceptada no va


class TiendaQueFallaTrasCrear(TiendaSimulada):
    """Recibe la mutación (el borrador pudo quedar creado) pero responde sin draftOrder."""

    def __call__(self, url, cuerpo, cabeceras):
        r = super().__call__(url, cuerpo, cabeceras)
        if self.consultas and "draftOrderCreate" in self.consultas[-1]:
            return t.Respuesta(200, json.dumps({"data": {"draftOrderCreate": {"userErrors": []}}}), {})
        return r


def test_si_falla_tras_la_mutacion_no_se_reintenta_ni_se_ajusta():
    tienda = TiendaQueFallaTrasCrear()
    args = interactivo.leer_argumentos(["--correo", "cliente.demo@example.com", "--fecha", "2026-09-15",
                                        "--version", "imperativa", "--crear"])
    sesion = interactivo.cargar_sesion(args, t.ApiShopify(CRED, transporte=tienda), [])
    sesion.iniciar("", 45000)

    with pytest.raises(t.ErrorTienda, match="sin los datos del borrador"):
        sesion.confirmar()
    sesion.confirmar()                                   # segundo intento: no vuelve a la API
    sesion.aplicar(Ajuste("quitar", "FIL-001"))          # ni se ajusta
    sesion.iniciar("navidad", 45000)                     # ni se reinicia
    assert len(tienda.mutaciones) == 1
    assert sesion.ajustes == [] and sesion.confirmacion.get("intentado")
    assert "revisa los borradores en Shopify" in interactivo.pagina(sesion, "tok")


def test_modo_terminal_mismo_flujo(capsys):
    sesion, tienda = nueva_sesion("funcional")
    entradas = iter(["", "45000", "agregar PRE-001 1", "quitar CAF-001", "n", "", "cantidad FIL-001 1", "listo"])
    salida: list[str] = []
    codigo = interactivo.modo_terminal(sesion, leer_crudo=lambda _: next(entradas), escribir=salida.append)
    assert codigo == 0
    assert tuple(sesion.ajustes) == AJUSTES_RECORRIDO
    texto = "\n".join(salida)
    assert "Te sugerimos" in texto and "Simulación" in texto
    assert "✔" not in texto and "✘" not in texto      # texto simple para PowerShell 5.1
    assert tienda.mutaciones == []


def test_modo_terminal_quita_la_marca_bom_de_powershell():
    # PowerShell antepone U+FEFF al texto que pasa por una tubería (visto en vivo
    # el 23-nov-2026): "﻿navidad" no coincidía con la etiqueta navidad.
    sesion, _ = nueva_sesion("imperativa")
    entradas = iter(["﻿navidad", "﻿45000", "salir"])
    salida: list[str] = []
    interactivo.modo_terminal(sesion, leer_crudo=lambda _: next(entradas), escribir=salida.append)
    assert sesion.ctx.evento == "navidad"
    assert sesion.ctx.cliente.presupuesto == 45000
    assert "Evento: navidad" in "\n".join(salida)


@pytest.mark.parametrize("linea,esperado", [
    ("quitar fil-001", Ajuste("quitar", "FIL-001")),
    ("cantidad CAF-001 3", Ajuste("cambiar", "CAF-001", 3)),
    ("agregar TE-001 2", Ajuste("agregar", "TE-001", 2)),
    ("agregar TE-001", Ajuste("agregar", "TE-001", None)),
    ("cantidad CAF-001 tres", None),
    ("bailar", None),
    ("listo", "listo"),
])
def test_interpretar_ordenes(linea, esperado):
    sesion, _ = nueva_sesion("imperativa")
    sesion.iniciar("", 45000)
    assert interactivo.interpretar(linea, sesion) == esperado
