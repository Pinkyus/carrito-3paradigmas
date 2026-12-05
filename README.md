# Taller 1 — Carrito multiparadigma con asistencia de IA generativa

Lenguajes de Programación · Ingeniería Civil en Computación · UTEM · 2-2026

Un carrito de compras que se arma solo cuando algo lo dispara: un producto que el
cliente compra seguido y ya debería reponer, o un evento como Navidad.
El mismo componente está escrito tres veces en Python, una por paradigma
(imperativo, orientado a objetos y funcional), y las pruebas comprueban que las
tres versiones dan exactamente el mismo carrito. Una capa de integración lee el
catálogo y el historial del cliente desde una tienda Shopify de desarrollo y puede
dejar el carrito en la tienda como borrador de pedido.

## Equipo

| Integrante | RUT | Paradigma a cargo | Rol adicional |
|---|---|---|---|
| | | Imperativo | Coordinación de entregas en CANVAS |
| | | Orientado a objetos | Montaje de la tienda y evidencias |
| | | Funcional | Formato APA y referencias |

Cada integrante es dueño de su paradigma: lo implementa, registra sus prompts y
lo defiende. La defensa vale 18 puntos y el profesor pregunta por el código.

## Agente y modelo de IA

El enunciado pide indicar cuál se usó y justificar la elección.

- **Agente de codificación:** _(por definir)_
- **Modelo:** _(por definir)_
- **Por qué:** _(por definir — costo, disponibilidad y fuerza en generación de código al momento de trabajar)_
- **Fecha de verificación de condiciones:** _(las condiciones cambian seguido; anotar cuándo se comprobaron)_

## Tienda

- **Plataforma:** Shopify
- **URL:** tienda de desarrollo `tiendalepra223.myshopify.com`
- **Acceso:** la tienda está protegida con contraseña. La contraseña no está en este repositorio: se pide al equipo.
- **Datos cargados:** 12 productos, 1 cliente de prueba con 3 pedidos y un medio de pago de prueba.
- **Vence el plan de prueba:** _(anotar el día que se cree la cuenta)_
- **Credenciales:** nunca en el repositorio. Van en un archivo `.env`, que está
  en `.gitignore`.

## El componente

Un carrito de reposición que se dispara por **estado compuesto**: coinciden el
historial del cliente, el stock disponible y una ventana estacional o un evento.
El pipeline tiene seis pasos:

1. **Disparador** — evento o estado que gatilla la construcción.
2. **Candidatos** — catálogo filtrado por disponibilidad real.
3. **Puntuación** — reposición del historial, evento, afinidad de categoría, stock bajo y recencia.
4. **Restricciones** — presupuesto, tope de ítems, diversidad de categorías.
5. **Promociones** — descuentos y envío gratis sobre umbral.
6. **Explicación** — por qué está cada producto en el carrito.

Las tres versiones reciben el mismo `Contexto` y devuelven el mismo
`ResultadoCarrito` (`fase2/src/comun/modelos.py`). Lo que cambia es cómo cada
paradigma modela el estado intermedio, y esa diferencia es el objeto del
análisis comparativo.

## Estructura

    README.md               este archivo
    requirements.txt        dependencias de Python
    .env                    credenciales de la tienda (NO está en el repositorio, ver más abajo)
    fase2/
      src/comun/
        modelos.py          contrato común: Contexto, Producto, Cliente, ResultadoCarrito, Ajuste, ResultadoAjuste
        datos_prueba.py     catálogo y clientes de prueba (los casos 0 a 9)
        tienda_api.py       puente con Shopify: lee catálogo e historial, crea el borrador
      src/imperativo/       versión imperativa (estado mutable, control de flujo explícito)
      src/oo/               versión orientada a objetos (clases, polimorfismo)
      src/funcional/        versión funcional (funciones puras, inmutabilidad)
      tests/                pruebas: equivalencia, casos esperados, bordes, interactiva, integración sin red
      conftest.py           deja fase2/ en el camino de importación de las pruebas
      demo.py               las tres versiones lado a lado con datos de prueba (sin red)
      demo_en_vivo.py       guion de la presentación: automático, interactivo, equivalencia y rendimiento (sin red)
      medir_rendimiento.py  tiempo de armar_carrito por versión y tamaño de datos (sin red)
      integrar.py           las tres versiones con datos reales de la tienda
      interactivo.py        modalidad interactiva: el cliente ajusta el carrito (página local o terminal)
      INTEGRACION.md        detalle de la integración con Shopify y de la modalidad interactiva
    prompts/                los prompts usados, con aciertos, fallas y correcciones
    docs/                   objetivo (OBJETIVO.md), especificaciones (carrito y modalidad interactiva v2),
                            mapeo a Shopify, marco teórico, referencias

