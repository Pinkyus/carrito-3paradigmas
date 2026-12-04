"""Pruebas propias de la versión FUNCIONAL: extensibilidad, limitaciones y pureza.

Guardan lo que se comprobó en la terminal durante el diseño y el ensayo de defensa
(prompts P-FUN-05 y P-FUN-08), para que no exista solo en el chat. A diferencia de
test_bordes.py y test_decisiones.py, NO se parametrizan sobre las tres versiones:
prueban piezas internas de src/funcional/carrito.py (tablas, reductores, fábricas) que
las otras versiones no tienen.

Hay tres tipos de prueba:
  - Las que fijan una PROPIEDAD del diseño (extensibilidad, orden de promociones,
    pureza, decisión K).
  - Las que fijan una LIMITACIÓN documentada en el encabezado de carrito.py. No dicen
    que el comportamiento sea deseable: dicen que es el actual. Si alguien corrige la
    limitación, la prueba fallará y habrá que actualizarla a propósito.
  - Las que documentan qué pasa hoy con datos que violan una PRECONDICIÓN (sección
    8, decisiones B y F). No afirman que esté bien ni mal.

Los valores esperados están calculados A MANO; el cálculo va en el comentario de cada
prueba. Los números de línea citados son los de src/funcional/carrito.py en su versión
de 858 líneas.

    cd fase2 && pytest tests/test_extensibilidad_funcional.py -v
"""

from __future__ import annotations

import copy
from dataclasses import FrozenInstanceError, replace
from datetime import date, timedelta

import pytest

from src.comun.datos_prueba import CASOS
from src.comun.modelos import NO_DISPARADO, Cliente, Compra, Contexto, Producto
from src.funcional import carrito as f

FECHA = date(2026, 9, 15)
HACE_60_DIAS = FECHA - timedelta(days=60)
PRESUPUESTO_AMPLIO = 99999

# Caso 1 de datos_prueba.py: evento navidad con historial (10-dic-2026).
CTX_NAVIDAD = CASOS[1][1]

# Líneas del caso 1 tal como las fija la sección 6 de la especificación.
LINEA_FIL = ("FIL-001", 2, 2490,
             "reposición: última compra hace 151 días · afín a tu historial: despensa")
LINEA_CAF = ("CAF-001", 1, 12990,
             "reposición: última compra hace 112 días · afín a tu historial: despensa")
LINEA_CHO = ("CHO-001", 1, 2790, "evento: navidad")
LINEA_PAN = ("PAN-001", 1, 7990, "evento: navidad")


# --------------------------------------------------------------------------------------
# Auxiliares
# --------------------------------------------------------------------------------------

def precio_hasta_3000(s: f.Senales) -> bool:
    """Criterio base nuevo, definido solo en las pruebas: precio de hasta 3000."""
    return s.producto.precio <= 3000


# La tabla nueva: la de la versión más UNA fila. No se modifica la del módulo; se
# construye otra tupla por concatenación.
REGLAS_CON_PRECIO = f.REGLAS_BASE + ((precio_hasta_3000, 5),)

# La promoción nueva, escrita a mano porque ninguna de las dos fábricas la cubre
# (limitación 3): monto fijo de 500 cuando hay al menos 3 líneas.
PROMO_TRES_LINEAS = f.Promocion(
    nombre="tres-lineas",
    condicion=lambda sel, acumulado: len(sel.elegidos) >= 3,
    monto=lambda sel, acumulado: 500,
)
PROMOCIONES_CON_TRES = f.PROMOCIONES + (PROMO_TRES_LINEAS,)


def armar_con_tablas(ctx: Contexto, reglas=f.REGLAS_BASE, promociones=f.PROMOCIONES):
    """Recompone armar_carrito con tablas elegidas por la prueba.

    Es necesario porque armar_carrito no recibe tablas y `puntuar` llama a
    `puntaje_final` sin ellas (limitación 1). Repite la composición de
    armar_carrito (carrito.py:837-858) usando solo funciones del módulo que sí
    aceptan tablas: `puntaje_final` y `aplicar_promociones`. La única pieza escrita
    aquí es la construcción de los candidatos, que reemplaza a `puntuar`.
    """
    senales = f.calcular_senales(ctx)
    if not f.se_dispara(senales):
        return NO_DISPARADO
    puntuados = tuple((s, f.puntaje_final(s, reglas)) for s in f.disponibles(senales))
    candidatos = f.ordenar(tuple(
        f.Candidato(senales=s, puntaje=p, cantidad=f.cantidad_sugerida(s))
        for s, p in puntuados if p > 0
    ))
    seleccion = f.seleccionar(candidatos, f.reductor_seleccion(
        ctx.max_items, ctx.max_por_categoria, ctx.cliente.presupuesto))
    return f.construir_resultado(
        seleccion, f.aplicar_promociones(seleccion, promociones), ctx.evento)


