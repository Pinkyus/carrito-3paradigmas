"""Decisiones G, H, I, J y K de docs/especificacion_disparador.md (sección 8).

G y H surgieron en el diseño de la versión orientada a objetos; I, J y K, en el de la
versión funcional. Ninguna tenía prueba propia: ningún caso de datos_prueba.py ni de
test_bordes.py las ejercita. Este archivo las fija. (La decisión F, sobre cantidades y
precios positivos, sigue sin prueba: es una precondición que no se valida.)

Igual que test_bordes.py, prueba cada versión POR SEPARADO y la omite mientras lance
NotImplementedError, de modo que las tres versiones deben cumplir las mismas decisiones.

Los valores esperados están calculados A MANO con las reglas de las secciones 3, 4 y 8;
el cálculo va en el comentario de cada caso. No salen de ejecutar ninguna versión. Si una
versión discrepa, revisen primero el cálculo del comentario contra la especificación.

    cd fase2 && pytest tests/test_decisiones.py -v
"""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from src.comun.modelos import Cliente, Compra, Contexto, Producto
from src.funcional import carrito as funcional
from src.imperativo import carrito as imperativo
from src.oo import carrito as oo

VERSIONES = {
    "imperativa": imperativo.armar_carrito,
    "orientada a objetos": oo.armar_carrito,
    "funcional": funcional.armar_carrito,
}

FECHA = date(2026, 9, 15)
HACE_60_DIAS = FECHA - timedelta(days=60)
PRESUPUESTO_AMPLIO = 99999


# --- Decisión G: la condición decide, no el monto ------------------------------------
# "Una promoción se aplica cuando se cumple su condición, aunque su descuento resulte 0:
# el nombre se agrega a promociones igual."
#
# G1 y G2: recurrentes, comprados hace 60 días (>= 30: vencidos), precio 5, stock 10,
# cada uno en su categoría. Puntaje de cada uno: vencido 40 + afín 15 = 55; stock 10 no
# es stock bajo. Cantidad: min(1, 10) = 1. Subtotal 5 + 5 = 10.
# Pack: hay 2 líneas de reposición, la condición se cumple. Descuento 10 * 5 // 100 = 0.
# Sin evento. Neto 10 < 25000: sin envío gratis.
# Resultado: descuento 0, total 10, y "pack-reposicion" presente.
CONTEXTO_G = Contexto(
    FECHA,
    Cliente(
        "c-g", "Cliente de la decisión G", PRESUPUESTO_AMPLIO,
        (Compra("G1", HACE_60_DIAS, 1), Compra("G2", HACE_60_DIAS, 1)),
    ),
    (
        Producto("G1", "producto G1", "a", 5, 10, ("recurrente",)),
        Producto("G2", "producto G2", "b", 5, 10, ("recurrente",)),
    ),
)
ESPERADO_G = (
    True,
    (
        ("G1", 1, 5, "reposición: última compra hace 60 días · afín a tu historial: a"),
        ("G2", 1, 5, "reposición: última compra hace 60 días · afín a tu historial: b"),
    ),
    10, 0, 10, ("pack-reposicion",),
)


# --- Decisión H: el evento se compara literalmente con las etiquetas ------------------
# "Si ctx.evento coincide con una etiqueta de otro uso (por ejemplo "recurrente"), esos
# productos cuentan como de evento."
#
# Evento "recurrente". Historial: solo V, hace 60 días. Cada producto en su categoría.
# V  (2000, recurrente, comprado hace 60 días): vencido 40 + de evento 25 + afín 15 = 80.
# R1 (1000, recurrente, nunca comprado): no es vencido ni próximo porque no tiene última
#    compra; es de evento solo porque el evento coincide con su etiqueta: 25. Su
#    categoría no está en el historial.
# N1 (1000, sin etiquetas, nunca comprado): base 0, queda fuera.
# Orden: V (80), R1 (25). Cantidades: V min(1, 10) = 1; R1 no es de reposición, 1.
# Subtotal 2000 + 1000 = 3000.
# Pack: una sola línea de reposición (V), no se cumple.
# Evento: V y R1 son de evento -> 3000 * 10 // 100 = 300.
# Neto 2700 < 25000: sin envío gratis. Total 2700.
# Sin la decisión H, R1 no entraría y V no tendría "evento: recurrente" en su motivo.
CONTEXTO_H = Contexto(
    FECHA,
    Cliente(
        "c-h", "Cliente de la decisión H", PRESUPUESTO_AMPLIO,
        (Compra("V", HACE_60_DIAS, 1),),
    ),
    (
        Producto("R1", "producto R1", "a", 1000, 10, ("recurrente",)),
        Producto("N1", "producto N1", "b", 1000, 10, ()),
        Producto("V", "producto V", "c", 2000, 10, ("recurrente",)),
    ),
    evento="recurrente",
)
ESPERADO_H = (
    True,
    (
        ("R1", 1, 1000, "evento: recurrente"),
        ("V", 1, 2000,
         "reposición: última compra hace 60 días · evento: recurrente · afín a tu historial: c"),
    ),
    3000, 300, 2700, ("descuento-evento",),
)


