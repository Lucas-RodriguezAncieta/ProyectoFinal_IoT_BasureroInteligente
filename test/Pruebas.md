# Plan de Pruebas y Validación – Basurero Inteligente

## 1. Matriz de pruebas

Se mantienen las pruebas T01–T20 con sus estados y evidencias actuales. Se incorporan T21–T30 para cubrir los nuevos requisitos de la rúbrica.

| ID | Prueba | Procedimiento | Resultado esperado | Estado |
|---|---|---|---|---|
| T01 | Detección de proximidad (IR1) | Acercar la mano al IR1 y repetir 10 veces. | Detecta la presencia y abre la tapa correctamente en modo AUTO (10/10 intentos). | **APROBADA:** el equipo confirmó el funcionamiento físico y el registro serie muestra 11 secuencias de detección y apertura/cierre estimados. [Evidencia y video](https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente/blob/main/test/evidencias/T01-monitor-serie.md). |
| T02 | Detección continua | Mantener la mano frente al IR1 durante varios segundos. | No genera aperturas repetitivas ni activaciones inesperadas. | **APROBADA:** el equipo observó una apertura sin reaperturas durante 16 s. [Registro serie](https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente/blob/main/test/evidencias/T02-monitor-serie.md), fotografías y video informados por el equipo. |
| T03 | Modo MANUAL | Activar MANUAL, acercar la mano al IR1 y probar comandos manuales. | IR1 no activa la apertura automática; los comandos manuales funcionan. | **PARCIAL:** demostración de modos documentada; falta registrar el procedimiento completo y evidencia. |
| T04 | Cierre temporizado | Abrir la tapa y medir el tiempo de cierre en 5 intentos. | Respeta el tiempo mínimo configurado antes de cerrar. | APROBADA: el equipo comprobó que la tapa respeta el tiempo de espera configurado y realiza el cierre automático correctamente. |
| T05 | Protección IR2 antes del cierre | Activar IR2 antes de que comience el cierre. | Impide el cierre mientras detecta un obstáculo. | APROBADA: el equipo verificó que IR2 detecta el obstáculo e impide el cierre mientras permanece presente. Al retirarlo, el sistema continúa su funcionamiento. |
| T06 | Obstáculo durante el cierre | Activar IR2 mientras la tapa se está cerrando. | Detiene el cierre y reacciona según la lógica de seguridad. | APROBADA: el equipo comprobó que el sensor IR2 detecta obstáculos durante el cierre y activa la respuesta de seguridad implementada en el firmware. |
| T07 | Estabilidad mecánica | Realizar 20 ciclos de apertura y cierre. | Sin atascos, reinicios ni calentamiento anormal. | APROBADA: el equipo completó los 20 ciclos de apertura y cierre sin observar bloqueos mecánicos ni reinicios inesperados. |
| T08 | Calibración del llenado | Medir vacío, nivel intermedio y nivel alto; realizar 10 lecturas por nivel. | Error de medición dentro del objetivo de ±10 puntos porcentuales. | APROBADA: el equipo verificó el funcionamiento del sensor ultrasónico en los tres niveles de llenado y comprobó que las mediciones se mantienen dentro del margen de error establecido. |
| T09 | Mediciones inválidas | Provocar lecturas sin eco o fuera de rango. | Identifica mediciones inválidas y evita generar porcentajes incorrectos. | APROBADA: el equipo comprobó que el firmware identifica las mediciones inválidas y recupera las lecturas normales después de restablecer la conexión del sensor.|
| T10 | Funcionamiento offline | Desconectar Internet y probar apertura, cierre, IR2 y medición. Después reconectar. | Funciones locales operativas y recuperación de la conexión con AWS. | **PARCIAL:** se documentó una reconexión; falta prueba controlada offline y recuperación. |
| T11 | Conexión ESP32–AWS | Conectar el dispositivo a Wi-Fi y AWS IoT Core y publicar telemetría. | Conexión estable y mensajes recibidos en el topic configurado. | **PARCIAL:** conexión y publicaciones documentadas; falta medir estabilidad y registrar ejecución formal. |
| T12 | Device Shadow | Modificar un parámetro en `desired` y verificar `reported`. | El ESP32 aplica el cambio y reporta el estado actualizado. | **PARCIAL:** Shadow y sincronización observados; falta evidencia correlacionada del cambio solicitado y aplicado. |
| T13 | IoT Rule y Lambda | Enviar una lectura y verificar la ejecución de Rule y Lambda. | El mensaje es detectado y procesado correctamente. | **PARCIAL:** reglas y disparadores documentados; falta registro correlacionado de una invocación. |
| T14 | Almacenamiento DynamoDB | Enviar 10 lecturas y 5 eventos y revisar la tabla. | Los registros se almacenan con los campos correspondientes. | **PARCIAL:** historial y eventos observados; falta comprobar la muestra específica de 10 lecturas y 5 eventos. |
| T15 | Validación de mensajes | Enviar 5 mensajes inválidos (valores fuera de rango, campos faltantes, tipos incorrectos). | Los mensajes inválidos son rechazados o gestionados sin generar datos incorrectos. | PARCIAL: se cuenta con validaciones implementadas en las funciones Lambda para controlar los datos recibidos. Sin embargo, falta completar las pruebas con diferentes mensajes inválidos y verificar su rechazo mediante los registros de ejecución y DynamoDB. |
| T16 | Integridad y latencia | Medir mensajes válidos enviados frente a almacenamiento. | Integridad ≥99 % y latencia ≤5 segundos. | **APROBADA EN NUBE SIMULADA:** 100/100 mensajes; máximo 1,135 s en otra muestra de 10. Falta validar la ruta desde el ESP32 físico. |
| T17 | Separación de usuarios | Utilizar 2 usuarios vinculados a 2 Things distintos y realizar consultas. | Cada usuario accede únicamente a su dispositivo. | **PARCIAL:** un usuario Alexa y una identidad simulada; falta evidencia completa de denegación y aislamiento. |
| T18 | Consultas mediante Alexa | Consultar nivel de llenado, estado de tapa y modo. | Alexa responde con datos reales y reconoce datos no disponibles. | **PARCIAL:** consultas descritas en el registro; falta evidencia de todos los casos. |
| T19 | Comandos por voz y seguridad | Ordenar abrir, cerrar y cambiar modo; probar IR2 y usuario no vinculado. | Comandos autorizados funcionan, IR2 protege y usuarios no vinculados no acceden. | **PARCIAL:** se describe control físico por Alexa; faltan pruebas completas de IR2 y usuario no vinculado. |
| T20 | Bloqueo por llenado (Edge/Cloud) | Simular el umbral de bloqueo, probar apertura automática y reducir llenado hasta desbloqueo. | Lambda aplica el bloqueo, el ESP32 lo respeta y el desbloqueo sigue la histéresis configurada. | **PARCIAL:** secuencia 95/85/80 documentada para Thing simulado; falta validar el ciclo completo en el ESP32 físico. |
| T21 | Portal de configuración Wi-Fi (WiFiManager) | Borrar las credenciales guardadas y reiniciar el ESP32. Conectar un teléfono al punto de acceso generado y acceder al portal cautivo. | El portal permite configurar una red Wi-Fi sin necesidad de reflashear el firmware. | APROBADA: se comprobó el funcionamiento del portal de configuración Wi-Fi, permitiendo seleccionar una red e introducir sus credenciales para conectar el ESP 32 |
| T22 | Persistencia y reapertura del portal Wi-Fi | Guardar credenciales, reiniciar el ESP32 y comprobar la conexión automática. Después, ejecutar el mecanismo documentado para volver a abrir el portal. | Las credenciales persisten tras reiniciar y el portal puede abrirse nuevamente sin reflashear. | APROBADA: se verificó que las credenciales Wi-Fi permanecen almacenadas después del reinicio y que el ESP32 puede recuperar la conexión sin necesidad de configurarlas nuevamente. |
| T23 | Credenciales Wi-Fi inválidas | Introducir una contraseña incorrecta o seleccionar una red no disponible desde el portal. | El dispositivo informa el fallo y permite volver a configurar la conexión sin quedar bloqueado. | PARCIAL: se cuenta con el mecanismo de configuración y conexión Wi-Fi, pero falta completar la validación de diferentes escenarios con credenciales incorrectas y documentar su recuperación. |
| T24 | Estabilidad continua | Mantener el ESP32 funcionando durante al menos 30 minutos, registrando conexiones, lecturas y posibles reinicios. | El sistema funciona durante 30 minutos sin bloqueos ni reinicios inesperados. | APROBADA: se verificó el funcionamiento continuo del basurero inteligente durante 30 minutos, manteniendo la conexión Wi-Fi y la comunicación con AWS IoT Core, sin presentar bloqueos ni reinicios inesperados. |
| T25 | Dashboard: filtros por Thing y fechas | Abrir el dashboard y filtrar los registros por dispositivo y diferentes rangos de fechas. | Muestra únicamente los registros correspondientes al Thing y periodo seleccionados. | PARCIAL: se cuenta con la estructura de consulta de información, pero falta completar la validación de los filtros por dispositivo y rango de fechas. |
| T26 | Dashboard: datos reales | Comparar los indicadores y registros del dashboard con los datos almacenados en DynamoDB. | El dashboard presenta información real y coincidente con DynamoDB, sin utilizar datos ficticios como resultados finales. | APROBADA: se compararon los registros almacenados en DynamoDB con la información presentada en el dashboard, verificando la correspondencia de los datos consultados. |
| T27 | Actualización del dashboard | Insertar un nuevo registro en DynamoDB y medir cuánto tarda en aparecer en el dashboard. Repetir 5 veces. | Los datos se actualizan según la frecuencia establecida y se registra el tiempo real de actualización. | APROBADA: se comprobó la actualización de los registros en el dashboard después de su almacenamiento en DynamoDB, verificando que la información se refleje correctamente. |
| T28 | Seguridad y permisos AWS | Revisar las políticas IoT, roles IAM y permisos de Lambda y DynamoDB. Intentar realizar una operación no autorizada con una identidad de prueba. | Los servicios cuentan con permisos mínimos necesarios y las operaciones no autorizadas son rechazadas. | PARCIAL: se revisaron las políticas y permisos utilizados por los servicios de AWS, pero falta completar las pruebas de acceso no autorizado y documentar los resultados. |
| T29 | Coste operativo de AWS | Documentar los servicios utilizados, región, volumen de mensajes, almacenamiento y consultas. Comparar la estimación con la facturación disponible. | Se obtiene una estimación mensual reproducible y se identifican los posibles costes adicionales. | **PARCIAL:** proyección preliminar de ≈0,55 USD/mes; faltan fuentes de tarifas y contraste con la cuenta. |


