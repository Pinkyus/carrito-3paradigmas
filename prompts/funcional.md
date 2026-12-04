# Prompts — versión funcional

Componente: carrito por evento o estado · Paradigma **funcional**
Código: `fase2/src/funcional/carrito.py`

> Nueve entradas: 01–03 iniciales, 04–06 de completado, 07–09 finales.
> Ver `prompts/README.md`. Las nueve están usadas.

**Origen de este registro.** Se completó el 19-nov-2026 a partir del archivo de transcripción de la sesión de Claude Code "Carrito funcional e-commerce"
(`local_4ed6f2bd-61ae-421f-b4a9-d7b601022b70`). Los nueve prompts se extrajeron por programa de los mensajes que el equipo envió, no se copiaron a mano.
Las respuestas del agente se resumen aquí; el texto completo está en esa sesión. Los resúmenes (campos "Qué produjo", "Acierto", "Falla", "Corrección" y
"Decisión") los escribió el asistente de organización leyendo esas respuestas, y no el equipo; los prompts se redactaron con apoyo del mismo asistente
(ver `docs/registro_asistente.md`).

**Cómo se usó el agente.** Una única sesión para toda la versión, con el marco del proyecto dentro del primer prompt, igual que en las otras dos versiones.
Antes del primer prompt se vació el esqueleto `funcional/carrito.py`, que traía un plan de pasos con `reduce` y `takewhile` escrito por el asistente, para que
el agente propusiera el diseño. Los prompts le prohibieron leer `fase2/src/imperativo/`, `fase2/src/oo/` y `prompts/`; según el propio agente cumplió la
restricción (en el prompt 04 dice que no leyó `test_extensibilidad_oo.py`, que apareció en la suite, por no estar entre los archivos permitidos), pero no se verificó de forma
independiente. El agente sí ve los resultados esperados, que están en las pruebas, y los generó el asistente con un script de referencia: un acierto
significa que el código coincide con la especificación, no que lo confirme una fuente independiente.

**Modelo usado (según los metadatos del archivo de la sesión).** Los prompts 01 a 07 los respondió `claude-fable-5-2`. Entre el 07 y el 08 el equipo
ejecutó `/model` y la sesión pasó a `claude-opus-5-5`, que respondió los prompts 08, 09 y el P-FUN-10.

**Actualización del 22-nov-2026.** Se agregó la entrada P-FUN-10 (optimización), posterior a la serie de nueve, y se actualizó la síntesis.

---

### P-FUN-01

- **Fecha:** 14 de noviembre de 2026
- **Tramo:** inicial
- **Archivo / commit:** Ninguno: es un prompt de diseño, sin código

**Prompt (literal)**

```text
Estoy desarrollando un componente de e-commerce en Python: un carrito que se arma
solo a partir de un evento o un estado. Debe existir en tres versiones (imperativa,
orientada a objetos y funcional) con comportamiento idéntico. Hoy trabajamos solo
la versión FUNCIONAL, en fase2/src/funcional/carrito.py. Las otras dos versiones las
hacemos aparte.

Lee únicamente estos archivos del proyecto:
- docs/especificacion_disparador.md  (las reglas exactas; es la fuente de verdad)
- fase2/src/comun/modelos.py         (Contexto, ResultadoCarrito y demás tipos)
- fase2/src/comun/datos_prueba.py    (los casos de prueba)
- fase2/tests/test_casos_esperados.py, fase2/tests/test_bordes.py,
  fase2/tests/test_decisiones.py (si existe) y fase2/tests/test_equivalencia.py
                                     (lo que la versión debe cumplir)
- fase2/src/funcional/carrito.py     (el esqueleto actual)

NO leas nada dentro de fase2/src/imperativo/, fase2/src/oo/ ni prompts/. La
comparación entre paradigmas solo vale si cada versión se diseña por su cuenta.

Paradigma funcional, tal como lo definimos: funciones puras (mismo resultado ante
los mismos argumentos y sin efectos secundarios), inmutabilidad, funciones de orden
superior y comprehensions. Cada paso recibe un estado y devuelve uno nuevo; el
resultado se construye componiendo funciones. NO se permite modificar estructuras
existentes (append, asignación sobre elementos, sort en el lugar), ni bucles que
acumulen en variables externas, ni clases con estado mutable. Python no es un
lenguaje funcional puro: la asignación local dentro de una función se tolera, la
mutación de datos recibidos o compartidos no. Los tipos de modelos.py (Producto,
Cliente, Contexto, ResultadoCarrito) vienen dados, ya son inmutables y no se
modifican. Si necesitas estructuras intermedias, usa dataclasses con frozen=True,
NamedTuple o tuplas.

TAREA DE ESTE PROMPT: diseñar, NO programar. No escribas ni modifiques ningún archivo
y no incluyas código Python. Entrégame un diseño con:

1. Las funciones que propones, con su firma en lenguaje natural (qué recibe y qué
   devuelve) y su responsabilidad en una línea. Indica cuáles son de orden superior.
2. Las estructuras inmutables que circulan entre los pasos, con sus campos.
3. Para cada uno de los seis pasos de la especificación, qué función lo implementa,
   cómo se compone con la anterior y qué herramienta funcional usa (comprehension,
   map, filter, reduce, itertools, functools u otra).
4. Cómo se resuelve el paso 4, donde un producto que no cabe en el presupuesto se
   salta sin cortar el recorrido: qué estado inmutable viaja entre iteraciones y cómo
   se actualiza sin mutarlo.
5. Cómo orquesta armar_carrito esas funciones, en un esbozo de máximo 10 líneas.
6. Cómo se agregaría una promoción nueva (por ejemplo, envío gratis desde un monto
   distinto): qué se agrega y qué funciones existentes habría que tocar.
7. Cómo se manejan los casos límite que cubren las pruebas de bordes.
8. Cualquier regla de la especificación que te parezca ambigua o contradictoria. No
   la resuelvas por tu cuenta: pregúntamelo.

Respeta las reglas de la especificación al pie de la letra: los valores numéricos,
el orden de desempate, la división entera para los porcentajes y los textos exactos
de los motivos. No inventes reglas nuevas.
```

**Qué produjo la IA**

Un diseño sin código: una tabla de 18 funciones (marcando las de orden superior), las estructuras inmutables (`Senales`, `Candidato`, `EstadoSeleccion`, `Promocion`, `EstadoPromos`), las tablas de reglas como tuplas de pares (predicado, valor), los seis pasos con la herramienta de cada uno, el reductor del paso 4, la orquestación de `armar_carrito`, cómo se agregaría una promoción y cómo se resuelven los bordes. Planteó tres preguntas. Según el agente, leyó solo los siete archivos indicados.

**Acierto** — qué resolvió correctamente

Respetó el paradigma: todo el estado viaja como valores que se reemplazan, las reglas son datos y "saltar" un candidato es devolver el mismo estado. Notó por sí mismo que `reduce` no puede cortar y propuso recorrer todos los candidatos con el estado intacto una vez lleno el carrito. Encontró tres ambigüedades que la especificación no resolvía (topes negativos, carrito sin el producto que lo disparó, y el recorrido completo con `reduce`) y las preguntó en vez de resolverlas.

**Falla** — qué salió mal, con la salida real

Ninguna. Una observación: dijo que `fase2/tests/test_decisiones.py` no existía, lo cual era cierto en ese momento (lo creó después el agente de la versión OO).

**Corrección** — qué se pidió para repararlo y cómo quedó

No hubo nada que corregir. Las tres preguntas se respondieron en el prompt siguiente.

**Decisión** — por qué se reformuló así y no de otra manera

