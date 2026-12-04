# Prompts — versión orientada a objetos

Componente: carrito por evento o estado · Paradigma **orientada a objetos**
Código: `fase2/src/oo/carrito.py`

> Nueve entradas: 01–03 iniciales, 04–06 de completado, 07–09 finales.
> Ver `prompts/README.md`. Las nueve están usadas.

**Origen de este registro.** Se completó el 12-nov-2026 a partir de la sesión de Claude Code "Diseño OO carrito e-commerce"
(`local_24dfb753-367c-4753-88a5-26dd584c844d`), cuyos 291 mensajes se leyeron hasta ese momento para extraer los prompts literales y las
respuestas. Los nueve prompts se redactaron con apoyo del asistente de organización (ver `docs/registro_asistente.md`). Las respuestas del
agente se resumen aquí; el texto completo está en esa sesión.

**Cómo se usó el agente.** Una única sesión para toda la versión, con el marco del proyecto dentro del primer prompt, igual que en la versión
imperativa. Antes del primer prompt se vació el esqueleto `oo/carrito.py`, que traía clases con nombre propuestas por el asistente, para que el
agente propusiera la jerarquía. El prompt le prohibió leer `fase2/src/imperativo/`, `fase2/src/funcional/` y `prompts/`; según el propio agente,
leyó solo los siete archivos indicados, pero esa afirmación no se verificó de forma independiente. El agente sí ve los resultados esperados, que
están en las pruebas, y los generó el asistente con un script de referencia: un acierto significa que el código coincide con la especificación, no
que lo confirme una fuente independiente.

**Actualización del 14-nov-2026.** Se completaron las entradas 05 a 09 y la síntesis. Los prompts 06 a 09 se extrajeron por programa del archivo
de la sesión (los mensajes que el equipo envió, no copiados a mano), y los cinco primeros se compararon por programa con el registro anterior:
coinciden, salvo diferencias de espacios en blanco. Las respuestas del agente se resumen aquí; el texto completo está en la sesión (368 mensajes
al cierre). El prompt 09 se envió dos veces; ver su entrada.

**Actualización del 22-nov-2026.** Se agregó la entrada P-OO-10 (optimización), posterior a la serie de nueve, y se actualizó la síntesis. Según los metadatos del archivo de la sesión, los prompts 01 a 09 los respondió `claude-fable-5-2` y el P-OO-10 `claude-opus-5-5`: la sesión pasó a ese modelo después del prompt 09 (el cambio se deduce de los metadatos; no se vio en el texto de la sesión).

---

### P-OO-01

- **Fecha:** 12 de noviembre de 2026
- **Tramo:** inicial
- **Archivo / commit:** Ninguno: es un prompt de diseño, sin código

**Prompt (literal)**

```text
Estoy desarrollando un componente de e-commerce en Python: un carrito que se arma
solo a partir de un evento o un estado. Debe existir en tres versiones (imperativa,
orientada a objetos y funcional) con comportamiento idéntico. Hoy trabajamos solo
la versión ORIENTADA A OBJETOS, en fase2/src/oo/carrito.py. Las otras dos versiones
las hacemos aparte.

Lee únicamente estos archivos del proyecto:
- docs/especificacion_disparador.md  (las reglas exactas; es la fuente de verdad)
- fase2/src/comun/modelos.py         (Contexto, ResultadoCarrito y demás tipos)
- fase2/src/comun/datos_prueba.py    (los casos de prueba)
- fase2/tests/test_casos_esperados.py, fase2/tests/test_bordes.py y
  fase2/tests/test_equivalencia.py   (lo que la versión debe cumplir)
- fase2/src/oo/carrito.py            (el esqueleto actual)

NO leas nada dentro de fase2/src/imperativo/, fase2/src/funcional/ ni prompts/. La
comparación entre paradigmas solo vale si cada versión se diseña por su cuenta.

Paradigma orientado a objetos, tal como lo definimos: un lenguaje orientado a
objetos debe ofrecer tipos abstractos de datos con encapsulamiento, herencia y
enlace dinámico de las llamadas a métodos (polimorfismo). Cada regla del componente
debe ser un objeto que responde a un mensaje, y agregar una regla nueva (por
ejemplo, una promoción) debe consistir en agregar una clase, sin editar las
existentes. NO se permite una sola clase que contenga todo el procedimiento: eso
sería la versión imperativa con self delante. Tampoco map/filter/reduce como
pipeline. Los tipos de modelos.py (Producto, Cliente, Contexto, ResultadoCarrito)
vienen dados y no se modifican.

TAREA DE ESTE PROMPT: diseñar, NO programar. No escribas ni modifiques ningún archivo
y no incluyas código Python. Entrégame un diseño con:

1. Las clases e interfaces que propones, y la responsabilidad de cada una en una
   línea. Indica cuáles son abstractas.
2. Las relaciones: qué jerarquías de herencia hay, qué clases se componen de otras,
   y por qué elegiste herencia o composición en cada caso.
3. Qué estado encapsula cada clase y qué invariantes protege (por ejemplo, qué
   garantiza el objeto que representa el carrito en construcción).
4. Para cada uno de los seis pasos de la especificación, qué objetos intervienen y
   qué mensajes se envían, y dónde el polimorfismo reemplaza a un condicional.
5. Cómo orquesta armar_carrito esos objetos, en un esbozo de máximo 10 líneas.
6. Cómo se agregaría una promoción nueva (por ejemplo, envío gratis desde un monto
   distinto): qué clases se crean y qué archivos o clases existentes habría que tocar.
7. Cómo se manejan los casos límite que cubren las pruebas de bordes.
8. Cualquier regla de la especificación que te parezca ambigua o contradictoria. No
   la resuelvas por tu cuenta: pregúntamelo.

Respeta las reglas de la especificación al pie de la letra: los valores numéricos,
el orden de desempate, la división entera para los porcentajes y los textos exactos
de los motivos. No inventes reglas nuevas.
```

**Qué produjo la IA**

Un diseño sin código con 32 clases: tablas de clases con su responsabilidad (indicando las abstractas), las relaciones de herencia y de composición con el motivo de cada una, el estado que encapsula cada clase y las invariantes que protege, los seis pasos con los objetos y mensajes que intervienen, un esbozo de `armar_carrito`, cómo se agregaría una promoción nueva y cómo se resuelven los bordes. Planteó tres ambigüedades. Según el agente, leyó solo los siete archivos indicados.

**Acierto** — qué resolvió correctamente

Respetó el paradigma: cuatro jerarquías con base abstracta (`Disparador`, `Criterio`, `Restriccion`, `Promocion`), una de dos niveles (`Promocion` → `PromocionPorGrupo` → promoción concreta) y encapsulamiento del estado en un solo carrito en construcción. Mostró que agregar una promoción nueva es agregar una clase y una línea en una lista. No escribió ni modificó archivos. Preguntó tres ambigüedades en vez de resolverlas (cantidad 0 o negativa, promoción con descuento 0 y evento que coincide con una etiqueta de otro uso).

**Falla** — qué salió mal, con la salida real

Sobrediseño: 32 clases, varias de ellas envoltorios sin herencia ni polimorfismo (`Escenario`, `Historial`, `Selector`, `LineaSeleccionada`, `CandidatoPuntuado`, `Veredicto`), difíciles de defender línea por línea.

**Corrección** — qué se pidió para repararlo y cómo quedó

Se pidió reducir el diseño en el prompt siguiente.

**Decisión** — por qué se reformuló así y no de otra manera

El prompt copia el marco del primer prompt de la versión imperativa y le agrega la prohibición de leer las otras versiones, para que cada versión se diseñe por su cuenta. Pide explicar la elección entre herencia y composición, que es lo que el informe debe defender, y cómo se agrega una promoción nueva, que es el argumento central del paradigma. Se redactó con apoyo del asistente.

---

### P-OO-02

- **Fecha:** 12 de noviembre de 2026
- **Tramo:** inicial
- **Archivo / commit:** Ninguno: es un prompt de diseño, sin código

**Prompt (literal)**

