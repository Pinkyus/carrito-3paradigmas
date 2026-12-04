"""Pruebas propias de la modalidad interactiva en la versión ORIENTADA A OBJETOS.

tests/test_interactivo_casos.py prueba los casos de aceptación de
docs/especificacion_interactiva_v2.md en las tres versiones. Este archivo prueba lo que no
cubre o lo que es propio de esta versión: que `ctx` y `propuesta` no se modifican, que los
rechazos conservan el orden, que se puede agregar sobre una propuesta NO_DISPARADO, algunos
comportamientos de la sección 3 que los casos de aceptación no ejercitan, y que se puede
agregar una acción nueva sin editar las clases de acciones existentes.

Importa las clases de `src.oo.carrito` y, del contrato compartido, los tipos de
`src.comun.modelos` y los casos de `src.comun.datos_prueba`. No importa las otras versiones.

Los valores esperados están calculados A MANO; el cálculo va en el comentario de cada prueba.

    cd fase2 && pytest tests/test_interactivo_oo.py -v
"""

from __future__ import annotations

import copy
import inspect
from dataclasses import replace

import pytest

from src.comun.datos_prueba import CASOS_COMPLEMENTOS
from src.comun.modelos import NO_DISPARADO, Ajuste, ResultadoAjuste
from src.oo import carrito as oo
from src.oo.carrito import (
    ACCIONES,
    PROMOCIONES,
    SUGERIDOR,
    Accion,
    AjustadorDeCarrito,
    Candidato,
    CarritoEnAjuste,
    ajustar_carrito,
    armar_carrito,
)


def q(sku):
    return Ajuste("quitar", sku)


def c(sku, n):
    return Ajuste("cambiar", sku, n)


def a(sku, n=None):
    return Ajuste("agregar", sku, n)


def d(sku):
    return Ajuste("descartar", sku)


CTX_0 = CASOS_COMPLEMENTOS[0][1]     # propuesta FIL-001 x2 y CAF-001 x1, total 17072, presupuesto 45000
CTX_2 = CASOS_COMPLEMENTOS[2][1]     # NO_DISPARADO, cliente sin historial, presupuesto 30000
PROPUESTA_0 = armar_carrito(CTX_0)
MOTIVO_FIL = "reposición: última compra hace 65 días · afín a tu historial: despensa"


def _lineas(resultado: ResultadoAjuste) -> list[tuple[str, int, int, str]]:
    """Las líneas del carrito final EN SU ORDEN (no ordenadas por SKU)."""
    return [(l.sku, l.cantidad, l.precio_unitario, l.motivo) for l in resultado.carrito.lineas]


def _montos(resultado: ResultadoAjuste) -> tuple[int, int, int, tuple[str, ...]]:
    carrito = resultado.carrito
    return carrito.subtotal, carrito.descuento, carrito.total, carrito.promociones


# --------------------------------------------------------------------------------------
# ctx y propuesta no se modifican
# --------------------------------------------------------------------------------------

AJUSTES_QUE_TOCAN_TODO = (
    q("CAF-001"), a("PRE-001"), d("CAF-001"), a("CAF-001"), c("FIL-001", 1), a("ZZZ-999"),
)


@pytest.mark.parametrize("indice", [0, 1, 2, 6])
def test_ctx_y_propuesta_no_se_modifican(indice):
    # Se comparan contra copias profundas tomadas antes de ajustar. Las líneas de la
    # propuesta deben seguir siendo los mismos objetos, en el mismo orden.
    ctx = CASOS_COMPLEMENTOS[indice][1]
    propuesta = armar_carrito(ctx)
    copia_ctx, copia_propuesta = copy.deepcopy(ctx), copy.deepcopy(propuesta)
    lineas_antes = propuesta.lineas

    primero = ajustar_carrito(ctx, propuesta, AJUSTES_QUE_TOCAN_TODO)

    assert ctx == copia_ctx
    assert propuesta == copia_propuesta
    assert propuesta.lineas is lineas_antes
    # y como nada cambió, una segunda ejecución da exactamente lo mismo
    assert ajustar_carrito(ctx, propuesta, AJUSTES_QUE_TOCAN_TODO).clave() == primero.clave()


def test_los_candidatos_de_armar_carrito_no_se_comparten():
    # ajustar_carrito crea sus propios candidatos con Candidato.del_catalogo: ajustar dos
    # veces con distintos ajustes no se contamina.
    con_cambio = ajustar_carrito(CTX_0, PROPUESTA_0, (c("FIL-001", 1),))
    sin_cambio = ajustar_carrito(CTX_0, PROPUESTA_0, ())
    assert con_cambio.carrito.subtotal == 15480
    assert sin_cambio.carrito.clave() == PROPUESTA_0.clave()


