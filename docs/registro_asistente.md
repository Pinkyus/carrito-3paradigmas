# Registro de intervenciones del asistente de IA

Bitácora objetiva de lo que hizo el asistente (Claude, en la aplicación de escritorio de Claude Code) sobre este proyecto: qué leyó, qué
creó, qué modificó, qué ejecutó y qué no verificó. Sirve para la sección de metodología del informe, donde el enunciado pide
documentar el uso de IA, y para que el equipo sepa con exactitud qué parte del repositorio no escribió.

**Cómo leerlo.** Las fechas de archivo son la última modificación que registra el sistema, no la fecha de creación. Cuando una hora exacta
no se puede comprobar, se dice. Lo que no consta en la conversación ni en el sistema de archivos no se afirma.

**Última actualización:** 22-nov-2026.

---

## 1. Alcance y modelos

- **Qué es el asistente aquí:** la sesión de Claude Code abierta en esta carpeta. No es el agente de ninguna de las otras tres sesiones, que son
  conversaciones del equipo donde se escribe el código: "Carrito e-commerce imperativo: diseño", "Diseño OO carrito e-commerce" y "Carrito funcional e-commerce". En todas el
  asistente solo leyó (ver sección 3).
- **Modelo:** la sesión empezó con Opus 5. Por comandos `/model` del usuario cambió a Sonnet 5.5 (con un paso breve por Opus 5.5) y siguió
  con Sonnet 5.5. Las respuestas posteriores a ese cambio, que incluyen los datos de prueba y la especificación, son de Sonnet 5.5.
- **Fecha límite.** El enunciado y la pauta dan el 15 y el 8 de noviembre para la Fase 2. El 14-nov el equipo indicó que la fecha vigente es el
  **29 de noviembre de 2026**. Hasta ese momento el asistente asumió la del 15 (sección 9).
- **Qué hizo el equipo y no el asistente:** enviar los prompts en las otras sesiones, decidir las respuestas A a E (las F a K las propuso el asistente), y elegir plataforma,
  agente y modelo (esto último aún está pendiente en el `README.md`).
- **Qué escribieron los agentes de las otras sesiones y no el asistente:** el código de las tres versiones (imperativa, orientada a objetos y funcional) y de la integración con Shopify, incluida la modalidad interactiva (`ajustar_carrito`, `interactivo.py`) y sus pruebas propias; el asistente escribió las pruebas compartidas, los datos de prueba, los contratos y los guiones de demostración
  (sección 4). El asistente no lo escribió y **no lo ha revisado línea a línea**.

## 2. Cronología