```text
Gracias: el diseño es claro y las jerarquías de Criterio, Restriccion, Promocion y
Disparador muestran bien el paradigma. Tengo respuestas a tus tres preguntas y una
observación sobre el tamaño del diseño.

Respuestas:

1. Las cantidades de compra y los precios son positivos (cantidad >= 1). Es una
   precondición y no se valida.
2. Una promoción se aplica cuando se cumple su condición, aunque su descuento sea 0:
   el nombre se agrega a las promociones igual. La condición decide, no el monto.
3. El evento se compara literalmente con las etiquetas. No hay un conjunto de eventos
   permitidos: si el evento coincide con una etiqueta de otro uso, esos productos
   cuentan como de evento.

Estas tres decisiones están ahora en la sección 8 de docs/especificacion_disparador.md
(F, G y H). Vuelve a leer ese archivo antes de continuar.

Observación: propones unas 35 clases. El equipo debe poder defender cada línea del
código ante un profesor, y varias de esas clases son envoltorios que no muestran
herencia ni polimorfismo. Entrégame un diseño reducido a lo esencial:

1. Cuáles clases conservas y cuáles fusionas o eliminas, con el motivo de cada
   decisión. Mantén las jerarquías donde el mismo mensaje tiene respuestas distintas
   (por ejemplo, Criterio, Restriccion, Promocion y Disparador). Para el resto,
   pregúntate si una función o un atributo simple bastaría, o si la clase protege un
   estado o una regla que justifique su existencia. Dime cuántas clases quedan.
2. Confirma que el diseño reducido sigue cumpliendo lo que pedía el paradigma: la
   encapsulación del estado mutable, la herencia, el polimorfismo y que agregar una
   promoción nueva sigue siendo agregar una clase sin tocar las demás. Ninguna clase
   debe contener todo el procedimiento.
3. Una tabla de clases con su responsabilidad en una línea, indicando cuáles son
   abstractas.
4. El esbozo de armar_carrito en máximo 10 líneas.
5. Si queda alguna ambigüedad abierta. Si no queda ninguna, dilo explícitamente.

Sigue sin escribir ni modificar archivos y sin código Python.
```

**Qué produjo la IA**

Un diseño reducido de 22 clases, 19 de ellas en una jerarquía, con el motivo de cada clase eliminada o fusionada (diez en total), una tabla de clases (5 abstractas y 17 concretas), el esbozo de `armar_carrito` y la afirmación de que no quedaban ambigüedades abiertas.

**Acierto** — qué resolvió correctamente

Justificó cada fusión: los tres tipos de última compra pasaron a atributos de `Candidato`; `Historial` y `Escenario` pasaron a su construcción; `Puntuador` y `CandidatoPuntuado` pasaron a métodos; `Veredicto` pasó a un atributo `corta`; `Selector` pasó a un método privado. Mantuvo las cuatro jerarquías y confirmó encapsulamiento, herencia, polimorfismo y extensibilidad. Reconoció su propio punto débil: `Candidato` es la clase más grande y dijo qué separaría primero si cuesta defenderla. Corrigió por su cuenta el número de clases del diseño anterior (32, no 35).

**Falla** — qué salió mal, con la salida real

No hubo errores. El prompt decía "unas 35 clases" y el diseño anterior tenía 32, error que corrigió el agente. Observó además que las decisiones F, G y H no tenían prueba propia.

**Corrección** — qué se pidió para repararlo y cómo quedó

Este prompt es la corrección del sobrediseño del prompt 01. Las respuestas a las tres ambigüedades se registraron como decisiones F, G y H en la sección 8 de la especificación, y para G y H se eligió el comportamiento que la versión imperativa ya tenía.

**Decisión** — por qué se reformuló así y no de otra manera

Se pidió reducir sin perder el paradigma: el prompt protege las jerarquías y obliga a justificar cada clase que se elimina o se fusiona, y a confirmar de nuevo que ninguna clase concentra el procedimiento. Las respuestas a las ambigüedades las propuso el asistente, y el equipo las envió. Se redactó con apoyo del asistente.

---

### P-OO-03

- **Fecha:** 12 de noviembre de 2026
- **Tramo:** inicial
- **Archivo / commit:** `fase2/src/oo/carrito.py` (sin commit: el repositorio aún no tiene ninguno)

**Prompt (literal)**

```text
Muy bien. Con el diseño cerrado, empezamos a programar la versión orientada a
objetos. En este prompt NO se escribe todo: se escribe la base y los tres primeros
pasos.

Edita únicamente fase2/src/oo/carrito.py. Escribe:

1. Las constantes de la sección 2 de la especificación a nivel de módulo, con los
   mismos nombres que usa la especificación.
2. La clase Candidato, con lo que le asignaste en tu diseño: las definiciones de la
   sección 3 (vencido, próximo, de evento, afín, stock bajo, compra reciente,
   cantidad sugerida), la construcción desde el contexto aplicando las reglas A y C,
   el puntaje, el motivo y la clave de orden.
3. La jerarquía Disparador con sus dos subclases.
4. La jerarquía Criterio con sus seis subclases (cuatro de puntaje base y dos
   modificadores), con la clase base abstracta usando abc.ABC y @abstractmethod.
5. En armar_carrito: crea los candidatos, evalúa los disparadores, puntúa y descarta
   según la especificación, y ordena. Si ningún disparador aplica, devuelve
   NO_DISPARADO. Después de ese punto, deja un comentario que indique que faltan las
   restricciones, las promociones y el carrito, seguido de
   raise NotImplementedError("restricciones, promociones y carrito pendientes").

Los pasos 4 a 6 (Restriccion, Promocion, CarritoEnConstruccion y ArmadorDeCarrito)
quedan para el siguiente prompt. Reglas del paradigma, sin excepción: clases con
encapsulamiento, herencia y polimorfismo; ninguna clase que concentre todo el
procedimiento; sin map/filter/reduce como pipeline. Comenta el código en español,
explicando cada clase y el porqué de cada decisión, porque el equipo debe poder
defender cada línea.

Cuando termines, verifica lo que escribiste. No guardes ningún archivo para eso:
ejecuta un fragmento de Python en la terminal que, para los casos 0, 1, 5, 8 y 9 de
datos_prueba.py, muestre si algún disparador aplica y el puntaje final y el motivo
de cada candidato que sobrevive. Compara con la especificación y avísame de
cualquier diferencia. Luego ejecuta, desde la carpeta fase2:

    ..\.venv\Scripts\python.exe -m pytest -k orientada -v

y dime cuántas pruebas pasan, cuántas fallan y cuántas se omiten.

Si encuentras un error en tu propio código, corrígelo, pero dime qué estaba mal y qué
cambiaste. No modifiques ningún otro archivo. En tu respuesta, resume qué escribiste y
qué dejaste pendiente.
```

**Qué produjo la IA**

Primer código: las constantes de la sección 2 más `SEPARADOR_MOTIVO`; la clase `Candidato` (definiciones, construcción desde el contexto con las reglas A y C, `puntuar` en dos etapas, `sobrevive` y `clave_de_orden`); la jerarquía `Disparador` con dos subclases; la jerarquía `Criterio` con cuatro criterios base y dos modificadores; tuplas por defecto de reglas a nivel de módulo; y `armar_carrito` hasta el paso 3 con un `NotImplementedError` al final. Verificó con un fragmento en la terminal los casos 0, 1, 5, 8 y 9.

**Acierto** — qué resolvió correctamente

Los disparadores, los puntajes y los motivos coincidieron con la especificación en los cinco casos, incluidas las decisiones A (cantidad 3 en el caso 8) y C (la compra futura se ignora en el caso 9). `pytest -k orientada` dio 6 pasan, 0 fallan y 28 se omiten; las 6 son los casos que terminan en `NO_DISPARADO` antes de la parte pendiente. Usó `abc.ABC` y `@abstractmethod` como se pidió.

**Falla** — qué salió mal, con la salida real

Ninguna: no hubo errores en el código ni en la verificación. Esta vez el prompt incluía la ruta del entorno virtual para ejecutar `pytest`.

