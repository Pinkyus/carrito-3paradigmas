# Marco teórico: los tres paradigmas en Python

Borrador base para el informe de la Fase 2 (ítems de paradigma imperativo, orientado a objetos y funcional).
Formato de citas y referencias según el *Manual resumen de la 7a edición APA* (Biblioteca Central FCFM, 2021),
que está en la raíz del proyecto.

> **Cómo usar este archivo.** Los párrafos están parafraseados y redactados en tercera persona, como pide la pauta,
> pero siguen siendo un punto de partida: el informe debe llevar la redacción del equipo. Copiarlos tal cual
> es justamente el plagio que la pauta prohíbe. Reescríbanlos con sus palabras y mantengan las citas.

---

## 1. Convenciones aplicadas (Manual APA, 2021)

| Regla | Aplicación en este archivo | Manual |
|---|---|---|
| Se prefiere parafrasear a copiar | Todo el texto es paráfrasis, sin citas textuales | pág. 8 |
| Cita en el texto: autor, año y página | `(Ramalho, 2022, p. 235)` | págs. 6 y 10 |
| Cada cita debe estar en la lista de referencias, y viceversa | Ver sección 8 | pág. 9 |
| Libro: `Apellido, A. A. (Año). *Título* (Xa ed.). Editorial.` | Sebesta y Ramalho | pág. 18 |
| Sin fecha: `(s.f.)`; sin autor: el título pasa a su lugar | Kuchling | pág. 17 |
| Fecha completa en información disponible en la web | McCluskey | pág. 16 |
| Cita de cita: `(Autor, como se citó en Autor, año, p. x)`; en la lista solo va la obra consultada | Van Rossum en Ramalho | pág. 12 |
| Referencias en orden alfabético con sangría francesa de 1,27 cm | Aplicar la sangría en Word | pág. 16 |

**Obra sin páginas impresas.** El ejemplar de Sebesta que hay en `fuentes/` es una edición electrónica sin
numeración de página. Por eso se cita por sección (`sec. 1.4`). Si el informe necesita una cita textual, hay que
ubicar el número de página en la edición impresa o en el libro de la biblioteca.

---

## 2. Paradigma imperativo

Sebesta (2019, sec. 1.4) explica que los lenguajes imperativos se diseñaron en torno a la arquitectura de von Neumann,
en la que datos y programa comparten la misma memoria. De esa arquitectura derivan sus rasgos centrales: las variables,
que modelan las celdas de memoria; las sentencias de asignación, que reproducen el traslado de resultados hacia la memoria;
y la repetición iterativa, que resulta la forma más eficiente de repetir código en esa máquina. Según el mismo autor, esa
eficiencia desalienta el uso de la recursión, aunque esta a veces sea más natural.

La consecuencia de este diseño es que los programas imperativos poseen un estado que cambia a lo largo de la ejecución y que
está representado por sus variables. Sebesta (2019, sec. 15.1) señala que quien escribe y quien lee el programa debe comprender
cómo se usan esas variables y cómo evoluciona el estado, tarea que se vuelve ardua en programas grandes. El autor también
clasifica los lenguajes en imperativos, funcionales, lógicos y orientados a objetos, y sostiene que incluso los lenguajes de
scripting son imperativos en todo sentido (Sebesta, 2019, sec. 1.5).

En el caso de Python, la documentación oficial lo describe como un lenguaje multiparadigma y presenta el estilo funcional
en contraste con el procedural, el declarativo y el orientado a objetos (Kuchling, s.f.). Ramalho (2022, p. 231) recoge, además,
la declaración de Guido van Rossum de que conocía lenguajes imperativos como C y Algol 68 y de que nunca vio a Python como un
lenguaje funcional (Van Rossum, como se citó en Ramalho, 2022, p. 231), lo que sitúa el origen del lenguaje en la tradición imperativa.

**Fuentes del ítem:** Sebesta (2019); Kuchling (s.f.); Ramalho (2022). Tres, en el límite del mínimo; ver sección 5.

---

## 3. Paradigma orientado a objetos

Sebesta (2019, sec. 12.2.1) establece que un lenguaje orientado a objetos debe ofrecer tres rasgos: tipos abstractos de datos,
herencia y enlace dinámico de las llamadas a métodos. La herencia responde a dos problemas de los tipos abstractos aislados:
la dificultad de modificarlos para reutilizarlos y la imposibilidad de organizar el programa según las relaciones entre las
categorías del problema, que pueden ser de hermanos o de padres e hijos (Sebesta, 2019, sec. 12.2.2).

