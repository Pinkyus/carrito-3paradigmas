"""Conecta el carrito con la tienda Shopify, desde la línea de comandos.

Lee el catálogo y el historial del cliente desde la tienda, arma el Contexto,
corre una o las tres versiones del carrito y muestra el resultado con el mismo
formato que demo.py.

    cd fase2
    python integrar.py --correo cliente.demo@example.com --fecha 2026-12-10 \
        --evento navidad --presupuesto 45000 --version todas

Sin --crear solo LEE de la tienda (simulación). Con --crear, y solo entonces,
crea UN borrador de pedido con el carrito.

Códigos de salida: 0 bien, 1 las versiones difieren, 2 error de la tienda o de
los argumentos.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from demo import clp, mostrar  # noqa: E402  (mismo formato legible que la demo)
from src.comun import tienda_api  # noqa: E402
from src.comun.modelos import ResultadoCarrito  # noqa: E402
from src.funcional.carrito import armar_carrito as armar_funcional  # noqa: E402
from src.imperativo.carrito import armar_carrito as armar_imperativo  # noqa: E402
from src.oo.carrito import armar_carrito as armar_oo  # noqa: E402

# Nombre en la línea de comandos -> (nombre para mostrar, función)
VERSIONES = {
    "imperativa": ("Imperativa", armar_imperativo),
    "oo": ("Orientada a objetos", armar_oo),
    "funcional": ("Funcional", armar_funcional),
}

PRESUPUESTO_POR_DEFECTO = 45000


def leer_argumentos(argv: list[str] | None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="Arma el carrito sugerido con datos reales de la tienda Shopify."
    )
    ap.add_argument("--correo", required=True, help="correo del cliente en la tienda")
    ap.add_argument("--fecha", required=True, type=date.fromisoformat,
                    help="fecha 'de hoy' a simular, AAAA-MM-DD")
    ap.add_argument("--evento", default=None,
                    help='evento de calendario, por ejemplo "navidad". Vacío ("") = sin evento')
    ap.add_argument("--presupuesto", type=int, default=PRESUPUESTO_POR_DEFECTO,
                    help=f"tope del carrito en CLP (Shopify no lo guarda). Por defecto {PRESUPUESTO_POR_DEFECTO}")
    ap.add_argument("--version", choices=[*VERSIONES, "todas"], default="todas",
                    help="qué versión del carrito ejecutar")
    ap.add_argument("--max-items", type=int, default=6)
    ap.add_argument("--max-por-categoria", type=int, default=2)
    ap.add_argument("--crear", action="store_true",
                    help="crea UN borrador de pedido en la tienda. Sin esta opción no se escribe nada")
    ap.add_argument("--env", default=None,
                    help="ruta del archivo .env (por defecto, el de la raíz del repositorio)")
    args = ap.parse_args(argv)

    # En la línea de comandos no se puede escribir None. Un evento vacío
    # significa "sin evento", que en el Contexto es None.
    if args.evento is not None and not args.evento.strip():
        args.evento = None
    if args.presupuesto < 0:
        ap.error("--presupuesto no puede ser negativo")
    return args


def usar_utf8() -> None:
    """Escribe la salida en UTF-8, sin depender de la configuración de la consola.

    La consola de Windows suele usar otra codificación (cp1252 o cp850) y los
    acentos se ven deformados. `errors="replace"` evita que un carácter que no
    se pueda escribir detenga el programa. Si la salida no admite
    `reconfigure` (por ejemplo, cuando pytest la captura), no se cambia nada.
    """
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8", errors="replace")


def main(argv: list[str] | None = None, api: tienda_api.ApiShopify | None = None) -> int:
    """Punto de entrada. `api` permite a las pruebas pasar una API simulada."""
    args = leer_argumentos(argv)
    avisos: list[str] = []

    try:
        if api is None:
            api = tienda_api.ApiShopify.desde_env(args.env)
        ctx = tienda_api.armar_contexto(
            api, args.correo, args.fecha, args.evento, args.presupuesto,
            max_items=args.max_items, max_por_categoria=args.max_por_categoria,
            avisos=avisos,
        )
    except tienda_api.ErrorTienda as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2

    modo = "CREAR BORRADOR" if args.crear else "simulación (solo lectura)"
    print(f"\nTienda: {api.dominio} · modo: {modo}")
    print(f"Fecha: {ctx.fecha.isoformat()} · evento: {'ninguno' if ctx.evento is None else ctx.evento}")
    print(f"Cliente: {ctx.cliente.nombre} · presupuesto {clp(ctx.cliente.presupuesto)}")
    print(f"Catálogo: {len(ctx.catalogo)} productos · historial: {len(ctx.cliente.historial)} compras")
    for c in ctx.cliente.historial:
        print(f"  {c.fecha.isoformat()}  {c.sku:<9} x{c.cantidad}")
    for aviso in avisos:
        print(f"  aviso: {aviso}")

    # Ejecutar la(s) versión(es) pedida(s).
    elegidas = list(VERSIONES) if args.version == "todas" else [args.version]
    resultados: list[ResultadoCarrito] = []
    for clave in elegidas:
        nombre, armar = VERSIONES[clave]
        r = armar(ctx)
        mostrar(nombre, r)
        resultados.append(r)

    print()
    if len(resultados) > 1:
        if len({r.clave() for r in resultados}) != 1:
            print("  Las versiones DIFIEREN: no se crea ningún borrador.")
            return 1
        print("  Las tres versiones produjeron el mismo carrito.")

    if not args.crear:
        print("  Simulación: no se escribió nada en la tienda (usa --crear para crear el borrador).")
        return 0

    # A partir de aquí se ESCRIBE en la tienda: un solo borrador.
    resultado = resultados[0]
    if not resultado.disparado:
        print("  No hay carrito sugerido: no se crea borrador.")
        return 0
    avisos_borrador: list[str] = []
    try:
        b = tienda_api.crear_borrador(api, resultado, args.correo, ctx.catalogo, avisos_borrador)
    except tienda_api.ErrorTienda as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2
    print(f"  Borrador creado: {b.nombre} ({b.id})")
    print(f"  Total en Shopify: {clp(b.total)}")
    print(f"  Enlace de pago: {b.enlace_pago or '(Shopify no lo entregó)'}")
    for aviso in avisos_borrador:
        print(f"  aviso: {aviso}")
    return 0


if __name__ == "__main__":
    usar_utf8()       # solo al ejecutar el programa, no al importarlo en las pruebas
    raise SystemExit(main())