**Corrección** — qué se pidió para repararlo y cómo quedó

No hubo nada que corregir.

**Decisión** — por qué se reformuló así y no de otra manera

Se pidió código parcial (base y pasos 1 a 3) y un `NotImplementedError` al final para que las pruebas siguieran omitiéndose mientras la función estuviera incompleta, igual que en la versión imperativa. Se pidió verificar por cuenta propia los casos de las decisiones A y C. Agregó tres cosas que no estaban en el diseño: listas por defecto a nivel de módulo, `Candidato.sobrevive()` y una coordinación provisional dentro de `armar_carrito`.

---

### P-OO-04

- **Fecha:** 12 de noviembre de 2026
- **Tramo:** completado
- **Archivo / commit:** `fase2/src/oo/carrito.py` (sin commit: el repositorio aún no tiene ninguno)

**Prompt (literal)**

```text
Muy bien. Ahora completa la versión orientada a objetos con lo que quedó pendiente, y
elimina el raise NotImplementedError de armar_carrito.

Edita únicamente fase2/src/oo/carrito.py. Escribe:

1. La jerarquía Restriccion con sus tres subclases (TopeDeItems, TopePorCategoria y
   TopeDePresupuesto), tal como las diseñaste: mensaje permite(...) y atributo corta.
   Recuerda que el tope de presupuesto salta el producto que no cabe y no corta el
   recorrido, y que el de ítems termina el recorrido.
2. CarritoEnConstruccion, único dueño del estado mutable: agregar, registrar_descuento,
   las consultas que necesitan las reglas y cerrar(), que devuelve NO_DISPARADO si no
   hay líneas. Protege las invariantes que describiste. El resultado final debe usar
   tuplas, no listas.
3. La jerarquía Promocion: la base con la decisión G (se aplica cuando se cumple la
   condición, aunque el descuento sea 0), PromocionPorGrupo con el cálculo sobre la
   suma de las líneas dividido una sola vez (decisión D), y PackReposicion,
   DescuentoEvento y EnvioGratis. EnvioGratis mide el neto después de los otros
   descuentos, así que el orden de la lista de promociones es parte de la regla.
4. ArmadorDeCarrito, que recibe las listas ordenadas de reglas y coordina los seis
   pasos. Mueve a esta clase la coordinación que hoy está dentro de armar_carrito, de
   modo que armar_carrito solo cree el armador con las listas por defecto y le envíe
   armar(ctx). Agrega a nivel de módulo la tupla por defecto de restricciones y la de
   promociones, junto a las que ya existen.

Mismas reglas del paradigma que antes: clases con encapsulamiento, herencia y
polimorfismo, ninguna clase que concentre todo el procedimiento, sin
map/filter/reduce como pipeline. Comentarios en español que expliquen cada clase y el
porqué de cada decisión.

Después ejecuta las pruebas con el entorno del proyecto, desde la carpeta fase2:

    ..\.venv\Scripts\python.exe -m pytest -k orientada -v

En tu respuesta dime cuántas pruebas pasan, cuántas fallan y cuáles. Si alguna falla,
explica la causa, corrígela y vuelve a ejecutar; indica qué estaba mal y qué
cambiaste. No modifiques ningún otro archivo, ni las pruebas ni los resultados
esperados: si crees que un resultado esperado está mal, no lo cambies, avísame con tu
cálculo a mano.
```

**Qué produjo la IA**

El resto de la versión: `Restriccion` con tres subclases (`TopeDeItems` corta; `TopePorCategoria` y `TopeDePresupuesto` saltan), `CarritoEnConstruccion` (agregar, registrar descuento, consultas y `cerrar`), `Promocion` con la decisión G, `PromocionPorGrupo` con la decisión D, `PackReposicion`, `DescuentoEvento` y `EnvioGratis`, y `ArmadorDeCarrito`. `armar_carrito` quedó en crear el armador y enviarle `armar(ctx)`. Se eliminó el `NotImplementedError`. Quedaron las 22 clases del diseño.

**Acierto** — qué resolvió correctamente

Las 34 pruebas de la versión pasaron en la primera ejecución: 34 pasan, 0 fallan y 0 se omiten. No tocó pruebas ni resultados esperados, como se pedía, y declaró dos diferencias con su propio diseño. Avisó que el filtro `-k orientada` no ejecuta la prueba de equivalencia entre las tres versiones y que F, G y H siguen sin prueba propia.

**Falla** — qué salió mal, con la salida real

Ninguna: no hubo pruebas fallidas.

**Corrección** — qué se pidió para repararlo y cómo quedó

No hubo nada que corregir.

**Decisión** — por qué se reformuló así y no de otra manera

Se juntaron las cuatro piezas restantes en un solo prompt para ahorrar tiempo, y se nombraron las decisiones D y G donde aplican para que el agente no tuviera que reconstruirlas. Se prohibió modificar pruebas y resultados esperados. Las dos diferencias con el diseño fueron decisión del agente: `permite` recibe también el contexto (cuatro argumentos, para que las restricciones no guarden estado) y el carrito lanza `ValueError` ante un SKU repetido, un descuento registrado antes de agregar una línea o un descuento negativo.

---

### P-OO-05

- **Fecha:** 12 de noviembre de 2026
- **Tramo:** completado
- **Archivo / commit:** Ninguno: no se debía modificar ningún archivo

**Prompt (literal)**

```text
Excelente: 34 pruebas pasan. Ahora quiero comprobar lo que esas pruebas no cubren y
tener una explicación del código que el equipo pueda defender. No modifiques ningún
archivo en este prompt; si encuentras un problema, repórtalo y no lo corrijas todavía.

1. Revisión de pureza del paradigma. Recorre fase2/src/oo/carrito.py y dime, con
   número de línea:
   - si hay alguna clase que concentre demasiado procedimiento y se comporte como
     "la versión imperativa con self";
   - si hay condicionales que preguntan el tipo de un objeto (isinstance, type, o
     comparar un atributo que identifica la clase) donde el polimorfismo debería
     resolverlo;
   - si hay herencia usada solo para reutilizar código y no porque exista una relación
     "es un", o clases sin comportamiento que serían un simple dato;
   - si algún código de afuera modifica el estado interno de un objeto sin pasar por
     sus métodos (rompe el encapsulamiento);
   - map, filter, reduce o comprehensions usados como pipeline.
   Si no hay ninguno, dilo explícitamente. Señala también cualquier lugar donde el
   código sea orientado a objetos "por apariencia" y no por diseño.

2. Lo que las pruebas no cubren. Con fragmentos de Python en la terminal, sin guardar
   archivos, comprueba y muéstrame el resultado de:
   a) Decisión G: dos productos recurrentes vencidos de precio 5 cada uno (el 5 %
      del pack da 0). Debe aparecer pack-reposicion con descuento 0.
   b) Decisión H: un evento igual a "recurrente", que coincide con una etiqueta de
      otro uso. Esos productos deben contar como de evento.
   c) Extensibilidad, que es el argumento central del paradigma: define en la
      terminal una promoción nueva (por ejemplo, un descuento fijo de 500 cuando hay
      al menos 3 líneas), enchúfala en un ArmadorDeCarrito con una lista de
      promociones propia sin modificar ninguna clase existente, y muestra que el
      resultado cambia como debe. Dime cuántas líneas tuvo la promoción nueva y qué
      clases existentes tuviste que tocar.
   d) Los dos casos en que el carrito lanza ValueError: confirma que ninguna de las
      diez entradas de datos_prueba.py los activa.
   Para cada una, calcula a mano el resultado esperado y dime si el código coincide.

3. Explicación del código. Explícame el diseño clase por clase, en lenguaje claro,
   como si se lo explicaras a quien debe defenderlo ante un profesor: qué
   responsabilidad tiene, qué estado encapsula, qué mensajes responde y por qué su
   diseño es orientado a objetos y no una simple función. Termina con una tabla de
   todo el estado mutable: qué objeto lo posee, cómo se modifica y qué método
   protege cada invariante.

4. Métricas para el informe. Número de clases, cuántas son abstractas, la
   profundidad máxima de herencia, cuántos métodos tiene cada clase, y las tres
   clases con más líneas.

5. Preguntas difíciles. Dame las cinco preguntas más incómodas que un profesor podría
   hacer sobre este diseño en la defensa, con la respuesta correcta a cada una.

Si en el punto 2 algún resultado no coincide con la especificación, dímelo con tu
cálculo a mano y el número de línea responsable.
```

