"""Equivalencia entre las tres versiones con contextos generados al azar.

Escrita por el asistente de organización (no por un agente de código). Complementa a
test_equivalencia.py, que solo usa los 10 casos de datos_prueba.py: aquí se generan miles de
contextos con una semilla fija (repetibles) y se exige que las tres versiones devuelvan el mismo
ResultadoCarrito, comparado con clave().

Qué cubre: catálogos de 0 a 14 productos, historiales con fechas en los bordes de la
especificación (13, 14, 23, 24, 29, 30 y 31 días) y también futuras, eventos, stocks, topes y
presupuestos variados.

Qué NO cubre: datos que violan las precondiciones (SKU repetido, stock None, precios o
cantidades menores que 1). Ahí las versiones se comportan distinto y no se comparan.

    cd fase2 && pytest tests/test_aleatorio_equivalencia.py -v
"""

from __future__ import annotations

import random
from datetime import date, timedelta

import pytest

from src.comun.modelos import Cliente, Compra, Contexto, Producto
from src.funcional.carrito import armar_carrito as funcional
from src.imperativo.carrito import armar_carrito as imperativo
from src.oo.carrito import armar_carrito as oo

CATEGORIAS = ["a", "b", "c", "d"]
ETIQUETAS = ["recurrente", "navidad", "cyber", "regalo"]
HOY = date(2026, 12, 10)
DESFASES_DIAS = [-200, -151, -65, -31, -30, -29, -24, -23, -14, -13, -1, 0, 3]
CANTIDAD_DE_CONTEXTOS = 3000


def _contexto_al_azar(rng: random.Random) -> Contexto:
    catalogo = tuple(
        Producto(
            sku=f"S{i:02d}",
            nombre=f"producto {i}",
            categoria=rng.choice(CATEGORIAS),
            precio=rng.choice([1, 5, 990, 2490, 3490, 7990, 12990, 27776, 50000]),
            stock=rng.choice([0, 1, 3, 6, 7, 50]),
            etiquetas=tuple(rng.sample(ETIQUETAS, rng.randint(0, 2))),
        )
        for i in range(rng.randint(0, 14))
    )
    historial = []
    for _ in range(rng.randint(0, 10) if catalogo else 0):
        producto = rng.choice(catalogo)
        fecha = HOY + timedelta(days=rng.choice(DESFASES_DIAS))
        historial.append(Compra(producto.sku, fecha, rng.randint(1, 4)))
    cliente = Cliente(
        "c", "cliente", rng.choice([500, 2000, 5000, 20000, 45000, 200000]), tuple(historial)
    )
    return Contexto(
        HOY,
        cliente,
        catalogo,
        rng.choice([None, None, "navidad", "recurrente", "cyber", ""]),
        rng.choice([0, 1, 2, 3, 6, 10]),
        rng.choice([0, 1, 2, 3]),
    )


def test_las_tres_versiones_coinciden_con_contextos_al_azar():
    rng = random.Random(20261119)
    disparados = 0
    for numero in range(CANTIDAD_DE_CONTEXTOS):
        ctx = _contexto_al_azar(rng)
        resultados = [version(ctx) for version in (imperativo, oo, funcional)]
        claves = [r.clave() for r in resultados]
        assert claves[0] == claves[1] == claves[2], (
            f"contexto {numero}: las versiones difieren\n"
            f"imperativa: {claves[0]}\norientada a objetos: {claves[1]}\nfuncional: {claves[2]}"
        )
        disparados += resultados[0].disparado
    # Si casi ningún contexto dispara, la prueba no comprobaría nada de la selección.
    assert disparados > CANTIDAD_DE_CONTEXTOS * 0.15, f"solo {disparados} contextos dispararon"
