"""Casos límite de docs/especificacion_disparador.md: los bordes exactos de cada regla.

Los casos de datos_prueba.py ejercitan las reglas, pero casi nunca en el valor exacto
donde una comparación cambia de resultado (30 días contra 29, stock 6 contra 7, etc.).
Ahí es donde un `>` escrito como `>=` pasa inadvertido. Este archivo fija esos bordes.

Igual que test_casos_esperados.py, prueba cada versión POR SEPARADO y la omite mientras
lance NotImplementedError, de modo que las tres versiones deben cumplir los mismos bordes.

Los valores esperados están calculados A MANO con las reglas de las secciones 3 y 4; el
cálculo va en el comentario de cada caso. No salen de ejecutar ninguna versión. Si una
versión discrepa, revisen primero el cálculo del comentario contra la especificación.

    cd fase2 && pytest tests/test_bordes.py -v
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
RECURRENTE = ("recurrente",)
PRESUPUESTO_AMPLIO = 99999

# clave() de un resultado no disparado.
NO_DISPARA = (False, (), 0, 0, 0, ())


def hace(dias: int) -> date:
    """Fecha de una compra hecha `dias` días antes de FECHA."""
    return FECHA - timedelta(days=dias)


def producto(sku: str, categoria: str, precio: int = 1000, stock: int = 10,
             etiquetas: tuple[str, ...] = ()) -> Producto:
    """Producto de prueba. Por defecto: precio 1000 y stock 10 (no es stock bajo)."""
    return Producto(sku, "producto " + sku, categoria, precio, stock, etiquetas)


def contexto(catalogo: tuple[Producto, ...], historial: tuple[Compra, ...] = (),
             presupuesto: int = PRESUPUESTO_AMPLIO, evento: str | None = None) -> Contexto:
    """Contexto de prueba con los topes por defecto (6 ítems, 2 por categoría)."""
    cliente = Cliente("c-borde", "Cliente de borde", presupuesto, historial)
    return Contexto(FECHA, cliente, catalogo, evento=evento)


# Cada borde: (nombre, contexto, clave esperada).
# La clave tiene la forma de ResultadoCarrito.clave(): (disparado, líneas ordenadas por
# SKU, subtotal, descuento, total, promociones ordenadas). Cada línea: (sku, cantidad,
# precio, motivo). Salvo que se diga otra cosa, cada producto va en su propia categoría
# para que el tope por categoría no intervenga.
BORDES = (
    # --- Ciclo de recompra: 30 días es vencido, 29 es próximo ---------------------
    # P30: vencido 40 + afín 15 = 55. P29: próximo 20 + afín 15 = 35.
    # Dispara por P30. Dos líneas de reposición: pack 2000 * 5 // 100 = 100.
    (
        "30 dias es vencido y 29 es proximo",
        contexto(
            (producto("P30", "a", etiquetas=RECURRENTE), producto("P29", "b", etiquetas=RECURRENTE)),
            (Compra("P30", hace(30), 1), Compra("P29", hace(29), 1)),
        ),
        (
            True,
            (
                ("P29", 1, 1000, "reposición próxima: última compra hace 29 días · afín a tu historial: b"),
                ("P30", 1, 1000, "reposición: última compra hace 30 días · afín a tu historial: a"),
            ),
            2000, 100, 1900, ("pack-reposicion",),
        ),
    ),
    # Con 29 días el producto es próximo, y un próximo no dispara por sí solo.
    (
        "29 dias solo: un proximo no dispara",
        contexto(
            (producto("P29", "b", etiquetas=RECURRENTE),),
            (Compra("P29", hace(29), 1),),
        ),
        NO_DISPARA,
    ),
    # --- Próximo: 24 días lo es, 23 no tiene señal --------------------------------
    # V (60 días) solo está para disparar: 40 + 15 = 55.
    # P24: próximo 20 + afín 15 = 35. P23: recurrente sin señal, solo afín = 15; no
    # penaliza porque 23 >= 14. Líneas de reposición: V y P24 -> 2000 * 5 // 100 = 100.
    (
        "24 dias es proximo y 23 no tiene senal",
        contexto(
            (
                producto("V", "v", etiquetas=RECURRENTE),
                producto("P24", "c", etiquetas=RECURRENTE),
                producto("P23", "d", etiquetas=RECURRENTE),
            ),
            (Compra("V", hace(60), 1), Compra("P24", hace(24), 1), Compra("P23", hace(23), 1)),
        ),
        (
            True,
            (
                ("P23", 1, 1000, "afín a tu historial: d"),
                ("P24", 1, 1000, "reposición próxima: última compra hace 24 días · afín a tu historial: c"),
                ("V", 1, 1000, "reposición: última compra hace 60 días · afín a tu historial: v"),
            ),
            3000, 100, 2900, ("pack-reposicion",),
        ),
    ),
    # --- Recencia: 13 días penaliza, 14 no ----------------------------------------
    # V dispara (55). R14 y R13 no son recurrentes: base afín 15.
    # R14: 14 no es menor que 14, queda en 15 y entra. R13: 15 - 20 = -5, queda fuera.
    # Una sola línea de reposición: no hay pack.
    (
        "compra hace 14 dias no penaliza y hace 13 si",
        contexto(
            (producto("V", "a", etiquetas=RECURRENTE), producto("R14", "b"), producto("R13", "c")),
            (Compra("V", hace(60), 1), Compra("R14", hace(14), 1), Compra("R13", hace(13), 1)),
        ),
        (
            True,
            (
                ("R14", 1, 1000, "afín a tu historial: b"),
                ("V", 1, 1000, "reposición: última compra hace 60 días · afín a tu historial: a"),
            ),
            2000, 0, 2000, (),
        ),
    ),
    # --- Stock bajo: 6 lo es, 7 no ------------------------------------------------
    # Sin historial; ambos son del evento "x". S6: 25 + 10 = 35. S7: 25.
    # Descuento de evento: 2000 * 10 // 100 = 200.
    (
        "stock 6 es stock bajo y stock 7 no",
        contexto(
            (producto("S6", "a", stock=6, etiquetas=("x",)), producto("S7", "b", stock=7, etiquetas=("x",))),
            evento="x",
        ),
        (
            True,
            (
                ("S6", 1, 1000, "evento: x · últimas unidades: quedan 6"),
                ("S7", 1, 1000, "evento: x"),
            ),
            2000, 200, 1800, ("descuento-evento",),
        ),
    ),
    # --- Presupuesto: igual al subtotal entra, un peso menos no -------------------
    # A y B empatan en 25 y en precio; el orden lo decide el SKU: A primero.
    # Con 2000: A deja el subtotal en 1000; B lo deja en 2000, que no es mayor que 2000.
    (
        "presupuesto igual al subtotal: entran los dos",
        contexto(
            (producto("A", "a", etiquetas=("x",)), producto("B", "b", etiquetas=("x",))),
            presupuesto=2000, evento="x",
        ),
        (
            True,
            (("A", 1, 1000, "evento: x"), ("B", 1, 1000, "evento: x")),
            2000, 200, 1800, ("descuento-evento",),
        ),
    ),
    # Con 1999: A entra; B dejaría 2000 > 1999 y se salta. Descuento 1000 * 10 // 100 = 100.
    (
        "presupuesto un peso menor que el subtotal: el segundo se salta",
        contexto(
            (producto("A", "a", etiquetas=("x",)), producto("B", "b", etiquetas=("x",))),
            presupuesto=1999, evento="x",
        ),
        (
            True,
            (("A", 1, 1000, "evento: x"),),
            1000, 100, 900, ("descuento-evento",),
        ),
    ),
    # --- Envío gratis: se mide DESPUÉS de los otros descuentos --------------------
    # Precio 27777: evento 27777 * 10 // 100 = 2777; 27777 - 2777 = 25000 >= 25000,
    # hay envío gratis. Descuento 2777 + 3990 = 6767; total 21010.
    (
        "subtotal menos descuento igual a 25000: envio gratis",
        contexto((producto("E", "a", precio=27777, etiquetas=("x",)),), evento="x"),
        (
            True,
            (("E", 1, 27777, "evento: x"),),
            27777, 6767, 21010, ("descuento-evento", "envio-gratis"),
        ),
    ),
    # Precio 27776: evento 27776 * 10 // 100 = 2777; 27776 - 2777 = 24999 < 25000,
    # no hay envío gratis. El subtotal solo (27776) sí superaba el umbral: este caso
    # falla si la condición no descuenta primero.
    (
        "subtotal menos descuento igual a 24999: sin envio gratis",
        contexto((producto("E", "a", precio=27776, etiquetas=("x",)),), evento="x"),
        (
            True,
            (("E", 1, 27776, "evento: x"),),
            27776, 2777, 24999, ("descuento-evento",),
        ),
    ),
    # --- Cantidad de una reposición mayor que el stock ----------------------------
    # Última compra de 5 unidades, stock 3: cantidad min(5, 3) = 3. Subtotal 3000.
    # Stock 3 <= 6, así que además lleva el texto de últimas unidades.
    (
        "ultima cantidad comprada mayor que el stock: se limita al stock",
        contexto(
            (producto("V", "a", stock=3, etiquetas=RECURRENTE),),
            (Compra("V", hace(60), 5),),
        ),
        (
            True,
            (("V", 3, 1000,
              "reposición: última compra hace 60 días · afín a tu historial: a · últimas unidades: quedan 3"),),
            3000, 0, 3000, (),
        ),
    ),
    # --- Una línea en dos grupos: vencido y además de evento ----------------------
    # V: 40 + 25 + 15 = 80. W: 40 + 15 = 55. Subtotal 10000 + 4000 = 14000.
    # Pack (V y W): 14000 * 5 // 100 = 700. Evento (solo V): 10000 * 10 // 100 = 1000.
    # V entra en los dos descuentos. 14000 - 1700 = 12300 < 25000: sin envío gratis.
    (
        "vencido que ademas es de evento: recibe ambos descuentos",
        contexto(
            (
                producto("V", "a", precio=10000, etiquetas=("recurrente", "navidad")),
                producto("W", "b", precio=4000, etiquetas=RECURRENTE),
            ),
            (Compra("V", hace(60), 1), Compra("W", hace(60), 1)),
            evento="navidad",
        ),
        (
            True,
            (
                ("V", 1, 10000,
                 "reposición: última compra hace 60 días · evento: navidad · afín a tu historial: a"),
                ("W", 1, 4000, "reposición: última compra hace 60 días · afín a tu historial: b"),
            ),
            14000, 1700, 12300, ("descuento-evento", "pack-reposicion"),
        ),
    ),
    # --- Evento igual a cadena vacía: no es None ----------------------------------
    # La regla dice "ctx.evento no es None". "" no es None, así que un producto con la
    # etiqueta "" es de evento: dispara, puntúa 25 y recibe el descuento. El motivo es
    # la plantilla "evento: {evento}" con el evento vacío: termina en un espacio.
    # Y no es de evento ni afín: base 0, queda fuera.
    (
        "evento cadena vacia con producto etiquetado: dispara",
        contexto(
            (producto("Z", "a", etiquetas=("",)), producto("Y", "b", etiquetas=("regalo",))),
            evento="",
        ),
        (
            True,
            (("Z", 1, 1000, "evento: "),),
            1000, 100, 900, ("descuento-evento",),
        ),
    ),
    # Con evento "" pero sin ningún producto que tenga esa etiqueta, nada dispara.
    (
        "evento cadena vacia sin producto etiquetado: no dispara",
        contexto((producto("Y", "b", etiquetas=("regalo",)),), evento=""),
        NO_DISPARA,
    ),
)


@pytest.mark.parametrize("nombre", list(VERSIONES))
@pytest.mark.parametrize("borde", BORDES, ids=[n for n, _, _ in BORDES])
def test_borde(nombre, borde):
    _, ctx, esperado = borde
    try:
        resultado = VERSIONES[nombre](ctx)
    except NotImplementedError as exc:
        pytest.skip(f"version aun no implementada: {exc}")
    assert resultado.clave() == esperado