El autor distingue además el envío de un mensaje de la llamada a un subprograma. Mientras un subprograma procesa datos que le
llegan como parámetro o que obtiene de forma no local o global, un método opera, al menos en parte, sobre datos que pertenecen
al propio objeto, y en un tipo abstracto esos datos solo deberían manipularse por esa vía (Sebesta, 2019, sec. 12.2.2). El
enlace dinámico, por su parte, permite que una referencia a la clase base apunte a un objeto de una subclase y que el sistema
decida en ejecución qué método invocar; Sebesta (2019, sec. 12.2.3) indica que uno de sus propósitos es facilitar la extensión
del sistema durante el desarrollo y el mantenimiento.

Sebesta (2019, sec. 1.5) matiza, sin embargo, que el paradigma orientado a objetos no constituye una categoría de lenguajes
distinta, porque los lenguajes que lo soportan surgieron de los imperativos y las extensiones necesarias no son profundas.
Este matiz será relevante al comparar las versiones: dentro de cada método de la versión orientada a objetos seguirá existiendo
código de estilo imperativo.

Un caso de uso cercano al componente es el patrón Strategy, que Ramalho (2022, pp. 342-343) ilustra con el cálculo de descuentos
en una tienda en línea. El patrón define una familia de algoritmos, encapsula cada uno y los vuelve intercambiables, de modo que
el algoritmo varía con independencia de quien lo usa. En el ejemplo, el contexto es la orden de compra, la estrategia es una clase
abstracta `Promotion` y las estrategias concretas son las subclases de cada regla de descuento (Ramalho, 2022, pp. 343-344).

**Fuentes del ítem:** Sebesta (2019); Ramalho (2022). **Solo dos: falta al menos una.** Ver sección 5.

---

## 4. Paradigma funcional

Para Sebesta (2019, sec. 15.3), el diseño de un lenguaje funcional busca imitar las funciones matemáticas al máximo. Un lenguaje
puramente funcional no usa variables ni asignaciones, y por eso carece de estado en el sentido operacional; sin variables no hay
iteración, de modo que la repetición se expresa con recursión. Una función devuelve siempre el mismo resultado ante los mismos
parámetros, propiedad llamada transparencia referencial, que además facilita las pruebas porque cada función puede verificarse
sin considerar su contexto. El autor aclara que la mayoría de los lenguajes llamados funcionales incorporan algún rasgo imperativo
(Sebesta, 2019, sec. 15.3). Esta idea se vincula con el argumento de Backus, que defendió que los programas sin efectos secundarios son
más legibles y confiables (Sebesta, 2019, sec. 15.1).

La documentación oficial de Python recoge esa misma noción: en el estilo funcional las funciones reciben entradas y producen
salidas sin un estado interno que afecte el resultado, y se evitan los efectos secundarios, aunque no todos se pueden eliminar, como
imprimir o esperar. Por ello el texto sugiere que un programa Python de estilo funcional use asignaciones locales sin modificar
variables globales (Kuchling, s.f.). Entre las ventajas menciona la modularidad, la facilidad de depuración y prueba, y la
componibilidad. Las list comprehensions y las generator expressions se presentan como una notación tomada de Haskell para operar
sobre iteradores (Kuchling, s.f.).

Ramalho (2022) aporta los elementos concretos del lenguaje. Las funciones son objetos de primera clase porque pueden crearse en
ejecución, asignarse a variables, pasarse como argumento y devolverse como resultado (p. 231), y una función de orden superior es
la que recibe una función o devuelve una (p. 234). El autor precisa que las list comprehensions y las generator expressions realizan
el trabajo de `map` y `filter` con más legibilidad, que `reduce` pasó al módulo `functools` y que `sum` cubre su uso más común
(Ramalho, 2022, p. 235). La inmutabilidad se obtiene con tuplas con nombre o con clases de datos declaradas congeladas, que lanzan
una excepción si se intenta asignar un campo después de crear la instancia (Ramalho, 2022, p. 168). Por último, el mismo autor
muestra que el patrón Strategy puede implementarse con funciones en lugar de clases, reduciendo de forma significativa las líneas
de código (Ramalho, 2022, p. 342).

**Fuentes del ítem:** Sebesta (2019); Kuchling (s.f.); Ramalho (2022).

---

## 5. Cobertura frente a la pauta (mínimo 3 citas por ítem)

| Ítem evaluado | Fuentes en este archivo | Estado |
|---|---|---|
| Paradigma imperativo | Sebesta, Kuchling, Ramalho | Cumple el mínimo, pero Kuchling y Ramalho aportan poco sobre lo imperativo. Conviene reforzar con una fuente más. |
| Paradigma orientado a objetos | Sebesta, Ramalho | **Falta una fuente como mínimo.** |
| Paradigma funcional | Sebesta, Kuchling, Ramalho | Cumple. |
| IA generativa, prompting y e-commerce | Ninguna | **Pendiente por completo.** El enlace de `fuentes/Links.txt` no fue revisado. |

