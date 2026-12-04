"""Pruebas propias de ajustar_carrito en la versión FUNCIONAL.

Complementan a test_interactivo_casos.py (los casos de aceptación de la sección 7 de
docs/especificacion_interactiva_v2.md, comunes a las tres versiones) con lo que solo tiene
sentido en esta versión: la pureza observable, la ausencia de bucles y de mutación en el
código de la modalidad interactiva, el orden de los rechazos y el carrito construido desde
una propuesta NO_DISPARADO.

Los valores esperados están calculados A MANO con las reglas de la sección 3 de la
especificación interactiva; el cálculo va en el comentario de cada prueba.

    cd fase2 && pytest tests/test_interactivo_funcional.py -v
"""

from __future__ import annotations

import ast
import copy
import inspect

import pytest

from src.comun.datos_prueba import CASOS_COMPLEMENTOS
from src.comun.modelos import NO_DISPARADO, Ajuste, ResultadoAjuste, Sugerencia
from src.funcional import carrito as f


def q(sku):
    return Ajuste("quitar", sku)


def c(sku, n):
    return Ajuste("cambiar", sku, n)


def a(sku, n=None):
    return Ajuste("agregar", sku, n)


def d(sku):
    return Ajuste("descartar", sku)


# Caso 0 (15-sep, cliente recurrente, presupuesto 45000, sin evento): propuesta FIL-001 x2
# y CAF-001 x1, subtotal 17970, descuento 898, total 17072.
CTX_0 = CASOS_COMPLEMENTOS[0][1]
# Caso 2 (15-sep, cliente sin historial, presupuesto 30000, sin evento): NO_DISPARADO.
CTX_2 = CASOS_COMPLEMENTOS[2][1]


# --------------------------------------------------------------------------------------
# Pureza observable
# --------------------------------------------------------------------------------------

ESCENARIOS = [
    ("sin ajustes", 0, ()),
    ("quitar y agregar con sugerencia", 0, (q("CAF-001"), a("PRE-001"))),
    ("descartar y agregar a mano", 0, (q("CAF-001"), a("PRE-001"), d("CAF-001"), a("CAF-001"))),
    ("rechazos encadenados", 0, (a("ZZZ-999"), c("CAF-001", 0), a("FIL-001"))),
    ("cambiar cantidad", 0, (c("CAF-001", 3),)),
    ("desde cero", 2, (a("TAZ-001"), a("TE-001"))),
    ("navidad", 1, (q("CHO-001"), a("MER-001"))),
]


@pytest.mark.parametrize("escenario", ESCENARIOS, ids=[e[0] for e in ESCENARIOS])
def test_pureza_mismas_entradas_mismo_resultado_y_entradas_intactas(escenario):
    _, indice, ajustes = escenario
    ctx = CASOS_COMPLEMENTOS[indice][1]
    propuesta = f.armar_carrito(ctx)
    copia_ctx, copia_propuesta, copia_ajustes = (
        copy.deepcopy(ctx), copy.deepcopy(propuesta), copy.deepcopy(ajustes))

    primero = f.ajustar_carrito(ctx, propuesta, ajustes)
    segundo = f.ajustar_carrito(ctx, propuesta, ajustes)

    assert isinstance(primero, ResultadoAjuste)
    assert primero == segundo
    assert ctx == copia_ctx
    assert propuesta == copia_propuesta
    assert ajustes == copia_ajustes


# --------------------------------------------------------------------------------------
# Sin bucles ni mutación en el código de la modalidad interactiva
# --------------------------------------------------------------------------------------
# Se analiza el árbol sintáctico de carrito.py desde la clase EstadoAjuste (donde empieza
# la sección interactiva) hasta el final. Los `for` de las comprehensions son nodos
# ast.comprehension, no ast.For, así que no cuentan como bucles.

METODOS_QUE_MUTAN = frozenset({
    "append", "extend", "insert", "pop", "remove", "sort", "reverse",
    "update", "add", "discard", "clear", "setdefault", "popitem",
})


def _nodos_de_la_seccion_interactiva():
    arbol = ast.parse(inspect.getsource(f))
    inicio = next(n.lineno for n in arbol.body
                  if isinstance(n, ast.ClassDef) and n.name == "EstadoAjuste")
    return tuple(nodo for raiz in arbol.body if raiz.lineno >= inicio for nodo in ast.walk(raiz))