def senales_de(ctx: Contexto, sku: str) -> f.Senales:
    """Las señales de un SKU concreto del catálogo del contexto."""
    return next(s for s in f.calcular_senales(ctx) if s.producto.sku == sku)


# --------------------------------------------------------------------------------------
# a) Un criterio base nuevo es una fila nueva de REGLAS_BASE
# --------------------------------------------------------------------------------------
# Caso 1 (10-dic, evento navidad, historial con categoría despensa).
# Con la regla nueva "precio hasta 3000 suma 5":
#   CHO-001 (2790, navidad, dulces, stock 60, nunca comprado):
#           de evento 25 + precio <= 3000 5 = 30. Stock 60 no es bajo; no es reciente.
#   FIL-001 (2490, vencido hace 151 días, despensa, stock 50):
#           vencido 40 + afín 15 + precio 5 = 60.
#   MER-001 (3490): 3490 > 3000, sigue en afín 15.
#   PAN-001 (7990): sigue en de evento 25.
# Sin la regla (tabla del módulo): CHO-001 25, FIL-001 55, MER-001 15, PAN-001 25.

@pytest.mark.parametrize("sku, con_regla, sin_regla", [
    ("CHO-001", 30, 25),
    ("FIL-001", 60, 55),
    ("MER-001", 15, 15),
    ("PAN-001", 25, 25),
])
def test_criterio_base_nuevo_es_una_fila(sku, con_regla, sin_regla):
    s = senales_de(CTX_NAVIDAD, sku)
    assert f.puntaje_final(s, REGLAS_CON_PRECIO) == con_regla
    # Lo que sigue comprueba que no se editó nada del módulo: la tabla original tiene
    # sus cuatro filas, sigue siendo el valor por defecto de puntaje_final, y sin
    # pasarle la tabla nueva el puntaje es el de siempre.
    assert len(f.REGLAS_BASE) == 4
    assert f.puntaje_final.__defaults__[0] is f.REGLAS_BASE
    assert f.puntaje_final(s) == sin_regla


# Con la regla nueva, el caso 1 completo no cambia de carrito: FIL-001 (60) y CAF-001
# (55) siguen primeros, CHO-001 (30) pasa delante de PAN-001 (25) pero los dos entran,
# y MER-001, CAF-002 y TE-001 se saltan igual por despensa llena. Mismos 28750,
# 5966 y 22784 que la sección 6.
def test_criterio_base_nuevo_en_el_caso_1():
    resultado = armar_con_tablas(CTX_NAVIDAD, reglas=REGLAS_CON_PRECIO)
    assert resultado.clave() == (
        True, (LINEA_CAF, LINEA_CHO, LINEA_FIL, LINEA_PAN), 28750, 5966, 22784,
        ("descuento-evento", "envio-gratis", "pack-reposicion"),
    )


# --------------------------------------------------------------------------------------
# b) Una promoción nueva es una fila nueva de PROMOCIONES
# --------------------------------------------------------------------------------------
# Caso 1: 4 líneas, subtotal 28750.
#   pack 898 (acumulado 898), evento 1078 (1976), envío: 28750 - 1976 = 26774 >= 25000,
#   3990 (5966). tres-lineas: 4 >= 3, 500 (6466). Total 28750 - 6466 = 22284.
# Sin la fila nueva el total es 22784 (sección 6): la promoción baja 500.

def test_promocion_nueva_es_una_fila():
    resultado = armar_con_tablas(CTX_NAVIDAD, promociones=PROMOCIONES_CON_TRES)
    assert resultado.total == 22284
    assert resultado.descuento == 6466
    assert resultado.promociones == (
        "pack-reposicion", "descuento-evento", "envio-gratis", "tres-lineas")
    # La tabla del módulo no cambió.
    assert len(f.PROMOCIONES) == 3
    assert f.armar_carrito(CTX_NAVIDAD).total == 22784


