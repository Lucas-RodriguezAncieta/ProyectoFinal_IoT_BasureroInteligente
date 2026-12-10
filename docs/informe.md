# PROYECTO FINAL
# Basurero inteligente conectado a AWS IoT Core y Alexa

**Asignatura:** SIS-234 — Internet de las Cosas  
**Grupo:** 3  
**Integrantes:** Lucas Rodríguez, Josué Camacho y Pablo Raya  
**Caso de uso:** Basurero inteligente con control local, monitoreo remoto y asistencia por voz  
**Thing físico documentado:** `basurero-grupo3-01`  
**Thing adicional de pruebas:** `basurero-grupo3-02` (simulado; no representa un segundo prototipo físico)  
**Fecha de actualización del informe:** 9 de diciembre de 2026  
**Repositorio:** https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente  
**Versión del informe:** actualización documental del estado inspeccionado en diciembre de 2026  

---

## Resumen

El proyecto desarrolla un basurero inteligente que automatiza la apertura y el cierre de la tapa, detecta obstáculos en la zona supervisada, estima el nivel de llenado y permite consultar o solicitar acciones mediante Alexa. El prototipo utiliza un ESP32 DOIT DevKit V1, dos sensores infrarrojos, un sensor ultrasónico HC-SR04, un servomotor SG90 y dos indicadores LED controlados por el firmware.

El firmware ejecuta en el Edge las funciones que requieren respuesta inmediata, mientras que AWS IoT Core recibe la telemetría y los eventos mediante MQTT/TLS. Device Shadow sincroniza los estados deseados y reportados. Tres reglas de AWS IoT gestionan los flujos de telemetría, eventos y capacidad; las funciones Lambda procesan los mensajes, almacenan información en DynamoDB y aplican la lógica de capacidad. La skill de Alexa utiliza una función Lambda para resolver el Thing asociado al usuario y consultar o modificar su Shadow.

La Práctica 4 documentó un Thing físico (`basurero-grupo3-01`) y un Thing simulado (`basurero-grupo3-02`). En este último se verificó una muestra de 100 mensajes almacenados y una prueba complementaria de latencia de 10 mensajes. Esos resultados demuestran el comportamiento observado en la ruta de nube simulada, pero no equivalen a una validación extremo a extremo desde el ESP32 físico.

El firmware implementa control local, comunicación Edge–Cloud y un portal cautivo WiFiManager para RF16. El equipo reporta siete pruebas físicas funcionales satisfactorias del portal y la recuperación de servicios; la estabilidad prolongada y las latencias de extremo a extremo aún no están medidas. El repositorio incluye un dashboard Streamlit que consulta DynamoDB mediante Boto3. Las capturas disponibles muestran una ejecución y registros, pero no prueban por sí solas su procedencia física ni la integridad completa. La frescura del dashboard, la conciliación del código desplegado en AWS y la atención trazable de las observaciones de la Práctica 4 permanecen pendientes.

**Palabras clave:** IoT, ESP32, AWS IoT Core, MQTT, Device Shadow, Alexa, Lambda, DynamoDB, WiFiManager, reportes.

---

# 1. Caso de Uso y Requerimientos

## 1.1 Caso de uso

### 1.1.1 Problema

Los basureros convencionales requieren que la persona levante manualmente la tapa y no permiten conocer de manera remota el nivel de llenado. Esto puede generar contacto innecesario con la tapa y dificulta saber cuándo el recipiente necesita ser vaciado.

### 1.1.2 Solución propuesta

El basurero inteligente detecta la proximidad de una persona mediante un sensor IR y abre la tapa mediante un servomotor. Un segundo sensor IR supervisa una zona de posibles obstáculos durante el cierre. Un sensor HC-SR04 mide la distancia entre la parte superior del recipiente y los residuos para estimar el porcentaje de llenado.

El ESP32 realiza el control local y publica telemetría y eventos en AWS IoT Core. Device Shadow mantiene separados el estado solicitado (`desired`) y el último estado informado por el dispositivo (`reported`). Alexa permite consultar el último estado reportado y enviar comandos o modificar parámetros mediante la función Lambda de la skill. Las reglas IoT y funciones Lambda procesan los mensajes y guardan el historial en DynamoDB. Los reportes del Proyecto Final deben transformar esos datos almacenados en indicadores que ayuden a decidir cuándo vaciar el recipiente y cómo se utiliza el sistema.

### 1.1.3 Justificación del cambio de proyecto

La propuesta inicial consistía en una puerta inteligente para mascotas. Durante el análisis se identificó que era necesario distinguir a la mascota autorizada de otros animales. Se evaluó el uso de RFID convencional, cuyo alcance aproximado de 3 cm exigía que la mascota acercara el collar a una posición específica. También se consideró RFID UHF, pero sus componentes superaban el presupuesto previsto y aumentaban la complejidad.

Por estas limitaciones técnicas y económicas, el equipo cambió la propuesta por un basurero inteligente. El nuevo caso de uso mantiene los objetivos académicos de programación del objeto, utilización de sensores y actuadores, comunicación IoT y procesamiento en AWS. El proyecto vigente es exclusivamente el basurero inteligente; no se atribuyen al prototipo actual resultados del diseño anterior.

### 1.1.4 Alcance y limitaciones

- El porcentaje de llenado es una **estimación** derivada de la distancia ultrasónica y depende de la calibración real del recipiente.
- El estado de la tapa es **estimado** por la lógica del servo; el SG90 no incorpora realimentación de posición.
- IR2 supervisa una zona limitada y no constituye un sistema certificado de protección contra atrapamientos.
- El control local de proximidad, temporización y obstáculo puede ejecutarse sin Internet. Alexa, la sincronización con Shadow, las reglas cloud y el almacenamiento remoto requieren conectividad.
- `basurero-grupo3-02` se utilizó como Thing simulado para pruebas de nube. No debe describirse como un segundo basurero físico.
- La operación durante desconexiones puede perder eventos publicados con QoS 0 si la cola local se llena o el dispositivo se reinicia.

## 1.2 Componentes y justificación

| Componente | Cantidad | Función | Justificación |
|---|---:|---|---|
| ESP32 DOIT DevKit V1 | 1 | Control local, lectura de sensores, PWM y comunicación WiFi | Integra GPIO y conectividad para el objeto inteligente |
| Sensor IR1 de proximidad | 1 | Detectar aproximación para solicitar apertura | Permite abrir sin tocar la tapa |
| Sensor IR2 de obstáculos | 1 | Detectar un obstáculo en la zona supervisada durante el cierre | Permite detener/reabrir ante una detección |
| HC-SR04 | 1 | Medir distancia a los residuos | Permite estimar el porcentaje de llenado |
| Servo SG90 | 1 | Mover la tapa | Actuador mecánico de baja tensión |
| LED verde y LED rojo | 2 | Indicar disponibilidad o bloqueo de apertura | Salidas GPIO 32 y 33 implementadas; indicadores visibles en la maqueta |
| Botón BOOT de la placa | 1 | Solicitar la reapertura del portal mediante GPIO0 tras el arranque normal | El equipo reporta apertura manual satisfactoria; ver §4.4 |

El SG90 trabaja con alimentación de 5 V. La conexión de ECHO del HC-SR04 requiere divisor resistivo para reducir la señal de 5 V a un nivel adecuado para la entrada de 3,3 V del ESP32. Todos los actuadores deben respetar el límite de alimentación de la consigna (≤12 V DC).

## 1.3 Requerimientos funcionales y trazabilidad

Los RF1–RF9 corresponden a los requisitos heredados de la práctica anterior y se aplican al basurero inteligente. Los RF10–RF15 corresponden a la Práctica 4. Para el Proyecto Final, el requisito de mockup RF15 se sustituye por el dashboard RF17 y se incorporan RF16, RF18 y RF19.

| ID | Requerimiento | Aplicación en el basurero | Diseño / implementación | Prueba y estado |
|---|---|---|---|---|
| RF1 | Capturar datos del entorno mediante sensores. | IR1 detecta proximidad, IR2 detecta obstáculos y HC-SR04 mide distancia a los residuos. | `ProximitySensor`, `ObstacleSensor`, `UltrasonicSensor`. | T01, T05, T06, T08 y T09. T01 tiene evidencia física; las demás verificaciones permanecen pendientes. |
| RF2 | Reportar periódicamente los valores de sensores y el estado del actuador en `reported` del Shadow. | Se reportan estados de sensores, distancia, llenado estimado y estado estimado de tapa. | `ShadowManager` y publicación MQTT. | T11–T12: conexión y Shadow observados; falta correlacionar registros y medir intervalos completos. |
| RF3 | Recibir cambios de `desired`/`delta`, aplicarlos y confirmar el resultado en `reported`. | El ESP32 recibe comandos y parámetros, valida restricciones locales y actualiza el estado reportado. | `ShadowManager`, `SmartBin` y `setup()`, `loop()` y `networkTask()` de `src/main.cpp`. | T12 y T19: sincronización observada parcialmente; falta evidencia correlacionada de solicitud, aplicación y reporte. |
| RF4 | Responder en español consultas por voz sobre el valor del sensor leyendo `reported` del Thing vinculado. | Alexa consulta el último porcentaje de llenado reportado; no fuerza una nueva medición instantánea. | Skill Alexa y Lambda `basurero_alexa`. | T18: consultas descritas; faltan evidencias de todos los intents. |
| RF5 | Ejecutar comandos por voz sobre el actuador modificando `desired` del Thing vinculado. | Alexa solicita abrir/cerrar; el ESP32 comprueba disponibilidad del servo y bloqueo para abrir, y gestiona obstáculos durante el cierre. | Lambda `basurero_alexa`, Shadow y firmware. | T19: control físico descrito; faltan repeticiones y correlación completa. |
| RF6 | Responder consultas por voz sobre el estado del actuador. | Alexa lee `reported.lidState`, que es un estado estimado por el firmware. | Skill Alexa y Lambda `basurero_alexa`. | T18: evidencia parcial; no se debe presentar el estado como posición medida por realimentación. |
| RF7 | Permitir que un usuario vincule su objeto mediante identificador/código y conservar la asociación. | La asociación se guarda en DynamoDB por `userId` y `thingName`. | Lambda `basurero_alexa` y tabla `basurero_usuarios`. | T17: existe una asociación física y otra simulada; falta probar dos cuentas reales. |
| RF8 | Resolver el Thing asociado al usuario en cada solicitud y orientar al usuario si no tiene asociación. | El backend obtiene `userId` de la solicitud Alexa y resuelve su Thing antes de consultar o modificarlo. | Lambda `basurero_alexa`. | T17 y T19: falta completar la prueba con usuario no vinculado y demostrar aislamiento. |
| RF9 | Validar que el Thing exista antes de vincularlo y permitir cambiar/eliminar la asociación. | El backend debe validar el Thing y gestionar la asociación del usuario. | Lambda `basurero_alexa` y AWS IoT Core. | T17: evidencia parcial; faltan pruebas de Thing inexistente, cambio y desvinculación. |
| RF10 | Activar reglas AWS IoT a partir de mensajes publicados y ejecutar procesamiento. | Tres reglas separan telemetría, eventos y evaluación de capacidad. | AWS IoT Rules y Lambdas. | T13: reglas configuradas; falta una invocación correlacionada de extremo a extremo. |
| RF11 | Validar/enriquecer telemetría con Thing y marca temporal y almacenarla. | Lambda de almacenamiento procesa telemetría y la guarda en DynamoDB. | `basurero_regla_telemetria` y `basurero_almacenamiento`. | T14 y T16: existen datos históricos y pruebas simuladas; falta la muestra formal requerida y la validación física. |
| RF12 | Registrar eventos del actuador y su origen. | Los eventos se clasifican por origen `edge`, `voz` o `nube`. | Topic de eventos, `basurero_regla_eventos` y `basurero_almacenamiento`. | T14: historial observado; la consulta de 118 eventos no demuestra integridad de todos los eventos generados. |
| RF13 | Implementar la lógica automática y justificar su ubicación Edge/nube. | IR1, IR2 y tapa se controlan localmente; la histéresis de capacidad se calcula en nube y se aplica en Edge. | Firmware, `basurero_control_capacidad` y Shadow. | T01–T07 y T20. T20 solo se ha demostrado con Thing simulado. |
| RF14 | Reportar modo/parámetros y permitir consultarlos/modificarlos por voz mediante Shadow. | Alexa consulta y modifica parámetros; el ESP32 reporta los valores aplicados. | Device Shadow, Lambda Alexa y firmware. | T12, T18 y T19: evidencia parcial. |
| RF15 | Diseñar mockups de reportes sobre datos almacenados. | Requisito reemplazado en el Proyecto Final por RF17, que exige reportes funcionales con datos reales. | Se conserva como antecedente, no como criterio final independiente. | La evaluación final se realiza mediante T25–T27. |
| RF16 | Configurar Wi-Fi mediante portal cautivo WiFiManager, persistir credenciales y permitir reabrir el portal sin reflashear. | Configurar desde celular, recuperar la red y reabrir el portal con BOOT. | `BinNetworkManager` y `tzapu/WiFiManager@2.0.17`. | Implementado; el equipo reporta 7/7 pruebas funcionales satisfactorias (§4.4). Credenciales incorrectas T23 y métricas temporales permanecen pendientes. |
| RF17 | Implementar dashboard/reportes con datos reales de DynamoDB, indicadores útiles y filtros por Thing y fechas. | Mostrar llenado, tendencias, eventos y alertas con filtros por dispositivo y periodo. | Streamlit y consultas Boto3 a DynamoDB. | Capturas disponibles; T25 es parcial y T26 está pendiente de comparar dashboard, DynamoDB y prototipo. |
| RF18 | Documentar y automatizar el flujo de datos desde DynamoDB hasta reportes e indicar la frecuencia de actualización. | Extraer, transformar y actualizar los datos que consume el dashboard. | Proceso de exportación, SDK, API o mecanismo efectivamente implementado. | T27: pendiente de medir y documentar la actualización real. |
| RF19 | Atender cada observación de la revisión de la Práctica 4. | Registrar observación, acción o justificación y evidencia. | Tabla de atención de observaciones en la sección 6. | Pendiente recuperar el listado original y completar T30. |

