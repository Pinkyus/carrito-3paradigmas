"""Contrato compartido por las tres versiones del componente.

Las tres implementaciones (imperativa, orientada a objetos y funcional) reciben
el mismo `Contexto` y devuelven el mismo `ResultadoCarrito`. Solo eso las hace
comparables, y solo eso permite que `tests/test_equivalencia.py` verifique que
producen el mismo comportamiento, como exige el enunciado.

Lo que cambia entre paradigmas es cómo se modela el estado intermedio del
carrito. Eso vive dentro de cada módulo, nunca aquí.

Nota de diseño: los montos son enteros en pesos chilenos, no flotantes. Si
fueran flotantes, las tres versiones podrían diferir en el último decimal por
el orden en que acumulan, y el test de equivalencia fallaría por una razón que
no tiene nada que ver con los paradigmas.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


# --------------------------------------------------------------------------
# Entrada
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Producto:
    sku: str
    nombre: str
    categoria: str
    precio: int                      # CLP
    stock: int
    etiquetas: tuple[str, ...] = ()
    variant_id: str | None = None     # id de la variante en la tienda; solo lo usa la integración


@dataclass(frozen=True)
class Compra:
    sku: str
    fecha: date
    cantidad: int


@dataclass(frozen=True)
class Cliente:
    id: str
    nombre: str
    presupuesto: int                 # CLP, tope del carrito sugerido
    historial: tuple[Compra, ...] = ()


@dataclass(frozen=True)
class Contexto:
    """Todo lo que el disparador puede observar.

    `evento` es el disparador por evento (una fecha u ocasión); el resto de los
    campos son el disparador por estado (inventario, perfil e historial del
    cliente). El componente usa ambos.
    """

    fecha: date
    cliente: Cliente
    catalogo: tuple[Producto, ...]
    evento: str | None = None        # "navidad", "cumpleanos", "cyber", ...
    max_items: int = 6
    max_por_categoria: int = 2


# --------------------------------------------------------------------------
# Salida
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class LineaCarrito:
    sku: str
    cantidad: int
    precio_unitario: int
    motivo: str                      # por qué este producto está en el carrito


@dataclass(frozen=True)
class ResultadoCarrito:
    disparado: bool
    lineas: tuple[LineaCarrito, ...] = ()
    subtotal: int = 0
    descuento: int = 0
    total: int = 0
    promociones: tuple[str, ...] = ()

    def clave(self) -> tuple:
        """Forma normalizada para comparar dos resultados.

        Ordena las líneas por SKU: dos implementaciones pueden armar el carrito
        en distinto orden y seguir siendo equivalentes. El motivo de cada línea
        sí se compara, porque la explicación es parte del comportamiento que el
        enunciado pide.
        """
        return (
            self.disparado,
            tuple(sorted(
                (l.sku, l.cantidad, l.precio_unitario, l.motivo)
                for l in self.lineas
            )),
            self.subtotal,
            self.descuento,
            self.total,
            tuple(sorted(self.promociones)),
        )


NO_DISPARADO = ResultadoCarrito(disparado=False)


# --------------------------------------------------------------------------
# Modalidad interactiva (docs/especificacion_interactiva_v2.md)
#
# Las tres versiones reciben estos tipos en ajustar_carrito(ctx, propuesta, ajustes)
# y devuelven un ResultadoAjuste. Igual que el resto del contrato, viven aquí y
# no dentro de ninguna versión.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Ajuste:
    """Una acción del cliente sobre el carrito.

    accion: "quitar", "cambiar", "agregar" o "descartar". `cantidad` la exige
    "cambiar"; en "agregar", None equivale a 1; "quitar" y "descartar" la ignoran.
    """

    accion: str
    sku: str
    cantidad: int | None = None


@dataclass(frozen=True)
class Sugerencia:
    """Un complemento que el sistema propone y el cliente puede aceptar o descartar."""

    sku: str       # producto sugerido (siempre con cantidad 1)
    origen: str    # SKU de la línea del carrito que lo pide


@dataclass(frozen=True)
class ResultadoAjuste:
    carrito: ResultadoCarrito
    rechazos: tuple[str, ...] = ()
    sugerencias: tuple[Sugerencia, ...] = ()

    def clave(self) -> tuple:
        """Forma normalizada para comparar dos resultados de ajuste.

        El carrito se normaliza como en ResultadoCarrito.clave() (líneas ordenadas
        por SKU). Los rechazos y las sugerencias se comparan EN SU ORDEN: el orden
        de los ajustes y de las sugerencias es parte del comportamiento.
        """
        return (
            self.carrito.clave(),
            tuple(self.rechazos),
            tuple((s.sku, s.origen) for s in self.sugerencias),
        )
