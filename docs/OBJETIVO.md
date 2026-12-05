# Objetivo del proyecto

Taller universitario de Lenguajes de Programación: un carrito de compras sugerido que se arma solo cuando algo lo dispara
(una reposición vencida o un evento como Navidad), escrito tres veces en Python, una por paradigma (imperativo, orientado a
objetos y funcional), para comparar cómo cada paradigma modela el mismo comportamiento. Una capa de integración lo conecta con
una tienda Shopify de desarrollo. El detalle está en el [README](../README.md).

## Lo que no se negocia

Cualquier cambio tiene que respetar estas seis condiciones. Si una mejora rompe alguna, no se hace.

1. **Tres paradigmas separados y comparables.** `src/imperativo`, `src/oo` y `src/funcional` se escriben por separado, cada
   una con las reglas de su paradigma. Su código nunca se unifica ni se comparte entre ellas: la duplicación entre versiones es
   intencional, porque es el objeto del análisis comparativo.
2. **Mismo resultado en las tres.** Para el mismo `Contexto`, las tres versiones devuelven el mismo `ResultadoCarrito` (y el
   mismo `ResultadoAjuste` en la modalidad interactiva). Lo comprueban las pruebas de equivalencia (`tests/test_equivalencia.py`,
   `tests/test_aleatorio_equivalencia.py`, `tests/test_interactivo_equivalencia.py`).
3. **Un contrato común.** `src/comun/modelos.py` define las entradas y salidas de las tres versiones. Lo que es propio de un
   paradigma vive dentro de su módulo, nunca ahí.
4. **Las pruebas y la medición no cambian de significado.** Los resultados esperados (`docs/especificacion_disparador.md`,
   `docs/especificacion_interactiva_v2.md`) y lo que mide `medir_rendimiento.py` se mantienen; un cambio no puede hacer pasar
   una prueba cambiando lo que comprueba.
5. **Nada de credenciales ni datos personales en el repositorio.** Las credenciales van en `.env`. El `.gitignore` es una lista
   blanca: solo se versionan el código y la documentación técnica.
6. **Solo `crear_borrador` escribe en la tienda, y solo con `--crear`.** Todo lo demás lee. Sin `--crear`, `integrar.py` e
   `interactivo.py` no escriben nada.
