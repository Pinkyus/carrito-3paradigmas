"""Pruebas propias de la versión ORIENTADA A OBJETOS.

Los otros archivos de pruebas llaman solo a `armar_carrito`, que es lo que comparten los
tres paradigmas. Este archivo prueba lo que es exclusivo de esta versión: que se pueden
agregar reglas escribiendo una clase y sin editar las existentes, que el orden de las
promociones es parte de la regla, qué hace realmente el atributo `corta`, y los errores
que el carrito lanza cuando se lo usa mal o cuando los datos violan una precondición.

Importa las clases de `src.oo.carrito` y, del contrato compartido, los tipos de
`src.comun.modelos` y los casos de `src.comun.datos_prueba`. No importa ni ejecuta las
otras dos versiones.

Los valores esperados están calculados A MANO; el cálculo va en el comentario de cada
prueba.

    cd fase2 && pytest tests/test_extensibilidad_oo.py -v
"""

from __future__ import annotations

import inspect
from dataclasses import replace
from datetime import date

import pytest

from src.comun.datos_prueba import CASOS, CATALOGO
from src.comun.modelos import Cliente, Contexto, Producto
from src.oo import carrito as oo
from src.oo.carrito import (
    CRITERIOS_BASE,
    DISPARADORES,
    MODIFICADORES,
    PROMOCIONES,
    RESTRICCIONES,
    ArmadorDeCarrito,
    Candidato,
    CarritoEnConstruccion,
    Criterio,
    DescuentoEvento,
    EnvioGratis,
    PackReposicion,
    Promocion,
    TopeDeItems,
    TopeDePresupuesto,
    TopePorCategoria,
    armar_carrito,
)

FECHA = date(2026, 9, 15)
CASOS_ID = [nombre for nombre, _ in CASOS]
CTX_CASO_0 = CASOS[0][1]      # reposición cliente recurrente: 2 líneas, total 17072
CTX_CASO_1 = CASOS[1][1]      # evento navidad con historial: 4 líneas, total 22784


def _clases_del_modulo() -> list[type]:
    return [c for _, c in inspect.getmembers(oo, inspect.isclass) if c.__module__ == oo.__name__]


# Foto de las 22 clases y de las cinco tuplas por defecto, tomada al importar este
# archivo, antes de que ninguna prueba defina una regla nueva. Sirve para comprobar que
# extender el componente no editó nada de lo que ya existía.
FOTO_CLASES = {c: dict(vars(c)) for c in _clases_del_modulo()}
FOTO_TUPLAS = (DISPARADORES, CRITERIOS_BASE, MODIFICADORES, RESTRICCIONES, PROMOCIONES)


def _nada_existente_fue_editado() -> bool:
    """Las 22 clases conservan los mismos atributos y métodos, y las tuplas por defecto
    son los mismos objetos con el mismo contenido."""
    clases_iguales = all(dict(vars(c)) == foto for c, foto in FOTO_CLASES.items())
    tuplas_iguales = (
        (oo.DISPARADORES, oo.CRITERIOS_BASE, oo.MODIFICADORES, oo.RESTRICCIONES, oo.PROMOCIONES)
        == FOTO_TUPLAS
    )
    # Las 22 clases del carrito automático deben estar todas en la foto. Las clases que
    # se agreguen después al módulo (por ejemplo, las de la modalidad interactiva) no
    # hacen fallar la prueba: también están en la foto, pero solo se exige que no cambien.
    originales = {
        "Candidato", "Disparador", "DisparadorPorEstado", "DisparadorPorEvento",
        "Criterio", "CriterioVencido", "CriterioProximo", "CriterioEvento", "CriterioAfinidad",
        "ModificadorStockBajo", "ModificadorRecencia", "CarritoEnConstruccion",
        "Restriccion", "TopeDeItems", "TopePorCategoria", "TopeDePresupuesto",
        "Promocion", "PromocionPorGrupo", "PackReposicion", "DescuentoEvento", "EnvioGratis",
        "ArmadorDeCarrito",
    }
    presentes = {c.__name__ for c in FOTO_CLASES}
    return len(originales) == 22 and originales <= presentes and clases_iguales and tuplas_iguales


def _armador(criterios_base=CRITERIOS_BASE, restricciones=RESTRICCIONES,
             promociones=PROMOCIONES) -> ArmadorDeCarrito:
    """Armador con las reglas por defecto, salvo las que la prueba reemplaza."""
    return ArmadorDeCarrito(DISPARADORES, criterios_base, MODIFICADORES, restricciones, promociones)