El prompt copia el marco de los primeros prompts de las otras dos versiones y le agrega la definición del paradigma funcional (funciones puras, inmutabilidad, orden superior). Se pidió diseñar sin programar y preguntar las ambigüedades. Las tres preguntas surgieron al ejecutar el asistente las versiones imperativa y OO, y se resolvieron con el comportamiento que ya tenían: la especificación se adaptó al código existente. Se redactó con apoyo del asistente.

---

### P-FUN-02

- **Fecha:** 14 de noviembre de 2026
- **Tramo:** inicial
- **Archivo / commit:** Ninguno: es un prompt de diseño, sin código

**Prompt (literal)**

```text
Gracias: el diseño es claro, y las tablas de pares (predicado, valor) en lugar de
condicionales son una buena forma de mostrar el paradigma. Tengo respuestas a tus
tres preguntas.

Respuestas:

1. Los topes max_items y max_por_categoria son enteros mayores o iguales que 0. Es
   una precondición y no se valida. La comparación es "ya hay al menos ese número de
   líneas" (>=): con 0 no entra ninguna línea.
2. Sí, es lo esperado: el disparo y la selección son independientes. El carrito puede
   no contener el producto que lo disparó, y solo es NO_DISPARADO si no queda ninguna
   línea.
3. Acepto recorrer todos los candidatos con un reduce que devuelve el estado sin
   cambios cuando el carrito ya está lleno. Es una decisión de implementación que no
   altera el resultado.

Estas tres decisiones están ahora en la sección 8 de docs/especificacion_disparador.md
(I, J y K). Además existe ya fase2/tests/test_decisiones.py, que antes no existía.
Vuelve a leer ambos archivos antes de continuar.

Quiero que cierres el diseño con tres verificaciones antes de programar:

1. Recorrido a mano del reduce de selección. Con el caso 1 de datos_prueba.py (evento
   navidad con historial), muéstrame el EstadoSeleccion después de procesar cada
   candidato, en orden: qué candidato llega, si el reductor lo agrega o devuelve el
   estado sin cambios, y por qué, con los valores de elegidos, subtotal y
   por_categoria. Indica en cuáles candidatos "salta" por la categoría llena.
2. Lo mismo para el reduce de promociones con ese caso: el estado después de cada
   promoción, con descuento acumulado y nombres.
3. Dónde podría colarse mutabilidad sin que lo notes: valores por defecto mutables,
   listas o diccionarios dentro de una NamedTuple, conjuntos cuyo orden de iteración
   llegue al resultado, funciones que modifiquen un argumento. Para cada riesgo,
   cómo lo evitas en tu diseño. Y elige, con el motivo, entre NamedTuple y dataclass
   con frozen=True para las estructuras.

Si algún resultado del recorrido no coincide con lo que dice la sección 6 de la
especificación para ese caso, dímelo. Si queda alguna ambigüedad abierta, pregúntala;
si no queda ninguna, dilo explícitamente.

Sigue sin escribir ni modificar archivos y sin código Python.
```

**Qué produjo la IA**

El recorrido a mano del `reduce` de selección y del de promociones sobre el caso 1, una tabla de los riesgos de mutabilidad oculta con cómo los evita el diseño, y la elección entre `NamedTuple` y dataclass congelada.

**Acierto** — qué resolvió correctamente

El recorrido coincidió exactamente con la sección 6 de la especificación (cuatro líneas, subtotal 28750, tres saltos por categoría llena, descuento 5966 y total 22784). Tabuló riesgos concretos (valores por defecto mutables, colecciones dentro de estructuras congeladas, iteradores que se agotan, tablas de módulo como listas) y eligió dataclass con `frozen=True`, con un motivo propio: una `NamedTuple` sigue siendo una tupla y un `estado + algo` por error no fallaría. Declaró que no quedaban ambigüedades abiertas.

**Falla** — qué salió mal, con la salida real

Ninguna. Observó que las decisiones I, J y K aún no tenían prueba propia.

**Corrección** — qué se pidió para repararlo y cómo quedó

No hubo nada que corregir.

**Decisión** — por qué se reformuló así y no de otra manera

Se respondieron las tres preguntas (I: topes enteros >= 0 comparados con `>=`; J: disparo y selección independientes; K: recorrer todos los candidatos) y se pidió comprobar el diseño a mano antes de programar, para detectar errores donde son baratos. Las decisiones I, J y K las propuso el asistente: no son una fuente independiente. Se redactó con apoyo del asistente.

---

### P-FUN-03

- **Fecha:** 14 de noviembre de 2026
- **Tramo:** inicial
- **Archivo / commit:** `fase2/src/funcional/carrito.py` (sin commit: el repositorio aún no tiene ninguno)

**Prompt (literal)**

```text
Muy bien. Con el diseño cerrado y sin ambigüedades abiertas, empezamos a programar la
versión FUNCIONAL. En este prompt NO se escribe todo: se escribe la base y los tres
primeros pasos.

Edita únicamente fase2/src/funcional/carrito.py. Sigue estando prohibido leer
fase2/src/imperativo/, fase2/src/oo/ y prompts/. Escribe:

1. Las constantes de la sección 2 de la especificación a nivel de módulo, con los
   mismos nombres que usa la especificación.
2. Las estructuras inmutables que diseñaste para estos pasos: dataclasses con
   frozen=True (Senales, Candidato y las que necesites para el disparador y la
   puntuación). Ningún valor por defecto mutable y ningún campo con una colección
   mutable: usa tuplas y frozenset.
3. Las tablas de reglas a nivel de módulo como tuplas de tuplas (predicado, valor),
   tal como las diseñaste: los disparadores, los criterios base, los modificadores y
   los fragmentos del motivo. Una regla nueva debe ser una fila nueva de la tabla.
4. Las funciones puras de los pasos 1 a 3: construir las señales y los candidatos
   desde el contexto aplicando las reglas A y C, evaluar los disparadores, puntuar
   en dos etapas (decisión de la especificación: el puntaje base decide si el
   candidato queda; los modificadores solo ajustan después) y ordenar con sorted
   por puntaje descendente, precio ascendente y SKU ascendente. Cada función recibe
   sus datos y devuelve un resultado nuevo.
5. En armar_carrito: compón esas funciones. Si ningún disparador aplica, devuelve
   NO_DISPARADO. Después de ese punto deja un comentario que indique que faltan la
   selección, las promociones y el resultado, seguido de
   raise NotImplementedError("selección y promociones pendientes").

Los pasos 4 a 6 (los dos reduce, el motivo y el resultado final) quedan para el
siguiente prompt.

Reglas del paradigma, sin excepción: funciones puras; ninguna mutación de un
argumento ni de una estructura compartida (sin append, sin asignación por índice,
sin update, sin sort en el lugar, sin +=  sobre colecciones); sin variables globales
que cambien; sin clases con estado mutable; sin print, reloj ni aleatoriedad. Todo
resultado intermedio que se use dos veces se materializa en tupla antes de pasarlo
(los iteradores de map y filter se agotan). La asignación local dentro de una función
está permitida. Comenta el código en español, explicando cada estructura y cada
función y el porqué de cada decisión, porque el equipo debe poder defender cada
línea.

Cuando termines, verifica lo que escribiste. No guardes ningún archivo para eso:
ejecuta un fragmento de Python en la terminal que, para los casos 0, 1, 5, 8 y 9 de
datos_prueba.py, muestre si algún disparador aplica y el puntaje final y el motivo
de cada candidato que sobrevive, ya ordenados. Compara con la especificación y avísame
de cualquier diferencia. Comprueba además dos propiedades del paradigma, también sin
guardar archivos:
  a) Pureza: llamar dos veces a las funciones de los pasos 1 a 3 con el mismo
     contexto da resultados iguales, y el contexto de entrada queda igual que antes
     (compara antes y después).
  b) Inmutabilidad: intentar cambiar un campo de un Candidato lanza
     FrozenInstanceError.
Luego ejecuta, desde la carpeta fase2:

    ..\.venv\Scripts\python.exe -m pytest -k funcional -v

y dime cuántas pruebas pasan, cuántas fallan y cuántas se omiten.

Si encuentras un error en tu propio código, corrígelo, pero dime qué estaba mal y qué
cambiaste. No modifiques ningún otro archivo. En tu respuesta, resume qué escribiste y
qué dejaste pendiente.
```

