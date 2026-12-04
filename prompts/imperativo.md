# Prompts — versión imperativa

Componente: carrito por evento o estado · Paradigma **imperativa**
Código: `fase2/src/imperativo/carrito.py`

> Nueve entradas: 01–03 iniciales, 04–06 de completado, 07–09 finales.
> Ver `prompts/README.md`.

**Origen de este registro.** Se completó el 12-nov-2026 a partir de la sesión de Claude Code "Carrito e-commerce imperativo: diseño"
(`local_9201ffd5-6659-4451-92b7-5d37edfe34b0`), cuyos 403 mensajes se leyeron para extraer los prompts literales y las respuestas.
Los siete prompts se redactaron con apoyo del asistente de organización (ver `docs/registro_asistente.md`). Las respuestas del agente se
resumen aquí; el texto completo está en esa sesión.

**Actualización (28-nov-2026).** Las fechas de los prompts 01 a 07 se tomaron de la marca de tiempo de cada mensaje en la transcripción
de esa sesión, convertida de UTC a hora de Chile (UTC-3). Los prompts 08 y 09, que figuraban como "no utilizado", sí se enviaron en la
misma sesión (21 y 22 de noviembre): sus entradas se completaron con el texto literal extraído por programa de la transcripción y con lo
que muestran las respuestas del agente. El prompt 10 (modalidad interactiva) está en `prompts/modalidad_interactiva.md`.

**Cómo se usó el agente.** Una única sesión para toda la versión, con el marco del proyecto dentro del primer prompt. Los resultados esperados
con que se comparó el código los generó el asistente con un script de referencia, de modo que un acierto significa que el código coincide con la
especificación y no que lo confirme una fuente independiente.

---

### P-IMP-01

- **Fecha:** 11 de noviembre de 2026 (23:59, hora de Chile; marca UTC 2026-11-12T02:59Z)
- **Tramo:** inicial
- **Archivo / commit:** Ninguno: es un prompt de diseño, sin código

**Prompt (literal)**

```text
Estoy desarrollando un componente de e-commerce en Python: un carrito que se arma
solo a partir de un evento o un estado. Debe existir en tres versiones (imperativa,
orientada a objetos y funcional) con comportamiento idéntico. Hoy trabajamos solo
la versión IMPERATIVA, en fase2/src/imperativo/carrito.py.

Antes de responder, lee estos archivos del proyecto:
- docs/especificacion_disparador.md  (las reglas exactas; es la fuente de verdad)
- fase2/src/comun/modelos.py         (Contexto, ResultadoCarrito y demás tipos)
- fase2/src/comun/datos_prueba.py    (los casos de prueba)
- fase2/src/imperativo/carrito.py    (el esqueleto actual)

Paradigma imperativo, tal como lo definimos: estado mutable, asignación y control
de flujo explícito (bucles, condicionales y procedimientos). Variables que se
modifican durante la ejecución. NO se permiten clases propias, ni map/filter/reduce
encadenados, ni comprehensions usadas para armar el pipeline.

TAREA DE ESTE PROMPT: diseñar, NO programar. No escribas ni modifiques ningún archivo
y no incluyas código Python. Entrégame un plan de diseño con:

1. Las variables mutables que van a existir en armar_carrito y qué representa cada
   una (por ejemplo, acumuladores, contadores, el carrito en construcción).
2. Para cada uno de los seis pasos de la especificación, un esbozo en lenguaje
   natural o pseudocódigo de máximo 8 líneas: qué bucle o condicional lo implementa
   y qué variables modifica.
3. Si conviene dividir armar_carrito en procedimientos auxiliares, cuáles, con su
   firma y qué modifican o devuelven. Deben ser funciones simples, no clases.
4. Los casos límite que detectes en la especificación (stock en cero, historial
   vacío, presupuesto que no alcanza, empates de puntaje) y cómo se manejan.
5. Cualquier regla de la especificación que te parezca ambigua o contradictoria.
   No la resuelvas por tu cuenta: pregúntamelo.

Respeta las reglas de la especificación al pie de la letra: los valores numéricos,
el orden de desempate, la división entera para los porcentajes y los textos exactos
de los motivos. No inventes reglas nuevas.
```

**Qué produjo la IA**

Un plan de diseño sin código. Variables mutables de `armar_carrito` en tablas, un esbozo de cada uno de los seis pasos, cuatro procedimientos auxiliares con su firma (`indexar_ultimas_compras`, `dias_desde_ultima_compra`, `clave_orden`, `construir_motivo`), una tabla de casos límite y cinco preguntas sobre ambigüedades de la especificación (A a E). Antes de responder comprobó a mano los casos 0, 1, 3, 5 y 6 contra las reglas.

**Acierto** — qué resolvió correctamente

Respetó las restricciones del paradigma (dicts y listas mutables, `continue` y `break`, ninguna clase). No escribió ni modificó archivos y no incluyó código. Detectó cinco ambigüedades reales en lugar de resolverlas por su cuenta (qué compra gana en un empate de fecha, SKU repetido en el catálogo, compra con fecha futura, base del porcentaje y tipo de ordenamiento) y una discrepancia menor entre el esqueleto (`stock == 0`) y la especificación (`stock > 0`).

**Falla** — qué salió mal, con la salida real

No hubo errores. Límite: el diseño estaba en buena parte implícito en la especificación y en el plan de pasos que traía el esqueleto del archivo, así que el aporte propio del agente fueron las cinco preguntas.

**Corrección** — qué se pidió para repararlo y cómo quedó

No aplica.

**Decisión** — por qué se reformuló así y no de otra manera

El prompt pide solo diseño y ordena preguntar ante una ambigüedad en vez de resolverla. Eso produjo las cinco preguntas, que se respondieron en el prompt 02. Se redactó con apoyo del asistente de IA de la sesión de organización (ver `docs/registro_asistente.md`).