**Qué produjo la IA**

Una revisión de pureza del paradigma con número de línea (sin violaciones, pero con cinco puntos débiles), la comprobación en la terminal de las decisiones G y H, de una promoción nueva enchufada sin editar ninguna clase y de los `ValueError`, una explicación clase por clase con la tabla del estado mutable, las métricas (22 clases, 5 abstractas, 2 niveles de herencia) y cinco preguntas difíciles con su respuesta. No modificó ningún archivo.

**Acierto** — qué resolvió correctamente

Las cuatro comprobaciones del punto 2 coincidieron con su cálculo a mano: la decisión G (pack con descuento 0), la H (evento igual a "recurrente"; total 2700), la promoción nueva de 500 fijos (siete líneas de clase, ninguna clase existente tocada; caso 1 de 22784 a 22284) y los `ValueError`. Reportó sin corregirlos cinco puntos débiles: la fuga de encapsulamiento de `lineas()`, el límite de la extensibilidad (`Candidato` no expone las etiquetas), las subclases de una línea, los métodos estáticos que quedaron en `Candidato` y el atributo `corta`.

**Falla** — qué salió mal, con la salida real

El prompt decía que el carrito lanza "dos" `ValueError`; el agente comprobó que son tres (SKU repetido, descuento después de agregar una línea y descuento negativo) y lo corrigió. El error era del prompt, redactado por el asistente. Los cinco puntos débiles no son fallos de ejecución, pero sí lugares donde el diseño es discutible.

**Corrección** — qué se pidió para repararlo y cómo quedó

No se refactorizó nada. En el prompt siguiente se decidió documentar los puntos débiles como limitaciones y corregir solo los comentarios que no decían la verdad.

**Decisión** — por qué se reformuló así y no de otra manera

El prompt copia la estructura del prompt 05 de la versión imperativa, adaptada al paradigma: busca los fallos típicos de la orientación a objetos (una clase que lo concentra todo, condicionales por tipo, herencia solo para reutilizar, encapsulamiento roto). Pide comprobar en la terminal las decisiones G y H, que no tenían prueba propia, medir el argumento central del paradigma definiendo una promoción nueva sin tocar las existentes, y dar métricas para comparar con la otra versión. Se redactó con apoyo del asistente.

---

### P-OO-06

- **Fecha:** 14 de noviembre de 2026
- **Tramo:** completado
- **Archivo / commit:** `fase2/tests/test_decisiones.py` (nuevo) y comentarios de `fase2/src/oo/carrito.py` (sin commit: el repositorio aún no tiene ninguno)

**Prompt (literal)**

```text
Gracias: la revisión fue muy útil. No vamos a refactorizar los puntos débiles que
reportaste; los documentaremos como limitaciones del diseño. Este prompt deja la
versión lista para entregar. Después de cada parte, ejecuta las pruebas desde la
carpeta fase2:

    ..\.venv\Scripts\python.exe -m pytest -k orientada -v

PARTE 1: guardar como pruebas permanentes las decisiones G y H, que no tenían prueba
propia. Crea un archivo nuevo, fase2/tests/test_decisiones.py, con dos pruebas: la
decisión G (dos productos recurrentes vencidos de precio 5, con pack-reposicion
presente y descuento 0) y la decisión H (evento igual a "recurrente"). Cada una debe
construir su propio Contexto con los tipos de modelos.py y comparar contra el
resultado que calculaste a mano, no contra lo que ejecuta el código. Estructúralas
como test_bordes.py: parametrizadas sobre las tres versiones y con pytest.skip
cuando una versión lance NotImplementedError. Así la versión funcional tendrá que
cumplirlas también. No incluyas la prueba de extensibilidad, que es propia del
paradigma.

PARTE 2: la demostración. Ejecuta fase2/demo.py para los casos 0 y 1 y para el caso
8, desde la carpeta fase2:

    ..\.venv\Scripts\python.exe demo.py --caso N

Confirma que la versión orientada a objetos muestra el mismo carrito que la
especificación y muéstrame la salida de los tres casos.

PARTE 3: comentarios. Corrige solo en fase2/src/oo/carrito.py los dos detalles
menores que reportaste: el comentario de la línea 523 que dice "los dos raise" cuando
son tres, y cualquier otro comentario que no diga la verdad sobre el código actual.
Solo comentarios y docstrings; no cambies ninguna línea de lógica, y no toques los
parámetros que no se usan, porque son parte de la interfaz común de las
restricciones.

Puedes crear fase2/tests/test_decisiones.py y editar los comentarios de carrito.py.
No modifiques ningún otro archivo. En tu respuesta dime qué creaste y cambiaste, con
líneas, y cuántas pruebas pasan antes y después.
```

**Qué produjo la IA**

El archivo `test_decisiones.py` con dos pruebas (decisiones G y H) parametrizadas sobre las tres versiones, la ejecución de `demo.py` para los casos 0, 1 y 8, y siete cambios de comentarios y docstrings en `carrito.py`, sin tocar ninguna línea de lógica.

**Acierto** — qué resolvió correctamente

Con `-k orientada` pasaron de 34 a 36 pruebas, sin fallos. Las pruebas nuevas construyen su propio `Contexto` y comparan contra el cálculo a mano; las seis ejecuciones dieron 4 aprobadas (imperativa y orientada a objetos) y 2 omitidas (funcional). La demostración mostró para los casos 0, 1 y 8 el mismo carrito que la especificación (totales 17072, 22784 y 10960). Corrigió el comentario que decía "los dos raise" y reescribió otros que afirmaban de más, por ejemplo que el carrito era "el único dueño del estado" y que agregar una regla "nunca" edita clases existentes.

**Falla** — qué salió mal, con la salida real

Ninguna: no hubo pruebas fallidas ni errores.

**Corrección** — qué se pidió para repararlo y cómo quedó

No hubo nada que corregir. Este prompt es el que decidió no refactorizar los puntos débiles del prompt 05 y documentarlos como limitaciones del diseño.

**Decisión** — por qué se reformuló así y no de otra manera

Se prohibió refactorizar y modificar la lógica para no invalidar las 34 pruebas ya aprobadas, y se pidió guardar G y H como pruebas permanentes porque no tenían una propia. Se excluyó la prueba de extensibilidad por ser propia del paradigma (después se guardó en el prompt 09). Los resultados esperados de G y H los calculó el agente a mano, pero las decisiones G y H las propuso el asistente: no son una fuente independiente. Se redactó con apoyo del asistente.

---

### P-OO-07

- **Fecha:** 14 de noviembre de 2026
- **Tramo:** final
- **Archivo / commit:** Ninguno: no se debía modificar ningún archivo

**Prompt (literal)**

```text
Gracias. La versión está terminada y revisada. En este prompt quiero entender el
diseño en movimiento y sacar los diagramas del informe. No modifiques ningún archivo.

1. Traza de mensajes. Con un fragmento de Python en la terminal, sin guardar
   archivos, instrumenta armar_carrito (por ejemplo, envolviendo los métodos de las
   clases desde afuera) para registrar cada mensaje que se envían los objetos en el
   caso 1 de datos_prueba.py (evento navidad con historial). Muéstrame la lista
   cronológica con el formato: objeto emisor -> receptor.método(argumentos
   resumidos) -> respuesta. Si la traza completa es demasiado larga, muestra completo
   el procesamiento de un candidato que entra al carrito y de uno que se descarta,
   y resume el resto. Indica en cada tramo el paso de la especificación (1 a 6) al
   que corresponde.

2. Dónde decide el polimorfismo. A partir de la traza, señala tres mensajes en los
   que el emisor no sabe a qué clase concreta le habla, y qué habría tenido que
   escribir el emisor si no hubiera polimorfismo (el condicional equivalente).

3. Diagrama de clases. Entrégamelo en sintaxis Mermaid (classDiagram) con las 22
   clases, la herencia y las relaciones de composición, indicando las abstractas y
   los métodos principales de cada una (no todos).

4. Diagrama de secuencia. Entrégamelo en sintaxis Mermaid (sequenceDiagram) para un
   candidato que entra al carrito, desde armar_carrito hasta el resultado final,
   con un máximo de 25 mensajes.

5. Revisa los dos diagramas contra el código: dime si algún método o relación que
   dibujaste no existe en fase2/src/oo/carrito.py.

Las salidas son solo en tu respuesta. No crees ni modifiques ningún archivo.
```