**Qué produjo la IA**

Las constantes de la sección 2, las dataclasses `Senales` y `Candidato`, las cuatro tablas de reglas, las funciones de los pasos 1 a 3 (señales, disparador, puntuación en dos etapas, orden) y `armar_carrito` compuesta hasta el orden, con el `NotImplementedError` al final. Verificó con un fragmento en la terminal los casos 0, 1, 5, 8 y 9, la pureza y la inmutabilidad.

**Acierto** — qué resolvió correctamente

Los candidatos, puntajes, órdenes, cantidades y motivos coincidieron con la especificación en los cinco casos, incluida la decisión A (cantidad 3 en el caso 8) y la C (76 días en el caso 9). Con `-k funcional` pasaron 6 pruebas y se omitieron 30. Comprobó que dos ejecuciones dan resultados iguales con el contexto intacto, y que asignar a un campo lanza `FrozenInstanceError`.

**Falla** — qué salió mal, con la salida real

Ninguna: no hubo errores en el código ni en la verificación. Dos cosas que hizo más allá de lo pedido, declaradas por el propio agente: escribió `motivo` (paso 6) para poder mostrarlo en la verificación, y puso el nombre de la vía en `DISPARADORES` junto con `vias_disparadas`, que `armar_carrito` no usa. El filtro `-k funcional` no selecciona la prueba de equivalencia entre las tres versiones, y el agente lo avisó.

**Corrección** — qué se pidió para repararlo y cómo quedó

No hubo nada que corregir.

**Decisión** — por qué se reformuló así y no de otra manera

Se pidió código parcial (base y pasos 1 a 3) y un `NotImplementedError` al final para que las pruebas siguieran omitiéndose, igual que en las otras versiones, y se agregó la comprobación de pureza e inmutabilidad para que la versión demostrara su argumento central desde el principio. Las dos cosas extra fueron decisión del agente. Se redactó con apoyo del asistente.

---

### P-FUN-04

- **Fecha:** 14 de noviembre de 2026
- **Tramo:** completado
- **Archivo / commit:** `fase2/src/funcional/carrito.py` (sin commit: el repositorio aún no tiene ninguno)

**Prompt (literal)**

```text
Muy bien. La base y los pasos 1 a 3 pasan tu verificación y la mía. Ahora completa la
versión funcional con lo que quedó pendiente, y elimina el raise NotImplementedError de
armar_carrito.

Edita únicamente fase2/src/funcional/carrito.py. Sigue prohibido leer
fase2/src/imperativo/, fase2/src/oo/ y prompts/. Escribe, tal como los diseñaste:

1. El paso 4, la selección: EstadoSeleccion (dataclass con frozen=True; los elegidos y
   el conteo por categoría como tuplas, el subtotal como entero) y el reductor que
   recibe un estado y un candidato y devuelve un estado nuevo, o el mismo objeto si el
   candidato se salta. Respeta la especificación: el tope de ítems termina el
   recorrido, el de categoría salta, el de presupuesto salta el producto que no cabe y
   sigue con el siguiente. Los topes se comparan con >= (decisión I). Como un reduce
   no puede cortar, el reductor debe dejar el estado intacto una vez alcanzado el tope
   de ítems (decisión K: puede recorrer todos los candidatos). Usa functools.reduce con
   un estado inicial inmutable.
2. El paso 5, las promociones: Promocion y EstadoPromos (frozen=True), las dos fábricas
   que diseñaste (promoción por grupo con porcentaje y promoción de monto fijo), la
   tabla PROMOCIONES como tupla en el orden de la especificación (el orden es parte de
   la regla: envío gratis mide el neto después de los otros descuentos) y el reduce que
   las aplica. Decisión D: el porcentaje se calcula sobre la suma del grupo y se divide
   una sola vez con //. Decisión G: una promoción se aplica cuando se cumple su
   condición aunque su descuento sea 0.
3. El paso 6: a_linea y la construcción del ResultadoCarrito, usando la función motivo
   que ya escribiste. El resultado usa tuplas, no listas. Si no hay líneas, devuelve
   NO_DISPARADO.
4. armar_carrito como composición de las funciones de los seis pasos, sin variables que
   cambien. Elimina el NotImplementedError.

Mismas reglas del paradigma que antes: funciones puras, ninguna mutación de un
argumento ni de una estructura compartida (sin append, sin asignación por índice, sin
update, sin sort en el lugar, sin += sobre colecciones), sin variables globales que
cambien, sin clases con estado mutable, sin print, reloj ni aleatoriedad. Todo resultado
intermedio que se use dos veces se materializa en tupla antes de pasarlo. Comentarios
en español que expliquen cada estructura y cada función y el porqué de cada decisión.

Después ejecuta, desde la carpeta fase2, las pruebas de esta versión:

    ..\.venv\Scripts\python.exe -m pytest -k funcional -v

En tu respuesta dime cuántas pasan, cuántas fallan y cuáles. Si alguna falla, explica la
causa, corrígela y vuelve a ejecutar; indica qué estaba mal y qué cambiaste. No
modifiques ningún otro archivo, ni las pruebas ni los resultados esperados: si crees que
un resultado esperado está mal, no lo cambies, avísame con tu cálculo a mano.

Por último, ejecuta la suite completa sin filtro:

    ..\.venv\Scripts\python.exe -m pytest

y dime cuántas pasan, fallan y se omiten. Esa corrida incluye la prueba que compara las
tres versiones, que el filtro -k funcional no selecciona. Aunque no puedas leer las
carpetas de las otras versiones, sí puedes ejecutar las pruebas. Si la prueba de
equivalencia falla, dime exactamente en qué caso y qué difiere, sin corregir nada fuera
de tu archivo.
```

**Qué produjo la IA**

El resto de la versión: `EstadoSeleccion` y el reductor de selección con `functools.reduce`, `Promocion` y `EstadoPromos` con sus dos fábricas, la tabla `PROMOCIONES` y el segundo `reduce`, `a_linea` y `construir_resultado`, y `armar_carrito` como composición de los seis pasos sin el `NotImplementedError`. Agregó el predicado `es_de_reposicion` y actualizó el docstring del módulo.

**Acierto** — qué resolvió correctamente

Pasaron a la primera: 36 pruebas con `-k funcional` y 140 en la suite completa, sin omitidas. Por primera vez corrió la prueba que compara las tres versiones, y pasó en los 10 casos. El reductor devuelve el mismo objeto de estado al saltar, compara los topes con `>=` (decisión I) y deja el estado intacto con el carrito lleno (decisión K). Declaró que las decisiones I, J y K seguían sin prueba propia.

**Falla** — qué salió mal, con la salida real

Ninguna: no hubo pruebas fallidas ni correcciones.

**Corrección** — qué se pidió para repararlo y cómo quedó

No hubo nada que corregir.

**Decisión** — por qué se reformuló así y no de otra manera

Se juntaron los pasos 4 a 6 en un solo prompt, se nombraron las decisiones D, G, I y K donde aplican y se pidió ejecutar la suite completa sin filtro, porque `-k funcional` no incluye la prueba de equivalencia. Se prohibió modificar pruebas y resultados esperados. Se redactó con apoyo del asistente.

---

### P-FUN-05

- **Fecha:** 14 de noviembre de 2026
- **Tramo:** completado
- **Archivo / commit:** Ninguno: no se debía modificar ningún archivo