---

### P-IMP-02

- **Fecha:** 12 de noviembre de 2026 (00:29, hora de Chile; marca UTC 2026-11-12T03:29Z)
- **Tramo:** inicial
- **Archivo / commit:** Ninguno: es un prompt de diseño, sin código

**Prompt (literal)**

```text
Respuestas a tus cinco preguntas:

a) La última
b) El catálogo no tiene duplicados
c) Es algo inválido y no penalizar
d) Sumar y luego dividir. Lo importante es que los casos actuales no distinguen las dos lecturas.
e) sort en el lugar, como propones.

Con esas respuestas actualicé dos archivos. Léelos de nuevo antes de continuar:
- docs/especificacion_disparador.md  (nuevas definiciones en la sección 3, el
  cálculo de descuentos en el paso 5, el caso 7 en la sección 6 y la sección 8 con
  las decisiones cerradas)
- fase2/src/comun/datos_prueba.py    (caso 7 nuevo)

Después, usando el plan que ya me diste en esta conversación, entrégame el diseño
final de armar_carrito con las reglas cerradas:

1. Indica qué cambia respecto de tu plan anterior. Para cada cambio, di a qué
   decisión (A a E) responde.
2. Confirma, con el cálculo a mano, que el caso 7 da descuento 524 y total 9956, y
   explica por qué el cálculo por línea daría 523.
3. Si tu lista de variables mutables o de procedimientos auxiliares cambia, dame la
   versión corregida. Si no cambia, dilo.
4. Dime si queda alguna ambigüedad abierta. Si no queda ninguna, dilo
   explícitamente.

Sigue sin escribir ni modificar archivos y sin código Python.
```

**Qué produjo la IA**

El diseño final. Una tabla de qué cambia respecto del plan anterior por decisión (A: `>=` al guardar la última compra; C: tres cambios en la preparación; B, D y E sin cambios), el cálculo a mano del caso 7 (descuento 524 y total 9956, frente a 523 si se calculara por línea), la firma corregida `indexar_ultimas_compras(historial, fecha)` y la afirmación de que no quedaban ambigüedades abiertas.

**Acierto** — qué resolvió correctamente

Releyó los archivos actualizados y el cálculo del caso 7 coincide con la especificación. Explicó bien por qué la división entera por línea pierde medio peso en cada producto. Advirtió dos consecuencias de la decisión C (un SKU con solo compras futuras queda como nunca comprado; una compra del mismo día es válida y penaliza).

**Falla** — qué salió mal, con la salida real

No hubo errores. Dejó dos observaciones: las decisiones A y C no tenían ningún caso de prueba, y la especificación no dice si las cantidades y precios son positivos.

**Corrección** — qué se pidió para repararlo y cómo quedó

La primera observación se resolvió fuera de este chat: se agregaron los casos 8 y 9 a `datos_prueba.py` y un archivo `tests/test_casos_esperados.py` con los resultados esperados de todos los casos. La segunda quedó como supuesto, sin validación.

**Decisión** — por qué se reformuló así y no de otra manera

Se cerraron las ambigüedades con respuestas breves del equipo (A a E) y se le pidió al agente un diseño final con un cálculo comprobable (el caso 7). Así se verifica que entendió la decisión D antes de programar. Redactado con apoyo del asistente.

---

### P-IMP-03

- **Fecha:** 12 de noviembre de 2026 (00:34, hora de Chile; marca UTC 2026-11-12T03:34Z)
- **Tramo:** inicial
- **Archivo / commit:** `fase2/src/imperativo/carrito.py` (sin commit: el repositorio aún no tiene ninguno)

**Prompt (literal)**

```text
Muy bien. Con el diseño cerrado, empezamos a programar la versión imperativa. En este
prompt NO se escribe todo: se escribe la base y los tres primeros pasos.

Hay un archivo nuevo: fase2/tests/test_casos_esperados.py. Prueba cada versión por
separado contra el resultado correcto de cada caso. También se agregaron los casos 8
y 9 en datos_prueba.py y en la sección 6 de la especificación (cubren las decisiones
A y C). Léelos antes de empezar.

Edita únicamente fase2/src/imperativo/carrito.py. Escribe:

1. Las constantes de la sección 2 a nivel de módulo, con los mismos nombres de la
   especificación.
2. Los cuatro procedimientos auxiliares de tu diseño final (indexar_ultimas_compras,
   dias_desde_ultima_compra, clave_orden, construir_motivo). Los dos últimos pueden
   quedar escritos aunque todavía no se usen.
3. En armar_carrito: la preparación y los pasos 1, 2 y 3, tal como los diseñaste.
4. Después del paso 3, deja los pasos 4, 5 y 6 como comentarios que indiquen qué falta,
   seguidos de raise NotImplementedError("pasos 4 a 6 pendientes"). Así la prueba
   sigue omitiéndose mientras la función esté incompleta.

Reglas del paradigma, sin excepción: estado mutable, bucles y condicionales
explícitos, procedimientos simples. Nada de clases, ni de map/filter/reduce, ni de
comprehensions para armar el pipeline. Comenta el código en español, explicando cada
bloque y el porqué de cada decisión, porque el equipo debe poder defender cada línea.

Cuando termines, verifica lo que escribiste. No guardes ningún archivo para eso:
ejecuta un fragmento de Python en la terminal que, para los casos 0, 1, 5, 8 y 9,
muestre si el paso 1 dispara y el puntaje final de cada candidato. Compara con lo que
dice la especificación y avísame de cualquier diferencia.

Si encuentras un error en tu propio código, corrígelo, pero dime qué estaba mal y qué
cambiaste. No modifiques ningún otro archivo. En tu respuesta, resume qué escribiste y
qué dejaste pendiente.
```

**Qué produjo la IA**

