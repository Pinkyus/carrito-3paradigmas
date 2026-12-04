# Revisión del "Borrador Avanzado del Informe Final" (23-nov-2026)

Revisión hecha por el asistente de organización sobre el texto que el usuario pegó (de origen no registrado: no lo escribió el asistente). Se
comparó contra el código del repositorio, los registros de `prompts/`, `docs/` y las ejecuciones de `pytest`. **Lo que no pudo comprobar
queda marcado "no comprobado".** No se editó el borrador: aquí van las correcciones para que el equipo las aplique al Word.

## 1. Veredicto

La estructura sigue el índice de la pauta nueva y el borrador tiene buenas ideas, pero **no se puede entregar tal cual**: hay datos que no
coinciden con lo que se construyó, nombres de clases y funciones que no existen, cifras desactualizadas, una afirmación de investigación que
no se hizo, referencias que no están en `docs/referencias.md` y faltan secciones que la pauta exige (5.x.4 a 5.x.7 y 5.4).

## 2. Errores comprobados contra el repositorio

| Dónde | El borrador dice | Lo que hay | Corrección |
|---|---|---|---|
| 1.3 | Modelos "Claude 5 / Sonnet 5.5 y Opus 5.5" | Según los metadatos de las sesiones: `claude-fable-5-2` (prompts iniciales) y `claude-opus-5-5` (después). Sonnet 5.5 es el asistente de organización | Escribir los dos modelos reales por sesión (ver `docs/registro_asistente.md`, sección 1) |
| 3.1 | Ámbitos: `read_products`, `read_inventory`, `read_customers`, `read_orders` y `write_draft_orders` | La app tiene del orden de cien ámbitos (reducirlos es una tarea pendiente) | Reducirlos en el Dev Dashboard **antes** de describirlos, o escribir lo que realmente tiene |
| 3.1 | Enlace con formato roto (`[…](https://.myshopify.com/…)`) | Es texto pegado con Markdown | Escribir la URL de `tiendalepra223.myshopify.com` como texto |
| 3.5 | "se documentó esta frontera… las órdenes de demostración deben situarse dentro de la ventana" | `createdAt` no se puede fijar; `processedAt` sí. Los pedidos de prueba se cargaron hoy con `processedAt` histórico y la integración lee `processedAt`. **La limitación de 60 días no se resolvió: se esquivó** | Decirlo así. En una tienda real, un pedido de hace 65 días se creó hace 65 días y, sin `read_all_orders`, no se leería |
| 3.5 | "La revisión de la referencia de webhooks (2026-10) confirmó… la ausencia de un evento de carrito abandonado" | **No se hizo esa revisión** (el prompt de investigación de la plataforma no se envió ni se respondió) | Quitar la frase, o hacer la investigación y citar la fuente |
| 4.1 | Constantes `DIAS_VENCIDO`, `PTS_VENCIDO`, `UMBRAL_STOCK_BAJO`… | Las constantes reales son `CICLO_DIAS`, `PROXIMO_DIAS`, `RECENCIA_DIAS`, `STOCK_BAJO`, `UMBRAL_ENVIO`, `DESCUENTO_ENVIO`, `PCT_PACK`, `PCT_EVENTO` (spec, sección 2; coinciden en la versión imperativa) | Usar esos nombres. Los puntajes (40, 20, 25, 15, +10, −20) están en la tabla de la sección 4 de la especificación; el nombre de sus constantes en el código no se comprobó |
| 4.1 | "resultados bit a bit idénticos" | Son idénticos según `clave()` (líneas ordenadas por SKU, motivos, montos, promociones) | Decir "idénticos según `clave()`" |
| 5.1.2 | "7 prompts efectivos (los dos últimos reservados sin uso)" | Después de la serie 01-07 se usaron P-IMP-08 (ensayo de defensa), P-IMP-09 (cierre) y P-IMP-10 (modalidad interactiva) | Reescribir con los registros de `prompts/imperativo.md` (pendiente de actualizar) |
| 5.1.3 | Procedimiento `ultimas_compras_por_sku` | La función se llama `indexar_ultimas_compras` | Corregir el nombre. Existen `dias_desde_ultima_compra`, `estado_de_reposicion`, `clave_orden`, `construir_motivo`, `armar_carrito` |
| 5.2.3 | Clases `LimiteItems`, `LimitePorCategoria`, `LimitePresupuesto`, y `Carrito` encapsulado | Son `TopeDeItems`, `TopePorCategoria`, `TopeDePresupuesto` y `CarritoEnConstruccion`; `CriterioAfinidad` (no "categoría"); `ModificadorStockBajo` y `ModificadorRecencia` | Corregir los nombres |
| 5.2.3 | "aproximadamente 928 líneas y 22 clases" | Con la modalidad interactiva son **34 clases** (22 + 12) y más de 1.400 líneas. Las 22 son las del paradigma base | Escribir "22 clases en la versión base y 34 con la modalidad interactiva"; contar las líneas con `wc -l` el día de entregar |
| 5.3.3 | `EstadoPromociones` | La clase se llama `EstadoPromos`. También existen `Senales`, `Candidato`, `EstadoSeleccion`, `Promocion`, `EstadoAjuste` e `Intento`; `ultimas_compras` | Corregir. El nombre `_paso_seleccion` no se comprobó |
| 5.3.2 | "desde más de 557 ms a 13,2 ms" | Según P-FUN-10: 544,2 ms → 13,5 ms (la medición previa a las dos optimizaciones fue 537,9 ms) | Usar 544,2 → 13,5 ms, declarando que lo midió el agente |
| 6.3 | "253 pruebas pasan… 163 omitidas" | El 23-nov la suite completa dio **473 pasan, 0 fallan, 0 omitidas** | Actualizar el número el día de entregar |
| 6.3 / 7.2 | "3,1 ms, 8,5 ms y 13,2 ms" | Los agentes informaron ~3,2 / 8,5 / 13,5 ms; en la corrida de `demo_en_vivo.py` del asistente salió 4,1 / 10,7 / 16,3 ms (depende del computador) | Usar una sola medición y decir con qué comando y en qué máquina |
| 7.3 | "más de dos órdenes de magnitud" | La mejora fue de unas 40 veces (335,7 → 8,5 ms; 544 → 13,5 ms): poco más de un orden de magnitud | Escribir "unas 40 veces" |
| 7.3 | "20 decisiones (A a U)… cerradas tras preguntas de los agentes" | A a U son **21**. A a K salieron de ambigüedades de los agentes y propuestas del asistente; L a U las propuso el asistente al especificar la modalidad interactiva | Decir 21 y atribuirlas bien (`docs/especificacion_disparador.md`, sección 8, y la v2 interactiva, sección 4) |
| Todas | Fórmulas con signos `$…$` | Word no las renderiza | Escribirlas en texto plano (por ejemplo, "d ≥ 30") |