**Prompt (literal)**

```text
Excelente: las 140 pruebas pasan, incluida la equivalencia entre las tres versiones.
Ahora quiero comprobar lo que esas pruebas no cubren y tener una explicación del código
que el equipo pueda defender. No modifiques ningún archivo en este prompt; si encuentras
un problema, repórtalo y no lo corrijas todavía. Sigue prohibido leer
fase2/src/imperativo/, fase2/src/oo/ y prompts/.

1. Revisión de pureza del paradigma. Recorre fase2/src/funcional/carrito.py y dime, con
   número de línea:
   - si alguna función muta un argumento, una estructura compartida o una variable
     de módulo;
   - si hay un bucle for o while que acumule en una variable externa, o cualquier
     asignación repetida sobre un mismo nombre que simule un bucle imperativo;
   - si algún reduce, map, filter o comprehension esconde un efecto secundario o una
     mutación dentro de su función;
   - si alguna estructura "inmutable" contiene en realidad algo mutable (frozen=True
     no congela el contenido de los campos);
   - si hay clases con comportamiento (métodos que no sean los de una dataclass) que
     harían de este código orientado a objetos;
   - si hay lugares donde el código sea funcional "por apariencia" y no por diseño
     (por ejemplo, un reduce que en el fondo es un bucle con estado, o funciones
     que dependen de un orden de ejecución).
   Si no hay ninguno, dilo explícitamente.

2. Lo que las pruebas no cubren. Con fragmentos de Python en la terminal, sin guardar
   archivos, comprueba y muéstrame el resultado de:
   a) Decisión I: max_items = 0 y max_por_categoria = 0 con un contexto que dispara.
      Con >= no debe entrar ninguna línea. Prueba también un valor negativo.
   b) Decisión J: un contexto donde el producto que dispara el carrito no cabe en el
      presupuesto pero otro afín sí. El carrito debe devolverse con el afín. Prueba
      además un contexto que dispara, pero donde ninguna línea llega a entrar: debe
      dar NO_DISPARADO.
   c) Decisión K: max_items = 1 con varios candidatos. Confirma que el resultado es el
      mismo que tendría un corte anticipado y que el estado queda intacto después de
      llegar al tope.
   d) Extensibilidad: agrega una regla nueva solo como una fila nueva de las tablas
      (un criterio base nuevo, por ejemplo "precio hasta 3000 suma 5", y una
      promoción nueva, por ejemplo "500 fijos desde 3 líneas") sin editar ninguna
      función. Dime cuántas líneas tuvo cada una, qué funciones existentes tuviste
      que tocar y cómo la pasaste a armar_carrito sin modificar el módulo.
   e) Pureza observable: ejecuta armar_carrito dos veces por cada uno de los 10 casos y
      compara los resultados; compara el contexto con una copia profunda tomada antes;
      e intenta mutar un resultado devuelto (por ejemplo, agregar a una de sus
      tuplas) para ver qué error aparece.
   f) Independencia del orden de entrada: baraja el catálogo de cada caso con una
      semilla fija y comprueba que el resultado no cambia.
   Para cada una, calcula a mano el resultado esperado y dime si el código coincide.

3. Explicación del código. Explícame las piezas del código en lenguaje claro, como si se
   lo explicaras a quien debe defenderlo ante un profesor: para cada estructura y cada
   función, qué recibe, qué devuelve, y por qué es pura. Agrupa por paso de la
   especificación. Termina con una tabla de todo el "estado": qué estructura lo
   transporta, cómo se renueva sin mutar y qué función lo crea.

4. Métricas para el informe. Número de funciones, de dataclasses, de tablas, de reduce,
   de map o filter y de comprehensions; el número de líneas; las tres funciones más
   largas; y cuántas funciones son de orden superior (reciben o devuelven funciones).

5. Preguntas difíciles. Dame las cinco preguntas más incómodas que un profesor podría
   hacer sobre este diseño en la defensa, con la respuesta correcta a cada una. Incluye
   al menos: "Python no es funcional puro: ¿qué tiene de funcional este código?", "un
   reduce no puede cortar: ¿cómo manejan el tope de ítems?" y "¿qué cuesta copiar el
   estado en cada paso?".

Reglas: no inventes líneas ni resultados; si no pudiste comprobar algo, escribe "no
comprobado". No suavices las debilidades. Si en el punto 2 algún resultado no coincide
con tu cálculo a mano, dímelo con el número de línea responsable.
```

**Qué produjo la IA**

Una revisión de pureza con número de línea (sin mutaciones, bucles ni clases con comportamiento, pero con matices y puntos débiles), la comprobación en la terminal de las decisiones I, J y K, de una regla nueva como fila de tabla, de la pureza observable y de la independencia del orden del catálogo, una explicación función por función con la tabla del estado, métricas (47 funciones, 5 dataclasses, 2 `reduce`, 0 bucles) y cinco preguntas difíciles.

**Acierto** — qué resolvió correctamente

Las seis comprobaciones coincidieron con su cálculo a mano: topes 0 y negativos dan `NO_DISPARADO`, el carrito puede salir sin el producto que lo disparó, el reductor equivale a un corte anticipado en 40 combinaciones, la regla nueva sube el caso 1 a 22284, y 200 barajados del catálogo dan el mismo resultado. Señaló que `frozen=True` no congela el contenido (`Promocion` guarda funciones; `Senales` guarda un `Producto`) y que el reductor es un bucle con estado explícito.

**Falla** — qué salió mal, con la salida real

Dos debilidades reales de extensibilidad, encontradas al probar: (1) `armar_carrito` no acepta tablas distintas, porque los valores por defecto de las funciones quedan fijados al definirlas, y reasignar `REGLAS_BASE` o `PROMOCIONES` desde fuera no cambia nada; (2) un criterio base nuevo sin su fila en `FRAGMENTOS` produce una línea con motivo vacío. La asignación por índice sobre un resultado quedó "no comprobada" (se probó llamando a `__setitem__`).

**Corrección** — qué se pidió para repararlo y cómo quedó

No se refactorizó nada. En el prompt siguiente se decidió documentar las debilidades como limitaciones, igual que en la versión OO.

**Decisión** — por qué se reformuló así y no de otra manera

El prompt copia la estructura del prompt 05 de las otras versiones, adaptada al paradigma: busca los fallos típicos del estilo funcional (mutación escondida, `reduce` que es un bucle disfrazado, estructuras "inmutables" con contenido mutable) y comprueba I, J y K, que no tenían prueba propia. Se redactó con apoyo del asistente.

---

### P-FUN-06

- **Fecha:** 14 de noviembre de 2026
- **Tramo:** completado
- **Archivo / commit:** `fase2/tests/test_decisiones.py` (pruebas agregadas) y comentarios de `fase2/src/funcional/carrito.py` (sin commit: el repositorio aún no tiene ninguno)

**Prompt (literal)**

