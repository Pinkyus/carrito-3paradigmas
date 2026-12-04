"""Las tres versiones deben producir el mismo carrito con los mismos datos.

Esta es la prueba que sostiene el argumento central del informe y los seis
puntos de "programa ejecutable" de la pauta: un solo comando demuestra que las
tres implementaciones son equivalentes.

    cd fase2 && pytest -v

Mientras una versión no esté implementada, sus casos se marcan como omitidos.
A medida que se implementan, los tests se activan solos.
"""

from __future__ import annotations

import pytest

from src.comun.datos_prueba import CASOS
from src.comun.modelos import Contexto, ResultadoCarrito
from src.funcional import carrito as funcional
from src.imperativo import carrito as imperativo
from src.oo import carrito as oo

VERSIONES = {
    "imperativa": imperativo.armar_carrito,
    "orientada a objetos": oo.armar_carrito,
    "funcional": funcional.armar_carrito,
}

CASOS_ID = [nombre for nombre, _ in CASOS]


def _ejecutar(fn, ctx: Contexto) -> ResultadoCarrito:
    """Corre una versión, u omite el test si todavía no está implementada."""
    try:
        return fn(ctx)
    except NotImplementedError as exc:
        pytest.skip(f"versión aún no implementada: {exc}")


@pytest.mark.parametrize("caso", CASOS, ids=CASOS_ID)
def test_las_tres_versiones_coinciden(caso):
    """El corazón del trabajo: mismo contexto, mismo carrito."""
    _, ctx = caso
    resultados = {
        nombre: _ejecutar(fn, ctx).clave() for nombre, fn in VERSIONES.items()
    }
    referencia = resultados["imperativa"]
    for nombre, clave in resultados.items():
        assert clave == referencia, (
            f"la versión {nombre} difiere de la imperativa en este caso"
        )


@pytest.mark.parametrize("caso", CASOS, ids=CASOS_ID)
@pytest.mark.parametrize("nombre", list(VERSIONES))
def test_resultado_es_coherente(nombre, caso):
    """Invariantes que las tres deben cumplir por separado."""
    _, ctx = caso
    r = _ejecutar(VERSIONES[nombre], ctx)

    if not r.disparado:
        assert r.lineas == ()
        assert r.total == 0
        return

    skus = [l.sku for l in r.lineas]
    assert len(skus) == len(set(skus)), "un SKU aparece dos veces"
    assert len(r.lineas) <= ctx.max_items, "se pasó del tope de ítems"
    assert r.subtotal - r.descuento == r.total, "el total no cuadra"
    assert r.total <= ctx.cliente.presupuesto, "se pasó del presupuesto"
    assert all(l.motivo for l in r.lineas), "hay una línea sin explicación"

    disponibles = {p.sku: p for p in ctx.catalogo if p.stock > 0}
    for l in r.lineas:
        assert l.sku in disponibles, f"{l.sku} no está disponible"
        assert l.cantidad <= disponibles[l.sku].stock, f"{l.sku} excede el stock"


@pytest.mark.parametrize("nombre", list(VERSIONES))
def test_es_determinista(nombre):
    """Dos ejecuciones con el mismo contexto dan el mismo carrito.

    Si esto falla, casi siempre es un `set` cuyo orden se filtró al resultado.
    """
    _, ctx = CASOS[0]
    fn = VERSIONES[nombre]
    assert _ejecutar(fn, ctx).clave() == _ejecutar(fn, ctx).clave()