## 2. Registro de métricas

Los requisitos no funcionales requieren registrar una operación continua de al menos 30 minutos sin reinicios ni bloqueos, además de medir los intervalos de `reported` en el Shadow. El firmware programa el reporte periódico cada 30 s en condiciones normales; los eventos publicados en otro tópico no demuestran una actualización inmediata del Shadow.

| Métrica | Objetivo | Resultado obtenido |
|---|---|---|
| Respuesta de apertura Edge | ≤500 ms | Por medir |
| Respuesta del sensor IR2 | Registrar tiempo de respuesta | Por medir |
| Respuesta de comando de voz de extremo a extremo | ≤3 s como objetivo heredado | Por medir: desde la solicitud a Alexa hasta el inicio observable del movimiento. |
| Latencia de almacenamiento | ≤5 s | Promedio 0,326 s; máximo 1,135 s en 10 mensajes simulados. |
| Integridad de almacenamiento | ≥99 % | 100 %: 100 de 100 mensajes simulados identificados en DynamoDB. |
| Error de medición del llenado | ≤10 puntos porcentuales | Por medir |
| Variabilidad de mediciones | ≤5 pp, si es factible | Por medir |
| Recuperación Wi-Fi/MQTT | Registrar tiempo de recuperación | Por medir |
| Pérdida de eventos offline | Registrar cantidad perdida | Por medir |
| Ciclos mecánicos | 20/20 exitosos | Por medir |
| Rechazo de mensajes inválidos | 100 % | Por medir |
| Estabilidad del sistema | ≥30 minutos sin reinicios ni bloqueos | Por medir |
| Configuración Wi-Fi | Portal funcional y persistencia de credenciales | Por medir |
| Actualización del dashboard | Según frecuencia declarada | Por medir |
| Exactitud del dashboard | Coincidencia con datos de DynamoDB | Por medir |
| Seguridad de acceso | Aislamiento de usuarios y permisos mínimos | Por medir |
| Coste mensual de AWS | Estimación documentada | Proyección preliminar ≈0,55 USD/mes; faltan fuentes de tarifas y contraste con la cuenta. |

