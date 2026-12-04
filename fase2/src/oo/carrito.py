"""Versión ORIENTADA A OBJETOS del carrito por evento o estado.

Reglas que esta versión debe respetar, porque son las que se defienden en el
informe:

  SÍ   clases, encapsulamiento, herencia y polimorfismo para modelar el
       carrito y sus reglas. Cada regla del componente es un objeto que
       responde a un mensaje, y agregar una regla nueva no obliga a editar
       las existentes.
  NO   una sola clase que contenga todo el procedimiento: eso es la versión
       imperativa con `self` delante, y en la defensa se nota. Tampoco
       map/filter/reduce como pipeline.

Mapa del archivo, siguiendo docs/especificacion_disparador.md:

  Candidato               un producto disponible y los hechos de la sección 3
  Disparador (2)          paso 1: vías de disparo
  Criterio (6)            paso 3: puntuación, y fragmentos del motivo (paso 6)
  Restriccion (3)         paso 4: topes de la selección
  CarritoEnConstruccion   único dueño del estado mutable del carrito
  Promocion (3)           paso 5: descuentos
  ArmadorDeCarrito        coordina los seis pasos; no contiene ninguna regla

Modalidad interactiva, siguiendo docs/especificacion_interactiva_v2.md
(`ajustar_carrito`; `armar_carrito` no cambia):

  CarritoEnAjuste         el carrito de la propuesta, que además se puede ajustar
  Comprobacion (3)        las comprobaciones de `agregar` y `cambiar`; reutiliza
                          las Restriccion del paso 4
  Accion (4)              quitar, cambiar, agregar y descartar
  SugeridorDeComplementos sección 3.5: qué complementos se sugieren
  AjustadorDeCarrito      coordina los ajustes; no contiene ninguna regla

Prompts de esta versión: prompts/oo.md
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from types import MappingProxyType

from ..comun.modelos import (
    NO_DISPARADO,
    Ajuste,
    Compra,
    Contexto,
    LineaCarrito,
    Producto,
    ResultadoAjuste,
    ResultadoCarrito,
    Sugerencia,
)


# --------------------------------------------------------------------------
# Constantes (sección 2 de la especificación, con los mismos nombres)
# --------------------------------------------------------------------------

CICLO_DIAS = 30          # días desde la última compra para considerar VENCIDO un recurrente
PROXIMO_DIAS = 24        # desde aquí y antes del ciclo, el recurrente está PRÓXIMO a vencer
RECENCIA_DIAS = 14       # una compra más reciente que esto penaliza repetir el producto
STOCK_BAJO = 6           # con este stock o menos quedan "últimas unidades"
UMBRAL_ENVIO = 25000     # monto desde el cual se bonifica el envío
DESCUENTO_ENVIO = 3990   # valor del envío bonificado
PCT_PACK = 5             # porcentaje del pack de reposición
PCT_EVENTO = 10          # porcentaje del descuento por evento

# Separador de los fragmentos del motivo (paso 6): espacio, punto medio, espacio.
SEPARADOR_MOTIVO = " · "

# Prefijo con que un producto declara un complemento en sus etiquetas
# (especificacion_interactiva_v2.md, sección 3.5): "complemento:CAF-001".
PREFIJO_COMPLEMENTO = "complemento:"


# --------------------------------------------------------------------------
# Candidato: un producto disponible, visto por las reglas
# --------------------------------------------------------------------------

class Candidato:
    """Un producto disponible junto con los hechos que las reglas preguntan.

    Por qué existe: los disparadores, los criterios y las promociones
    necesitan las mismas definiciones de la sección 3 (vencido, próximo, de
    evento, afín...), y las restricciones, su categoría y su precio. Si cada
    regla las calculara por su cuenta habría varias copias de `dias >= 30`.
    Aquí están una sola vez, y las reglas solo envían mensajes como
    `es_vencido()`.

    Qué encapsula: el producto, los datos de su última compra válida, el evento
    del contexto y si su categoría está en el historial. Todo es privado y se
    fija en el constructor. Lo único que cambia después es el puntaje y el
    motivo, y solo a través de `puntuar`.

    `Producto` viene dado en modelos.py y no se modifica: por eso el candidato
    lo CONTIENE (composición) en lugar de heredar de él.
    """

    def __init__(self, producto: Producto, ctx: Contexto, categorias_historial: set[str],
                 ultimas_compras: dict[str, Compra]) -> None:
        self._producto = producto
        self._evento = ctx.evento
        self._afin = producto.categoria in categorias_historial

        # Última compra válida de este SKU, tomada del índice que arma
        # `desde_contexto` (ya aplica las reglas A y C). Si nunca se compró,
        # `_dias` queda en None: "dias(sku) no existe", como dice la sección 3.
        ultima = ultimas_compras.get(producto.sku)
        if ultima is None:
            self._dias: int | None = None
            self._cantidad_ultima_compra = 0
        else:
            self._dias = (ctx.fecha - ultima.fecha).days
            self._cantidad_ultima_compra = ultima.cantidad

        # Estado de la puntuación (paso 3). Puntaje 0 significa "queda fuera".
        self._puntaje = 0
        self._motivo = ""

    # ---- construcción desde el contexto (paso 2) --------------------------

    @classmethod
    def desde_contexto(cls, ctx: Contexto) -> list[Candidato]:
        """Paso 2: un candidato por cada producto DISPONIBLE (stock > 0).

        Es un método de clase porque fabricar candidatos es conocimiento de la
        propia clase: así nadie de afuera necesita saber qué es "disponible"
        ni cómo se obtienen las categorías del historial.

        El historial se recorre una sola vez para todo el catálogo (en
        `_ultimas_compras`), no una vez por producto. Antes cada candidato
        buscaba su última compra recorriendo el historial completo, y el costo
        crecía con productos × compras: con 2000 productos y 5000 compras esa
        búsqueda era el 88 % del tiempo de `armar_carrito`.
        """
        categorias = cls._categorias_del_historial(ctx)
        ultimas = cls._ultimas_compras(ctx)
        candidatos = []
        for producto in ctx.catalogo:
            if producto.stock > 0:
                candidatos.append(cls(producto, ctx, categorias, ultimas))
        return candidatos

    @staticmethod
    def _categorias_del_historial(ctx: Contexto) -> set[str]:
        """Categorías de los SKU comprados que existen en el catálogo.

        Se mira el catálogo COMPLETO, con o sin stock (sección 3), y solo las
        compras válidas (regla C). El conjunto se usa únicamente para preguntar
        pertenencia, de modo que su orden interno nunca llega al resultado.
        """
        skus_comprados = set()
        for compra in ctx.cliente.historial:
            if compra.fecha <= ctx.fecha:
                skus_comprados.add(compra.sku)
        categorias = set()
        for producto in ctx.catalogo:
            if producto.sku in skus_comprados:
                categorias.add(producto.categoria)
        return categorias

    @staticmethod
    def _ultimas_compras(ctx: Contexto) -> dict[str, Compra]:
        """Índice SKU -> última compra válida, armado en UNA pasada del historial.

        Regla C: una compra con fecha posterior a la del contexto se ignora; no
        entra al índice ni desplaza a otra.
        Regla A: si dos compras del mismo SKU tienen la misma fecha más
        reciente, gana la que aparece más tarde en el historial. Por eso la
        comparación es `>=` y no `>`: al recorrer en orden, una compra posterior
        con la misma fecha reemplaza a la anterior.

        Un SKU que nunca se compró (o solo con fechas futuras) no tiene entrada,
        y el candidato lo trata como "sin última compra". El índice es local a
        cada llamada de `desde_contexto`: no se guarda entre llamadas, así que
        no puede quedar desactualizado respecto del contexto.
        """
        ultimas: dict[str, Compra] = {}
        for compra in ctx.cliente.historial:
            if compra.fecha > ctx.fecha:
                continue
            actual = ultimas.get(compra.sku)
            if actual is None or compra.fecha >= actual.fecha:
                ultimas[compra.sku] = compra
        return ultimas

    # ---- datos del producto, solo lectura ---------------------------------

    @property
    def sku(self) -> str:
        return self._producto.sku

    @property
    def categoria(self) -> str:
        return self._producto.categoria

    @property
    def precio(self) -> int:
        return self._producto.precio

    @property
    def stock(self) -> int:
        return self._producto.stock

    @property
    def evento(self) -> str | None:
        return self._evento

    @property
    def dias(self) -> int | None:
        """Días desde la última compra válida; None si nunca se compró."""
        return self._dias

    # ---- definiciones de la sección 3 -------------------------------------

    def _es_recurrente(self) -> bool:
        return "recurrente" in self._producto.etiquetas

    def es_vencido(self) -> bool:
        """Recurrente con `dias` definido y >= CICLO_DIAS."""
        return self._es_recurrente() and self._dias is not None and self._dias >= CICLO_DIAS

    def es_proximo(self) -> bool:
        """Recurrente con `dias` definido y PROXIMO_DIAS <= dias < CICLO_DIAS."""
        return (
            self._es_recurrente()
            and self._dias is not None
            and PROXIMO_DIAS <= self._dias < CICLO_DIAS
        )

    def es_reposicion(self) -> bool:
        """Vencido o próximo: lo que la sección 3 llama línea de reposición."""
        return self.es_vencido() or self.es_proximo()

    def es_de_evento(self) -> bool:
        """Hay evento y está entre las etiquetas del producto.

        Se compara con `is not None` y no por veracidad: el evento "" (cadena
        vacía) es un evento válido. La comparación con las etiquetas es literal
        (decisión H).
        """
        return self._evento is not None and self._evento in self._producto.etiquetas

    def es_afin(self) -> bool:
        """Su categoría está entre las categorías del historial."""
        return self._afin

    def tiene_stock_bajo(self) -> bool:
        return self._producto.stock <= STOCK_BAJO

    def comprado_recientemente(self) -> bool:
        """Comprado hace menos de RECENCIA_DIAS días. No depende de la etiqueta."""
        return self._dias is not None and self._dias < RECENCIA_DIAS

    # ---- modalidad interactiva --------------------------------------------

    @classmethod
    def del_catalogo(cls, ctx: Contexto) -> dict[str, Candidato]:
        """Un candidato por CADA producto del catálogo, con o sin stock, por SKU.

        Lo usa solo `ajustar_carrito`. A diferencia de `desde_contexto`, incluye
        los productos sin stock: el cliente puede pedir agregar uno, y la
        comprobación de stock (3.3, paso 4) debe poder rechazarlo con su
        mensaje. Un candidato sin stock nunca llega a ser una línea, porque
        esa comprobación lo rechaza antes.

        Las definiciones (vencido, próximo, de evento) son las mismas de la
        sección 3, evaluadas con `ctx`: así las promociones del carrito
        ajustado deciden quién es "de reposición" sin leer el motivo (3.4).
        """
        categorias = cls._categorias_del_historial(ctx)
        ultimas = cls._ultimas_compras(ctx)
        indice: dict[str, Candidato] = {}
        for producto in ctx.catalogo:
            indice[producto.sku] = cls(producto, ctx, categorias, ultimas)
        return indice

    def complementos(self) -> tuple[str, ...]:
        """SKU que este producto declara como complemento, en el orden de sus
        etiquetas (sección 3.5).

        Este método existe porque la modalidad interactiva necesitó un hecho
        nuevo del producto: es exactamente la limitación documentada junto a
        las reglas por defecto (una regla sobre otra etiqueta obliga a agregar
        un método a `Candidato`). Se expone el hecho, no las etiquetas crudas.
        """
        skus = []
        for etiqueta in self._producto.etiquetas:
            if etiqueta.startswith(PREFIJO_COMPLEMENTO):
                skus.append(etiqueta[len(PREFIJO_COMPLEMENTO):])
        return tuple(skus)

    def cantidad_sugerida(self) -> int:
        """Paso 4: cantidad de la última compra, limitada al stock, si es de
        reposición; en cualquier otro caso, 1."""
        if self.es_reposicion():
            return min(self._cantidad_ultima_compra, self._producto.stock)
        return 1

    # ---- puntuación (paso 3) y explicación (paso 6) -----------------------

    def puntuar(self, criterios_base: tuple[Criterio, ...], modificadores: tuple[Criterio, ...]) -> None:
        """Calcula el puntaje y el motivo enviando mensajes a los criterios.

        El candidato no sabe qué criterios existen ni cuántos puntos da cada
        uno: recibe las dos listas y a todos les envía el mismo mensaje
        (`puntos`, `fragmento`). Ese es el polimorfismo que reemplaza a la
        cadena "si vencido +40, si próximo +20...".

        La regla de las dos etapas sí vive aquí, porque no pertenece a ningún
        criterio en particular sino a cómo se combinan:
          1. Si el puntaje base es 0, queda fuera y los modificadores no se miran.
          2. Si el puntaje final es menor o igual a 0, queda fuera.
        "Quedar fuera" se representa con puntaje 0 y motivo vacío.
        """
        self._puntaje = 0
        self._motivo = ""

        base = 0
        for criterio in criterios_base:
            base += criterio.puntos(self)
        if base == 0:
            return

        final = base
        for criterio in modificadores:
            final += criterio.puntos(self)
        if final <= 0:
            return

        # Paso 6: cada regla aporta su fragmento. El orden de las listas
        # (primero los de base, luego los modificadores) es el orden de los
        # textos que fija la especificación.
        fragmentos = []
        for criterio in criterios_base + modificadores:
            fragmento = criterio.fragmento(self)
            if fragmento is not None:
                fragmentos.append(fragmento)

        self._puntaje = final
        self._motivo = SEPARADOR_MOTIVO.join(fragmentos)

    @property
    def puntaje(self) -> int:
        """Puntaje final; 0 si el candidato quedó fuera o aún no se puntuó."""
        return self._puntaje

    @property
    def motivo(self) -> str:
        return self._motivo

    def sobrevive(self) -> bool:
        """Sigue en carrera después de la puntuación."""
        return self._puntaje > 0

    def clave_de_orden(self) -> tuple[int, int, str]:
        """Orden del paso 4: puntaje descendente, precio ascendente, SKU ascendente.

        El puntaje va con signo negativo para que un orden ascendente de la
        tupla lo deje de mayor a menor. Como el SKU es único (regla B), el
        orden es total y no depende del orden del catálogo.
        """
        return (-self._puntaje, self._producto.precio, self._producto.sku)


# --------------------------------------------------------------------------
# Paso 1 — Disparadores
# --------------------------------------------------------------------------

class Disparador(ABC):
    """Una vía por la que el carrito puede dispararse.

    Todas responden al mismo mensaje, `aplica(candidatos)`. Quien pregunta no
    sabe si habla con la vía por estado o con la vía por evento: eso lo decide
    el enlace dinámico. Agregar una vía nueva es agregar una subclase.

    La clase base fija lo que las vías tienen en común (basta UN candidato que
    la active) y deja a cada subclase lo único que cambia: qué candidato la
    activa. Los candidatos ya son solo productos disponibles, tal como exige
    el paso 1.
    """

    def aplica(self, candidatos: list[Candidato]) -> bool:
        for candidato in candidatos:
            if self._lo_activa(candidato):
                return True
        return False

    @abstractmethod
    def _lo_activa(self, candidato: Candidato) -> bool:
        """Indica si este candidato, por sí solo, dispara el carrito."""


class DisparadorPorEstado(Disparador):
    """Dispara si existe un producto disponible y vencido.

    Un producto "próximo" no dispara por sí solo: por eso se pregunta
    `es_vencido()` y no `es_reposicion()`.
    """

    def _lo_activa(self, candidato: Candidato) -> bool:
        return candidato.es_vencido()


class DisparadorPorEvento(Disparador):
    """Dispara si hay evento y existe un producto disponible de ese evento."""

    def _lo_activa(self, candidato: Candidato) -> bool:
        return candidato.es_de_evento()


# --------------------------------------------------------------------------
# Paso 3 — Criterios de puntuación (y fragmentos del paso 6)
# --------------------------------------------------------------------------

class Criterio(ABC):
    """Una regla de puntuación: da puntos y, si corresponde, explica por qué.

    Responde a dos mensajes: `puntos(candidato)` y `fragmento(candidato)`. La
    clase base fija el esqueleto, que es igual para todos (si la condición se
    cumple, entrega sus puntos y su texto; si no, 0 y nada), y cada subclase
    aporta solo lo propio: cuántos puntos vale, cuándo se cumple y qué texto
    aporta al motivo.

    Los criterios de puntaje base y los modificadores son la misma clase de
    objeto. Lo que los distingue es en qué lista se entregan a
    `Candidato.puntuar`, no su tipo.
    """

    # Puntos que entrega el criterio cuando se cumple. Cada subclase los define.
    PUNTOS = 0

    def puntos(self, candidato: Candidato) -> int:
        if self.se_cumple(candidato):
            return self.PUNTOS
        return 0

    def fragmento(self, candidato: Candidato) -> str | None:
        """Texto para el motivo, o None si el criterio no se cumple o no explica.

        Se devuelve None y no "" para no confundir "no hay fragmento" con un
        fragmento legítimo que termine vacío (por ejemplo, el evento "").
        """
        if self.se_cumple(candidato):
            return self._texto(candidato)
        return None

    @abstractmethod
    def se_cumple(self, candidato: Candidato) -> bool:
        """Indica si el criterio aplica a este candidato."""

    def _texto(self, candidato: Candidato) -> str | None:
        """Texto exacto del paso 6. Por defecto el criterio no explica nada;
        las subclases que sí tienen texto lo redefinen."""
        return None


class CriterioVencido(Criterio):
    """Puntaje base: recurrente con el ciclo de recompra vencido."""

    PUNTOS = 40

    def se_cumple(self, candidato: Candidato) -> bool:
        return candidato.es_vencido()

    def _texto(self, candidato: Candidato) -> str:
        return f"reposición: última compra hace {candidato.dias} días"


class CriterioProximo(Criterio):
    """Puntaje base: recurrente próximo a vencer."""

    PUNTOS = 20

    def se_cumple(self, candidato: Candidato) -> bool:
        return candidato.es_proximo()

    def _texto(self, candidato: Candidato) -> str:
        return f"reposición próxima: última compra hace {candidato.dias} días"


class CriterioEvento(Criterio):
    """Puntaje base: producto etiquetado para el evento del contexto."""

    PUNTOS = 25

    def se_cumple(self, candidato: Candidato) -> bool:
        return candidato.es_de_evento()

    def _texto(self, candidato: Candidato) -> str:
        return f"evento: {candidato.evento}"


class CriterioAfinidad(Criterio):
    """Puntaje base: su categoría está entre las del historial del cliente."""

    PUNTOS = 15

    def se_cumple(self, candidato: Candidato) -> bool:
        return candidato.es_afin()

    def _texto(self, candidato: Candidato) -> str:
        return f"afín a tu historial: {candidato.categoria}"


class ModificadorStockBajo(Criterio):
    """Modificador: quedan pocas unidades.

    Es modificador y no criterio base a propósito: si fuera una razón propia,
    cualquier producto escaso entraría al carrito aunque no tenga relación con
    el cliente.
    """

    PUNTOS = 10

    def se_cumple(self, candidato: Candidato) -> bool:
        return candidato.tiene_stock_bajo()

    def _texto(self, candidato: Candidato) -> str:
        return f"últimas unidades: quedan {candidato.stock}"


class ModificadorRecencia(Criterio):
    """Modificador: penaliza repetir algo que el cliente compró hace poco.

    No redefine `_texto`: la especificación no le asigna ningún texto en el
    motivo, así que hereda el comportamiento por defecto (sin fragmento).
    """

    PUNTOS = -20

    def se_cumple(self, candidato: Candidato) -> bool:
        return candidato.comprado_recientemente()


# --------------------------------------------------------------------------
# Carrito en construcción: el estado mutable de la selección y las promociones
# --------------------------------------------------------------------------

class CarritoEnConstruccion:
    """El carrito mientras se arma. Es el único dueño del estado que cambia
    durante la selección y las promociones. (El otro estado mutable del
    archivo es el puntaje y el motivo de cada `Candidato`.)

    Qué encapsula: las líneas, el subtotal, el contador de líneas por
    categoría, el descuento acumulado y los nombres de las promociones. Son
    atributos privados por convención (el guion bajo inicial; Python no lo
    impide por la fuerza) y ningún código del módulo los toca desde afuera:
    solo cambian con `agregar` y con `registrar_descuento`. Por eso el objeto
    puede garantizar que:

      - no hay SKU repetidos;
      - el subtotal es siempre la suma de precio × cantidad de sus líneas;
      - el contador por categoría coincide con las líneas;
      - cada descuento queda registrado junto con el nombre de su promoción;
      - no se agregan líneas después del primer descuento, porque las
        promociones se calculan sobre las líneas ya definidas;
      - el total es siempre subtotal − descuento.

    Lo que NO garantiza son los topes de ítems, de categoría y de presupuesto:
    esos son reglas del negocio y viven en las `Restriccion`. El carrito solo
    responde las consultas que ellas necesitan.
    """

    def __init__(self) -> None:
        self._lineas: list[tuple[Candidato, int]] = []
        self._skus: set[str] = set()
        self._subtotal = 0
        self._lineas_por_categoria: dict[str, int] = {}
        self._descuento = 0
        self._promociones: list[str] = []

    # ---- consultas ---------------------------------------------------------

    def cantidad_de_lineas(self) -> int:
        return len(self._lineas)

    def lineas_en(self, categoria: str) -> int:
        """Cuántas líneas hay de esa categoría (0 si no hay ninguna)."""
        return self._lineas_por_categoria.get(categoria, 0)

    def subtotal(self) -> int:
        return self._subtotal

    def neto(self) -> int:
        """Subtotal menos el descuento acumulado hasta este momento."""
        return self._subtotal - self._descuento

    def lineas(self) -> tuple[tuple[Candidato, int], ...]:
        """Las líneas como pares (candidato, cantidad), en el orden en que
        entraron. Se entrega una tupla para que quien las lea no pueda alterar
        la lista interna.

        Limitación conocida: los candidatos de la tupla son los mismos objetos
        que guarda el carrito, y un `Candidato` puede volver a puntuarse. Quien
        reciba las líneas no debe enviarles `puntuar`; ninguna regla lo hace."""
        return tuple(self._lineas)

    # ---- cambios de estado -------------------------------------------------

    def agregar(self, candidato: Candidato, cantidad: int) -> None:
        """Agrega una línea y actualiza subtotal y contador en un solo lugar.

        Los dos `raise` de este método (y el tercero, en `registrar_descuento`)
        no son reglas del negocio: detectan un error de programación de quien
        use el carrito, y protegen las invariantes. Con las reglas por defecto
        ninguno se activa.
        """
        if candidato.sku in self._skus:
            raise ValueError(f"el SKU {candidato.sku} ya está en el carrito")
        if self._promociones:
            raise ValueError("no se pueden agregar líneas después de aplicar promociones")
        self._lineas.append((candidato, cantidad))
        self._skus.add(candidato.sku)
        self._subtotal += candidato.precio * cantidad
        self._lineas_por_categoria[candidato.categoria] = self.lineas_en(candidato.categoria) + 1

    def registrar_descuento(self, nombre: str, monto: int) -> None:
        """Acumula un descuento y anota la promoción que lo otorgó.

        El nombre se anota aunque el monto sea 0 (decisión G): lo que decide
        si una promoción se aplicó es su condición, no el monto.
        """
        if monto < 0:
            raise ValueError("un descuento no puede ser negativo")
        self._descuento += monto
        self._promociones.append(nombre)

    # ---- resultado ---------------------------------------------------------

    def cerrar(self) -> ResultadoCarrito:
        """Convierte el estado interno en el `ResultadoCarrito` inmutable.

        Si no quedó ninguna línea devuelve NO_DISPARADO (paso 4.3). El motivo
        de cada línea es el que el candidato obtuvo al puntuarse (paso 6). El
        resultado usa tuplas, como exige el contrato de modelos.py.
        """
        if not self._lineas:
            return NO_DISPARADO
        lineas = []
        for candidato, cantidad in self._lineas:
            lineas.append(LineaCarrito(candidato.sku, cantidad, candidato.precio, candidato.motivo))
        return ResultadoCarrito(
            disparado=True,
            lineas=tuple(lineas),
            subtotal=self._subtotal,
            descuento=self._descuento,
            total=self._subtotal - self._descuento,
            promociones=tuple(self._promociones),
        )


# --------------------------------------------------------------------------
# Paso 4 — Restricciones de la selección
# --------------------------------------------------------------------------

class Restriccion(ABC):
    """Un tope que el carrito debe respetar al agregar una línea.

    Todas responden al mismo mensaje, `permite(...)`, consultando al carrito.
    El atributo `corta` dice qué pasa cuando la restricción NO permite:

      corta = False   se SALTA ese candidato y se sigue con el siguiente;
      corta = True    se TERMINA el recorrido completo.

    Así, quien recorre los candidatos no necesita saber qué restricción falló:
    le pregunta a la propia restricción qué hacer. El valor por defecto es
    saltar, porque es lo que hacen dos de las tres.

    Las restricciones no guardan estado: los topes vienen en el `Contexto`,
    que se recibe en el mensaje. Por eso el mismo objeto sirve para cualquier
    llamada y puede estar en una tupla por defecto del módulo.

    No todas las subclases usan todos los argumentos (el tope de ítems no mira
    al candidato ni la cantidad; el de categoría no mira la cantidad). Se
    reciben igual porque la firma es la interfaz común: quien envía el mensaje
    no sabe qué restricción lo recibe.
    """

    corta = False

    @abstractmethod
    def permite(self, carrito: CarritoEnConstruccion, candidato: Candidato,
                cantidad: int, ctx: Contexto) -> bool:
        """Indica si el candidato puede entrar al carrito con esa cantidad."""


class TopeDeItems(Restriccion):
    """No más de `ctx.max_items` líneas. Es la única que TERMINA el recorrido:
    con el carrito lleno ya no puede entrar ningún otro candidato."""

    corta = True

    def permite(self, carrito: CarritoEnConstruccion, candidato: Candidato,
                cantidad: int, ctx: Contexto) -> bool:
        return carrito.cantidad_de_lineas() < ctx.max_items


class TopePorCategoria(Restriccion):
    """No más de `ctx.max_por_categoria` líneas de una misma categoría. Salta:
    un candidato de otra categoría todavía puede entrar."""

    def permite(self, carrito: CarritoEnConstruccion, candidato: Candidato,
                cantidad: int, ctx: Contexto) -> bool:
        return carrito.lineas_en(candidato.categoria) < ctx.max_por_categoria


class TopeDePresupuesto(Restriccion):
    """El subtotal no puede superar el presupuesto del cliente. Salta y no
    corta: un producto más barato que venga después todavía puede caber.

    La comparación es `<=`: un subtotal exactamente igual al presupuesto entra.
    """

    def permite(self, carrito: CarritoEnConstruccion, candidato: Candidato,
                cantidad: int, ctx: Contexto) -> bool:
        return carrito.subtotal() + candidato.precio * cantidad <= ctx.cliente.presupuesto


# --------------------------------------------------------------------------
# Paso 5 — Promociones
# --------------------------------------------------------------------------

class Promocion(ABC):
    """Un descuento que puede aplicarse al carrito ya seleccionado.

    Todas responden al mismo mensaje, `aplicar(carrito)`. La clase base fija
    el esqueleto y con él la decisión G: si la CONDICIÓN se cumple, la
    promoción se registra con su nombre, aunque el descuento resulte 0. Cada
    subclase aporta solo su condición (`se_cumple`) y su monto (`descuento`).

    Agregar una promoción nueva es escribir una subclase y sumarla a una tupla
    de promociones (la de PROMOCIONES o una propia que se entrega al
    `ArmadorDeCarrito`); ninguna clase existente se edita, siempre que la
    promoción use consultas que el carrito y el candidato ya responden.
    """

    def __init__(self, nombre: str) -> None:
        self._nombre = nombre

    def aplicar(self, carrito: CarritoEnConstruccion) -> None:
        if self.se_cumple(carrito):
            carrito.registrar_descuento(self._nombre, self.descuento(carrito))

    @abstractmethod
    def se_cumple(self, carrito: CarritoEnConstruccion) -> bool:
        """Condición de la promoción."""

    @abstractmethod
    def descuento(self, carrito: CarritoEnConstruccion) -> int:
        """Monto a descontar. Solo se pide cuando la condición se cumple."""


class PromocionPorGrupo(Promocion):
    """Porcentaje sobre el subtotal de un GRUPO de líneas del carrito.

    Sigue siendo abstracta: reúne lo que comparten el pack de reposición y el
    descuento por evento (contar las líneas del grupo, sumar sus importes y
    aplicar el porcentaje) y deja a cada subclase una sola pregunta: qué
    candidato pertenece al grupo.

    Decisión D: el porcentaje se calcula UNA sola vez sobre la suma del grupo,
    con división entera, y no línea por línea.

    Cada promoción decide la pertenencia por su cuenta, así que una misma
    línea puede estar en dos grupos y recibir ambos descuentos.
    """

    def __init__(self, nombre: str, porcentaje: int, minimo_lineas: int) -> None:
        super().__init__(nombre)
        self._porcentaje = porcentaje
        self._minimo_lineas = minimo_lineas

    @abstractmethod
    def pertenece(self, candidato: Candidato) -> bool:
        """Indica si la línea de este candidato es parte del grupo."""

    def se_cumple(self, carrito: CarritoEnConstruccion) -> bool:
        lineas_del_grupo = 0
        for candidato, _cantidad in carrito.lineas():
            if self.pertenece(candidato):
                lineas_del_grupo += 1
        return lineas_del_grupo >= self._minimo_lineas

    def descuento(self, carrito: CarritoEnConstruccion) -> int:
        subtotal_del_grupo = 0
        for candidato, cantidad in carrito.lineas():
            if self.pertenece(candidato):
                subtotal_del_grupo += candidato.precio * cantidad
        return subtotal_del_grupo * self._porcentaje // 100


class PackReposicion(PromocionPorGrupo):
    """PCT_PACK % sobre las líneas de reposición, si hay al menos 2."""

    def __init__(self) -> None:
        super().__init__("pack-reposicion", PCT_PACK, 2)

    def pertenece(self, candidato: Candidato) -> bool:
        return candidato.es_reposicion()


class DescuentoEvento(PromocionPorGrupo):
    """PCT_EVENTO % sobre las líneas del evento, si hay al menos 1.

    "Hay evento" ya está contenido en `es_de_evento()`: sin evento ningún
    candidato pertenece al grupo y la condición no se cumple.
    """

    def __init__(self) -> None:
        super().__init__("descuento-evento", PCT_EVENTO, 1)

    def pertenece(self, candidato: Candidato) -> bool:
        return candidato.es_de_evento()


class EnvioGratis(Promocion):
    """Descuento fijo cuando el neto alcanza un umbral.

    Mide `carrito.neto()`, es decir, el subtotal menos los descuentos YA
    registrados. Por eso depende de las promociones anteriores y debe ir
    después de ellas en la tupla PROMOCIONES.

    El umbral y el monto se reciben al construir: un envío gratis con otros
    valores es otra instancia, sin escribir una clase nueva.
    """

    def __init__(self, umbral: int = UMBRAL_ENVIO, monto: int = DESCUENTO_ENVIO,
                 nombre: str = "envio-gratis") -> None:
        super().__init__(nombre)
        self._umbral = umbral
        self._monto = monto

    def se_cumple(self, carrito: CarritoEnConstruccion) -> bool:
        return carrito.neto() >= self._umbral

    def descuento(self, carrito: CarritoEnConstruccion) -> int:
        return self._monto


# --------------------------------------------------------------------------
# Coordinación de los seis pasos
# --------------------------------------------------------------------------

class ArmadorDeCarrito:
    """Coordina los seis pasos con las reglas que recibe al construirse.

    Qué encapsula: las listas ORDENADAS de reglas. Qué hace: recorrerlas y
    enviar mensajes. Qué no contiene: ninguna regla. Aquí no hay umbrales,
    puntajes, textos ni descuentos; cada uno está en el objeto que le
    corresponde. Por eso esta clase no es "todo el procedimiento con self
    delante": si mañana cambia una regla, este código no se toca.

    Recibir las reglas en el constructor (en vez de crearlas adentro) permite
    armar un carrito con otro conjunto de reglas sin editar la clase.
    """

    def __init__(self, disparadores: tuple[Disparador, ...],
                 criterios_base: tuple[Criterio, ...],
                 modificadores: tuple[Criterio, ...],
                 restricciones: tuple[Restriccion, ...],
                 promociones: tuple[Promocion, ...]) -> None:
        self._disparadores = disparadores
        self._criterios_base = criterios_base
        self._modificadores = modificadores
        self._restricciones = restricciones
        self._promociones = promociones

    def armar(self, ctx: Contexto) -> ResultadoCarrito:
        # Paso 2: los candidatos se crean antes de evaluar el paso 1 porque los
        # disparadores preguntan justamente por productos disponibles; el
        # resultado es el mismo que en el orden de la especificación.
        candidatos = Candidato.desde_contexto(ctx)
        if not self._se_dispara(candidatos):                # paso 1
            return NO_DISPARADO
        ordenados = self._puntuar_y_ordenar(candidatos)     # pasos 3 y 4.1 (y motivo, paso 6)
        carrito = CarritoEnConstruccion()
        self._seleccionar(ordenados, carrito, ctx)          # paso 4
        for promocion in self._promociones:                 # paso 5, en orden
            promocion.aplicar(carrito)
        return carrito.cerrar()                             # NO_DISPARADO si quedó vacío

    def _se_dispara(self, candidatos: list[Candidato]) -> bool:
        """Paso 1: basta que UNA vía aplique."""
        for disparador in self._disparadores:
            if disparador.aplica(candidatos):
                return True
        return False

    def _puntuar_y_ordenar(self, candidatos: list[Candidato]) -> list[Candidato]:
        """Paso 3: cada candidato se puntúa y solo siguen los que sobreviven.
        Paso 4.1: se ordenan por puntaje descendente, precio y SKU ascendentes."""
        puntuados = []
        for candidato in candidatos:
            candidato.puntuar(self._criterios_base, self._modificadores)
            if candidato.sobrevive():
                puntuados.append(candidato)
        puntuados.sort(key=Candidato.clave_de_orden)
        return puntuados

    def _seleccionar(self, ordenados: list[Candidato], carrito: CarritoEnConstruccion,
                     ctx: Contexto) -> None:
        """Paso 4.2: recorre los candidatos y agrega los que todas las
        restricciones permiten.

        La especificación calcula la cantidad después de revisar el tope de
        ítems; aquí se pide antes porque es una consulta sin efectos y así
        todas las restricciones reciben el mismo mensaje.
        """
        for candidato in ordenados:
            cantidad = candidato.cantidad_sugerida()
            rechazo = self._primera_que_rechaza(carrito, candidato, cantidad, ctx)
            if rechazo is None:
                carrito.agregar(candidato, cantidad)
            elif rechazo.corta:
                break
            # Si la restricción no corta, el candidato se salta y se sigue.

    def _primera_que_rechaza(self, carrito: CarritoEnConstruccion, candidato: Candidato,
                             cantidad: int, ctx: Contexto) -> Restriccion | None:
        """La primera restricción, en orden, que no permite al candidato; None
        si todas lo permiten."""
        for restriccion in self._restricciones:
            if not restriccion.permite(carrito, candidato, cantidad, ctx):
                return restriccion
        return None


# --------------------------------------------------------------------------
# Reglas por defecto
# --------------------------------------------------------------------------
# El ORDEN de estas tuplas es parte de la regla: el de los criterios es el orden
# de los textos del motivo (paso 6); el de las restricciones, el del paso 4; el
# de las promociones, el del paso 5. Agregar una regla nueva consiste en
# escribir su clase y sumar una línea aquí, sin editar las clases existentes.
# Límite de esa afirmación: vale mientras la regla use hechos que `Candidato`
# ya responde. Una regla que necesite un hecho nuevo (por ejemplo, otra
# etiqueta del producto, que `Candidato` no expone) obliga a agregarle un
# método a `Candidato`.
# Los objetos no cambian después de crearse, así que pueden compartirse entre
# llamadas.

DISPARADORES: tuple[Disparador, ...] = (
    DisparadorPorEstado(),
    DisparadorPorEvento(),
)

CRITERIOS_BASE: tuple[Criterio, ...] = (
    CriterioVencido(),
    CriterioProximo(),
    CriterioEvento(),
    CriterioAfinidad(),
)

MODIFICADORES: tuple[Criterio, ...] = (
    ModificadorStockBajo(),
    ModificadorRecencia(),
)

RESTRICCIONES: tuple[Restriccion, ...] = (
    TopeDeItems(),
    TopePorCategoria(),
    TopeDePresupuesto(),
)

PROMOCIONES: tuple[Promocion, ...] = (
    PackReposicion(),
    DescuentoEvento(),
    EnvioGratis(),      # última: mide el neto después de las dos anteriores
)


# --------------------------------------------------------------------------
# Punto de entrada
# --------------------------------------------------------------------------

def armar_carrito(ctx: Contexto) -> ResultadoCarrito:
    """Punto de entrada. Misma firma en los tres paradigmas.

    Solo crea el armador con las reglas por defecto y le envía el mensaje.
    """
    armador = ArmadorDeCarrito(DISPARADORES, CRITERIOS_BASE, MODIFICADORES,
                               RESTRICCIONES, PROMOCIONES)
    return armador.armar(ctx)


# ==========================================================================
# Modalidad interactiva: ajustar la propuesta (docs/especificacion_interactiva_v2.md)
# ==========================================================================
# Todo lo que sigue es nuevo. Las clases de arriba no cambian su lógica: se
# reutilizan por herencia (`CarritoEnConstruccion`), por composición (las
# `Restriccion` del paso 4) y tal cual (las `Promocion` del paso 5).


# --------------------------------------------------------------------------
# El carrito que se ajusta
# --------------------------------------------------------------------------

class CarritoEnAjuste(CarritoEnConstruccion):
    """El carrito de la propuesta, que el cliente puede seguir modificando.

    Por qué HEREDA de `CarritoEnConstruccion`: un carrito en ajuste es un
    carrito en construcción que además permite quitar líneas, cambiar
    cantidades y recordar qué sugerencias se descartaron. Al heredar recibe
    sin copiarlas las consultas que usan las restricciones (`subtotal`,
    `lineas_en`, `cantidad_de_lineas`) y las que usan las promociones
    (`lineas`, `neto`, `registrar_descuento`). Por eso las tres `Promocion`
    existentes se le aplican sin cambiar una línea (sección 3.4).

    Qué agrega al estado heredado:
      - el motivo de cada línea, que aquí no sale del candidato: el de la
        propuesta se conserva y el de una línea agregada es
        "agregado por el cliente" o "complemento de {origen}" (decisión R);
      - los SKU descartados (sección 3.6).

    Costo de la herencia, dicho sin rodeos: `quitar` y `cambiar_cantidad`
    modifican atributos que define la clase base (`_lineas`, `_subtotal`...).
    Es el acceso "protegido" habitual entre una clase y su subclase, pero
    significa que las invariantes de `CarritoEnConstruccion` las mantienen
    ahora dos clases, no una. Estos dos métodos actualizan todo lo que
    `agregar` actualiza, en sentido inverso, para conservarlas.
    """

    def __init__(self) -> None:
        super().__init__()
        self._motivos: dict[str, str] = {}
        self._descartados: set[str] = set()

    @classmethod
    def desde_propuesta(cls, propuesta: ResultadoCarrito,
                        candidatos: dict[str, Candidato]) -> CarritoEnAjuste:
        """Las líneas de la propuesta, en su orden y con su motivo.

        Si la propuesta es NO_DISPARADO no tiene líneas y el carrito empieza
        vacío (decisión Q). El precio de cada línea es el del catálogo, que por
        la precondición N es el mismo `precio_unitario` de la propuesta.
        """
        carrito = cls()
        for linea in propuesta.lineas:
            carrito.agregar(candidatos[linea.sku], linea.cantidad, linea.motivo)
        return carrito

    # ---- consultas ---------------------------------------------------------

    def contiene(self, sku: str) -> bool:
        return sku in self._skus

    def cantidad_de(self, sku: str) -> int:
        """Unidades del SKU en el carrito; 0 si no está."""
        for candidato, cantidad in self._lineas:
            if candidato.sku == sku:
                return cantidad
        return 0

    def candidato_de(self, sku: str) -> Candidato:
        return self._lineas[self._posicion_de(sku)][0]

    def primera_que_pide(self, sku: str) -> str | None:
        """SKU de la PRIMERA línea, en el orden actual, que declara a `sku` como
        complemento; None si ninguna lo pide (sección 3.3, paso 8)."""
        for candidato, _cantidad in self._lineas:
            if sku in candidato.complementos():
                return candidato.sku
        return None

    def fue_descartado(self, sku: str) -> bool:
        return sku in self._descartados

    # ---- cambios de estado -------------------------------------------------

    def agregar(self, candidato: Candidato, cantidad: int, motivo: str | None = None) -> None:
        """Agrega una línea al final, con su motivo.

        Redefine el método heredado sin cambiar lo que hace: delega en él
        (que protege SKU repetidos, subtotal y contador) y además guarda el
        motivo. Sin motivo usa el del candidato, igual que la clase base, de
        modo que un `CarritoEnAjuste` sirve donde se espera la clase base.
        """
        super().agregar(candidato, cantidad)
        self._motivos[candidato.sku] = candidato.motivo if motivo is None else motivo

    def quitar(self, sku: str) -> None:
        """Saca la línea; las demás conservan su orden (sección 3.1)."""
        self._exigir_sin_promociones()
        candidato, cantidad = self._lineas.pop(self._posicion_de(sku))
        self._skus.discard(sku)
        self._subtotal -= candidato.precio * cantidad
        self._lineas_por_categoria[candidato.categoria] -= 1
        del self._motivos[sku]

    def cambiar_cantidad(self, sku: str, cantidad: int) -> None:
        """Deja la línea con la cantidad nueva, en el mismo lugar (sección 3.2)."""
        self._exigir_sin_promociones()
        posicion = self._posicion_de(sku)
        candidato, anterior = self._lineas[posicion]
        self._lineas[posicion] = (candidato, cantidad)
        self._subtotal += candidato.precio * (cantidad - anterior)

    def descartar(self, sku: str) -> None:
        """Marca el SKU para que no se sugiera (sección 3.6). No cambia líneas."""
        self._descartados.add(sku)

    def _posicion_de(self, sku: str) -> int:
        """Dónde está la línea del SKU. Que no esté es un error de programación:
        las acciones comprueban antes que la línea exista."""
        for posicion, (candidato, _cantidad) in enumerate(self._lineas):
            if candidato.sku == sku:
                return posicion
        raise ValueError(f"el SKU {sku} no está en el carrito")

    def _exigir_sin_promociones(self) -> None:
        """La misma guarda que `agregar` de la clase base: las promociones se
        calculan sobre las líneas definitivas."""
        if self._promociones:
            raise ValueError("no se pueden modificar líneas después de aplicar promociones")

    # ---- resultado ---------------------------------------------------------

    def cerrar(self) -> ResultadoCarrito:
        """Como el `cerrar` heredado, pero con el motivo guardado de cada línea.

        Es la parte duplicada del diseño: la clase base toma el motivo del
        candidato (el que obtuvo al puntuarse) y aquí hay que conservar el de
        la propuesta o el del cliente. Si no queda ninguna línea, NO_DISPARADO
        (sección 3.4); si queda alguna, el carrito está disparado aunque la
        propuesta no lo estuviera.
        """
        if not self._lineas:
            return NO_DISPARADO
        lineas = []
        for candidato, cantidad in self._lineas:
            lineas.append(LineaCarrito(candidato.sku, cantidad, candidato.precio,
                                       self._motivos[candidato.sku]))
        return ResultadoCarrito(
            disparado=True,
            lineas=tuple(lineas),
            subtotal=self._subtotal,
            descuento=self._descuento,
            total=self._subtotal - self._descuento,
            promociones=tuple(self._promociones),
        )


# --------------------------------------------------------------------------
# Comprobaciones de `agregar` y `cambiar` (secciones 3.2 y 3.3)
# --------------------------------------------------------------------------

class Comprobacion(ABC):
    """Una condición que un ajuste debe cumplir antes de aplicarse.

    Todas responden al mismo mensaje, `rechazo(...)`: None si el ajuste la
    cumple, o el texto del rechazo SIN el prefijo "{acción} {sku}: ", que
    pone la acción. Así la misma comprobación sirve a `agregar`, a `cambiar`
    y a las sugerencias.

    `cantidad` es siempre la cantidad que la línea TENDRÍA: la pedida al
    agregar, la nueva al cambiar, 1 al evaluar una sugerencia.
    """

    @abstractmethod
    def rechazo(self, carrito: CarritoEnAjuste, candidato: Candidato,
                cantidad: int, ctx: Contexto) -> str | None:
        """Texto del rechazo, o None si el ajuste cumple la comprobación."""


class CantidadPositiva(Comprobacion):
    """La cantidad debe ser al menos 1 (3.2 paso 2 y 3.3 paso 3)."""

    def rechazo(self, carrito: CarritoEnAjuste, candidato: Candidato,
                cantidad: int, ctx: Contexto) -> str | None:
        if cantidad < 1:
            return "la cantidad debe ser al menos 1"
        return None


class CantidadEnStock(Comprobacion):
    """La cantidad no puede superar el stock del catálogo (3.2 paso 3 y 3.3
    paso 4). Un producto sin stock se rechaza aquí."""

    def rechazo(self, carrito: CarritoEnAjuste, candidato: Candidato,
                cantidad: int, ctx: Contexto) -> str | None:
        if cantidad > candidato.stock:
            return f"la cantidad {cantidad} supera el stock ({candidato.stock})"
        return None


class CumpleTope(Comprobacion):
    """Una `Restriccion` del paso 4, usada como comprobación de un ajuste.

    Por qué COMPOSICIÓN y no herencia: la restricción ya sabe decidir si algo
    cabe (`permite`), pero no sabe explicar un rechazo, y no se modifica. Este
    objeto la contiene, le envía el mismo mensaje que le envía el armador y,
    si no permite, arma el texto con la plantilla que recibió. Así los topes
    de ítems, de categoría y de presupuesto están escritos una sola vez para
    el carrito automático y para el interactivo.

    A la restricción se le pasan las unidades que SE SUMAN: al agregar, toda
    la cantidad; al cambiar, la diferencia con la cantidad actual. Con eso
    `TopeDePresupuesto` calcula "subtotal + precio × unidades", que es el
    subtotal resultante en los dos casos. Las otras dos restricciones no
    miran la cantidad.

    La plantilla puede usar: {max_items}, {max_por_categoria}, {categoria},
    {nuevo} (el subtotal resultante) y {presupuesto}.
    """

    def __init__(self, restriccion: Restriccion, plantilla: str) -> None:
        self._restriccion = restriccion
        self._plantilla = plantilla

    def rechazo(self, carrito: CarritoEnAjuste, candidato: Candidato,
                cantidad: int, ctx: Contexto) -> str | None:
        unidades = cantidad - carrito.cantidad_de(candidato.sku)
        if self._restriccion.permite(carrito, candidato, unidades, ctx):
            return None
        return self._plantilla.format(
            max_items=ctx.max_items,
            max_por_categoria=ctx.max_por_categoria,
            categoria=candidato.categoria,
            nuevo=carrito.subtotal() + candidato.precio * unidades,
            presupuesto=ctx.cliente.presupuesto,
        )


# --------------------------------------------------------------------------
# Acciones del cliente (secciones 3.1 a 3.3 y 3.6)
# --------------------------------------------------------------------------

class Accion(ABC):
    """Lo que el cliente puede hacer con un ajuste.

    Todas responden al mismo mensaje, `aplicar(...)`: aplican el ajuste y
    devuelven None, o lo rechazan entero (sin cambiar nada) y devuelven el
    texto del rechazo. Quien procesa la lista de ajustes no sabe qué acción
    tiene delante. Agregar una acción nueva es escribir una subclase y darla
    a un `AjustadorDeCarrito`; ninguna acción existente se edita.

    La clase base pone el prefijo "{acción} {sku}: " a cualquier rechazo, para
    que ninguna subclase pueda escribirlo distinto, y ofrece a las subclases
    el recorrido de sus comprobaciones en orden.
    """

    def aplicar(self, carrito: CarritoEnAjuste, ajuste: Ajuste,
                candidatos: dict[str, Candidato], ctx: Contexto) -> str | None:
        texto = self._ejecutar(carrito, ajuste, candidatos, ctx)
        if texto is None:
            return None
        return f"{ajuste.accion} {ajuste.sku}: {texto}"

    @abstractmethod
    def _ejecutar(self, carrito: CarritoEnAjuste, ajuste: Ajuste,
                  candidatos: dict[str, Candidato], ctx: Contexto) -> str | None:
        """Aplica el ajuste, o devuelve el texto del rechazo sin el prefijo.
        Si lo rechaza, no debe haber cambiado nada."""

    @staticmethod
    def _primer_rechazo(comprobaciones: tuple[Comprobacion, ...], carrito: CarritoEnAjuste,
                        candidato: Candidato, cantidad: int, ctx: Contexto) -> str | None:
        """La primera comprobación, en orden, que rechaza; None si ninguna."""
        for comprobacion in comprobaciones:
            texto = comprobacion.rechazo(carrito, candidato, cantidad, ctx)
            if texto is not None:
                return texto
        return None


class Quitar(Accion):
    """Sección 3.1: saca la línea si está."""

    def _ejecutar(self, carrito: CarritoEnAjuste, ajuste: Ajuste,
                  candidatos: dict[str, Candidato], ctx: Contexto) -> str | None:
        if not carrito.contiene(ajuste.sku):
            return "el producto no está en el carrito"
        carrito.quitar(ajuste.sku)
        return None


class Cambiar(Accion):
    """Sección 3.2: deja la línea con otra cantidad.

    La comprobación 1 (que la línea exista) va aquí y no como `Comprobacion`:
    sin línea no hay candidato sobre el cual preguntar. Las demás las recibe
    en orden al construirse.
    """

    def __init__(self, comprobaciones: tuple[Comprobacion, ...]) -> None:
        self._comprobaciones = comprobaciones

    def _ejecutar(self, carrito: CarritoEnAjuste, ajuste: Ajuste,
                  candidatos: dict[str, Candidato], ctx: Contexto) -> str | None:
        if not carrito.contiene(ajuste.sku):
            return "el producto no está en el carrito"
        candidato = carrito.candidato_de(ajuste.sku)
        texto = self._primer_rechazo(self._comprobaciones, carrito, candidato, ajuste.cantidad, ctx)
        if texto is not None:
            return texto
        carrito.cambiar_cantidad(ajuste.sku, ajuste.cantidad)
        return None


class Agregar(Accion):
    """Sección 3.3: agrega un producto del catálogo al final.

    Las comprobaciones 1 (existe en el catálogo) y 2 (no está ya en el
    carrito) van aquí: la primera porque sin producto no hay candidato, y la
    segunda porque es la condición para que exista una línea nueva. Las
    comprobaciones 3 a 7 las recibe en orden al construirse.
    """

    def __init__(self, comprobaciones: tuple[Comprobacion, ...]) -> None:
        self._comprobaciones = comprobaciones

    def _ejecutar(self, carrito: CarritoEnAjuste, ajuste: Ajuste,
                  candidatos: dict[str, Candidato], ctx: Contexto) -> str | None:
        cantidad = 1 if ajuste.cantidad is None else ajuste.cantidad
        if ajuste.sku not in candidatos:
            return "el producto no existe en el catálogo"
        if carrito.contiene(ajuste.sku):
            return "el producto ya está en el carrito"
        candidato = candidatos[ajuste.sku]
        texto = self._primer_rechazo(self._comprobaciones, carrito, candidato, cantidad, ctx)
        if texto is not None:
            return texto
        # El motivo se decide con las líneas actuales, ANTES de agregar.
        origen = carrito.primera_que_pide(ajuste.sku)
        if origen is None:
            motivo = "agregado por el cliente"
        else:
            motivo = f"complemento de {origen}"
        carrito.agregar(candidato, cantidad, motivo)
        return None


class Descartar(Accion):
    """Sección 3.6: marca una sugerencia como descartada. Se acepta siempre,
    exista o no el SKU, y no cambia las líneas ni las promociones."""

    def _ejecutar(self, carrito: CarritoEnAjuste, ajuste: Ajuste,
                  candidatos: dict[str, Candidato], ctx: Contexto) -> str | None:
        carrito.descartar(ajuste.sku)
        return None


# --------------------------------------------------------------------------
# Sugerencias de complementos (sección 3.5)
# --------------------------------------------------------------------------

class SugeridorDeComplementos:
    """Decide qué complementos sugerir sobre el carrito final.

    Por qué es un objeto: guarda la regla 3.5 y las comprobaciones con que
    decide si una sugerencia es agregable. Son las MISMAS comprobaciones 4 a 7
    de `agregar` (stock, tope de ítems, tope de categoría y presupuesto), con
    cantidad 1: así "solo se sugiere lo que el cliente podría agregar de
    verdad" no está escrito dos veces.
    """

    def __init__(self, comprobaciones: tuple[Comprobacion, ...]) -> None:
        self._comprobaciones = comprobaciones

    def sugerir(self, carrito: CarritoEnAjuste, candidatos: dict[str, Candidato],
                ctx: Contexto) -> tuple[Sugerencia, ...]:
        """Recorre las líneas en su orden y, en cada una, sus complementos en el
        orden de sus etiquetas. Gana el primer origen."""
        sugerencias = []
        sugeridos: set[str] = set()
        for origen, _cantidad in carrito.lineas():
            for sku in origen.complementos():
                if self._se_omite(sku, carrito, candidatos, sugeridos, ctx):
                    continue
                sugeridos.add(sku)
                sugerencias.append(Sugerencia(sku=sku, origen=origen.sku))
        return tuple(sugerencias)

    def _se_omite(self, sku: str, carrito: CarritoEnAjuste, candidatos: dict[str, Candidato],
                  sugeridos: set[str], ctx: Contexto) -> bool:
        """Pasos 2 y 3 de la sección 3.5, en ese orden."""
        if (carrito.contiene(sku) or sku in sugeridos or sku not in candidatos
                or carrito.fue_descartado(sku)):
            return True
        for comprobacion in self._comprobaciones:
            if comprobacion.rechazo(carrito, candidatos[sku], 1, ctx) is not None:
                return True
        return False


# --------------------------------------------------------------------------
# Coordinación de los ajustes
# --------------------------------------------------------------------------

class AjustadorDeCarrito:
    """Coordina un ajuste completo con las reglas que recibe al construirse.

    Igual que `ArmadorDeCarrito`: guarda las reglas (qué objeto atiende cada
    acción, las promociones en orden y el sugeridor) y les envía mensajes,
    pero no contiene ninguna. Recibirlas en el constructor permite usar otro
    conjunto de acciones sin editar la clase.

    `acciones` traduce el texto `Ajuste.accion` al objeto que la atiende. Es
    el único lugar donde un dato elige un objeto; desde ahí todo es enlace
    dinámico. Una acción desconocida es la precondición P y no se valida.
    """

    def __init__(self, acciones: dict[str, Accion] | MappingProxyType,
                 promociones: tuple[Promocion, ...],
                 sugeridor: SugeridorDeComplementos) -> None:
        self._acciones = acciones
        self._promociones = promociones
        self._sugeridor = sugeridor

    def ajustar(self, ctx: Contexto, propuesta: ResultadoCarrito,
                ajustes: tuple[Ajuste, ...]) -> ResultadoAjuste:
        candidatos = Candidato.del_catalogo(ctx)
        carrito = CarritoEnAjuste.desde_propuesta(propuesta, candidatos)
        rechazos = []
        for ajuste in ajustes:                              # uno por uno, en orden
            texto = self._acciones[ajuste.accion].aplicar(carrito, ajuste, candidatos, ctx)
            if texto is not None:
                rechazos.append(texto)
        for promocion in self._promociones:                 # paso 5 sobre el estado final
            promocion.aplicar(carrito)
        return ResultadoAjuste(
            carrito=carrito.cerrar(),
            rechazos=tuple(rechazos),
            sugerencias=self._sugeridor.sugerir(carrito, candidatos, ctx),
        )


# --------------------------------------------------------------------------
# Reglas por defecto de la modalidad interactiva
# --------------------------------------------------------------------------
# El ORDEN de las tuplas de comprobaciones es el de las secciones 3.2 y 3.3.
# Las restricciones envueltas son instancias nuevas de las mismas clases del
# paso 4; no guardan estado, así que da igual que sean otras instancias.

CANTIDAD_POSITIVA = CantidadPositiva()
CANTIDAD_EN_STOCK = CantidadEnStock()
TOPE_DE_ITEMS = CumpleTope(TopeDeItems(),
                           "el carrito ya tiene el máximo de productos ({max_items})")
TOPE_POR_CATEGORIA = CumpleTope(TopePorCategoria(),
                                "la categoría {categoria} ya tiene el máximo de productos "
                                "({max_por_categoria})")
TOPE_DE_PRESUPUESTO = CumpleTope(TopeDePresupuesto(),
                                 "el subtotal {nuevo} supera el presupuesto ({presupuesto})")

# 3.3, pasos 3 a 7 (los pasos 1 y 2 están dentro de `Agregar`).
COMPROBACIONES_AGREGAR: tuple[Comprobacion, ...] = (
    CANTIDAD_POSITIVA, CANTIDAD_EN_STOCK, TOPE_DE_ITEMS, TOPE_POR_CATEGORIA, TOPE_DE_PRESUPUESTO,
)

# 3.2, pasos 2 a 4 (el paso 1 está dentro de `Cambiar`). Cambiar no vuelve a
# mirar los topes de ítems ni de categoría: la línea ya está en el carrito.
COMPROBACIONES_CAMBIAR: tuple[Comprobacion, ...] = (
    CANTIDAD_POSITIVA, CANTIDAD_EN_STOCK, TOPE_DE_PRESUPUESTO,
)

# 3.5, paso 3: las comprobaciones 4 a 7 de `agregar`.
COMPROBACIONES_SUGERENCIA: tuple[Comprobacion, ...] = (
    CANTIDAD_EN_STOCK, TOPE_DE_ITEMS, TOPE_POR_CATEGORIA, TOPE_DE_PRESUPUESTO,
)

# De solo lectura: un diccionario mutable del módulo sería estado compartido
# entre llamadas. Para extender, se arma un diccionario propio, por ejemplo
# `{**ACCIONES, "nueva": Nueva()}`, y se entrega a un `AjustadorDeCarrito`.
ACCIONES: MappingProxyType = MappingProxyType({
    "quitar": Quitar(),
    "cambiar": Cambiar(COMPROBACIONES_CAMBIAR),
    "agregar": Agregar(COMPROBACIONES_AGREGAR),
    "descartar": Descartar(),
})

SUGERIDOR = SugeridorDeComplementos(COMPROBACIONES_SUGERENCIA)


def ajustar_carrito(ctx: Contexto, propuesta: ResultadoCarrito,
                    ajustes: tuple[Ajuste, ...]) -> ResultadoAjuste:
    """Punto de entrada de la modalidad interactiva. Misma firma en los tres
    paradigmas. Solo crea el ajustador con las reglas por defecto y le envía
    el mensaje. `ctx` y `propuesta` son inmutables y no se modifican."""
    ajustador = AjustadorDeCarrito(ACCIONES, PROMOCIONES, SUGERIDOR)
    return ajustador.ajustar(ctx, propuesta, ajustes)