Primer código: las ocho constantes de la especificación más dos propias (`ETIQUETA_RECURRENTE` y `SEPARADOR_MOTIVO`), los cuatro procedimientos auxiliares, la preparación y los pasos 1 a 3 de `armar_carrito`, con comentarios en español. Los pasos 4 a 6 quedaron como comentarios y un `raise NotImplementedError`. Verificó con un fragmento en la terminal los puntajes de los casos 0, 1, 5, 8 y 9.

**Acierto** — qué resolvió correctamente

Sin clases, `map`, `filter`, `reduce` ni comprehensions. Los puntajes coincidieron con la especificación, la decisión A quedó bien (la última compra de `FIL-001` tiene cantidad 3 en el caso 8) y la C también (la compra del 20-sep se ignora en el caso 9). Los motivos salieron idénticos a los de las pruebas.

**Falla** — qué salió mal, con la salida real

El código no tuvo errores. La verificación sí tuvo un límite: no pudo ejecutar `pytest` porque el Python global no lo tiene instalado (`No module named pytest`). El prompt no le había indicado el entorno del proyecto.

**Corrección** — qué se pidió para repararlo y cómo quedó

Se corrigió en el prompt siguiente, indicando la ruta del entorno virtual del proyecto (`..\.venv\Scripts\python.exe -m pytest`).

**Decisión** — por qué se reformuló así y no de otra manera

Se pidió código parcial (base y pasos 1 a 3) y se dejó el `NotImplementedError` para que las pruebas siguieran omitiéndose mientras la función estuviera incompleta. También se pidió verificar por cuenta propia los casos de las decisiones A y C.

---

### P-IMP-04

- **Fecha:** 12 de noviembre de 2026 (00:49, hora de Chile; marca UTC 2026-11-12T03:49Z)
- **Tramo:** completado
- **Archivo / commit:** `fase2/src/imperativo/carrito.py` (sin commit: el repositorio aún no tiene ninguno)

**Prompt (literal)**

```text
Muy bien. Ahora completa la versión imperativa: pasos 4, 5 y 6, y elimina el
raise NotImplementedError del final de armar_carrito.

Contexto de cambios menores: Producto en modelos.py ganó un campo opcional
variant_id (lo usa solo la integración con la tienda; la lógica del carrito no lo
toca) y la especificación tiene una sección 9 nueva sobre la conexión con la tienda.
No afectan lo que vas a escribir.

Edita únicamente fase2/src/imperativo/carrito.py. Escribe:

1. Paso 4 (selección): sort en el lugar sobre las fichas con clave_orden, y el bucle
   con las reglas de la sección 4 de la especificación: break al llegar a max_items,
   cantidad según sea vencido o próximo, continue si la categoría ya está llena,
   continue si no cabe en el presupuesto. Si no queda ninguna línea, devolver
   NO_DISPARADO. Arma el motivo de cada línea con construir_motivo al agregarla.
2. Paso 5 (promociones): los tres if secuenciales, en el orden de la especificación,
   con división entera, sin elif, y la tercera condición leyendo el descuento ya
   acumulado.
3. Paso 6 y el retorno: el ResultadoCarrito con lineas y promociones como tuplas, y
   total igual a subtotal menos descuento.

Mismas reglas del paradigma que antes: estado mutable, bucles y condicionales
explícitos, sin clases, sin map/filter/reduce, sin comprehensions para armar el
pipeline. Comentarios en español que expliquen cada bloque.

Después ejecuta las pruebas con el entorno del proyecto (el Python global no tiene
pytest). Desde la carpeta fase2:

    ..\.venv\Scripts\python.exe -m pytest -k imperativa -v

En tu respuesta dime cuántas pruebas pasan, cuántas fallan y cuáles. Si alguna falla,
explica la causa, corrígela y vuelve a ejecutar; indica qué estaba mal y qué
cambiaste. No modifiques ningún otro archivo, ni las pruebas ni los resultados
esperados: si crees que un resultado esperado está mal, no lo cambies, avísame con tu
cálculo a mano.
```

**Qué produjo la IA**

Los pasos 4, 5 y 6: `sort` en el lugar con `clave_orden`, un bucle con `break` al llegar a `max_items` y `continue` si la categoría está llena o no cabe en el presupuesto; tres `if` secuenciales para las promociones, con división entera; y el retorno con tuplas. Eliminó el `NotImplementedError`.

**Acierto** — qué resolvió correctamente

Las 21 pruebas de la versión imperativa pasaron en la primera ejecución (10 casos esperados, 10 de coherencia y 1 de determinismo). No tocó pruebas ni resultados esperados, como se pedía, y explicó un detalle que habría que defender: la cantidad usa una asignación seguida de un `if` en lugar de `min`, con resultado idéntico.

**Falla** — qué salió mal, con la salida real

Ninguna: no hubo pruebas fallidas.

**Corrección** — qué se pidió para repararlo y cómo quedó

No hubo nada que corregir.

**Decisión** — por qué se reformuló así y no de otra manera

Se juntaron los tres pasos restantes en un solo prompt para ahorrar tiempo. Se prohibió modificar pruebas y resultados esperados: si el agente creía que un valor estaba mal, debía avisar con su cálculo a mano en vez de ajustarlo para que pasara.

---

### P-IMP-05

- **Fecha:** 12 de noviembre de 2026 (00:57, hora de Chile; marca UTC 2026-11-12T03:57Z)
- **Tramo:** completado
- **Archivo / commit:** Ninguno: no se modificó ningún archivo

**Prompt (literal)**