def _ejecutar(nombre: str, ctx: Contexto):
    """Corre una versión, u omite la prueba si todavía no está implementada."""
    try:
        return VERSIONES[nombre](ctx)
    except NotImplementedError as exc:
        pytest.skip(f"version aun no implementada: {exc}")


@pytest.mark.parametrize("nombre", list(VERSIONES))
def test_decision_g_promocion_con_descuento_cero(nombre):
    """La promoción cuya condición se cumple queda registrada aunque descuente 0."""
    resultado = _ejecutar(nombre, CONTEXTO_G)
    assert resultado.clave() == ESPERADO_G


@pytest.mark.parametrize("nombre", list(VERSIONES))
def test_decision_h_evento_igual_a_etiqueta_de_otro_uso(nombre):
    """Un evento que coincide con la etiqueta "recurrente" hace de evento a esos productos."""
    resultado = _ejecutar(nombre, CONTEXTO_H)
    assert resultado.clave() == ESPERADO_H


# ======================================================================================
# Decisiones I, J y K (sección 8). Surgieron en el diseño de la versión funcional y solo
# se habían comprobado en la terminal. Igual que arriba: cada versión POR SEPARADO, con
# los valores esperados calculados A MANO (el cálculo va en el comentario de cada caso).
# ======================================================================================

# El caso K reutiliza el catálogo y el cliente del caso 1 de datos_prueba.py, pero
# construye su propio Contexto. La importación va aquí para no tocar el encabezado.
from src.comun.datos_prueba import CATALOGO, CLIENTE_RECURRENTE  # noqa: E402

# clave() de un resultado no disparado.
NO_DISPARA = (False, (), 0, 0, 0, ())


# --- Decisión I: los topes se comparan con >=; con 0 no entra ninguna línea -----------
# "Los topes max_items y max_por_categoria son enteros mayores o iguales que 0. La
# comparación es 'ya hay al menos ese número de líneas' (>=): con 0 no entra ninguna."
#
# Un solo producto: I1, recurrente, comprado hace 60 días (>= 30: vencido), precio 1000,
# stock 10. El carrito SE DISPARA por estado (I1 está disponible y vencido), y I1 es
# candidato con 40 + 15 = 55. Con los topes por defecto entraría I1 x1.
# - max_items = 0: antes de mirar a I1 ya hay 0 líneas y 0 >= 0, el recorrido termina.
# - max_por_categoria = 0: la categoría "a" tiene 0 líneas y 0 >= 0, I1 se salta.
# En ambos no queda ninguna línea: NO_DISPARADO (paso 4.3).
# No se prueban topes negativos: están fuera de la precondición.
CATALOGO_I = (Producto("I1", "producto I1", "a", 1000, 10, ("recurrente",)),)
CLIENTE_I = Cliente(
    "c-i", "Cliente de la decisión I", PRESUPUESTO_AMPLIO,
    (Compra("I1", HACE_60_DIAS, 1),),
)
CONTEXTOS_I = (
    ("max_items en 0", Contexto(FECHA, CLIENTE_I, CATALOGO_I, max_items=0)),
    ("max_por_categoria en 0", Contexto(FECHA, CLIENTE_I, CATALOGO_I, max_por_categoria=0)),
)


# --- Decisión J: el disparo y la selección son independientes -------------------------
# "El carrito puede no contener el producto que lo disparó. Solo es NO_DISPARADO si no
# queda ninguna línea."
#
# V (recurrente, categoría "a", 50000, comprado hace 60 días): vencido 40 + afín 15 = 55.
#   Es el que dispara el carrito. Cantidad min(1, 10) = 1.
# M (sin etiquetas, categoría "a", 3490, nunca comprado): su categoría está en el
#   historial por la compra de V: afín 15. Cantidad 1.
# Orden: V (55), M (15).
# - Presupuesto 5000: V da 0 + 50000 > 5000, se salta. M da 0 + 3490 <= 5000, entra.
#   Una línea, M x1, motivo "afín a tu historial: a". Subtotal 3490.
#   Pack: M no es de reposición, 0 líneas de reposición, no se cumple. Sin evento.
#   Neto 3490 < 25000: sin envío gratis. Descuento 0, total 3490.
#   El carrito sale SIN el producto que lo disparó.
# - Presupuesto 1000: V no cabe (50000 > 1000) y M tampoco (3490 > 1000). El carrito se
#   dispara, pero no queda ninguna línea: NO_DISPARADO.
CATALOGO_J = (
    Producto("V", "producto V", "a", 50000, 10, ("recurrente",)),
    Producto("M", "producto M", "a", 3490, 10, ()),
)
HISTORIAL_J = (Compra("V", HACE_60_DIAS, 1),)
CASOS_J = (
    (
        "presupuesto 5000: entra solo el afin",
        Contexto(FECHA, Cliente("c-j", "Cliente de la decisión J", 5000, HISTORIAL_J), CATALOGO_J),
        (True, (("M", 1, 3490, "afín a tu historial: a"),), 3490, 0, 3490, ()),
    ),
    (
        "presupuesto 1000: dispara pero no entra nada",
        Contexto(FECHA, Cliente("c-j", "Cliente de la decisión J", 1000, HISTORIAL_J), CATALOGO_J),
        NO_DISPARA,
    ),
)


