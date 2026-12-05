"""Guion ejecutable para la presentación: muestra, paso a paso, cómo funciona el componente.

Escrito por el asistente de organización. No tiene lógica del carrito: solo llama a las tres
versiones (imperativa, orientada a objetos y funcional) y muestra sus resultados. No usa red ni
escribe en la tienda.

Partes (se ejecutan en este orden; Enter pasa a la siguiente):

  auto           el carrito automático: el mismo caso en las tres versiones, lado a lado
  interactivo    la modalidad interactiva: ajustes y sugerencias, el mismo recorrido en las tres
  equivalencia   miles de contextos al azar: las tres versiones dan siempre lo mismo
  rendimiento    cuánto tarda cada versión con 2000 productos y 5000 compras

    cd fase2
    ..\\.venv\\Scripts\\python.exe demo_en_vivo.py
    ..\\.venv\\Scripts\\python.exe demo_en_vivo.py --partes auto interactivo
    ..\\.venv\\Scripts\\python.exe demo_en_vivo.py --caso 1 --sin-pausas
"""

from __future__ import annotations

import argparse
import importlib.util
import random
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")   # PowerShell 5.1 deforma los acentos si no

from src.comun.datos_prueba import CASOS, CASOS_COMPLEMENTOS  # noqa: E402
from src.comun.modelos import Ajuste, ResultadoAjuste, ResultadoCarrito  # noqa: E402
from src.funcional import carrito as funcional  # noqa: E402
from src.imperativo import carrito as imperativo  # noqa: E402
from src.oo import carrito as oo  # noqa: E402

VERSIONES = (
    ("Imperativa", imperativo),
    ("Orientada a objetos", oo),
    ("Funcional", funcional),
)
ANCHO = 64


def clp(monto: int) -> str:
    signo = "-" if monto < 0 else ""
    return f"{signo}${abs(monto):,.0f}".replace(",", ".")


def titulo(texto: str) -> None:
    print("\n" + "=" * ANCHO)
    print(texto)
    print("=" * ANCHO)


def mostrar_carrito(r: ResultadoCarrito, sangria: str = "  ") -> None:
    if not r.disparado:
        print(f"{sangria}(sin carrito)")
        return
    for l in r.lineas:
        print(f"{sangria}{l.sku:<9} x{l.cantidad}  {clp(l.precio_unitario):>9}   {l.motivo}")
    print(f"{sangria}{'-' * (ANCHO - len(sangria))}")
    print(f"{sangria}subtotal {clp(r.subtotal):>10}")
    if r.descuento:
        print(f"{sangria}descuento {clp(-r.descuento):>9}   ({', '.join(r.promociones)})")
    print(f"{sangria}TOTAL    {clp(r.total):>10}")


def mostrar_ajuste(r: ResultadoAjuste) -> None:
    mostrar_carrito(r.carrito)
    for rechazo in r.rechazos:
        print(f"  [rechazado] {rechazo}")
    for s in r.sugerencias:
        print(f"  [te sugerimos] {s.sku}   (lo pide {s.origen})")


def pausa(activas: bool) -> None:
    if activas and sys.stdin.isatty():
        input("\n  (Enter para seguir) ")


# --------------------------------------------------------------------------
# Parte 1: carrito automático
# --------------------------------------------------------------------------

def parte_auto(caso: int, pausas: bool) -> None:
    nombre, ctx = CASOS[caso]
    titulo(f"1. Carrito automático - caso {caso}: {nombre}")
    print(f"  fecha {ctx.fecha} | evento: {ctx.evento or 'ninguno'} | presupuesto {clp(ctx.cliente.presupuesto)}")
    claves = []
    for etiqueta, modulo in VERSIONES:
        r = modulo.armar_carrito(ctx)
        claves.append(r.clave())
        print(f"\n  {etiqueta.upper()}")
        mostrar_carrito(r)
    iguales = claves[0] == claves[1] == claves[2]
    print(f"\n  >> Las tres versiones dan el mismo resultado: {'SI' if iguales else 'NO'}")
    pausa(pausas)


# --------------------------------------------------------------------------
# Parte 2: modalidad interactiva
# --------------------------------------------------------------------------

# (descripción, ajuste que el cliente hace en ese paso). Los ajustes se acumulan: en cada paso se
# le entrega a ajustar_carrito la lista completa, como hace interactivo.py.
GUION_INTERACTIVO = (
    ("El cliente quita el café de la propuesta", Ajuste("quitar", "CAF-001")),
    ("El cliente agrega la prensa francesa", Ajuste("agregar", "PRE-001")),
    ("El cliente rechaza la sugerencia (el café) con la X: no vuelve a aparecer", Ajuste("descartar", "CAF-001")),
    ("El cliente cambia de idea y agrega el café igual (con el tick)", Ajuste("agregar", "CAF-001")),
    ("El cliente intenta llevar 5 prensas (hay 4 en stock)", Ajuste("cambiar", "PRE-001", 5)),
)