# --------------------------------------------------------------------------------------
# c) El orden de las promociones es parte de la regla
# --------------------------------------------------------------------------------------
# Un solo producto E: evento "x", precio 27776, stock 10, sin historial.
# Puntaje 25 (de evento). Subtotal 27776.
# Orden correcto (pack, evento, envío):
#   pack: 0 líneas de reposición, no se cumple.
#   evento: 27776 * 10 // 100 = 2777. Acumulado 2777.
#   envío: 27776 - 2777 = 24999 < 25000, no se cumple.
#   Descuento 2777, total 24999.
# Orden invertido (envío, pack, evento):
#   envío: 27776 - 0 = 27776 >= 25000, se cumple: 3990. Acumulado 3990.
#   pack: no se cumple.
#   evento: 2777. Acumulado 6767.
#   Descuento 6767, total 27776 - 6767 = 21009.
CTX_UMBRAL = Contexto(
    FECHA,
    Cliente("c-umbral", "Cliente del umbral", PRESUPUESTO_AMPLIO, ()),
    (Producto("E", "producto E", "a", 27776, 10, ("x",)),),
    evento="x",
)
ENVIO_PRIMERO = (f.PROMOCIONES[2], f.PROMOCIONES[0], f.PROMOCIONES[1])


def test_orden_de_promociones_cambia_el_resultado():
    correcto = armar_con_tablas(CTX_UMBRAL)
    invertido = armar_con_tablas(CTX_UMBRAL, promociones=ENVIO_PRIMERO)
    assert (correcto.descuento, correcto.total, correcto.promociones) == (
        2777, 24999, ("descuento-evento",))
    assert (invertido.descuento, invertido.total, invertido.promociones) == (
        6767, 21009, ("envio-gratis", "descuento-evento"))


# --------------------------------------------------------------------------------------
# d) Limitaciones documentadas (fijan el comportamiento ACTUAL, no el deseable)
# --------------------------------------------------------------------------------------

# Limitación 2: un criterio base nuevo sin su fila en FRAGMENTOS.
# V: recurrente, categoría "a", 1000, comprado hace 60 días -> vencido 40 + afín 15
#    + precio <= 3000 5 = 60. Dispara el carrito.
# B: sin etiquetas, categoría "b", 2000, nunca comprado -> sin la regla nueva su base
#    es 0 y queda fuera; con ella, 5. Entra SOLO por el criterio nuevo.
# Subtotal 1000 + 2000 = 3000. Pack: solo V es de reposición, no se cumple. Sin
# evento. Total 3000. El motivo de B es "": ningún fragmento de FRAGMENTOS aplica.
# Esto rompe el invariante "toda línea tiene motivo".
def test_limitacion_criterio_sin_fragmento_deja_motivo_vacio():
    ctx = Contexto(
        FECHA,
        Cliente("c-frag", "Cliente sin fragmento", PRESUPUESTO_AMPLIO,
                (Compra("V", HACE_60_DIAS, 1),)),
        (Producto("V", "producto V", "a", 1000, 10, ("recurrente",)),
         Producto("B", "producto B", "b", 2000, 10, ())),
    )
    resultado = armar_con_tablas(ctx, reglas=REGLAS_CON_PRECIO)
    assert resultado.clave() == (
        True,
        (("B", 1, 2000, ""),
         ("V", 1, 1000, "reposición: última compra hace 60 días · afín a tu historial: a")),
        3000, 0, 3000, (),
    )


# Limitación 1: los valores por defecto quedan fijados al definir las funciones.
# Reasignar los nombres del módulo no cambia lo que hace armar_carrito: el caso 1
# sigue dando 22784 y las tres promociones de siempre. monkeypatch restaura los
# nombres al terminar la prueba.
def test_limitacion_reasignar_tablas_no_cambia_armar_carrito(monkeypatch):
    monkeypatch.setattr(f, "REGLAS_BASE", REGLAS_CON_PRECIO)
    monkeypatch.setattr(f, "PROMOCIONES", PROMOCIONES_CON_TRES)
    resultado = f.armar_carrito(CTX_NAVIDAD)
    assert resultado.total == 22784
    assert resultado.promociones == ("pack-reposicion", "descuento-evento", "envio-gratis")