```text
Excelente: 21 pruebas pasan. Ahora quiero comprobar lo que esas pruebas no cubren y
tener una explicación del código que el equipo pueda defender. No modifiques ningún
archivo en este prompt; si encuentras un problema, repórtalo y no lo corrijas todavía.

1. Revisión de pureza del paradigma. Recorre fase2/src/imperativo/carrito.py y dime,
   con número de línea, si hay alguna clase, comprehension, expresión generadora,
   lambda, map, filter, reduce o encadenamiento de transformaciones. Si no hay
   ninguna, dilo explícitamente. Señala también cualquier lugar donde el código
   sea imperativo "por accidente" y no por diseño.

2. Casos límite que las pruebas no cubren. Con un fragmento de Python en la
   terminal, sin guardar archivos, comprueba que armar_carrito se comporta como dice
   la especificación en estos bordes y muéstrame el resultado de cada uno:
   - un producto con exactamente 30 días desde su última compra (vencido) y otro con
     29 (próximo), y otro con exactamente 24 (próximo) y otro con 23 (sin señal);
   - una compra de hace exactamente 14 días y otra de 13 (límite de la recencia);
   - un producto con stock 6 (stock bajo) y otro con stock 7;
   - un presupuesto exactamente igual al subtotal, y otro un peso menor;
   - subtotal menos descuento exactamente 25000, y otro 24999 (envío gratis);
   - una reposición cuya última cantidad comprada es mayor que el stock;
   - un producto que es a la vez vencido y del evento (debe recibir ambos
     descuentos);
   - un evento igual a cadena vacía (no es None).
   Para cada uno, calcula a mano el resultado esperado según la especificación y
   dime si el código coincide.

3. Explicación del código. Explícame armar_carrito y sus procedimientos auxiliares
   bloque por bloque, en lenguaje claro, como si se lo explicaras a quien debe
   defenderlo ante un profesor: qué hace cada bloque, por qué es imperativo y qué
   variables mutables cambian en él. Termina con una tabla de todas las variables
   mutables: cuál es, dónde se crea, en qué líneas cambia y cuál es su valor final.

4. Preguntas difíciles. Dame las cinco preguntas más incómodas que un profesor podría
   hacer sobre este código en la defensa, con la respuesta correcta a cada una.

Si en el punto 2 algún resultado no coincide con la especificación, dímelo con tu
cálculo a mano y el número de línea responsable.
```

**Qué produjo la IA**

Cuatro cosas. (1) Una revisión de pureza del paradigma recorriendo el árbol sintáctico del archivo: ninguna clase, comprehension, `lambda`, `map`, `filter` ni `reduce`, y una tabla de siete puntos donde lo imperativo es más débil. (2) Dieciocho comprobaciones de casos límite con cálculo a mano (30/29 y 24/23 días, 14/13, stock 6/7, presupuesto justo, umbral de envío 25000/24999, cantidad mayor que el stock, vencido y de evento, evento vacío). (3) Una explicación bloque por bloque con una tabla de todas las variables mutables. (4) Cinco preguntas incómodas de la defensa con su respuesta.

**Acierto** — qué resolvió correctamente

Todos los casos límite coincidieron con el cálculo a mano. Señaló debilidades reales de mantenimiento: la condición de "vencido" escrita dos veces (pasos 1 y 3), `candidatos` casi redundante y `producto` reutilizado en cinco bucles. Reconoció que `sort(key=...)` es el punto más discutible del paradigma, y explicó bien por qué la división sobre la suma da 524 y no 523.

**Falla** — qué salió mal, con la salida real

No encontró ningún error en el código. Los casos límite se verificaron en la terminal y no quedaron guardados.

**Corrección** — qué se pidió para repararlo y cómo quedó

No hubo correcciones de lógica. Las dos observaciones útiles (duplicación y bordes sin guardar) se trataron en el prompt siguiente.

**Decisión** — por qué se reformuló así y no de otra manera

No se pidió modificar archivos: si algo fallaba, debía reportarse sin corregirlo, para separar el hallazgo de la reparación. Se pidió explicar el código y anticipar preguntas de la defensa porque eso alimenta la sección de explicación del informe.

---

### P-IMP-06

- **Fecha:** 12 de noviembre de 2026 (01:00, hora de Chile; marca UTC 2026-11-12T04:00Z)
- **Tramo:** completado
- **Archivo / commit:** `fase2/src/imperativo/carrito.py` y `fase2/tests/test_bordes.py` (sin commit)

**Prompt (literal)**

```text
Gracias: la revisión fue muy útil. No hubo errores, así que este prompt hace dos
mejoras. Después de cada una, ejecuta las pruebas con el entorno del proyecto, desde
la carpeta fase2:

    ..\.venv\Scripts\python.exe -m pytest -k imperativa -v

MEJORA 1: eliminar la duplicación que señalaste. La condición de "vencido" aparece
en el paso 1 y otra vez en el paso 3 (y la de "próximo" en este último). Reemplázala
por un único procedimiento auxiliar simple, con una firma como
estado_de_reposicion(producto, dias), que devuelva si el producto es vencido, próximo
o ninguno de los dos, y haz que los pasos 1 y 3 lo usen. Reglas: sigue siendo código
imperativo, sin clases, sin comprehensions y sin map/filter/reduce; el auxiliar no
modifica sus parámetros; los resultados no deben cambiar. No toques lo demás de la
duplicación o de los nombres reutilizados que listaste; solo esto.
Verifica que las 21 pruebas sigan pasando antes de continuar.

MEJORA 2: guardar los casos límite como pruebas permanentes. Crea un archivo nuevo,
fase2/tests/test_bordes.py, con los casos límite de tu punto 2 (30/29 días, 24/23
días, 14/13 días, stock 6/7, presupuesto igual y un peso menor que el subtotal,
umbral de envío 25000/24999, cantidad mayor que el stock, vencido que además es de
evento, y evento vacío). Cada caso debe construir su propio Contexto con los tipos de
modelos.py y comparar contra el resultado que calculaste a mano, que no debe salir de
ejecutar el código. Estructúralas igual que test_casos_esperados.py: parametrizadas
sobre las tres versiones, de modo que se omitan con pytest.skip cuando una versión
lance NotImplementedError. Así las versiones orientada a objetos y funcional tendrán
que cumplir los mismos bordes.

No modifiques test_equivalencia.py, test_casos_esperados.py, datos_prueba.py ni
modelos.py. Si un valor esperado de un borde no te convence, no lo cambies: avísame.

En tu respuesta dime: qué cambiaste en carrito.py (y qué líneas), cuántas pruebas
pasan después de cada mejora, y cuántas de las nuevas pruebas de bordes hay.
```

