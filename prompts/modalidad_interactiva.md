# Modalidad interactiva: prompts adicionales (23-nov-2026)

Prompts enviados después de la serie de nueve de cada paradigma, para cumplir con la modalidad interactiva que pide el índice del informe
(secciones 4.2 y 6.2 de la pauta nueva). Los redactó el asistente de organización y los envió **él mismo** a las sesiones por la herramienta
de mensajes entre sesiones, por instrucción del usuario ("manda los prompts… no me preguntes"). Se numeran fuera de la serie, como los
prompts 10 de optimización.

**Textos literales (extraídos el 28-nov-2026).** Los textos de P-IMP-10, P-FUN-11 y P-INT-05 se extrajeron por programa de la
transcripción de cada sesión y están al final de este archivo; los de P-OO-11 y P-OO-12 están en `prompts/oo.md`, con su entrada completa.
El texto literal de P-SHO, que pedía etiquetar productos en la tienda, no se incluye: se envió a una sesión del proyecto ShopifyC, cuya transcripción no está
entre las de este proyecto. Los resultados de la tabla son un resumen de los informes de los agentes y de lo que el asistente ejecutó
(`pytest` desde `fase2`).

| Prompt | Sesión | Qué pedía | Resultado según el agente | Lo que el asistente comprobó |
|---|---|---|---|---|
| P-IMP-10 | imperativa | Nota de diseño de ≤25 líneas e implementación de `ajustar_carrito` | 54 casos de aceptación y 6 pruebas propias; `armar_carrito` sin cambios (árbol sintáctico) | `-k imperativo`: 60 pasan |
| P-OO-11 | OO | Ídem, con un objeto por acción | 54 casos y 19 pruebas propias; 12 clases nuevas (34 en total); `armar_carrito` sin cambios. Falló la prueba antigua de las 22 clases | Los 182 de casos, equivalencia y propias pasan |
| P-OO-12 | OO | Corregir solo `test_extensibilidad_oo.py` (`== 22`) | Suite en 456 pasan | 456 pasan, 0 fallan |
| P-FUN-11 | funcional | Ídem, con un `reduce` sobre los ajustes | 54 casos y 15 pruebas propias; sin cambios en `armar_carrito` | `-k funcional`: 69 pasan |
| P-INT-05 | integración | `interactivo.py`: página local con ✔ y ✘ y modo terminal | 17 pruebas nuevas; probado en vivo en solo lectura (H3 y H6 coinciden); un fallo propio (marca `﻿` de PowerShell) corregido | Suite completa: 473 pasan, 0 fallan. El asistente no abrió la página ni probó `--crear` |
| P-SHO (etiquetas) | ShopifyC | Agregar `complemento:SKU` a productos | Aplicadas con aprobación del usuario: PRE-001 y MOL-001 → `complemento:CAF-001`; FIL-001 → `complemento:CAF-002`. No se creó la cafetera | No comprobado por el asistente |

## Notas para el informe

- **Errores propios del asistente:** el prompt P-IMP-09 dio un ejemplo de presupuesto con el orden de candidatos equivocado (lo detectó el agente);
  el `armar_carrito` de las tres versiones no cambió, y la única prueba que falló fue una suposición frágil de la versión OO (exigía 22 clases).
- **Decisiones del equipo/asistente:** L a U de `docs/especificacion_interactiva_v2.md`. Los resultados esperados de `tests/test_interactivo_casos.py`
  los calculó el asistente con un script aparte; no son una fuente independiente.
- **Lo que no se probó:** `--crear` en vivo desde la modalidad interactiva, el aspecto en otros navegadores y la lectura tecla por tecla en una consola real.

## Textos literales de los prompts

Los cuatro primeros llegaron a cada sesión como mensaje de otra sesión de Claude ("Contenido de la carpeta", el asistente de organización).
Se copia el contenido del mensaje, sin el encabezado ni la nota que agrega la aplicación. Las horas son de Chile (UTC-3).

### P-IMP-10

Sesión imperativa, 23-nov-2026 a las 11:43 (marca UTC 2026-11-23T14:43Z).