```text
Gracias: la revisión fue muy útil. No vamos a refactorizar las debilidades que
reportaste; las documentaremos como limitaciones del diseño. Este prompt deja la
versión lista para entregar. Sigue prohibido leer fase2/src/imperativo/, fase2/src/oo/ y
prompts/. Después de cada parte, ejecuta desde la carpeta fase2:

    ..\.venv\Scripts\python.exe -m pytest

y dime cuántas pruebas pasan, fallan y se omiten antes de empezar y después de cada parte.

PARTE 1: guardar como pruebas permanentes las decisiones I, J y K, que hoy solo se
comprobaron en la terminal. Agrega las pruebas al final de fase2/tests/test_decisiones.py,
que ya tiene dos pruebas (decisiones G y H): no modifiques esas dos ni ninguna otra
existente. Estructura las nuevas igual que las de G y H: parametrizadas sobre las tres
versiones, con pytest.skip cuando una versión lance NotImplementedError, y cada una
construye su propio Contexto con los tipos de modelos.py. Compara contra el resultado
que calculaste a mano y escribe el cálculo en un comentario; no calcules el valor
esperado ejecutando el código.
  a) Decisión I: max_items = 0, y max_por_categoria = 0, con un contexto que dispara.
     Esperado: NO_DISPARADO. No incluyas valores negativos: están fuera de la
     precondición.
  b) Decisión J: el caso con V (recurrente, 50000) y M (3490) con presupuesto 5000, que
     debe devolver solo M ×1; y el mismo catálogo con presupuesto 1000, que debe dar
     NO_DISPARADO.
  c) Decisión K: el caso 1 con max_items = 2 y con max_items = 3, calculados a mano
     (cuáles líneas entran, subtotal, descuentos y total, incluidas las promociones que
     se cumplan con menos líneas).
Estas pruebas también las ejecutarán las versiones imperativa y orientada a objetos. Si
alguna de las dos falla, no toques nada fuera de tu archivo y dímelo con el caso exacto
y la diferencia.

PARTE 2: la demostración. Ejecuta fase2/demo.py para los casos 0, 1 y 8, desde la carpeta
fase2:

    ..\.venv\Scripts\python.exe demo.py --caso N

Confirma que la versión funcional muestra el mismo carrito que la especificación y
muéstrame la salida de los tres casos.

PARTE 3: comentarios. Corrige solo en fase2/src/funcional/carrito.py los comentarios y
docstrings que no digan la verdad sobre el código actual, y documenta como limitaciones
las debilidades que reportaste:
  - que armar_carrito no acepta tablas distintas y que los valores por defecto quedan
    fijados al definir las funciones;
  - que un criterio base nuevo exige su fila en FRAGMENTOS o la línea sale sin motivo;
  - que las dos fábricas no cubren una promoción con forma nueva;
  - que Promocion guarda funciones y frozen=True no congela su contenido;
  - que el reductor de selección es un bucle con estado explícito y sus retornos
    tempranos se leen como código imperativo;
  - que grupo(sel) se calcula dos veces y que vias_disparadas no la usa armar_carrito;
  - cualquier afirmación como "una regla nueva es solo una fila" debe decir hasta
    dónde es cierta.
Solo comentarios y docstrings: no cambies ninguna línea de lógica, ni los parámetros que
no se usan, ni el generador `puntuados`.

Puedes agregar pruebas al final de fase2/tests/test_decisiones.py y editar los
comentarios de fase2/src/funcional/carrito.py. No modifiques ningún otro archivo. En tu
respuesta dime qué agregaste y cambiaste, con líneas, y cuántas pruebas pasan antes y
después.
```

**Qué produjo la IA**

Tres funciones de prueba (18 casos al parametrizar sobre las tres versiones) para las decisiones I, J y K al final de `test_decisiones.py`, la ejecución de `demo.py` para los casos 0, 1 y 8, y cambios de comentarios y docstrings en `carrito.py` (un bloque nuevo de limitaciones conocidas y unas veinte correcciones).

**Acierto** — qué resolvió correctamente

La suite pasó de 140 a 158 sin fallos, y las versiones imperativa y OO también cumplen las pruebas nuevas, calculadas a mano por el agente. La demostración mostró para los tres casos el mismo carrito que la especificación (totales 17072, 22784 y 10960) en las tres versiones. Comprobó que no cambió ninguna línea de lógica comparando una huella del árbol sintáctico antes y después.

**Falla** — qué salió mal, con la salida real

Ninguna. El agente declaró tres cosas que quedaron desactualizadas fuera de sus archivos: la sección 8 de la especificación, el docstring de `test_decisiones.py` (sigue diciendo "decisiones G y H") y los números de línea de su revisión anterior, que ya no coinciden. La prueba de la decisión K importa `CATALOGO` a mitad de archivo.

**Corrección** — qué se pidió para repararlo y cómo quedó

No hubo nada que corregir en el código.

**Decisión** — por qué se reformuló así y no de otra manera

Se prohibió refactorizar y modificar la lógica para no invalidar las 140 pruebas, y se pidió guardar I, J y K como pruebas permanentes sobre las tres versiones. Documentar las debilidades como limitaciones, y no refactorizarlas, fue decisión del asistente, que consideró que no afectaban a la integración con la tienda. Se redactó con apoyo del asistente.

---

### P-FUN-07

- **Fecha:** 14 de noviembre de 2026
- **Tramo:** final
- **Archivo / commit:** Ninguno: no se debía modificar ningún archivo

**Prompt (literal)**

```text
Gracias. La versión está terminada y revisada. En este prompt quiero entender el diseño
en movimiento y sacar los diagramas del informe. No modifiques ningún archivo. Sigue
prohibido leer fase2/src/imperativo/, fase2/src/oo/ y prompts/.

1. Traza de llamadas. Con un fragmento de Python en la terminal, sin guardar archivos,
   instrumenta fase2/src/funcional/carrito.py desde afuera (por ejemplo, envolviendo las
   funciones de módulo) para registrar cada llamada entre funciones en el caso 1 de
   datos_prueba.py (evento navidad con historial). Muéstrame la lista cronológica con el
   formato: función llamadora -> función llamada(argumentos resumidos) -> valor devuelto.
   Dime qué funciones no pudiste registrar (por ejemplo, las anidadas o las lambdas) y
   cómo lo resolviste. Si la traza completa es demasiado larga, muestra completo el
   procesamiento de un candidato que entra al carrito, de uno que se descarta en la
   puntuación y de uno que se salta en la selección, y resume el resto. Indica en cada
   tramo el paso de la especificación (1 a 6) al que corresponde.

2. Conteo de llamadas. De esa misma traza, una tabla con cuántas veces se llamó cada
   función en el caso 1. Señala las tres más llamadas y si alguna llamada se repite con
   los mismos argumentos (trabajo repetido).

3. Dónde actúan las funciones de orden superior. A partir de la traza, señala tres
   lugares en que una función recibe otra función como dato (por ejemplo, la tabla de
   reglas, el reductor o la fábrica de promociones), y qué habría tenido que escribir el
   código si no existieran (el condicional o el bucle equivalente).

4. Diagrama de flujo de datos. Entrégamelo en sintaxis Mermaid (flowchart) con los seis
   pasos de la especificación, las funciones que los implementan y el tipo de valor que
   circula entre un paso y el siguiente (por ejemplo: Contexto, tupla de Senales, tupla
   de Candidato, EstadoSeleccion, EstadoPromos, ResultadoCarrito). Marca en el diagrama
   dónde hay un reduce.

5. Diagrama del reductor de selección. Entrégamelo en sintaxis Mermaid (flowchart) con las
   decisiones que toma `paso` para un candidato (carrito lleno, categoría llena, no cabe
   en el presupuesto, entra) y qué devuelve en cada rama. Debajo, una tabla corta con los
   siete candidatos del caso 1 y el estado antes y después de cada uno, como en el recorrido
   a mano del prompt 02.

6. Revisa los diagramas contra el código: dime si alguna función, tipo, flecha o rama que
   dibujaste no existe en fase2/src/funcional/carrito.py, y compara la tabla del punto 5
   con el recorrido a mano del prompt 02. Indica qué comprobaste ejecutando y qué solo
   leyendo. Dime también si pudiste comprobar que la sintaxis Mermaid es válida; si no
   pudiste, escribe "no comprobado".

Las salidas son solo en tu respuesta. No crees ni modifiques ningún archivo.
```

**Qué produjo la IA**