## 3. Referencias

Ninguno de los autores citados (Sebesta, Ramalho, Lutz, Lott y Phillips, Kuchling, Laudon y Traver, Deveau, Dakhel, Vaithilingam, White) aparece
en `docs/referencias.md`, así que **el asistente no los puede dar por comprobados**. Antes de entregar:

1. Verificar cada referencia (autor, año, edición, DOI o URL) abriéndola, y confirmar que existe.
2. Verificar las **citas con página o sección** (por ejemplo "Sebesta, 2019, sec. 5.1" o "Ramalho, 2022, p. 235"). Son las más probables de estar mal; si no se pueden comprobar con el libro (hay PDFs en `fuentes/`), citar sin página.
3. Las cifras de mercado de 1.2 (45,99 %, 2,84 millones de comercios, 875 millones de compradores) vienen de un blog y de otra página comercial: son frágiles. Mejor justificar Shopify con su documentación oficial y con lo que el equipo midió.
4. La pauta pide **al menos 3 citas por ítem evaluado**; hay que contarlas por ítem (imperativo, OO, funcional, IA generativa) en el texto final.

## 4. Lo que no se pudo comprobar

- Las cifras de 4.3 sobre puntos de costo consumidos (5, 3, 5 y 13): vienen de las mediciones del agente de integración; hay que cotejarlas con `INTEGRACION.md`.
- Que "32 clases" fue el diseño inicial de OO (P-OO-01) y que 22 fue el podado (P-OO-02): coincide con lo que recuerda el asistente de `prompts/oo.md`, pero no se releyó hoy.
- Que P-IMP-01 prohibía clases, `map`, `filter`, `reduce` y comprensiones: no se releyó hoy.
- Todo el contenido de los análisis de código (5.x.3): se revisó solo el nombre de clases y funciones, **no la descripción de lo que hace cada una**. El equipo debe poder explicarlo línea a línea.