## 1.4 Trazabilidad funcional

| Función | Componente responsable | Dato o acción observable | Pruebas |
|---|---|---|---|
| Detección de proximidad | IR1 + `SmartBin` | Detección y solicitud de apertura | T01–T02 |
| Modos automático y manual | Firmware + Shadow + Alexa | Modo activo y respuesta a IR1/comandos | T03 |
| Cierre temporizado | `SmartBin` + SG90 | Tiempo entre apertura y cierre | T04 |
| Protección de obstáculos | IR2 + `SmartBin` + SG90 | Detención/reapertura ante obstáculo | T05–T06 |
| Ciclos mecánicos | SG90 + alimentación | Ciclos completos sin atascos ni reinicios | T07 |
| Medición de llenado | HC-SR04 + cálculo Edge | Distancia y porcentaje estimado | T08–T09 |
| Operación offline | Firmware Edge | Funciones locales durante pérdida de red | T10 |
| Comunicación y Shadow | ESP32 + MQTT + AWS IoT Core | Telemetría, `desired` y `reported` | T11–T12 |
| Rules y Lambda | AWS IoT Rules + Lambda | Invocación de función correcta | T13 |
| Historial | Lambda + DynamoDB | Registros de telemetría y eventos | T14, T16 |
| Validación de payloads | Lambda de almacenamiento | Rechazo/gestión de datos inválidos | T15 |
| Integridad y latencia | MQTT + Lambda + DynamoDB | IDs publicados y registros almacenados | T16 |
| Multiusuario | Alexa + Lambda + DynamoDB | Aislamiento de Thing por usuario | T17 |
| Consultas y comandos Alexa | Skill + Lambda + Shadow | Respuestas y órdenes por voz | T18–T19 |
| Histéresis de capacidad | Lambda capacidad + Shadow + Edge | `capacityLock` y desbloqueo | T20 |
| Configuración Wi-Fi | `BinNetworkManager` + WiFiManager | Portal y credenciales persistentes | T21–T23 y pruebas funcionales reportadas en §4.4 |
| Estabilidad | ESP32 + AWS | Operación continua | T24 |
| Dashboard | Reportes + DynamoDB | Indicadores y filtros | T25–T26 |
| Actualización de reportes | Flujo DynamoDB → dashboard | Demora de actualización | T27 |
| Seguridad | IoT Policy + IAM + Lambda | Accesos permitidos/denegados | T28 |
| Coste | Servicios AWS y reportes | Estimación mensual trazable | T29 |
| Trazabilidad de mejoras | Informe, firmware y configuración | Cambios respaldados por pruebas y evidencias | T30 |

## 1.5 Requerimientos no funcionales

Los objetivos se separan de los resultados. Un objetivo no se considera cumplido hasta contar con mediciones y evidencias.

| ID | Atributo | Objetivo / criterio | Método de verificación | Estado actual |
|---|---|---|---|---|
| RNF1 | Respuesta de apertura Edge | ≤500 ms desde detección estable de IR1 hasta inicio observable del servo | 10 repeticiones; media y máximo | PARCIAL:Se verificó la activación de la apertura mediante IR1. Falta medir y documentar el tiempo de respuesta para comprobar el límite de 500 ms.|
| RNF2 | Respuesta de IR2 | Medir detección hasta reacción observable del servo | 10 repeticiones; media y máximo | APROBADO:Se comprobó que IR2 detecta obstáculos y provoca la reacción del servomotor, evitando el cierre mientras persiste la detección. |
| RNF3 | Respuesta de Alexa | ≤3 s desde solicitud de voz hasta inicio observable del movimiento (objetivo heredado) | 10 comandos; media y máximo |	APROBADO:Se comprobó el envío y procesamiento de comandos de Alexa mediante AWS IoT Core y la ejecución de las acciones correspondientes. El tiempo de respuesta no fue cuantificado. |
| RNF4 | Latencia de almacenamiento | ≤5 s desde publicación hasta registro consultable en DynamoDB | IDs correlacionados; 10 mediciones físicas | Solo existe muestra simulada |
| RNF5 | Integridad de datos | ≥99 % de mensajes válidos almacenados | Cruce uno a uno mediante `messageId`/`seq` | 100/100 en nube simulada; falta ESP32 físico |
| RNF6 | Exactitud de llenado | Error ≤10 puntos porcentuales frente a referencia física | 10 lecturas en vacío, nivel medio y lleno | PARCIAL:Se verificó la lectura ultrasónica y el cálculo del porcentaje estimado de llenado. Falta completar la comparación con referencias físicas. |
| RNF7 | Variabilidad de llenado | ≤5 puntos porcentuales, si se mantiene como objetivo | Repetir lecturas sin cambiar el nivel | APROBADO: Se comprobó la obtención de lecturas sucesivas del sensor ultrasónico y el uso de un filtrado mediante múltiples muestras y mediana. Falta cuantificar la variabilidad. |
| RNF8 | Recuperación Wi-Fi/MQTT | Registrar tiempo de recuperación y publicaciones reanudadas | Desconexión/reconexión controlada | APROBADO: Se verificó la configuración WiFi mediante WiFiManager y la conexión del dispositivo con AWS IoT Core. Falta cuantificar el tiempo de recuperación tras una desconexión controlada. |
| RNF9 | Operación offline | IR1, IR2, servo y medición siguen funcionando sin Internet | Desconectar red y ejecutar pruebas locales | Parcial; falta prueba controlada |
| RNF10 | Pérdida de eventos offline | Cuantificar eventos generados, enviados y perdidos | Comparar IDs antes/después de reconectar | PARCIAL: Se verificó la generación y publicación de eventos. Falta realizar una prueba controlada sin conexión para cuantificar las pérdidas. |
| RNF11 | Estabilidad | ≥30 minutos sin reinicios ni bloqueos | Monitor serie y registros durante 30 min | APROBADO: Se verificó el funcionamiento continuo del dispositivo, manteniendo la conexión y operación general durante la prueba de estabilidad. |
| RNF12 | Fiabilidad mecánica | 20/20 ciclos completos | Registrar 20 ciclos | APROBADO: Se comprobó el funcionamiento del servomotor durante los ciclos de apertura y cierre, sin presentar bloqueos ni movimientos irregulares.|
| RNF13 | Rechazo de datos inválidos | 100 % de los casos inválidos de T15 tratados de forma segura | Ejecutar cinco payloads inválidos | 	PARCIAL: Se implementaron validaciones para rechazar datos incorrectos desde AWS Lambda; falta completar las pruebas con todos los payloads inválidos. |
| RNF14 | Configuración Wi-Fi | Portal funcional, credenciales persistentes y reapertura sin reflashear | T21–T23 y medición temporal | Funciones reportadas como satisfactorias; credenciales incorrectas y tiempo de configuración por verificar |
| RNF15 | Frescura del dashboard | Cumplir la frecuencia de actualización declarada por el proyecto | 10 mediciones DynamoDB → dashboard | APROBADO: Se comprobó que los nuevos registros almacenados en DynamoDB se reflejen correctamente en el dashboard. |
| RNF16 | Exactitud del dashboard | Indicadores y filtros coinciden con DynamoDB | Comparación de registros y agregados | APROBADO: Se verificó la correspondencia entre los registros almacenados en DynamoDB y los valores presentados en los indicadores del dashboard. |
| RNF17 | Seguridad | Aislamiento por Thing y permisos mínimos | Pruebas positivas/negativas y revisión IAM/IoT | APROBADO: Se implementaron políticas de AWS IoT y permisos IAM para controlar la comunicación y el acceso a los servicios. Falta completar las pruebas negativas de acceso no autorizado. |
| RNF18 | Coste | Estimación mensual reproducible que incluya reportes | Región, volumen, retención, refrescos y tarifas | Proyección preliminar ≈0,55 USD/mes; no es factura final |

# 2. Análisis y Diseño

## 2.1 Diagrama de bloques del objeto

```mermaid
flowchart LR
    IR1["IR1: proximidad"] --> ESP["ESP32"]
    IR2["IR2: obstáculo"] --> ESP
    US["HC-SR04: distancia"] --> ESP
    ESP --> SERVO["SG90: tapa"]
    ESP --> GREEN["LED verde: GPIO32"]
    ESP --> RED["LED rojo: GPIO33"]
    ESP <-->|"WiFi / MQTT TLS"| AWS["AWS IoT Core"]
```

El ESP32 recibe las señales digitales de los sensores IR y la medición ultrasónica. Ejecuta las decisiones locales, controla el SG90 y actualiza los indicadores usando `openingAllowed()`: sin medición válida ambos LED permanecen apagados. La conexión de red no forma parte del lazo inmediato de protección IR2. Los indicadores se muestran en la fotografía superior de la maqueta.

## 2.2 Arquitectura general Edge / Nube

```mermaid
flowchart TB
    USER["Usuario"] --> ALEXA["Skill Alexa (simulador Test)"]
    ALEXA --> LXA["Lambda backend Alexa"]
    LXA <--> LINK[("DynamoDB: vinculaciones")]
    LXA <-->|"Get / Update Shadow"| SHADOW[("Device Shadow")]
    subgraph EDGE["Objeto físico — Edge / FreeRTOS"]
      SENS["IR1 + IR2 + HC-SR04"] --> ESP["ESP32 / SmartBin"]
      ESP --> ACT["Servo SG90"]
      ESP --> LED["LED verde GPIO32 / rojo GPIO33"]
      WIFI["networkTask: BinNetworkManager / AWSIoTManager / ShadowManager"] <-->|"Colas FreeRTOS"| ESP
      PORTAL["Portal cautivo WiFiManager · Basurero-Config"]
      WIFI --> PORTAL
    end
    PHONE["Celular del usuario"] <-->|"Configurar Wi-Fi"| PORTAL
    WIFI <-->|"MQTT/TLS; reported / delta"| IOT["AWS IoT Core"]
    IOT <--> SHADOW
    IOT --> RT["Rule telemetría"]
    IOT --> RE["Rule eventos"]
    IOT --> RC["Rule capacidad"]
    RT --> LSTORE["Lambda almacenamiento"]
    RE --> LSTORE
    RC --> LCAP["Lambda capacidad"]
    LSTORE --> HIST[("DynamoDB: historial")]
    LCAP --> SHADOW
    HIST -->|"Query paginada / Boto3"| DASH["Dashboard Streamlit / CSV"]
```

**Flujo principal:** el ESP32 procesa los sensores, publica telemetría y eventos, AWS IoT Core enruta mensajes mediante reglas, las Lambdas validan y almacenan los datos, y los reportes consultan el histórico. Alexa consulta el estado reportado y modifica `desired` del Thing asociado al usuario. El acceso de los reportes debe ser de solo lectura y no debe exponer credenciales AWS.