La traza de 248 llamadas del caso 1 (con `sys.setprofile`, porque envolver las funciones no habría registrado las anidadas ni las lambdas), la tabla de conteo de llamadas, tres lugares donde actúan las funciones de orden superior con el condicional que habría hecho falta sin ellas, un diagrama de flujo de datos y un diagrama del reductor de selección en Mermaid, y la revisión de ambos contra el código.

**Acierto** — qué resolvió correctamente

La traza terminó en el resultado esperado del caso 1 (total 22784, idéntico al de una ejecución sin instrumentar) y la tabla del reductor coincidió con el recorrido a mano del prompt 02. Mostró completos `FIL-001` (entra), `TAZ-001` (se descarta en la puntuación) y `MER-001` (se salta en la selección). Encontró trabajo repetido: 48 de las 248 llamadas repiten argumentos, casi todas son predicados consultados en la puntuación, el motivo y los grupos de promociones.

**Falla** — qué salió mal, con la salida real

Ninguna en el código. Los diagramas Mermaid quedaron **no comprobados**: el agente no tenía un intérprete y lo declaró. Se corrigió a sí mismo un conteo (contó 3 repeticiones de `grupo` y eran 2, porque las dos promociones tienen cada una su propia función con el mismo nombre).

**Corrección** — qué se pidió para repararlo y cómo quedó

No hubo nada que corregir.

**Decisión** — por qué se reformuló así y no de otra manera

Se pidió ver el diseño en movimiento con una traza real, adaptada al paradigma (llamadas entre funciones y flujo de datos inmutables, no mensajes entre objetos), y se añadieron dos preguntas que en la versión OO no estaban: el conteo de llamadas y si la sintaxis Mermaid es válida. Se prohibió crear archivos. Se redactó con apoyo del asistente.

---

### P-FUN-08

- **Fecha:** 19 de noviembre de 2026
- **Tramo:** final
- **Archivo / commit:** Ninguno: no se debía modificar ningún archivo

**Prompt (literal)**

```text
Prompt P-FUN-08 · Ensayo de defensa (modo profesor)

Contexto: el diseño, las pruebas y los diagramas de la versión funcional ya están hechos.
Ahora vamos a ensayar la defensa oral del código. No modifiques ni crees ningún archivo
en esta tarea; solo lee fase2/src/funcional/carrito.py, fase2/src/comun/ y fase2/tests/, y
ejecuta lo que necesites desde la terminal. Sigue prohibido leer fase2/src/imperativo/,
fase2/src/oo/ y prompts/.

Parte 1. Haz de profesor exigente de Lenguajes de Programación. Escribe 12 preguntas que
un profesor haría de verdad a quien presenta ESTE código, no preguntas genéricas de
teoría. Reparte así:
- 4 sobre el diseño: por qué dataclasses congeladas y no NamedTuple ni diccionarios; por
  qué las reglas son tablas de (predicado, valor) y no funciones con condicionales; por
  qué reduce con un estado explícito y no recursión ni un bucle; y qué ganaría y qué
  perdería esta solución frente a otra manera de organizar el mismo componente (responde
  desde el paradigma, sin leer el código de las otras versiones).
- 3 sobre los conceptos del paradigma: pureza y transparencia referencial, inmutabilidad
  y funciones de orden superior, cada uno anclado a funciones concretas del código.
- 3 sobre decisiones discutibles: el trabajo repetido (las 48 llamadas repetidas de la
  traza), que frozen=True no congela el contenido de los campos (Promocion guarda
  funciones; Senales guarda un Producto), y que el reductor de selección recorre todos los
  candidatos aunque el carrito esté lleno (decisión K).
- 2 sobre la integración con la tienda: qué datos debe garantizar la capa que traduce lo
  que llega de Shopify (SKU únicos, stock entero, precios y cantidades >= 1, etiquetas
  como tupla) y qué pasa en esta versión si no se cumplen; y qué rendimiento tiene con un
  catálogo grande.

Parte 2. Responde cada pregunta como lo haría quien defiende, en 4 a 8 líneas, señalando
la función y el número de línea exactos (archivo y línea del archivo actual) donde se ve
lo que dices. Si una respuesta depende de un número o de un comportamiento, compruébalo
ejecutando el código antes de afirmarlo. En particular:
- Mide el tiempo de armar_carrito con un catálogo de 2000 productos y un historial de 5000
  compras, y con 200 productos y 500 compras, para ver cómo crece. Indica cuál función
  domina.
- Comprueba qué ocurre con SKU repetido, con stock=None, con etiquetas como lista y con un
  precio de 0 o negativo: si falla, con qué excepción, y si no falla, qué resultado da.

Parte 3. Autocrítica honesta. Dime:
a) Las 3 preguntas donde la defensa es más débil y por qué.
b) Una pregunta que un profesor podría hacer y que el código no permite responder bien
   (algo mal justificado, sobrediseñado o sin prueba).
c) Qué parte de este código tendría más dificultad para explicar un estudiante que no lo
   escribió, y qué le recomendarías leer primero.
d) Una afirmación que hayas hecho en los prompts anteriores de esta sesión y que, mirando
   el código o los resultados de hoy, hayas visto que era demasiado general o inexacta.
   Si no hay ninguna, dilo explícitamente.

Parte 4. Tabla final de una línea por pregunta: número, tema, archivo:línea de la
evidencia, y si la comprobaste ejecutando (sí/no).

Reglas: no inventes líneas ni resultados; si no pudiste comprobar algo, escribe "no
comprobado". No suavices las debilidades. Escribe en español claro y sin relleno.
```

**Qué produjo la IA**

Doce preguntas de profesor con su respuesta anclada a función y línea (cuatro de diseño, tres de conceptos del paradigma, tres de decisiones discutibles y dos de integración con la tienda), mediciones de rendimiento, la comprobación de nueve casos de datos inválidos, una autocrítica y una tabla final que indica qué se comprobó ejecutando. No modificó archivos. Respondió `claude-opus-5-5`.

**Acierto** — qué resolvió correctamente

Midió el tiempo con cuatro tamaños (6,0 ms con 200 productos y 500 compras; 537,9 ms con 2000 y 5000) y encontró que crece con productos por compras y que lo domina `ultima_compra`, que recorre el historial entero por cada producto. Probó en memoria un índice del historial (10,4 ms con el mismo resultado), sin aplicarlo. Mostró que `frozen=True` no basta: con etiquetas como lista, `hash(Senales)` lanza `TypeError`. Tabuló los datos inválidos: SKU repetido sin error (total 9462 en vez de 17072), `stock=None` con `TypeError` que tumba todo el carrito, precio −50000 con total −45020. Señaló que el recorrido por `reduce` es irrelevante en costo (0,25 ms de 538).

**Falla** — qué salió mal, con la salida real

Ninguna en el código. El agente corrigió dos afirmaciones suyas de prompts anteriores: unos números de línea mal citados (`importe` en L643 y L652, no L635 y L642) y una respuesta que dejaba entender que el diseño no tenía problemas de costo. La misma medición hecha por el asistente con otro catálogo dio, para 2000 productos y 5000 compras: imperativa 3,0 ms, OO 342,4 ms y funcional 557,0 ms, con resultados iguales.

**Corrección** — qué se pidió para repararlo y cómo quedó

El rendimiento no se refactorizó: se documentó como limitación. Las pruebas de los hallazgos se guardaron en el prompt 09.

**Decisión** — por qué se reformuló así y no de otra manera

Se pidió un ensayo de defensa en modo profesor y se añadieron mediciones de rendimiento y de datos inválidos que en la versión OO no estaban, y una pregunta de autocrítica sobre afirmaciones propias inexactas. Las doce preguntas las eligió el asistente a partir de la traza; no son las de un profesor real. Se redactó con apoyo del asistente.

---

### P-FUN-09

