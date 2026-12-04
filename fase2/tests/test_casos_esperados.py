"""Resultados esperados de cada caso, tal como los fija docs/especificacion_disparador.md.

A diferencia de test_equivalencia.py, este archivo prueba cada versión POR SEPARADO contra
el resultado correcto. Permite verificar una versión sin que las otras dos existan, y
detecta el caso en que las tres comparten el mismo error.

Los valores salen de un borrador de referencia escrito fuera del repositorio para validar
la especificación (sección 6). Si una versión discrepa, comprueben primero las reglas de la
sección 4 antes de decidir si el error está en el código o en estos valores.

    cd fase2 && pytest tests/test_casos_esperados.py -v
"""

from __future__ import annotations

import pytest

from src.comun.datos_prueba import CASOS
from src.funcional import carrito as funcional
from src.imperativo import carrito as imperativo
from src.oo import carrito as oo

VERSIONES = {
    "imperativa": imperativo.armar_carrito,
    "orientada a objetos": oo.armar_carrito,
    "funcional": funcional.armar_carrito,
}

# clave() de ResultadoCarrito: (disparado, lineas ordenadas por sku, subtotal,
# descuento, total, promociones ordenadas). Cada linea: (sku, cantidad, precio, motivo).
ESPERADOS = {'reposicion cliente recurrente': (True,
                                   (('CAF-001',
                                     1,
                                     12990,
                                     'reposición próxima: última compra hace 26 días · afín a tu historial: '
                                     'despensa'),
                                    ('FIL-001',
                                     2,
                                     2490,
                                     'reposición: última compra hace 65 días · afín a tu historial: '
                                     'despensa')),
                                   17970,
                                   898,
                                   17072,
                                   ('pack-reposicion',)),
 'evento navidad con historial': (True,
                                  (('CAF-001',
                                    1,
                                    12990,
                                    'reposición: última compra hace 112 días · afín a tu historial: '
                                    'despensa'),
                                   ('CHO-001', 1, 2790, 'evento: navidad'),
                                   ('FIL-001',
                                    2,
                                    2490,
                                    'reposición: última compra hace 151 días · afín a tu historial: '
                                    'despensa'),
                                   ('PAN-001', 1, 7990, 'evento: navidad')),
                                  28750,
                                  5966,
                                  22784,
                                  ('descuento-evento', 'envio-gratis', 'pack-reposicion')),
 'cliente sin historial ni evento: no hay nada que reponer': (False, (), 0, 0, 0, ()),
 'evento navidad pero el presupuesto no alcanza para nada': (False, (), 0, 0, 0, ()),
 'catalogo vacio': (False, (), 0, 0, 0, ()),
 'compra reciente: no se repite lo que acaba de comprar': (True,
                                                           (('FIL-001',
                                                             2,
                                                             2490,
                                                             'reposición: última compra hace 65 días · afín '
                                                             'a tu historial: despensa'),
                                                            ('MER-001',
                                                             1,
                                                             3490,
                                                             'afín a tu historial: despensa')),
                                                           8470,
                                                           0,
                                                           8470,
                                                           ()),
 'tope de items reducido a uno': (True,
                                  (('FIL-001',
                                    2,
                                    2490,
                                    'reposición: última compra hace 65 días · afín a tu historial: '
                                    'despensa'),),
                                  4980,
                                  0,
                                  4980,
                                  ()),
 'descuento sobre la suma, no linea por linea': (True,
                                                 (('CAF-002',
                                                   1,
                                                   4990,
                                                   'reposición: última compra hace 76 días · afín a tu '
                                                   'historial: despensa'),
                                                  ('TE-001',
                                                   1,
                                                   5490,
                                                   'reposición: última compra hace 76 días · afín a tu '
                                                   'historial: despensa')),
                                                 10480,
                                                 524,
                                                 9956,
                                                 ('pack-reposicion',)),
 'dos compras del mismo sku el mismo dia: gana la ultima': (True,
                                                            (('FIL-001',
                                                              3,
                                                              2490,
                                                              'reposición: última compra hace 65 días · afín '
                                                              'a tu historial: despensa'),
                                                             ('MER-001',
                                                              1,
                                                              3490,
                                                              'afín a tu historial: despensa')),
                                                            10960,
                                                            0,
                                                            10960,
                                                            ()),
 'compra con fecha futura: se ignora': (True,
                                        (('CAF-001',
                                          1,
                                          12990,
                                          'reposición: última compra hace 76 días · afín a tu historial: '
                                          'despensa'),
                                         ('FIL-001', 1, 2490, 'afín a tu historial: despensa')),
                                        15480,
                                        0,
                                        15480,
                                        ())}


@pytest.mark.parametrize("nombre", list(VERSIONES))
@pytest.mark.parametrize("caso", CASOS, ids=[n for n, _ in CASOS])
def test_resultado_esperado(nombre, caso):
    nombre_caso, ctx = caso
    try:
        resultado = VERSIONES[nombre](ctx)
    except NotImplementedError as exc:
        pytest.skip(f"version aun no implementada: {exc}")
    assert resultado.clave() == ESPERADOS[nombre_caso]