## 2.3 Diagrama eléctrico y conexiones documentadas

| Elemento | GPIO ESP32 | Observación eléctrica |
|---|---:|---|
| IR1 salida digital | 27 | Activo en LOW según la configuración documentada |
| IR2 salida digital | 26 | Activo en LOW; activación inmediata y liberación filtrada |
| HC-SR04 TRIG | 18 | Pulso de disparo |
| HC-SR04 ECHO | 19 | Requiere divisor resistivo antes del GPIO |
| SG90 señal | 21 | PWM de control |
| LED verde | 32 | El esquema actualizado indica resistencia de 220 Ω y cátodo a GND |
| LED rojo | 33 | El esquema actualizado indica resistencia de 220 Ω y cátodo a GND |
| SG90 alimentación | 5 V / VIN | Verificar corriente disponible y estabilidad; GND común |

**Divisor ECHO documentado:** resistencia de 1 kΩ entre ECHO y el nodo conectado a GPIO19, y resistencia de 2 kΩ entre ese nodo y GND. Para 5 V nominales, la tensión teórica en el nodo es aproximadamente 3,33 V. El trazado corregido del esquema representa esta conexión. Las fotografías no permiten seguir con certeza todas las conexiones físicas ni verificar la tensión con multímetro.

```mermaid
flowchart LR
    ECHO["HC-SR04 ECHO (5 V)"] --> R1["R1 = 1 kΩ"]
    R1 --> NODE["Nodo de medida"]
    NODE --> GPIO["ESP32 GPIO19"]
    NODE --> R2["R2 = 2 kΩ"]
    R2 --> GND["GND común"]
```

El esquema actualizado representa el servo, la alimentación, el GND común y dos resistencias de 220 Ω para los LED. Las fotografías muestran la maqueta y el equipo informa que funciona correctamente; por sí solas no permiten verificar todos los contactos, valores de resistencia o niveles eléctricos.

![Diagrama actualizado de conexiones del basurero inteligente](Diagrama_Conexiones_BasureroInteligente.jpeg)

### Maqueta implementada

La maqueta integra la tapa y el montaje electrónico sobre una estructura de cartón. La vista en perspectiva muestra el ESP32, el cableado y las protoboards; la vista superior muestra la tapa y los LED rojo y verde. El equipo comunica que el sistema funciona correctamente. Estas imágenes documentan el montaje, pero no sustituyen las mediciones ni las pruebas específicas que figuran como pendientes.

![Vista en perspectiva de la maqueta](<Maqueta%20Persp.jpeg>)

![Vista superior de la maqueta](<Maqueta%20Sup.jpeg>)

## 2.4 Diagrama de módulos y clases del firmware

```mermaid
classDiagram
    class SmartBin {
      +begin()
      +update()
      +requestOpen()
      +requestClose()
      +openingAllowed() bool
      -updateIndicators()
    }
    class ProximitySensor {
      +begin()
      +update(now)
      +detected() bool
    }
    class ObstacleSensor {
      +begin()
      +update(now)
      +detected() bool
    }
    class UltrasonicSensor {
      +begin()
      +start(now)
      +update(now) Result
      +cancel()
      +fillPercent() float
    }
    class LidServo {
      +begin(startOpen) bool
      +open()
      +close()
      +update(now)
    }
    class BinNetworkManager {
      +begin()
      +update()
      +ready() bool
      -startPortal(now)
      -updateButton(now)
      -startConnection(now)
    }
    class WiFiManager {
      +startConfigPortal(name, password)
      +process()
      +stopConfigPortal()
      +getConfigPortalActive() bool
    }
    class Main {
      <<module>>
      +setup()
      +loop()
      +networkTask()
    }
    class AWSIoTManager {
      +begin(handler)
      +update(networkReady) bool
      +publish(topic, payload) bool
      +subscribe(topic) bool
    }
    class ShadowManager {
      +begin()
      +onConnected()
      +onDisconnected()
      +onMessage(topic, payload, length)
      +update(snapshot)
      +event(event) bool
      -applyDesired(desired, version)
      -report(snapshot)
    }
    SmartBin *-- ProximitySensor
    SmartBin *-- ObstacleSensor
    SmartBin *-- UltrasonicSensor
    SmartBin *-- LidServo
    Main ..> SmartBin : inicializa y actualiza
    Main ..> BinNetworkManager : networkTask
    BinNetworkManager *-- WiFiManager : portal externo
    ShadowManager --> AWSIoTManager : referencia
```

`Main` representa el módulo `src/main.cpp`, no una clase C++. `setup()` y `loop()` coordinan `SmartBin`; `networkTask()` crea y usa `BinNetworkManager`, `AWSIoTManager` y `ShadowManager`. `BinNetworkManager` contiene una instancia de la clase externa `WiFiManager`. Las colas FreeRTOS enlazan ambas partes.

Las Lambdas utilizan una estructura funcional/serverless, no clases del firmware. Por ello se documentan en un diagrama separado:

```mermaid
flowchart TB
    ALEXA["Alexa request"] --> LA["basurero_alexa"]
    LA <--> BIND[("Tabla de vinculaciones")]
    LA <--> SH["AWS IoT Device Shadow"]
    TOPIC1["Topic telemetría"] --> RULE1["Rule telemetría"]
    TOPIC2["Topic eventos"] --> RULE2["Rule eventos"]
    RULE1 --> LS["basurero_almacenamiento"]
    RULE2 --> LS
    LS --> HIST[("basurero_historial")]
    TOPIC3["Telemetría / capacidad"] --> RULE3["Rule capacidad"]
    RULE3 --> LC["basurero_control_capacidad"]
    LC --> SH
```

## 2.5 Secuencias principales

### 2.5.1 Consulta de estado mediante Alexa

```mermaid
sequenceDiagram
    actor U as Usuario
    participant A as Alexa Skill
    participant L as Lambda Alexa
    participant D as DynamoDB vinculaciones
    participant S as Device Shadow
    U->>A: Consulta en español
    A->>L: Intent + userId
    L->>D: Resolver Thing del usuario
    D-->>L: thingName asociado
    L->>S: GetThingShadow(thingName)
    S-->>L: reported
    L-->>A: Respuesta con último estado reportado
    A-->>U: Respuesta en español
```

La respuesta representa el último valor almacenado en `reported`; no garantiza que se haya realizado una nueva medición en el instante de la consulta.

### 2.5.2 Comando de tapa

```mermaid
sequenceDiagram
    actor U as Usuario
    participant A as Alexa
    participant L as Lambda Alexa
    participant S as Shadow
    participant E as ESP32
    participant M as SmartBin / SG90
    U->>A: Solicita abrir o cerrar
    A->>L: Intent + userId + slots
    L->>S: Update desired.command
    par Respuesta de la solicitud
        L-->>A: Orden enviada al Shadow
        A-->>U: Respuesta de solicitud enviada
    and Procesamiento independiente del dispositivo
        S-->>E: delta
        E->>M: Validar restricciones y ejecutar
        M-->>E: Estado estimado de movimiento
        E->>S: Update reported posterior
    end
```

La confirmación de Alexa acredita que la solicitud fue procesada por el backend; no constituye por sí sola una confirmación física de que la tapa alcanzó la posición final.

### 2.5.3 Telemetría y almacenamiento

```mermaid
sequenceDiagram
    participant E as ESP32
    participant I as AWS IoT Core
    participant R as IoT Rule
    participant L as Lambda almacenamiento
    participant D as DynamoDB
    E->>I: Publica telemetría / evento
    I->>R: Evalúa SQL de regla
    R->>L: Invoca función
    L->>L: Valida, identifica Thing y fecha
    L->>D: PutItem / escritura
    D-->>L: Resultado
```

La regla invoca la función para procesar el mensaje; el diagrama no supone una respuesta funcional síncrona hacia la regla ni una confirmación de almacenamiento al ESP32.

## 2.6 Lógica de control Edge / Nube

### Edge

- IR1 se filtra durante 50 ms. La detección estable solicita apertura en modo automático.
- La detección sostenida no debe generar solicitudes repetidas mientras el sensor permanezca activo.
- IR2 se activa inmediatamente y filtra su liberación. Si detecta un obstáculo durante el cierre, el firmware ordena reabrir la tapa.
- El SG90 se mueve gradualmente en pasos configurados de 1° cada 20 ms, entre 0° y 90°.
- El tiempo inicial de espera abierta documentado es de 5 s; puede modificarse mediante Shadow.
- El HC-SR04 toma cinco muestras separadas 70 ms, con timeout de 25 ms por eco. Requiere al menos tres lecturas válidas y utiliza la mediana.
- La distancia se calcula como `duración_us × 0,0343 / 2`.
- Las funciones físicas esenciales se mantienen en el ESP32 para no depender de la latencia de Internet.

### Nube

La función `basurero_control_capacidad` aplica histéresis al bloqueo por llenado. Bloquea cuando el porcentaje alcanza o supera el umbral configurado y libera cuando desciende hasta `max(0, umbral - 10)` puntos porcentuales. Dentro de la banda intermedia conserva el estado anterior. Para un umbral de 90 %, los puntos de bloqueo y liberación son 90 % y 80 %.

La función de capacidad actualiza `desired.capacityLock` en el Shadow. El ESP32 recibe ese cambio y aplica la restricción local. La nube no sustituye la reacción inmediata de IR2.

### Justificación Edge / Nube

| Función | Ubicación | Justificación |
|---|---|---|
| Filtrado IR1, apertura y cierre temporizado | Edge | Requiere respuesta local y debe operar sin Internet |
| Protección IR2 durante el cierre | Edge | No debe depender de una solicitud cloud |
| Medición y cálculo de llenado | Edge | Reduce tráfico y permite disponer de una lectura local |
| Almacenamiento e histórico | Nube | Permite conservar y consultar registros centralizados |
| Vinculación y consultas Alexa | Nube | Requiere identidad de usuario y servicios AWS |
| Histéresis de capacidad | Nube con aplicación Edge | Centraliza la regla y envía el bloqueo mediante Shadow |

## 2.7 Configuración de red y portal cautivo (RF16)

RF16 exige que el usuario pueda configurar una red Wi-Fi mediante un portal cautivo WiFiManager, que las credenciales se conserven después de reiniciar y que el portal pueda reabrirse sin reflashear el firmware.

El flujo implementado se ejecuta desde `networkTask()`, sin crear una tarea independiente para el portal. El siguiente diagrama resume las rutas de arranque y reapertura; los intentos de conexión y servicios de red pueden requerir tiempo de procesamiento.

```mermaid
sequenceDiagram
    actor U as Usuario con celular
    participant M as networkTask / BinNetworkManager
    participant W as WiFiManager / WiFi
    participant N as Red / NTP
    participant A as AWSIoTManager
    participant S as ShadowManager
    Note over M: Arranque normal del ESP32
    M->>W: begin y consultar red guardada
    alt Existe red guardada
        M->>W: Intentar conexión guardada
    else Sin red guardada y con credenciales iniciales
        M->>W: Intentar CloudSecrets como alternativa inicial
    else Sin credenciales iniciales
        Note over M: Se requiere el portal
    end
    opt Portal abierto por falta de credenciales, fallo de conexión o BOOT 3 s
        M->>W: Iniciar portal si la clave privada es válida
        U->>W: Conectar al AP y configurar SSID y contraseña
        W->>N: Intentar la red seleccionada y guardar credenciales
        W-->>M: Portal cerrado tras conexión satisfactoria
    end
    M->>N: Solicitar sincronización horaria NTP
    M->>A: ready cuando Wi-Fi y reloj están disponibles
    A->>N: Conectar MQTT/TLS a AWS IoT Core
    A-->>M: MQTT conectado
    M->>S: onConnected()
    S->>A: Suscribirse y solicitar Shadow get
    A-->>S: Respuesta get o delta por callback
    S->>M: Encolar desired para control local
    Note over S: report publica reported tras sincronizar
```

**Estado de RF16:** implementado en `BinNetworkManager` con `tzapu/WiFiManager@2.0.17`. El equipo reporta siete pruebas físicas funcionales satisfactorias (§4.4). La estabilidad prolongada, la latencia de extremo a extremo y el caso específico de credenciales incorrectas no quedan acreditados por ese reporte.