**Qué produjo la IA**

La traza de 602 mensajes del caso 1, instrumentando las 22 clases desde la terminal; tres ejemplos de dónde decide el polimorfismo con el condicional que habría hecho falta sin él; un diagrama de clases y un diagrama de secuencia en Mermaid; y la revisión de los diagramas contra el código.

**Acierto** — qué resolvió correctamente

La traza terminó en el resultado esperado del caso 1 (subtotal 28750, descuento 5966, total 22784). Mostró completos un candidato que entra (`FIL-001`), uno que se descarta en la puntuación (`TAZ-001`) y uno que puntúa pero se salta en la selección (`MER-001`). Comprobó el diagrama de clases con un fragmento: 22 clases, 15 flechas de herencia y 5 abstractas coinciden con el código. Dibujó agregación y no composición, y explicó por qué: el armador recibe las reglas ya creadas y las comparte. Además notó un costo del diseño: cada criterio evalúa `se_cumple` dos veces por candidato.

**Falla** — qué salió mal, con la salida real

Ninguna en el código. Límites de lo entregado, declarados por el propio agente: la traza no registra constructores ni los métodos estáticos de `Candidato`; el diagrama de secuencia omite los mensajes que un objeto se envía a sí mismo; los atributos privados del diagrama se verificaron leyendo el código y no con el fragmento. Los diagramas de Mermaid no se dibujaron en ningún visor: solo se comprobó que los nombres existen.

**Corrección** — qué se pidió para repararlo y cómo quedó

No hubo nada que corregir. El prompt pedía "relaciones de composición" y el agente mostró que lo correcto es la agregación; esa precisión es del agente y no del prompt.

**Decisión** — por qué se reformuló así y no de otra manera

Se pidió ver el diseño en movimiento, con una traza real y no una descripción, para que el equipo pueda defender qué mensajes se envían y dónde actúa el polimorfismo, y sacar los diagramas del informe. Se prohibió crear archivos para que todo quedara en la respuesta. Se redactó con apoyo del asistente.

---

### P-OO-08

- **Fecha:** 14 de noviembre de 2026
- **Tramo:** final
- **Archivo / commit:** Ninguno: no se debía modificar ningún archivo

**Prompt (literal)**

```text
Prompt P-OO-08 · Ensayo de defensa (modo profesor)

Contexto: el diseño y las pruebas de la versión orientada a objetos ya están hechos. Ahora vamos a ensayar la defensa oral del código. No modifiques ni crees ningún archivo en esta tarea; solo lee `fase2/src/oo/carrito.py`, `fase2/src/comun/` y `fase2/tests/`, y ejecuta lo que necesites desde la terminal. Sigue sin estar permitido leer las carpetas de los otros paradigmas ni `prompts/`.

Parte 1. Haz de profesor exigente de Lenguajes de Programación. Escribe 12 preguntas que un profesor haría de verdad a quien presenta ESTE código, no preguntas genéricas de teoría. Reparte así:
- 4 sobre el diseño: por qué estas 22 clases y no menos, qué pasa si se agrega un criterio nuevo, qué pasa si se agrega una promoción nueva, y por qué `Candidato` tiene tantos métodos `es_...`.
- 3 sobre los conceptos del paradigma: encapsulamiento, herencia y polimorfismo, cada una anclada a una clase concreta del código.
- 3 sobre decisiones discutibles: la agregación en vez de la composición, la doble evaluación de `se_cumple` por candidato, y el uso de `corta` en las restricciones.
- 2 sobre la integración con la tienda: qué cambiaría en el código si los datos llegaran desde Shopify y no desde `datos_prueba.py`.

Parte 2. Responde cada pregunta como lo haría quien defiende, en 4 a 8 líneas, señalando la clase y el método exactos (archivo y línea) donde se ve lo que dices. Si una respuesta depende de un número o de un comportamiento, compruébalo ejecutando el código antes de afirmarlo.

Parte 3. Autocrítica honesta. Dime:
a) Las 3 preguntas donde la defensa es más débil y por qué.
b) Una pregunta que un profesor podría hacer y que el código no permite responder bien (algo que está mal justificado, sobrediseñado o sin prueba).
c) Qué parte de este código un estudiante que no lo escribió tendría más dificultad para explicar, y qué le recomendarías leer primero.

Parte 4. Tabla final de una línea por pregunta: número, tema, archivo:línea de la evidencia, y si la comprobaste ejecutando (sí/no).

Reglas: no inventes líneas ni resultados; si no pudiste comprobar algo, escribe "no comprobado". No suavices las debilidades. Escribe en español claro y sin relleno.
```

**Qué produjo la IA**

Doce preguntas de profesor con su respuesta anclada a archivo y línea (cuatro de diseño, tres de conceptos del paradigma, tres de decisiones discutibles y dos de integración con la tienda), una autocrítica con las tres defensas más débiles y una tabla final que indica qué respuestas se comprobaron ejecutando. No modificó archivos.

**Acierto** — qué resolvió correctamente

Casi todas las respuestas se comprobaron ejecutando: según su tabla final, la de herencia (pregunta 6) se respondió solo leyendo el código y la de la promoción nueva (pregunta 3) se comprobó en el prompt anterior y no se repitió. Dejó dos hallazgos nuevos: el atributo `corta` no cambia ningún resultado (736 contextos sin diferencias, con un tope de ítems que salta en vez de cortar), y con datos de estilo Shopify aparecen tres riesgos: la ventana de 60 días del historial deja el caso 0 sin disparo, un `stock=None` produce `TypeError`, y la búsqueda de la última compra tarda 0,32 s con 2000 productos y 5000 compras. Señaló qué no se puede defender bien: no hay pruebas guardadas de la extensibilidad ni de los `ValueError`.

**Falla** — qué salió mal, con la salida real

El agente afirmó que un catálogo con SKU repetido hace fallar esta versión con `ValueError`. El asistente lo comprobó con el primer producto del caso 0 duplicado: ni la versión imperativa ni la orientada a objetos fallaron (ambas dieron 17072). La afirmación era demasiado general, y se corrigió en el prompt 09.

**Corrección** — qué se pidió para repararlo y cómo quedó

Los hallazgos se convirtieron en pruebas guardadas en el prompt 09, y la afirmación sobre el SKU repetido se acotó ejecutando.

**Decisión** — por qué se reformuló así y no de otra manera

Se pidió un ensayo de defensa en modo profesor porque la defensa del código pesa mucho en la nota, y se prohibió modificar archivos para que lo flojo no cambiara el código ya probado. Las doce preguntas las eligió el asistente a partir de la traza y los diagramas; no son las de un profesor real. Se redactó con apoyo del asistente.

---

### P-OO-09

- **Fecha:** 14 de noviembre de 2026
- **Tramo:** final
- **Archivo / commit:** `fase2/tests/test_extensibilidad_oo.py` (nuevo; sin commit: el repositorio aún no tiene ninguno)

**Prompt (literal)**