**Qué produjo la IA**

Mejora 1: un auxiliar nuevo `estado_de_reposicion(producto, dias)` y tres constantes (`ESTADO_VENCIDO`, `ESTADO_PROXIMO`, `ESTADO_NINGUNO`); los pasos 1 y 3 lo usan y desapareció la duplicación. Mejora 2: `tests/test_bordes.py`, con 13 bordes parametrizados sobre las tres versiones (39 pruebas), con el cálculo a mano en un comentario de cada caso.

**Acierto** — qué resolvió correctamente

Las 21 pruebas siguieron pasando tras la primera mejora, y las 34 tras la segunda (13 pasan en la imperativa y 26 se omiten en las otras dos). Los valores esperados salieron del cálculo a mano y no de ejecutar el código. Respetó la prohibición de tocar los demás archivos y fue explícito en tres diferencias respecto de lo ejecutado antes.

**Falla** — qué salió mal, con la salida real

El defecto que se corrige es el detectado en el prompt 05 (condición duplicada). No hubo fallas nuevas. Quedó una decisión pendiente: el borde 12 fija que un evento vacío produce el motivo `evento: ` con un espacio al final.

**Corrección** — qué se pidió para repararlo y cómo quedó

Se eliminó la duplicación con un auxiliar. Los bordes quedaron como pruebas permanentes que también deberán cumplir las versiones orientada a objetos y funcional.

**Decisión** — por qué se reformuló así y no de otra manera

Se acotó la mejora 1 a la duplicación para que el cambio fuera pequeño y fácil de documentar. Se pidió guardar los bordes como pruebas para que las otras dos versiones cumplan el mismo comportamiento desde su primer prompt.

---

### P-IMP-07

- **Fecha:** 12 de noviembre de 2026 (01:03, hora de Chile; marca UTC 2026-11-12T04:03Z)
- **Tramo:** final
- **Archivo / commit:** `fase2/demo.py` y `fase2/src/imperativo/carrito.py` (sin commit)

**Prompt (literal)**

```text
Perfecto. Con la versión imperativa ya probada, este prompt la deja lista para
entregar: ejecutable, demostrable y bien documentada. Hay dos partes.

PARTE 1: la demostración. El archivo fase2/demo.py es el guion de la demostración en
vivo y nunca se ha ejecutado. Ejecútalo con el entorno del proyecto, desde la carpeta
fase2, una vez por cada caso de datos_prueba.py (0 a 9):

    ..\.venv\Scripts\python.exe demo.py --caso N

Revisa la salida de cada caso: que no haya errores, que los montos y los textos se
lean bien, que la versión imperativa muestre un carrito coherente con el resultado
esperado y que para las otras dos versiones aparezca el aviso de que aún no están
implementadas. Si encuentras un error o algo que se lea mal en demo.py, corrígelo.
Muéstrame la salida completa de los casos 0 y 1, y un resumen de una línea de los
otros ocho.

PARTE 2: revisión final de carrito.py. Léelo de arriba abajo y asegúrate de que los
comentarios y docstrings digan la verdad sobre el código actual: que no queden
referencias a pasos "pendientes", a planes que ya se cumplieron ni a funciones que
"todavía no se usan", y que el docstring del módulo describa la versión final.
Solo comentarios y docstrings: no cambies ninguna línea de lógica.

Después ejecuta todas las pruebas de la versión imperativa y confirma que siguen
pasando:

    ..\.venv\Scripts\python.exe -m pytest -k imperativa -v

Puedes editar fase2/demo.py y los comentarios de fase2/src/imperativo/carrito.py. No
modifiques ningún otro archivo. En tu respuesta dime qué cambiaste en cada archivo,
con líneas, y el resultado de las pruebas.
```

**Qué produjo la IA**

La ejecución de `demo.py` en los diez casos, con la salida completa de los casos 0 y 1 y un resumen de los otros ocho. Corrigió cinco detalles de `demo.py` y tres comentarios de `carrito.py` que no decían la verdad sobre el código actual. Comparó el árbol sintáctico antes y después, sin docstrings, para demostrar que no cambió la lógica.

**Acierto** — qué resolvió correctamente

La demostración corre sin errores y la versión imperativa muestra en cada caso el carrito esperado. Las 34 pruebas siguen pasando. Los comentarios y docstrings dicen ahora la verdad. Avisó de un riesgo que no corrigió: los motivos superan los 100 caracteres y pueden cortarse en un proyector.

**Falla** — qué salió mal, con la salida real

`demo.py` tenía cinco defectos que nadie había visto porque nunca se había ejecutado: el descuento se leía `$-898`; el caso 3 decía que el disparador no se activó cuando sí se activa; `--caso 10` terminaba en un traceback y `--caso -1` mostraba otro caso sin avisar; el encabezado no mostraba la fecha; y la comparación final no avisaba de las versiones faltantes. Ese archivo lo escribió el asistente de organización, no el agente de este chat.

**Corrección** — qué se pidió para repararlo y cómo quedó

Corregidos por el agente en `demo.py`, con líneas indicadas en su respuesta, y verificados ejecutando los diez casos.

**Decisión** — por qué se reformuló así y no de otra manera

