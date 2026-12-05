"""Pruebas de la integración con Shopify, SIN red.

`TiendaFalsa` reemplaza al transporte HTTP: recibe cada petición, la anota y
responde con JSON armado a mano, con la forma que documenta Shopify. Así se
prueba la traducción y el manejo de errores sin tocar la tienda real.
"""

from __future__ import annotations

import json
from datetime import date, timezone
from zoneinfo import ZoneInfo

import pytest

import integrar
from src.comun import tienda_api as t
from src.comun.modelos import LineaCarrito, Producto, ResultadoCarrito

SECRETO = "secreto-que-no-debe-aparecer"
CREDENCIALES = {
    "SHOPIFY_STORE": "tiendafalsa",
    "SHOPIFY_CLIENT_ID": "id-falso",
    "SHOPIFY_CLIENT_SECRET": SECRETO,
}


# --------------------------------------------------------------------------
# Tienda simulada
# --------------------------------------------------------------------------

def ok(data: dict) -> t.Respuesta:
    return t.Respuesta(200, json.dumps({"data": data}), {})


def pagina(nodos: list, siguiente: str | None) -> dict:
    return {
        "pageInfo": {"hasNextPage": siguiente is not None, "endCursor": siguiente},
        "nodes": nodos,
    }


class TiendaFalsa:
    """Transporte falso. `responder(consulta, variables)` decide la respuesta."""

    def __init__(self, responder):
        self.responder = responder
        self.consultas: list[tuple[str, dict]] = []   # (texto GraphQL, variables)
        self.tokens_pedidos = 0

    def __call__(self, url: str, cuerpo: bytes, cabeceras: dict) -> t.Respuesta:
        if url.endswith("/admin/oauth/access_token"):
            self.tokens_pedidos += 1
            return t.Respuesta(200, json.dumps({"access_token": f"tok-{self.tokens_pedidos}"}), {})
        pedido = json.loads(cuerpo)
        self.consultas.append((pedido["query"], pedido["variables"]))
        return self.responder(pedido["query"], pedido["variables"])

    @property
    def mutaciones(self) -> list[str]:
        return [q for q, _ in self.consultas if q.lstrip().startswith("mutation")]


def api_con(responder, esperas: list | None = None) -> tuple[t.ApiShopify, TiendaFalsa]:
    falsa = TiendaFalsa(responder)
    esperar = (lambda s: esperas.append(s)) if esperas is not None else (lambda s: None)
    return t.ApiShopify(CREDENCIALES, transporte=falsa, esperar=esperar), falsa


def variante(vid, sku, precio, stock, titulo="Prod", tipo="despensa", tags=(), estado="ACTIVE"):
    return {
        "id": vid, "sku": sku, "price": precio, "inventoryQuantity": stock,
        "product": {"title": titulo, "productType": tipo, "tags": list(tags), "status": estado},
    }


def pedido(nombre, processed, created, lineas, mas_lineas=False):
    return {
        "name": nombre, "processedAt": processed, "createdAt": created,
        "lineItems": {"pageInfo": {"hasNextPage": mas_lineas}, "nodes": lineas},
    }


# --------------------------------------------------------------------------
# Catálogo
# --------------------------------------------------------------------------

def responder_catalogo(paginas: dict):
    """`paginas` va de cursor (None = primera página) a la página GraphQL."""
    def responder(consulta, variables):
        assert "productVariants" in consulta
        return ok({"productVariants": paginas[variables["despues"]]})
    return responder