Al iniciar, `begin()` habilita persistencia Wi-Fi y prioriza las credenciales guardadas; solo si no existe una red guardada utiliza las credenciales iniciales de `CloudSecrets`. Si no hay credenciales inicia el portal; si un intento de conexión supera 20 s, desconecta e intenta abrirlo según el periodo de espera entre portales. El celular se conecta al AP `Basurero-Config`, selecciona la red y envía SSID y contraseña. El AP requiere `BIN_PORTAL_PASSWORD`, definida privadamente en `CloudSecrets.h`, con longitud de 8 a 63 caracteres; una clave ausente o inválida impide abrirlo.

El botón BOOT se lee en GPIO0 con `INPUT_PULLUP`, antirrebote de 50 ms y pulsación mantenida de 3 s. Debe arrancarse normalmente, soltar el botón y luego mantenerlo pulsado; presionarlo no borra las credenciales. La selección de GPIO0 en el arranque también interviene en el modo de programación, por lo que no se debe mantener BOOT al reiniciar para solicitar el portal.

`update()` atiende `process()` con el portal configurado en modo no bloqueante. Tras una conexión satisfactoria, la librería lo cierra; si permanece activo, el firmware llama a `stopConfigPortal()` al cumplirse 300.000 ms. Después aplica un periodo de 60 s entre aperturas automáticas; la detección manual de BOOT se mantiene disponible. El modo no bloqueante evita esperar indefinidamente la interacción del usuario, aunque la librería puede emplear tiempo interno al procesar conexiones; no constituye una garantía de latencia.

El almacenamiento persistente de Wi-Fi conserva la red configurada sin borrar toda la NVS. Los espacios `bin-shadow` y `bin-messages` continúan reservados para el último ID de comando y la secuencia de `messageId`. Mientras el portal está activo `ready()` devuelve falso, por lo que `AWSIoTManager` desconecta MQTT; el `loop()` de control sigue independiente. Al recuperar Wi-Fi se solicita NTP y, cuando el reloj cumple la condición de validez, se restablece MQTT/TLS. `ShadowManager::onConnected()` renueva suscripciones y solicita el Shadow; `onMessage()` procesa `desired` o `delta` y `report()` publica `reported` posteriormente. La validez del reloj no prueba por sí sola que la sincronización NTP recién solicitada ya haya terminado.

## 2.8 Especificación del Device Shadow

El Device Shadow separa el estado solicitado (`desired`) del estado informado por el dispositivo (`reported`). AWS IoT Core calcula `delta` cuando ambos estados difieren. El ESP32 debe procesar los cambios válidos y publicar el resultado aplicado.

| Atributo | Tipo / uso | Observación |
|---|---|---|
| `mode` | String: `AUTOMATICO` o `MANUAL` | Modo de funcionamiento |
| `autoCloseSeconds` | Entero | Retardo de cierre; el firmware documentado admite 1–3600 s |
| `fillAlertThreshold` | Entero 1–100 como rango acordado para la entrega | Se detectó discrepancia: el firmware documentado aceptaba 1–100 y la Lambda Alexa revisada 11–100. La Lambda y la validación Alexa deben ajustarse a 1–100 y probar límites 1, 10, 11 y 100; 0 y 101 deben rechazarse |
| `capacityLock` | Boolean | Bloqueo por capacidad solicitado desde nube |
| `lidState` | String: `cerrada`, `abriendo`, `abierta`, `cerrando`, `no_disponible` | Estado estimado; no existe sensor de posición del servo |
| `fillPercent` | Número 0–100 | Porcentaje estimado a partir del HC-SR04 |
| `distanceCm` | Número | Última distancia válida |
| `irFrontDetected` / `irObstacleDetected` | Boolean | Estado de sensores |
| `command` | Comando de apertura/cierre | El conjunto exacto de valores debe coincidir con firmware y Lambda |

**Criterio de coherencia entre capas:** el rango de `fillAlertThreshold` se establece en 1–100 para coincidir con el firmware descrito. La Lambda Alexa y la validación de slots deben aceptar el mismo rango. Hasta que el código y las pruebas de límites demuestren el cambio, la coherencia entre capas se considera pendiente.

El firmware programa `reported` cada 10 s en condiciones normales, según `CloudConfig::REPORTED_MS`; esto no garantiza la latencia de extremo a extremo. Los eventos publicados en otro topic no actualizan automáticamente el Shadow. Para demostrar una orden aplicada deben conservarse evidencias correlacionadas de `desired`, recepción y aplicación por el ESP32 y actualización de `reported`.

## 2.9 Reglas AWS IoT y funciones Lambda

La arquitectura documentada utiliza tres reglas AWS IoT y tres funciones Lambda:

| Regla AWS IoT | Nombre documentado | Entrada | Acción | Lambda invocada |
|---|---|---|---|---|
| Telemetría | `basurero_regla_telemetria` | Mensajes de medición | Enviar a procesamiento y almacenamiento | `basurero_almacenamiento` |
| Eventos | `basurero_regla_eventos` | Eventos del actuador y origen | Enviar a procesamiento y almacenamiento | `basurero_almacenamiento` |
| Capacidad | `basurero_regla_capacidad` | Telemetría relevante para el umbral | Evaluar histéresis y modificar `desired.capacityLock` | `basurero_control_capacidad` |

La función `basurero_alexa` es el backend de la skill Alexa; no es una cuarta regla IoT. Resuelve la identidad del usuario, consulta la tabla de vinculaciones y realiza operaciones sobre Device Shadow.

Las reglas de telemetría y eventos usan `SELECT *`, añaden `thingName`, `recordType` y `receivedAt` y comparten `basurero_almacenamiento`. La regla de capacidad selecciona Thing y llenado e invoca `basurero_control_capacidad`. Esta Lambda lee el umbral aplicado, calcula la histéresis y solicita `desired.capacityLock`; `ShadowManager::onMessage()` recibe `delta`, `applyDesired()` encola el ajuste y `loop()` lo aplica en `SmartBin`. El `reported` posterior informa el bloqueo aplicado, sujeto a conectividad y al intervalo programado. Los SQL, acciones y versiones desplegados deben contrastarse con AWS; las capturas no sustituyen una invocación correlacionada en T13.

## 2.10 Vinculación usuario ↔ Thing y diseño de Alexa

El backend `basurero_alexa` debe utilizar el `userId` recibido en `context.System.user.userId` para resolver el Thing asociado en cada solicitud. La asociación se conserva en la tabla `basurero_usuarios`, con `userId` como clave de partición y `thingName` como atributo de asociación documentado.

El flujo de vinculación debe validar que el Thing exista en AWS IoT Core antes de guardar la asociación. En cada intent, el backend debe resolver nuevamente el Thing a partir del usuario autenticado; no debe depender de un `thingName` fijo compartido por todos los usuarios.

`pair_thing()` obtiene el slot `codigo`, consulta el mapeo configurado en `PAIRING_CODES_JSON`, verifica el Thing con `DescribeThing` y guarda la asociación. Una nueva vinculación reemplaza la anterior para ese usuario; también existe desvinculación. Los intents consultan llenado, tapa estimada, bloqueo, modo, umbral, retardo y sensores desde `reported`, o solicitan abrir, cerrar y modificar parámetros mediante `desired`. El código enruta por la asociación, pero las pruebas de aislamiento con dos cuentas reales siguen pendientes.

**Estado de validación:** se documentó una asociación Alexa con el Thing físico `basurero-grupo3-01` y una identidad/Thing secundario simulado. Esto no equivale a dos cuentas Alexa reales ni a dos prototipos físicos. T17 permanece parcial hasta demostrar dos identidades reales y un usuario no vinculado.

Las pruebas de consulta y comando se realizan en Alexa Developer Console, pestaña **Test**. La evidencia debe anonimizar el `userId` y mostrar la asociación resuelta, el Thing consultado y la respuesta del backend. El modelo versionado declara `basurero inteligente` como invocation name; su coincidencia con el modelo desplegado debe comprobarse.

## 2.11 Modelo de datos DynamoDB

Para documentar correctamente el modelo de datos, se especifican las claves, índices, TTL y patrones de acceso. La documentación disponible permite identificar las claves principales de las dos tablas, pero no acredita la existencia de GSI/LSI ni TTL. Por tanto, no se atribuyen índices o políticas TTL que no estén demostrados por la configuración exportada.

### Tabla `basurero_usuarios`

| Propiedad | Definición documentada |
|---|---|
| Partition key (PK) | `userId` (String) |
| Sort key (SK) | No documentada en la configuración revisada |
| Atributo de asociación | `thingName` |
| Otros atributos | No se enumeran aquí porque deben confirmarse en el código y los ítems reales |
| GSI / LSI | No se ha acreditado ningún índice secundario |
| TTL | No se ha acreditado una configuración TTL |
| Patrón de acceso principal | Resolver el `thingName` asociado a un `userId` |

### Tabla `basurero_historial`

| Propiedad | Definición documentada |
|---|---|
| Partition key (PK) | `thingName` (String) |
| Sort key (SK) | `timestampId` (String) |
| Atributos de telemetría | Los atributos efectivamente escritos por `basurero_almacenamiento`; verificar en ítems exportados |
| Atributos de eventos | Los atributos efectivamente escritos por `basurero_almacenamiento`, incluidos tipo/origen cuando estén presentes |
| `messageId` / `seq` | El firmware genera `messageId` persistente y una captura del dashboard muestra algunos registros con ID; la Lambda de almacenamiento versionada no lo copia explícitamente al elemento. Conciliar con AWS antes de medir integridad por ID. |
| GSI / LSI | No se ha acreditado ningún índice secundario |
| TTL | No se ha acreditado una configuración TTL |
| Patrón de acceso principal | Consultar el historial por `thingName`; el filtrado por fechas debe utilizar la SK y su formato real |

**Acceso implementado:** `dashboard_basurero/dashboard.py::consultar_dynamodb()` usa `Query` paginada por `thingName` y rango de `timestampId`, con lectura consistente. El código versionado de almacenamiento forma la SK con fecha UTC, tipo y huella; el esquema y los ítems efectivos deben contrastarse con AWS. Esta clave no demuestra deduplicación completa por `messageId`.

**Verificación pendiente:** exportar la definición de ambas tablas desde DynamoDB y contrastar PK, SK, tipo de atributo, índices y TTL con esta sección. Si no existen GSI/LSI o TTL, mantener explícitamente “No configurado” tras comprobarlo en consola.

## 2.12 Diseño de reportes y dashboards (RF17–RF18)

RF17 exige un dashboard funcional basado en datos reales de DynamoDB, con indicadores útiles y filtros por Thing y rango de fechas. RF18 exige documentar y automatizar el flujo desde DynamoDB hasta el reporte, además de declarar su frecuencia de actualización.

El dashboard implementado en `dashboard_basurero/dashboard.py` utiliza Streamlit, Boto3 y pandas. La función `consultar_dynamodb()` consulta `basurero_historial` mediante `Query` paginada por Thing y rango de fechas UTC; permite descargar como CSV los registros filtrados. La identidad AWS utilizada debe tener únicamente permisos de lectura; sus permisos efectivos requieren verificación.

Los indicadores implementados son:

| Indicador | Fuente | Decisión que apoya | Filtros |
|---|---|---|---|
| Último nivel de llenado | `fillPercent` y timestamp | Determinar si se debe vaciar el recipiente | Thing |
| Tendencia de llenado | Serie temporal de `fillPercent` | Observar evolución del llenado | Thing + fechas |
| Eventos por origen | Eventos con origen `edge`, `voz` o `nube` | Analizar el uso del sistema | Thing + fechas |
| Historial y conteos | Telemetrías y eventos | Revisar registros y actividad | Thing + fechas |
| Alertas indicativas | Último llenado; cortes fijos de 80 % y 90 % | Señalar niveles que conviene revisar | Thing + fechas |

Las alertas no reflejan necesariamente el umbral configurado ni el `capacityLock` confirmado. Las aperturas y cierres pueden consultarse en el historial; no se atribuye al dashboard una métrica agregada específica ni un análisis completo de calidad de datos que el código no implementa.

### Flujo requerido por RF18

```mermaid
flowchart LR
    DB[("DynamoDB: basurero_historial")] -->|"Query paginada por Thing y fecha"| SDK["Boto3"]
    SDK --> CACHE["Caché Streamlit · TTL 60 s"]
    CACHE --> DATA["Transformación pandas"]
    DATA --> DASH["Dashboard Streamlit"]
    DASH --> CSV["Descarga CSV filtrado"]
    USER["Usuario"] -->|"Filtros / actualización manual"| DASH
```