Fuera del repositorio público (el `.gitignore` solo deja pasar código y documentación técnica):
`fase1/` (informe de montaje de la tienda y evidencias del checkout), el enunciado y la pauta del taller (`.docx`) y el
manual APA 7 (`.pdf`).

## Guía de uso (Windows, PowerShell)

Todos los comandos se escriben en **PowerShell**. Se probaron con Python 3.12. No hace falta activar
el entorno virtual: cada comando llama directamente a `.venv\Scripts\python.exe`, y así se evita el
bloqueo de scripts de PowerShell.

### 1. Requisitos

- Python 3.10 o superior, instalado desde python.org con la opción **"Add python.exe to PATH"**.
  Para comprobarlo:

```powershell
python --version
```

- El repositorio descargado. En los pasos siguientes, la carpeta del repositorio se llama
  `PoryectoLepra`.

### 2. Instalación

Entrar a la carpeta del repositorio (cambia la ruta por la tuya):

```powershell
cd C:\ruta\a\PoryectoLepra
```

Crear el entorno virtual:

```powershell
python -m venv .venv
```

Instalar las dependencias:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3. Pruebas

Desde la carpeta `fase2`:

```powershell
cd fase2
```

```powershell
..\.venv\Scripts\python.exe -m pytest
```

Deben pasar todas. Con `-v` se ve el nombre de cada prueba:

```powershell
..\.venv\Scripts\python.exe -m pytest -v
```

Las pruebas no usan la red. Las de la integración (`tests/test_tienda_api.py`) simulan las respuestas
de Shopify.

### 4. Demostración con datos de prueba (`demo.py`)

Muestra las tres versiones lado a lado con los datos de `datos_prueba.py`. No necesita conexión ni
credenciales. Desde `fase2`:

```powershell
..\.venv\Scripts\python.exe demo.py
```

Para ver otro caso, se usa `--caso`, del 0 al 9. El caso 1 es "evento navidad con historial":

```powershell
..\.venv\Scripts\python.exe demo.py --caso 1
```

### 5. Credenciales de la tienda (`.env`)

La integración necesita un archivo llamado `.env` en la raíz del repositorio, junto a este README, con
estas tres variables:

| Variable | Qué es |
|---|---|
| `SHOPIFY_STORE` | Identificador de la tienda: `mitienda` o `mitienda.myshopify.com` |
| `SHOPIFY_CLIENT_ID` | Client ID de la app del Dev Dashboard de Shopify |
| `SHOPIFY_CLIENT_SECRET` | Client secret de la misma app |

Una línea por variable, con la forma `NOMBRE=valor`. **El `.env` nunca se sube al repositorio**: está
en `.gitignore`, y sus valores se piden al equipo por un canal privado. Si el archivo está en otra
carpeta, se indica con `--env RUTA`. Las variables de entorno con el mismo nombre tienen prioridad
sobre el archivo.

### 6. Integración con la tienda (`integrar.py`)

Lee el catálogo y el historial del cliente desde Shopify y ejecuta el carrito. La fecha, el evento y el
presupuesto los entrega quien ejecuta el programa, no la tienda. Desde `fase2`.

**Sin `--crear` (simulación, solo lectura).** No escribe nada en la tienda.

Caso 0, reposición del 15 de septiembre, sin evento. Debe dar un total de $17.072:

```powershell
..\.venv\Scripts\python.exe integrar.py --correo cliente.demo@example.com --fecha 2026-09-15 --presupuesto 45000 --version todas
```

Caso 1, Navidad, 10 de diciembre. Debe dar un total de $22.784:

```powershell
..\.venv\Scripts\python.exe integrar.py --correo cliente.demo@example.com --fecha 2026-12-10 --evento navidad --presupuesto 45000 --version todas
```

**Con `--crear`.** Crea **un** borrador de pedido en la tienda con el carrito. Cada ejecución crea un
borrador nuevo, así que hay que ejecutarlo una sola vez:

```powershell
..\.venv\Scripts\python.exe integrar.py --correo cliente.demo@example.com --fecha 2026-12-10 --evento navidad --presupuesto 45000 --version todas --crear
```

Opciones:

| Opción | Valores |
|---|---|
| `--version` | `imperativa`, `oo`, `funcional` o `todas`. Con `todas`, si las versiones difieren, el programa lo muestra, no crea nada y termina con código 1 |
| `--evento` | Por ejemplo `navidad`. Para no usar evento, se omite la opción. No sirve escribir `--evento ""`: Windows PowerShell 5.1 descarta el texto vacío y el programa recibe `--evento` sin valor |
| `--presupuesto` | Tope del carrito en pesos. Por defecto 45000 |
| `--max-items`, `--max-por-categoria` | Topes del carrito. Por defecto 6 y 2 |
| `--env` | Ruta del `.env` si no está en la raíz |