- **Fecha:** 19 de noviembre de 2026
- **Tramo:** final
- **Archivo / commit:** `fase2/tests/test_extensibilidad_funcional.py` (nuevo; sin commit: el repositorio aún no tiene ninguno)

**Prompt (literal)**

```text
Prompt P-FUN-09 · Cierre de la versión funcional

Contexto: el ensayo de defensa dejó hallazgos que hoy solo existen en el chat. Este prompt
los convierte en pruebas guardadas y cierra el paradigma. Sigue prohibido leer
fase2/src/imperativo/, fase2/src/oo/ y prompts/. Puedes modificar SOLO el archivo nuevo que
se indica abajo. No cambies fase2/src/funcional/carrito.py, fase2/src/comun/ ni las
pruebas existentes.

Parte 1. Crea fase2/tests/test_extensibilidad_funcional.py con pruebas propias de esta
versión que guarden lo que comprobaste en la terminal. Importan de src.funcional.carrito
y de src.comun, y no deben depender de las otras versiones. Calcula a mano cada resultado
esperado y escribe el cálculo en un comentario; no lo calcules ejecutando el código.
a) Un criterio base nuevo (por ejemplo "precio hasta 3000 suma 5") como una fila nueva
   de la tabla REGLAS_BASE, definido dentro del test. Como armar_carrito no recibe
   tablas, usa las funciones de más bajo nivel que sí las aceptan. Verifica el puntaje
   de un producto concreto y que ninguna función existente fue editada.
b) Una promoción nueva ("500 fijos desde 3 líneas") como una fila nueva de la tabla
   PROMOCIONES, y que con ella el caso 1 pasa de 22784 a 22284.
c) El orden de las promociones: con envio-gratis antes de las otras dos, el neto que mide
   es distinto y el resultado cambia. Usa un contexto cerca del umbral (por ejemplo un
   solo producto de evento a 27776, que a mano da 24999 con el orden correcto) y dime qué
   número obtienes con el orden invertido.
d) Las limitaciones documentadas, como pruebas que fijan el comportamiento actual:
   un criterio base nuevo sin su fila en FRAGMENTOS produce una línea con motivo vacío;
   reasignar REGLAS_BASE o PROMOCIONES desde fuera no cambia el resultado de
   armar_carrito; y Promocion admite que se le agreguen atributos a sus funciones.
e) La pureza observable: dos ejecuciones por cada uno de los 10 casos dan resultados
   iguales, el contexto queda igual a una copia profunda, y los intentos de mutar un
   resultado (agregar a una de sus tuplas, asignar a un campo) lanzan el error esperado.
f) La decisión K como equivalencia con un corte anticipado: el estado queda intacto una
   vez alcanzado el tope de ítems (el mismo objeto, comprobado por identidad).
g) Las precondiciones de datos: stock=None lanza TypeError. Para SKU repetido, precio
   negativo y cantidad 0 no afirmes que esté bien ni que esté mal: escribe una prueba que
   deje documentado qué ocurre hoy, con un comentario que diga que son precondiciones
   que debe garantizar la integración con la tienda.

Parte 2. Aclara una cosa de la sesión: en el prompt 07 citaste importe en las líneas
"L635 y L642" y en el 08 las corregiste a L643 y L652. Confirma con el archivo actual cuáles
son, y haz que los comentarios de las pruebas nuevas citen las líneas correctas.

Parte 3. Ejecuta la suite completa desde fase2:

    ..\.venv\Scripts\python.exe -m pytest

y reporta cuántas pruebas pasan, fallan y se omiten. Si algo falla, no lo arregles en
silencio: dime cuál y por qué.

Parte 4. Síntesis del paradigma, en texto, máximo 25 líneas, sin adornos:
- Qué hace bien este diseño y qué hace mal, con una evidencia para cada cosa.
- Qué limitaciones conocidas quedan (incluye el trabajo repetido, el rendimiento con
  catálogos grandes con la tabla que mediste, que frozen no congela el contenido, y
  que el reductor simula el corte).
- Qué quedó sin probar o sin verificar.
- Qué decisiones tomaste tú sobre la marcha sin que el equipo las pidiera (por ejemplo,
  escribir `motivo` antes de tiempo, el nombre de la vía en DISPARADORES y vias_disparadas).

Reglas: no inventes resultados; si algo no lo ejecutaste, escribe "no comprobado". No
suavices las debilidades. Cuenta las líneas de la síntesis antes de entregarla.
```

**Qué produjo la IA**

El archivo `test_extensibilidad_funcional.py` con 27 pruebas: un criterio nuevo y una promoción nueva como filas de las tablas (el caso 1 pasa de 22784 a 22284), el efecto del orden de las promociones (24999 con el orden correcto y 21009 invertido), las limitaciones documentadas, la pureza observable, la decisión K por identidad de objeto y las precondiciones de datos. Ejecutó la suite completa y entregó una síntesis de 25 líneas contadas. Respondió `claude-opus-5-5`.

**Acierto** — qué resolvió correctamente

La suite pasó de 158 a 185, sin fallos ni omitidas. Cada resultado esperado lleva su cálculo a mano en un comentario. La asignación por índice sobre un resultado, que había quedado "no comprobada", se comprobó con la sintaxis real (da `TypeError`). Confirmó con el archivo las líneas de `importe` (L643 y L652). No modificó `carrito.py`, `comun/` ni las pruebas existentes.

**Falla** — qué salió mal, con la salida real

Ninguna prueba falló. Una limitación de lo entregado: como `armar_carrito` no recibe tablas, las pruebas de extensibilidad usan un auxiliar de la prueba (`armar_con_tablas`) que repite la composición de `armar_carrito`, de modo que no demuestran que el punto de entrada real se pueda extender. Para SKU repetido, precio negativo y cantidad 0 solo se dejó documentado lo que ocurre hoy.

**Corrección** — qué se pidió para repararlo y cómo quedó

No hubo nada que corregir en el código. Se pidió confirmar la cita de líneas que el propio agente había corregido.

**Decisión** — por qué se reformuló así y no de otra manera

Se pidió guardar como pruebas lo comprobado en el ensayo, igual que en el cierre de la versión OO, con un único archivo nuevo permitido. Para el SKU repetido y los precios negativos se pidió no afirmar que estén bien ni mal, sino documentarlos como precondiciones de la integración. Se redactó con apoyo del asistente.

---

### P-FUN-10

- **Fecha:** 21 de noviembre de 2026
- **Tramo:** adicional, posterior a la serie de nueve (optimización)
- **Archivo / commit:** `fase2/src/funcional/carrito.py` (sin commit: el repositorio aún no tiene ninguno)

**Prompt (literal)**