def _candidato(ctx: Contexto, sku: str) -> Candidato:
    for candidato in Candidato.desde_contexto(ctx):
        if candidato.sku == sku:
            return candidato
    raise AssertionError(f"no hay candidato {sku}")


# --------------------------------------------------------------------------------------
# a) Un criterio nuevo es una clase nueva
# --------------------------------------------------------------------------------------

class CriterioPrecioBajo(Criterio):
    """Regla inventada para la prueba: un precio de hasta 3000 suma 5 puntos."""

    PUNTOS = 5

    def se_cumple(self, candidato):
        return candidato.precio <= 3000

    def _texto(self, candidato):
        return "precio bajo"


def test_criterio_nuevo_cambia_puntaje_y_motivo_sin_editar_clases():
    # FIL-001 en el caso 1: vencido 40 + afín 15 = 55 (precio 2490, stock 50, 151 días).
    # Con el criterio nuevo al final de los de base: 55 + 5 = 60, y su fragmento queda
    # después de "afín", porque el motivo sigue el orden de la tupla.
    ampliados = CRITERIOS_BASE + (CriterioPrecioBajo(),)

    fil = _candidato(CTX_CASO_1, "FIL-001")
    fil.puntuar(CRITERIOS_BASE, MODIFICADORES)
    assert fil.puntaje == 55
    fil.puntuar(ampliados, MODIFICADORES)
    assert fil.puntaje == 60
    assert fil.motivo == (
        "reposición: última compra hace 151 días · afín a tu historial: despensa · precio bajo"
    )

    # En el carrito completo: entran los mismos cuatro productos (FIL-001 60, CAF-001 55,
    # CHO-001 25 + 5 = 30, PAN-001 25) y los montos no cambian; cambian los motivos de
    # los dos que cuestan hasta 3000.
    resultado = _armador(criterios_base=ampliados).armar(CTX_CASO_1)
    motivos = {linea.sku: linea.motivo for linea in resultado.lineas}
    assert motivos == {
        "FIL-001": "reposición: última compra hace 151 días · afín a tu historial: despensa · precio bajo",
        "CAF-001": "reposición: última compra hace 112 días · afín a tu historial: despensa",
        "CHO-001": "evento: navidad · precio bajo",
        "PAN-001": "evento: navidad",
    }
    assert (resultado.subtotal, resultado.descuento, resultado.total) == (28750, 5966, 22784)

    # Lo existente sigue igual: el punto de entrada por defecto no conoce la regla nueva.
    por_defecto = armar_carrito(CTX_CASO_1)
    assert all("precio bajo" not in linea.motivo for linea in por_defecto.lineas)
    assert _nada_existente_fue_editado()


# --------------------------------------------------------------------------------------
# b) Una promoción nueva es una clase nueva
# --------------------------------------------------------------------------------------

class DescuentoPorVolumen(Promocion):
    """Regla inventada para la prueba: 500 fijos cuando hay al menos 3 líneas."""

    def __init__(self):
        super().__init__("descuento-volumen")

    def se_cumple(self, carrito):
        return carrito.cantidad_de_lineas() >= 3

    def descuento(self, carrito):
        return 500


def test_promocion_nueva_cambia_el_caso_1_de_22784_a_22284():
    # Caso 1, 4 líneas, subtotal 28750. Pack 898, evento 1078, volumen 500 (4 >= 3).
    # Neto antes del envío: 28750 - 898 - 1078 - 500 = 26274 >= 25000: envío 3990.
    # Descuento 898 + 1078 + 500 + 3990 = 6466. Total 28750 - 6466 = 22284.
    propias = (PackReposicion(), DescuentoEvento(), DescuentoPorVolumen(), EnvioGratis())
    armador = _armador(promociones=propias)

    assert armar_carrito(CTX_CASO_1).total == 22784

    resultado = armador.armar(CTX_CASO_1)
    assert (resultado.subtotal, resultado.descuento, resultado.total) == (28750, 6466, 22284)
    assert resultado.promociones == (
        "pack-reposicion", "descuento-evento", "descuento-volumen", "envio-gratis",
    )

    # Caso 0, 2 líneas: la condición no se cumple y el resultado es el de siempre.
    resultado_0 = armador.armar(CTX_CASO_0)
    assert resultado_0.total == 17072
    assert resultado_0.promociones == ("pack-reposicion",)

    assert _nada_existente_fue_editado()


# --------------------------------------------------------------------------------------
# c) El orden de las promociones es parte de la regla
# --------------------------------------------------------------------------------------

ENVIO_PRIMERO = (EnvioGratis(), PackReposicion(), DescuentoEvento())


