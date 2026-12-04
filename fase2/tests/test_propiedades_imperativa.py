"""Propiedades propias de la versión IMPERATIVA (hallazgos del ensayo de defensa, P-IMP-08).

Importa solo de src.imperativo.carrito y de src.comun. Los resultados esperados están
calculados A MANO con docs/especificacion_disparador.md; el cálculo va en un comentario.

    cd fase2 && pytest tests/test_propiedades_imperativa.py -v
"""

from __future__ import annotations

import copy
import dataclasses
import inspect
import random
import sys
from datetime import date, timedelta

import pytest

from src.comun.datos_prueba import CASOS
from src.comun.modelos import Cliente, Compra, Contexto, Producto
from src.imperativo.carrito import armar_carrito, indexar_ultimas_compras

FECHA = date(2026, 9, 15)
AMPLIO = 99999


def hace(dias: int) -> date:
    return FECHA - timedelta(days=dias)


def cliente(presupuesto: int = AMPLIO, historial: tuple[Compra, ...] = ()) -> Cliente:
    return Cliente("c-prop", "Cliente de propiedades", presupuesto, historial)


# --------------------------------------------------------------------------
# a) Estado mutable contenido
# --------------------------------------------------------------------------

@pytest.mark.parametrize("nombre, ctx", CASOS, ids=[n for n, _ in CASOS])
def test_el_contexto_no_cambia(nombre, ctx):
    copia = copy.deepcopy(ctx)
    armar_carrito(ctx)
    assert ctx == copia


def test_producto_es_inmutable():
    p = Producto("P", "p", "a", 1000, 10)
    with pytest.raises(dataclasses.FrozenInstanceError):
        p.stock = 3


# --------------------------------------------------------------------------
# b) Presupuesto: se SALTA, no se corta
# --------------------------------------------------------------------------
# Evento "x". H (categoría a, stock 0) solo aporta la categoría "a" al historial.
# P8000: evento 25 + afín 15 = 40. P5000: evento 25 + stock bajo (5) 10 = 35.
# P1500: evento 25. Orden: 8000, 5000, 1500.
# Presupuesto 10000: P8000 entra (8000). P5000: 13000 > 10000, se salta.
# P1500: 9500 <= 10000, entra. Evento: 9500 * 10 // 100 = 950. Envío: 8550 < 25000.
def test_presupuesto_salta_y_sigue():
    catalogo = (
        Producto("H", "h", "a", 1000, 0),
        Producto("P8000", "p", "a", 8000, 10, ("x",)),
        Producto("P5000", "p", "b", 5000, 5, ("x",)),
        Producto("P1500", "p", "c", 1500, 10, ("x",)),
    )
    ctx = Contexto(FECHA, cliente(10000, (Compra("H", hace(100), 1),)), catalogo, evento="x")
    assert armar_carrito(ctx).clave() == (
        True,
        (
            ("P1500", 1, 1500, "evento: x"),
            ("P8000", 1, 8000, "evento: x · afín a tu historial: a"),
        ),
        9500, 950, 8550, ("descuento-evento",),
    )


# --------------------------------------------------------------------------
# c) Tope de ítems: caso 6 de datos_prueba.py
# --------------------------------------------------------------------------
# Fecha 15-sep. FIL-001: 12-jul -> 65 días, vencido. CAF-001: 20-ago -> 26 días, próximo.
# Historial en despensa. Puntajes: FIL-001 40+15=55, CAF-001 20+15=35, CAF-002, TE-001 y
# MER-001 afín 15. Resto 0. FIL-001 entra con min(2, 50) = 2: 4980. Tope 1: fin.
# Sin pack (1 línea), sin evento, 4980 < 25000.
CASO_6 = CASOS[6][1]


def test_caso_6_resultado():
    assert armar_carrito(CASO_6).clave() == (
        True,
        (("FIL-001", 2, 2490, "reposición: última compra hace 65 días · afín a tu historial: despensa"),),
        4980, 0, 4980, (),
    )


def test_caso_6_el_bucle_termina():
    """Prueba de caja blanca: cuenta cuántas veces se entra al cuerpo del bucle del paso 4.

    Con `break` se entra 2 veces (FIL-001 entra; en la segunda vuelta se corta). Si el tope
    saltara con `continue`, se entraría 5 veces, una por cada ficha puntuada. Busca las
    líneas por su texto, no por su número.
    """
    lineas, inicio = inspect.getsourcelines(armar_carrito)
    objetivo = None
    for i, texto in enumerate(lineas):
        if texto.strip() == 'producto = ficha["producto"]':
            objetivo = inicio + i
    assert objetivo is not None
    codigo = armar_carrito.__code__
    vueltas = [0]

    def traza(frame, evento, arg):
        if frame.f_code is not codigo:
            return None
        if evento == "line" and frame.f_lineno == objetivo:
            vueltas[0] += 1
        return traza

    anterior = sys.gettrace()
    sys.settrace(traza)
    try:
        armar_carrito(CASO_6)
    finally:
        sys.settrace(anterior)
    assert vueltas[0] == 2


# --------------------------------------------------------------------------
# d) Con SKU únicos el orden del catálogo no importa
# --------------------------------------------------------------------------

@pytest.mark.parametrize("nombre, ctx", CASOS, ids=[n for n, _ in CASOS])
def test_barajar_catalogo_no_cambia_resultado(nombre, ctx):
    base = armar_carrito(ctx).clave()
    rng = random.Random(2026)
    for _ in range(50):
        catalogo = list(ctx.catalogo)
        rng.shuffle(catalogo)
        assert armar_carrito(dataclasses.replace(ctx, catalogo=tuple(catalogo))).clave() == base