def test_la_seccion_interactiva_existe_y_contiene_ajustar_carrito():
    nombres = {n.name for n in _nodos_de_la_seccion_interactiva()
               if isinstance(n, ast.FunctionDef)}
    assert {"ajustar_carrito", "reductor_ajustes", "sugerencias_de", "aplicar_agregar",
            "aplicar_cambiar", "aplicar_quitar", "aplicar_descartar", "carrito_final"} <= nombres


def test_ajustar_carrito_y_sus_auxiliares_no_usan_bucles():
    bucles = [(type(n).__name__, n.lineno) for n in _nodos_de_la_seccion_interactiva()
              if isinstance(n, (ast.For, ast.While, ast.AsyncFor))]
    assert bucles == []


def test_ajustar_carrito_y_sus_auxiliares_no_mutan():
    nodos = _nodos_de_la_seccion_interactiva()
    reasignaciones = [n.lineno for n in nodos
                      if isinstance(n, (ast.AugAssign, ast.Global, ast.Nonlocal, ast.Delete))]
    asignacion_por_indice = [n.lineno for n in nodos if isinstance(n, ast.Assign)
                             and any(isinstance(t, (ast.Subscript, ast.Attribute))
                                     for t in n.targets)]
    metodos = [(n.func.attr, n.lineno) for n in nodos
               if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
               and n.func.attr in METODOS_QUE_MUTAN]
    assert (reasignaciones, asignacion_por_indice, metodos) == ([], [], [])


# --------------------------------------------------------------------------------------
# Los rechazos conservan el orden de los ajustes
# --------------------------------------------------------------------------------------
# Caso 0. Cinco ajustes, todos rechazados, cada uno por una regla distinta:
#   agregar ZZZ-999: no está en el catálogo (3.3.1).
#   quitar XYZ-999: no está en el carrito (3.1.1).
#   cambiar CAF-001 a 0: está en el carrito, pero 0 < 1 (3.2.2).
#   agregar FIL-001: ya está en el carrito (3.3.2).
#   agregar TE-001: existe, no está, cantidad 1, stock 25; 2 líneas < 6; pero despensa
#     ya tiene 2 líneas (FIL-001 y CAF-001) y el tope es 2 (3.3.6).
# Ninguno cambia nada: el carrito es la propuesta (17970, 898, 17072).
# 5 rechazos + 0 aceptados = 5 ajustes.
def test_rechazos_en_el_orden_de_los_ajustes():
    ajustes = (a("ZZZ-999"), q("XYZ-999"), c("CAF-001", 0), a("FIL-001"), a("TE-001"))
    propuesta = f.armar_carrito(CTX_0)
    resultado = f.ajustar_carrito(CTX_0, propuesta, ajustes)
    assert resultado.rechazos == (
        "agregar ZZZ-999: el producto no existe en el catálogo",
        "quitar XYZ-999: el producto no está en el carrito",
        "cambiar CAF-001: la cantidad debe ser al menos 1",
        "agregar FIL-001: el producto ya está en el carrito",
        "agregar TE-001: la categoría despensa ya tiene el máximo de productos (2)",
    )
    assert resultado.carrito.clave() == propuesta.clave()


# Caso 0, mezclando aceptados y rechazados:
#   quitar CAF-001: aceptado. Líneas FIL-001 x2.
#   quitar CAF-001: rechazado, ya no está.
#   agregar PRE-001 x5: rechazado por stock (5 > 4).
#   agregar PRE-001: aceptado. Líneas FIL-001 x2, PRE-001 x1 (agregado por el cliente:
#     FIL-001 no declara complementos). Subtotal 4980 + 24990 = 29970.
# Promociones: una sola línea de reposición, sin pack; sin evento; 29970 >= 25000,
# envío 3990. Total 25980. Sugerencia: PRE-001 pide CAF-001, que no está, no está
# descartado, tiene stock 40, 2 líneas < 6, despensa con 1 < 2, 29970 + 12990 = 42960
# <= 45000: Sugerencia(CAF-001, PRE-001). 2 rechazos + 2 aceptados = 4 ajustes.
def test_rechazos_intercalados_con_ajustes_aceptados():
    ajustes = (q("CAF-001"), q("CAF-001"), a("PRE-001", 5), a("PRE-001"))
    resultado = f.ajustar_carrito(CTX_0, f.armar_carrito(CTX_0), ajustes)
    assert resultado.rechazos == (
        "quitar CAF-001: el producto no está en el carrito",
        "agregar PRE-001: la cantidad 5 supera el stock (4)",
    )
    assert [(l.sku, l.cantidad, l.motivo) for l in resultado.carrito.lineas] == [
        ("FIL-001", 2,
         "reposición: última compra hace 65 días · afín a tu historial: despensa"),
        ("PRE-001", 1, "agregado por el cliente"),
    ]
    assert (resultado.carrito.subtotal, resultado.carrito.descuento,
            resultado.carrito.total) == (29970, 3990, 25980)
    assert resultado.sugerencias == (Sugerencia("CAF-001", "PRE-001"),)