def test_catalogo_mapeo_y_paginacion():
    paginas = {
        None: pagina([
            variante("gid://V/1", "CAF-001", "12990.0", 40, "Café", tags=["recurrente"]),
            variante("gid://V/2", None, "1000", 5, "Sin SKU"),
            variante("gid://V/3", "AZU-001", "1890", None, "Azúcar"),
        ], "c1"),
        "c1": pagina([
            variante("gid://V/4", "CAF-001", "9990", 3, "Café duplicado"),
            variante("gid://V/5", "REG-000", "0.0", 10, "Regalo gratis"),
            variante("gid://V/6", "BOR-001", "5000", 10, "Borrador", estado="DRAFT"),
            variante("gid://V/7", "CHO-001", "2790", 60, "Chocolate", "dulces", ("navidad", "regalo")),
        ], None),
    }
    api, falsa = api_con(responder_catalogo(paginas))
    avisos: list[str] = []

    catalogo = t.obtener_catalogo(api, avisos)

    # Paginación: dos páginas, la segunda pedida con el cursor de la primera.
    assert [v["despues"] for _, v in falsa.consultas] == [None, "c1"]
    assert [p.sku for p in catalogo] == ["CAF-001", "AZU-001", "CHO-001"]

    cafe = catalogo[0]
    assert cafe == Producto("CAF-001", "Café", "despensa", 12990, 40, ("recurrente",), "gid://V/1")
    assert isinstance(cafe.precio, int) and isinstance(cafe.etiquetas, tuple)
    # Stock None -> 0, nunca None.
    assert catalogo[1].stock == 0
    assert catalogo[2].etiquetas == ("navidad", "regalo")

    texto = " | ".join(avisos)
    assert "no tiene SKU" in texto
    assert "CAF-001 está repetido" in texto
    assert "REG-000" in texto              # precio 0 descartado
    assert "AZU-001 no informa stock" in texto
    assert "BOR-001" not in texto           # el borrador se filtra en silencio


@pytest.mark.parametrize("precio", ["12990.5", "-100", "abc", None])
def test_precio_invalido_se_descarta(precio):
    avisos: list[str] = []
    assert t.variante_a_producto(variante("v", "X-1", precio, 1), avisos) is None
    assert avisos


def test_stock_negativo_se_lleva_a_cero():
    avisos: list[str] = []
    p = t.variante_a_producto(variante("v", "X-1", "100", -3), avisos)
    assert p is not None and p.stock == 0 and avisos


# --------------------------------------------------------------------------
# Cliente e historial
# --------------------------------------------------------------------------

def respuesta_zona(zona: str | None) -> t.Respuesta:
    """Respuesta a `shop { ianaTimezone }`. Con None simula que la consulta falla."""
    if zona is None:
        return t.Respuesta(200, json.dumps({"errors": [{"message": "Access denied for shop field."}]}), {})
    return ok({"shop": {"ianaTimezone": zona}})


def responder_cliente(clientes: list, paginas_pedidos: dict, zona: str | None = "America/Santiago"):
    def responder(consulta, variables):
        if "customers(" in consulta:
            return ok({"customers": {"nodes": clientes}})
        if "customer(id" in consulta:
            return ok({"customer": {"orders": paginas_pedidos[variables["despues"]]}})
        if "ianaTimezone" in consulta:
            return respuesta_zona(zona)
        raise AssertionError(f"consulta inesperada: {consulta[:40]}")
    return responder


CLIENTE_DEMO = [{"id": "gid://Customer/1", "displayName": "Cliente Demo"}]


def test_historial_usa_processed_at_current_quantity_y_pagina():
    paginas = {
        None: pagina([
            # createdAt es el día real de creación; processedAt es la fecha del pedido.
            pedido("#1002", "2026-07-12T16:00:00Z", "2026-11-20T10:00:00Z", [
                {"sku": "CAF-001", "quantity": 1, "currentQuantity": 1},
                {"sku": "FIL-001", "quantity": 3, "currentQuantity": 2},   # 1 devuelto
                {"sku": None, "quantity": 1, "currentQuantity": 1},        # sin SKU
            ]),
        ], "p1"),
        "p1": pagina([
            pedido("#1001", "2026-06-03T16:00:00Z", "2026-11-20T09:00:00Z", [
                {"sku": "MER-001", "quantity": 1, "currentQuantity": 1},
                {"sku": "TE-001", "quantity": 2, "currentQuantity": 0},    # devuelto entero
            ]),
        ], None),
    }
    api, falsa = api_con(responder_cliente(CLIENTE_DEMO, paginas))
    avisos: list[str] = []

    cliente = t.obtener_cliente(api, "cliente.demo@example.com", 45000, avisos)

    assert cliente.id == "gid://Customer/1"
    assert cliente.nombre == "Cliente Demo"
    assert cliente.presupuesto == 45000
    # Ordenado por processedAt; fechas de processedAt, cantidades de currentQuantity.
    assert [(c.sku, c.fecha, c.cantidad) for c in cliente.historial] == [
        ("MER-001", date(2026, 6, 3), 1),
        ("CAF-001", date(2026, 7, 12), 1),
        ("FIL-001", date(2026, 7, 12), 2),
    ]
    assert all(c.fecha.year == 2026 and c.fecha.month != 11 for c in cliente.historial)
    # Paginación de pedidos.
    assert [v.get("despues") for q, v in falsa.consultas if "customer(id" in q] == [None, "p1"]
    # Búsqueda exacta por correo.
    assert falsa.consultas[0][1]["q"] == 'email:"cliente.demo@example.com"'
    assert any("TE-001" in a for a in avisos)


