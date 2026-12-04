"""Mide cuánto tarda armar_carrito en cada versión según el tamaño de los datos.

Escrito por el asistente de organización. Genera catálogos e historiales sintéticos con una
semilla fija y muestra el mejor tiempo de 3 ejecuciones por versión. También comprueba que las
tres devuelvan el mismo resultado.

    cd fase2
    ..\\.venv\\Scripts\\python.exe medir_rendimiento.py
    ..\\.venv\\Scripts\\python.exe medir_rendimiento.py 200x500 2000x5000
"""

from __future__ import annotations

import random
import sys
import time
from datetime import date, timedelta

from src.comun.modelos import Cliente, Compra, Contexto, Producto
from src.funcional.carrito import armar_carrito as funcional
from src.imperativo.carrito import armar_carrito as imperativo
from src.oo.carrito import armar_carrito as oo

TAMANOS_POR_DEFECTO = ["200x500", "1000x2500", "2000x5000"]
REPETICIONES = 3


def construir_contexto(productos: int, compras: int) -> Contexto:
    rng = random.Random(1)
    catalogo = tuple(
        Producto(
            f"S{i:05d}", f"producto {i}", rng.choice("abcd"),
            rng.choice([990, 2490, 7990]), 10,
            ("recurrente",) if rng.random() < 0.5 else (),
        )
        for i in range(productos)
    )
    hoy = date(2026, 12, 10)
    historial = tuple(
        Compra(rng.choice(catalogo).sku, hoy - timedelta(days=rng.randint(31, 300)), 1)
        for _ in range(compras)
    )
    return Contexto(hoy, Cliente("c", "cliente", 100000, historial), catalogo, None)


def main(argumentos: list[str]) -> int:
    tamanos = argumentos or TAMANOS_POR_DEFECTO
    versiones = (("imperativa", imperativo), ("orientada a objetos", oo), ("funcional", funcional))
    iguales = True
    print(f"{'productos x compras':<22}" + "".join(f"{nombre:>22}" for nombre, _ in versiones))
    for tamano in tamanos:
        productos, compras = (int(x) for x in tamano.lower().split("x"))
        ctx = construir_contexto(productos, compras)
        tiempos, claves = [], []
        for _, version in versiones:
            mejor = float("inf")
            for _ in range(REPETICIONES):
                inicio = time.perf_counter()
                resultado = version(ctx)
                mejor = min(mejor, time.perf_counter() - inicio)
            tiempos.append(mejor)
            claves.append(resultado.clave())
        iguales = iguales and claves[0] == claves[1] == claves[2]
        print(f"{tamano:<22}" + "".join(f"{t * 1000:>19.1f} ms" for t in tiempos))
    print("Resultados idénticos en las tres versiones:", "sí" if iguales else "NO")
    return 0 if iguales else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