```text
Prompt P-OO-09 · Cierre de la versión orientada a objetos

Contexto: el ensayo de defensa dejó hallazgos que hoy solo existen en el chat. Este prompt los convierte en pruebas guardadas y cierra el paradigma. Sigue sin estar permitido leer las carpetas de los otros paradigmas ni `prompts/`. Puedes modificar SOLO el archivo nuevo que se indica abajo. No cambies `fase2/src/oo/carrito.py`, `fase2/src/comun/` ni las pruebas existentes.

Parte 1. Crea `fase2/tests/test_extensibilidad_oo.py` con pruebas que guarden lo que comprobaste en la terminal. Como son pruebas de clases propias de esta versión, importan solo de `src.oo.carrito` y no deben depender de las otras versiones. Incluye:
a) Un criterio nuevo (por ejemplo "precio hasta 3000 suma 5"), definido dentro del test como subclase de `Criterio`, entregado a un `ArmadorDeCarrito` con la tupla ampliada. Verifica el motivo y el puntaje de un producto concreto, y que ninguna clase existente fue editada.
b) Una promoción nueva (por ejemplo "500 fijos desde 3 líneas"). Verifica que el caso 1 pasa de 22784 a 22284.
c) El orden de las promociones: con `EnvioGratis` antes de las otras dos, el neto que mide es distinto y el resultado cambia. Dime qué número obtienes.
d) La demostración de `corta`: un `TopeDeItems` que salta en vez de cortar no cambia ningún resultado en los 10 casos de `datos_prueba.py`. Como los 736 contextos eran de una comprobación previa, usa en la prueba solo los casos y bordes que estén realmente en el repositorio; si no puedes reproducir los 736, dime cuántos usas.
e) Los `ValueError` que lanza esta versión: una prueba por cada uno, con el texto o la condición que lo dispara.

Parte 2. Aclara dos cosas que afirmaste en el ensayo, ejecutándolas:
a) SKU repetido. Dijiste que un catálogo con SKU repetido hace fallar esta versión con `ValueError`. Yo probé con el primer producto del caso 0 duplicado y no falló: entregó 17072. Dime exactamente qué condición dispara el `ValueError` y arma una prueba mínima que falle y otra que no. Si tu afirmación era demasiado general, corrígela con claridad.
b) `stock=None`. Confirma con una prueba qué excepción ocurre. No la corrijas en el código: es una precondición de los datos que debe garantizar la integración.

Parte 3. Ejecuta la suite completa desde `fase2` y reporta cuántas pruebas pasan, fallan y se omiten. Si algo falla, no lo arregles en silencio: dime cuál y por qué.

Parte 4. Síntesis del paradigma, en texto, máximo 25 líneas, sin adornos:
- Qué hace bien este diseño y qué hace mal, con una evidencia para cada cosa.
- Qué limitaciones conocidas quedan (incluye `corta`, la doble evaluación de `se_cumple`, `Candidato` demasiado grande y la fuga de `lineas()`).
- Qué quedó sin probar o sin verificar.
- Qué decisiones tomaste tú sobre la marcha sin que el equipo las pidiera.

Reglas: no inventes resultados; si algo no lo ejecutaste, escribe "no comprobado". No suavices las debilidades.
```

**Nota sobre el envío.** Este prompt se envió **dos veces** en la sesión (a las 11:27 y a las 11:40, hora local); el segundo mensaje es idéntico al primero, comprobado por programa. El agente respondió a la segunda vez que ya estaba hecho, volvió a ejecutar la suite, resumió las partes 1 a 3 y entregó la síntesis de nuevo, esta vez dentro del límite de 25 líneas. No hubo cambios de código: la suite dio lo mismo antes y después. Se cuenta como un solo prompt.

**Qué produjo la IA**

El archivo `test_extensibilidad_oo.py` con 22 pruebas que guardan lo comprobado en el ensayo: un criterio nuevo y una promoción nueva sin editar clases existentes, el efecto del orden de las promociones, la demostración de que `corta` no cambia resultados, los tres `ValueError`, el SKU repetido (una prueba que falla y dos que no) y `stock=None`. Ejecutó la suite completa y entregó una síntesis del paradigma.

**Acierto** — qué resolvió correctamente

La suite completa dio 94 aprobadas, 0 fallidas y 46 omitidas (las 46 son de la versión funcional, sin implementar); `-k orientada` dio 36. Aceptó la corrección del asistente sobre el SKU repetido: el `ValueError` ocurre solo si la segunda copia llega a `agregar`, es decir, si puntúa y pasa las tres restricciones. Donde el asistente había escrito 736 contextos para `corta`, explicó que solo puede reproducir 320 (10 casos × 8 valores de `max_items` × 4 de `max_por_categoria`), porque importar `test_bordes.py` cargaría las otras versiones. Reconoció que su primera síntesis pasaba de 25 líneas.

**Falla** — qué salió mal, con la salida real

Ninguna prueba falló. El orden de las promociones no cambia el total en el caso 1 (22784 en ambos órdenes); el efecto solo se ve cerca del umbral (con un producto de evento a 27776, 24999 contra 21009), y por eso la prueba usa ese contexto sintético. La prueba de "ninguna clase fue editada" compara las clases en memoria contra una foto tomada al importar; no compara el archivo fuente.

**Corrección** — qué se pidió para repararlo y cómo quedó

No hubo nada que corregir en el código. La corrección fue sobre una afirmación del agente (el SKU repetido), hecha por el asistente ejecutando ambas versiones.

**Decisión** — por qué se reformuló así y no de otra manera

El plan original decía "suite completa y síntesis", y se añadieron las pruebas de extensibilidad porque el propio agente señaló que el argumento central del paradigma no tenía respaldo guardado. Se limitó a un único archivo nuevo y se prohibió tocar `carrito.py`, `comun/` y las pruebas existentes para que el cierre no cambiara lo ya probado. Se redactó con apoyo del asistente.

---

### P-OO-10

- **Fecha:** 21 de noviembre de 2026
- **Tramo:** adicional, posterior a la serie de nueve (optimización)
- **Archivo / commit:** `fase2/src/oo/carrito.py` (sin commit: el repositorio aún no tiene ninguno)

**Prompt (literal)**

```text
Prompt P-OO-10 · Optimización de la versión orientada a objetos

Contexto: en el ensayo de defensa se midió que el tiempo de armar_carrito crece con
productos x compras, y que la versión imperativa lo evita. Este prompt es un ciclo de
optimización: medir, localizar, cambiar, verificar. Sigue prohibido leer
fase2/src/imperativo/, fase2/src/funcional/ y prompts/. Sí puedes leer y ejecutar
fase2/medir_rendimiento.py y fase2/tests/test_aleatorio_equivalencia.py (están hechos para
esto; ejecutarlos no te obliga a leer las otras versiones). Puedes editar SOLO
fase2/src/oo/carrito.py.

1. MEDIR ANTES. Ejecuta, desde fase2:
       ..\.venv\Scripts\python.exe medir_rendimiento.py
   y muéstrame la tabla. Luego, con cProfile u otra forma que elijas, demuestra dónde se
   va el tiempo con 2000 productos y 5000 compras. No des por hecho dónde está el cuello
   de botella: compruébalo y dime qué función domina y cuánto del total.

2. PROPUESTA. Antes de editar, dime en pocas líneas qué cambiarías y por qué, con número de
   línea, y cómo conserva las reglas de la especificación: la decisión A (si dos compras
   del mismo SKU tienen la misma fecha, gana la última del historial) y la decisión C (una
   compra con fecha posterior a "hoy" se ignora por completo). Respeta el diseño: las 22
   clases, el encapsulamiento y el polimorfismo. No agregues clases si no hacen falta, y
   dime por qué agregas cada una si agregas alguna.

3. IMPLEMENTAR el cambio mínimo. Comentarios en español que expliquen el porqué.

4. VERIFICAR, ejecutando y mostrándome la salida:
   a) la suite completa: ..\.venv\Scripts\python.exe -m pytest
   b) fase2/tests/test_aleatorio_equivalencia.py (compara las tres versiones con miles de
      contextos al azar);
   c) tus 22 pruebas de test_extensibilidad_oo.py.
   Si algo falla, no lo arregles en silencio: dime cuál y por qué.

5. MEDIR DESPUÉS con el mismo comando del punto 1 y dame una tabla antes/después con las
   mismas tamaños, la mejora en veces, y si el resultado de las tres versiones sigue
   siendo idéntico.

6. ACTUALIZAR LOS COMENTARIOS: si en carrito.py hay una limitación documentada sobre este
   costo, corrígela para que diga lo que es cierto ahora. Si el problema no quedó resuelto
   del todo, dilo.

7. AUTOCRÍTICA: qué riesgo tiene el cambio (por ejemplo, estado compartido, un índice
   desactualizado, memoria), qué quedó sin comprobar, y si optimizaste algo más de lo que
   pedí.

Reglas: no cambies pruebas ni resultados esperados, no inventes mediciones, y si algo no
lo ejecutaste escribe "no comprobado".
```