| Fecha | Qué hizo el asistente | Tipo |
|---|---|---|
| 7-sep | Listó la carpeta; extrajo y leyó el texto del enunciado y de la pauta (`.docx`); calculó los días de la semana de las fechas de entrega | Lectura |
| 7-sep | Resumió el trabajo y detectó que el enunciado y la pauta dan fechas distintas para la Fase 2 (15 y 8 de noviembre) | Análisis |
| 7-sep | Publicó el plan de diez semanas como artefacto en claude.ai, con casillas guardadas en la propia página | Creación (fuera del repositorio) |
| 8-sep | Creó la estructura del repositorio, las plantillas de `prompts/`, `README.md`, `requirements.txt`, `.gitignore`, `docs/referencias.md` y el código base de `fase2/` | Creación |
| 8-sep | Ejecutó `git init` y `git add -A` (no hay ningún commit) | Ejecución |
| 11-nov | Verificó que Python 3.12 estaba instalado; creó `.venv`, instaló las dependencias y corrió `pytest` | Ejecución |
| 11-nov | Leyó las fuentes de `fuentes/` y el manual APA; leyó el artículo de Shopify y el HOWTO funcional a través de agentes de lectura web | Lectura |
| 11-nov | Escribió `docs/marco_teorico_paradigmas.md` | Creación |
| 11-nov | Escribió `docs/especificacion_disparador.md`; modificó `datos_prueba.py` (ver sección 5) y los comentarios de los esqueletos | Creación y modificación |
| 11 y 12-nov | Redactó `P-IMP-01` (11-nov), `P-IMP-02` a `P-IMP-07` (12-nov) en la conversación | Redacción |
| 12-nov | Leyó el chat imperativo, actualizó la especificación con las decisiones A a E; agregó los casos 7, 8 y 9; creó `fase2/tests/test_casos_esperados.py` | Lectura, creación y modificación |
| 12-nov | Agregó el campo opcional `variant_id` a `Producto` y la sección 9 (contrato con la tienda) a la especificación | Modificación |
| 12-nov | Leyó la transcripción completa (403 mensajes) del chat imperativo y completó `prompts/imperativo.md` con los siete prompts literales y resúmenes de las respuestas | Lectura y modificación |
| 12-nov | Vació el esqueleto `fase2/src/oo/carrito.py` (quitó las clases abstractas con nombre que había propuesto) | Modificación |
| 12-nov | Leyó la documentación oficial de Shopify con cuatro agentes de lectura web, y escribió `docs/mapeo_shopify.md` | Lectura y creación |
| 12-nov | Redactó `P-OO-01` a `P-OO-05` para la versión orientada a objetos | Redacción |
| 12-nov | Leyó la transcripción de la sesión OO (291 mensajes, con la respuesta al prompt 5 todavía en curso) y completó `prompts/oo.md` con los cinco prompts literales y resúmenes de las respuestas | Lectura y modificación |
| 12-nov | Ejecutó la versión imperativa sobre dos casos de ambigüedad planteados por el agente OO; agregó a la especificación las decisiones F, G y H | Ejecución y modificación |
| 12-nov | Respondió a las preguntas del usuario sobre la independencia de los resultados y sobre el uso del asistente para redactar prompts (ver sección 6) | Análisis |
| 12-nov | Actualizó este archivo | Modificación |
| 14-nov | Vació el esqueleto `fase2/src/funcional/carrito.py` (quitó el plan de pasos con `reduce` y `takewhile` que había escrito) y redactó `P-OO-06` y `P-FUN-01` | Modificación y redacción |
| 14-nov | Ejecutó las versiones imperativa y orientada a objetos sobre las tres preguntas del agente funcional, y agregó a la especificación las decisiones I, J y K | Ejecución y modificación |
| 14-nov | Redactó `P-FUN-02` y `P-OO-07` | Redacción |
| 14-nov | El equipo comunicó que el plazo es el 29-nov; el asistente retiró su sugerencia de comprimir los prompts de la versión funcional | Análisis |
| 14-nov | Leyó las sesiones OO y funcional (respuestas a `P-OO-05`, `P-OO-06`, `P-OO-07`, `P-FUN-01` y `P-FUN-02`) y corrió `pytest` (72 aprobadas y 46 omitidas) | Lectura y ejecución |
| 14-nov | Actualizó este archivo y escribió una nota de contexto del proyecto en su memoria | Modificación |
| 14-nov | Redactó `P-OO-08` (ensayo de defensa) y, tras leer la respuesta, `P-OO-09` (cierre). Para redactar el segundo ejecutó la versión imperativa y la OO con un catálogo con SKU repetido y con `stock=None` | Redacción y ejecución |
| 14-nov | Leyó las respuestas a `P-OO-08` y `P-OO-09` (la sesión OO llegó a 368 mensajes) y corrió `pytest` (94 aprobadas y 46 omitidas) | Lectura y ejecución |
| 14-nov | Extrajo por programa del archivo de transcripción de la sesión OO los prompts 05 a 09 y sus respuestas, comparó los cinco primeros con `prompts/oo.md` y completó ese archivo (entradas 05 a 09 y síntesis) | Lectura y modificación |
| 14-nov | Actualizó este archivo | Modificación |
| 14-nov | Redactó `P-FUN-03` a `P-FUN-07` (código de la versión funcional en dos tramos, revisión de pureza, decisiones I, J y K como pruebas, y traza con diagramas) y leyó la respuesta a cada uno; ejecutó `pytest` después de cada una (6 aprobadas con `-k funcional` tras el 03; 140, 158 después del 04 y el 06) | Redacción, lectura y ejecución |
| 19-nov | Ejecutó las tres versiones sobre **20.000 contextos aleatorios** (generador propio, semilla fija) y comparó los resultados con `clave()`: 0 diferencias y 0 excepciones; 4.909 contextos dispararon carrito | Ejecución |
| 19-nov | Midió el tiempo de las tres versiones con 200×500, 1000×2500 y 2000×5000 productos×compras (ver sección 7) | Ejecución |
| 19-nov | Redactó `P-FUN-08` y `P-FUN-09`, leyó las respuestas y corrió `pytest` (185 aprobadas, 0 omitidas) | Redacción, lectura y ejecución |
| 19-nov | Extrajo por programa los nueve prompts y sus respuestas de la transcripción de la sesión funcional, completó `prompts/funcional.md` y actualizó la sección 8 de la especificación (decisiones G, H, I, J y K tienen prueba propia; F no) | Lectura y modificación |
| 19-nov | Actualizó este archivo | Modificación |
| 21-nov | Creó `fase2/tests/test_aleatorio_equivalencia.py` (3.000 contextos al azar, semilla fija, compara `clave()` entre las tres versiones) y `fase2/medir_rendimiento.py` (tiempo por versión y tamaño), y redactó los prompts de optimización `P-OO-10` y `P-FUN-10`. Antes ejecutó la tabla de los 10 casos con las tres versiones | Creación, ejecución y redacción |
| 22-nov | Leyó las respuestas a `P-OO-10` y `P-FUN-10` (y los chats de integración, ShopifyC e imperativa), ejecutó `pytest` (218 aprobadas) y `medir_rendimiento.py`, extrajo por programa los dos prompts y sus respuestas y los registró en `prompts/oo.md` y `prompts/funcional.md` | Lectura, ejecución y modificación |
| 23-nov | Comparó la pauta y el enunciado nuevos de la profesora con los anteriores (extracción de texto de los .docx): ahora es una sola entrega y el índice del informe pide una modalidad interactiva. Redactó `docs/especificacion_interactiva.md` (v1: quitar y cambiar cantidad) y `docs/especificacion_interactiva_v2.md` (agregar, complementos por etiqueta `complemento:SKU`, sugerencias y descartar). Los resultados esperados los calculó a mano y los verificó con un script de referencia aparte (fuera del repositorio) | Lectura, redacción y ejecución |
| 23-nov | Por instrucción del usuario, sin pedir confirmación paso a paso: agregó a `modelos.py` los tipos `Ajuste`, `Sugerencia` y `ResultadoAjuste`; a `datos_prueba.py`, `CATALOGO_COMPLEMENTOS` y `CASOS_COMPLEMENTOS`; creó `tests/test_interactivo_casos.py` (casos de aceptación) y `tests/test_interactivo_equivalencia.py` (1.500 contextos y ajustes al azar). Comprobó esos tests contra una implementación de referencia propia, fuera del repositorio (162 y 1 aprobadas); con el código real se omiten hasta que exista `ajustar_carrito` (suite: 253 aprobadas, 163 omitidas) | Creación y ejecución |
| 23-nov | Envió por la herramienta de sesiones los prompts `P-IMP-10`, `P-OO-11` y `P-FUN-11` (diseño breve e implementación de `ajustar_carrito`) a las tres sesiones y un prompt a la sesión ShopifyC para etiquetar productos con `complemento:SKU` | Envío de prompts |

## 3. Lo que leyó