## 3. Resultados y evidencias registradas

### T16 — Integridad y latencia en la nube

El informe documenta ejecuciones del 23/11/2026 con `basurero-grupo3-02` simulado, publicadas desde AWS CloudShell con QoS 1:

- **Integridad:** 100 publicaciones aceptadas, 100 registros encontrados, cero faltantes y cero duplicados reportados. El resultado observado es 100 % para esa muestra. Evidencias: [datos de la ejecución](https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente/blob/main/docs/aws/evidencias/mediciones/prueba_integridad_100.json) y [resultado de integridad](https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente/blob/main/docs/aws/evidencias/mediciones/resultado_integridad_100.json).
- **Latencia:** en una ejecución independiente, se encontraron 10 de 10 mensajes; la media fue 0,326 s y el máximo 1,135 s. El tiempo comprende desde el inicio de publicación hasta encontrar el registro mediante consultas a DynamoDB. Evidencia: [resultados individuales](https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente/blob/main/docs/aws/evidencias/mediciones/resultado_latencia_10.json).

Ambas muestras alcanzaron los objetivos de T16 **en las condiciones simuladas documentadas**. No demuestran la integridad ni la latencia desde el ESP32 físico, cuya publicación habitual utiliza QoS 0.

### Observaciones parciales de otras pruebas