# --------------------------------------------------------------------------------------
# Los rechazos conservan el orden de los ajustes
# --------------------------------------------------------------------------------------

def test_rechazos_en_el_orden_de_los_ajustes():
    # Cuatro ajustes rechazados, cada uno por una regla distinta. Ninguno cambia el
    # carrito, que queda igual que la propuesta (17072).
    ajustes = (a("ZZZ-999"), q("XYZ-999"), c("FIL-001", 0), a("PRE-001", 5))
    esperados = (
        "agregar ZZZ-999: el producto no existe en el catálogo",
        "quitar XYZ-999: el producto no está en el carrito",
        "cambiar FIL-001: la cantidad debe ser al menos 1",
        "agregar PRE-001: la cantidad 5 supera el stock (4)",
    )
    resultado = ajustar_carrito(CTX_0, PROPUESTA_0, ajustes)
    assert resultado.rechazos == esperados
    assert resultado.carrito.clave() == PROPUESTA_0.clave()

    # Invertir los ajustes invierte los rechazos: el orden no se normaliza.
    invertido = ajustar_carrito(CTX_0, PROPUESTA_0, tuple(reversed(ajustes)))
    assert invertido.rechazos == tuple(reversed(esperados))


def test_rechazos_intercalados_con_ajustes_aceptados():
    # quitar XYZ (rechazo), quitar CAF-001 (aceptado), quitar CAF-001 (ya no está:
    # rechazo). Queda FIL-001 x2, subtotal 4980, una sola línea de reposición: sin pack.
    # Rechazos + aceptados = 2 + 1 = 3 ajustes.
    resultado = ajustar_carrito(CTX_0, PROPUESTA_0, (q("XYZ-999"), q("CAF-001"), q("CAF-001")))
    assert resultado.rechazos == (
        "quitar XYZ-999: el producto no está en el carrito",
        "quitar CAF-001: el producto no está en el carrito",
    )
    assert _lineas(resultado) == [("FIL-001", 2, 2490, MOTIVO_FIL)]
    assert _montos(resultado) == (4980, 0, 4980, ())


# --------------------------------------------------------------------------------------
# Agregar sobre una propuesta NO_DISPARADO (decisión Q)
# --------------------------------------------------------------------------------------

def test_agregar_sobre_no_disparado_arma_un_carrito_desde_cero():
    # Caso 2: cliente sin historial, presupuesto 30000, sin evento. La propuesta es
    # NO_DISPARADO. quitar y cambiar se rechazan porque no hay líneas.
    # CAF-002 x2 (4990, stock 12) = 9980 y TE-001 x1 (5490) = 5490: subtotal 15470.
    # Ninguno es de reposición (el cliente nunca los compró): sin pack. Sin evento.
    # 15470 < 25000: sin envío. Total 15470. Ningún producto del carrito pide complementos.
    propuesta = armar_carrito(CTX_2)
    assert propuesta == NO_DISPARADO

    resultado = ajustar_carrito(CTX_2, propuesta, (q("FIL-001"), c("FIL-001", 1),
                                                   a("CAF-002", 2), a("TE-001")))
    assert resultado.rechazos == (
        "quitar FIL-001: el producto no está en el carrito",
        "cambiar FIL-001: el producto no está en el carrito",
    )
    assert resultado.carrito.disparado
    assert _lineas(resultado) == [
        ("CAF-002", 2, 4990, "agregado por el cliente"),
        ("TE-001", 1, 5490, "agregado por el cliente"),
    ]
    assert _montos(resultado) == (15470, 0, 15470, ())
    assert resultado.sugerencias == ()


def test_no_disparado_sin_ajustes_aceptados_sigue_no_disparado():
    resultado = ajustar_carrito(CTX_2, NO_DISPARADO, (q("FIL-001"),))
    assert resultado.carrito == NO_DISPARADO
    assert resultado.rechazos == ("quitar FIL-001: el producto no está en el carrito",)


# --------------------------------------------------------------------------------------
# Reglas de la sección 3 que los casos de aceptación no ejercitan
# --------------------------------------------------------------------------------------

def test_agregado_cuenta_para_el_pack_por_definicion_y_no_por_motivo():
    # Quitar CAF-001 y volver a agregarlo: va al FINAL y con motivo "agregado por el
    # cliente" (nadie lo pide: FIL-001 no declara complementos). Sigue siendo próximo
    # (26 días), así que cuenta para el pack aunque su motivo no lo diga (3.4, decisión R).
    # Subtotal 4980 + 12990 = 17970; pack 17970 * 5 // 100 = 898; total 17072.
    resultado = ajustar_carrito(CTX_0, PROPUESTA_0, (q("CAF-001"), a("CAF-001")))
    assert _lineas(resultado) == [
        ("FIL-001", 2, 2490, MOTIVO_FIL),
        ("CAF-001", 1, 12990, "agregado por el cliente"),
    ]
    assert _montos(resultado) == (17970, 898, 17072, ("pack-reposicion",))