| Fuente | Qué se leyó | Cómo | Limitaciones |
|---|---|---|---|
| Enunciado y pauta (`.docx`) | Texto completo | Extracción de texto de los archivos | No se revisó el aspecto visual ni las tablas como imagen |
| Manual APA 7 (FCFM, 2021) | Las 26 páginas | Extracción de texto | Es un resumen: no trae plantilla para páginas web |
| Sebesta (2019), 12.ª ed. | §1.4, 1.5, 12.1 a 12.2.3, 15.1, 15.3 y parte de 15.11 | Extracción de texto de todo el PDF; una página se vio como imagen | El PDF no tiene numeración de página impresa, por eso se cita por sección |
| Ramalho (2022), 2.ª ed. | Cap. 2 (p. 27), cap. 5 (p. 168), cap. 7 (pp. 231 a 235) y cap. 10 (pp. 342 a 344) | Extracción de texto | La sección "Function-Oriented Strategy" (p. 347) **no se leyó**; la cita de p. 342 se apoya solo en la introducción del caso |
| Kuchling, *Functional Programming HOWTO* | Introducción, iteradores, generadores, comprehensions y parte de `itertools` | Agente de lectura web | Cerca de un tercio llegó como resumen de otro modelo, con errores señalados por el propio agente. La fecha y el autor no se pudieron confirmar |
| McCluskey (2026), artículo de Shopify | El artículo, salvo el pie de página | Agente de lectura web | El mismo agente informó que parte final llegó resumida. La URL canónica se dedujo de los enlaces de la página |
| Documentación de Shopify (`shopify.dev`, API 2026-10) | 13 páginas, listadas en la sección 8 de `docs/mapeo_shopify.md` | Cuatro agentes de lectura web | De las 13, solo 6 se leyeron completas. Las páginas largas se leyeron en parte, y el resto llegó resumido por otro modelo, con contradicciones que los propios agentes señalaron. Por eso `mapeo_shopify.md` marca cada afirmación como literal, resumen o no encontrada |
| Sesión "Carrito e-commerce imperativo: diseño" | Primero por partes (los 63 primeros mensajes, y los 12 más recientes de 90 en una segunda lectura); después **los 403 mensajes completos**, para extraer los prompts literales | Herramientas de gestión de sesiones | Lectura únicamente; no se escribió nada en esa sesión. No se leyó el código que el agente escribió, solo lo que informó de él |
| Sesión "Diseño OO carrito e-commerce" | Primero lecturas parciales de las respuestas a `P-OO-01`, `P-OO-02`, `P-OO-03` y `P-OO-04`; después **los 291 mensajes completos**, con los prompts que envió el equipo y las respuestas hasta el prompt 4 | Herramientas de gestión de sesiones | Lectura únicamente. En el momento de la última lectura la sesión seguía en ejecución con el prompt 5: no se vio su respuesta. No se leyó el código que el agente escribió, solo lo que informó de él. Los prompts enviados coinciden con los redactados por el asistente, comparados a simple vista y no por programa |
| Sesión "Diseño OO carrito e-commerce" (lecturas del 14-nov) | Las respuestas del agente a `P-OO-05` (revisión de pureza y casos), `P-OO-06` (`test_decisiones.py`, demo y comentarios) y `P-OO-07` (traza de 602 mensajes y dos diagramas Mermaid), en los últimos mensajes de la sesión (229 en total) | Herramientas de gestión de sesiones | **No se vieron los mensajes que el equipo envió** para los prompts 6 y 7; el equipo informó que los envió. No se leyó el código que el agente escribió |
| Sesión "Diseño OO carrito e-commerce" (lecturas posteriores del 14-nov) | Las respuestas a `P-OO-08` y `P-OO-09`. Después el archivo de transcripción de esa sesión en la carpeta de datos de Claude Code (`56cac1ac-f2bf-4c19-8da4-770d56b5511e.jsonl`, dentro del perfil del usuario), para extraer por programa los diez mensajes que el equipo envió y las respuestas a cada uno | Herramientas de gestión de sesiones y lectura del archivo de transcripción | Con esa extracción **sí se vieron los mensajes que el equipo envió**, también los de los prompts 06 y 07. Se comprobó que el mensaje de `P-OO-09` aparece dos veces idéntico (11:27 y 11:40, hora local). No se leyó el código que el agente escribió |
| Sesión "Carrito funcional e-commerce" (`local_4ed6f2bd-61ae-421f-b4a9-d7b601022b70`) | `P-FUN-01` y `P-FUN-02` con sus respuestas (14-nov, primera lectura) | Herramientas de gestión de sesiones | Lectura únicamente; en esa lectura no se vio el mensaje que el equipo envió como `P-FUN-02` |
| Sesiones OO, funcional, imperativa, de integración (`local_3ad4309a-6348-4af5-98e8-90f8b44ba41c`) y de ShopifyC (`local_0e20c4c6-5bbc-4697-bd71-92fd94e14b5d`, carpeta fuera del repositorio), 21 y 22-nov | Las últimas respuestas de cada una, entre ellas las de `P-OO-10` y `P-FUN-10`; de ShopifyC y de integración, los informes de configuración de la tienda y de la integración; los prompts de optimización se extrajeron por programa de los archivos de transcripción | Herramientas de gestión de sesiones y archivos de transcripción | Del chat de ShopifyC se leyeron solo los últimos mensajes de cientos (no la sesión completa), y no se leyeron sus scripts ni su `.env`. Del chat de integración se leyeron las respuestas finales y un script de ShopifyC solo en su estructura (búsqueda de `def` y `class`) |
| Sesión "Carrito funcional e-commerce" (lecturas del 14 al 19-nov) | La respuesta a cada prompt, del `P-FUN-03` al `P-FUN-09`, en los últimos mensajes de la sesión (310 al cierre). Después el archivo de transcripción de esa sesión (`9ebd8a82-4941-4796-9a67-ced0e6ae33a6.jsonl`, en la carpeta de datos de Claude Code del perfil del usuario) para extraer por programa los diez mensajes que el equipo envió (nueve prompts y un `/model`) y las respuestas | Herramientas de gestión de sesiones y lectura del archivo de transcripción | Los mensajes que el equipo envió **sí se vieron** gracias a la extracción. Una lectura intermedia mostró "sin mensajes" mientras la sesión estaba en ejecución; el recuento de mensajes que da la herramienta cambió entre lecturas (171 y luego 74) y no se averiguó por qué. No se leyó el código que el agente escribió, salvo comprobaciones por texto (búsqueda de `append`, `+=`, `global`, `print`) |

**No se leyó:** el libro de FastAPI de `fuentes/`, el enlace de IA generativa de `Links.txt` (fliphtml5), las páginas de Shopify sobre pagos de prueba, el esquema de `Money` y `InventoryQuantity`, la sección de suscripción de webhooks, y **el código completo de `fase2/src/imperativo/carrito.py` y `fase2/src/oo/carrito.py`**.

## 4. Archivos del repositorio

### Creados por el asistente

`README.md`, `requirements.txt`, `.gitignore`, `prompts/README.md`, `prompts/funcional.md` (plantilla vacía; completado después, ver más abajo),
`docs/referencias.md`, `docs/marco_teorico_paradigmas.md`, `docs/especificacion_disparador.md`, `docs/mapeo_shopify.md`, `docs/registro_asistente.md`,
`fase2/conftest.py`, `fase2/src/**/__init__.py`, `fase2/src/comun/modelos.py`, `fase2/src/comun/datos_prueba.py`,
`fase2/src/comun/tienda_api.py`, `fase2/tests/test_equivalencia.py`, `fase2/tests/test_casos_esperados.py`, `fase2/tests/test_aleatorio_equivalencia.py` y `fase2/medir_rendimiento.py` (21-nov), el esqueleto de
`fase2/src/funcional/carrito.py` y los archivos `.gitkeep`. Creó también `fase2/demo.py` y los esqueletos de `fase2/src/imperativo/carrito.py` y
`fase2/src/oo/carrito.py`, cuyo contenido actual ya no es suyo.

### Escritos por los agentes de las otras sesiones, no por el asistente

