# Guía para elaborar y revisar el próximo informe

## Instrucciones para el próximo chat

Lee este documento al comenzar. El estudiante quiere elaborar y entregar un informe que aspire a **100/100**, cumpliendo realmente la nueva consigna y su rúbrica. La nota máxima es una meta, no un resultado garantizado: evalúa con honestidad y no inventes datos, evidencias ni cumplimiento.

Solicita o localiza la **nueva consigna, su rúbrica, el informe, el código y las evidencias**. Revisa los archivos y las instrucciones disponibles antes de preguntar por información que ya pueda estar en el proyecto. Si aún no existe alguno de esos materiales, avanza con lo disponible y señala qué falta para evaluarlo.

Los requisitos de cada práctica cambian. Utiliza los antecedentes de este documento para aprender de los errores anteriores, **no para imponer a la nueva práctica requisitos que no contenga**. Distingue qué pide expresamente la consigna, qué recomienda la rúbrica para la máxima nota y qué mejoras técnicas propones tú.

Trabaja con el estudiante hasta preparar una entrega concreta y revisable. Cuando una medición, fotografía, prueba física, acceso a una plataforma o decisión dependa del equipo, indícalo y proporciona pasos claros para obtener el dato. Mantén visible qué está pendiente y actualiza los documentos con los resultados reales que el estudiante proporcione.

## Antecedentes de la práctica anterior

La práctica anterior obtuvo **7/16 = 43,75/100 en el componente del informe**, distribuido por el docente así:

| Criterio | Puntaje |
|---|---:|
| Requerimientos, análisis y diseño | 2/4 |
| Desarrollo e implementación (código y documentación) | 2/4 |
| Pruebas y validaciones | 2/4 |
| Resultados, conclusiones y recomendaciones | 1/4 |

El docente señaló que existían dos informes contradictorios y un README desactualizado; faltaban mediciones y evidencias para varias afirmaciones; el código no cumplía por completo la vinculación multidispositivo; el informe contenía frases de bitácora y referencias pendientes; y no se documentó una prueba posterior al cambio de pines. Las conclusiones eran demasiado generales y no estaban suficientemente respaldadas por resultados cuantificables. También observó anexos incompletos y ausencia de fotos del montaje.

El informe anterior fue evaluado con su propia rúbrica y su versión de entrega. No asumas que el nuevo trabajo tiene las mismas secciones, puntuación o requisitos técnicos.

## Método de trabajo

### 1. Identificar exactamente qué se evaluará

- Leer la consigna y la rúbrica completas, incluidas restricciones, entregables, formato, fecha, pesos y condiciones de acceso.
- Identificar qué se evalúa en el informe y qué corresponde por separado a la demostración o defensa.
- Comprobar el estado real del proyecto y, para una revisión de entrega, identificar la rama y el commit o versión exacta que se entregará. No confundir cambios locales posteriores con el contenido entregado.
- Elegir un **único informe principal**, enlazarlo desde el README y verificar que los demás documentos no lo contradigan. Si hay borradores antiguos, identificarlos claramente y evitar que parezcan entregables finales.

### 2. Crear una matriz de trazabilidad

Construir y mantener una matriz adaptada a la nueva práctica:

| ID y requisito de la consigna | Diseño o implementación | Prueba y criterio de aceptación | Resultado real | Evidencia | Estado |
|---|---|---|---|---|---|
| Identificador y descripción concreta | Enlaces al diseño y al código que corresponda | Procedimiento y valor esperado | Dato observado, sin inventar | Enlace verificable | Cumplido, parcial, pendiente o fallido |

La cadena completa es **requisito → diseño e implementación → prueba → resultado → conclusión**. Identifica expresamente los eslabones que falten. No marques un requisito como cumplido solo porque exista código o porque una parte del flujo haya funcionado.

### 3. Diseñar con precisión

- Explicar el caso de uso y justificar las decisiones, componentes y herramientas exigidas por la nueva práctica.
- Redactar requisitos funcionales verificables y requisitos no funcionales con **valores y unidades medibles**, método de medición y justificación cuando corresponda.
- Incluir todos los diagramas solicitados y comprobar que sean del tipo requerido: un diagrama de flujo no sustituye automáticamente a uno de clases.
- Comparar diagramas, conexiones, nombres, versiones y configuraciones con el código y el montaje reales. Si cambia alguno, actualizar la documentación y volver a realizar las pruebas afectadas.
- Justificar parámetros y decisiones técnicas con relación al caso de uso y, cuando se solicite, consumo, costos o restricciones.

### 4. Documentar la implementación real

- Describir la estructura del proyecto, responsabilidades de módulos y clases, y flujos principales. Enlazar directamente al código pertinente.
- Explicar fragmentos o decisiones relevantes; no copiar el proyecto completo dentro del informe.
- Contrastar cada afirmación con el código entregado: distinguir lo implementado, lo probado, lo parcial y lo propuesto a futuro.
- Evitar asegurar una capacidad general cuando solo funciona con un dato, usuario o dispositivo fijo. Probar casos distintos si la consigna los exige.
- Documentar configuraciones y permisos requeridos cuando sean aplicables, distinguiendo los efectivamente asignados de los mínimos propuestos. Mantener fuera del repositorio secretos y datos que no deban publicarse.
- Revisar legibilidad, modularidad, duplicación y restos de plantillas; modificar el código dentro del alcance autorizado y volver a probar los cambios.