SANTIAGO = ZoneInfo("America/Santiago")


def test_fecha_local_en_la_zona_de_la_tienda():
    # 01:00 UTC del 13 de julio son las 21:00 del 12 en Santiago (UTC-4 en invierno).
    assert t.fecha_local("2026-07-13T01:00:00Z", SANTIAGO) == date(2026, 7, 12)
    # 16:00 UTC son las 12:00 en Santiago: el mismo día en las dos zonas.
    assert t.fecha_local("2026-07-12T16:00:00Z", SANTIAGO) == date(2026, 7, 12)
    # En UTC, el primer pedido sería del 13: justo el error que se corrige.
    assert t.fecha_local("2026-07-13T01:00:00Z", timezone.utc) == date(2026, 7, 13)


def test_fecha_local_en_horario_de_verano():
    # En diciembre Santiago está en UTC-3: 02:30 UTC del 11 son las 23:30 del 10.
    assert t.fecha_local("2026-12-11T02:30:00Z", SANTIAGO) == date(2026, 12, 10)
    assert t.fecha_local("2026-12-11T03:30:00Z", SANTIAGO) == date(2026, 12, 11)


def pedidos_nocturno_y_mediodia():
    return {None: pagina([
        pedido("#2001", "2026-07-13T01:00:00Z", "2026-11-20T10:00:00Z",
               [{"sku": "CAF-001", "quantity": 1, "currentQuantity": 1}]),
        pedido("#2002", "2026-07-12T16:00:00Z", "2026-11-20T10:00:00Z",
               [{"sku": "FIL-001", "quantity": 1, "currentQuantity": 1}]),
    ], None)}


def test_historial_usa_la_zona_de_la_tienda():
    api, falsa = api_con(responder_cliente(CLIENTE_DEMO, pedidos_nocturno_y_mediodia()))
    avisos: list[str] = []

    cliente = t.obtener_cliente(api, "cliente.demo@example.com", 45000, avisos)

    assert any("ianaTimezone" in q for q, _ in falsa.consultas)
    # Los dos pedidos caen el 12 de julio en Santiago; ordenados por instante.
    assert [(c.sku, c.fecha) for c in cliente.historial] == [
        ("FIL-001", date(2026, 7, 12)),
        ("CAF-001", date(2026, 7, 12)),
    ]
    assert avisos == []


def test_sin_zona_usa_utc_y_avisa():
    api, _ = api_con(responder_cliente(CLIENTE_DEMO, pedidos_nocturno_y_mediodia(), zona=None))
    avisos: list[str] = []

    cliente = t.obtener_cliente(api, "cliente.demo@example.com", 45000, avisos)

    fechas = {c.sku: c.fecha for c in cliente.historial}
    assert fechas == {"CAF-001": date(2026, 7, 13), "FIL-001": date(2026, 7, 12)}
    assert any("UTC" in a for a in avisos)


def test_zona_desconocida_usa_utc_y_avisa():
    api, _ = api_con(lambda q, v: respuesta_zona("Marte/Olympus_Mons"))
    avisos: list[str] = []
    assert t.zona_de_la_tienda(api, avisos) is timezone.utc
    assert any("Marte/Olympus_Mons" in a for a in avisos)


def test_cliente_inexistente():
    api, _ = api_con(responder_cliente([], {}))
    with pytest.raises(t.ErrorTienda, match="No hay un cliente"):
        t.obtener_cliente(api, "nadie@example.com", 1000)


def test_correo_invalido_no_consulta():
    api, falsa = api_con(responder_cliente(CLIENTE_DEMO, {}))
    with pytest.raises(t.ErrorTienda):
        t.obtener_cliente(api, 'x" OR email:*', 1000)
    assert falsa.consultas == []


# --------------------------------------------------------------------------
# Borrador
# --------------------------------------------------------------------------