# --------------------------------------------------------------------------------------
# Agregar sobre una propuesta NO_DISPARADO (decisión Q)
# --------------------------------------------------------------------------------------
# Caso 2: cliente sin historial, presupuesto 30000, sin evento. La propuesta es
# NO_DISPARADO: no hay líneas.
#
# agregar TAZ-001 (menaje, 8990, stock 15, declara complemento:TE-001):
#   existe; no está; cantidad 1; 1 <= 15; 0 líneas < 6; menaje 0 < 2; 8990 <= 30000.
#   Ninguna línea lo pide: "agregado por el cliente". Subtotal 8990.
#   Promociones: TAZ-001 no es recurrente; sin evento; 8990 < 25000. Total 8990.
#   Sugerencia: TAZ-001 pide TE-001; no está, existe, no descartado; stock 25; 1 línea
#   < 6; despensa 0 < 2; 8990 + 5490 = 14480 <= 30000. Sugerencia(TE-001, TAZ-001).
def test_agregar_sobre_no_disparado():
    propuesta = f.armar_carrito(CTX_2)
    assert propuesta == NO_DISPARADO
    resultado = f.ajustar_carrito(CTX_2, propuesta, (a("TAZ-001"),))
    assert resultado.carrito.disparado is True
    assert resultado.carrito.clave() == (
        True, (("TAZ-001", 1, 8990, "agregado por el cliente"),), 8990, 0, 8990, ())
    assert resultado.rechazos == ()
    assert resultado.sugerencias == (Sugerencia("TE-001", "TAZ-001"),)


# Lo mismo y después se acepta la sugerencia (agregar TE-001):
#   TE-001 (despensa, 5490, stock 25): pasa las siete comprobaciones (14480 <= 30000).
#   TAZ-001 lo pide: motivo "complemento de TAZ-001".
#   TE-001 es recurrente, pero el cliente nunca lo compró: no es vencido ni próximo, no
#   cuenta para el pack. Sin evento. 14480 < 25000. Total 14480, sin promociones.
#   Sugerencias: TE-001 ya está; TE-001 no declara complementos. Ninguna.
def test_agregar_sobre_no_disparado_aceptando_la_sugerencia():
    resultado = f.ajustar_carrito(CTX_2, f.armar_carrito(CTX_2), (a("TAZ-001"), a("TE-001")))
    assert resultado.carrito.clave() == (
        True,
        (("TAZ-001", 1, 8990, "agregado por el cliente"),
         ("TE-001", 1, 5490, "complemento de TAZ-001")),
        14480, 0, 14480, (),
    )
    assert [l.sku for l in resultado.carrito.lineas] == ["TAZ-001", "TE-001"]
    assert resultado.sugerencias == ()


# Sobre NO_DISPARADO, quitar y cambiar se rechazan (no hay líneas) y el carrito sigue
# siendo NO_DISPARADO, con los rechazos conservados (3.4 y decisión Q).
def test_quitar_y_cambiar_sobre_no_disparado_se_rechazan():
    resultado = f.ajustar_carrito(CTX_2, f.armar_carrito(CTX_2), (q("FIL-001"), c("FIL-001", 2)))
    assert resultado.carrito == NO_DISPARADO
    assert resultado.rechazos == (
        "quitar FIL-001: el producto no está en el carrito",
        "cambiar FIL-001: el producto no está en el carrito",
    )
    assert resultado.sugerencias == ()