def test_orden_de_promociones_cambia_el_resultado_cerca_del_umbral():
    # Un solo producto del evento "x", precio 27776 (el borde de test_bordes.py).
    # Orden correcto: evento 27776 * 10 // 100 = 2777; neto 24999 < 25000: sin envío.
    #   Descuento 2777, total 24999.
    # Envío primero: mide el neto sin descuentos, 27776 >= 25000: envío 3990. Después
    #   evento 2777. Descuento 6767, total 21009.
    ctx = Contexto(
        FECHA,
        Cliente("c-orden", "Cliente del orden", 99999),
        (Producto("E", "producto E", "a", 27776, 10, ("x",)),),
        evento="x",
    )

    correcto = armar_carrito(ctx)
    assert (correcto.descuento, correcto.total) == (2777, 24999)
    assert correcto.promociones == ("descuento-evento",)

    alterado = _armador(promociones=ENVIO_PRIMERO).armar(ctx)
    assert (alterado.descuento, alterado.total) == (6767, 21009)
    assert alterado.promociones == ("envio-gratis", "descuento-evento")


def test_orden_de_promociones_no_cambia_el_total_del_caso_1():
    # En el caso 1 el neto supera el umbral con y sin los otros descuentos (28750 antes,
    # 26774 después), así que el envío se otorga igual: mismo total, 22784. Lo único que
    # cambia es el orden en que quedan anotadas las promociones. Este caso NO sirve para
    # demostrar que el orden importa; el de arriba sí.
    alterado = _armador(promociones=ENVIO_PRIMERO).armar(CTX_CASO_1)
    assert (alterado.descuento, alterado.total) == (5966, 22784)
    assert alterado.promociones == ("envio-gratis", "pack-reposicion", "descuento-evento")


# --------------------------------------------------------------------------------------
# d) `corta` no cambia ningún resultado: solo ahorra trabajo
# --------------------------------------------------------------------------------------

class TopeDeItemsQueSalta(TopeDeItems):
    """El mismo tope, pero saltando al candidato en vez de terminar el recorrido."""

    corta = False


class TopeDeItemsQueCuenta(TopeDeItems):
    """El tope original (corta), contando cuántas veces recibe `permite`."""

    def __init__(self):
        self.llamadas = 0

    def permite(self, carrito, candidato, cantidad, ctx):
        self.llamadas += 1
        return super().permite(carrito, candidato, cantidad, ctx)


class TopeDeItemsQueSaltaYCuenta(TopeDeItemsQueCuenta):
    corta = False


@pytest.mark.parametrize("caso", CASOS, ids=CASOS_ID)
def test_tope_de_items_que_salta_da_el_mismo_resultado(caso):
    # Con el carrito lleno, cortar y saltar son indistinguibles en el resultado: ningún
    # candidato posterior puede entrar de ninguna de las dos formas. Se comprueba en los
    # 10 casos de datos_prueba.py, cada uno con max_items de 0 a 7 y max_por_categoria
    # de 0 a 3: 10 * 8 * 4 = 320 contextos.
    _, ctx = caso
    saltando = _armador(restricciones=(TopeDeItemsQueSalta(), TopePorCategoria(), TopeDePresupuesto()))
    for max_items in range(8):
        for max_por_categoria in range(4):
            variante = replace(ctx, max_items=max_items, max_por_categoria=max_por_categoria)
            assert saltando.armar(variante).clave() == armar_carrito(variante).clave()


def test_cortar_solo_ahorra_mensajes():
    # Caso 6 (max_items = 1). Sobreviven a la puntuación 5 candidatos: FIL-001 55,
    # CAF-001 35 y MER-001, CAF-002, TE-001 con 15.
    # Cortando: FIL-001 pregunta y entra; CAF-001 pregunta, el tope rechaza y se termina:
    #   2 mensajes `permite`.
    # Saltando: los 5 candidatos preguntan: 5 mensajes. El carrito es el mismo.
    ctx = CASOS[6][1]
    corta, salta = TopeDeItemsQueCuenta(), TopeDeItemsQueSaltaYCuenta()
    con_corte = _armador(restricciones=(corta, TopePorCategoria(), TopeDePresupuesto())).armar(ctx)
    sin_corte = _armador(restricciones=(salta, TopePorCategoria(), TopeDePresupuesto())).armar(ctx)

    assert con_corte.clave() == sin_corte.clave()
    assert (corta.llamadas, salta.llamadas) == (2, 5)


# --------------------------------------------------------------------------------------
# e) Los tres ValueError del carrito
# --------------------------------------------------------------------------------------