Se aprovechó el último tramo para probar el único archivo que no tenía pruebas y que se proyecta en la demostración en vivo, y para alinear los comentarios con el código final sin tocar la lógica.

---

### P-IMP-08

- **Fecha:** 21 de noviembre de 2026 (23:55, hora de Chile; marca UTC 2026-11-22T02:55Z). La respuesta final se entregó a las 23:58.
- **Tramo:** final
- **Archivo / commit:** Ninguno: el prompt prohibía modificar o crear archivos

**Prompt (literal)**

```text
Prompt P-IMP-08 · Ensayo de defensa (modo profesor)

Contexto: la versión imperativa está terminada. Ahora ensayamos la defensa oral. No
modifiques ni crees ningún archivo. Solo lee fase2/src/imperativo/carrito.py, fase2/src/comun/
y fase2/tests/, y ejecuta lo que necesites desde la terminal. Sigue prohibido leer
fase2/src/oo/, fase2/src/funcional/ y prompts/.

PRIMERO, una corrección. Tu respuesta anterior sobre desarrollar "sin haber conectado todavía"
quedó desactualizada: la integración con Shopify ya existe y se probó en vivo. Léela en
fase2/INTEGRACION.md y fase2/src/comun/tienda_api.py (no ejecutes integrar.py), y dime qué
afirmaciones de tu respuesta ya no valen y cuáles siguen valiendo. En particular: la fecha de
compra se lee de processedAt, no de createdAt, y por eso el límite de 60 días no afectó a
los pedidos del cliente de prueba. Escribe cómo reformularías esa respuesta para la defensa.

Parte 1. Escribe 12 preguntas que un profesor haría de verdad sobre ESTE código:
- 4 de diseño (por qué funciones y no clases, qué estado es mutable y dónde, cómo se
  organizan los seis pasos, y qué ganaría y perdería frente a otra organización, desde el
  paradigma, sin leer otras versiones);
- 3 de conceptos del paradigma imperativo: estado mutable, asignación y control de flujo
  explícito, cada uno anclado a líneas concretas;
- 3 de decisiones discutibles (por ejemplo, el uso de sort en el lugar, los bucles con
  break, y las precondiciones que no se validan);
- 2 de integración con la tienda y rendimiento: mide el tiempo con 200x500, 1000x2500 y
  2000x5000 productos x compras ejecutando fase2/medir_rendimiento.py, y explica por qué esta
  versión no tuvo el cuello de botella que tuvieron las otras (qué estructura de datos usa
  para buscar la última compra de un producto).

Parte 2. Responde cada una en 4 a 8 líneas con archivo y línea. Comprueba ejecutando toda
respuesta que dependa de un número o de un comportamiento. Comprueba además qué ocurre con
datos inválidos: SKU repetido, stock None, precio 0 o negativo, y cantidad 0.

Parte 3. Autocrítica: las 3 defensas más débiles, una pregunta que el código no permite
responder bien, qué parte sería más difícil de explicar para quien no la escribió, y una
afirmación tuya anterior que hayas visto inexacta (si no hay, dilo).

Parte 4. Tabla final: pregunta, tema, evidencia (archivo:línea) y si la comprobaste ejecutando.

Reglas: no inventes líneas ni resultados; si no lo comprobaste, escribe "no comprobado". No
suavices las debilidades.
```

**Qué produjo la IA**

Un ensayo de defensa en cinco bloques, sin modificar archivos y sin ejecutar `integrar.py`. (0) Una corrección de su respuesta anterior sobre desarrollar "sin haber conectado todavía", con lo que ya no vale, lo que sigue valiendo y un párrafo reformulado para la defensa. (1 y 2) Doce preguntas con respuesta anclada a archivo y línea: cuatro de diseño (D1 a D4), tres de conceptos del paradigma (C1 a C3), tres de decisiones discutibles (X1 a X3) y dos de integración y rendimiento (I1 e I2). (3) Una autocrítica. (4) Una tabla final que indica qué se comprobó ejecutando. Según su respuesta, pasaban 42 pruebas de la versión imperativa y 218 en la suite completa.

**Acierto** — qué resolvió correctamente

Midió el rendimiento con `medir_rendimiento.py` (imperativa 0,3 / 1,5 / 3,2 ms con 200×500, 1000×2500 y 2000×5000) y explicó la escala lineal por el dict `ultimas`, armado en una sola pasada; simuló la alternativa de búsqueda lineal (5,6 / 131 / 582 ms). Ejecutó los seis datos inválidos pedidos y los dejó en una tabla: SKU repetido (dos líneas `X`), `stock=None` (`TypeError`), precio 0 (línea gratis), precio −1001 (descuento −101 y total −900), cantidad 0 en la última compra (línea `x0`) y cantidad −2. Sobre el límite de 60 días no se limitó a repetir lo que decía el prompt: afirmó que el límite "no se resolvió, se esquivó por la forma en que se cargaron los datos de prueba", marcó como no comprobado que Shopify filtre por `createdAt` y señaló un riesgo nuevo, la fecha en UTC. En la autocrítica reconoció tres afirmaciones suyas inexactas (la confusión entre fecha de compra y fecha de creación del pedido, números de línea desactualizados y el docstring que citaba "A a E").

**Falla** — qué salió mal, con la salida real

En la respuesta C3 escribió: "Comprobado con presupuesto 10000 y candidatos ordenados 8000, 5000 y 1500. Con el `continue` actual entran el de 8000 y el de 1500: subtotal 9500, total 8550." El orden era inexacto: en los datos que ejecutó, el de 5000 y el de 1500 empataban en puntaje y el orden real fue 8000, 1500, 5000, de modo que el ejemplo no distinguía `break` de `continue`. El agente lo detectó y lo corrigió en el P-IMP-09. Además, sobre la causa del cuello de botella de las otras dos versiones dijo que no podía afirmarla sin leer su código, que el prompt prohibía.