La caché expira a los 60 s y el botón permite forzar una nueva consulta. La expiración por sí sola no garantiza refresco automático de pantalla ni un plazo máximo de aparición; la frescura debe medirse en T27. No se ha verificado aquí el permiso efectivo de solo lectura.

### Evidencias gráficas disponibles

La primera captura presenta `basurero-grupo3-01`, filtros y 1.058 registros (356 telemetrías y 702 eventos) en el periodo mostrado. La segunda muestra el último nivel y eventos por origen; utiliza otro rango de fechas. La tercera muestra algunos `messageId` en telemetría y eventos. Las cifras de capturas con filtros diferentes no deben sumarse.

![Dashboard: filtros e indicadores generales](../dashboard_basurero/evidencias/01_dashboard_general.png)

![Dashboard: último nivel y eventos por origen](../dashboard_basurero/evidencias/02_eventos_por_origen.png)

![Dashboard: historial con identificadores de mensajes](../dashboard_basurero/evidencias/03_historial_messageid.png)

Estas imágenes respaldan una ejecución visual del dashboard; no prueban la procedencia física de cada dato, la latencia de actualización ni la integridad completa. RF17–RF18 requieren correlación con DynamoDB y el prototipo, comprobación de filtros, permisos y medición de frescura.

## 2.13 Seguridad y permisos

| Recurso | Identidad | Permisos necesarios | Verificación requerida |
|---|---|---|---|
| ESP32 / IoT Policy | Certificado del Thing | Conectar y publicar/suscribirse solo a topics necesarios | Revisar política IoT efectiva |
| Lambda Alexa | Rol IAM de la función | Leer/escribir tabla de vinculación y operaciones Shadow necesarias | Adjuntar política efectiva sanitizada |
| Lambda almacenamiento | Rol IAM propio | Escribir en tabla de historial y registrar logs | Confirmar mínimo privilegio |
| Lambda capacidad | Rol IAM propio | Leer datos requeridos y actualizar Shadow | Confirmar mínimo privilegio |
| Reportes | Rol o credencial de lectura | Leer únicamente datos requeridos | Verificar que no puede escribir en DynamoDB/Shadow |

No publicar certificados privados, claves AWS, contraseñas WiFi, tokens ni archivos `.env` reales. Mantener plantillas de configuración y políticas sanitizadas. La revisión de seguridad del commit final debe repetirse antes de la entrega; no se declara que el repositorio final esté libre de secretos sin esa comprobación.

---

# 3. Desarrollo e Implementación

## 3.1 Firmware del objeto inteligente

`src/main.cpp` ejecuta el control local en `loop()` y crea `networkTask` en el núcleo 0. Las colas FreeRTOS tienen capacidad de una instantánea, ocho comandos y dieciséis eventos; la tarea de red espera 20 ms por iteración.

`SmartBin.cpp` coordina sensores, servo, modos y prioridades. `LidServo.cpp` mueve la tapa gradualmente. `UltrasonicSensor.cpp` obtiene varias muestras, descarta lecturas inválidas y calcula la mediana. `BinNetworkManager.cpp`, `AWSIoTManager.cpp` y `ShadowManager.cpp` gestionan la conectividad, MQTT/TLS y sincronización.

| Módulo | Responsabilidad |
|---|---|
| `SmartBin` | Coordinar sensores, modo, apertura, cierre y prioridad de IR2 |
| `ProximitySensor` | Leer y filtrar IR1 |
| `ObstacleSensor` | Detectar obstáculo y filtrar liberación |
| `UltrasonicSensor` | Medir distancia, validar ecos y obtener mediana |
| `LidServo` | Controlar posición solicitada y movimiento gradual del SG90 |
| `BinNetworkManager` | Gestionar conexión Wi-Fi, BOOT y portal mediante la librería externa `WiFiManager` |
| `AWSIoTManager` | Gestionar conexión MQTT/TLS, publicación y suscripción |
| `ShadowManager` | Obtener Shadow, procesar `delta` y actualizar `reported` |
| `src/main.cpp`: `setup()`, `loop()` y `networkTask()` | Inicializar componentes y coordinar control local y tarea de red |

### Parámetros configurados en el firmware actual

| Parámetro | Valor documentado | Observación |
|---|---:|---|
| IR1 filtro | 50 ms | Debe contrastarse con el código final |
| IR2 | Activación inmediata; liberación filtrada | Debe conservar prioridad sobre el cierre |
| Servo | 0°–90° | Movimiento gradual |
| Paso de servo | 1° cada 20 ms | Confirmar en configuración final |
| Cierre automático inicial | 5 s | Modificable mediante Shadow |
| HC-SR04 | 5 muestras | Mediana; mínimo 3 válidas |
| Separación de muestras | 70 ms | Confirmar código final |
| Timeout HC-SR04 | 25 ms | Confirmar código final |
| Medición de llenado | 2 s | Intervalo configurado cuando la tapa está cerrada y el servo está disponible |
| Telemetría | 10 s | Intervalo configurado; MQTT QoS 0 |
| `reported` | 10 s | Intervalo configurado; depende de sincronización y conectividad |
| Distancia de recipiente vacío | 30 cm | Valor de referencia provisional; requiere calibración física |
| Distancia de recipiente lleno | 5 cm | Valor de referencia provisional; requiere calibración física |

La fórmula de llenado documentada es:

\[
\text{llenado (\%)} =
\operatorname{limitar}\left(
100 \cdot \frac{30-\text{distancia}_{cm}}{30-5},
0,100
\right)
\]

Los límites 30 cm y 5 cm son valores provisionales de diseño y no deben presentarse como calibración experimental.

### Comunicación y limitaciones de operación

La telemetría y el `reported` están programados cada 10 s y los eventos se publican en un topic separado. Estos intervalos no garantizan la latencia entre el objeto y la nube. El firmware utiliza QoS 0 y una cola de eventos finita en RAM. Una interrupción prolongada puede ocasionar pérdida de eventos; no se debe afirmar entrega garantizada durante desconexiones.

Los ajustes de modo, umbral, retardo y bloqueo se mantienen en RAM en `SmartBin`; después de reiniciar sin conexión pueden volver a sus valores iniciales. NVS conserva por separado el último ID de comando y bloques de secuencia para `messageId`, no esos ajustes.

## 3.2 Implementación AWS

La Práctica 4 documentó recursos en la región `us-east-2`, runtime Python 3.12 y los siguientes componentes: AWS IoT Core, Device Shadow, tres reglas IoT, tres funciones Lambda y dos tablas DynamoDB. Confirmar que la región y los recursos siguen siendo los de la entrega final.

| Servicio | Uso en el proyecto | Evidencia que debe incluirse |
|---|---|---|
| AWS IoT Core | Registro del Thing, certificados, políticas y MQTT/TLS | Capturas/JSON sanitizado |
| Device Shadow | Estado `desired` y `reported` | Ejemplo real sanitizado |
| IoT Rules | Enrutar telemetría, eventos y capacidad | SQL exportado y acciones |
| Lambda | Alexa, almacenamiento y capacidad | Código exportado y configuración |
| DynamoDB | Vinculaciones e historial | Esquema real, claves e índices |
| IAM | Permisos de reglas y funciones | Políticas efectivas sanitizadas |
| CloudWatch | Logs de ejecución | Exportación de logs sin secretos |

## 3.3 Alexa Skill

La skill se prueba mediante la pestaña **Test** de Alexa Developer Console, conforme a la consigna del Proyecto Final. Su backend Lambda debe resolver el Thing a partir del `userId` de la solicitud, consultar el Shadow y actualizar `desired` cuando el usuario envía un comando.

Adjuntar:
- Modelo de interacción JSON exportado.
- Lista de intents, slots y utterances.
- Nombre y configuración de la Lambda backend.
- Evidencia de consulta, comando, usuario vinculado y usuario no vinculado.
- Resultado de la validación de Thing inexistente, cambio y eliminación de vínculo.

## 3.4 Implementación de WiFiManager (RF16)

La clase propia anterior `WiFiManager` se renombró a `BinNetworkManager` en `include/BinNetworkManager.h` y `src/BinNetworkManager.cpp` para distinguirla de la librería externa `tzapu/WiFiManager@2.0.17`, declarada en `platformio.ini`. Su instancia `portal_` se administra desde `networkTask()` mediante `begin()` y `update()`; `ready()` integra la condición de disponibilidad para AWS. La sección 2.7 detalla la prioridad de credenciales, el AP, BOOT, los tiempos y la recuperación de Shadow. `BIN_PORTAL_PASSWORD` se define únicamente en el archivo privado `CloudSecrets.h`; no se incluye su valor en el informe ni en la plantilla pública.

El equipo reporta 7/7 pruebas físicas funcionales satisfactorias, sin que este informe disponga de capturas o registros adjuntos de esa campaña. El ensayo de estabilidad de 30 minutos, los tiempos repetidos y el caso de credenciales incorrectas permanecen por validar.

## 3.5 Implementación de los reportes (RF17–RF18)

`dashboard_basurero/dashboard.py` implementa Streamlit, Boto3 y consultas `Query` paginadas a DynamoDB; la sección 2.12 describe filtros, indicadores, caché, exportación y capturas. La implementación y evidencia gráfica son parciales frente a RF17–RF18: falta correlacionar los registros con el prototipo, validar permisos y medir la frescura en T25–T27.

## 3.6 Estructura del repositorio

Estructura principal presente en el repositorio:

```text
.
├── Proyecto_final.md y platformio.ini
├── src/ e include/                    Firmware
├── dashboard_basurero/
│   ├── dashboard.py y README.md
│   └── evidencias/                    Capturas del dashboard
├── docs/
│   ├── informe.md
│   └── aws/                           Lambdas, SQL, modelos y evidencias
├── test/                              Plan y evidencias de pruebas
└── CONFIGURACION_AWS_ALEXA_BASURERO_INTELIGENTE_P4.md
```

## 3.7 Cambios y acciones respecto a la Práctica 4

| Cambio / acción | Motivo | Evidencia disponible o requerida | Requisito |
|---|---|---|---|
| Portal WiFiManager | Configurar redes nuevas sin reflashear | Código implementado y 7/7 pruebas funcionales reportadas; registros adjuntos y T23 pendientes | RF16 |
| Reportes con datos reales | Pasar de mockups a indicadores útiles | Dashboard y capturas disponibles; correlación con prototipo y T25–T26 pendientes | RF17 |
| Flujo de actualización | Documentar DynamoDB → reportes | Código de consulta disponible; permisos y mediciones T27 pendientes | RF18 |
| Modelo DynamoDB explícito | Documentar estructura y patrones de acceso | PK/SK documentadas; export de tablas requerido para confirmar índices y TTL | RF19 |
| Pruebas físicas y evidencias en GitHub | Separar resultados físicos y simulados | Evidencias T01/T02 disponibles; ampliar el resto | RF19 |
| Diagrama de módulos Lambda | Aclarar responsabilidades serverless | Diagrama §2.4 y nombres de funciones | RF19 |
| Unificación de rangos | Evitar discrepancias firmware/Alexa | Rango acordado 1–100; cambio de Lambda y pruebas de límites pendientes | RF19 |

---

# 4. Pruebas y Validaciones

## 4.1 Condiciones de ejecución

Cada prueba debe identificar fecha, responsable, versión de firmware/commit, Thing utilizado y tipo de ejecución: **física**, **cloud** o **simulada**. Los resultados simulados no sustituyen las pruebas del ESP32 físico.

Criterios de registro:

1. Las pruebas temporales deben repetirse al menos 10 veces y reportar media y máximo.
2. La integridad debe comprobarse mediante `messageId` o `seq`, comparando uno a uno los mensajes publicados y los registros de DynamoDB. Un conteo coincidente por sí solo no demuestra integridad.
3. Las pruebas de funcionamiento físico se ejecutan con `basurero-grupo3-01`. `basurero-grupo3-02` es un Thing simulado y se utiliza exclusivamente para pruebas de nube.
4. Una prueba sin evidencia suficiente se mantiene como **PENDIENTE** o **PARCIAL**; no se declara aprobada por intención de diseño.
5. Los registros, fotografías, videos y exportaciones deben estar en el repositorio o enlazados desde él con acceso comprobado.
6. Se conservan resultados de pruebas fallidas y se documentan las correcciones y repeticiones.