def test_cambiar_a_menos_unidades_recalcula_subtotal_y_pack():
    # FIL-001 de 2 a 1: subtotal 17970 - 2490 = 15480. Las dos líneas siguen siendo de
    # reposición: pack 15480 * 5 // 100 = 774. Total 14706. La línea conserva su lugar.
    resultado = ajustar_carrito(CTX_0, PROPUESTA_0, (c("FIL-001", 1),))
    assert [sku for sku, *_ in _lineas(resultado)] == ["FIL-001", "CAF-001"]
    assert _montos(resultado) == (15480, 774, 14706, ("pack-reposicion",))


def test_cambiar_compara_el_subtotal_resultante_con_el_presupuesto():
    # Presupuesto 45000, subtotal 17970. CAF-001 de 1 a 3: 17970 + 2 * 12990 = 43950 <= 45000,
    # entra. Después, FIL-001 de 2 a 3: 43950 + 2490 = 46440 > 45000, se rechaza con el
    # subtotal resultante (no con el precio de una unidad ni con el total con descuentos).
    resultado = ajustar_carrito(CTX_0, PROPUESTA_0, (c("CAF-001", 3), c("FIL-001", 3)))
    assert resultado.rechazos == (
        "cambiar FIL-001: el subtotal 46440 supera el presupuesto (45000)",
    )
    assert resultado.carrito.subtotal == 43950


def test_sugerencia_gana_el_primer_origen():
    # Caso 0 con presupuesto 200000. Queda FIL-001 x2 (4980), MOL-001 (18990) y PRE-001
    # (24990): subtotal 48960; menaje tiene 2 líneas, despensa 1. MOL-001 y PRE-001 piden
    # CAF-001; MOL-001 está antes en las líneas, así que es el origen y PRE-001 no repite
    # la sugerencia. CAF-001 es agregable: stock 40, 3 < 6 líneas, despensa 1 < 2,
    # 48960 + 12990 = 61950 <= 200000.
    # Promociones: una sola línea de reposición (FIL-001): sin pack. Sin evento.
    # 48960 >= 25000: envío 3990. Total 44970.
    ctx = replace(CTX_0, cliente=replace(CTX_0.cliente, presupuesto=200000))
    propuesta = armar_carrito(ctx)
    resultado = ajustar_carrito(ctx, propuesta, (q("CAF-001"), a("MOL-001"), a("PRE-001")))
    assert resultado.rechazos == ()
    assert [(s.sku, s.origen) for s in resultado.sugerencias] == [("CAF-001", "MOL-001")]
    assert _montos(resultado) == (48960, 3990, 44970, ("envio-gratis",))

    # Y al aceptarla, el motivo nombra al primer origen.
    aceptada = ajustar_carrito(ctx, propuesta, (q("CAF-001"), a("MOL-001"), a("PRE-001"),
                                                a("CAF-001")))
    assert _lineas(aceptada)[-1] == ("CAF-001", 1, 12990, "complemento de MOL-001")
    assert aceptada.sugerencias == ()


def test_sugerencia_se_omite_si_la_categoria_esta_llena():
    # Como H3 (sugiere CAF-001 desde PRE-001), pero además se agrega MER-001 (despensa,
    # 3490). Despensa queda con FIL-001 y MER-001: 2 líneas, el tope. Agregar CAF-001 sería
    # rechazado por la comprobación 6, así que no se sugiere (3.5, paso 3).
    # Subtotal 4980 + 24990 + 3490 = 33460. Sin pack (solo FIL-001 es de reposición).
    # 33460 >= 25000: envío 3990. Total 29470.
    resultado = ajustar_carrito(CTX_0, PROPUESTA_0, (q("CAF-001"), a("PRE-001"), a("MER-001")))
    assert resultado.sugerencias == ()
    assert _montos(resultado) == (33460, 3990, 29470, ("envio-gratis",))


def test_descartar_no_cambia_lineas_promociones_ni_total():
    sin = ajustar_carrito(CTX_0, PROPUESTA_0, (q("CAF-001"), a("PRE-001")))
    con = ajustar_carrito(CTX_0, PROPUESTA_0, (q("CAF-001"), d("FIL-001"), a("PRE-001"),
                                               d("ZZZ-999"), d("CAF-001")))
    assert con.carrito == sin.carrito
    assert con.rechazos == ()
    assert [s.sku for s in sin.sugerencias] == ["CAF-001"]
    assert con.sugerencias == ()