def test_agregar_un_sku_repetido_lanza_value_error():
    carrito = CarritoEnConstruccion()
    carrito.agregar(_candidato(CTX_CASO_0, "FIL-001"), 1)
    with pytest.raises(ValueError, match="el SKU FIL-001 ya está en el carrito"):
        carrito.agregar(_candidato(CTX_CASO_0, "FIL-001"), 1)
    assert carrito.cantidad_de_lineas() == 1
    assert carrito.subtotal() == 2490


def test_agregar_despues_de_un_descuento_lanza_value_error():
    carrito = CarritoEnConstruccion()
    carrito.agregar(_candidato(CTX_CASO_0, "FIL-001"), 1)
    carrito.registrar_descuento("cualquiera", 0)      # aunque el monto sea 0 (decisión G)
    with pytest.raises(ValueError, match="no se pueden agregar líneas después de aplicar promociones"):
        carrito.agregar(_candidato(CTX_CASO_0, "CAF-001"), 1)
    assert carrito.cantidad_de_lineas() == 1


def test_descuento_negativo_lanza_value_error():
    carrito = CarritoEnConstruccion()
    carrito.agregar(_candidato(CTX_CASO_0, "FIL-001"), 1)
    with pytest.raises(ValueError, match="un descuento no puede ser negativo"):
        carrito.registrar_descuento("recargo", -1)
    assert carrito.neto() == 2490                      # el descuento rechazado no se acumuló


# --------------------------------------------------------------------------------------
# Precondiciones de los datos que esta versión NO valida
# --------------------------------------------------------------------------------------
# La especificación fija como precondición que el catálogo no tiene SKU repetidos
# (decisión B) y el modelo declara `stock: int`. Estas pruebas no dicen que ese
# comportamiento sea el deseado: documentan qué pasa hoy si la integración entrega datos
# que violan la precondición, para que el equipo lo sepa.

def test_sku_repetido_falla_cuando_las_dos_copias_llegan_a_agregar():
    # Dos productos con el SKU "D", del evento "x", en categorías distintas, sin
    # historial y con presupuesto amplio. Los dos puntúan 25 y los dos pasan las tres
    # restricciones: la segunda copia llega a `agregar` y el carrito la rechaza.
    catalogo = (
        Producto("D", "copia 1", "a", 1000, 10, ("x",)),
        Producto("D", "copia 2", "b", 1000, 10, ("x",)),
    )
    ctx = Contexto(FECHA, Cliente("c-dup", "Cliente", 99999), catalogo, evento="x")
    with pytest.raises(ValueError, match="el SKU D ya está en el carrito"):
        armar_carrito(ctx)


def test_sku_repetido_no_falla_si_una_restriccion_descarta_la_copia():
    # El caso 0 con su primer producto (CAF-001) duplicado. Orden tras puntuar: FIL-001
    # 55, CAF-001 35, CAF-001 35 (la copia), y luego los de 15. Entran FIL-001 y la
    # primera CAF-001, las dos de "despensa". Cuando llega la copia, la categoría ya
    # tiene 2 líneas: TopePorCategoria la salta y nunca llega a `agregar`.
    # El resultado es el del caso 0: 17072.
    ctx = replace(CTX_CASO_0, catalogo=CATALOGO + (CATALOGO[0],))
    resultado = armar_carrito(ctx)
    assert resultado.clave() == armar_carrito(CTX_CASO_0).clave()
    assert resultado.total == 17072


def test_sku_repetido_tampoco_falla_si_la_copia_no_puntua():
    # Si el producto repetido no tiene ninguna razón para estar en el carrito (base 0),
    # ninguna de sus copias sobrevive a la puntuación. TAZ-001 en el caso 0: menaje, sin
    # historial en esa categoría, sin evento.
    taza = CATALOGO[4]
    assert taza.sku == "TAZ-001"
    ctx = replace(CTX_CASO_0, catalogo=CATALOGO + (taza,))
    assert armar_carrito(ctx).clave() == armar_carrito(CTX_CASO_0).clave()


def test_stock_none_lanza_type_error_al_crear_los_candidatos():
    # `Candidato.desde_contexto` decide qué está disponible con `producto.stock > 0`.
    # Con stock None esa comparación no existe en Python: TypeError, antes de evaluar
    # ningún disparador. La integración debe entregar siempre un entero.
    catalogo = (Producto("N", "sin inventario controlado", "a", 1000, None, ("x",)),)
    ctx = Contexto(FECHA, Cliente("c-none", "Cliente", 99999), catalogo, evento="x")
    with pytest.raises(TypeError):
        Candidato.desde_contexto(ctx)
    with pytest.raises(TypeError):
        armar_carrito(ctx)