**Corrección** — qué se pidió para repararlo y cómo quedó

El P-IMP-09 convirtió los hallazgos del ensayo en pruebas guardadas. Para el ejemplo del presupuesto, el agente construyó un contexto nuevo con puntajes distintos (40, 35 y 25) en el que los candidatos sí entran en orden 8000, 5000 y 1500.

**Decisión** — por qué se reformuló así y no de otra manera

El prompt sigue la estructura del ensayo de defensa de la versión orientada a objetos (P-OO-08), con dos agregados propios de esta versión: corregir la respuesta anterior sobre Shopify, que había quedado desactualizada porque la integración ya existía, y medir el rendimiento para explicar por qué esta versión no tuvo el cuello de botella de las otras. Se prohibió modificar archivos y ejecutar `integrar.py` para que el ensayo no cambiara el código ni escribiera en la tienda. El texto llegó pegado en el chat; la transcripción no muestra quién lo redactó.

---

### P-IMP-09

- **Fecha:** 22 de noviembre de 2026. Primer envío a las 01:07 (hora de Chile; marca UTC 2026-11-22T04:07Z); el turno se cortó por el límite de uso a las 01:12, y el prompt se continuó con un segundo mensaje a las 14:37 (marca UTC 2026-11-22T17:37Z).
- **Tramo:** final
- **Archivo / commit:** `fase2/tests/test_propiedades_imperativa.py` (nuevo) y el docstring del módulo de `fase2/src/imperativo/carrito.py` (sin commit)

**Prompt (literal)**

```text
Prompt P-IMP-09 · Cierre de la versión imperativa

Contexto: el ensayo de defensa dejó hallazgos que solo existen en el chat. Este prompt los guarda
como pruebas y cierra el paradigma. Sigue prohibido leer fase2/src/oo/, fase2/src/funcional/ y
prompts/. Puedes modificar SOLO: el archivo nuevo de pruebas que se indica, y en
fase2/src/imperativo/carrito.py únicamente comentarios y docstrings (ninguna línea de lógica).

Parte 1. Crea fase2/tests/test_propiedades_imperativa.py con pruebas propias de esta versión.
Importan de src.imperativo.carrito y de src.comun, no de las otras versiones. Calcula a mano
cada resultado esperado y escribe el cálculo en un comentario; no lo calcules ejecutando el
código.
a) Estado mutable contenido: el Contexto queda igual a una copia profunda tomada antes, para
   los 10 casos de datos_prueba.py, y asignar un campo de un Producto lanza
   FrozenInstanceError.
b) El salto frente al corte: con presupuesto 10000 y candidatos que entran en orden de 8000,
   5000 y 1500, entran el de 8000 y el de 1500 (subtotal 9500, total 8550). Construye el
   Contexto con los tipos de modelos.py.
c) El tope de ítems termina el recorrido: caso 6 de datos_prueba.py.
d) El orden de desempate con SKU únicos es total: baraja el catálogo de cada caso con una
   semilla fija y comprueba que el resultado no cambia.
e) Las precondiciones, documentando qué ocurre hoy, sin afirmar que esté bien ni mal:
   stock=None lanza TypeError; SKU repetido, precio 0 y cantidad 0 dan el resultado que
   mostraste en el ensayo. Cada prueba lleva un comentario que diga que son precondiciones
   que debe garantizar la capa de integración (tienda_api.py).
f) El índice de última compra: compara, en un conjunto de contextos al azar con semilla
   fija, la última compra por SKU que usa la versión (decisiones A y C) contra una
   búsqueda lineal escrita en la propia prueba. Si no puedes llamar al índice sin cambiar
   el código, dímelo y propón otra forma de probarlo.

Parte 2. Solo comentarios y docstrings de carrito.py: (1) corrige el docstring del módulo que
cita las decisiones "A a E" para que cite todas las vigentes (A a K); (2) agrega un bloque de
"Limitaciones conocidas" con las que reportaste: una función de 273 líneas con más de veinte
variables locales, que ningún paso se prueba por separado, que NO_DISPARADO no distingue por
qué no se armó el carrito, que las precondiciones no se validan, y que dias se calcula dos
veces; (3) deja claro qué se hace con una estructura mutable (el índice ultimas y las listas)
y que las entradas no se modifican.

Parte 3. Ejecuta la suite completa desde fase2:
    ..\.venv\Scripts\python.exe -m pytest
y reporta cuántas pasan, fallan y se omiten. Comprueba además, comparando el árbol sintáctico
sin docstrings antes y después, que no cambió ninguna línea de lógica.

Parte 4. Síntesis del paradigma, máximo 25 líneas, sin adornos: qué hace bien y mal con una
evidencia para cada cosa; limitaciones conocidas (incluye el rendimiento medido, las
precondiciones y que la integración esquiva el límite de 60 días de Shopify); qué quedó sin
probar; y qué decisiones tomaste tú sin que se pidieran. Cuenta las líneas antes de entregarla.

Reglas: no inventes resultados; si algo no lo ejecutaste, escribe "no comprobado".
```

Mensaje de continuación, enviado después del corte por el límite de uso (literal):