## 5. Lo que falta según la pauta

La estructura del informe de la pauta pide, **por cada paradigma**, estas subsecciones que el borrador no tiene:

- 5.x.4 Análisis de la operación en ejecución (lo que el código hace realmente frente a las reglas)
- 5.x.5 Ajustes a reglas que no se ejecutan correctamente y cómo se especificaron a la IA
- 5.x.6 Reparaciones cuando la IA "delira" o no cumple
- 5.x.7 Evidencias y output: aciertos, lógicas erradas y mejoras

y la sección **5.4 Comparación de las tres versiones** (el borrador la reparte en 4.2 y 7.2). Material real disponible: `prompts/*.md` (campos Acierto, Falla,
Corrección), `prompts/modalidad_interactiva.md`, `docs/registro_asistente.md` y la salida de `demo_en_vivo.py`.

## 6. Datos reales para llenar los [PENDIENTE]

| Pendiente | Dato disponible (fuente) |
|---|---|
| Modalidad interactiva, 6.2 | `..\.venv\Scripts\python.exe interactivo.py --correo cliente.demo@example.com --version imperativa --fecha 2026-09-15` (agregar `--crear` para escribir en la tienda; `--terminal` para consola) |
| Pruebas finales, 6.3 | 473 pasan, 0 omitidas (23-nov); repetir `pytest -v` el día de entregar y guardar la salida para el anexo C |
| Productos (3.2) | 12 productos activos: CAF-001, CAF-002, TE-001, AZU-001 (sin stock), TAZ-001, TAZ-002, PRE-001, CHO-001, PAN-001, MER-001, MOL-001, FIL-001 (informe de ShopifyC, 23-nov) |
| Navegación (3.2) | Inicio, Catálogo, Despensa, Menaje, Dulces, Navidad, Contacto (captura de la tienda) |
| Pago de prueba (3.2) | Bogus Gateway activado por el equipo; se hizo una compra de prueba (pedido #1004) |
| Envío (3.2) | "Envío estándar" a $3.990 CLP |
| Idioma | Español como predeterminado |
| Etiquetas de complemento (3.3) | PRE-001 y MOL-001 → `complemento:CAF-001`; FIL-001 → `complemento:CAF-002` (según el agente de ShopifyC) |
| Tema (3.2) | El nombre del tema **no lo comprobó el asistente**; leerlo en el panel (Tienda online → Temas) |
| Nombre de la tienda | El borrador visto en una captura muestra "Almacén Recurrente"; el nombre de la tienda en el panel sigue pendiente de cambio |
| Capturas (3.4) | `ShopifyC/capturas/` (5 de la capa de sugerencias, 23-nov); faltan catálogo, ficha de producto, checkout y el borrador de pedido |

## 7. Qué hacer primero

1. Aplicar la tabla de la sección 2 al texto (son correcciones de datos, no de redacción).
2. Verificar las referencias (sección 3).
3. Escribir las subsecciones 5.x.4 a 5.x.7 y 5.4 con el material real.
4. Dejar para el final los datos que cambian (conteo de pruebas, tiempos, líneas) y las capturas.
5. Reescribir con palabras del equipo los resúmenes de prompts, y que cada integrante pueda explicar lo que firma.