**Qué produjo la IA**

Un ciclo de optimización completo: medición antes (tabla de tiempos), perfilado que localiza el cuello de botella, propuesta escrita antes de editar, el cambio, la verificación y la medición después. El cambio: `desde_contexto` recorre el historial una sola vez y construye un diccionario de SKU a última compra válida; `_ultimas_compras` reemplaza a `_buscar_ultima_compra`, y `Candidato` recibe ese índice como cuarto parámetro del constructor. Siguen siendo 22 clases. El archivo pasó de 890 a unas 928 líneas.

**Acierto** — qué resolvió correctamente

Con 2000 productos y 5000 compras, el tiempo bajó de **335,7 ms a 8,5 ms** (unas 39 veces); con 200×500 pasó de 3,9 a 0,9 ms y con 1000×2500 de 74,0 a 4,2 ms. El perfilado mostró que `_buscar_ultima_compra` ocupaba el 87,7 % del tiempo (2000 llamadas, cada una recorría el historial completo). La suite completa dio 218 aprobadas, 0 fallidas y 0 omitidas; la prueba aleatoria de equivalencia entre las tres versiones y las 22 pruebas de extensibilidad también pasaron. Conservó las decisiones A (con la misma fecha gana la última compra del historial) y C (una compra futura se ignora). No tocó pruebas ni resultados esperados. Declaró lo que no quedó resuelto: la versión sigue unas 2,7 veces más lenta que la imperativa, la puntuación pasó a ser el 81 % del tiempo y dentro de ella está la doble evaluación de `se_cumple`, que no se tocó porque no se pidió.

**Falla** — qué salió mal, con la salida real

Ninguna en el código. Dos observaciones declaradas por el agente: (1) un `Grep` sobre todo `fase2` devolvió una línea de `src/funcional/carrito.py` (la 545), contenido de otra versión que llegó a su contexto aunque el prompt prohibía leer esa carpeta; dice que no abrió el archivo ni usó esa línea, pero no se pudo verificar de forma independiente; (2) el cambio modifica la interfaz de `Candidato`, que ahora exige el índice, aunque nadie más lo construye directamente. No hay una prueba propia del índice: las reglas A y C las cubren los casos 8 y 9 y la prueba aleatoria. La suite antes del cambio, con los archivos actuales, no se ejecutó (queda "no comprobada").

**Corrección** — qué se pidió para repararlo y cómo quedó

Es el ciclo de optimización que pide el enunciado: se midió, se localizó, se cambió y se midió de nuevo. La limitación que había quedado documentada solo en el chat del ensayo de defensa (el costo de `_buscar_ultima_compra`, medido en 0,32 s con 2000×5000) quedó resuelta; en `carrito.py` no había ningún comentario que corregir, y la explicación quedó en los docstrings de `desde_contexto` y `_ultimas_compras`.

**Decisión** — por qué se reformuló así y no de otra manera

Se pidió medir antes de cambiar y proponer antes de editar, para no optimizar por intuición, y se prohibió tocar pruebas y resultados esperados. Se agregaron al repositorio dos archivos del asistente de organización, `fase2/tests/test_aleatorio_equivalencia.py` y `fase2/medir_rendimiento.py`, para que el agente pudiera verificar sin leer las otras versiones. El prompt tiene un error de redacción ("las mismas tamaños"), que no afectó la respuesta. Se numeró 10 porque los nueve prompts de la serie ya estaban usados. Se redactó con apoyo del asistente.

---

### P-OO-11

- **Fecha:** 23 de noviembre de 2026 (11:43, hora de Chile; marca UTC 2026-11-23T14:43Z). El informe del agente es de las 11:50.
- **Tramo:** adicional, posterior a la serie de nueve (modalidad interactiva)
- **Archivo / commit:** `fase2/src/oo/carrito.py` y `fase2/tests/test_interactivo_oo.py` (nuevo; sin commit)

**Prompt (literal)**

Llegó a la sesión como mensaje de otra sesión de Claude ("Contenido de la carpeta", el asistente de organización), no escrito en el chat. Se copia el contenido del mensaje, sin el encabezado que agrega la aplicación.

```text
Prompt P-OO-11 · Modalidad interactiva: diseño breve e implementación (versión orientada a objetos)

Contexto: el índice del informe exige una segunda modalidad de uso, en la que el cliente ajusta la propuesta del carrito. Está definida en docs/especificacion_interactiva_v2.md (complementa docs/especificacion_disparador.md; armar_carrito NO cambia). Léelos completos.
Ya existen, creados por el asistente de organización, y NO debes modificarlos:
- los tipos Ajuste, Sugerencia y ResultadoAjuste en fase2/src/comun/modelos.py;
- CATALOGO_COMPLEMENTOS y CASOS_COMPLEMENTOS en fase2/src/comun/datos_prueba.py;
- fase2/tests/test_interactivo_casos.py, con los casos de aceptación calculados a mano (sus pruebas se omiten mientras ajustar_carrito no exista).

Tarea: implementar ajustar_carrito(ctx, propuesta, ajustes) -> ResultadoAjuste en fase2/src/oo/carrito.py, aplicando el paradigma orientado a objetos.

Reglas de la sesión:
- Sigue prohibido leer fase2/src/imperativo/, fase2/src/funcional/ y prompts/. No hagas Grep sobre todo fase2: busca solo en tu carpeta, en docs/ y en tests/test_interactivo_casos.py.
- Puedes modificar SOLO fase2/src/oo/carrito.py (agregar lo que necesites, sin cambiar la lógica de armar_carrito) y crear el archivo nuevo fase2/tests/test_interactivo_oo.py.
- Otros dos agentes implementan a la vez las otras versiones. Si la suite completa falla por archivos que no son tuyos, no los toques: repórtalo.
- No me hagas preguntas. Si encuentras una ambigüedad, elige la lectura más literal de la especificación, impleméntala y anótala en el informe final con la sección citada.

Pasos:
1. Antes de editar, escribe en el chat una nota de diseño de máximo 25 líneas: cómo modelas esto con objetos (un objeto por acción —Quitar, Cambiar, Agregar, Descartar— con el mismo mensaje aplicar; herencia o composición, y por qué), cómo reutilizas las Restriccion del paso 4 y las Promocion del paso 5, qué tendrías que duplicar, y las ambigüedades que ves con la decisión que tomas. No esperes respuesta: sigue.
2. Implementa, incluida la acción descartar (sección 3.6), las sugerencias (3.5) y el recálculo de promociones con las definiciones evaluadas con ctx, nunca leyendo el texto del motivo.
3. Escribe pruebas propias en test_interactivo_oo.py: que ctx y propuesta no se modifican, que los rechazos conservan el orden, que agregar sobre una propuesta NO_DISPARADO funciona, y una prueba de extensibilidad al estilo de test_extensibilidad_oo.py: que se puede agregar una acción nueva (definida en el propio archivo de pruebas) sin modificar las clases de acciones existentes.
4. Verificación: ejecuta desde fase2 ..\.venv\Scripts\python.exe -m pytest tests/test_interactivo_casos.py -k oo y después la suite completa. Comprueba que armar_carrito no cambió comparando el árbol sintáctico sin docstrings antes y después con el MISMO intérprete.
5. Informe final: qué hiciste, resultados (pasan, fallan, omitidas), lo que no comprobaste, las decisiones que tomaste tú sin que se pidieran, y los errores que cometiste y cómo los corregiste. Si algo no se ejecutó, escribe "no comprobado". No hagas commit.
```

**Qué produjo la IA**