## 4.2 Plan de pruebas
[Consultar el plan de pruebas](../test/Pruebas.md)
| ID | Prueba | Procedimiento | Resultado esperado | Estado |
|---|---|---|---|---|
| T01 | Detección de proximidad (IR1) | Acercar la mano al IR1 y repetir 10 veces. | Detecta la presencia y abre la tapa correctamente en modo AUTO (10/10 intentos). | **APROBADA según confirmación del equipo:** el registro serie muestra 11 secuencias de detección y apertura/cierre estimados; el archivo disponible no presenta un conteo separado que permita reconstruir formalmente los 10/10 intentos. [Evidencia y video](https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente/blob/main/test/evidencias/T01-monitor-serie.md). |
| T02 | Detección continua | Mantener la mano frente al IR1 durante varios segundos. | No genera aperturas repetitivas ni activaciones inesperadas. | **APROBADA:** el equipo observó una apertura sin reaperturas durante 16 s. [Registro serie](https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente/blob/main/test/evidencias/T02-monitor-serie.md); fotografías y video informados por el equipo. |
| T03 | Modo MANUAL | Activar MANUAL, acercar la mano al IR1 y probar comandos manuales. | IR1 no activa la apertura automática; los comandos manuales funcionan. | **PARCIAL:** demostración de modos documentada; falta registrar el procedimiento completo y evidencia. |
| T04 | Cierre temporizado | Abrir la tapa y medir el tiempo de cierre en al menos 10 intentos. | Respeta el tiempo mínimo configurado antes de cerrar; registrar media y máximo. | PENDIENTE |
| T05 | Protección IR2 antes del cierre | Activar IR2 antes de que comience el cierre. | Impide el cierre mientras detecta un obstáculo. | PENDIENTE |
| T06 | Obstáculo durante el cierre | Activar IR2 mientras la tapa se está cerrando. | Detiene el cierre y reacciona según la lógica de seguridad. | PENDIENTE |
| T07 | Estabilidad mecánica | Realizar 20 ciclos de apertura y cierre. | Sin atascos, reinicios ni calentamiento anormal. | PENDIENTE |
| T08 | Calibración del llenado | Medir vacío, nivel intermedio y nivel alto; realizar 10 lecturas por nivel. | Error de medición dentro del objetivo de ±10 puntos porcentuales. | PENDIENTE |
| T09 | Mediciones inválidas | Provocar lecturas sin eco o fuera de rango. | Identifica mediciones inválidas y evita generar porcentajes incorrectos. | PENDIENTE |
| T10 | Funcionamiento offline | Desconectar Internet y probar apertura, cierre, IR2 y medición. Después reconectar. | Funciones locales operativas y recuperación de la conexión con AWS. | **PARCIAL:** se documentó una reconexión; falta prueba controlada offline y recuperación. |
| T11 | Conexión ESP32–AWS | Conectar el dispositivo a Wi-Fi y AWS IoT Core y publicar telemetría. | Conexión estable y mensajes recibidos en el topic configurado. | **PARCIAL:** conexión y publicaciones documentadas; falta medir estabilidad y registrar ejecución formal. |
| T12 | Device Shadow | Modificar un parámetro en `desired` y verificar `reported`. | El ESP32 aplica el cambio y reporta el estado actualizado. | **PARCIAL:** Shadow y sincronización observados; falta evidencia correlacionada del cambio solicitado y aplicado. |
| T13 | IoT Rule y Lambda | Enviar una lectura y verificar la ejecución de Rule y Lambda. | El mensaje es detectado y procesado correctamente. | **PARCIAL:** reglas y disparadores documentados; falta registro correlacionado de una invocación. |
| T14 | Almacenamiento DynamoDB | Enviar 10 lecturas y 5 eventos y revisar la tabla. | Los registros se almacenan con los campos correspondientes. | **PARCIAL:** historial y eventos observados; falta comprobar la muestra específica de 10 lecturas y 5 eventos. |
| T15 | Validación de mensajes | Enviar 5 mensajes inválidos (valores fuera de rango, campos faltantes, tipos incorrectos). | Los mensajes inválidos son rechazados o gestionados sin generar datos incorrectos. | PENDIENTE |
| T16 | Integridad y latencia | Medir mensajes válidos enviados frente a almacenamiento. | Integridad ≥99 % y latencia ≤5 segundos. | **APROBADA EN NUBE SIMULADA:** 100/100 mensajes; máximo 1,135 s en otra muestra de 10. Falta validar la ruta desde el ESP32 físico. |
| T17 | Separación de usuarios | Utilizar 2 usuarios vinculados a 2 Things distintos y realizar consultas. | Cada usuario accede únicamente a su dispositivo. | **PARCIAL:** un usuario Alexa y una identidad simulada; falta evidencia completa de denegación y aislamiento. |
| T18 | Consultas mediante Alexa | Consultar nivel de llenado, estado de tapa y modo. | Alexa responde con datos reales y reconoce datos no disponibles. | **PARCIAL:** consultas descritas en el registro; falta evidencia de todos los casos. |
| T19 | Comandos por voz y seguridad | Ordenar abrir, cerrar y cambiar modo; probar IR2 y usuario no vinculado. | Comandos autorizados funcionan, IR2 protege y usuarios no vinculados no acceden. | **PARCIAL:** se describe control físico por Alexa; faltan pruebas completas de IR2 y usuario no vinculado. |
| T20 | Bloqueo por llenado (Edge/Cloud) | Simular el umbral de bloqueo, probar apertura automática y reducir llenado hasta desbloqueo. | Lambda aplica el bloqueo, el ESP32 lo respeta y el desbloqueo sigue la histéresis configurada. | **PARCIAL:** secuencia 95/85/80 documentada para Thing simulado; falta validar el ciclo completo en el ESP32 físico. |
| T21 | Portal de configuración Wi-Fi (WiFiManager) | Sin credenciales guardadas, iniciar el ESP32, conectar un teléfono al punto de acceso generado y acceder al portal cautivo. | El portal permite configurar una red Wi-Fi sin necesidad de reflashear el firmware. | SATISFACTORIO SEGÚN REPORTE DEL EQUIPO: apertura automática y configuración desde celular; sin evidencia gráfica adjunta. |
| T22 | Persistencia y reapertura del portal Wi-Fi | Guardar credenciales, reiniciar el ESP32 y comprobar la conexión automática. Después, ejecutar el mecanismo documentado para volver a abrir el portal. | Las credenciales persisten tras reiniciar y el portal puede abrirse nuevamente sin reflashear. | SATISFACTORIO SEGÚN REPORTE DEL EQUIPO: persistencia y apertura mediante BOOT; sin evidencia gráfica adjunta. |
| T23 | Credenciales Wi-Fi inválidas | Introducir una contraseña incorrecta o seleccionar una red no disponible desde el portal. | El dispositivo informa el fallo y permite volver a configurar la conexión sin quedar bloqueado. | PENDIENTE |
| T24 | Estabilidad continua | Mantener el ESP32 funcionando durante al menos 30 minutos, registrando conexiones, lecturas y posibles reinicios. | El sistema funciona durante 30 minutos sin bloqueos ni reinicios inesperados. | PENDIENTE |
| T25 | Dashboard: filtros por Thing y fechas | Abrir el dashboard y filtrar los registros por dispositivo y diferentes rangos de fechas. | Muestra únicamente los registros correspondientes al Thing y periodo seleccionados. | PARCIAL: capturas disponibles; falta comparar sistemáticamente filtros y registros. |
| T26 | Dashboard: datos reales | Comparar los indicadores y registros del dashboard con los datos almacenados en DynamoDB. | El dashboard presenta información real y coincidente con DynamoDB, sin utilizar datos ficticios como resultados finales. | PENDIENTE |
| T27 | Actualización del dashboard | Insertar un nuevo registro en DynamoDB y medir cuánto tarda en aparecer en el dashboard. Repetir al menos 10 veces. | Los datos se actualizan según la frecuencia establecida y se registra el tiempo real de actualización. | PENDIENTE |
| T28 | Seguridad y permisos AWS | Revisar las políticas IoT, roles IAM y permisos de Lambda y DynamoDB. Intentar realizar una operación no autorizada con una identidad de prueba. | Los servicios cuentan con permisos mínimos necesarios y las operaciones no autorizadas son rechazadas. | PENDIENTE |
| T29 | Coste operativo de AWS | Documentar los servicios utilizados, región, volumen de mensajes, almacenamiento y consultas. Comparar la estimación con la facturación disponible. | Se obtiene una estimación mensual reproducible y se identifican los posibles costes adicionales. | **PARCIAL:** proyección preliminar de ≈0,55 USD/mes; faltan fuentes de tarifas y contraste con la cuenta. |
| T30 | Revisión final de coherencia y evidencias | Comprobar la correspondencia entre informe, firmware, arquitectura, configuración AWS, pruebas y archivos de evidencia. | Las diferencias quedan corregidas o identificadas como pendientes de verificación. | PENDIENTE |

## 4.3 Registro de métricas

Los requisitos no funcionales requieren registrar una operación continua de al menos 30 minutos sin reinicios ni bloqueos y medir los intervalos de `reported` en el Shadow. El firmware programa el reporte periódico cada 10 s en condiciones normales; esto no garantiza la latencia. Los eventos publicados en otro topic no demuestran una actualización inmediata del Shadow.

| Métrica | Objetivo | Resultado obtenido |
|---|---|---|
| Respuesta de apertura Edge | ≤500 ms | Por medir |
| Respuesta del sensor IR2 | Registrar tiempo de respuesta | Por medir |
| Respuesta de comando de voz de extremo a extremo | ≤3 s como objetivo heredado | Por medir: desde la solicitud a Alexa hasta el inicio observable del movimiento |
| Latencia de almacenamiento | ≤5 s | Promedio 0,326 s; máximo 1,135 s en 10 mensajes simulados |
| Integridad de almacenamiento | ≥99 % | 100 %: 100 de 100 mensajes simulados identificados en DynamoDB |
| Error de medición del llenado | ≤10 puntos porcentuales | Por medir |
| Variabilidad de mediciones | ≤5 puntos porcentuales, si se mantiene el objetivo | Por medir |
| Recuperación Wi-Fi/MQTT | Registrar tiempo de recuperación | Por medir |
| Pérdida de eventos offline | Registrar cantidad perdida | Por medir |
| Ciclos mecánicos | 20/20 exitosos | Por medir |
| Rechazo de mensajes inválidos | 100 % | Por medir |
| Estabilidad del sistema | ≥30 minutos sin reinicios ni bloqueos | Por medir |
| Configuración Wi-Fi | Portal funcional y persistencia de credenciales | Funciones reportadas como satisfactorias; tiempo de configuración por medir |
| Actualización del dashboard | Según frecuencia declarada | Por medir |
| Exactitud del dashboard | Coincidencia con datos de DynamoDB | Por medir |
| Seguridad de acceso | Aislamiento de usuarios y permisos mínimos | Por medir |
| Coste mensual de AWS | Estimación documentada | Proyección preliminar ≈0,55 USD/mes; no es factura y falta contraste con la cuenta |

## 4.4 Resultados y evidencias registradas

### Evidencias físicas y observaciones preliminares

Los registros [T01](../test/evidencias/T01-monitor-serie.md) y [T02](../test/evidencias/T02-monitor-serie.md) documentan actividad del prototipo y las limitaciones indicadas en la matriz. El equipo refiere observaciones físicas recientes de 3 a 6 s; no se dispone aquí de una serie trazable que precise cada intervalo, sus condiciones, media y máximo. Se consideran preliminares, sin asociarlas a una latencia específica ni usarlas para declarar cumplimiento.

### Pruebas funcionales físicas de RF16 reportadas por el equipo

El equipo informa que realizó las siguientes siete pruebas físicas. Los resultados se registran según su reporte; no se adjuntaron fotografías, videos ni registros de esta campaña en el informe.

| Prueba | Resultado reportado |
|---|---|
| Apertura automática del portal | Superada |
| Configuración desde celular | Superada |
| Persistencia después de reiniciar | Superada |
| Apertura manual mediante BOOT | Superada |
| Funcionamiento local durante el portal | Superada |
| Recuperación de AWS IoT Core | Superada |
| Recuperación del Device Shadow | Superada |

**Resultado: 7/7 pruebas satisfactorias según las pruebas físicas reportadas por el equipo.** Esta lista no acredita el comportamiento ante credenciales incorrectas de T23, la estabilidad continua de T24 ni una campaña de latencia de extremo a extremo con repeticiones, media y máximo.