```text
Prompt P-IMP-10 · Modalidad interactiva: diseño breve e implementación (versión imperativa)

Contexto: el índice del informe exige una segunda modalidad de uso, en la que el cliente ajusta la propuesta del carrito. Está definida en docs/especificacion_interactiva_v2.md (complementa docs/especificacion_disparador.md; armar_carrito NO cambia). Léelos completos.
Ya existen, creados por el asistente de organización, y NO debes modificarlos:
- los tipos Ajuste, Sugerencia y ResultadoAjuste en fase2/src/comun/modelos.py;
- CATALOGO_COMPLEMENTOS y CASOS_COMPLEMENTOS en fase2/src/comun/datos_prueba.py;
- fase2/tests/test_interactivo_casos.py, con los casos de aceptación calculados a mano (sus pruebas se omiten mientras ajustar_carrito no exista).

Tarea: implementar ajustar_carrito(ctx, propuesta, ajustes) -> ResultadoAjuste en fase2/src/imperativo/carrito.py, con estilo imperativo.

Reglas de la sesión:
- Sigue prohibido leer fase2/src/oo/, fase2/src/funcional/ y prompts/. No hagas Grep sobre todo fase2: busca solo en tu carpeta, en docs/ y en tests/test_interactivo_casos.py.
- Puedes modificar SOLO fase2/src/imperativo/carrito.py (agregar ajustar_carrito y lo que necesites, sin cambiar la lógica de armar_carrito) y crear el archivo nuevo fase2/tests/test_interactivo_imperativo.py.
- Otros dos agentes implementan a la vez las otras versiones. Si la suite completa falla por archivos que no son tuyos, no los toques: repórtalo.
- No me hagas preguntas. Si encuentras una ambigüedad, elige la lectura más literal de la especificación, impleméntala y anótala en el informe final con la sección citada.

Pasos:
1. Antes de editar, escribe en el chat una nota de diseño de máximo 25 líneas: cómo modelas esto de forma imperativa (bucle que muta la lista de líneas y la de rechazos; dónde queda contenida la mutabilidad), qué reutilizas del paso 4 y del paso 5, qué tendrías que duplicar, y las ambigüedades que ves con la decisión que tomas. No esperes respuesta: sigue.
2. Implementa, incluida la acción descartar (sección 3.6), las sugerencias (3.5) y el recálculo de promociones con las definiciones evaluadas con ctx, nunca leyendo el texto del motivo.
3. Escribe pruebas propias en test_interactivo_imperativo.py: que ctx y propuesta no se modifican (copia profunda antes y después), que los rechazos conservan el orden, que agregar sobre una propuesta NO_DISPARADO funciona, y las precondiciones que quedan sin validar (acción desconocida), documentando lo que ocurre hoy sin afirmar que esté bien.
4. Verificación: ejecuta desde fase2 ..\.venv\Scripts\python.exe -m pytest tests/test_interactivo_casos.py -k imperativo y después la suite completa. Comprueba que armar_carrito no cambió comparando el árbol sintáctico sin docstrings antes y después con el MISMO intérprete.
5. Informe final: qué hiciste, resultados (pasan, fallan, omitidas), lo que no comprobaste, las decisiones que tomaste tú sin que se pidieran, y los errores que cometiste y cómo los corregiste. Si algo no se ejecutó, escribe "no comprobado". No hagas commit.
```

### P-OO-11 y P-OO-12

Sesión orientada a objetos, 23-nov-2026 a las 11:43 y a las 11:51. El texto literal y la entrada completa de cada uno están en
`prompts/oo.md`. El P-OO-12 se ejecutó a las 17:44, después de que el usuario escribiera "Inténtalo de nuevo", porque la sesión había
llegado al límite de uso.

### P-FUN-11

Sesión funcional, 23-nov-2026 a las 11:43 (marca UTC 2026-11-23T14:43Z).