Una nota de diseño antes de editar: una clase abstracta `Accion` con el mensaje `aplicar` y cuatro subclases (`Quitar`, `Cambiar`, `Agregar`, `Descartar`); `CarritoEnAjuste` que hereda de `CarritoEnConstruccion`; las comprobaciones del paso 4 por composición (`CumpleTope` envuelve una `Restriccion`); `SugeridorDeComplementos` y `AjustadorDeCarrito`. Después, la implementación: 12 clases nuevas (34 en total), dos métodos nuevos en `Candidato` (`del_catalogo` y `complementos`) y `test_interactivo_oo.py` con 19 pruebas.

**Acierto** — qué resolvió correctamente

Los 54 casos de aceptación de la versión pasaron (`test_interactivo_casos.py -k oo`) y también `test_interactivo_equivalencia.py`. Comparó el árbol sintáctico sin docstrings con el mismo intérprete: las 114 definiciones que usa `armar_carrito` quedaron idénticas, y solo cambió la línea de import desde `modelos`. Anotó las ambigüedades con la lectura elegida (el `precio_unitario`, dónde van las comprobaciones 1 y 2, quitar y volver a agregar, el momento de las sugerencias) y las decisiones que tomó sin que se pidieran.

**Falla** — qué salió mal, con la salida real

La suite completa dio 454 pasan y 2 fallan, ambas en `test_extensibilidad_oo.py`. Según el agente, la causa es la línea 75 de ese archivo, "que escribí en P-OO-09 y exige len(FOTO_CLASES) == 22; ahora hay 34. Es una suposición frágil de la prueba, no un error del código". No la corrigió porque el prompt no permitía editar pruebas existentes. Quedaron sin comprobar los datos que violan las precondiciones (entre ellos una acción desconocida, que lanza `KeyError`) y una sugerencia hacia un producto sin stock.

**Corrección** — qué se pidió para repararlo y cómo quedó

Se corrigió en el P-OO-12, que autorizó modificar solo esa prueba.

**Decisión** — por qué se reformuló así y no de otra manera

Es uno de los tres prompts paralelos de la modalidad interactiva (P-IMP-10, P-OO-11 y P-FUN-11), con la misma estructura y una indicación propia del paradigma: un objeto por acción con el mismo mensaje `aplicar`, y una prueba de extensibilidad que agregue una acción nueva sin modificar las clases existentes. Lo envió el asistente de organización a la sesión por la herramienta de mensajes entre sesiones.

---

### P-OO-12

- **Fecha:** 23 de noviembre de 2026. Se envió a las 11:51 (hora de Chile; marca UTC 2026-11-23T14:51Z), cuando la sesión ya había llegado al límite de uso; se ejecutó a las 17:44, después de que el usuario escribiera en el chat "Inténtalo de nuevo".
- **Tramo:** adicional, posterior a la serie de nueve (modalidad interactiva)
- **Archivo / commit:** `fase2/tests/test_extensibilidad_oo.py` (sin commit)

**Prompt (literal)**

Llegó como mensaje de otra sesión ("Contenido de la carpeta"). Se copia el contenido del mensaje, sin el encabezado que agrega la aplicación.

```text
Prompt P-OO-12 · Corregir la prueba de las 22 clases

Tienes permiso para modificar SOLO fase2/tests/test_extensibilidad_oo.py. En la línea 75, _nada_existente_fue_editado exige len(FOTO_CLASES) == 22. Cámbiala para que compruebe lo que la prueba quiere decir: que las 22 clases originales (nómbralas, o toma la foto antes de ajustar_carrito) conservan los mismos atributos y métodos, y que las cinco tuplas por defecto no cambiaron; las clases nuevas de la modalidad interactiva no deben hacerla fallar. No cambies nada más. Ejecuta tests/test_extensibilidad_oo.py y la suite completa desde fase2 y reporta pasan, fallan y omitidas. Si algo no se ejecutó, escribe "no comprobado". No hagas commit.
```

**Qué produjo la IA**

Cambió solo `_nada_existente_fue_editado`: en lugar de exigir `len(FOTO_CLASES) == 22`, nombra las 22 clases originales y exige que estén todas en la foto; las demás comprobaciones (atributos y métodos de las clases de la foto y las cinco tuplas por defecto) siguen igual.

**Acierto** — qué resolvió correctamente

`test_extensibilidad_oo.py` dio 22 pasan y la suite completa 456 pasan, 0 fallan y 0 omitidas. Comprobó en la terminal que la prueba sigue detectando cambios: al modificar en memoria `TopeDeItems.corta` la comprobación devuelve falso, y al restaurarlo, verdadero.

**Falla** — qué salió mal, con la salida real

Ninguna en la prueba. El primer intento no se ejecutó porque la sesión estaba en el límite de uso ("You've hit your 5-hour limit").

**Corrección** — qué se pidió para repararlo y cómo quedó

El usuario pidió "Inténtalo de nuevo" y el agente ejecutó el prompt sin cambios.

**Decisión** — por qué se reformuló así y no de otra manera

Se autorizó modificar un solo archivo y se pidió que la prueba comprobara lo que quiere decir (que las clases originales no cambiaron) en vez de un número fijo de clases, para que las clases de la modalidad interactiva no la hicieran fallar. Lo envió el asistente de organización por la herramienta de mensajes entre sesiones.

---

## Síntesis del paradigma

Los nueve prompts están usados. Es un resumen del registro y de la síntesis que entregó el agente en el prompt 09.

- **Qué hizo bien la IA en este paradigma:** propuso cuatro jerarquías con base abstracta y una de dos niveles, redujo el diseño de 32 a 22 clases con el motivo de cada decisión, y las 34 pruebas pasaron en la primera ejecución de la versión completa. Preguntó tres ambigüedades en vez de resolverlas por su cuenta. En la revisión y el ensayo de defensa encontró por sí misma las debilidades del diseño (`corta`, `Candidato` demasiado grande, la fuga de `lineas()`, la extensibilidad con techo) y las comprobó ejecutando.
- **Dónde falló de forma recurrente:** en el diseño, el sobrediseño inicial (32 clases, con envoltorios). En la lógica del código no falló: no hubo ninguna corrección de lógica, solo de comentarios (prompt 06). Afirmó de más en dos ocasiones: un comentario que decía que agregar una regla "nunca" edita clases existentes, y que un SKU repetido siempre hace fallar la versión.
- **Qué tipo de reformulación funcionó mejor:** pedir que justificara cada clase y que redujera el diseño conservando las jerarquías; dar las respuestas a las ambigüedades antes de programar; prohibir tocar pruebas y resultados esperados; pedir que comprobara ejecutando en vez de afirmar; y pedir una autocrítica explícita.
- **Qué quedó sin verificar:** la equivalencia con las otras versiones (la prueba `test_equivalencia.py` se omite hasta que exista la funcional), la decisión F (sin prueba), el comportamiento con datos reales de la tienda, y que los diagramas Mermaid se dibujen bien.
- **Limitaciones conocidas del diseño (documentadas, no corregidas):** `corta` es un condicional sobre un dato y no cambia ningún resultado (320 contextos); cada criterio evalúa `se_cumple` dos veces por candidato (100 llamadas en el caso 1, 42 repetidas); `Candidato` tiene 24 métodos y estado mutable; `lineas()` entrega los mismos `Candidato`; la privacidad es por convención. La limitación de rendimiento que tenía (la última compra se buscaba recorriendo todo el historial por producto) se resolvió en el P-OO-10: con 2000×5000 bajó de 335,7 a 8,5 ms; sigue unas 2,7 veces más lenta que la imperativa, por la puntuación y la doble evaluación de `se_cumple`.
- **Estado final (22-nov):** 22 clases en unas 928 líneas; suite completa 218 aprobadas, 0 fallidas, 0 omitidas (incluye las pruebas de las otras versiones y de la integración). Con 2000×5000: 8,5 ms.
- **Qué del código final es nuestro y no de la IA:** lo declara el equipo en la sección 5.2.7 del informe. La especificación, los datos de prueba, los resultados esperados y las decisiones F a K los generó el asistente.