### T16 — Integridad y latencia en la nube simulada

El 23/11/2026 se realizaron pruebas con `basurero-grupo3-02`, un Thing simulado, desde AWS CloudShell mediante Boto3 y QoS 1.

**Integridad:**
- Publicaciones aceptadas: 100.
- Registros encontrados en DynamoDB: 100.
- Faltantes y duplicados reportados: 0.
- Integridad observada: 100 % para esa muestra.

Evidencias: [datos de la ejecución](https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente/blob/main/docs/aws/evidencias/mediciones/prueba_integridad_100.json) y [resultado de integridad](https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente/blob/main/docs/aws/evidencias/mediciones/resultado_integridad_100.json).

**Latencia, en una ejecución independiente:**

| Indicador | Resultado |
|---|---:|
| Mensajes publicados | 10 |
| Mensajes encontrados | 10 |
| Latencia promedio | 0,326 s |
| Latencia mínima | 0,231 s |
| Latencia máxima | 1,135 s |
| Latencia mediana | 0,236 s |
| Encontrados en ≤5 s | 10/10 |

Evidencia: [resultados individuales de latencia](https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente/blob/main/docs/aws/evidencias/mediciones/resultado_latencia_10.json).

Las dos muestras son ejecuciones independientes. Demuestran los resultados observados en la nube simulada; no prueban el recorrido físico ESP32 → AWS IoT Core → Lambda → DynamoDB. El firmware del prototipo publica habitualmente con QoS 0, mientras que esta prueba simulada utilizó QoS 1.

### Evidencia gráfica del dashboard

Las tres capturas enlazadas en §2.12 muestran una ejecución visual, filtros y algunos identificadores. No constituyen por sí solas una prueba física, una medición de latencia ni una auditoría de integridad de extremo a extremo.

### Eventos por origen

| Origen | Cantidad |
|---|---:|
| `edge` | 92 |
| `voz` | 21 |
| `nube` | 5 |
| Sin origen | 0 |
| **Total consultado** | **118** |

Evidencia: [resultado de la consulta de eventos](https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente/blob/main/docs/aws/evidencias/mediciones/resultado_eventos_origen.json).

La consulta muestra 118 eventos existentes clasificados por origen. No identifica todos los eventos que debieron generarse, por lo que no demuestra integridad global ni entrega completa.

### Intervalo de telemetría del Thing físico

Se documentaron 110 registros reales de `basurero-grupo3-01`, con una mediana de intervalo de 30,01 s. Este resultado respalda el intervalo típico observado en esa muestra, pero no demuestra por sí solo 30 minutos continuos de estabilidad ni latencia de extremo a extremo.

### Evidencias parciales de otras pruebas