CATALOGO = (
    Producto("CAF-001", "Café", "despensa", 12990, 40, ("recurrente",), "gid://V/1"),
    Producto("CHO-001", "Chocolate", "dulces", 2790, 60, ("navidad",), "gid://V/7"),
)
RESULTADO = ResultadoCarrito(
    disparado=True,
    lineas=(
        LineaCarrito("CAF-001", 1, 12990, "reposición: 112 días"),
        LineaCarrito("CHO-001", 2, 2790, "evento: navidad"),
    ),
    subtotal=18570,
    descuento=1857,
    total=16713,
    promociones=("pack-reposicion", "descuento-evento"),
)


def responder_borrador(total: str):
    def responder(consulta, variables):
        assert "draftOrderCreate" in consulta
        return ok({"draftOrderCreate": {
            "draftOrder": {
                "id": "gid://DraftOrder/9", "name": "#D9",
                "invoiceUrl": "https://tiendafalsa.myshopify.com/invoice/abc",
                "totalPriceSet": {"shopMoney": {"amount": total, "currencyCode": "CLP"}},
            },
            "userErrors": [],
        }})
    return responder


def test_borrador_payload():
    api, falsa = api_con(responder_borrador("16713.0"))
    avisos: list[str] = []

    b = t.crear_borrador(api, RESULTADO, "cliente.demo@example.com", CATALOGO, avisos)

    assert len(falsa.mutaciones) == 1
    entrada = falsa.consultas[0][1]["input"]
    assert entrada == {
        "email": "cliente.demo@example.com",
        "tags": ["carrito-sugerido"],
        "note": "Carrito sugerido por el componente del taller.",
        "lineItems": [
            {"variantId": "gid://V/1", "quantity": 1,
             "customAttributes": [{"key": "motivo", "value": "reposición: 112 días"}]},
            {"variantId": "gid://V/7", "quantity": 2,
             "customAttributes": [{"key": "motivo", "value": "evento: navidad"}]},
        ],
        "appliedDiscount": {
            "valueType": "FIXED_AMOUNT",
            "value": 1857.0,
            "title": "pack-reposicion, descuento-evento",
        },
    }
    assert b == t.Borrador("gid://DraftOrder/9", "#D9", 16713,
                           "https://tiendafalsa.myshopify.com/invoice/abc")
    assert avisos == []


def test_borrador_avisa_si_el_total_difiere():
    api, _ = api_con(responder_borrador("19889"))
    avisos: list[str] = []
    t.crear_borrador(api, RESULTADO, "c@example.com", CATALOGO, avisos)
    assert any("difiere" in a for a in avisos)


def test_borrador_sin_descuento_no_envia_applied_discount():
    sin_desc = ResultadoCarrito(True, RESULTADO.lineas[:1], 12990, 0, 12990, ())
    entrada = t.armar_entrada_borrador(sin_desc, "c@example.com", CATALOGO)
    assert "appliedDiscount" not in entrada


def test_borrador_sku_fuera_del_catalogo_no_envia_nada():
    api, falsa = api_con(responder_borrador("1"))
    with pytest.raises(t.ErrorTienda, match="CAF-001"):
        t.crear_borrador(api, RESULTADO, "c@example.com", CATALOGO[1:])
    assert falsa.consultas == []


def test_borrador_vacio_no_envia_nada():
    api, falsa = api_con(responder_borrador("1"))
    with pytest.raises(t.ErrorTienda):
        t.crear_borrador(api, ResultadoCarrito(disparado=False), "c@example.com", CATALOGO)
    assert falsa.consultas == []


# --------------------------------------------------------------------------
# integrar.py: sin --crear no se escribe
# --------------------------------------------------------------------------

def responder_tienda_completa(consulta, variables):
    if "productVariants" in consulta:
        return ok({"productVariants": pagina([
            variante("gid://V/1", "CAF-001", "12990", 40, "Café de grano 1 kg", tags=["recurrente"]),
            variante("gid://V/12", "FIL-001", "2490", 50, "Filtros", tags=["recurrente"]),
            variante("gid://V/8", "CHO-001", "2790", 60, "Chocolate", "dulces", ("navidad", "regalo")),
        ], None)})
    if "ianaTimezone" in consulta:
        return respuesta_zona("America/Santiago")
    if "customers(" in consulta:
        return ok({"customers": {"nodes": CLIENTE_DEMO}})
    if "customer(id" in consulta:
        return ok({"customer": {"orders": pagina([
            pedido("#1002", "2026-07-12T16:00:00Z", "2026-11-20T10:00:00Z", [
                {"sku": "CAF-001", "quantity": 1, "currentQuantity": 1},
                {"sku": "FIL-001", "quantity": 2, "currentQuantity": 2},
            ]),
        ], None)}})
    if "draftOrderCreate" in consulta:
        return responder_borrador("1")(consulta, variables)
    raise AssertionError("consulta inesperada")