Para ver la ayuda completa:

```powershell
..\.venv\Scripts\python.exe integrar.py --help
```

**Acentos.** `integrar.py` siempre escribe en UTF-8. En la consola de Windows se ven bien. Si su salida
se pasa por una tubería (`|`) o se guarda en un archivo con `>` en Windows PowerShell 5.1, primero hay
que decirle a PowerShell que lea UTF-8. Si no, aparecen caracteres como `├¡`:

```powershell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
```

### 7. Qué datos valida la integración y cuáles no

Las tres versiones suponen datos limpios y no los validan. `tienda_api.py` limpia lo que llega de
Shopify antes de armar el `Contexto`:

| Valida y corrige (con un aviso en pantalla) | Resultado |
|---|---|
| Variante sin SKU | Se descarta |
| SKU repetido | Se conserva el primero |
| Precio con decimales, cero o negativo | Se descarta la variante |
| Stock sin dato (inventario sin seguimiento) o negativo | Se usa 0 |
| Etiquetas | Siempre llegan como tupla |
| Producto en borrador o archivado | No entra al catálogo |
| Línea de pedido sin SKU | Se ignora |
| Línea devuelta por completo (`currentQuantity` 0) | No cuenta como compra |
| Cantidad comprada | Se usa `currentQuantity` (descuenta devoluciones), no `quantity` |
| Fecha de compra | Se usa `processedAt` (no `createdAt`), convertido a la zona horaria de la tienda |

No valida:

- **Las mayúsculas del evento.** Se compara literalmente con las etiquetas: `Navidad` no es
  `navidad`.
- **Los valores de `--max-items` y `--max-por-categoria`.** El programa no comprueba que sean
  positivos.
- **Que la categoría (`productType`) no esté vacía.** Un producto sin tipo queda con categoría `""`.
- **Las compras con fecha posterior a `--fecha`.** Pasan tal cual al componente, que las ignora
  (caso 9).
- **El historial completo.** Sin el permiso `read_all_orders`, Shopify entrega solo los pedidos de los
  últimos 60 días.
- **Los pedidos de más de 100 líneas.** Se leen las primeras 100 y se muestra un aviso.
- **La zona horaria, si no se puede obtener.** Las fechas se calculan en la zona de la tienda. Si la
  zona no se puede obtener, se usan en UTC con un aviso, y un pedido nocturno puede quedar con la
  fecha del día siguiente.

### 8. Dónde está cada documento

| Documento | Contenido |
|---|---|
| [docs/OBJETIVO.md](docs/OBJETIVO.md) | Qué es el proyecto y lo que ningún cambio puede romper |
| [docs/especificacion_disparador.md](docs/especificacion_disparador.md) | Reglas exactas del componente: disparador, puntuación, restricciones, promociones y casos esperados |
| [docs/especificacion_interactiva_v2.md](docs/especificacion_interactiva_v2.md) | Reglas de la modalidad interactiva (`ajustar_carrito`): quitar, cambiar, agregar, complementos y sugerencias |
| [docs/mapeo_shopify.md](docs/mapeo_shopify.md) | Cómo se traduce cada dato del componente a la API de Shopify |
| [fase2/INTEGRACION.md](fase2/INTEGRACION.md) | Instalación, uso y límites de la integración, incluidos los límites de tasa de la API, y uso de `interactivo.py` |
| [docs/marco_teorico_paradigmas.md](docs/marco_teorico_paradigmas.md) | Borrador del marco teórico de los tres paradigmas |
| [docs/referencias.md](docs/referencias.md) | Referencias en formato APA 7 |
| [docs/registro_asistente.md](docs/registro_asistente.md) | Bitácora de lo que hizo el asistente de IA |
| [prompts/](prompts/README.md) | Registro de prompts por paradigma |
| `Enunciado_…docx`, `Pauta_…docx` | Enunciado y pauta de evaluación del taller (fuera del repositorio público) |
| `Manual APA 7a edicion-1.pdf` | Manual de citas usado para las referencias (fuera del repositorio público) |

## Entregas

| Hito | Fecha | Vía |
|---|---|---|
| Informe Fase 1 | domingo 25 de octubre de 2026 | CANVAS |
| Presentación Fase 1 | Semana 12 | En aula |
| Informe Fase 2 | por confirmar: el enunciado dice 15 de noviembre, la pauta dice 8 | CANVAS |
| Defensa final | Semana 14 | En aula |

El plan completo de diez semanas, con el calendario marcable, está en el
artefacto del proyecto.