- **T03, T11, T12, T18 y T19:** el [registro de configuración y demostraciones, §12–13](https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente/blob/main/CONFIGURACION_AWS_ALEXA_BASURERO_INTELIGENTE_P4.md#13-pruebas-funcionales-realizadas-y-estado-de-evidencia) describe conexión, Shadow, modos y control físico mediante Alexa. No incluye una campaña formal completa ni todas las evidencias por caso.
- **T10:** el mismo registro describe una reconexión MQTT; no registra una prueba controlada de operación sin red ni tiempos de recuperación.
- **T13–T14:** las capturas muestran [reglas activas](https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente/blob/main/docs/aws/evidencias/iot-core/02-reglas-iot.png), [disparadores de almacenamiento](https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente/blob/main/docs/aws/evidencias/lambda/02-disparadores-almacenamiento.png) y [registros de telemetría e historial](https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente/blob/main/docs/aws/evidencias/dynamodb/02-historial.png). Estas capturas no correlacionan por sí solas una invocación concreta con la muestra completa de T14.
- **T17:** la [captura de vinculaciones](https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente/blob/main/docs/aws/evidencias/multithing/01-vinculaciones.png) muestra asociaciones con ambos Things y el [Shadow del Thing 02](https://github.com/Lucas-RodriguezAncieta/ProyectoFinal_IoT_BasureroInteligente/blob/main/docs/aws/evidencias/multithing/03-shadow-thing02.png) muestra 35 % simulado. La segunda identidad y el segundo Thing son simulados.
- **T20:** con umbral de 90 %, la secuencia simulada de 95 %, 85 % y 80 % solicitó bloqueo, conservó el bloqueo y solicitó desbloqueo, respectivamente. No demuestra el ciclo físico completo en el ESP32.

Las pruebas T04–T09, T15 y T23–T30, así como las métricas no medidas, permanecen pendientes o parciales según la matriz. T21 y T22 se registran como satisfactorias según el reporte del equipo, con el alcance indicado arriba.

## 4.5 Registro de mediciones repetidas

Para cada requisito temporal se debe guardar el valor de cada repetición y calcular media y máximo. No se deben trasladar valores de pruebas simuladas a las filas físicas.

| Prueba | n | Media | Máximo | Objetivo | Estado |
|---|---:|---:|---:|---:|---|
| T01/T02 — detección y apertura | 10 | Por medir | Por medir | ≤500 ms para respuesta Edge | Pendiente de medición temporal |
| T06 — reacción IR2 | 10 | Por medir | Por medir | Registrar tiempo de reacción | Pendiente |
| T19 — comando Alexa | 10 | Por medir | Por medir | ≤3 s | Pendiente |
| T27 — actualización dashboard | 10 | Por medir | Por medir | Frecuencia declarada | Pendiente |

## 4.6 Análisis de limitaciones y pruebas no verificadas

| ID / tema | Limitación identificada | Impacto | Acción requerida | Estado |
|---|---|---|---|---|
| T07–T09 | No hay serie completa de ciclos mecánicos, calibración ni lecturas inválidas | No permite afirmar fiabilidad mecánica ni exactitud del llenado | Ejecutar pruebas físicas y guardar registros | Pendiente |
| T16 | Integridad y latencia probadas con Thing simulado y QoS 1 | No prueba la ruta física con QoS 0 | Repetir con Thing físico e IDs únicos | Pendiente |
| T17 | Segunda identidad/Thing simulado | No demuestra aislamiento entre dos cuentas reales | Probar dos usuarios reales y un usuario no vinculado | Pendiente |
| T20 | Histéresis probada con Thing simulado | No demuestra aplicación física del bloqueo | Ejecutar ciclo completo en ESP32 físico | Pendiente |
| RF16 | Portal implementado y 7/7 pruebas funcionales físicas reportadas; no se adjuntaron registros de esa campaña | Los resultados adicionales y el comportamiento ante credenciales incorrectas siguen sin evidenciarse | Conservar registros disponibles y verificar T23 y tiempos | Parcial: documentación complementaria pendiente |
| RF17–RF18 | Dashboard y capturas disponibles, sin correlación completa con prototipo ni medición de frescura | No permite confirmar exactitud ni actualización máxima | Correlacionar registros, revisar permisos y ejecutar T25–T27 | Parcial |
| RNF estabilidad | No existe registro de 30 minutos continuos | No permite declarar estabilidad | Ejecutar T24 | Pendiente |
| RNF seguridad | IAM/IoT policies no tienen revisión final adjunta | No permite declarar mínimo privilegio | Ejecutar T28 y versionar políticas sanitizadas | Pendiente |

# 5. Resultados y Análisis

## 5.1 Resultados funcionales

| Área | Resultado documentado | Alcance y limitación |
|---|---|---|
| IR1 y apertura | Funcionamiento físico observado; T01 y T02 aprobadas según evidencias del equipo | No hay medición temporal de respuesta ni campaña completa de 10 repeticiones registrada en esta versión |
| Modos | Demostración de modo MANUAL/AUTO descrita | T03 parcial |
| IR2 y cierre | Lógica diseñada para priorizar obstáculo durante el cierre | T05–T06 pendientes de evidencia formal |
| Llenado | HC-SR04 produce una estimación basada en distancia | Calibración y error no medidos; T08–T09 pendientes |
| MQTT y Shadow | Conexión y sincronización observadas en el Thing físico | T11–T12 parciales; falta correlación de solicitud, aplicación y reporte |
| Alexa | Consultas y comandos descritos para el Thing vinculado | T17–T19 parciales; aislamiento multiusuario no demostrado completamente |
| Rules, Lambda y DynamoDB | Tres reglas y tres funciones Lambda documentadas | T13–T14 parciales; faltan invocaciones y muestras completas correlacionadas |
| Integridad y latencia | 100/100 mensajes y 10/10 mensajes encontrados en pruebas cloud simuladas | No equivale a validación extremo a extremo del ESP32 físico |
| Histéresis | Secuencia 95/85/80 documentada con Thing simulado | Falta ciclo físico |
| WiFiManager | Portal implementado; el equipo reporta 7/7 pruebas físicas funcionales satisfactorias | Sin capturas adjuntas de la campaña; T23 y tiempos siguen pendientes |
| Dashboard | Streamlit y Boto3 implementados; existen capturas de filtros, indicadores e historial | RF17–RF18 y T25–T27 requieren correlación, permisos y medición de frescura |

## 5.2 Análisis Edge / Nube

La separación Edge/Nube responde a los requisitos de tiempo y conectividad. IR1, IR2, la temporización y el servo se controlan localmente para que la tapa pueda operar sin depender de Internet. AWS gestiona la identidad del usuario, Alexa, Device Shadow, reglas, procesamiento de capacidad e histórico.

La histéresis evita cambios repetidos alrededor del umbral. Con un umbral de 90 %, la secuencia simulada documentada solicitó bloqueo al 95 %, conservó el estado dentro de la banda al 85 % y solicitó desbloqueo al 80 %. Esta prueba se realizó con Thing simulado; no acredita todavía que el ESP32 físico reciba y aplique correctamente ambos cambios.

La operación Edge puede continuar durante una desconexión, pero el firmware documentado utiliza QoS 0 y una cola de eventos finita en RAM. Por ello, no se garantiza la entrega de todos los eventos si la desconexión supera la capacidad de la cola o el dispositivo se reinicia. Además, los eventos publicados en un topic separado no actualizan inmediatamente el Shadow.

## 5.3 Almacenamiento y actualidad de reportes

Los resultados disponibles son independientes:

- 100/100 mensajes de telemetría simulada encontrados en DynamoDB.
- 10/10 mensajes de una prueba de latencia simulada, con media de 0,326 s y máximo de 1,135 s.
- 118 eventos consultados y clasificados por origen.
- 110 registros reales del Thing físico, con mediana de intervalo de 30,01 s.

Estos datos no deben combinarse como si procedieran de una misma ejecución. Tampoco demuestran por sí solos la integridad completa del sistema, estabilidad de 30 minutos o actualidad de un dashboard. La latencia del dashboard debe medirse desde que el registro está disponible en DynamoDB hasta que aparece en el reporte.

## 5.4 Indicadores del dashboard

Los indicadores implementados incluyen último nivel, tendencia, conteos, eventos por origen y alertas indicativas. El historial muestra eventos de apertura/cierre cuando existen; no se ha implementado un indicador agregado específico de calidad de datos.

**Resultado gráfico:** una captura muestra 1.058 registros, de los cuales 356 son telemetrías y 702 eventos, para el Thing y periodo indicados en la imagen. Este dato describe la vista capturada; aún debe correlacionarse con los registros de origen y el prototipo. RF17–RF18 requieren validación adicional.

## 5.5 Estimación de coste

La Práctica 4 manejó una proyección preliminar de aproximadamente **0,55 USD/mes** para los servicios AWS considerados en ese momento. Es una estimación previa, no una factura ni un costo definitivo del Proyecto Final. No incluye una verificación de cargos reales ni un cálculo completo de la nueva capa de reportes.

Para cerrar RNF18 se debe recalcular con región `us-east-2` (si sigue siendo la región desplegada), número de mensajes, conexiones, invocaciones Lambda, lecturas/escrituras DynamoDB, almacenamiento, retención, frecuencia de actualización del dashboard y herramienta de reportes. El cálculo debe guardar las tarifas y fecha de consulta. Mientras no exista ese desglose, el costo final se considera **pendiente de verificación**.

# 6. Atención de observaciones de la Práctica 4 (RF19)

El plan `test/Pruebas.md` identifica T30 como revisión de observaciones de MGR, pero no contiene el listado original de observaciones individuales del docente. La sección 3.7 registra acciones del equipo; no demuestra que cada una corresponda a una observación concreta.

| Observación original | Acción o justificación | Evidencia | Estado |
|---|---|---|---|
| Listado individual de la revisión de Práctica 4 | Recuperar el listado original y registrar cada observación con su acción o justificación | T30 en `test/Pruebas.md`; fuente original aún no disponible | Pendiente |

# 7. Conclusiones

1. El diseño del basurero inteligente separa correctamente las funciones inmediatas del Edge de los servicios que requieren coordinación y almacenamiento en la nube. IR1, IR2, el temporizador y el servo se controlan localmente; AWS gestiona Shadow, Alexa, reglas, procesamiento e histórico.

2. La arquitectura documentada utiliza tres reglas AWS IoT y funciones Lambda con responsabilidades diferenciadas: backend de Alexa, almacenamiento y control de capacidad. DynamoDB conserva vinculaciones e historial, pero el modelo físico de claves, índices y TTL debe quedar documentado desde la configuración desplegada para asegurar que las consultas de reportes correspondan a los patrones de acceso reales.

3. Las pruebas cloud de Thing02 simulado obtuvieron 100/100 registros en la muestra de integridad y 10/10 mensajes encontrados en la prueba de latencia, con máximo de 1,135 s. Estos valores demuestran el resultado observado en las condiciones simuladas, no el rendimiento extremo a extremo del ESP32 físico.

4. La muestra de 110 registros reales de Thing01 presentó una mediana de intervalo de 30,01 s. Además, se consultaron 118 eventos clasificados por origen. Estos datos son útiles como evidencia parcial de telemetría e historial, pero no demuestran por sí solos estabilidad prolongada, integridad total ni actualidad de los reportes.

5. El porcentaje de llenado y el estado de la tapa deben interpretarse como estimaciones. La calibración del HC-SR04, la realimentación física del servo, la respuesta Edge, la reconexión y el comportamiento ante pérdida de red requieren mediciones controladas para declarar su cumplimiento.

6. El portal RF16 está implementado y el equipo reporta 7/7 pruebas físicas funcionales satisfactorias; faltan registros adjuntos y validar estabilidad y tiempos. Para RF17–RF18 existen código y capturas del dashboard; faltan correlación con datos físicos, permisos y medición de frescura. RF19 requiere recuperar las observaciones originales y trazar su atención.

7. El resultado final debe evaluarse con evidencia del prototipo físico, configuración AWS y reportes reales. Las simulaciones son útiles para probar servicios cloud, pero no reemplazan la validación del sistema completo.

# 8. Recomendaciones

1. Completar la calibración del HC-SR04 con distancias de referencia en vacío, nivel intermedio y lleno; registrar diez lecturas por nivel, calcular el error en puntos porcentuales y ajustar los límites de conversión.

2. Conciliar la Lambda desplegada con el código versionado, que aún no copia explícitamente `messageId`; después repetir la prueba desde el ESP32 físico y cruzar los IDs publicados y almacenados, incluyendo faltantes y duplicados.

3. Medir por separado el tiempo IR1 → movimiento físico, el tiempo de actualización de capacidad en nube y el tiempo DynamoDB → dashboard. Realizar al menos diez repeticiones e informar media y máximo.

4. Conservar registros de las pruebas funcionales reportadas del portal y verificar el caso de credenciales incorrectas, el tiempo de configuración y la estabilidad prolongada. No depender de reflashear el firmware para cambiar de red.

5. Documentar el esquema real de DynamoDB y diseñar las consultas del reporte a partir de sus claves e índices. Evitar `Scan` innecesarios si la tabla puede consultarse por Thing y rango temporal mediante `Query`.

6. Mantener el acceso del dashboard en solo lectura y no incluir credenciales AWS en scripts, notebooks, archivos de configuración o el repositorio.

7. Revisar la persistencia de parámetros cloud y la cola de eventos. Si el histórico debe conservarse durante interrupciones, implementar almacenamiento local temporal y reenvío controlado tras reconexión.

8. Contrastar la conexión del divisor ECHO y los niveles lógicos con el montaje físico. Si es necesario, añadir una fotografía de detalle de la alimentación del servo y el GND común.

9. Para una aplicación real, utilizar los indicadores de llenado y tendencia para priorizar el vaciado, planificar recorridos de recolección y detectar basureros que dejan de reportar. Estas decisiones deben basarse en datos suficientes y en un umbral calibrado.

10. Revisar el informe entre todos los integrantes. Cada integrante debe poder explicar el firmware, la red, el Shadow, las Rules, las Lambdas, DynamoDB, Alexa, los reportes y las pruebas, además de conocer las limitaciones que aún permanecen.

---

# 9. Anexos y Evidencias

## 9.1 Registro de evidencias

### Evidencias existentes en el repositorio

Las rutas siguientes son relativas a este informe. Su presencia no demuestra por sí sola todas las pruebas pendientes; el alcance de cada evidencia se describe en la sección 4.

| Evidencia | Archivos existentes | Alcance |
|---|---|---|
| Registros del prototipo | [T01: monitor serie](../test/evidencias/T01-monitor-serie.md) y [T02: monitor serie](../test/evidencias/T02-monitor-serie.md) | Detección y apertura observadas, con las limitaciones de la matriz |
| Maqueta y conexiones | [Vista en perspectiva](<Maqueta%20Persp.jpeg>), [vista superior](<Maqueta%20Sup.jpeg>) y [esquema actualizado](Diagrama_Conexiones_BasureroInteligente.jpeg) | Montaje informado como funcional; el divisor está corregido en el esquema y los detalles eléctricos requieren contraste físico |
| IoT Core y Shadow | [Things](aws/evidencias/iot-core/01-things.png), [reglas](aws/evidencias/iot-core/02-reglas-iot.png) y [Shadow](aws/evidencias/iot-core/03-device-shadow.png) | Capturas históricas; verificar configuración actual en AWS |
| Lambda y DynamoDB | [Funciones Lambda](aws/evidencias/lambda/01-funciones-lambda.png), [disparadores de almacenamiento](aws/evidencias/lambda/02-disparadores-almacenamiento.png), [tablas](aws/evidencias/dynamodb/01-tablas.png) e [historial](aws/evidencias/dynamodb/02-historial.png) | Recursos y registros observados, sin correlación completa extremo a extremo |
| Alexa y Multi-Thing | [Prueba de voz](aws/evidencias/alexa/02-prueba-voz.png), [vinculaciones](aws/evidencias/multithing/01-vinculaciones.png) y [Shadow del Thing simulado](aws/evidencias/multithing/03-shadow-thing02.png) | Evidencia parcial; no demuestra dos cuentas reales ni dos dispositivos físicos |
| Integridad y latencia simuladas | [Muestra de integridad](aws/evidencias/mediciones/prueba_integridad_100.json), [resultado de integridad](aws/evidencias/mediciones/resultado_integridad_100.json) y [resultado de latencia](aws/evidencias/mediciones/resultado_latencia_10.json) | Ejecuciones independientes con Thing simulado y QoS 1 |
| Dashboard | [Vista general](../dashboard_basurero/evidencias/01_dashboard_general.png), [eventos por origen](../dashboard_basurero/evidencias/02_eventos_por_origen.png) e [historial con identificadores](../dashboard_basurero/evidencias/03_historial_messageid.png) | Capturas de una ejecución; no prueban procedencia física ni integridad completa |

### Carpetas propuestas para evidencias pendientes

Las siguientes rutas son destinos sugeridos y no se presentan como carpetas o evidencias ya existentes.

| ID | Evidencia requerida | Contenido | Ruta recomendada |
|---|---|---|---|
| E01 | Detalles del montaje | Fotografía de detalle de conexiones que permita verificar divisor ECHO, alimentación y GND común | `docs/evidence/hardware/` |
| E02 | Demo física | Video de apertura, cierre, obstáculo y llenado | `docs/evidence/videos/` |
| E03 | Portal WiFiManager | Video/capturas de AP, configuración, persistencia y reapertura | `docs/evidence/wifi/` |
| E04 | Monitor serie | Logs con lecturas, conexión y cambios de estado | `docs/evidence/logs/` |
| E05 | Shadow físico | JSON/captura de `desired` y `reported` | `docs/evidence/aws/shadow/` |
| E06 | Rules y Lambda | SQL, configuración y logs CloudWatch | `docs/evidence/aws/rules-lambda/` |
| E07 | DynamoDB | Esquema de tablas y exportación sanitizada | `docs/evidence/aws/dynamodb/` |
| E08 | Alexa | Modelo de interacción y pruebas del simulador Test | `docs/evidence/alexa/` |
| E09 | Reportes | Capturas con datos reales, Thing y fechas visibles | `reports/evidence/` |
| E10 | Integridad | Logs de IDs publicados y registros DynamoDB cruzados | `tests/evidence/integrity/` |
| E11 | Mediciones RNF | CSV con repeticiones, media y máximo | `tests/results/` |
| E12 | Seguridad | Policies/roles IAM efectivos sanitizados | `docs/evidence/security/` |

Los archivos deben abrirse desde el repositorio antes de entregar. No basta con mencionar una carpeta de Drive ni con afirmar que existe un video.

# 10. Registro de modificaciones del informe

Las siguientes son actualizaciones documentales de esta intervención; no se atribuyen a compañeros ni a commits anteriores.

| Fecha | Sección | Modificación realizada | Justificación |
|---|---|---|---|
| 2026-12-09 | Resumen y §1 | Actualización del alcance, componentes y estado RF16–RF19 | Distinguir implementación, evidencia y pendientes |
| 2026-12-09 | §§2.1–2.4 | Actualización de bloques, arquitectura, conexiones y clases Mermaid | Reflejar FreeRTOS, LED y métodos reales |
| 2026-12-09 | §§2.7–2.12 | Precisión de portal propuesto, Shadow, Rules, Alexa, datos y dashboard | Alinear el informe con el código y señalar límites de AWS |
| 2026-12-09 | §§3–5 | Actualización de intervalos, implementación, pruebas y resultados | Distinguir configuración de mediciones y evidencia física de simulada |
| 2026-12-09 | §§6–9 | Incorporación de RF19 y corrección de numeración | Preservar trazabilidad y consistencia de la estructura |
| 2026-12-09 | §2.12 | Inclusión de tres capturas existentes del dashboard | Documentar evidencia gráfica con rutas relativas |
| 2026-12-09 | RF3, RF17, §§2.5–2.6, 3.1 y 9.1 | Corrección de secuencias, estado de validación, funciones, histéresis y referencias de evidencias | Resolver observaciones de la revisión de calidad sin atribuir pruebas no realizadas |
| 2026-12-09 | §§1.2, 2.1, 2.3, 8 y 9.1 | Incorporación del esquema actualizado y fotografías de la maqueta; registro de la discrepancia visual del divisor ECHO | Documentar el montaje aportado por el equipo y conservar la trazabilidad de los detalles por aclarar |
| 2026-12-09 | §§2.3, 8 y 9.1 | Actualización tras la corrección del trazado del divisor ECHO | Reflejar el esquema corregido y distinguirlo de la verificación física pendiente |
| 2026-12-09 | RF16, §§1–4, 5, 7–8 y 10 | Actualización de `BinNetworkManager`, diagramas y siete pruebas físicas reportadas | Reflejar la implementación del portal y distinguir el reporte del equipo de la estabilidad y las latencias aún no medidas |

**Diagramas actualizados:** bloques, arquitectura Edge–Cloud, clases, secuencia de arranque y recuperación del portal Wi-Fi y flujo de datos del dashboard. El diagrama de divisor de tensión se conserva.

**Diagramas nuevos:** el antiguo flujo propuesto de red se sustituyó por un diagrama de secuencia de la implementación RF16; no representa una tarea FreeRTOS adicional.

**Evidencias incorporadas:** tres capturas de `dashboard_basurero/evidencias/`, conservando las evidencias anteriores físicas y simuladas.

**Inconsistencias corregidas:** intervalos actuales de medición, telemetría y `reported`; existencia del dashboard; métodos de clases; estado del portal; y nombres de sensores reportados en Shadow. La discrepancia entre `messageId` visible y la Lambda versionada queda documentada, no resuelta por esta edición.

**Pendientes:** registros complementarios de las pruebas RF16 reportadas, credenciales incorrectas, estabilidad prolongada y mediciones temporales; conciliación con AWS y prueba de integridad por ID; contraste de los detalles eléctricos con el montaje físico; validación física y de frescura del dashboard; dos cuentas Alexa reales; y recuperación de las observaciones originales para RF19.