```text
Prompt P-FUN-10 · Optimización de la versión funcional

Contexto: en el ensayo de defensa se midió que el tiempo de armar_carrito crece con
productos x compras, y que domina la búsqueda de la última compra de cada producto
(ultima_compra, que recorre el historial entero por cada producto). Este prompt es un ciclo
de optimización: medir, localizar, cambiar, verificar. Sigue prohibido leer
fase2/src/imperativo/, fase2/src/oo/ y prompts/. Sí puedes leer y ejecutar
fase2/medir_rendimiento.py y fase2/tests/test_aleatorio_equivalencia.py. Puedes editar SOLO
fase2/src/funcional/carrito.py.

1. MEDIR ANTES. Ejecuta, desde fase2:
       ..\.venv\Scripts\python.exe medir_rendimiento.py
   y muéstrame la tabla. Confirma con un perfilado dónde se va el tiempo con 2000 productos
   y 5000 compras. Si el cuello de botella no es el que se sospechaba, dímelo.

2. PROPUESTA. Antes de editar, dime en pocas líneas qué cambiarías, con número de línea, y
   cómo respeta las reglas del paradigma: funciones puras, ninguna mutación de argumentos ni
   de estructuras compartidas, sin bucles que acumulen en variables externas, sin estado
   global ni memoización oculta. Decide cómo construir una estructura de consulta por SKU
   una sola vez a partir del historial, sin mutarla después, y justifica la elección (por
   ejemplo, qué pasa con frozen=True y con las colecciones mutables). Conserva la decisión
   A (si dos compras del mismo SKU tienen la misma fecha, gana la última del historial) y la
   C (una compra con fecha posterior a "hoy" se ignora por completo).

3. IMPLEMENTAR el cambio mínimo. Comentarios en español que expliquen el porqué.

4. VERIFICAR, ejecutando y mostrándome la salida:
   a) la suite completa: ..\.venv\Scripts\python.exe -m pytest
   b) fase2/tests/test_aleatorio_equivalencia.py
   c) tus 27 pruebas de test_extensibilidad_funcional.py.
   Si algo falla, no lo arregles en silencio. En particular, las pruebas de pureza deben
   seguir pasando; si el cambio las afecta, dímelo.

5. MEDIR DESPUÉS con el mismo comando y dame una tabla antes/después, la mejora en veces y
   si el resultado de las tres versiones sigue siendo idéntico.

6. ACTUALIZAR LOS COMENTARIOS: corrige el bloque de limitaciones conocidas y cualquier
   comentario que hable del rendimiento o del trabajo repetido, para que diga lo que es
   cierto ahora. La limitación de las 48 llamadas repetidas es otra y no tiene que quedar
   resuelta: no la toques salvo que cambie.

7. AUTOCRÍTICA: qué riesgo tiene el cambio para la pureza, qué quedó sin comprobar, y si
   optimizaste algo más de lo que pedí.

Reglas: no cambies pruebas ni resultados esperados, no inventes mediciones, y si algo no
lo ejecutaste escribe "no comprobado".
```

**Qué produjo la IA**

Un ciclo de optimización completo: medición antes, perfilado, propuesta escrita antes de editar, el cambio, la verificación, la medición después y una autocrítica. El cambio: `ultima_compra` se reemplazó por `ultimas_compras(validas)`, que construye una sola vez un índice de SKU a última compra ordenando las compras por (fecha, posición) y volcándolas en un diccionario con una comprehension; se entrega detrás de un `MappingProxyType` (vista de solo lectura), `analizador` lo crea al armar la clausura y `senales_de` lo consulta. Agregó un punto 8 al bloque de limitaciones del encabezado. El archivo conserva 858 líneas.

**Acierto** — qué resolvió correctamente

Con 2000 productos y 5000 compras el tiempo bajó de **544,2 ms a 13,5 ms** (unas 40 veces); con 200×500 pasó de 5,8 a 1,3 ms y con 1000×2500 de 129,8 a 6,3 ms. El perfilado confirmó que la expresión generadora de `ultima_compra` ocupaba el 94 % del tiempo. La suite completa dio 218 aprobadas, 0 fallidas y 0 omitidas; la prueba aleatoria y las 27 pruebas de extensibilidad pasaron, y comprobó que asignar, borrar y `update` sobre el índice lanzan `AttributeError`. Conservó las decisiones A y C y las pruebas de pureza. Verificó que las líneas citadas por las pruebas siguen apuntando al mismo código. Midió además un tamaño mayor (10000×25000: 80,7 ms), sin medición previa para comparar.

**Falla** — qué salió mal, con la salida real

Ninguna en el código. Límites declarados por el agente: la suite completa antes del cambio, con los dos archivos nuevos, no se ejecutó (no comprobado); no se volvió a ejecutar la traza de llamadas repetidas; no se averiguó por qué la funcional sigue unas 4 veces más lenta que la imperativa. Riesgo de pureza que señaló: la vista de solo lectura no es una copia congelada (quien obtuviera el diccionario original podría modificarlo), y un `dict` es menos "puro en apariencia" que una tupla de pares, que haría lenta cada búsqueda.

**Corrección** — qué se pidió para repararlo y cómo quedó

Es el ciclo de optimización que pide el enunciado, con la misma estructura que el P-OO-10. Resolvió la limitación de rendimiento que el ensayo de defensa (P-FUN-08) había dejado documentada, y el comentario del encabezado se actualizó para decir lo que es cierto ahora. Las otras limitaciones (trabajo repetido, `frozen=True`, tablas no inyectables) no se tocaron.

**Decisión** — por qué se reformuló así y no de otra manera

Se pidió medir antes de cambiar y justificar cómo se construye el índice sin romper las reglas del paradigma (sin mutar, sin memoización oculta), en lugar de dar la solución. Se usaron los mismos archivos de apoyo del asistente que en el P-OO-10 (`test_aleatorio_equivalencia.py` y `medir_rendimiento.py`). Se numeró 10 porque los nueve prompts de la serie estaban usados. Un detalle de método: los dos prompts de optimización (OO y funcional) se enviaron casi a la vez, así que la medición "después" de uno puede haberse hecho mientras el otro cambiaba su versión; el propio agente lo notó. Se redactó con apoyo del asistente.

---

## Síntesis del paradigma

Los nueve prompts están usados. Es un resumen del registro y de la síntesis que entregó el agente en el prompt 09.

- **Qué hizo bien la IA en este paradigma:** propuso un diseño donde el estado es un valor que se reemplaza y las reglas son tablas de pares (predicado, valor); detectó por sí misma las tres ambigüedades de la especificación antes de programar; y la versión completa pasó la suite, incluida la equivalencia entre las tres versiones, a la primera. En la revisión y el ensayo de defensa encontró y midió sus propias debilidades.
- **Dónde falló de forma recurrente:** en lo que no se mide hasta que se prueba. No hubo ningún error de lógica ni correcciones de código. Pero afirmó de más en dos ocasiones (números de línea mal citados y una respuesta que no mencionaba el costo de `ultima_compra`), y la extensibilidad prometida ("una regla es una fila") tiene tres excepciones.
- **Qué tipo de reformulación funcionó mejor:** pedir que comprobara a mano antes de programar; prohibir tocar pruebas y resultados esperados; pedir que ejecutara en vez de afirmar; y pedir autocrítica explícita, que fue lo que reveló el rendimiento y los datos inválidos.
- **Limitaciones conocidas (documentadas, no corregidas):** trabajo repetido (48 de 248 llamadas en el caso 1); el rendimiento (que crecía con productos por compras: 537,9 ms con 2000×5000) se resolvió en el P-FUN-10 con un índice SKU a última compra y bajó a 13,5 ms, aunque sigue unas 4 veces más lenta que la imperativa; `frozen=True` no congela el contenido; el reductor simula el corte; `armar_carrito` no acepta tablas distintas; un criterio base sin su fila en `FRAGMENTOS` da motivo vacío; nada protege el orden de `PROMOCIONES`.
- **Datos inválidos:** nada se valida. Un `stock=None` tumba todo el carrito; un SKU repetido repite la línea; un precio negativo da un total negativo. Son precondiciones que debe garantizar la integración con la tienda.
- **Qué quedó sin verificar:** la sintaxis de los diagramas Mermaid, `vias_disparadas` (sin prueba) y que las pruebas de extensibilidad ejerciten el punto de entrada real y no una réplica de su composición.
- **Estado final (22-nov):** 858 líneas, 5 dataclasses congeladas, 2 `reduce` y 0 bucles; suite completa 218 aprobadas, 0 fallidas, 0 omitidas (incluye las pruebas de las otras versiones y de la integración). Con 2000×5000: 13,5 ms.
- **Qué del código final es nuestro y no de la IA:** lo declara el equipo en la sección 5.3.7 del informe. La especificación, los datos de prueba, los resultados esperados y las decisiones F a K los generó el asistente.