# --------------------------------------------------------------------------
# e) Precondiciones: documentan lo que ocurre HOY, sin juzgarlo
# --------------------------------------------------------------------------
# Son precondiciones (decisiones B y F) que debe garantizar la capa de integración
# (src/comun/tienda_api.py). El carrito no las valida.

def test_stock_none_lanza_type_error():
    # Precondición que garantiza tienda_api.py (stock None -> 0).
    ctx = Contexto(FECHA, cliente(), (Producto("N", "n", "a", 1000, None, ("x",)),), evento="x")
    with pytest.raises(TypeError):
        armar_carrito(ctx)


def test_sku_repetido_da_dos_lineas():
    # Precondición que garantiza tienda_api.py (conserva el primer SKU).
    # Ambos "X" de evento: 25. Orden por precio: 1000 y 2000. Subtotal 3000,
    # evento 3000 * 10 // 100 = 300, total 2700.
    catalogo = (Producto("X", "a", "cat1", 1000, 10, ("x",)), Producto("X", "b", "cat2", 2000, 10, ("x",)))
    ctx = Contexto(FECHA, cliente(), catalogo, evento="x")
    assert armar_carrito(ctx).clave() == (
        True,
        (("X", 1, 1000, "evento: x"), ("X", 1, 2000, "evento: x")),
        3000, 300, 2700, ("descuento-evento",),
    )


# Empate exacto con SKU repetido. Compra de X hace 60 días, 3 unidades. Ambos: vencido 40
# + evento 25 + afín 15 + stock bajo 10 = 90, precio 1000, SKU "X": misma clave. `sort` es
# estable y manda el orden del catálogo. Tope 1.
# Stock 2 primero: min(3, 2) = 2 -> 2000, evento 200, total 1800.
# Stock 1 primero: min(3, 1) = 1 -> 1000, evento 100, total 900.
@pytest.mark.parametrize("stock_primero, esperado", [
    (2, (2, 2000, 200, 1800)),
    (1, (1, 1000, 100, 900)),
])
def test_sku_repetido_empate_depende_del_orden(stock_primero, esperado):
    # Precondición que garantiza tienda_api.py.
    otro = 1 if stock_primero == 2 else 2
    etiquetas = ("x", "recurrente")
    catalogo = (Producto("X", "x", "k", 1000, stock_primero, etiquetas),
                Producto("X", "x", "k", 1000, otro, etiquetas))
    ctx = Contexto(FECHA, cliente(historial=(Compra("X", hace(60), 3),)), catalogo,
                   evento="x", max_items=1)
    cantidad, subtotal, descuento, total = esperado
    motivo = ("reposición: última compra hace 60 días · evento: x · afín a tu historial: k"
              " · últimas unidades: quedan " + str(stock_primero))
    assert armar_carrito(ctx).clave() == (
        True, (("X", cantidad, 1000, motivo),), subtotal, descuento, total, ("descuento-evento",),
    )


def test_precio_cero_da_linea_gratis():
    # Precondición que garantiza tienda_api.py (descarta precio <= 0).
    # Evento 25. Subtotal 0; evento 0 * 10 // 100 = 0, pero la promoción se nombra (G).
    ctx = Contexto(FECHA, cliente(), (Producto("Z", "z", "a", 0, 10, ("x",)),), evento="x")
    assert armar_carrito(ctx).clave() == (
        True, (("Z", 1, 0, "evento: x"),), 0, 0, 0, ("descuento-evento",),
    )


def test_cantidad_cero_en_ultima_compra():
    # Precondición que garantiza tienda_api.py (ignora currentQuantity <= 0).
    # Última compra: hace 40 días con 0 unidades (reemplaza a la de 2, decisión A).
    # Vencido 40 + afín 15 = 55. Cantidad min(0, 10) = 0. Subtotal 0, sin promociones.
    historial = (Compra("V", hace(60), 2), Compra("V", hace(40), 0))
    ctx = Contexto(FECHA, cliente(historial=historial), (Producto("V", "v", "a", 1000, 10, ("recurrente",)),))
    assert armar_carrito(ctx).clave() == (
        True,
        (("V", 0, 1000, "reposición: última compra hace 40 días · afín a tu historial: a"),),
        0, 0, 0, (),
    )


# --------------------------------------------------------------------------
# f) Índice de última compra contra búsqueda lineal
# --------------------------------------------------------------------------

def ultima_por_busqueda_lineal(historial, sku, fecha):
    """Decisiones A y C escritas de otra forma: fecha máxima entre las válidas y, entre
    las de esa fecha, la de mayor posición en el historial."""
    validas = []
    for posicion, compra in enumerate(historial):
        if compra.sku == sku and compra.fecha <= fecha:
            validas.append((compra.fecha, posicion, compra))
    if not validas:
        return None
    return max(validas, key=lambda t: (t[0], t[1]))[2]


def test_indice_igual_a_busqueda_lineal():
    rng = random.Random(1234)
    skus = ["A", "B", "C", "D", "E"]
    fechas = [FECHA + timedelta(days=d) for d in (-40, -30, -30, -10, 0, 0, 5, 20)]
    for _ in range(300):
        historial = tuple(
            Compra(rng.choice(skus), rng.choice(fechas), rng.randint(1, 3))
            for _ in range(rng.randint(0, 30))
        )
        indice = indexar_ultimas_compras(historial, FECHA)
        for sku in skus:
            esperado = ultima_por_busqueda_lineal(historial, sku, FECHA)
            if esperado is None:
                assert sku not in indice
            else:
                assert indice[sku] is esperado
