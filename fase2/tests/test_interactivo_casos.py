"""Casos de aceptación de la modalidad interactiva (docs/especificacion_interactiva_v2.md, sección 7).

Escrito por el asistente de organización, no por un agente de código. Cada caso parte de la
propuesta automática de un caso de datos_prueba.py (con el catálogo de complementos) y exige
que cada versión devuelva el resultado calculado a mano en la especificación. Las tres
versiones se prueban por separado: si una todavía no tiene ajustar_carrito, sus pruebas se
omiten en vez de fallar.

Los valores salen de un script de referencia aparte (no es código del proyecto). Si una
versión discrepa, comprueben primero las reglas de la sección 3 de la especificación antes de
decidir si el error está en el código o en estos valores. Los agentes de código no deben
editar este archivo.

    cd fase2 && pytest tests/test_interactivo_casos.py -v
"""

from __future__ import annotations

import importlib

import pytest

from src.comun.datos_prueba import CASOS_COMPLEMENTOS
from src.comun.modelos import Ajuste, ResultadoAjuste

VERSIONES = ("imperativo", "oo", "funcional")

M = None   # "el motivo es el de la propuesta"


def q(sku):
    return Ajuste("quitar", sku)


def c(sku, n):
    return Ajuste("cambiar", sku, n)


def a(sku, n=None):
    return Ajuste("agregar", sku, n)


def d(sku):
    return Ajuste("descartar", sku)


# Cada caso: id, índice del caso de datos_prueba, ajustes, líneas finales, subtotal,
# descuento, total, promociones, rechazos, sugerencias.
# Líneas: (sku, cantidad, precio, motivo) con motivo M = el de la propuesta.
FIL2 = ("FIL-001", 2, 2490, M)
CAF1 = ("CAF-001", 1, 12990, M)
CHO1 = ("CHO-001", 1, 2790, M)
PAN1 = ("PAN-001", 1, 7990, M)
PRE1 = ("PRE-001", 1, 24990, "agregado por el cliente")
CAF_COMP = ("CAF-001", 1, 12990, "complemento de PRE-001")

SIN_CAMBIO_0 = ([FIL2, CAF1], 17970, 898, 17072, ("pack-reposicion",))