Las mismas tres obras se repiten en los tres ítems. Una misma obra puede citarse varias veces, pero conviene sumar otras
para que el marco teórico no dependa de tres libros.

---

## 6. Eventos en la integración con la tienda

Para la capa de eventos, McCluskey (2026) propone usar la Admin API para operar sobre los datos y los webhooks para detectar
cambios, con un flujo en el que el evento llega a una cola y varios consumidores lo procesan de forma independiente, de manera
que la lentitud de un sistema no detenga a los demás. El mismo texto recomienda diseñar con idempotencia, reintentos y colas
de mensajes fallidos, y advierte que en el inventario el evento por sí solo no basta, porque se requiere validación y control
de sobrescritura (McCluskey, 2026).

Se trata de un artículo corporativo de la propia plataforma, de carácter general y sin código, por lo que sirve para justificar
el diseño por eventos, pero no para sustentar su implementación técnica. Eso requiere la documentación de la API de la plataforma elegida.

---

## 7. Lectura propia para el componente

Esta sección es análisis del equipo y no necesita cita. Aterriza las fuentes en el carrito, y su propósito es que las diferencias
entre versiones sean visibles en el código.

| | Imperativa | Orientada a objetos | Funcional |
|---|---|---|---|
| Dónde vive el estado del carrito | Una lista y un total mutables, modificados dentro de bucles | Dentro de un objeto `Carrito` que protege sus invariantes | En un valor inmutable que cada paso reemplaza por otro |
| Cómo se agrega una promoción nueva | Se edita el procedimiento | Se agrega una subclase, sin tocar el resto | Se agrega una función a la secuencia |
| Cómo se descarta lo que no cabe | `continue` dentro del bucle, `break` al llegar al tope de ítems | Una restricción que responde `permite` | `reduce` sobre un estado inmutable que decide si agrega o salta |
| Qué prueba que sigue el paradigma | No hay clases ni pipeline de funciones | No hay una sola clase que contenga todo el procedimiento | Ninguna entrada se modifica |

**Experimento propuesto para el análisis comparativo.** Agregar una regla nueva (por ejemplo, envío gratis sobre un monto)
en las tres versiones y contar cuántos archivos y líneas hubo que tocar. Es un dato propio que respalda la comparación.

---

## 8. Referencias

Orden alfabético. Al pasar al informe, aplicar sangría francesa de 1,27 cm a la segunda línea (Manual APA, 2021, pág. 16).

Kuchling, A. M. (s.f.). *Functional programming HOWTO*. Python documentation. https://docs.python.org/3/howto/functional.html

McCluskey, B. (7 de junio, 2026). *API integration strategy for Shopify: A practical guide for 2026*. Shopify. https://www.shopify.com/il/enterprise/blog/api-integration-strategy

Ramalho, L. (2022). *Fluent Python: Clear, concise, and effective programming* (2.ª ed.). O'Reilly Media.

Sebesta, R. W. (2019). *Concepts of programming languages* (12.ª ed.). Pearson.

---

## 9. Pendientes de verificación

1. **Kuchling (s.f.).** El autor figura en el historial de revisiones de la página ("originalmente escrito por A. M. Kuchling") y no en el encabezado.
   La fecha se dejó como `s.f.` porque no se pudo confirmar la de última actualización; si la página la muestra, la regla del manual es usarla
   (pág. 15). Falta completar el nombre del sitio con la versión de Python que muestre la página. Además, la parte de `functools`, `lambda` y `reduce`
   del HOWTO llegó solo como resumen, por lo que no se usó aquí.
2. **McCluskey (2026).** La fecha (7 de junio de 2026) fue confirmada por el equipo. La URL canónica se dedujo de los enlaces de la página, no de
   la dirección de traducción que se había compartido: abrirla una vez antes de entregar.
3. **Sebesta y Ramalho** se citaron como libros. El PDF es una copia de trabajo, no una fuente distinta, así que no lleva URL ni cambia la referencia.
4. **Sebesta, páginas.** Citado por sección. Para una cita textual hace falta el número de página impreso.
5. **Manual de la FCFM.** Es un resumen y no trae plantilla para páginas web ni para documentación en línea. Para Kuchling y McCluskey se aplicaron
   los cuatro elementos básicos (autor, fecha, título, fuente) y las reglas de elementos faltantes de la pág. 17. Si la cátedra exige la edición completa
   del manual de la APA, conviene contrastar esos dos formatos.