| Archivo | Quién | Cómo se sabe | Estado |
|---|---|---|---|
| `fase2/src/imperativo/carrito.py` | Agente de la sesión imperativa | Informes del agente y fecha de modificación (12-nov 01:04) | 458 líneas. **Sin revisión línea a línea del asistente** |
| `fase2/tests/test_bordes.py` | Agente de la sesión imperativa (prompt 06) | Informe del agente | 13 bordes parametrizados sobre las tres versiones. Valores esperados calculados a mano por el agente |
| `fase2/demo.py` | Creado por el asistente; corregido por el agente (prompt 07) | Informe del agente | Cinco correcciones de lectura y de manejo de errores |
| `fase2/src/oo/carrito.py` | Agente de la sesión OO | Fechas de modificación (12-nov 01:27 y 14-nov 10:58) y las respuestas que el asistente leyó hasta `P-OO-07` | 890 líneas y 22 clases. **Sin revisión línea a línea del asistente.** Según el agente, los prompts 5, 7, 8 y 9 no cambiaron el archivo; el prompt 6 solo cambió comentarios y docstrings. El asistente no lo comparó contra una copia anterior |
| `fase2/tests/test_extensibilidad_oo.py` | Agente de la sesión OO (prompt 09) | Informe del agente y `pytest` ejecutado por el asistente | 356 líneas y 22 pruebas propias del paradigma (criterio y promoción nuevos sin editar clases, orden de las promociones, `corta`, los tres `ValueError`, SKU repetido, `stock=None`). Importan de `src.oo.carrito` y de `comun/`. No se revisó línea a línea |
| `fase2/tests/test_decisiones.py` | Agente de la sesión OO (prompt 06, decisiones G y H) y agente de la sesión funcional (prompt 06, decisiones I, J y K, al final del archivo) | Informes de los agentes y `pytest` ejecutado por el asistente | Cinco funciones de prueba parametrizadas sobre las tres versiones. Valores esperados calculados a mano por los agentes. El 19-nov el asistente corrigió, con aprobación del usuario, solo las líneas 1 a 5 del docstring inicial (decía "decisiones G y H"): ahora nombra G, H, I, J y K y aclara que F sigue sin prueba |
| `fase2/src/funcional/carrito.py` | Agente de la sesión funcional | Informes del agente y `pytest` ejecutado por el asistente | 858 líneas, 47 funciones, 5 dataclasses congeladas, 2 `reduce`. **Sin revisión línea a línea del asistente**; solo se comprobó por texto que no aparecen `append`, `+=`, `global`, `print` ni `lru_cache` fuera de comentarios. Según el agente, el prompt 06 solo cambió comentarios (comparó una huella del árbol sintáctico); el asistente no lo verificó |
| `fase2/tests/test_extensibilidad_funcional.py` | Agente de la sesión funcional (prompt 09) | Informe del agente y `pytest` ejecutado por el asistente | 388 líneas y 27 pruebas propias del paradigma. Usan un auxiliar (`armar_con_tablas`) que repite la composición de `armar_carrito`. No se revisó línea a línea |

`prompts/imperativo.md` lo completó el asistente a partir de la transcripción de la sesión; las respuestas allí están resumidas, no copiadas.

### Modificados por el asistente después de crearse

| Archivo | Cambio | Fecha |
|---|---|---|
| `fase2/src/comun/datos_prueba.py` | Cambios en los casos de prueba (sección 5); el 23-nov se agregaron `CATALOGO_COMPLEMENTOS` y `CASOS_COMPLEMENTOS` al final, sin tocar los 10 casos | 11, 12 y 23-nov |
| `fase2/src/imperativo/carrito.py` y `fase2/src/funcional/carrito.py` | Se reescribió el comentario sobre cómo se descarta lo que no cabe en el presupuesto (antes de que el agente escribiera el código imperativo) | 11-nov |
| `README.md` | Se reescribió una línea del paso 3 del componente | 11-nov |
| `docs/marco_teorico_paradigmas.md` | Se reescribió una fila de la tabla de la sección 7 | 11-nov |
| `docs/especificacion_disparador.md` | Decisiones A a K, casos 7, 8 y 9, referencia al test nuevo, sección 9 sobre la tienda; el 19-nov se actualizó el estado de las pruebas de las decisiones F a K | 12, 14 y 19-nov |
| `fase2/src/comun/modelos.py` | Campo opcional `variant_id` en `Producto` (con valor por defecto; no afecta a las tres versiones); el 23-nov, los tipos `Ajuste`, `Sugerencia` y `ResultadoAjuste` de la modalidad interactiva | 12 y 23-nov |
| `fase2/src/oo/carrito.py` | Se vació antes de que el agente OO lo leyera: se eliminaron las clases abstractas `Disparador`, `ReglaScoring`, `Restriccion`, `Promocion` y `Carrito` del esqueleto. El original sigue en el índice de git | 12-nov |
| `fase2/src/funcional/carrito.py` | Se vació antes de que el agente funcional lo leyera: se quitó el plan de pasos que proponía `reduce`, `takewhile` y `accumulate`. El original sigue en el índice de git | 14-nov |
| `prompts/oo.md` | Se completaron las entradas 01 a 04 con el prompt literal y un resumen de cada respuesta; la 05 lleva el prompt y la respuesta marcada como pendiente; la 06 a la 09 quedan sin usar | 12-nov |
| `prompts/oo.md` y `prompts/funcional.md` | Se agregó la entrada `P-OO-10` y `P-FUN-10` (optimización, adicionales a la serie de nueve), extraídas por programa, y se actualizaron las síntesis y las notas de modelo | 22-nov |
| `prompts/funcional.md` | Se completaron las nueve entradas y la síntesis; los nueve prompts se extrajeron por programa de la transcripción. Se anotó el cambio de modelo entre el prompt 07 y el 08 | 19-nov |
| `prompts/oo.md` | Se completaron las entradas 05 a 09 y la síntesis; los prompts 06 a 09 se copiaron por programa desde la transcripción, y los cinco primeros se compararon por programa con el registro anterior (coinciden salvo espacios en blanco). Se anotó que `P-OO-09` se envió dos veces | 14-nov |
| `prompts/imperativo.md` | Se completaron las entradas 01 a 07 con el prompt literal y un resumen de cada respuesta; la 08 y la 09 se marcaron como no utilizadas | 12-nov |

### Que el asistente no tocó

`fuentes/`, el enunciado, la pauta y el manual APA. No escribió ninguna línea de la lógica del carrito en las versiones imperativa y orientada a objetos.
`fase2/src/funcional/carrito.py` es un esqueleto vacío, sin código.

## 5. Historial de los casos de prueba

`fase2/src/comun/datos_prueba.py` partió con 6 casos y hoy tiene 10. El catálogo (`CATALOGO`) **no se modificó** en ningún momento.