# --- Decisión K: recorrer todos los candidatos da lo mismo que cortar -----------------
# "El paso 4 puede implementarse recorriendo todos los candidatos aunque el carrito ya
# esté lleno: es una decisión de implementación que no altera el resultado."
#
# Catálogo y cliente del caso 1 de datos_prueba.py: 10-dic-2026, evento "navidad",
# presupuesto 45000, 2 líneas por categoría. Candidatos ya ordenados (puntaje
# descendente, precio ascendente, SKU ascendente):
#   FIL-001 55 (vencido 40 + afín 15; 12-jul a 10-dic = 151 días), 2490, cantidad
#           min(2, 50) = 2
#   CAF-001 55 (vencido 40 + afín 15; última compra 20-ago = 112 días), 12990, cantidad 1
#   CHO-001 25 (de evento), 2790, cantidad 1
#   PAN-001 25 (de evento), 7990, cantidad 1
#   MER-001, CAF-002, TE-001 15 (afín a despensa)
# Lo que se fija aquí: con el tope en 2 o en 3 entran exactamente los primeros 2 o 3, y
# ningún candidato posterior entra ni cambia el resultado después de llegar al tope.
#
# - max_items = 2: FIL-001 (subtotal 2 * 2490 = 4980) y CAF-001 (4980 + 12990 = 17970).
#   Con 2 líneas, CHO-001 y todos los siguientes quedan fuera.
#   Pack: FIL-001 y CAF-001 son de reposición -> 17970 * 5 // 100 = 89850 // 100 = 898.
#   Evento: ninguna línea de evento, no se cumple.
#   Neto 17970 - 898 = 17072 < 25000: sin envío gratis.
#   Descuento 898, total 17072.
# - max_items = 3: entra además CHO-001 (dulces tiene 0 líneas; 17970 + 2790 = 20760).
#   Con 3 líneas, PAN-001 y todos los siguientes quedan fuera.
#   Pack: 898, igual que arriba (el grupo de reposición no cambia).
#   Evento: solo CHO-001 -> 2790 * 10 // 100 = 279. Acumulado 898 + 279 = 1177.
#   Neto 20760 - 1177 = 19583 < 25000: sin envío gratis.
#   Descuento 1177, total 19583.
FECHA_K = date(2026, 12, 10)
LINEA_FIL_K = ("FIL-001", 2, 2490,
               "reposición: última compra hace 151 días · afín a tu historial: despensa")
LINEA_CAF_K = ("CAF-001", 1, 12990,
               "reposición: última compra hace 112 días · afín a tu historial: despensa")
LINEA_CHO_K = ("CHO-001", 1, 2790, "evento: navidad")
CASOS_K = (
    (
        "max_items en 2",
        Contexto(FECHA_K, CLIENTE_RECURRENTE, CATALOGO, evento="navidad", max_items=2),
        (True, (LINEA_CAF_K, LINEA_FIL_K), 17970, 898, 17072, ("pack-reposicion",)),
    ),
    (
        "max_items en 3",
        Contexto(FECHA_K, CLIENTE_RECURRENTE, CATALOGO, evento="navidad", max_items=3),
        (True, (LINEA_CAF_K, LINEA_CHO_K, LINEA_FIL_K), 20760, 1177, 19583,
         ("descuento-evento", "pack-reposicion")),
    ),
)


@pytest.mark.parametrize("nombre", list(VERSIONES))
@pytest.mark.parametrize("caso", CONTEXTOS_I, ids=[n for n, _ in CONTEXTOS_I])
def test_decision_i_tope_en_cero_no_deja_entrar_lineas(nombre, caso):
    """Con un tope en 0 el carrito se dispara, pero no entra ninguna línea."""
    _, ctx = caso
    resultado = _ejecutar(nombre, ctx)
    assert resultado.clave() == NO_DISPARA


@pytest.mark.parametrize("nombre", list(VERSIONES))
@pytest.mark.parametrize("caso", CASOS_J, ids=[n for n, _, _ in CASOS_J])
def test_decision_j_disparo_y_seleccion_independientes(nombre, caso):
    """El carrito puede salir sin el producto que lo disparó, o no salir si nada cabe."""
    _, ctx, esperado = caso
    resultado = _ejecutar(nombre, ctx)
    assert resultado.clave() == esperado


@pytest.mark.parametrize("nombre", list(VERSIONES))
@pytest.mark.parametrize("caso", CASOS_K, ids=[n for n, _, _ in CASOS_K])
def test_decision_k_tope_de_items_equivale_a_cortar(nombre, caso):
    """Tras llegar al tope de ítems, ningún candidato posterior altera el carrito."""
    _, ctx, esperado = caso
    resultado = _ejecutar(nombre, ctx)
    assert resultado.clave() == esperado
