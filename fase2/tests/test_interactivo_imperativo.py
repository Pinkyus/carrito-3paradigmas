"""Pruebas propias de ajustar_carrito en la versión IMPERATIVA.

Complementan tests/test_interactivo_casos.py (que no se edita). Importan solo de
src.imperativo.carrito y de src.comun. Los resultados esperados están calculados A MANO
con docs/especificacion_interactiva_v2.md; el cálculo va en un comentario.

    cd fase2 && pytest tests/test_interactivo_imperativo.py -v
"""

from __future__ import annotations

import copy

import pytest

from src.comun.datos_prueba import CASOS_COMPLEMENTOS
from src.comun.modelos import NO_DISPARADO, Ajuste
from src.imperativo.carrito import ajustar_carrito, armar_carrito

CASO_0 = CASOS_COMPLEMENTOS[0][1]   # propuesta: FIL-001 x2, CAF-001 x1; total 17072
CASO_2 = CASOS_COMPLEMENTOS[2][1]   # cliente sin historial, presupuesto 30000: NO_DISPARADO


def test_ctx_y_propuesta_no_se_modifican():
    propuesta = armar_carrito(CASO_0)
    ajustes = (Ajuste("quitar", "CAF-001"), Ajuste("agregar", "PRE-001"),
               Ajuste("descartar", "CAF-001"), Ajuste("agregar", "CAF-001"),
               Ajuste("cambiar", "FIL-001", 3))
    ctx_antes = copy.deepcopy(CASO_0)
    propuesta_antes = copy.deepcopy(propuesta)
    ajustar_carrito(CASO_0, propuesta, ajustes)
    assert CASO_0 == ctx_antes
    assert propuesta == propuesta_antes


def test_rechazos_conservan_el_orden():
    # Cuatro ajustes rechazados, cada uno por su primera comprobación (3.1 a 3.3).
    # CAF-001 tiene stock 40. El carrito no cambia: total 17072.
    propuesta = armar_carrito(CASO_0)
    ajustes = (Ajuste("agregar", "ZZZ-999"), Ajuste("quitar", "XYZ-999"),
               Ajuste("agregar", "FIL-001"), Ajuste("cambiar", "CAF-001", 41))
    resultado = ajustar_carrito(CASO_0, propuesta, ajustes)
    assert resultado.rechazos == (
        "agregar ZZZ-999: el producto no existe en el catálogo",
        "quitar XYZ-999: el producto no está en el carrito",
        "agregar FIL-001: el producto ya está en el carrito",
        "cambiar CAF-001: la cantidad 41 supera el stock (40)",
    )
    assert resultado.carrito.clave() == propuesta.clave()


def test_agregar_sobre_no_disparado():
    # Caso 2: sin historial ni evento -> NO_DISPARADO. Se agrega TAZ-001 (menaje, 8990,
    # stock 15, pide TE-001). Ninguna línea pide TAZ-001: "agregado por el cliente".
    # Subtotal 8990: sin reposición, sin evento, 8990 < 25000. Total 8990.
    # Sugerencia TE-001 desde TAZ-001: stock 25 >= 1, 1 línea < 6, despensa 0 < 2,
    # 8990 + 5490 = 14480 <= 30000.
    propuesta = armar_carrito(CASO_2)
    assert propuesta == NO_DISPARADO
    resultado = ajustar_carrito(CASO_2, propuesta, (Ajuste("agregar", "TAZ-001"),))
    assert resultado.carrito.clave() == (
        True, (("TAZ-001", 1, 8990, "agregado por el cliente"),), 8990, 0, 8990, (),
    )
    assert resultado.rechazos == ()
    assert [(s.sku, s.origen) for s in resultado.sugerencias] == [("TE-001", "TAZ-001")]


def test_aceptar_la_sugerencia_desde_cero():
    # Lo anterior y después agregar TE-001: TAZ-001 lo pide -> "complemento de TAZ-001".
    # Subtotal 8990 + 5490 = 14480; sin promociones. Ya no queda nada que sugerir.
    propuesta = armar_carrito(CASO_2)
    resultado = ajustar_carrito(CASO_2, propuesta,
                                (Ajuste("agregar", "TAZ-001"), Ajuste("agregar", "TE-001")))
    assert resultado.carrito.clave() == (
        True,
        (("TAZ-001", 1, 8990, "agregado por el cliente"),
         ("TE-001", 1, 5490, "complemento de TAZ-001")),
        14480, 0, 14480, (),
    )
    assert resultado.sugerencias == ()


# --------------------------------------------------------------------------
# Precondiciones sin validar (decisión P): documentan lo que ocurre HOY, sin
# afirmar que esté bien ni mal. Las debe garantizar quien llama (el programa
# interactivo).
# --------------------------------------------------------------------------

def test_accion_desconocida_se_ignora_sin_rechazo():
    # Hoy una acción desconocida no cambia nada y no produce rechazo, así que el
    # invariante "rechazos + aceptados = número de ajustes" deja de cumplirse.
    propuesta = armar_carrito(CASO_0)
    resultado = ajustar_carrito(CASO_0, propuesta, (Ajuste("vaciar", "FIL-001"),))
    assert resultado.carrito.clave() == propuesta.clave()
    assert resultado.rechazos == ()


def test_cambiar_sin_cantidad_lanza_type_error():
    # "cambiar" exige cantidad; con None, la comparación `None < 1` lanza TypeError.
    propuesta = armar_carrito(CASO_0)
    with pytest.raises(TypeError):
        ajustar_carrito(CASO_0, propuesta, (Ajuste("cambiar", "FIL-001"),))