CASOS_ACEPTACION = [
    # ---- quitar y cambiar (caso 0) ----
    ("A", 0, [q("CAF-001")], [FIL2], 4980, 0, 4980, (), (), ()),
    ("B", 0, [c("CAF-001", 3)], [FIL2, ("CAF-001", 3, 12990, M)], 43950, 6187, 37763,
     ("pack-reposicion", "envio-gratis"), (), ()),
    ("C", 0, [c("CAF-001", 4)], *SIN_CAMBIO_0,
     ("cambiar CAF-001: el subtotal 56940 supera el presupuesto (45000)",), ()),
    ("D", 0, [c("CAF-001", 41)], *SIN_CAMBIO_0,
     ("cambiar CAF-001: la cantidad 41 supera el stock (40)",), ()),
    ("E", 0, [c("FIL-001", 0)], *SIN_CAMBIO_0,
     ("cambiar FIL-001: la cantidad debe ser al menos 1",), ()),
    ("F", 0, [q("XYZ-999")], *SIN_CAMBIO_0,
     ("quitar XYZ-999: el producto no está en el carrito",), ()),
    # ---- quitar y cambiar (caso 1, navidad) ----
    ("G", 1, [q("CHO-001"), q("CHO-001")], [FIL2, CAF1, PAN1], 25960, 1697, 24263,
     ("pack-reposicion", "descuento-evento"),
     ("quitar CHO-001: el producto no está en el carrito",), ()),
    ("I", 1, [q("FIL-001"), q("CAF-001"), q("CHO-001"), q("PAN-001")], [], 0, 0, 0, (), (), ()),
    ("J", 1, [], [FIL2, CAF1, CHO1, PAN1], 28750, 5966, 22784,
     ("pack-reposicion", "descuento-evento", "envio-gratis"), (), ()),
    # ---- agregar y complementos ----
    ("H1", 0, [a("PRE-001")], [FIL2, CAF1, PRE1], 42960, 4888, 38072,
     ("pack-reposicion", "envio-gratis"), (), ()),
    ("H2", 2, [a("PRE-001")], [PRE1], 24990, 0, 24990, (), (), ()),
    ("H3", 0, [q("CAF-001"), a("PRE-001")], [FIL2, PRE1], 29970, 3990, 25980,
     ("envio-gratis",), (), (("CAF-001", "PRE-001"),)),
    ("H4", 0, [q("CAF-001"), a("PRE-001"), a("CAF-001")], [FIL2, PRE1, CAF_COMP], 42960, 4888, 38072,
     ("pack-reposicion", "envio-gratis"), (), ()),
    # ---- descartar ----
    ("H5", 0, [q("CAF-001"), a("PRE-001"), d("CAF-001")], [FIL2, PRE1], 29970, 3990, 25980,
     ("envio-gratis",), (), ()),
    ("H6", 0, [q("CAF-001"), a("PRE-001"), d("CAF-001"), a("CAF-001")], [FIL2, PRE1, CAF_COMP],
     42960, 4888, 38072, ("pack-reposicion", "envio-gratis"), (), ()),
    ("H7", 0, [d("ZZZ-999")], *SIN_CAMBIO_0, (), ()),
    # ---- rechazos de agregar ----
    ("R1", 0, [a("PRE-001", 5)], *SIN_CAMBIO_0,
     ("agregar PRE-001: la cantidad 5 supera el stock (4)",), ()),
    ("R2", 0, [a("FIL-001")], *SIN_CAMBIO_0,
     ("agregar FIL-001: el producto ya está en el carrito",), ()),
    ("R3", 0, [a("ZZZ-999")], *SIN_CAMBIO_0,
     ("agregar ZZZ-999: el producto no existe en el catálogo",), ()),
    ("R4", 0, [a("TE-001")], *SIN_CAMBIO_0,
     ("agregar TE-001: la categoría despensa ya tiene el máximo de productos (2)",), ()),
    ("R5", 0, [a("PRE-001", 2)], *SIN_CAMBIO_0,
     ("agregar PRE-001: el subtotal 67950 supera el presupuesto (45000)",), ()),
    ("R6", 6, [a("MER-001")], [FIL2], 4980, 0, 4980, (),
     ("agregar MER-001: el carrito ya tiene el máximo de productos (1)",), ()),
    ("R7", 0, [a("PRE-001", 0)], *SIN_CAMBIO_0,
     ("agregar PRE-001: la cantidad debe ser al menos 1",), ()),
]


def _funcion(version: str):
    modulo = importlib.import_module(f"src.{version}.carrito")
    funcion = getattr(modulo, "ajustar_carrito", None)
    if funcion is None:
        pytest.skip(f"la versión {version} todavía no tiene ajustar_carrito")
    return funcion, modulo.armar_carrito


def _normal(lineas, motivos_propuesta):
    return tuple(sorted(
        (sku, cant, precio, motivos_propuesta[sku] if motivo is M else motivo)
        for sku, cant, precio, motivo in lineas
    ))