| # | Nombre actual | Cambio |
|---|---|---|
| 0 | reposicion cliente recurrente | Sin cambios |
| 1 | evento navidad con historial | Sin cambios |
| 2 | cliente sin historial ni evento: no hay nada que reponer | **Renombrado.** Antes decía "solo estado de inventario". El contexto no cambió; la especificación final dice que no dispara |
| 3 | evento navidad pero el presupuesto no alcanza para nada | **Modificado.** Antes no tenía evento y la fecha era 15-sep. Con ese contexto el carrito no se disparaba y el caso no probaba el presupuesto. Ahora lleva `evento="navidad"` y fecha 10-dic |
| 4 | catalogo vacio | Sin cambios |
| 5 | compra reciente: no se repite lo que acaba de comprar | **Agregado.** Cliente que compró café hace 5 días |
| 6 | tope de items reducido a uno | Sin cambios de contenido; pasó del índice 5 al 6 por el caso insertado antes |
| 7 | descuento sobre la suma, no linea por linea | **Agregado.** Distingue calcular el porcentaje sobre la suma (524) o por línea (523) |
| 8 | dos compras del mismo sku el mismo dia: gana la ultima | **Agregado.** Cubre la decisión A |
| 9 | compra con fecha futura: se ignora | **Agregado.** Cubre la decisión C |

Clientes agregados: `CLIENTE_COMPRA_RECIENTE`, `CLIENTE_DOS_RECURRENTES`, `CLIENTE_MISMA_FECHA`, `CLIENTE_COMPRA_FUTURA`.

**Los casos 5, 7, 8 y 9 se agregaron para que la especificación sea comprobable, no porque el enunciado los pida.** Los nombres de los
casos 2 y 3 y los índices de la columna "#" cambiaron respecto de lo que el equipo podría haber visto antes. La decisión G y la H tienen prueba
propia en `test_decisiones.py` (creada por el agente OO); las decisiones F, I, J y K **no tienen caso propio**.

## 6. Origen de las reglas y de los resultados esperados

- **La especificación completa fue redactada por el asistente**, incluidas las constantes y todos los valores numéricos. En la
  conversación no consta una revisión del equipo, regla por regla.
- **Las reglas se ajustaron en el proceso**, sobre la propuesta inicial:
  - se pasó de cortar el recorrido al llegar al presupuesto a saltar el producto que no cabe;
  - el stock bajo y la compra reciente pasaron de razones propias a modificadores;
  - se agregó la señal "próximo a vencer";
  - el umbral de envío gratis pasó de 30000 a 25000;
  - la "ventana estacional" se absorbió en el evento y se descartó el "margen".
- **Decisiones del equipo:** las respuestas A a E de `P-IMP-02`. El asistente interpretó la C como "ignorar la compra por completo"; el
  equipo no lo confirmó de forma expresa.
- **Decisiones F, G y H: las propuso el asistente, no el equipo.** Surgieron de las preguntas del agente OO y el asistente eligió las
  respuestas, redactadas dentro de `P-OO-02`. Para G y H comprobó antes cómo se comportaba la versión imperativa y eligió lo que ya hacía, de
  modo que **la especificación se adaptó al código existente y no al revés**. El equipo no confirmó de forma expresa estas decisiones.
- **Decisiones I, J y K: también las propuso el asistente.** Surgieron de las tres preguntas del agente funcional (topes negativos, carrito sin el
  producto que lo disparó, recorrido completo con `reduce`). El asistente comprobó ejecutándolas que las versiones imperativa y OO ya se
  comportaban igual y eligió esas respuestas, así que de nuevo **la especificación se adaptó al código existente**. El equipo las envió dentro de
  `P-FUN-02` sin objeción expresa en lo que el asistente leyó.
- **Los resultados esperados no vienen de una fuente independiente.** Salen de un script de referencia que escribió el asistente,
  guardado fuera del repositorio, en la carpeta temporal de la sesión (`ref_spec.py`). Ese script es una implementación de la
  especificación. Los valores de `test_casos_esperados.py` se generaron ejecutándolo.

  Consecuencia: si el script y la especificación comparten un error, los valores esperados también lo comparten. El asistente comprobó
  a mano los descuentos de los casos 0, 1 y 7; **los casos 8 y 9 no se comprobaron a mano**. El agente imperativo verificó a mano los
  casos 0, 1, 3, 5, 6 y 7.
- **Los agentes ven los valores esperados.** Los prompts les indican leer las pruebas, que contienen los resultados correctos. Por eso
  que las pruebas pasen indica que el código coincide con lo esperado, y no prueba por sí solo que el agente haya derivado la lógica
  únicamente desde la especificación.
- **Los prompts.** Los redactó el asistente y el equipo los envió. Eso afecta lo que la pauta evalúa como "calidad y pertinencia de los
  prompts". Recomendación dada al equipo: declararlo, editar los prompts con sus palabras, completar el campo "Decisión" con su razonamiento
  y verificar a mano al menos los casos 0, 1 y 7.

## 7. Qué ejecutó

| Comando o acción | Resultado |
|---|---|
| `python --version`, creación de `.venv`, `pip install -r requirements.txt` | Python 3.12.10; se instalaron `pytest`, `requests` y `python-dotenv` |
| `pytest` en `fase2/`, antes de que existiera código | 27, 31, 35 y 73 pruebas omitidas, ninguna aprobada y ninguna fallida |
| `pytest` con la versión imperativa parcial | 4 aprobadas (los casos que no disparan) y el resto omitidas |
| `pytest` con la versión imperativa completa | 34 aprobadas y 78 omitidas |
| `pytest` al momento de este registro | **185 aprobadas, 0 fallidas y 0 omitidas** (19-nov). Antes: 94 y 46 omitidas al cerrar la versión OO (14-nov); 102 y 38 omitidas con la funcional en el paso 3; 140 con la funcional completa; 158 tras las pruebas de I, J y K |
| Un programa que genera 20.000 contextos al azar (0 a 14 productos, historiales con fechas en los bordes de 13, 14, 23, 24, 29, 30 y 31 días y también futuras, eventos y stocks variados, topes de 0 a 10 y de 0 a 3) y compara `clave()` entre las tres versiones | **0 diferencias y 0 excepciones**; 4.909 contextos dispararon un carrito. El generador es del asistente, usa SKU únicos y no ejercita SKU repetido ni `stock=None`; el programa no está en el repositorio |
| Un programa que mide el mejor tiempo de 3 ejecuciones de `armar_carrito` con catálogos y historiales aleatorios | 200×500: imperativa 0,3 ms, OO 3,9 ms, funcional 5,9 ms. 1000×2500: 1,5, 74,6 y 127,2 ms. 2000×5000: 3,0, 342,4 y 557,0 ms. Resultados idénticos en las tres. **No se examinó por qué la imperativa es mucho más rápida**: solo se sabe, por los agentes OO y funcional, que ellos recorren el historial entero por cada producto |
| Un fragmento que ejecuta las versiones imperativa y OO con el primer producto del caso 0 duplicado en el catálogo, y con `stock=None` | El SKU repetido no falla en ninguna (ambas dan 17072); `stock=None` da `TypeError` en ambas. Esto acotó una afirmación demasiado general del agente OO (`P-OO-09`). No se probó un SKU repetido que llegue a entrar dos veces al carrito: eso lo comprobó el agente |
| Un fragmento que ejecuta la versión imperativa con dos contextos de ambigüedad | Con dos líneas de reposición cuyo 5 % suma 0, el nombre `pack-reposicion` se agrega con descuento 0; con `evento="recurrente"` se aplica `descuento-evento` (base de las decisiones G y H) |
| Un fragmento que ejecuta las versiones imperativa y OO con tres contextos: un vencido que no cabe en el presupuesto, y topes en 0 o negativos | Ambas dan el mismo resultado: el carrito entra con un producto afín en vez del que lo disparó, y un tope en 0 o negativo no deja entrar ninguna línea (base de las decisiones I y J) |
| Importar los módulos `carrito`, y `git show` del esqueleto OO original | Importan sin errores; el original tenía 5 clases (4 abstractas y `Carrito`) |
| Scripts de apoyo en la carpeta temporal (`ref_spec.py`, `gen_esperados.py`, `parse_chat.py`, `gen_prompts_imp.py`, `gen_prompts_oo.py`, `chk_amb.py`, `chk_fun.py`) | Producen los resultados esperados, el archivo de pruebas esperadas y el registro de prompts. No forman parte del repositorio |
| `git init` y `git add -A` | Repositorio creado, sin commits |