ARGS = ["--correo", "cliente.demo@example.com", "--fecha", "2026-12-10",
        "--evento", "navidad", "--presupuesto", "45000", "--version", "todas"]


def test_integrar_sin_crear_no_envia_mutaciones(capsys):
    api, falsa = api_con(responder_tienda_completa)
    codigo = integrar.main(ARGS, api=api)
    salida = capsys.readouterr().out
    assert codigo == 0
    assert falsa.consultas, "debió leer de la tienda"
    assert falsa.mutaciones == []
    assert "Simulación" in salida


def test_integrar_con_crear_envia_una_sola_mutacion(capsys):
    api, falsa = api_con(responder_tienda_completa)
    integrar.main(ARGS + ["--crear"], api=api)
    assert len(falsa.mutaciones) == 1


def test_integrar_versiones_distintas_termina_con_error(monkeypatch, capsys):
    a = ResultadoCarrito(True, (LineaCarrito("CAF-001", 1, 12990, "x"),), 12990, 0, 12990)
    b = ResultadoCarrito(True, (LineaCarrito("CAF-001", 2, 12990, "x"),), 25980, 0, 25980)
    monkeypatch.setattr(integrar, "VERSIONES", {
        "imperativa": ("A", lambda ctx: a),
        "oo": ("B", lambda ctx: b),
    })
    api, falsa = api_con(responder_tienda_completa)
    codigo = integrar.main(ARGS + ["--crear"], api=api)
    assert codigo == 1
    assert falsa.mutaciones == []            # si difieren, tampoco se crea
    assert "DIFIEREN" in capsys.readouterr().out


def test_integrar_evento_vacio_es_none():
    args = integrar.leer_argumentos(["--correo", "a@b.c", "--fecha", "2026-09-15", "--evento", ""])
    assert args.evento is None


# --------------------------------------------------------------------------
# Credenciales, token y errores
# --------------------------------------------------------------------------

def test_leer_credenciales_de_archivo_y_entorno(tmp_path, monkeypatch):
    for c in t.CLAVES:
        monkeypatch.delenv(c, raising=False)
    env = tmp_path / ".env"
    env.write_text('SHOPIFY_STORE="tienda-a"\nSHOPIFY_CLIENT_ID=id\n# comentario\nSHOPIFY_CLIENT_SECRET=s\n',
                   encoding="utf-8")
    monkeypatch.setenv("SHOPIFY_STORE", "tienda-b")       # el entorno gana
    cred = t.leer_credenciales(env)
    assert cred == {"SHOPIFY_STORE": "tienda-b", "SHOPIFY_CLIENT_ID": "id", "SHOPIFY_CLIENT_SECRET": "s"}


def test_faltan_credenciales_nombra_claves_no_valores(tmp_path, monkeypatch):
    for c in t.CLAVES:
        monkeypatch.delenv(c, raising=False)
    env = tmp_path / ".env"
    env.write_text(f"SHOPIFY_CLIENT_SECRET={SECRETO}\n", encoding="utf-8")
    with pytest.raises(t.ErrorTienda) as e:
        t.leer_credenciales(env)
    assert "SHOPIFY_STORE" in str(e.value) and SECRETO not in str(e.value)


def test_repr_no_muestra_secretos():
    api, _ = api_con(lambda q, v: ok({}))
    api._token = "tok-secreto"
    assert SECRETO not in repr(api) and "tok-secreto" not in repr(api)


@pytest.mark.parametrize("tienda", ["mi tienda", "tienda_con_guion_bajo", ""])
def test_tienda_mal_escrita(tienda):
    with pytest.raises(t.ErrorTienda, match="SHOPIFY_STORE"):
        t.dominio_tienda(tienda)


def test_dominio_normalizado():
    assert t.dominio_tienda("https://TallerLepra.myshopify.com/admin") == "tallerlepra.myshopify.com"