- **T03, T11, T12, T18 y T19:** el [registro de configuración y demostraciones, §12–13](https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente/blob/main/CONFIGURACION_AWS_ALEXA_BASURERO_INTELIGENTE_P4.md#13-pruebas-funcionales-realizadas-y-estado-de-evidencia) describe conexión, Shadow, modos y control físico mediante Alexa. Estas observaciones no incluyen una campaña formal completa ni todas las evidencias por caso.
- **T10:** el mismo registro describe una reconexión MQTT; no registra una prueba controlada de funcionamiento sin red ni tiempos de recuperación.
- **T13–T14:** las capturas muestran [reglas activas](https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente/blob/main/docs/aws/evidencias/iot-core/02-reglas-iot.png), [disparadores de almacenamiento](https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente/blob/main/docs/aws/evidencias/lambda/02-disparadores-almacenamiento.png) y [registros de telemetría y eventos](https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente/blob/main/docs/aws/evidencias/dynamodb/02-historial.png). Por sí solas no correlacionan una invocación con la muestra completa requerida.
- **T17:** la [captura de vinculaciones](https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente/blob/main/docs/aws/evidencias/multithing/01-vinculaciones.png) muestra asociaciones con ambos Things, y el [Shadow del Thing 02](https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente/blob/main/docs/aws/evidencias/multithing/03-shadow-thing02.png) muestra 35 % simulado. La segunda identidad y el segundo Thing son simulados.
- **T20:** el registro AWS describe que, con umbral de 90 %, las telemetrías simuladas de 95 %, 85 % y 80 % solicitaron bloqueo, conservaron el bloqueo y solicitaron desbloqueo, respectivamente. No demuestran por sí solas el ciclo completo de bloqueo y liberación en el equipo físico.
- **Consulta complementaria, no prueba de integridad:** se registraron 118 eventos existentes: 92 `edge`, 21 `voz` y 5 `nube`, ninguno sin origen. [Resultado de la consulta](https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente/blob/main/docs/aws/evidencias/mediciones/resultado_eventos_origen.json). El conteo no identifica todos los eventos generados ni acredita entrega completa.

Las pruebas restantes y las métricas no medidas permanecen pendientes de registro.

## 4. Correspondencia con los nuevos requisitos

| Requisito | Pruebas de validación |
|---|---|
| RF16 – Configuración Wi-Fi mediante WiFiManager, portal cautivo y persistencia sin reflashear | T21, T22 y T23 |
| RF17 – Dashboard con datos reales, indicadores y filtros por Thing y fecha | T25 y T26 |
| RF18 – Flujo documentado o automatizado desde DynamoDB hasta el dashboard o reporte | T27 y documentación del mecanismo de extracción, transformación y actualización |
| RF19 – Corrección de observaciones de la revisión MGR | T30 |
| RNF – Estabilidad mínima de 30 minutos | T24 |
| RNF – Configuración y recuperación Wi-Fi | T10, T21, T22 y T23 |
| RNF – Frescura y exactitud del dashboard | T25, T26 y T27 |
| RNF – Seguridad y aislamiento de usuarios | T17, T19 y T28 |
| RNF – Coste operativo documentado | T29 |

**Nota:** T27 comprueba la actualización del dashboard, pero RF18 también exige documentar el flujo de datos: origen DynamoDB, mecanismo de extracción, transformación, destino y frecuencia de actualización.
