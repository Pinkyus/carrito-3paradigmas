"""Guion de la demostración en vivo.

Corre las tres versiones sobre el mismo contexto y las muestra lado a lado. Es
lo que se proyecta en la defensa: en una pantalla se ve que el comportamiento
es idéntico y que las implementaciones no lo son.

    cd fase2 && python demo.py
    cd fase2 && python demo.py --caso 1
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.comun.datos_prueba import CASOS  # noqa: E402
from src.comun.modelos import Contexto, ResultadoCarrito  # noqa: E402
from src.funcional import carrito as funcional  # noqa: E402
from src.imperativo import carrito as imperativo  # noqa: E402
from src.oo import carrito as oo  # noqa: E402

VERSIONES = (
    ("Imperativa", imperativo.armar_carrito),
    ("Orientada a objetos", oo.armar_carrito),
    ("Funcional", funcional.armar_carrito),
)


def clp(monto: int) -> str:
    # El signo va antes del símbolo: "-$898", no "$-898".
    signo = "-" if monto < 0 else ""
    return f"{signo}${abs(monto):,.0f}".replace(",", ".")


def mostrar(nombre: str, r: ResultadoCarrito) -> None:
    print(f"\n  {nombre}")
    print("  " + "-" * 58)
    if not r.disparado:
        # NO_DISPARADO cubre dos situaciones que el resultado no distingue: el
        # disparador no se activó, o se activó pero nada pasó las restricciones
        # (caso 3: ningún producto cabe en el presupuesto).
        print("  sin carrito sugerido: el disparador no se activó o ningún")
        print("  producto pasó las restricciones")
        return
    for l in r.lineas:
        print(f"  {l.sku:<9} x{l.cantidad}  {clp(l.precio_unitario):>10}   {l.motivo}")
    print("  " + "-" * 58)
    print(f"  subtotal {clp(r.subtotal):>12}")
    if r.descuento:
        print(f"  descuento{clp(-r.descuento):>12}   {', '.join(r.promociones)}")
    print(f"  total    {clp(r.total):>12}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--caso", type=int, default=0,
                    help=f"índice del caso a mostrar (0 a {len(CASOS) - 1})")
    args = ap.parse_args()

    # Un índice fuera de rango termina con un mensaje de uso, no con un
    # traceback en plena demostración. Un negativo tampoco se acepta: Python lo
    # tomaría como "contar desde el final" y mostraría otro caso sin avisar.
    if not 0 <= args.caso < len(CASOS):
        ap.error(f"--caso debe estar entre 0 y {len(CASOS) - 1}")

    nombre_caso, ctx = CASOS[args.caso]
    # `is None` y no `or`: un evento "" no es None, igual que en la especificación.
    evento = "ninguno" if ctx.evento is None else ctx.evento
    print(f"\nCaso {args.caso}: {nombre_caso}")
    print(f"Fecha: {ctx.fecha.isoformat()} · evento: {evento}")
    print(f"Cliente: {ctx.cliente.nombre} · presupuesto {clp(ctx.cliente.presupuesto)}")

    claves = []
    for nombre, fn in VERSIONES:
        try:
            r = fn(ctx)
        except NotImplementedError:
            print(f"\n  {nombre}\n  (aún no implementada)")
            continue
        mostrar(nombre, r)
        claves.append(r.clave())

    print()
    if len(claves) == len(VERSIONES) and len(set(claves)) == 1:
        print("  Las tres versiones produjeron el mismo carrito.")
    elif len(claves) == len(VERSIONES):
        print("  Las versiones DIFIEREN. Revisar con pytest -v.")
    else:
        faltan = len(VERSIONES) - len(claves)
        print(f"  Comparación pendiente: faltan {faltan} de {len(VERSIONES)} versiones por implementar.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