```text
Prompt P-FUN-11 · Modalidad interactiva: diseño breve e implementación (versión funcional)

Contexto: el índice del informe exige una segunda modalidad de uso, en la que el cliente ajusta la propuesta del carrito. Está definida en docs/especificacion_interactiva_v2.md (complementa docs/especificacion_disparador.md; armar_carrito NO cambia). Léelos completos.
Ya existen, creados por el asistente de organización, y NO debes modificarlos:
- los tipos Ajuste, Sugerencia y ResultadoAjuste en fase2/src/comun/modelos.py;
- CATALOGO_COMPLEMENTOS y CASOS_COMPLEMENTOS en fase2/src/comun/datos_prueba.py;
- fase2/tests/test_interactivo_casos.py, con los casos de aceptación calculados a mano (sus pruebas se omiten mientras ajustar_carrito no exista).

Tarea: implementar ajustar_carrito(ctx, propuesta, ajustes) -> ResultadoAjuste en fase2/src/funcional/carrito.py, con estilo funcional.

Reglas de la sesión:
- Sigue prohibido leer fase2/src/imperativo/, fase2/src/oo/ y prompts/. No hagas Grep sobre todo fase2: busca solo en tu carpeta, en docs/ y en tests/test_interactivo_casos.py.
- Puedes modificar SOLO fase2/src/funcional/carrito.py (agregar lo que necesites, sin cambiar la lógica de armar_carrito) y crear el archivo nuevo fase2/tests/test_interactivo_funcional.py.
- Otros dos agentes implementan a la vez las otras versiones. Si la suite completa falla por archivos que no son tuyos, no los toques: repórtalo.
- No me hagas preguntas. Si encuentras una ambigüedad, elige la lectura más literal de la especificación, impleméntala y anótala en el informe final con la sección citada.

Pasos:
1. Antes de editar, escribe en el chat una nota de diseño de máximo 25 líneas: cómo modelas esto de forma funcional (un reduce sobre los ajustes con un estado inmutable (líneas, rechazos, descartadas); funciones puras; sin bucles ni mutación), cómo reutilizas el reduce del paso 5, qué tendrías que duplicar, y las ambigüedades que ves con la decisión que tomas. No esperes respuesta: sigue.
2. Implementa, incluida la acción descartar (sección 3.6), las sugerencias (3.5, con comprehensions y deduplicación sin mutar) y el recálculo de promociones con las definiciones evaluadas con ctx, nunca leyendo el texto del motivo.
3. Escribe pruebas propias en test_interactivo_funcional.py: pureza (mismas entradas, mismo resultado; ctx y propuesta intactos; los ajustes no se mutan), que ajustar_carrito y sus auxiliares no usan for ni while (comprobación por árbol sintáctico, al estilo de las pruebas de pureza que ya existen), que los rechazos conservan el orden y que agregar sobre una propuesta NO_DISPARADO funciona.
4. Verificación: ejecuta desde fase2 ..\.venv\Scripts\python.exe -m pytest tests/test_interactivo_casos.py -k funcional y después la suite completa. Comprueba que armar_carrito no cambió comparando el árbol sintáctico sin docstrings antes y después con el MISMO intérprete.
5. Informe final: qué hiciste, resultados (pasan, fallan, omitidas), lo que no comprobaste, las decisiones que tomaste tú sin que se pidieran, y los errores que cometiste y cómo los corregiste. Si algo no se ejecutó, escribe "no comprobado". No hagas commit.
```

### P-INT-05

Sesión de integración. Hay dos textos distintos con el mismo título.

**Primera versión**, pegada en el chat por el usuario el 23-nov-2026 a las 11:39 (marca UTC 2026-11-23T14:39Z). El agente alcanzó a iniciar dos
acciones (un plan y un listado de archivos) y, catorce segundos después del envío, la transcripción registra "[Request interrupted by user
for tool use]"; no hubo informe sobre esa versión:

```text
Prompt P-INT-05 · Programa interactivo con ✔ y ✘

Contexto: las tres versiones ya tienen ajustar_carrito (docs/especificacion_interactiva_v2.md, secciones 3 y 9). Crea fase2/interactivo.py, que es solo la capa de pantalla: toda la lógica es ajustar_carrito, y nada de esto se programa dentro de las tres versiones.

Argumentos: --correo, --version (imperativa|oo|funcional), --fecha, --env opcional, --crear (igual que en integrar.py) y --terminal (por defecto se abre la página local).

Flujo:
1. Obtiene el cliente y el catálogo en solo lectura. Pide el evento (puede quedar vacío) y el presupuesto, que escribe el cliente porque Shopify no lo tiene.
2. Arma la propuesta con la versión elegida y la muestra.
3. Conserva la lista completa de Ajuste en memoria y se la entrega entera a ajustar_carrito cada vez.
4. Cada acción del cliente agrega un Ajuste a esa lista y se vuelve a mostrar el carrito:
   - ✘ en una línea: quitar. Botones − y +: cambiar (el − se desactiva cuando la cantidad es 1).
   - ✔ en una sugerencia: agregar. ✘ en una sugerencia: descartar.
5. Las sugerencias se muestran DENTRO del carrito, debajo de las líneas, en un bloque "Te sugerimos" que no suma al total. Los rechazos se muestran como mensajes junto al carrito.
6. "Confirmar pedido": sin --crear, muestra lo que se crearía y no escribe en la tienda; con --crear, crea el borrador de pedido con las líneas del carrito final y muestra el enlace de pago. Las sugerencias no aceptadas no van al pedido.

Modo página local:
- Solo la biblioteca estándar (http.server). Escucha únicamente en 127.0.0.1, en un puerto libre. Sin CDN, sin fuentes ni librerías externas: debe verse sin internet.
- Una sola página. Usa formularios con botones (sin JavaScript) para que sea simple y robusta.
- Escapa todo texto que venga de la tienda (nombres de producto, etiquetas) para que no se interprete como HTML.
- Incluye un token aleatorio por sesión en los formularios y lo verifica. No imprimas ni guardes credenciales en la página ni en los registros.
- Diseño sencillo y legible: tabla del carrito, bloque de sugerencias, totales y el botón de confirmar. Botones ✔ y ✘ visibles y con texto accesible (aria-label).

Modo --terminal: el mismo flujo con una sola tecla (Enter o "s" para ✔ y "n" para ✘; en las líneas, comandos "quitar SKU" y "cantidad SKU N"). En PowerShell 5.1 los símbolos pueden verse mal: usa texto simple y dilo.

Comprueba que tienda_api.py entrega como etiquetas las que empiezan con "complemento:". Si no, corrígelo y dilo.

Pruebas sin red: una tienda simulada; levanta el servidor en un hilo y recorre con http.client agregar PRE-001, aceptar el café, descartar una sugerencia, quitar y confirmar, con la versión imperativa; comprueba que las tres versiones dan el mismo carrito final y que el HTML escapa un nombre con <script>. Actualiza INTEGRACION.md con las instrucciones de ambas modalidades. Prueba en vivo solo en lectura (sin --crear). Ejecuta la suite completa. Si algo no se pudo comprobar, escribe "no comprobado". No hagas commit.
```