```text
Continúa el P-IMP-09 desde la Parte 2. La Parte 1 ya está hecha y no la repitas.
Parte 2: solo comentarios y docstrings de fase2/src/imperativo/carrito.py, sin tocar lógica:
(1) el docstring del módulo debe citar las decisiones A a K; (2) agrega un bloque de
"Limitaciones conocidas": función de unas 273 líneas con 32 variables locales, ningún paso
probado por separado, NO_DISPARADO no distingue por qué no se armó el carrito, las
precondiciones no se validan, y dias se calcula dos veces; (3) deja claro qué estructuras son
mutables (el índice ultimas y las listas) y que las entradas no se modifican.
Parte 3: corre la suite completa desde fase2 con ..\.venv\Scripts\python.exe -m pytest y
reporta pasan, fallan y omitidas. Compara el árbol sintáctico sin docstrings con el archivo
guardado antes (ast_antes.txt) y di si cambió alguna línea de lógica.
Parte 4: síntesis del paradigma, máximo 25 líneas, contadas antes de entregar: qué hace bien
y mal con evidencia, limitaciones (rendimiento medido, precondiciones, que la integración
esquiva el límite de 60 días de Shopify), qué quedó sin probar y qué decidiste tú sin que se
pidiera. Incluye la corrección que hiciste a tu ensayo sobre el orden de los candidatos.
Si algo no se ejecutó, escribe "no comprobado".
```

**Qué produjo la IA**

Parte 1 (primer envío): `test_propiedades_imperativa.py`, cuyas 31 pruebas pasaron (solo se ejecutó ese archivo): el `Contexto` queda igual a una copia profunda en los 10 casos y `Producto` lanza `FrozenInstanceError`; el presupuesto que salta y sigue (subtotal 9500, total 8550); el caso 6 con una prueba de resultado y otra de caja blanca que traza el bucle del paso 4 (2 vueltas y no 5); 50 barajados del catálogo por caso sin cambios; las precondiciones con la nota de que las garantiza `tienda_api.py`; y la comparación de `indexar_ultimas_compras` con una búsqueda lineal en 300 historiales al azar. Ahí llegó al límite de uso y dejó pendientes las partes 2 a 4. Partes 2 a 4 (continuación): cambió solo el docstring del módulo (decisiones A a K, qué es mutable y qué no, y las limitaciones conocidas, con 32 variables locales contadas con `co_varnames`); la suite completa dio 253 pasan, 0 fallan y 0 omitidas; el árbol sintáctico sin docstrings resultó idéntico; y entregó una síntesis del paradigma de 25 líneas numeradas.

**Acierto** — qué resolvió correctamente

Corrigió por su cuenta el ejemplo del presupuesto del ensayo: "el ejemplo de presupuesto que ejecuté entonces era inexacto. En esos datos los candidatos se ordenaban 8000, 1500 y 5000, no 8000, 5000 y 1500." La prueba nueva usa puntajes 40, 35 y 25 y sí distingue `break` de `continue`; lo que daría con `break` lo dejó como "no comprobado". Respondió la pregunta del punto f) sin tocar el código: `indexar_ultimas_compras` es una función del módulo y se puede llamar desde la prueba. No agregó líneas dentro de `armar_carrito`, para que siguiera midiendo 273 líneas con 32 variables locales, y lo midió después de editar.

**Falla** — qué salió mal, con la salida real

El punto b) del prompt repetía el orden inexacto del ensayo ("candidatos que entran en orden de 8000, 5000 y 1500"). La primera comparación del árbol sintáctico dio distinto, no por un cambio de lógica sino porque `ast_antes.txt` se generó con el Python global (3.15.2) y la segunda con el del entorno virtual (3.12.10); repetida con el mismo intérprete, los archivos fueron idénticos byte a byte. De las 35 pruebas nuevas en la suite (de 218 a 253), el agente atribuyó 31 a su archivo y dijo de las otras 4: "No lo revisé." La prueba de caja blanca del caso 6 busca la línea por su texto, así que depende de que esa línea no cambie. El precio y la cantidad negativos se ejecutaron en el ensayo pero no quedaron como pruebas.

**Corrección** — qué se pidió para repararlo y cómo quedó

El corte por el límite de uso se resolvió con el mensaje de continuación, que pidió seguir desde la Parte 2 sin repetir la Parte 1, fijó las 32 variables locales que el agente ya había contado y pidió incluir en la síntesis la corrección sobre el orden de los candidatos (líneas 22 a 25 de la síntesis). La diferencia del árbol sintáctico se resolvió repitiendo la comparación con el mismo intérprete.

**Decisión** — por qué se reformuló así y no de otra manera

El prompt parte de que "el ensayo de defensa dejó hallazgos que solo existen en el chat" y los convierte en pruebas guardadas, como el P-OO-09 en la versión orientada a objetos. Se permitió modificar solo el archivo nuevo de pruebas y los comentarios y docstrings de `carrito.py`, y se pidió comparar el árbol sintáctico para demostrar que no cambió ninguna línea de lógica. El texto llegó pegado en el chat; la transcripción no muestra quién lo redactó.

---

## Síntesis del paradigma

- **Qué hizo bien la IA en este paradigma:** respetó las restricciones del paradigma en todo momento (sin clases, `map`, `filter`, `reduce` ni
  comprehensions, confirmado recorriendo el árbol sintáctico). Detectó cinco ambigüedades reales de la especificación antes de programar y las
  preguntó en vez de resolverlas. Verificó su propio código con cálculo a mano y con la ejecución de casos límite.
- **Dónde falló de forma recurrente:** en el código, en ninguna parte: las 21 pruebas pasaron a la primera, sin una sola corrección de lógica.
  Los límites estuvieron en el proceso: la primera verificación no pudo usar `pytest` por falta de la ruta del entorno, y el único archivo con
  defectos reales, `demo.py` (cinco), lo había escrito el asistente de organización y nunca se había ejecutado.
- **Qué tipo de reformulación funcionó mejor:** pedir diseño sin código antes de programar, ordenar preguntar ante una ambigüedad, prohibir
  modificar pruebas y resultados esperados, y dar la ruta exacta del entorno para ejecutar las pruebas.
- **Qué del código final es nuestro y no de la IA:** lo declara el equipo en la sección 5.1.7 del informe. Las decisiones A a E y la elección de `sort` en el lugar
  son del equipo; la especificación, los datos de prueba y los resultados esperados los generó el asistente.
