# Registro de prompts

Esta carpeta es la evidencia de la metodología con IA generativa que exige el
enunciado. Se llena **mientras se programa**, no después: se piden aciertos,
fallas y reformulaciones concretas, y eso no se puede reconstruir de memoria en
noviembre sin que se note en la defensa.

## Qué pide exactamente el enunciado

Por **cada uno de los tres paradigmas**, nueve prompts en el orden en que se
formularon:

| Tramo | Prompts | Qué son |
|---|---|---|
| Iniciales | 01 – 03 | Los que diseñan el componente a través de preguntas sucesivas. |
| Completado | 04 – 06 | Los que terminan el código: casos faltantes, integración, bordes. |
| Finales | 07 – 09 | Los últimos, con los que se generó la versión definitiva. |

Son 27 entradas en total. Además, cada entrada debe mostrar **qué resolvió bien
la IA y en qué falló**, con el resultado obtenido, y **por qué se reformuló** el
prompt hasta llegar al resultado final.

## Cómo registrar

1. Antes de enviar el prompt, péguenlo literal en el archivo del paradigma que
   corresponda. Literal: sin limpiarlo ni mejorarlo después.
2. Cuando llegue la respuesta, completen los campos de acierto y falla. La falla
   se documenta con la salida real: el traceback, el resultado incorrecto o la
   línea que estaba mal.
3. Si el prompt se reformula, eso es una entrada nueva, no una corrección de la
   anterior. La reformulación es justamente lo que se evalúa.
4. Anoten el archivo y el commit donde quedó el código de esa entrada, para que
   el ciclo completo sea trazable.

## Convención de identificadores

    P-IMP-01 … P-IMP-09     versión imperativa
    P-OO-01  … P-OO-09      versión orientada a objetos
    P-FUN-01 … P-FUN-09     versión funcional

## Qué hacer si usaron un agente que guarda la conversación

Los agentes de codificación conservan el historial de la sesión, así que se puede
recuperar un prompt olvidado. Pero solo recuperan el texto: el acierto, la falla
y el motivo de la reformulación siguen siendo trabajo de ustedes, y son la parte
que puntúa. Registrar en el momento cuesta dos minutos; reconstruir cuesta una
tarde y queda peor.

## Archivos

- `imperativo.md`
- `oo.md`
- `funcional.md`

Cada uno trae las nueve entradas ya numeradas, listas para llenar.