**Segunda versión**, la que se ejecutó: llegó como mensaje del asistente de organización a las 11:51 (marca UTC 2026-11-23T14:51Z). A
diferencia de la primera, enumera las etiquetas `complemento:` que ya están en la tienda, indica el estado de la suite (454 pasan y 2 fallan)
y pide no hacer preguntas:

```text
Prompt P-INT-05 · Programa interactivo con ✔ y ✘

Contexto: las tres versiones ya tienen ajustar_carrito(ctx, propuesta, ajustes) -> ResultadoAjuste (docs/especificacion_interactiva_v2.md, secciones 3 y 9; tipos Ajuste, Sugerencia y ResultadoAjuste en src/comun/modelos.py). Crea fase2/interactivo.py: solo la capa de pantalla. Toda la lógica es ajustar_carrito; nada de esto va dentro de las tres versiones. No hagas preguntas: decide con lo escrito y anota las decisiones.

Argumentos: --correo, --version (imperativa|oo|funcional), --fecha, --env opcional, --crear (igual que integrar.py: sin él no se escribe nada en la tienda) y --terminal (por defecto, página local).

Flujo: 1) obtiene cliente y catálogo en solo lectura; pide evento (puede quedar vacío) y presupuesto (lo escribe el cliente, Shopify no lo tiene). 2) arma la propuesta con la versión elegida y la muestra. 3) conserva la lista completa de Ajuste en memoria y se la entrega entera a ajustar_carrito cada vez. 4) ✘ en una línea = quitar; botones − y + = cambiar (− desactivado con cantidad 1); ✔ en una sugerencia = agregar; ✘ en una sugerencia = descartar. 5) las sugerencias se muestran DENTRO del carrito, debajo de las líneas, en un bloque "Te sugerimos" que no suma al total; los rechazos se muestran como mensajes. 6) "Confirmar pedido": sin --crear muestra lo que se crearía; con --crear crea el borrador y muestra el enlace de pago. Las sugerencias no aceptadas no van al pedido.

Página local: solo biblioteca estándar (http.server), escucha solo en 127.0.0.1 en un puerto libre, sin CDN ni librerías externas, formularios con botones sin JavaScript, escapa todo texto de la tienda (html.escape), token aleatorio por sesión verificado en los formularios, nunca imprimas ni muestres credenciales. Diseño simple y legible; botones ✔ y ✘ con aria-label.
Modo --terminal: mismo flujo con una tecla (Enter o s = ✔, n = ✘; comandos "quitar SKU" y "cantidad SKU N"); en PowerShell 5.1 usa texto simple si los símbolos se ven mal.

Comprueba que tienda_api.py entrega como etiquetas las que empiezan con "complemento:" (en la tienda ya están: PRE-001 y MOL-001 → complemento:CAF-001; FIL-001 → complemento:CAF-002) y corrígelo si no.

Pruebas sin red con una tienda simulada: levanta el servidor en un hilo y recorre con http.client agregar PRE-001, aceptar el café, descartar una sugerencia, quitar y confirmar con la versión imperativa; comprueba que las tres versiones dan el mismo carrito final y que el HTML escapa un nombre con <script>. Actualiza INTEGRACION.md con el uso de ambas modalidades. En vivo, solo lectura (sin --crear). Ejecuta la suite completa desde fase2 (hoy: 454 pasan y 2 fallan en test_extensibilidad_oo.py por una prueba que exige 22 clases; no las toques). Si algo no se pudo comprobar, escribe "no comprobado". No hagas commit.
```

La sesión respondió de inmediato que había llegado al límite de uso ("You've hit your 5-hour limit"); el usuario escribió "Inténtalo de
nuevo" a las 17:44 y el agente ejecutó el prompt desde entonces.