**Que las pruebas pasen significa que el código coincide con resultados que generó el propio asistente (sección 6).** El asistente ejecutó
`pytest` pero no leyó ni auditó el código de las dos versiones.

## 8. Agentes a los que delegó

Seis llamadas al agente de lectura web, sin indicar modelo:

1. El artículo de Shopify, el 11-nov, a petición del usuario de usarlo como fuente.
2. El HOWTO funcional de Python, el 11-nov, porque estaba en `Links.txt` y el usuario pidió leerlo.
3. a 6. La documentación técnica de Shopify, el 12-nov, a petición del usuario, en cuatro llamadas paralelas: productos e inventario, pedidos y
   clientes, webhooks y límites de tasa, y carrito, descuentos y autenticación.

El asistente no controló qué modelo corrió cada una. Todos los informes advirtieron lecturas parciales o resúmenes intermedios. Las cuatro
últimas se lanzaron en paralelo y sus informes llegaron como mensajes de los propios agentes, no como mensajes del usuario.

**Modelos de los agentes de las otras sesiones** (según los metadatos de los archivos de transcripción, que el asistente leyó el 19-nov): en las sesiones imperativa y OO, todos los mensajes del agente figuran como `claude-fable-5-2`. En la sesión funcional, los prompts 01 a 07 los respondió `claude-fable-5-2` y los prompts 08, 09 y `P-FUN-10` `claude-opus-5-5`: el equipo ejecutó `/model` entre el 07 y el 08. En la sesión OO, `P-OO-10` lo respondió `claude-opus-5-5` (los nueve anteriores, `claude-fable-5-2`), y en la imperativa el equipo ejecutó `/model` a `claude-opus-5-5` después de `P-IMP-07`; esos cambios se deducen de los metadatos y de la salida del comando, no de un registro del equipo. El asistente de organización (esta conversación) es otro modelo y no controló cuál usó cada agente.

No delegó la escritura de código en ningún agente: los de las sesiones imperativa, OO y funcional son del equipo.

## 9. Errores del asistente y su corrección

| Qué pasó | Cómo se resolvió |
|---|---|
| Un comando con un archivo muy largo falló por exceso de tamaño, y otro con comillas falló al interpretarse | Se reescribieron con la herramienta de escritura de archivos. No quedó ningún archivo a medias |
| Al ajustar un comentario de `funcional/carrito.py` se pisó el encabezado del paso 4 | Se detectó al revisar el resultado y se restauró en la misma intervención |
| El comentario del esqueleto funcional y la tabla del marco teórico proponen `reduce` para las promociones y la selección, y Ramalho (p. 235) y el HOWTO lo desaconsejan cuando un bucle es más claro | No es un error, pero es una decisión que el equipo debe justificar en el informe si la mantiene |
| El esqueleto de `imperativo/carrito.py` traía un plan de pasos escrito por el asistente que adelantaba el diseño que el agente debía derivar | El agente lo leyó en los prompts 01 a 03, así que ese diseño no fue enteramente independiente. En la versión OO el esqueleto se vació antes del primer prompt |
| `demo.py` se entregó sin haberse ejecutado y tenía cinco defectos | Los encontró y corrigió el agente imperativo en el prompt 07 |
| En una respuesta al usuario dije que los siete prompts del chat imperativo "coinciden con los que redacté", pero solo comparé el inicio y el final de cada uno | Los prompts del registro se copiaron del archivo de la sesión por programa, así que son literales; lo que no se comprobó fue que no hubiera ediciones intermedias respecto de los borradores |
| Le dije al usuario que el diseño OO tenía "cerca de 35 clases", y lo escribí así en `P-OO-02`; el agente había propuesto 32 | El agente lo corrigió por su cuenta al responder ("el diseño anterior tenía 32 clases") |
| Asumí una fecha límite del 15 de noviembre (o ya vencida el 8) según los documentos y se lo comuniqué al usuario como urgencia; el plazo real es el 29. En consecuencia recomendé comprimir los prompts de la versión funcional | Se retiró esa recomendación en cuanto el equipo informó la fecha. Una frase de esa respuesta sobre el plazo ("ya pasa de las 12 horas del 12 de noviembre") tampoco tenía sentido |
| Ante la instrucción "redacta el prompt 8", cuando ninguna sesión estaba en ese punto, supuse que se refería a la versión funcional y redacté `P-FUN-02` | Lo dije expresamente en la respuesta y ofrecí aclarar; el equipo confirmó después qué prompts había enviado |
| `P-OO-05` decía que el carrito lanza "dos" `ValueError`; son tres | El agente lo corrigió al ejecutar y lo dejó indicado en la respuesta |
| `P-OO-07` pedía diagramas con "relaciones de composición"; lo correcto en ese diseño es la agregación | El agente dibujó agregación y explicó por qué |
| Al redactar `P-OO-09` presenté la discrepancia sobre el SKU repetido a partir de una sola prueba mía (el primer producto del caso 0), que no cubre todos los casos | En el prompt lo planteé como algo a verificar, no como un hecho; el agente concluyó que su afirmación era demasiado general |
| `P-OO-10` tiene un error de redacción mío ("las mismas tamaños") | No afectó la respuesta; se dejó literal en el registro y se anotó |
| Envié a los dos agentes (OO y funcional) los prompts de optimización para ejecutarlos a la vez, y cada uno modifica una versión distinta mientras el otro mide | La tabla "después" de cada uno incluye a la otra versión en distintos momentos; el agente funcional lo notó. Las cifras de este registro son las que yo medí después de ambos |
| El agente OO declaró que un `Grep` sobre todo `fase2` le devolvió una línea de `funcional/carrito.py`, y mi prompt prohibía leer esa carpeta sin advertir que una búsqueda amplia podía incluirla | Se registró como contaminación menor declarada. El prompt debió restringir la búsqueda a su carpeta |
| Al redactar `P-FUN-09` estimé que la suite quedaría entre 158 y unas 175 pruebas; el agente escribió 27 pruebas y quedó en 185 | Era una estimación y se dijo como tal. Se anota porque la cifra fue menor que la real |
| Una lectura de la sesión funcional devolvió "sin mensajes" mientras el agente trabajaba, y el recuento de mensajes cambió entre lecturas (171 y 74) | No se redactó el prompt siguiente hasta que la sesión pasó a "idle" y se pudo leer la respuesta. No se averiguó la causa del cambio de recuento |
| Tres afirmaciones imprecisas en una versión anterior de este registro (mensajes leídos de la otra sesión, casos verificados a mano, fechas de los prompts) | Se corrigieron al releerlo |