# Limitación 4: frozen=True no congela el contenido de los campos. Se construye una
# Promocion propia con la fábrica para no tocar las de PROMOCIONES.
def test_limitacion_promocion_admite_atributos_en_sus_funciones():
    promo = f.promo_monto_fijo("prueba", 100, 10)
    with pytest.raises(FrozenInstanceError):
        promo.nombre = "otro"                 # el campo sí está congelado
    promo.condicion.atributo_nuevo = 1        # el objeto función no
    assert promo.condicion.atributo_nuevo == 1


# --------------------------------------------------------------------------------------
# e) Pureza observable
# --------------------------------------------------------------------------------------

@pytest.mark.parametrize("caso", CASOS, ids=[n for n, _ in CASOS])
def test_pureza_mismo_resultado_y_contexto_intacto(caso):
    _, ctx = caso
    antes = copy.deepcopy(ctx)
    assert f.armar_carrito(ctx) == f.armar_carrito(ctx)
    assert ctx == antes


def test_resultado_no_se_puede_mutar():
    r = f.armar_carrito(CTX_NAVIDAD)
    with pytest.raises(AttributeError):
        r.lineas.append(r.lineas[0])          # una tupla no tiene append
    with pytest.raises(TypeError):
        r.lineas[0] = r.lineas[1]             # una tupla no admite asignación por índice
    with pytest.raises(AttributeError):
        r.promociones.append("otra")
    with pytest.raises(FrozenInstanceError):
        r.total = 0
    with pytest.raises(FrozenInstanceError):
        r.lineas[0].cantidad = 99


# --------------------------------------------------------------------------------------
# f) Decisión K: recorrer todo equivale a un corte anticipado
# --------------------------------------------------------------------------------------
# Caso 1 con max_items 2. Candidatos ordenados: FIL-001, CAF-001, CHO-001, PAN-001,
# MER-001, CAF-002, TE-001. FIL-001 y CAF-001 entran (despensa 2, subtotal 17970) y el
# carrito queda lleno tras el segundo. Un corte anticipado procesaría solo esos dos.
# Después, cada candidato restante cae en la comparación de carrito.py:632 y `paso`
# devuelve el MISMO objeto de estado.
#
# Caso 6 (max_items 1): FIL-001 entra (4980) y el carrito queda lleno tras el primero.

@pytest.mark.parametrize("ctx, lleno_tras, skus, subtotal", [
    (replace(CTX_NAVIDAD, max_items=2), 2, ("FIL-001", "CAF-001"), 17970),
    (CASOS[6][1], 1, ("FIL-001",), 4980),
])
def test_decision_k_equivale_a_cortar(ctx, lleno_tras, skus, subtotal):
    candidatos = f.ordenar(f.puntuar(f.disponibles(f.calcular_senales(ctx))))
    paso = f.reductor_seleccion(ctx.max_items, ctx.max_por_categoria, ctx.cliente.presupuesto)

    completo = f.seleccionar(candidatos, paso)
    cortado = f.seleccionar(candidatos[:lleno_tras], paso)
    assert completo == cortado
    assert tuple(c.senales.producto.sku for c in completo.elegidos) == skus
    assert completo.subtotal == subtotal

    # Una vez lleno, cada candidato restante devuelve el mismo objeto.
    assert all(paso(cortado, c) is cortado for c in candidatos[lleno_tras:])
    # Y el estado inicial compartido sigue vacío.
    assert f.ESTADO_INICIAL == f.EstadoSeleccion(elegidos=(), subtotal=0, por_categoria=())


# --------------------------------------------------------------------------------------
# g) Precondiciones de datos
# --------------------------------------------------------------------------------------
# Las decisiones B y F de la especificación las declaran precondiciones: SKU únicos,
# precios y cantidades de compra positivos. Debe garantizarlas la integración con la
# tienda (comun/tienda_api.py), no esta versión, que no las valida. Las pruebas de
# abajo NO dicen que el comportamiento sea correcto ni incorrecto: dejan escrito qué
# ocurre hoy, para que un cambio sea visible.

CTX_REPOSICION = CASOS[0][1]   # 15-sep, cliente recurrente, sin evento, presupuesto 45000


def con_producto(ctx: Contexto, sku: str, **cambios) -> Contexto:
    """El mismo contexto con un producto del catálogo modificado."""
    return replace(ctx, catalogo=tuple(
        replace(p, **cambios) if p.sku == sku else p for p in ctx.catalogo))