def test_credenciales_rechazadas_sin_secretos():
    def transporte(url, cuerpo, cab):
        # Aunque la respuesta trajera el secreto, el mensaje no lo repite.
        return t.Respuesta(400, json.dumps({"error": "invalid_client", "eco": SECRETO}), {})
    api = t.ApiShopify(CREDENCIALES, transporte=transporte)
    with pytest.raises(t.ErrorTienda) as e:
        api.graphql("{ shop { name } }")
    assert "rechazó las credenciales" in str(e.value)
    assert "invalid_client" in str(e.value)
    assert SECRETO not in str(e.value)


def test_token_vencido_se_renueva_una_vez():
    llamadas = {"n": 0}

    def responder(consulta, variables):
        llamadas["n"] += 1
        if llamadas["n"] == 1:
            return t.Respuesta(401, "{}", {})
        return ok({"shop": {"name": "x"}})

    api, falsa = api_con(responder)
    assert api.graphql("{ shop { name } }") == {"shop": {"name": "x"}}
    assert falsa.tokens_pedidos == 2


def test_limite_de_tasa_espera_y_reintenta():
    llamadas = {"n": 0}

    def responder(consulta, variables):
        llamadas["n"] += 1
        if llamadas["n"] == 1:
            return t.Respuesta(200, json.dumps({
                "errors": [{"message": "Throttled", "extensions": {"code": "THROTTLED"}}],
                "extensions": {"cost": {"requestedQueryCost": 50, "throttleStatus": {
                    "maximumAvailable": 1000, "currentlyAvailable": 10, "restoreRate": 100}}},
            }), {})
        if llamadas["n"] == 2:
            return t.Respuesta(429, "", {"Retry-After": "2"})
        return ok({"ok": True})

    esperas: list[float] = []
    api, _ = api_con(responder, esperas)
    assert api.graphql("{ shop { name } }") == {"ok": True}
    assert esperas == [0.5, 2.0]   # (50-10)/100 = 0.4 -> mínimo 0.5; luego Retry-After


def test_limite_de_tasa_persistente_termina_con_error():
    api, _ = api_con(lambda q, v: t.Respuesta(429, "", {}))
    with pytest.raises(t.ErrorTienda, match="límite de tasa"):
        api.graphql("{ shop { name } }")


def test_respuesta_sin_data_ni_errors_termina_con_error():
    api, _ = api_con(lambda q, v: t.Respuesta(200, "{}", {}))
    with pytest.raises(t.ErrorTienda, match="Respuesta inesperada"):
        api.graphql("{ shop { name } }")


@pytest.mark.parametrize("conexion", [{"nodes": []}, {"pageInfo": {"hasNextPage": False}}, {"nodes": None}])
def test_pagina_sin_nodes_o_pageinfo_termina_con_error(conexion):
    api, _ = api_con(lambda q, v: ok({"productVariants": conexion}))
    with pytest.raises(t.ErrorTienda, match="Respuesta inesperada"):
        t.obtener_catalogo(api, [])


def test_busqueda_de_cliente_sin_customers_termina_con_error():
    api, _ = api_con(lambda q, v: ok({}))
    with pytest.raises(t.ErrorTienda, match="Respuesta inesperada"):
        t.obtener_cliente(api, "a@b.cl", 0, [])


@pytest.mark.parametrize("correo", ["a@b.cl x", "a@b.cl\tx", "a@b\n.cl", "*@b.cl", 'a"@b.cl', "sin-arroba"])
def test_correo_invalido_no_llega_a_la_tienda(correo):
    api, falsa = api_con(lambda q, v: ok({}))
    with pytest.raises(t.ErrorTienda, match="no es válido"):
        t.obtener_cliente(api, correo, 0, [])
    assert falsa.consultas == []


def test_tiempo_agotado(monkeypatch):
    import urllib.error
    import urllib.request

    def lento(*a, **k):
        raise urllib.error.URLError(TimeoutError("timed out"))

    monkeypatch.setattr(urllib.request, "urlopen", lento)
    with pytest.raises(t.ErrorTienda, match="Tiempo agotado"):
        t.transporte_urllib("https://x.myshopify.com/admin", b"", {})


def test_tienda_inexistente_dns(monkeypatch):
    import socket
    import urllib.error
    import urllib.request

    def sin_dns(*a, **k):
        raise urllib.error.URLError(socket.gaierror(11001, "getaddrinfo failed"))

    monkeypatch.setattr(urllib.request, "urlopen", sin_dns)
    with pytest.raises(t.ErrorTienda, match="No se encontró la tienda"):
        t.transporte_urllib("https://nooo.myshopify.com/admin", b"", {})