## 10. Lo que el asistente no hizo ni verificó

- No escribió ninguna versión del carrito ni revisó línea a línea las que escribieron los agentes.
- No leyó completas las sesiones OO y funcional después de los primeros prompts: solo las respuestas más recientes. El estado de cada versión se conoce por lo que informó cada agente y por la ejecución de `pytest`.
- No comprobó que las fuentes web sigan publicadas tal como se leyeron, ni sus fechas.
- No revisó ortografía ni formato del informe, que aún no existe.
- No abrió el archivo `Links.txt` del enlace de IA generativa ni el libro de FastAPI.
- `prompts/funcional.md` y `prompts/oo.md` quedaron completos, pero los resúmenes de las respuestas (campos "Qué produjo", "Acierto", "Falla", "Corrección" y "Decisión") los escribió el asistente leyendo las respuestas del agente y no el equipo.
- No renderizó los diagramas Mermaid de `P-OO-07` ni de `P-FUN-07`; el agente funcional declaró "no comprobado" su sintaxis.
- No revisó el código de las optimizaciones de `P-OO-10` y `P-FUN-10`: se conocen por los informes de los agentes, por `pytest` (218 aprobadas) y por `medir_rendimiento.py`, que el asistente ejecutó (2000×5000: imperativa 3,1 ms, OO 8,5 ms, funcional 13,2 ms).
- La sesión imperativa recibió una pregunta fuera de la serie de prompts ("qué tan válido fue desarrollar sin haber conectado") y su respuesta quedó desactualizada frente a la integración ya probada; no está registrada en `prompts/imperativo.md`.
- No revisó línea a línea `funcional/carrito.py` ni `test_extensibilidad_funcional.py`, ni comprobó los nueve casos de datos inválidos y los números de línea que cita el agente funcional.
- No verificó que `test_extensibilidad_funcional.py` demuestre que el punto de entrada real sea extensible: el agente declaró que usa una réplica de la composición porque `armar_carrito` no recibe tablas.
- La prueba aleatoria entre versiones usa el generador y los bordes que el propio asistente eligió, y no cubre SKU repetido ni `stock=None`, donde las versiones sí se comportan distinto.
- No verificó que `test_extensibilidad_oo.py` pruebe de verdad lo que dice: solo comprobó que las 22 pruebas pasan y leyó los nombres de las funciones. Tampoco comparó `carrito.py` contra una copia anterior para confirmar que los prompts 08 y 09 no lo modificaron.
- No verificó los resultados esperados con una fuente independiente.
- No hizo una comprobación de equivalencia entre las versiones imperativa y orientada a objetos más allá de que ambas pasan las mismas pruebas y de las comprobaciones puntuales de la sección 7.

## 11. Texto sugerido para el informe

> Durante el trabajo se utilizó un asistente de IA generativa (Claude, mediante Claude Code) con dos funciones. Primero, como
> ayudante de organización y verificación: elaboró el plan de trabajo, la estructura del repositorio, una especificación del componente,
> los datos de prueba y un conjunto de resultados esperados, además de borradores de marco teórico con referencias en formato APA 7.
> Segundo, como apoyo en la redacción de los prompts, que el equipo editó y envió. La implementación del componente en cada paradigma se
> realizó con agentes de codificación en sesiones separadas, cuyo proceso se registra en la carpeta `prompts/`. Los valores esperados de
> las pruebas fueron calculados con un programa de referencia elaborado por el asistente, por lo que no constituyen una fuente independiente,
> y las decisiones de especificación F a K fueron propuestas por el asistente.

Ajusten este párrafo a lo que realmente ocurra en el resto del trabajo. En particular, la frase "que el equipo editó" solo es verdadera si ocurre.

## 12. Fusión de los aportes del equipo (28 y 29-nov-2026)

A petición del usuario, el asistente fusionó `informe/Informe_Final2.docx` (aportes del equipo) con los archivos fuente del informe.

- **Delegaciones:** un agente Claude Opus extrajo de las transcripciones los prompts que faltaban (P-IMP-08 y 09, P-OO-11 y 12, los de la
  modalidad interactiva), las fechas y los diagramas del P-OO-07. Gemini 4 Hydrogen (por Antigravity CLI) revisó una copia sin nombres del
  informe y del código. El usuario pidió también delegar en "og" (Jarvis); no se pudo, porque no recibe tareas desde la sesión, y su parte la
  hizo el agente Opus.
- **Modificado:** `informe/01` y `03` a `08`, `informe/construir_docx.py` (portada), `prompts/imperativo.md`, `oo.md`, `funcional.md` y
  `modalidad_interactiva.md`; creados `informe/anexos/diagramas_oo.md` e imágenes en `informe/capturas_informe/`.
- **Cambios del asistente sobre el texto del equipo:** paso a tercera persona, ortografía, unión de las dos versiones de los casos 0, 1 y 7,
  letras de las citas de Shopify, una cita nueva (Nuvemshop), correcciones de la explicación del código y del aporte declarado en la versión
  orientada a objetos, y la frase de 7.3 sobre la responsabilidad del equipo.
- **Corrección de un registro propio:** la nota de `modalidad_interactiva.md` atribuía al asistente el ejemplo de presupuesto inexacto; según
  la transcripción lo escribió primero el agente en el P-IMP-08 y el P-IMP-09 lo repitió.
- **No verificado:** que el reparto de tareas declarado en 1.3 sea correcto, la valoración sobre Tiendanube (salvo los borradores de pedido) y
  cada frase de los análisis ampliados 5.1.3 y 5.2.3, revisados por muestreo y por Gemini.