def parte_interactivo(pausas: bool) -> None:
    nombre, ctx = CASOS_COMPLEMENTOS[0]
    titulo(f"2. Modalidad interactiva - caso 0 con complementos: {nombre}")
    propuestas = {etiqueta: modulo.armar_carrito(ctx) for etiqueta, modulo in VERSIONES}
    print("\n  Propuesta automática (versión imperativa):")
    mostrar_carrito(propuestas["Imperativa"])
    ajustes: list[Ajuste] = []
    for numero, (descripcion, ajuste) in enumerate(GUION_INTERACTIVO, start=1):
        pausa(pausas)
        ajustes.append(ajuste)
        print(f"\n  Paso {numero}: {descripcion}")
        print(f"  -> ajuste: {ajuste.accion} {ajuste.sku}" + (f" {ajuste.cantidad}" if ajuste.cantidad else ""))
        resultados = {
            etiqueta: modulo.ajustar_carrito(ctx, propuestas[etiqueta], tuple(ajustes))
            for etiqueta, modulo in VERSIONES
        }
        mostrar_ajuste(resultados["Imperativa"])
        totales = " | ".join(f"{e}: {clp(r.carrito.total)}" for e, r in resultados.items())
        iguales = len({r.clave() for r in resultados.values()}) == 1
        print(f"  >> {totales}\n  >> Las tres versiones coinciden: {'SI' if iguales else 'NO'}")
    pausa(pausas)


# --------------------------------------------------------------------------
# Parte 3: equivalencia con contextos al azar
# --------------------------------------------------------------------------

def _generador_al_azar():
    ruta = RAIZ / "tests" / "test_aleatorio_equivalencia.py"
    spec = importlib.util.spec_from_file_location("generador_demo", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo._contexto_al_azar


def parte_equivalencia(cantidad: int, pausas: bool) -> None:
    titulo(f"3. Equivalencia: {cantidad} contextos al azar en las tres versiones")
    generar = _generador_al_azar()
    rng = random.Random(20261125)
    disparados = diferencias = 0
    inicio = time.perf_counter()
    for _ in range(cantidad):
        ctx = generar(rng)
        resultados = [m.armar_carrito(ctx) for _, m in VERSIONES]
        claves = [r.clave() for r in resultados]
        disparados += resultados[0].disparado
        diferencias += not (claves[0] == claves[1] == claves[2])
    print(f"  contextos probados:            {cantidad}")
    print(f"  en los que se armó un carrito: {disparados}")
    print(f"  diferencias entre versiones:   {diferencias}")
    print(f"  tiempo: {time.perf_counter() - inicio:.1f} s")
    pausa(pausas)


# --------------------------------------------------------------------------
# Parte 4: rendimiento
# --------------------------------------------------------------------------

def parte_rendimiento(pausas: bool) -> None:
    titulo("4. Rendimiento: 2000 productos y 5000 compras")
    from medir_rendimiento import construir_contexto

    ctx = construir_contexto(2000, 5000)
    print(f"  {'versión':<22}{'mejor de 3 (ms)':>16}")
    for etiqueta, modulo in VERSIONES:
        mejor = float("inf")
        for _ in range(3):
            inicio = time.perf_counter()
            modulo.armar_carrito(ctx)
            mejor = min(mejor, time.perf_counter() - inicio)
        print(f"  {etiqueta:<22}{mejor * 1000:>16.1f}")
    print("\n  (antes de indexar la última compra por SKU: OO 336 ms y funcional 544 ms)")
    pausa(pausas)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--partes", nargs="+", default=["auto", "interactivo", "equivalencia", "rendimiento"],
                    choices=["auto", "interactivo", "equivalencia", "rendimiento"])
    ap.add_argument("--caso", type=int, default=1, help=f"caso de la parte auto (0 a {len(CASOS) - 1}); por defecto 1 (Navidad)")
    ap.add_argument("--contextos", type=int, default=2000, help="cantidad de contextos de la parte de equivalencia")
    ap.add_argument("--sin-pausas", action="store_true", help="no esperar Enter entre partes")
    args = ap.parse_args()
    # Igual que demo.py: un negativo mostraría otro caso sin avisar.
    if not 0 <= args.caso < len(CASOS):
        ap.error(f"--caso debe estar entre 0 y {len(CASOS) - 1}")
    pausas = not args.sin_pausas
    if "auto" in args.partes:
        parte_auto(args.caso, pausas)
    if "interactivo" in args.partes:
        parte_interactivo(pausas)
    if "equivalencia" in args.partes:
        parte_equivalencia(args.contextos, pausas)
    if "rendimiento" in args.partes:
        parte_rendimiento(pausas)
    print("\nFin de la demostración.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