### 5. Preparar y ejecutar pruebas reproducibles

Por cada prueba, registrar:

1. ID y requisito que verifica.
2. Condiciones iniciales, herramientas y datos utilizados.
3. Procedimiento y criterio de aceptación declarado antes de evaluar.
4. Resultado observado, fecha o identificación de la ejecución cuando sea útil.
5. Estado: aprobada, fallida, parcial o no ejecutada, con una explicación adecuada.
6. Evidencia accesible mediante un enlace claro y, si corresponde, análisis del error.

Las capturas, logs, fotos, videos o registros deben respaldar específicamente lo que se afirma. Una captura de una pantalla o de un estado lógico no demuestra por sí sola el movimiento físico, el tiempo de respuesta o el flujo completo. Distinguir los valores configurados de los valores medidos.

Si la nueva consigna requiere métricas, acordar objetivos justificados y realizar suficientes ensayos para que sean interpretables. Registrar los datos individuales, condiciones de prueba, unidades, resultado agregado y errores; no inventar una precisión que el método no puede proporcionar. Para estabilidad, conservar un registro del periodo solicitado. Para latencia, especificar exactamente el inicio y el fin medidos. Para exactitud, definir la referencia, rango y criterio apropiados para el sensor.

Mantener las evidencias dentro del repositorio cuando la consigna lo exija o sea viable, respetando límites de tamaño y privacidad. Si se usa un enlace externo autorizado, verificar acceso y permanencia; no dar por hecho que el evaluador podrá abrirlo.

### 6. Presentar resultados y conclusiones fundamentados

- Separar **procedimiento**, **datos obtenidos**, **análisis** y **conclusiones**.
- Presentar resultados cuantificados cuando la práctica lo requiera: número de ensayos, valores individuales o resumen, unidades, errores y comparación con el criterio de aceptación.
- Explicar qué se logró, qué falló, el alcance de los resultados y las limitaciones. No convertir parámetros configurados en mediciones ni afirmar un resultado que las evidencias no demuestran.
- Formular cada conclusión técnica a partir de uno o más resultados identificables. Evitar conclusiones genéricas que no agreguen información sobre el proyecto.
- Proponer recomendaciones técnicas justificadas por las limitaciones o resultados. Mantener las tareas que faltan antes de entregar en una lista de pendientes, en lugar de presentarlas como recomendaciones finales.

### 7. Editar y preparar la entrega

- Eliminar contradicciones entre informe, README, matriz, código y anexos. Revisar nombres de archivos, rutas, enlaces e imágenes desde la ubicación del informe.
- Quitar frases de conversación o de trabajo interno como «el usuario confirmó», «según el asistente», «antes de entregar hay que…» y marcadores como «por incorporar» cuando ya no correspondan. Sustituirlas por procedimientos, resultados y evidencias reales; si faltan, identificarlos honestamente como pendientes.
- Completar los anexos y revisar que fotos, diagramas y evidencias existan y sean accesibles. No asegurar que un video o captura demuestra algo sin haberlo revisado.
- Usar nombres de archivos claros y mensajes de commit descriptivos. Si la consigna exige contribuciones individuales, conservarlas conforme a sus reglas; no atribuir trabajo sin evidencia.
- Después del último cambio de código, configuración o cableado, repetir las pruebas afectadas y documentarlas. Revisar el contenido de la versión final, no solo la carpeta de trabajo.
- Confirmar que el repositorio o enlace de entrega sea accesible y que se cumpla el procedimiento indicado por la consigna.

## Revisión final por rúbrica

Antes de entregar, elaborar una evaluación que incluya para **cada criterio de la nueva rúbrica**:

| Criterio y nivel máximo | Evidencia concreta en el proyecto | Brechas o contradicciones | Acción necesaria | Puntaje estimado y justificación |
|---|---|---|---|
| Según la nueva rúbrica | Enlaces directos y resultados | Indicar también lo no verificable | Qué se debe hacer y quién debe aportar el dato | Estimación honesta, no nota garantizada |

Comprobar la fórmula de calificación y distinguir la nota del informe de la nota global. No cambiar la estimación para satisfacer al estudiante: justificarla con la descripción de cada nivel y reconocer la incertidumbre cuando la rúbrica admita interpretación. Informar claramente si aún no hay evidencia suficiente para evaluar.

## Mensaje sugerido para iniciar el próximo chat

> Lee `GUIA_PROXIMO_INFORME.md` y úsala para ayudarme con la nueva práctica. Primero revisa la consigna y la rúbrica, luego el código, el informe y las evidencias disponibles. Nuestra meta es aspirar al 100, pero necesitamos una evaluación honesta, resultados reales y una lista concreta de lo que falta.