## 13. Ajustes finales antes de la entrega (29-nov-2026)

Pedidos por el usuario después de la revisión de cumplimiento de la pauta. Hechos por el asistente:

- Citas APA agregadas en las secciones 4, 5.1, 5.3, 5.4, 6 y 7. Solo usan referencias ya listadas y afirmaciones que constaban como verificadas el 24-nov en el marco teórico; las fuentes no se volvieron a abrir. El texto que las introduce lo redactó el asistente.
- 6.3: cuatro niveles de verificación y el párrafo de límite movido después del cuarto. 7.4: se quitó la nota entre corchetes.
- 4.3: se agregó el comando del borrador #D2, recuperado del historial de la sesión de integración (22-nov 00:06 UTC, 21-nov en Chile).
- 3: la contraseña de la tienda se entrega a la profesora en persona (dato del usuario).
- Prompts: se quitaron las líneas de plantilla "Responsable: (nombre)" y "Se llenan en el momento". No se tocó ningún texto de prompt.
- Diagrama de clases girado 90 grados para que se lea impreso (`50_diagrama_clases_girado.png`).
- RUT faltante en la portada: se lee de `informe/portada_rut.local`, agregado a `.gitignore`.

## 14. Aporte del integrante 2 y datos actuales de la tienda (29-nov-2026)

- Secciones 1.1, 1.2 (cuatro razones y restricciones) y 1.4: se usó el texto enviado por un integrante, con "s.f." unificado; el asistente le repuso las notas de fuente. No se incorporaron su tabla de Tiendanube (afirmaciones y citas sin comprobar), su sección 3 ni sus referencias.
- Sección 3: corregidos los datos sobre imágenes, cabecera y formato de moneda (consulta de solo lectura con las credenciales del `.env`, 29-nov); figura 1 reemplazada por la portada que envió el integrante.
- Justificación de colores y tipografías: **redactada por el asistente a pedido del usuario**; no había una razón registrada (`fase1_configuracion.md` la tenía como pendiente). El equipo debe estar de acuerdo y poder defenderla.
- 6.2: ejecución de `integrar.py` sin `--crear` hecha por el usuario. 6.3 y 7.2: citas ajustadas tras la revisión con Gemini.
- 1.3: el usuario confirmó el párrafo de reparto de responsabilidades; se quitó la marca de pendiente.

## 15. Revisión final contra la pauta y entrega del programa (29-nov-2026)

El usuario pidió revisar por última vez el enunciado y la pauta, y aprobó las correcciones propuestas.

- Títulos de 4.1, 5.x.1, 5.x.3, 5.x.4, 5.x.6, 5.x.7 y 6.2 igualados al índice obligatorio de la pauta.
- Restos de borrador: «este borrador» (5.1.4 y 5.2.4), «Ambos prompts» sin antecedente (5.1.2) y «Pendiente» sobre P-SHO en `prompts/modalidad_interactiva.md`.
- 7.3: la declaración de uso de IA ahora nombra Claude Opus y Sonnet, Gemini como apoyo de revisión y los aportes del equipo.
- Sección 6: se indica que el programa se entrega en `informe/Carrito_Evento_Especial_programa.zip` (carpeta `fase2`, `requirements.txt`, dos especificaciones y `LEEME.md`, redactado por el asistente). Sin `.env` ni datos personales.
- Comprobado sobre el ZIP descomprimido, con el entorno virtual ya instalado: 473 pruebas aprobadas, `demo.py` en los casos 0 a 9 y `demo_en_vivo.py` sin diferencias. No se probó la instalación desde cero ni `--crear`.
- El usuario pidió incluir en el ZIP los documentos citados en el informe, salvo este registro. Se agregaron; después el usuario aprobó sacar `docs/revision_borrador_informe.md` y `informe/00_estructura_y_matriz.md`. Quedan fuera esos tres archivos, aunque el informe los cita. En la copia del ZIP de la salida de pruebas se quitó la ruta personal.

- 19:06 a 19:08, a pedido del usuario y sin regenerar el Word (tiene ediciones hechas a mano): corregida en 2.1 la frase «conocía mejor los lenguajes imperativos» y agregada en la sección 6 la frase sobre los documentos citados disponibles a solicitud; índice actualizado.
- 19:21, a pedido del usuario, tras la respuesta de Gemini que el usuario pego: quitadas del Anexo A las notas internas sobre reescritura y puntaje antiguo, agregado el 2009 a la cita de Van Rossum (frase comprobada en el libro de Ramalho, fecha por busqueda web) y pasada a tercera persona una nota. Mismos cambios en prompts/ y ZIP rehecho.

## 16. Presentación final (30-nov-2026)

La profesora indicó una presentación de cuatro partes (Objetivo, Estrategia, Demo y Conclusiones; 30 minutos con preguntas). El usuario envió la presentación, el guion y la justificación de un integrante y pidió evaluarlos y ajustarlos al informe.

- El asistente redactó `presentacion/Presentacion_Carrito.pptx` (15 diapositivas, con notas) y `presentacion/Guion_presentacion.docx`, conservando los colores y la idea del integrante. Los archivos originales no se modificaron.
- Se quitaron las menciones a ChatGPT y GPT-6, que no constan en el informe ni en los registros.
- Comandos de la demostración ejecutados sin escribir en la tienda (`integrar.py` sin `--crear`, `interactivo.py` en consola, `demo_en_vivo.py`, `pytest`). No se ejecutó `--crear` ni la página local.
- El reparto entre cuatro personas es una propuesta del asistente. El equipo debe revisar y poder explicar todo.

1-dic-2026:

- El usuario asumió el papel de Persona 3. El asistente le explicó su parte y, a pedido suyo, creó `presentacion/Comandos_Persona_3.docx` (comandos y salida esperada).
- Ejecutado sin escribir en la tienda: `integrar.py` sin `--crear` (total 22.784 en las tres versiones), una lectura del catálogo y `demo_en_vivo.py --partes auto`. No se ejecutó `--crear`; esa salida y lo que se vería en el panel salen del código.
- 19:30, a pedido del usuario: se regeneraron `presentacion/Guion_presentacion.docx` y `presentacion/Comandos_Persona_3.docx` (el guion no tenía cambios hechos a mano desde el 30-nov). Se pasó la demostración a la terminal de VS Code, se corrigió la frase «disparo por fecha» (el evento lo entrega quien ejecuta el programa; no hay calendario en el código) y se agregaron respuestas a las preguntas que la profesora hizo a otros grupos y a las del usuario sobre eventos, datos de la tienda, modalidad interactiva e integración. Las respuestas sobre qué paradigma fue más útil o más fácil de guiar para la IA no tienen respaldo en los registros y se marcan así en el guion. La demostración de cambiar un dato en la tienda no se probó.
