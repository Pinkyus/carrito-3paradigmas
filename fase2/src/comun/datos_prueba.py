"""Conjunto de datos de prueba compartido por las tres versiones.

Sirve para dos cosas: que el test de equivalencia tenga entradas fijas y que la
demostración en vivo no dependa de que la tienda real responda.

Amplíenlo cuando el catálogo de la tienda esté cargado (Semana 3). Mientras más
variados sean los datos, más exigente es el test de equivalencia: conviene
incluir casos de borde —stock en cero, un producto que topa el presupuesto justo,
una categoría con más candidatos que el máximo permitido— porque son justamente
los que hacen que dos implementaciones se separen.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date

from .modelos import Cliente, Compra, Contexto, Producto

CATALOGO: tuple[Producto, ...] = (
    Producto("CAF-001", "Café de grano 1 kg",        "despensa",  12990, 40, ("recurrente",)),
    Producto("CAF-002", "Café molido 250 g",         "despensa",   4990, 12, ("recurrente",)),
    Producto("TE-001",  "Té negro 100 bolsas",       "despensa",   5490, 25, ("recurrente",)),
    Producto("AZU-001", "Azúcar rubia 1 kg",         "despensa",   1890,  0, ()),            # sin stock
    Producto("TAZ-001", "Taza cerámica artesanal",   "menaje",     8990, 15, ("regalo",)),
    Producto("TAZ-002", "Set 2 tazas vidrio",        "menaje",    13990,  6, ("regalo",)),
    Producto("PRE-001", "Prensa francesa 600 ml",    "menaje",    24990,  4, ("regalo",)),
    Producto("CHO-001", "Chocolate 70% 100 g",       "dulces",     2790, 60, ("navidad", "regalo")),
    Producto("PAN-001", "Pan de pascua 500 g",       "dulces",     7990, 20, ("navidad",)),
    Producto("MER-001", "Mermelada frambuesa 250 g", "despensa",   3490, 30, ()),
    Producto("MOL-001", "Molinillo manual",          "menaje",    18990,  2, ("regalo",)),
    Producto("FIL-001", "Filtros de papel x100",     "despensa",   2490, 50, ("recurrente",)),
)

CLIENTE_RECURRENTE = Cliente(
    id="c-001",
    nombre="Cliente recurrente",
    presupuesto=45000,
    historial=(
        Compra("CAF-001", date(2026, 7, 12), 1),
        Compra("FIL-001", date(2026, 7, 12), 2),
        Compra("CAF-001", date(2026, 8, 20), 1),
        Compra("MER-001", date(2026, 6, 3),  1),
    ),
)

CLIENTE_NUEVO = Cliente(
    id="c-002",
    nombre="Cliente sin historial",
    presupuesto=30000,
    historial=(),
)

CLIENTE_COMPRA_RECIENTE = Cliente(
    id="c-004",
    nombre="Cliente que compró café hace 5 días",
    presupuesto=45000,
    historial=(
        Compra("CAF-001", date(2026, 9, 10), 1),
        Compra("FIL-001", date(2026, 7, 12), 2),
    ),
)

CLIENTE_DOS_RECURRENTES = Cliente(
    id="c-005",
    nombre="Cliente con dos recurrentes vencidos",
    presupuesto=45000,
    historial=(
        Compra("CAF-002", date(2026, 7, 1), 1),
        Compra("TE-001", date(2026, 7, 1), 1),
    ),
)

CLIENTE_MISMA_FECHA = Cliente(
    id="c-006",
    nombre="Cliente con dos compras del mismo SKU el mismo día",
    presupuesto=45000,
    historial=(
        Compra("FIL-001", date(2026, 7, 12), 1),
        Compra("FIL-001", date(2026, 7, 12), 3),   # la última del historial manda
    ),
)

CLIENTE_COMPRA_FUTURA = Cliente(
    id="c-007",
    nombre="Cliente con una compra posterior a la fecha del contexto",
    presupuesto=45000,
    historial=(
        Compra("CAF-001", date(2026, 7, 1), 1),
        Compra("CAF-001", date(2026, 9, 20), 1),   # fecha futura: dato inválido
    ),
)

CLIENTE_SIN_PRESUPUESTO = Cliente(
    id="c-003",
    nombre="Cliente con presupuesto mínimo",
    presupuesto=2000,
    historial=(Compra("CHO-001", date(2026, 8, 1), 1),),
)


# Casos que recorren el test de equivalencia. Agreguen los que vayan
# encontrando: cada caso nuevo es una oportunidad de que las tres versiones
# se delaten.
CASOS: tuple[tuple[str, Contexto], ...] = (
    (
        "reposicion cliente recurrente",
        Contexto(date(2026, 9, 15), CLIENTE_RECURRENTE, CATALOGO),
    ),
    (
        "evento navidad con historial",
        Contexto(date(2026, 12, 10), CLIENTE_RECURRENTE, CATALOGO, evento="navidad"),
    ),
    (
        "cliente sin historial ni evento: no hay nada que reponer",
        Contexto(date(2026, 9, 15), CLIENTE_NUEVO, CATALOGO),
    ),
    (
        "evento navidad pero el presupuesto no alcanza para nada",
        Contexto(date(2026, 12, 10), CLIENTE_SIN_PRESUPUESTO, CATALOGO, evento="navidad"),
    ),
    (
        "catalogo vacio",
        Contexto(date(2026, 9, 15), CLIENTE_RECURRENTE, ()),
    ),
    (
        "compra reciente: no se repite lo que acaba de comprar",
        Contexto(date(2026, 9, 15), CLIENTE_COMPRA_RECIENTE, CATALOGO),
    ),
    (
        "tope de items reducido a uno",
        Contexto(date(2026, 9, 15), CLIENTE_RECURRENTE, CATALOGO, max_items=1),
    ),
    (
        "descuento sobre la suma, no linea por linea",
        Contexto(date(2026, 9, 15), CLIENTE_DOS_RECURRENTES, CATALOGO),
    ),
    (
        "dos compras del mismo sku el mismo dia: gana la ultima",
        Contexto(date(2026, 9, 15), CLIENTE_MISMA_FECHA, CATALOGO),
    ),
    (
        "compra con fecha futura: se ignora",
        Contexto(date(2026, 9, 15), CLIENTE_COMPRA_FUTURA, CATALOGO),
    ),
)


# --------------------------------------------------------------------------
# Modalidad interactiva (docs/especificacion_interactiva_v2.md, sección 6)
#
# Mismo catálogo con tres etiquetas `complemento:{SKU}` agregadas. Están en un
# catálogo aparte para no tocar los 10 casos de arriba. El carrito automático
# solo lee "recurrente" y el evento, así que estas etiquetas no cambian ninguno
# de sus resultados.
# --------------------------------------------------------------------------

_COMPLEMENTOS: dict[str, tuple[str, ...]] = {
    "PRE-001": ("complemento:CAF-001",),   # la prensa francesa pide el café
    "MOL-001": ("complemento:CAF-001",),   # el molinillo pide el café
    "TAZ-001": ("complemento:TE-001",),    # la taza pide el té
}

CATALOGO_COMPLEMENTOS: tuple[Producto, ...] = tuple(
    replace(p, etiquetas=p.etiquetas + _COMPLEMENTOS.get(p.sku, ())) for p in CATALOGO
)

CASOS_COMPLEMENTOS: tuple[tuple[str, Contexto], ...] = tuple(
    (nombre, replace(ctx, catalogo=CATALOGO_COMPLEMENTOS) if ctx.catalogo == CATALOGO else ctx)
    for nombre, ctx in CASOS
)