@pytest.mark.parametrize("version", VERSIONES)
@pytest.mark.parametrize(
    "caso", CASOS_ACEPTACION, ids=[x[0] for x in CASOS_ACEPTACION]
)
def test_caso_de_aceptacion(version, caso):
    _, indice, ajustes, lineas, subtotal, descuento, total, promos, rechazos, sugerencias = caso
    ajustar, armar = _funcion(version)
    ctx = CASOS_COMPLEMENTOS[indice][1]
    propuesta = armar(ctx)
    resultado = ajustar(ctx, propuesta, tuple(ajustes))

    assert isinstance(resultado, ResultadoAjuste)
    motivos = {l.sku: l.motivo for l in propuesta.lineas}
    carrito = resultado.carrito
    esperado = _normal(lineas, motivos)
    real = tuple(sorted((l.sku, l.cantidad, l.precio_unitario, l.motivo) for l in carrito.lineas))
    assert real == esperado, f"{caso[0]}: líneas distintas"
    assert carrito.disparado == bool(lineas)
    assert (carrito.subtotal, carrito.descuento, carrito.total) == (subtotal, descuento, total)
    assert tuple(sorted(carrito.promociones)) == tuple(sorted(promos))
    assert tuple(resultado.rechazos) == tuple(rechazos)
    assert tuple((s.sku, s.origen) for s in resultado.sugerencias) == tuple(sugerencias)


@pytest.mark.parametrize("version", VERSIONES)
@pytest.mark.parametrize(
    "caso", CASOS_ACEPTACION, ids=[x[0] for x in CASOS_ACEPTACION]
)
def test_invariantes_y_orden(version, caso):
    _, indice, ajustes, *_ = caso
    ajustar, armar = _funcion(version)
    ctx = CASOS_COMPLEMENTOS[indice][1]
    propuesta = armar(ctx)
    resultado = ajustar(ctx, propuesta, tuple(ajustes))
    carrito = resultado.carrito
    skus = [l.sku for l in carrito.lineas]
    stock = {p.sku: p.stock for p in ctx.catalogo}

    assert len(skus) == len(set(skus))
    assert len(skus) <= ctx.max_items
    assert carrito.subtotal - carrito.descuento == carrito.total
    assert carrito.total <= ctx.cliente.presupuesto
    assert all(1 <= l.cantidad <= stock[l.sku] for l in carrito.lineas)
    assert all(l.motivo for l in carrito.lineas)
    assert carrito.disparado == bool(carrito.lineas)
    if not carrito.disparado:
        assert carrito.total == 0 and not carrito.promociones
    # las líneas que ya estaban conservan su orden relativo y las nuevas van al final
    quitados = {x.sku for x in ajustes if x.accion == "quitar"}   # si se vuelve a agregar, va al final
    previas = [l.sku for l in propuesta.lineas if l.sku in skus and l.sku not in quitados]
    assert [s for s in skus if s in previas] == previas
    assert skus[:len(previas)] == previas
    # ninguna sugerencia apunta a algo que ya está en el carrito, ni se repite
    sugeridos = [s.sku for s in resultado.sugerencias]
    assert not set(sugeridos) & set(skus)
    assert len(sugeridos) == len(set(sugeridos))
    # el motivo, el stock y el ctx no se tocan: dos ejecuciones dan lo mismo
    assert ajustar(ctx, propuesta, tuple(ajustes)).clave() == resultado.clave()


@pytest.mark.parametrize("version", VERSIONES)
@pytest.mark.parametrize("indice", [0, 1, 5, 6, 7, 8, 9])
def test_sin_ajustes_devuelve_la_propuesta(version, indice):
    ajustar, armar = _funcion(version)
    ctx = CASOS_COMPLEMENTOS[indice][1]
    propuesta = armar(ctx)
    resultado = ajustar(ctx, propuesta, ())
    assert resultado.carrito.clave() == propuesta.clave()
    assert resultado.rechazos == ()


@pytest.mark.parametrize("version", VERSIONES)
def test_descartar_no_depende_del_orden(version):
    """Descartar antes o después de que exista la sugerencia tiene el mismo efecto (3.6)."""
    ajustar, armar = _funcion(version)
    ctx = CASOS_COMPLEMENTOS[0][1]
    propuesta = armar(ctx)
    antes = ajustar(ctx, propuesta, (d("CAF-001"), q("CAF-001"), a("PRE-001")))
    despues = ajustar(ctx, propuesta, (q("CAF-001"), a("PRE-001"), d("CAF-001")))
    assert antes.clave() == despues.clave()
    assert antes.sugerencias == ()
