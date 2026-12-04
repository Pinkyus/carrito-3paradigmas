"""Equivalencia de la modalidad interactiva entre las tres versiones, con entradas al azar.

Escrita por el asistente de organización (no por un agente de código). Genera contextos con
una semilla fija, calcula la propuesta con armar_carrito y le aplica listas de ajustes al
azar (quitar, cambiar, agregar, descartar; con SKU que existen, que no existen y cantidades
fuera de rango). Exige que las tres versiones devuelvan el mismo ResultadoAjuste, comparado
con clave(), y que se cumplan los invariantes de la sección 5 de
docs/especificacion_interactiva_v2.md.

Si alguna de las versiones todavía no tiene ajustar_carrito, la prueba se omite.

Qué NO cubre: acciones desconocidas ni cantidades que no sean enteras (precondiciones, decisión P).

    cd fase2 && pytest tests/test_interactivo_equivalencia.py -v
"""

from __future__ import annotations

import importlib
import random
from datetime import date, timedelta

import pytest

from src.comun.modelos import Ajuste, Cliente, Compra, Contexto, Producto

HOY = date(2026, 12, 10)
CATEGORIAS = ["a", "b", "c"]
ETIQUETAS = ["recurrente", "navidad", "cyber"]
DESFASES_DIAS = [-200, -65, -31, -30, -29, -24, -23, -14, -1, 0, 3]
CANTIDAD_DE_CONTEXTOS = 1500


def _versiones():
    funciones = []
    for nombre in ("imperativo", "oo", "funcional"):
        modulo = importlib.import_module(f"src.{nombre}.carrito")
        funciones.append((nombre, getattr(modulo, "ajustar_carrito", None), modulo.armar_carrito))
    return funciones


def _contexto_al_azar(rng: random.Random) -> Contexto:
    n = rng.randint(0, 12)
    skus = [f"S{i:02d}" for i in range(n)]
    catalogo = []
    for sku in skus:
        etiquetas = list(rng.sample(ETIQUETAS, rng.randint(0, 2)))
        for _ in range(rng.choice([0, 0, 1, 2])):          # complementos, a veces repetidos o hacia SKU que no existe
            etiquetas.append("complemento:" + rng.choice(skus + ["X99"]))
        catalogo.append(Producto(
            sku, f"producto {sku}", rng.choice(CATEGORIAS),
            rng.choice([1, 990, 2490, 7990, 12990, 24990]),
            rng.choice([0, 1, 2, 6, 7, 40]), tuple(etiquetas),
        ))
    historial = tuple(
        Compra(rng.choice(skus), HOY + timedelta(days=rng.choice(DESFASES_DIAS)), rng.randint(1, 3))
        for _ in range(rng.randint(0, 8) if skus else 0)
    )
    cliente = Cliente("c", "cliente", rng.choice([2000, 9000, 25000, 45000, 200000]), historial)
    return Contexto(
        HOY, cliente, tuple(catalogo),
        rng.choice([None, "navidad", "cyber", "recurrente"]),
        rng.choice([1, 2, 3, 6]), rng.choice([1, 2, 3]),
    )


def _ajustes_al_azar(rng: random.Random, ctx: Contexto) -> tuple[Ajuste, ...]:
    skus = [p.sku for p in ctx.catalogo] + ["NO-EXISTE"]
    ajustes = []
    for _ in range(rng.randint(0, 7)):
        accion = rng.choice(["quitar", "cambiar", "agregar", "agregar", "descartar"])
        sku = rng.choice(skus)
        if accion == "cambiar":
            ajustes.append(Ajuste(accion, sku, rng.choice([-1, 0, 1, 2, 3, 7, 50])))
        elif accion == "agregar":
            ajustes.append(Ajuste(accion, sku, rng.choice([None, None, 0, 1, 2, 5, 100])))
        else:
            ajustes.append(Ajuste(accion, sku))
    return tuple(ajustes)


def test_las_tres_versiones_coinciden_con_ajustes_al_azar():
    versiones = _versiones()
    faltantes = [nombre for nombre, funcion, _ in versiones if funcion is None]
    if faltantes:
        pytest.skip(f"todavía sin ajustar_carrito: {', '.join(faltantes)}")

    rng = random.Random(20261123)
    con_sugerencias = con_rechazos = con_lineas_agregadas = 0
    for numero in range(CANTIDAD_DE_CONTEXTOS):
        ctx = _contexto_al_azar(rng)
        ajustes = _ajustes_al_azar(rng, ctx)
        resultados = []
        for nombre, ajustar, armar in versiones:
            propuesta = armar(ctx)
            resultados.append((nombre, ajustar(ctx, propuesta, ajustes), propuesta))

        claves = [r.clave() for _, r, _ in resultados]
        assert claves[0] == claves[1] == claves[2], (
            f"contexto {numero}: las versiones difieren con los ajustes {ajustes}\n"
            + "\n".join(f"{n}: {r.clave()}" for n, r, _ in resultados)
        )

        # invariantes (sección 5), comprobados sobre la versión imperativa
        _, resultado, propuesta = resultados[0]
        carrito = resultado.carrito
        skus = [l.sku for l in carrito.lineas]
        stock = {p.sku: p.stock for p in ctx.catalogo}
        assert len(skus) == len(set(skus)), f"contexto {numero}: SKU repetido"
        assert len(skus) <= max(ctx.max_items, len(propuesta.lineas))
        assert carrito.subtotal - carrito.descuento == carrito.total
        assert carrito.total <= ctx.cliente.presupuesto
        assert all(1 <= l.cantidad <= stock[l.sku] for l in carrito.lineas)
        assert carrito.disparado == bool(carrito.lineas)
        assert not {s.sku for s in resultado.sugerencias} & set(skus)
        if not ajustes:
            assert carrito.clave() == propuesta.clave() and resultado.rechazos == ()

        con_sugerencias += bool(resultado.sugerencias)
        con_rechazos += bool(resultado.rechazos)
        con_lineas_agregadas += any(
            l.motivo.startswith(("complemento de", "agregado por")) for l in carrito.lineas
        )

    # si casi ningún caso agrega, sugiere o rechaza, la prueba no comprobaría nada
    assert con_sugerencias > CANTIDAD_DE_CONTEXTOS * 0.03, f"solo {con_sugerencias} con sugerencias"
    assert con_rechazos > CANTIDAD_DE_CONTEXTOS * 0.2, f"solo {con_rechazos} con rechazos"
    assert con_lineas_agregadas > CANTIDAD_DE_CONTEXTOS * 0.07, f"solo {con_lineas_agregadas} con líneas agregadas"