# stock=None: `p.stock > 0` (carrito.py:415) se evalúa para TODOS los productos del
# catálogo al construir las señales, así que basta un producto sin relación con el
# cliente (TAZ-001) para que falle el carrito completo.
def test_precondicion_stock_none_lanza_type_error():
    with pytest.raises(TypeError):
        f.armar_carrito(con_producto(CTX_REPOSICION, "TAZ-001", stock=None))


# SKU repetido (viola la decisión B). FIL-001 aparece dos veces en el catálogo.
# Las dos copias puntúan 55 y empatan en todo: van primeras. Las dos entran ×2
# (despensa queda en 2), así que CAF-001 y el resto de despensa se saltan.
# Subtotal 2 * 4980 = 9960. Pack: 2 líneas de reposición -> 9960 * 5 // 100 = 498.
# Total 9462. HOY: el resultado tiene un SKU repetido, que viola el invariante de la
# sección 5; test_equivalencia.py lo detectaría, pero solo con estos datos.
def test_precondicion_sku_repetido_documentado():
    fil = next(p for p in CTX_REPOSICION.catalogo if p.sku == "FIL-001")
    ctx = replace(CTX_REPOSICION, catalogo=CTX_REPOSICION.catalogo + (fil,))
    linea = ("FIL-001", 2, 2490,
             "reposición: última compra hace 65 días · afín a tu historial: despensa")
    assert f.armar_carrito(ctx).clave() == (
        True, (linea, linea), 9960, 498, 9462, ("pack-reposicion",))


# Precio negativo (viola la decisión F). MER-001 a -50000, presupuesto 10000.
# Candidatos: FIL-001 55 (4980), CAF-001 35 (12990), luego los de 15 por precio:
# MER-001 (-50000), CAF-002, TE-001.
#   FIL-001 entra: 4980.
#   CAF-001: 4980 + 12990 = 17970 > 10000, se salta.
#   MER-001: 4980 - 50000 = -45020 <= 10000, entra. Despensa queda en 2.
#   CAF-002 y TE-001: despensa llena, se saltan.
# Pack: solo FIL-001 es de reposición, no se cumple. Total -45020.
# HOY: el total es NEGATIVO y cumple igual "total <= presupuesto".
def test_precondicion_precio_negativo_documentado():
    ctx = replace(con_producto(CTX_REPOSICION, "MER-001", precio=-50000),
                  cliente=replace(CTX_REPOSICION.cliente, presupuesto=10000))
    assert f.armar_carrito(ctx).clave() == (
        True,
        (("FIL-001", 2, 2490,
          "reposición: última compra hace 65 días · afín a tu historial: despensa"),
         ("MER-001", 1, -50000, "afín a tu historial: despensa")),
        -45020, 0, -45020, (),
    )


# Cantidad de compra 0 (viola la decisión F). La compra de FIL-001 tiene cantidad 0.
# FIL-001 sigue vencido (65 días): 55, cantidad min(0, 50) = 0, importe 0. El reductor
# llama a `importe` dos veces para ese candidato: en la comprobación del presupuesto
# (carrito.py:643) y al sumar el subtotal del estado nuevo (carrito.py:652); las dos
# dan 0.
# CAF-001 próximo (26 días): 35, cantidad 1, 12990.
# Subtotal 0 + 12990 = 12990. Pack: 2 líneas de reposición -> 12990 * 5 // 100 = 649.
# Total 12341. HOY: el carrito lleva una línea con cantidad 0, y esa línea cuenta para
# el pack aunque no aporte nada al subtotal.
def test_precondicion_cantidad_cero_documentada():
    historial = tuple(replace(c, cantidad=0) if c.sku == "FIL-001" else c
                      for c in CTX_REPOSICION.cliente.historial)
    ctx = replace(CTX_REPOSICION, cliente=replace(CTX_REPOSICION.cliente, historial=historial))
    assert f.armar_carrito(ctx).clave() == (
        True,
        (("CAF-001", 1, 12990,
          "reposición próxima: última compra hace 26 días · afín a tu historial: despensa"),
         ("FIL-001", 0, 2490,
          "reposición: última compra hace 65 días · afín a tu historial: despensa")),
        12990, 649, 12341, ("pack-reposicion",),
    )