# --------------------------------------------------------------------------------------
# Extensibilidad: una acción nueva es una clase nueva
# --------------------------------------------------------------------------------------

def _clases_de_acciones() -> list[type]:
    return [cls for _, cls in inspect.getmembers(oo, inspect.isclass)
            if cls.__module__ == oo.__name__ and issubclass(cls, Accion)]


# Foto de las clases de acciones y del diccionario por defecto, tomada al importar este
# archivo, antes de definir la acción nueva.
FOTO_ACCIONES = {cls: dict(vars(cls)) for cls in _clases_de_acciones()}
FOTO_DICCIONARIO = dict(ACCIONES)


class Vaciar(Accion):
    """Acción inventada para la prueba: saca todas las líneas de una vez.

    Usa solo mensajes que el carrito ya responde (`cantidad_de_lineas`, `lineas`, `quitar`).
    """

    def _ejecutar(self, carrito, ajuste, candidatos, ctx):
        if carrito.cantidad_de_lineas() == 0:
            return "el carrito ya está vacío"
        for candidato, _cantidad in carrito.lineas():
            carrito.quitar(candidato.sku)
        return None


def test_accion_nueva_sin_editar_las_acciones_existentes():
    # vaciar, agregar MER-001, vaciar, vaciar. El segundo vaciar deja el carrito sin
    # líneas; el tercero se rechaza con el prefijo que pone la clase base. Después se
    # agrega PRE-001: queda solo PRE-001 (24990), motivo "agregado por el cliente";
    # sin promociones (24990 < 25000). Sugiere CAF-001 desde PRE-001: stock 40, 1 < 6
    # líneas, despensa vacía, 24990 + 12990 = 37980 <= 45000.
    ajustador = AjustadorDeCarrito({**ACCIONES, "vaciar": Vaciar()}, PROMOCIONES, SUGERIDOR)
    ajustes = (Ajuste("vaciar", "*"), a("MER-001"), Ajuste("vaciar", "*"),
               Ajuste("vaciar", "*"), a("PRE-001"))
    resultado = ajustador.ajustar(CTX_0, PROPUESTA_0, ajustes)

    assert resultado.rechazos == ("vaciar *: el carrito ya está vacío",)
    assert _lineas(resultado) == [("PRE-001", 1, 24990, "agregado por el cliente")]
    assert _montos(resultado) == (24990, 0, 24990, ())
    assert [(s.sku, s.origen) for s in resultado.sugerencias] == [("CAF-001", "PRE-001")]

    # Las acciones existentes no cambiaron, y el punto de entrada por defecto no conoce la
    # acción nueva.
    assert len(FOTO_ACCIONES) == 5          # Accion, Quitar, Cambiar, Agregar, Descartar
    assert all(dict(vars(cls)) == foto for cls, foto in FOTO_ACCIONES.items())
    assert dict(ACCIONES) == FOTO_DICCIONARIO
    assert "vaciar" not in ACCIONES


def test_el_diccionario_por_defecto_es_de_solo_lectura():
    with pytest.raises(TypeError):
        ACCIONES["vaciar"] = Vaciar()


# --------------------------------------------------------------------------------------
# Errores de programación del carrito en ajuste (no son rechazos del cliente)
# --------------------------------------------------------------------------------------

def _carrito_del_caso_0() -> CarritoEnAjuste:
    return CarritoEnAjuste.desde_propuesta(PROPUESTA_0, Candidato.del_catalogo(CTX_0))


def test_quitar_o_cambiar_un_sku_ausente_lanza_value_error():
    carrito = _carrito_del_caso_0()
    with pytest.raises(ValueError, match="el SKU ZZZ-999 no está en el carrito"):
        carrito.quitar("ZZZ-999")
    with pytest.raises(ValueError, match="el SKU ZZZ-999 no está en el carrito"):
        carrito.cambiar_cantidad("ZZZ-999", 1)
    assert carrito.subtotal() == 17970


def test_modificar_despues_de_las_promociones_lanza_value_error():
    carrito = _carrito_del_caso_0()
    for promocion in PROMOCIONES:
        promocion.aplicar(carrito)
    with pytest.raises(ValueError, match="no se pueden modificar líneas después de aplicar promociones"):
        carrito.quitar("FIL-001")
    with pytest.raises(ValueError, match="no se pueden modificar líneas después de aplicar promociones"):
        carrito.cambiar_cantidad("FIL-001", 1)
    assert carrito.cantidad_de_lineas() == 2
