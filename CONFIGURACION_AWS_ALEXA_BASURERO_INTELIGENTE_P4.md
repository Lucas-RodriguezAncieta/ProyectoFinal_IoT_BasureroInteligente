# Configuración de AWS, Alexa y Multi-Thing — Basurero Inteligente

> **Proyecto J-IOT / SIS-234 · Práctica 4**  
> **Fecha de actualización:** 21 de noviembre de 2026  
> **Alcance:** trabajo de configuración e integración en la nube: AWS IoT Core, Device Shadow, MQTT, IoT Rules, AWS Lambda, DynamoDB, permisos IAM y Alexa. Incluye la interacción con el ESP32, pero **no pretende reemplazar la documentación completa del firmware ni del circuito**.  
> **Entrega de la práctica según el enunciado:** 24 de noviembre de 2026, 17:45.

## 0. Cómo leer este documento y grado de verificación

Este documento integra:

- El enunciado `Práctica_4.md` (requisitos del docente).
- El historial de configuración y de pruebas realizadas durante el proyecto.
- El archivo `Texto pegado.txt`, una versión del código Python de `basurero_alexa` facilitada durante la conversación.
- El archivo `BasureroP4IoTPolicy.json`, una plantilla de la política IoT del dispositivo.
- El contexto anterior `CONTEXTO_COMPLETO_JIOT_PRACTICAS_3_Y_4.md`, que contiene propuestas y decisiones históricas.

**Convención usada aquí:**

- **Confirmado:** se creó, guardó o probó y se comunicó un resultado concreto durante las sesiones.
- **Configurado / según las sesiones:** nombre o comportamiento acordado y utilizado, aunque no se dispone aquí de un export completo y reciente de ese recurso.
- **Ejemplo:** JSON, política o evento ilustrativo; puede requerir adecuarse al formato exacto del código actualmente desplegado.
- **Pendiente:** aún falta una prueba formal, una captura o consultar el estado actual del recurso.

**Advertencia sobre versión de código:** el archivo `Texto pegado.txt` contiene el backend de Alexa **antes** de añadir `ConsultarBloqueoIntent`. Después se añadió ese bloque, se hizo *Deploy* de Lambda, se creó el intent en Alexa, se recompiló la Skill y Alexa respondió correctamente «no está bloqueado». Por tanto, el código adjunto no equivale exactamente a la última versión desplegada. **No sustituir la Lambda desplegada por ese archivo antiguo sin agregar la nueva consulta.**

---

## 1. Resumen ejecutivo: qué construimos

El sistema controla un **basurero inteligente** mediante un ESP32, sensores IR, sensor ultrasónico y un servomotor. El ESP32 se comunica con AWS IoT Core por **MQTT sobre TLS**, sincroniza su estado con un **Device Shadow clásico** y publica telemetría y eventos.

Por otro lado, una única **Skill de Alexa** sirve a varios usuarios: la Lambda de Alexa consulta una tabla DynamoDB para saber qué Thing corresponde a cada `userId`; después lee o modifica el Shadow **de ese Thing**, no un dispositivo fijo. La información histórica se almacena por separado en otra tabla DynamoDB. Una Lambda adicional ejecuta la lógica cloud de bloqueo por capacidad con histéresis.

**Inventario principal confirmado:**

| Servicio | Recurso | Propósito |
|---|---|---|
| AWS IoT Core | `basurero-grupo3-01` | Thing del ESP32 físico |
| AWS IoT Core | `basurero-grupo3-02` | Segundo Thing simulado, para validar Multi-Thing |
| Device Shadow | Shadow sin nombre (clásico) por Thing | Estado deseado, reportado y diferencias |
| IoT Rule | `basurero_regla_telemetria` | Telemetría MQTT → almacenamiento |
| IoT Rule | `basurero_regla_eventos` | Eventos MQTT → almacenamiento |
| IoT Rule | `basurero_regla_capacidad` | Telemetría de llenado → lógica cloud |
| Lambda | `basurero_almacenamiento` | Validar y guardar telemetría y eventos |
| Lambda | `basurero_control_capacidad` | Aplicar histéresis y actualizar Shadow |
| Lambda | `basurero_alexa` | Backend de voz, vinculación y control |
| DynamoDB | `basurero_usuarios` | Usuario de Alexa → Thing; contadores de comandos |
| DynamoDB | `basurero_historial` | Histórico de mediciones y eventos por Thing |
| Alexa Developer Console | Skill `Basurero Inteligente` | Interfaz de voz en español México |
| Política AWS IoT | `BasureroP4IoTPolicy` | Permisos MQTT del ESP32 físico |
| IAM | `BasureroControlCapacidadRole` y política asociada | Permitir acceso a los Shadows de los dos Things |

### 1.1. Identificadores y parámetros del entorno

| Parámetro | Valor usado |
|---|---|
| Región AWS | `us-east-2` (Ohio) |
| ID de cuenta AWS | `243809381986` |
| Endpoint AWS IoT Data-ATS | `a1z8p2mejgol72-ats.iot.us-east-2.amazonaws.com` |
| Endpoint HTTPS de IoT Data | `https://a1z8p2mejgol72-ats.iot.us-east-2.amazonaws.com` |
| Skill ID | `amzn1.ask.skill.45cc9bbe-d6bd-4d10-bc69-31cdeda23d95` |
| ARN de Lambda Alexa | `arn:aws:lambda:us-east-2:243809381986:function:basurero_alexa` |
| Nombre de invocación | `basurero inteligente` |
| Idioma de la Skill | `es-MX` |
| Runtime utilizado para las Lambdas | Python 3.12 |

El **Account ID no es una contraseña** y no permite por sí solo iniciar sesión. El **Skill ID** identifica la habilidad de Alexa y el **ARN** identifica el destino Lambda. El endpoint IoT no es una clave privada.

---

## 2. Arquitectura completa y responsabilidad de cada parte

```mermaid
flowchart LR
    U[Usuario / simulador Alexa] --> SK[Skill Basurero Inteligente]
    SK --> LA[Lambda basurero_alexa]
    LA <--> DU[(DynamoDB basurero_usuarios)]
    LA -->|Get/UpdateThingShadow| SH[Shadow clásico por Thing]

    ESP[ESP32 + IR1 + IR2 + HC-SR04 + SG90] <-->|MQTT sobre TLS: Shadow| SH
    ESP -->|basurero/THING/telemetria| MT[Broker MQTT IoT Core]
    ESP -->|basurero/THING/eventos| MT
    MT --> RT[IoT Rule telemetria]
    MT --> RE[IoT Rule eventos]
    MT --> RC[IoT Rule capacidad]
    RT --> LS[Lambda basurero_almacenamiento]
    RE --> LS
    LS --> DH[(DynamoDB basurero_historial)]
    RC --> LC[Lambda basurero_control_capacidad]
    LC -->|Get/UpdateThingShadow: desired.capacityLock| SH
```

### 2.1. La diferencia entre control por voz y recolección de datos

- **Camino de voz y configuración:** usuario → Skill → Lambda `basurero_alexa` → DynamoDB de vínculos → Shadow correcto → ESP32. No se manda una orden de servo directamente desde Alexa al microcontrolador.
- **Camino de consulta:** usuario → Skill → Lambda `basurero_alexa` → DynamoDB de vínculos → **`reported`** del Shadow → texto/respuesta de Alexa.
- **Camino de mediciones:** ESP32 → tópico MQTT `telemetria` → regla IoT → Lambda de almacenamiento → DynamoDB histórico.
- **Camino de eventos:** ESP32 → tópico MQTT `eventos` → regla IoT → la **misma** Lambda de almacenamiento → DynamoDB histórico.
- **Camino de bloqueo en nube:** telemetría MQTT → regla de capacidad → Lambda de capacidad → **`desired.capacityLock`** del Shadow → delta MQTT → firmware ESP32.

**Distinción crucial:** IoT Core actúa como broker y servicio de Shadow; las reglas no son el servicio que ejecuta la lógica Python. Las reglas detectan/transforman mensajes mediante SQL y disparan Lambdas.

### 2.2. Por qué existen tres Lambdas y no una sola

| Lambda | Una responsabilidad principal | Disparador | Qué modifica o lee |
|---|---|---|---|
| `basurero_alexa` | Atender solicitudes de Alexa y dirigirlas al Thing vinculado | Solicitud de Alexa Skills Kit | DynamoDB `basurero_usuarios`; Shadow `desired` y `reported` |
| `basurero_almacenamiento` | Validar, enriquecer y persistir información | Reglas de telemetría y eventos | DynamoDB `basurero_historial` |
| `basurero_control_capacidad` | Aplicar política automática de bloqueo 90/80 | Regla de capacidad | Leer Shadow, actualizar `desired.capacityLock` |

**Razones técnicas:** separación de responsabilidades, errores aislados, pruebas independientes, permisos mínimos distintos, mantenimiento más sencillo y explicación más clara ante el docente. Dos reglas distintas pueden invocar **la misma Lambda de almacenamiento** porque ambas realizan una responsabilidad común: persistir datos. La regla de capacidad invoca otra función porque su trabajo es **decidir y actuar**, no guardar histórico.

---

## 3. Things creados y diferencia entre dispositivo físico y simulado

### 3.1. `basurero-grupo3-01` — ESP32 físico

- Tiene ESP32 con conexión WiFi y cliente MQTT/TLS.
- Usa certificado de dispositivo, su clave privada y una política AWS IoT asociada (**nunca publicar estos archivos**).
- Sincroniza un Shadow clásico.
- Recibe cambios del Shadow, controla el SG90 y reporta lecturas y estados reales/estimados.
- Publica tópicos personalizados de telemetría y eventos.
- Se demostró control físico desde Alexa y recepción/confirmación de Shadow desde el monitor serial.

### 3.2. `basurero-grupo3-02` — Thing simulado

- Fue creado en AWS IoT Core como segundo Thing.
- Durante la creación se eligió **saltar la generación de certificado**, ya que no tiene ESP32 ni cliente MQTT físico.
- Cuenta con Shadow clásico creado mediante pruebas en la consola.
- Se asignó inicialmente un **35 % de llenado simulado** en `reported.fillPercent`.
- Permite probar consulta y modificación por una segunda identidad de usuario, sin alterar el ESP32 del Thing 01.
- Se enviaron telemetrías simuladas de **95 %, 85 % y 80 %** al tópico del Thing 02 para verificar reglas, capacidad e historial.

**No confundir:** crear un Thing en la consola **no** crea automáticamente un segundo ESP32 real, una sesión MQTT de firmware ni eventos físicos. El segundo Thing es válido para comprobar el enrutamiento cloud, pero la demostración de dos usuarios reales y dos dispositivos físicos sería una prueba adicional.

---

## 4. Device Shadow: estructura, significado y sincronización

Cada Thing mantiene su propio **Shadow clásico**. Es un documento JSON que permite sincronización incluso cuando el dispositivo está temporalmente desconectado.

| Sección | Quién la escribe normalmente | Significado |
|---|---|---|
| `state.desired` | Lambda de Alexa / Lambda de capacidad | Configuración u orden solicitada |
| `state.reported` | ESP32 (o simulador en el Thing 02) | Último estado confirmado o declarado por dispositivo |
| `state.delta` | AWS IoT Core (derivada) | Diferencia entre `desired` y `reported` |

### 4.1. Atributos del Shadow

| Atributo | Tipo | Ejemplos | Para qué sirve |
|---|---|---|---|
| `mode` | String | `AUTOMATICO`, `MANUAL` | Seleccionar comportamiento del firmware |
| `fillAlertThreshold` | Número | `90`, `95` | Umbral configurable de bloqueo por llenado |
| `autoCloseSeconds` | Número | `5`, `8` | Segundos para cierre automático |
| `capacityLock` | Boolean | `true`, `false` | Solicitud/confirmación de bloqueo por capacidad |
| `fillPercent` | Número | `35`, `65.8`, `100` | Nivel porcentual de llenado estimado |
| `distanceCm` | Número | `13.5`, `22` | Lectura ultrasónica en centímetros |
| `lidState` | String | `abierta`, `cerrada`, `abriendo`, `cerrando` | Estado **estimado** de la tapa |
| `irFrontDetected` | Boolean | `true`, `false` | IR1: presencia frente al basurero |
| `irObstacleDetected` | Boolean | `true`, `false` | IR2: posible obstáculo durante el cierre |
| `command` | Objeto | `{id,action,origin}` | Orden puntual de abrir/cerrar con identificador |
| `welcome` | String | `aws-iot` | Campo de inicialización/ejemplo, sin papel central en el control |

Los parámetros `mode`, `fillAlertThreshold` y `autoCloseSeconds` se solicitan en `desired` y el ESP32 debe confirmarlos en `reported`. Los campos de sensor y estado suelen publicarse en `reported`. El comando `command` es transitorio y debe consumirse/limpiarse según la implementación de firmware.

### 4.2. Ejemplo de estado simulado para Thing 02

```json
{
  "state": {
    "desired": {
      "mode": "AUTOMATICO",
      "fillAlertThreshold": 90,
      "autoCloseSeconds": 5,
      "capacityLock": false
    },
    "reported": {
      "mode": "AUTOMATICO",
      "fillAlertThreshold": 90,
      "autoCloseSeconds": 5,
      "capacityLock": false,
      "fillPercent": 35,
      "distanceCm": 22,
      "lidState": "cerrada",
      "irFrontDetected": false,
      "irObstacleDetected": false
    }
  }
}
```

### 4.3. Ejemplo de orden de apertura por voz

La Lambda `basurero_alexa` escribe en el Shadow del Thing resuelto:

```json
{
  "state": {
    "desired": {
      "command": {
        "id": 1795244201,
        "action": "abrir",
        "origin": "voz"
      }
    }
  }
}
```

El `id` es **ilustrativo**, no el último identificador real. Su finalidad es distinguir órdenes nuevas de otras que ya se procesaron. El ESP32 atiende la orden y reporta después el estado resultante. Alexa responde «he enviado la orden»; **no equivale a confirmar que la tapa ya se movió**.

### 4.4. Ejemplo de delta pendiente en Thing 02

Al activar el bloqueo en el Thing simulado apareció:

```json
{
  "state": {
    "desired": {"capacityLock": true},
    "reported": {"capacityLock": false},
    "delta": {"capacityLock": true}
  }
}
```

Esto es normal en el simulador: no tiene firmware para confirmar el estado solicitado. En el Thing físico, el ESP32 debería recibir el delta, aplicar lo permitido y actualizar `reported`.

### 4.5. Tópicos reservados del Shadow clásico

Para un Thing `NOMBRE_THING`:

```text
$aws/things/NOMBRE_THING/shadow/get
$aws/things/NOMBRE_THING/shadow/get/accepted
$aws/things/NOMBRE_THING/shadow/get/rejected
$aws/things/NOMBRE_THING/shadow/update
$aws/things/NOMBRE_THING/shadow/update/accepted
$aws/things/NOMBRE_THING/shadow/update/rejected
$aws/things/NOMBRE_THING/shadow/update/delta
```

- El ESP32 puede pedir el Shadow con `/get` y recibe estado con `/get/accepted`.
- Puede publicar `reported` mediante `/update` y escuchar `/update/accepted` o `/update/rejected`.
- Escucha `/update/delta` para aplicar diferencias de configuración/comandos.
- **`$aws/...` es un tópico reservado**: no se debe sustituir por un tópico de telemetría propio.

---

## 5. MQTT y enrutamiento de mensajes: tópicos, reglas y destinos

### 5.1. Tópicos personalizados

```text
basurero/<thingName>/telemetria
basurero/<thingName>/eventos
```

Ejemplos:

```text
basurero/basurero-grupo3-01/telemetria
basurero/basurero-grupo3-01/eventos
basurero/basurero-grupo3-02/telemetria
basurero/basurero-grupo3-02/eventos
```

El `+` en una suscripción o cláusula `FROM` es un **comodín de un nivel de tópico**. Por eso `basurero/+/telemetria` recoge mensajes de Thing 01 y Thing 02 sin crear otra regla.

Para la ruta `basurero/basurero-grupo3-02/telemetria`:

- `topic(1)` = `basurero`
- **`topic(2)` = `basurero-grupo3-02`**
- `topic(3)` = `telemetria`

Esta función permite insertar el nombre correcto del Thing en el evento entregado a Lambda: **no se fija el nombre del Thing dentro de la regla**.

### 5.2. Las tres reglas de AWS IoT Core

#### Regla A — `basurero_regla_telemetria`

**Objetivo:** procesar cada publicación de telemetría y mandarla a `basurero_almacenamiento`.

**SQL configurado:**

```sql
SELECT *,
       topic(2) AS thingName,
       'TELEMETRIA' AS recordType,
       timestamp() AS receivedAt
FROM 'basurero/+/telemetria'
```

- `SELECT *`: conserva los campos publicados por el dispositivo.
- `topic(2) AS thingName`: identifica desde qué dispositivo vino el mensaje.
- `'TELEMETRIA' AS recordType`: etiqueta de tipo de registro.
- `timestamp() AS receivedAt`: marca de tiempo de procesamiento de la regla (en milisegundos de época Unix).
- **Acción:** invoca Lambda `basurero_almacenamiento`.

#### Regla B — `basurero_regla_eventos`

**Objetivo:** almacenar cambios de estado del actuador (apertura/cierre y otros eventos pertinentes) y su origen.

**SQL configurado:**

```sql
SELECT *,
       topic(2) AS thingName,
       'EVENTO' AS recordType,
       timestamp() AS receivedAt
FROM 'basurero/+/eventos'
```

- Conserva la carga del evento: acción, estado, origen, IDs si fueron publicados.
- Añade `thingName`, `recordType='EVENTO'` y `receivedAt`.
- **Acción:** invoca **la misma** Lambda `basurero_almacenamiento`.

**Importante:** los eventos deben representar cambios relevantes, no duplicar el evento de apertura/cierre en cada *heartbeat*. El campo `origin` puede valer `edge`, `voz` o `nube` cuando corresponda realmente.

#### Regla C — `basurero_regla_capacidad`

**Objetivo:** ejecutar la lógica automática de bloqueo en la Nube cuando llega un porcentaje de llenado válido en la estructura del mensaje.

**SQL configurado:**

```sql
SELECT topic(2) AS thingName,
       fillPercent
FROM 'basurero/+/telemetria'
WHERE NOT isUndefined(fillPercent)
```

- Se dispara con mensajes en el tópico de telemetría de **cualquier Thing**.
- El filtro evita invocar esta Lambda si no existe `fillPercent`.
- **Acción:** invoca Lambda `basurero_control_capacidad`.
- La Lambda valida/decide y modifica `desired.capacityLock` del Shadow del Thing indicado.

**Cuidado:** `NOT isUndefined(fillPercent)` solo verifica la **presencia** del campo, no sustituye la validación del tipo/rango dentro del código de Lambda. La validación profunda es una responsabilidad de las funciones.

### 5.3. Qué sucede cuando llega una sola telemetría

```mermaid
sequenceDiagram
    participant E as ESP32 / Simulador MQTT
    participant I as AWS IoT Core
    participant RT as Regla telemetría
    participant RC as Regla capacidad
    participant LS as Lambda almacenamiento
    participant LC as Lambda capacidad
    participant DB as DynamoDB historial
    participant SH as Shadow del Thing
    E->>I: Publica basurero/THING/telemetria
    par Almacenamiento
        I->>RT: Coincidencia con basurero/+/telemetria
        RT->>LS: Mensaje + thingName + recordType + receivedAt
        LS->>DB: PutItem validado
    and Lógica cloud
        I->>RC: Coincidencia con basurero/+/telemetria
        RC->>LC: thingName + fillPercent
        LC->>SH: Lee y, si corresponde, actualiza desired.capacityLock
    end
```

**Una sola publicación puede activar dos reglas al mismo tiempo.** Sus ejecuciones son independientes y no se debe asumir que una termina antes que la otra. En cambio, una publicación al tópico `/eventos` activa la regla de eventos (no necesariamente la de capacidad).

### 5.4. Ejemplo de telemetría MQTT

```json
{
  "fillPercent": 80,
  "distanceCm": 7,
  "mode": "AUTOMATICO",
  "lidState": "cerrada",
  "irFrontDetected": false,
  "irObstacleDetected": false,
  "autoCloseSeconds": 5,
  "fillAlertThreshold": 90
}
```

La ruta MQTT aporta el `thingName`, por eso este atributo puede no estar en el JSON original. Las reglas lo agregan antes de invocar Lambda.

### 5.5. Ejemplo de evento MQTT

```json
{
  "action": "abrir",
  "lidState": "abierta",
  "origin": "voz",
  "commandId": 123456,
  "mode": "MANUAL"
}
```

Este JSON es **ilustrativo**. Se debe contrastar el formato y los nombres exactos del evento contra el firmware real y los elementos persistidos en DynamoDB.

---

## 6. AWS Lambda: explicación detallada de las tres funciones

### 6.1. `basurero_alexa` — backend de la Skill

**Runtime:** Python 3.12. **Handler:** `lambda_handler(event, context)` en el código inspeccionado. **Disparador:** Alexa Skills Kit. **Uso de SDK:** `boto3`.

Responsabilidades verificadas en el código y pruebas:

1. Recibir el JSON de Alexa: `request.type`, `request.intent.name`, `slots`, `session.user.userId`.
2. Verificar `applicationId` contra `SKILL_ID`, cuando esa variable está configurada.
3. Vincular o desvincular un usuario con un Thing usando código de emparejamiento.
4. Buscar en DynamoDB el `thingName` vinculado al `userId`.
5. Para abrir/cerrar: generar un identificador de comando y escribir `desired.command`.
6. Para cambiar modo, umbral o retardo: actualizar únicamente los campos pertinentes de `desired`.
7. Para consultar nivel, tapa, modo, umbral, retardo, sensores y bloqueo: leer `reported` del Shadow del Thing vinculado.
8. Generar la respuesta JSON con `outputSpeech.type='PlainText'`.
9. Devolver mensajes comprensibles ante usuario no vinculado, valores ausentes, errores de AWS o solicitudes no reconocidas.

**Funciones auxiliares de la versión de código revisada:**

| Función | Propósito |
|---|---|
| `speak(message)` | Construye respuesta Alexa `version=1.0`, `outputSpeech`, `shouldEndSession` |
| `get_user_id(event)` | Obtiene `userId` de `session.user` o `context.System.user` |
| `slot_value(intent, key)` | Extrae el valor reconocido de un slot |
| `normalize(text)` | Quita tildes y pasa a mayúsculas, para normalizar modo |
| `get_linked_thing(user_id)` | `GetItem` en `basurero_usuarios` |
| `pair_thing(user_id, intent)` | Valida código, verifica existencia con `DescribeThing`, guarda vínculo |
| `read_reported(thing)` | `GetThingShadow` y devuelve `state.reported` |
| `update_desired(thing, changes)` | `UpdateThingShadow` con cambios parciales de `state.desired` |
| `next_command_id(thing)` | `UpdateItem` atómico del contador persistente `#seq#<thing>` |
| `lambda_handler(event, context)` | Enruta intents y maneja errores |

#### Variables de entorno

| Variable | Valor / ejemplo | Significado |
|---|---|---|
| `TABLE_NAME` | `basurero_usuarios` | Tabla de vínculos y secuencia |
| `IOT_ENDPOINT` | `https://a1z8p2mejgol72-ats.iot.us-east-2.amazonaws.com` | Endpoint API IoT Data usado por `boto3` |
| `SKILL_ID` | `amzn1.ask.skill.45cc9bbe-d6bd-4d10-bc69-31cdeda23d95` | Identificación de la Skill permitida |
| `PAIRING_CODES_JSON` | `{"7314":"basurero-grupo3-01","8426":"basurero-grupo3-02"}` | Mapa de códigos a Things |

**Cambio Multi-Thing realizado:** inicialmente se usaba solo `7314` → Thing 01. Posteriormente se editó `PAIRING_CODES_JSON` para agregar `8426` → Thing 02 **sin modificar el código Python**. Esto funciona porque el código de emparejamiento consulta el diccionario y luego usa el `thingName` vinculado.

**Detalle de seguridad:** los códigos de vinculación son una solución sencilla para la práctica, no un sistema completo de autorización empresarial. En producción convendría generar códigos temporales, caducarlos y evitar dejarlos en documentación pública.

### 6.2. `basurero_almacenamiento` — procesamiento y persistencia

**Runtime:** Python 3.12. **Disparador:** `basurero_regla_telemetria` y `basurero_regla_eventos`. **Destino:** tabla `basurero_historial`.

Tareas conocidas del diseño y las pruebas:

1. Recibir el evento transformado por IoT Rule.
2. Identificar `thingName`, `recordType` y marca de tiempo.
3. Validar los campos y rangos relevantes, con descarte de datos inválidos según la lógica implementada.
4. Enriquecer/construir una clave `timestampId` ordenable y registrar los atributos pertinentes.
5. Guardar el elemento con DynamoDB (`PutItem`).
6. Para eventos, conservar el origen (`edge`, `voz` o `nube`) y `commandId` si está presente.

**Dos reglas → una Lambda → una tabla** no es redundancia: son **dos fuentes de datos** con un destino común y una sola responsabilidad funcional.

**Alcance de evidencia:** comprobamos que el historial contiene telemetrías físicas del Thing 01 y mediciones simuladas 95/85/80 del Thing 02. El archivo exacto y actualizado de esta Lambda **no está incluido en las fuentes inspeccionadas**; no se documentan expresiones de validación ni formato exacto de `timestampId` como si se hubieran revisado línea por línea.

### 6.3. `basurero_control_capacidad` — regla de negocio en la Nube

**Runtime:** Python 3.12. **Disparador:** `basurero_regla_capacidad`. **Acceso:** Shadow del Thing recibido en el mensaje.

Lógica operativa acordada y verificada con Thing 02:

```python
# Pseudocódigo explicativo, NO export exacto de Lambda.
if fill_percent >= fill_alert_threshold:
    desired_capacity_lock = True
elif fill_percent <= fill_alert_threshold - 10:
    desired_capacity_lock = False
else:
    desired_capacity_lock = valor_actual  # conservar por histéresis

# Si es necesario, actualizar SOLO state.desired.capacityLock
# en el Shadow del thingName recibido por la regla.
```

Con umbral `90`:

| Medición | Resultado esperado | Prueba |
|---|---|---|
| `95 %` | `desired.capacityLock = true` | **Confirmada** en Thing 02 |
| `85 %` | Continúa en `true` | **Confirmada** en Thing 02 |
| `80 %` | Pasa a `false` | **Confirmada** en Thing 02 |

Si el usuario cambia el umbral a `95`, el límite de liberación se desplaza a `85` en este esquema. La Lambda recibe el `thingName` dinámicamente; por eso no debe estar amarrada al dispositivo 01.

**Límite operativo:** si no llega una nueva telemetría, la Lambda no se dispara. La función cloud no puede garantizar respuesta local durante una caída de Internet; la lógica inmediata de seguridad sigue en el ESP32 según firmware.

---

## 7. DynamoDB: dos tablas, claves, contenido y patrones de acceso

### 7.1. Por qué se necesitan dos tablas

`basurero_usuarios` responde **¿qué dispositivo controla este usuario?**  
`basurero_historial` responde **¿qué lecturas y eventos registró cada dispositivo en el tiempo?**

Mezclar ambos problemas en una sola tabla sin diseño deliberado haría más difícil explicar permisos, claves y consultas. El proyecto utiliza dos tablas separadas.

### 7.2. Tabla `basurero_usuarios`

**Clave de partición (PK):** `userId` (String). No se documentó clave de ordenamiento para esta tabla. Al buscar un usuario se usa `GetItem` por PK, **no** un escaneo de toda la tabla.

| Atributo | Tipo habitual | Uso |
|---|---|---|
| `userId` | String, **PK** | Identificador devuelto por Alexa o de simulación |
| `thingName` | String | Nombre del Thing actualmente vinculado |
| `commandSeq` | Number | Contador almacenado en filas especiales `#seq#...` |

**Filas confirmadas durante las pruebas:**

| `userId` | `thingName` o contenido | Interpretación |
|---|---|---|
| `amzn1.ask.account...` | `basurero-grupo3-01` | Cuenta utilizada en el simulador real de Alexa |
| `usuario-prueba-001` | `basurero-grupo3-01` | Identidad de prueba de Lambda |
| `usuario-prueba-002` | `basurero-grupo3-02` | Segunda identidad de prueba de Lambda |
| `#seq#basurero-grupo3-01` | `commandSeq` numérico | Contador de comandos del Thing 01; **no es un usuario** |

La fila `#seq#basurero-grupo3-02` puede crearse al enviar el primer comando de apertura/cierre a ese Thing; no es necesaria para las consultas ni para cambiar el modo.

**Operaciones que realiza la Lambda Alexa:**

- `GetItem`: resolver un `userId` a un `thingName`.
- `PutItem`: vincular o reemplazar vínculo.
- `DeleteItem`: desvincular.
- `UpdateItem`: incrementar el contador `commandSeq` atómicamente.

Un usuario está vinculado a **un Thing a la vez** con este modelo: si vuelve a vincular otro código, se reemplaza la asociación `thingName` de esa misma PK. Distintos usuarios **sí** pueden vincular Things diferentes simultáneamente.

### 7.3. Tabla `basurero_historial`

**Claves confirmadas:**

- **PK:** `thingName` (String).
- **SK:** `timestampId` (String, ordenable por tiempo según diseño de la función).

**Campos relevantes:**

| Campo | Tipo esperado | Explicación |
|---|---|---|
| `thingName` | String, **PK** | Dispositivo que generó el dato |
| `timestampId` | String, **SK** | Identificador/marca temporal que ordena registros |
| `recordType` | String | `TELEMETRIA` o `EVENTO` |
| `receivedAt` | Number, si se conserva | Instante agregado por IoT Rule en milisegundos Unix |
| `fillPercent` | Number | Porcentaje de llenado |
| `distanceCm` | Number | Lectura ultrasónica |
| `mode` | String | `AUTOMATICO` / `MANUAL` |
| `lidState` | String | Estado estimado de tapa |
| `irFrontDetected` | Boolean | Sensor frontal |
| `irObstacleDetected` | Boolean | Sensor de seguridad |
| `autoCloseSeconds` | Number | Retardo configurado cuando se incluye |
| `fillAlertThreshold` | Number | Umbral configurado cuando se incluye |
| `action` | String, si es evento | Apertura/cierre u otra acción |
| `origin` | String, si es evento | `edge`, `voz`, `nube` |
| `commandId` | Number/String opcional | Identifica el comando asociado a un evento |

**Nota de precisión:** estas son las claves documentadas y los campos de la arquitectura; DynamoDB es NoSQL, así que no todos los elementos tienen todas las columnas. Los nombres/formato exactos de campos auxiliares y de `timestampId` deben contrastarse con un elemento real o con la última versión de `basurero_almacenamiento`.

**Patrones de acceso:**

1. Consultar todas las lecturas/eventos del **Thing 01**: `Query` donde `thingName='basurero-grupo3-01'`.
2. Consultar el historial del **Thing 02**: `Query` donde `thingName='basurero-grupo3-02'`.
3. Consultar un período por Thing: `Query` por PK más rango de `timestampId`, si su formato tiene orden cronológico adecuado.
4. Hacer reportes de llenado, eventos y orígenes: consultar las filas del Thing y filtrar/agrupar por `recordType`, `origin`, fecha o estado; índices adicionales no están confirmados.

**Diferencia fundamental:** el Shadow contiene **el último estado**; el historial conserva **múltiples estados pasados**. La última telemetría MQTT de 80 % del Thing 02 se almacenó en DynamoDB, pero su Shadow `reported.fillPercent` podía seguir en 35 % porque la publicación `/telemetria` no actualiza automáticamente `/shadow/update`.

---

## 8. Vinculación usuario ↔ Thing: algoritmo completo

### 8.1. Qué se configuró

En la Lambda `basurero_alexa`, variable de entorno `PAIRING_CODES_JSON`:

```json
{
  "7314": "basurero-grupo3-01",
  "8426": "basurero-grupo3-02"
}
```

> Códigos de prototipo: si se comparte este documento públicamente, conviene sustituirlos por valores de ejemplo o reemplazarlos después de la defensa.

### 8.2. Proceso de vinculación

```mermaid
sequenceDiagram
    participant U as Usuario Alexa
    participant S as Skill
    participant L as basurero_alexa
    participant I as IoT Core
    participant D as DynamoDB usuarios
    U->>S: Vincular basurero con código
    S->>L: VincularBasureroIntent + slot codigo + userId
    L->>L: Leer PAIRING_CODES_JSON y validar código
    L->>I: DescribeThing(thingName)
    I-->>L: Thing existe
    L->>D: PutItem(userId, thingName)
    D-->>L: Asociación guardada
    L-->>S: Respuesta de vinculación correcta
    S-->>U: Mensaje de confirmación
```

**Paso a paso en el código revisado:**

1. Alexa envía un `IntentRequest` de `VincularBasureroIntent` y el slot `codigo`.
2. `get_user_id` obtiene el identificador único del usuario Alexa.
3. `pair_thing` normaliza el código eliminando espacios.
4. Carga `PAIRING_CODES_JSON` y resuelve el Thing autorizado.
5. Valida que el nombre siga el patrón permitido `basurero-...`.
6. Usa `iot.describe_thing(thingName=thing)` para comprobar que el Thing existe.
7. Hace `users.put_item({userId, thingName})` en DynamoDB.
8. Contesta: «Tu basurero quedó vinculado correctamente».

**No se crean dos skills ni dos Lambdas Alexa.** Se mantiene **una Skill y una Lambda** y la selección del Thing se realiza leyendo DynamoDB según `userId`.

### 8.3. Cómo se enrutan los comandos posteriores

```mermaid
sequenceDiagram
    participant U as Usuario
    participant A as Alexa
    participant L as Lambda Alexa
    participant D as DynamoDB usuarios
    participant H as Shadow del Thing vinculado
    participant E as ESP32 si es físico
    U->>A: Abrir la tapa
    A->>L: AbrirTapaIntent + userId
    L->>D: GetItem(userId)
    D-->>L: thingName
    L->>D: UpdateItem(#seq#thingName)
    D-->>L: commandSeq
    L->>H: UpdateThingShadow desired.command
    L-->>A: Orden enviada, no confirmación física
    H-->>E: /update/delta del Thing 01
    E->>E: Comprobar seguridad y mover servo
    E->>H: /shadow/update con reported
```

Para consultas el flujo es similar, pero termina en **GetThingShadow → `reported` → respuesta de Alexa**, sin actualizar `desired`.

### 8.4. Qué ocurre si no hay vinculación

La Lambda responde que debe vincularse el basurero primero. No debería enviar comandos a un Thing por defecto. En cambio, el intent de vinculación funciona **antes** de consultar el vínculo, para permitir asociar usuarios nuevos.

### 8.5. Cómo se desvincula

`DesvincularBasureroIntent` hace `DeleteItem` con `userId`. No borra el Thing, no elimina su Shadow y no borra el historial. Solo retira la asociación del usuario.

---

## 9. Alexa: Skill, conexión con Lambda, intents y comandos

### 9.1. Configuración de la Skill

- Skill: **Basurero Inteligente**.
- Invocación: **«basurero inteligente»**.
- Locale del modelo: **Spanish (MX) / `es-MX`**.
- Pruebas: **Alexa Developer Console → Test**, modo *Development*.
- Backend: **AWS Lambda ARN**, región por defecto configurada con el ARN de `basurero_alexa` indicado en §1.1.
- Permiso de invocación: trigger **Alexa Skills Kit** en AWS Lambda, restringido al Skill ID del proyecto.
- Tras editar intents/frases: **Save Model** y luego **Build Skill**; guardar solamente no actualiza el modelo de reconocimiento.

### 9.2. Intents personalizados implementados / probados

| Intent | Slots en Lambda | Función | Ejemplo de mensaje de prueba |
|---|---|---|---|
| `VincularBasureroIntent` | `codigo` | Emparejar usuario y Thing | «dile a basurero inteligente que vincule el basurero con el código 7314» |
| `DesvincularBasureroIntent` | — | Borrar vínculo de DynamoDB | «dile a basurero inteligente que desvincule el basurero» |
| `AbrirTapaIntent` | — | `desired.command.action=abrir` | «dile a basurero inteligente que abra la tapa» |
| `CerrarTapaIntent` | — | `desired.command.action=cerrar` | «dile a basurero inteligente que cierre la tapa» |
| `CambiarModoIntent` | `modo` | `desired.mode` | «dile a basurero inteligente que cambie a modo manual» |
| `CambiarUmbralIntent` | `porcentaje` | `desired.fillAlertThreshold` | «dile a basurero inteligente que configure el umbral de llenado en 95 por ciento» |
| `CambiarRetardoIntent` | `segundos` | `desired.autoCloseSeconds` | «dile a basurero inteligente que configure el cierre automático en 8 segundos» |
| `ConsultarNivelIntent` | — | Lee `reported.fillPercent` | «pregúntale a basurero inteligente cuál es el nivel de llenado» |
| `ConsultarTapaIntent` | — | Lee `reported.lidState` | «pregúntale a basurero inteligente cuál es el estado de la tapa» |
| `ConsultarModoIntent` | — | Lee `reported.mode` | «pregúntale a basurero inteligente en qué modo está» |
| `ConsultarUmbralIntent` | — | Lee `reported.fillAlertThreshold` | «pregúntale a basurero inteligente cuál es el umbral de llenado» |
| `ConsultarRetardoIntent` | — | Lee `reported.autoCloseSeconds` | «pregúntale a basurero inteligente cuál es el tiempo de cierre automático» |
| `ConsultarSensoresIntent` | — | Lee `reported.irFrontDetected` y `reported.irObstacleDetected` | «pregúntale a basurero inteligente si detecta un obstáculo» |
| `ConsultarBloqueoIntent` | — | Lee `reported.capacityLock` | «pregúntale a basurero inteligente si el basurero está bloqueado» |

La Skill también utiliza intents estándar, entre ellos `AMAZON.HelpIntent`, `AMAZON.StopIntent` y `AMAZON.CancelIntent` (y puede contener otros estándar en el modelo exportado). La interfaz mostró **18 intents** al finalizar la creación del intent de bloqueo; la tabla anterior se concentra en los personalizados vinculados al código.

**Exactitud de frases:** estos mensajes fueron utilizados o propuestos durante la demo; para afirmar que **cada uno es exactamente** un *sample utterance* registrado, hay que exportar el modelo JSON actual de Alexa. La intención y los nombres de slots sí aparecen en el código inspeccionado, salvo el intent de bloqueo incorporado después.

### 9.3. Rango validado de parámetros (código Lambda revisado)

- `CambiarModoIntent`: acepta `AUTOMATICO` o `MANUAL` después de normalizar tildes y mayúsculas.
- `CambiarUmbralIntent`: acepta un entero de **11 a 100**.
- `CambiarRetardoIntent`: acepta un entero de **1 a 3600 segundos**.
- `ConsultarNivelIntent`: redondea `reported.fillPercent` al entero más cercano con `round()`.
- Las consultas no leen `desired` para responder como si el hardware lo hubiera confirmado; leen `reported`.

### 9.4. Corrección del intent de bloqueo: problema real resuelto

Durante la demo, al preguntar «si el basurero está bloqueado», Alexa respondió «La tapa figura como cerrada». El **JSON Input** confirmó:

```json
{"request":{"intent":{"name":"ConsultarTapaIntent"}}}
```

Se diagnosticó que faltaba un intent específico de bloqueo en el modelo. Se realizó:

1. Agregar un bloque `if name == "ConsultarBloqueoIntent":` en Lambda, consultando `reported.capacityLock`.
2. **Deploy** de `basurero_alexa`.
3. Crear el intent `ConsultarBloqueoIntent` en **Build → Interaction Model → Intents**.
4. Añadir frases de ejemplo sobre bloqueo por capacidad.
5. Guardar el modelo y compilarlo (el botón en español se veía como **«Crear skill»**; en esa pantalla correspondía a **Build Skill**, no a crear otra Skill).
6. Repetir la prueba: Alexa contestó que **no estaba bloqueado**.

**Lección de defensa:** un error de reconocimiento de Alexa (`intent.name` incorrecto) es diferente de un error de Lambda, de permisos AWS o del ESP32. La evidencia se obtiene con `Test → JSON Input`.

### 9.5. No confundir solicitud con ejecución

- «He solicitado el modo manual» significa que el backend actualizó `desired.mode`.
- «He enviado la orden de abrir» significa que escribió `desired.command`.
- La ejecución real se valida con el monitor serial, el actuador físico y el `reported` del Shadow.
- Si se bloquea una apertura por seguridad, Alexa puede haber enviado la orden sin que el servo se mueva. Esto **no** significa que el backend haya fallado.

---

## 10. IAM, políticas de AWS IoT, permisos e integraciones

### 10.1. Dos sistemas distintos de permisos

| Sistema | Identidad autorizada | Caso |
|---|---|---|
| **AWS IoT Policy** | Certificado X.509 de cliente MQTT | Qué puede publicar/suscribir/recibir el ESP32 |
| **IAM Role/Policy** | Rol de ejecución de Lambda | Qué recursos AWS puede leer o modificar una función |
| **Resource-based policy de Lambda** | Servicio/Skill que puede invocar Lambda | Permitir disparar `basurero_alexa` desde Alexa o Lambdas desde IoT Rule |

No son intercambiables: ampliar IAM de `basurero_control_capacidad` **no** amplía los permisos MQTT del certificado del ESP32.

### 10.2. Política IoT del ESP32: `BasureroP4IoTPolicy`

La plantilla disponible `BasureroP4IoTPolicy.json` muestra estas operaciones:

| Acción IoT | Recurso permitido | Propósito |
|---|---|---|
| `iot:Connect` | `client/basurero-grupo3-01` | Permitir conectar con ese client ID |
| `iot:Publish` | Tópicos `/shadow/get`, `/shadow/update`, `.../telemetria`, `.../eventos` del Thing 01 | Pedir/actualizar Shadow y reportar mensajes |
| `iot:Subscribe` | Filtros `/get/accepted`, `/get/rejected`, `/update/delta`, `/update/accepted`, `/update/rejected` | Escuchar cambios y confirmaciones |
| `iot:Receive` | Tópicos de respuesta/delta anteriores | Recibir mensajes publicados por IoT Core |

**El archivo de política proporcionado contiene la cadena `ACCOUNT_ID` como marcador de posición**. En el despliegue real se debe usar el ARN de la cuenta; no se debe pegar literalmente el marcador. La política de Thing 01 limita `iot:Connect` al `clientId` `basurero-grupo3-01`: si una herramienta externa como MQTT.fx usa otro ID con ese certificado, puede ser rechazada. No usar simultáneamente el mismo client ID desde ESP32 y otro cliente, pues ocasiona desplazamientos/reconexiones de sesiones MQTT.

### 10.3. IAM de Lambda `basurero_alexa`

Permisos que exige la arquitectura y se indicaron en su configuración:

- DynamoDB `GetItem`, `PutItem`, `DeleteItem`, `UpdateItem` sobre `basurero_usuarios`.
- IoT Core `DescribeThing` para validar el Thing de un código.
- IoT Data `GetThingShadow` y `UpdateThingShadow` sobre los Things autorizados.
- CloudWatch Logs para registrar errores y ejecución.

El permiso de operaciones de Shadow para Alexa se configuró con alcance sobre nombres `basurero-*`, razón por la que la vinculación y el cambio de modo del Thing 02 funcionaron sin otra modificación de IAM. **Alcance exacto de cada `Action/Resource` debe verificarse con la última política exportada antes de entregar el informe definitivo.**

### 10.4. IAM de Lambda `basurero_almacenamiento`

Principio de mínimo privilegio: requiere escritura (`dynamodb:PutItem`) sobre la tabla `basurero_historial`, y permisos de CloudWatch Logs para diagnóstico. **No necesita** administrar vínculos de usuarios ni controlar Shadows para cumplir su responsabilidad de guardar datos.

### 10.5. IAM de Lambda `basurero_control_capacidad`: modificación Multi-Thing

**Problema detectado:** inicialmente `BasureroControlCapacidadRolePolicy` autorizaba `iot:GetThingShadow`/`iot:UpdateThingShadow` solo sobre el Thing 01. Las IoT Rules ya coincidían con ambos Things gracias al `+`, pero **una regla que se dispara no garantiza que la Lambda tenga permisos para actuar sobre el Thing 02**.

**Cambio realizado y guardado en IAM:** en la política asociada a `BasureroControlCapacidadRole`, ampliar el recurso de Shadow de un ARN a una lista de dos ARNs:

**Antes (esquema):**

```json
"Resource": "arn:aws:iot:us-east-2:243809381986:thing/basurero-grupo3-01"
```

**Después (fragmento del permiso pertinente):**

```json
{
  "Effect": "Allow",
  "Action": [
    "iot:GetThingShadow",
    "iot:UpdateThingShadow"
  ],
  "Resource": [
    "arn:aws:iot:us-east-2:243809381986:thing/basurero-grupo3-01",
    "arn:aws:iot:us-east-2:243809381986:thing/basurero-grupo3-02"
  ]
}
```

Este es un **fragmento ilustrativo** de la sentencia que se editó; no representa necesariamente el JSON completo del rol o sus otras sentencias. Se eligieron dos ARNs explícitos por mínimo privilegio, en lugar de conceder acceso a todos los Things de la cuenta.

**Cómo sabemos que funcionó:** luego de la actualización, telemetrías simuladas del Thing 02 hicieron cambiar correctamente `desired.capacityLock` a `true`, conservarlo a 85 % y devolverlo a `false` a 80 %.

**Ruta de consola usada:** AWS Lambda → `basurero_control_capacidad` → **Configuración → Permisos → Rol de ejecución**, o IAM → Roles/Políticas → política asociada → editor JSON.

### 10.6. Permiso para invocar las funciones

- **Alexa Skills Kit → `basurero_alexa`**: trigger habilitado con la identidad de la Skill (Skill ID), además de la validación adicional en el código.
- **IoT Rules → Lambdas de almacenamiento y capacidad**: cada regla debe tener habilitada la acción de invocar la Lambda pertinente, con permiso de invocación para AWS IoT. Las pruebas confirmadas de DynamoDB/Shadow muestran que el encadenamiento funcionó.
- No confundir «permiso de invocación de Lambda» con «permiso del rol de Lambda para acceder a DynamoDB/IoT»; son autorizaciones diferentes.

### 10.7. Seguridad y secretos

**No subir jamás** al repositorio, documento ni presentación:

```text
*-private.pem.key
*-public.pem.key
*-certificate.pem.crt  # mejor mantener también los certificados fuera del repositorio público
AmazonRootCA*.pem        # CA pública; no es secreto, pero documentar su procedencia
.env con credenciales reales
ssid/password WiFi
AWS access key / secret key
```

La **clave privada del Thing es especialmente sensible**. Si se ha publicado en repositorios o lugares no confiables, corresponde desactivar/rotar el certificado y emitir credenciales nuevas. Mantener ejemplos sanitizados (`*.example`) y un `.gitignore` apropiado. Evitar también dar permisos `*` cuando hay ARNs concretos suficientes.

---

## 11. Multi-Thing: cómo quedó configurado y qué se probó

### 11.1. Qué significa Multi-Thing en este proyecto

**Multi-Thing no significa crear una Lambda por dispositivo.** Significa que la Skill y las Lambdas reciben/resuelven el nombre del Thing dinámicamente y actúan sobre el recurso correcto.

Se consiguió en tres niveles:

1. **Alexa:** `userId` → `basurero_usuarios` → `thingName`.
2. **IoT Rules:** `basurero/+/...` y `topic(2) AS thingName`.
3. **IAM:** las Lambdas cloud tienen permiso para operar sobre los Things pertinentes.

### 11.2. Vinculaciones verificadas

| Identidad | Thing | Evidencia |
|---|---|---|
| Usuario real del simulador Alexa (`amzn1.ask.account...`) | `basurero-grupo3-01` | Consulta de llenado respondió **82 %** (medición física de ese momento) |
| `usuario-prueba-002` (evento manual de Lambda) | `basurero-grupo3-02` | Vinculación respondió «quedó vinculado correctamente» y DynamoDB mostró el registro; consulta respondió **35 %** |
| `usuario-prueba-001` (otra identidad de prueba) | `basurero-grupo3-01` | Fila observada en DynamoDB |

**Alcance y limitación:** usuario real de Alexa + identidad simulada **no prueban dos cuentas reales de Alexa**. Sí prueban que el backend soporta dos `userId` distintos y enruta a dos Shadows diferentes.

### 11.3. Control independiente confirmado

- Mediante evento manual de `CambiarModoIntent` con `userId='usuario-prueba-002'`, la Lambda puso **`desired.mode='MANUAL'` en Thing 02**.
- Se verificó que el **Thing 01 se mantuvo en `AUTOMATICO`**.
- Después se restauró Thing 02 a `AUTOMATICO`.
- Esa prueba no movió ningún servo en Thing 02 porque el dispositivo es simulado.

### 11.4. Histéresis y almacenamiento en Thing 02

Se publicaron por el cliente de prueba MQTT al tópico `basurero/basurero-grupo3-02/telemetria` las mediciones **95 %, 85 %, 80 %**. Observaciones:

| Telemetría publicada | Resultado Shadow Thing 02 | Interpretación |
|---|---|---|
| 95 % | `desired.capacityLock=true`, `reported=false`, `delta=true` | Lambda de capacidad solicitó bloqueo |
| 85 % | `desired.capacityLock=true` | Histéresis: conserva bloqueo |
| 80 % | `desired.capacityLock=false` | Desbloqueo |

En DynamoDB se visualizaron las tres telemetrías del Thing 02, junto con elementos previos del Thing 01. Así se comprobó que **las reglas de almacenamiento y capacidad son genéricas y comparten recursos sin mezclar el identificador del dispositivo**.

### 11.5. Cómo repetir una prueba de consulta de Thing 02

Evento reducido **solo como referencia estructural**; para repetir la prueba se puede usar el evento completo con `context.System.application.applicationId`, `session.user.userId` y `request`:

```json
{
  "version": "1.0",
  "session": {
    "user": {"userId": "usuario-prueba-002"}
  },
  "context": {
    "System": {
      "application": {
        "applicationId": "amzn1.ask.skill.45cc9bbe-d6bd-4d10-bc69-31cdeda23d95"
      },
      "user": {"userId": "usuario-prueba-002"}
    }
  },
  "request": {
    "type": "IntentRequest",
    "intent": {"name": "ConsultarNivelIntent"}
  }
}
```

**Resultado confirmado:** «El último nivel reportado es 35 por ciento».

---

## 12. La parte física/Edge y su interacción con la Nube

Aunque esta documentación se concentra en configuración AWS/Alexa, conviene poder explicar el significado de los campos que la nube consulta.

| Componente | Uso |
|---|---|
| ESP32 | MCU WiFi; lee sensores, ejecuta lógica local, opera MQTT/TLS |
| IR1 frontal | Detecta presencia para apertura automática |
| IR2 de seguridad | Detecta obstáculos y protege el cierre |
| HC-SR04 ultrasónico | Estima nivel de llenado mediante distancia a residuos |
| Servomotor SG90 | Mueve la tapa de apertura/cierre |

### 12.1. Reglas Edge/Nube y prioridad

- **Edge:** lectura de sensores, apertura por IR1 en modo automático, temporización de cierre y control de obstáculos con IR2. Son decisiones locales para respuesta rápida.
- **Nube:** bloqueo/desbloqueo de capacidad mediante telemetría, IoT Rule y `basurero_control_capacidad`.
- **Alexa:** comandos de usuario (abrir/cerrar, cambiar modo/parámetros) mediante `desired` del Shadow.
- **Seguridad:** IR2 y restricciones físicas deben tener prioridad frente al cierre. El comportamiento exacto ante una orden manual cuando `capacityLock=true` debe defenderse según firmware **real**, no solo según propuesta inicial.

### 12.2. Qué mostró el monitor serial físico

Durante las pruebas se registraron mensajes como:

```text
Shadow recibido.
Shadow: reported enviado.
Shadow: reported aceptado.
Conectando MQTT TLS a AWS IoT...
MQTT conectado.
IR1: detectado
Tapa (estimada): abriendo
Tapa (estimada): abierta
Tapa (estimada): cerrando
Tapa (estimada): cerrada
Apertura rechazada: bloqueo de capacidad activo.
```

Se observaron mediciones alrededor de 65.8 %, 72.7 %, 91.4 % y 100 %. Al alcanzar llenado alto, el dispositivo rechazó aperturas; más tarde se observaron aperturas cuando las lecturas bajaron alrededor de 75.4 %. También apareció una reconexión MQTT exitosa.

**Precisión:** esos logs muestran comportamiento y un episodio de reconexión, pero **no sustituyen una prueba controlada con tiempos medidos** de desconexión/sincronización. `Tapa (estimada)` es el estado estimado por el software; no constituye lectura de un sensor de posición de tapa. El IR2 alternó algunas veces rápidamente entre `obstaculo`/`libre`; vale la pena revisar estabilidad o rebote si no había objetos moviéndose.

---

## 13. Pruebas funcionales realizadas y estado de evidencia

| Prueba | Resultado observado | Estado |
|---|---|---|
| Crear Thing 01 y conectarlo a IoT | Shadow, MQTT, lecturas y actuador físico | Confirmado |
| Crear Thing 02 sin certificado | Shadow simulado con nivel 35 % | Confirmado |
| Vincular código 8426 a usuario de prueba 002 | Lambda respondió asociación correcta | Confirmado |
| Consultar Thing 02 por usuario de prueba 002 | Alexa Lambda devolvió 35 % | Confirmado |
| Consultar Thing 01 en simulador Alexa | Alexa respondió 82 % | Confirmado |
| Cambiar modo Thing 02 sin cambiar Thing 01 | Manual solo en Thing 02; después restaurado | Confirmado |
| Cambiar permisos IAM de capacidad | Política guardada; prueba posterior de Shadow exitosa | Confirmado |
| Bloqueo Thing 02 al 95 % | `desired.capacityLock=true` | Confirmado |
| Mantener bloqueo al 85 % | `true` | Confirmado |
| Liberar al 80 % | `false` | Confirmado |
| Persistencia Thing 02 | 95/85/80 % en `basurero_historial` | Confirmado |
| Abrir/cerrar físicamente desde Alexa | Servomotor se movió | Confirmado |
| Modo manual vs automático | Manual permitió mantener abierta; automático cerró a ~5 s | Confirmado |
| Configurar cierre en 8 y restaurar 5 | Solicitudes respondidas y usuario confirmó cambio | Confirmado en demo; valores `reported` a verificar si se necesitan capturas |
| Cambiar umbral a 95 y restaurar a 90 | Alexa confirmó solicitudes | Solicitud confirmada; validar `reported.fillAlertThreshold` en captura actual |
| Consultar bloqueo | Se corrigió intent y Alexa dijo «no está bloqueado» | Confirmado |
| Reconexión MQTT | Log `Conectando MQTT TLS...` → `MQTT conectado` | Observación confirmada; prueba formal pendiente |
| Integridad/latencia de guardado | Sin medición porcentual/temporal formal | Pendiente |
| Dos cuentas **reales** de Alexa | Se usó una cuenta real y otra identidad simulada | Pendiente, si se exige demostración adicional |
| Reportes/mockups y consolidación de evidencias | No consta entrega final | Pendiente |

---

## 14. Dónde encontrar cada recurso en las consolas

| Qué revisar | Ruta orientativa |
|---|---|
| Things y Shadow | AWS IoT Core → Administrar → Objetos (Things) → Thing → Sombras de dispositivo |
| Publicar MQTT | AWS IoT Core → Cliente de prueba MQTT → Publicar en un tema |
| IoT Rules | AWS IoT Core → Enrutamiento de mensajes → Reglas |
| Código de una Lambda | AWS Lambda → Funciones → seleccionar función → Código |
| Variables Lambda Alexa | AWS Lambda → `basurero_alexa` → Configuración → Variables de entorno |
| Rol IAM de Lambda | AWS Lambda → función → Configuración → Permisos → Rol de ejecución |
| Editor de políticas | IAM → Roles o Políticas → seleccionar → Permisos → Editar JSON |
| Tabla DynamoDB | DynamoDB → Tablas → seleccionar tabla → Explorar elementos |
| Pruebas manuales de Lambda | AWS Lambda → función → Probar |
| Logs | Amazon CloudWatch → Grupos de registros → `/aws/lambda/<nombre-funcion>` |
| Intents, slots y build | Alexa Developer Console → Skill → Build → Interaction Model → Intents |
| Simulador y JSON Input | Alexa Developer Console → Skill → Test → Skill I/O |
| Endpoint Alexa | Alexa Developer Console → Skill → Build → Endpoint |

Los textos exactos de los menús cambian entre versiones/idiomas de consola; las rutas son de referencia.

---

## 15. Procedimientos reproducibles de prueba de mensajes

### 15.1. Comprobar la ruta de telemetría → DynamoDB

1. En AWS IoT Core, abrir **Cliente de prueba MQTT**.
2. Publicar un JSON válido en `basurero/basurero-grupo3-02/telemetria`.
3. Confirmar invocación de la regla `basurero_regla_telemetria` y revisar CloudWatch si hay errores.
4. Ir a DynamoDB → `basurero_historial` → **Consulta (Query)**, PK `thingName=basurero-grupo3-02`.
5. Verificar `recordType=TELEMETRIA`, porcentaje, distancia y tiempo.

### 15.2. Comprobar la ruta de eventos → DynamoDB

1. Provocar apertura/cierre real en Thing 01 (o publicar evento etiquetado explícitamente como simulado en Thing 02).
2. Confirmar mensaje en `basurero/<thingName>/eventos`.
3. Confirmar regla `basurero_regla_eventos`.
4. Consultar en DynamoDB elementos `recordType=EVENTO` y revisar `action`, `origin`, `commandId` cuando existan.
5. Distinguir acción iniciada por IR1 (`edge`) frente a una orden originada por Alexa (`voz`), **según lo que firmware realmente reporte**.

### 15.3. Comprobar la ruta capacidad → Shadow

1. Publicar `fillPercent=95` con `thingName` en el tópico → verificar `desired.capacityLock=true`.
2. Publicar `fillPercent=85` → verificar que permanezca `true`.
3. Publicar `fillPercent=80` → verificar `false`.
4. Hacerlo en Thing 02 evita interferir con el ESP32 físico.
5. En este simulador el `reported.fillPercent` no se actualiza automáticamente por publicar telemetría: verificar la diferencia conceptual entre los dos canales.

### 15.4. Comprobar Alexa → Shadow → ESP32

1. Preguntar nivel → comprobar respuesta de `reported.fillPercent`.
2. Enviar orden de abrir/cerrar → comprobar `desired.command` y monitor serial.
3. Confirmar ejecución real del servo y actualización de `reported.lidState`.
4. Cambiar modo a MANUAL → abrir y comprobar permanencia de tapa abierta.
5. Cambiar a AUTOMATICO → abrir y comprobar cierre después de retardo cuando IR2 está libre.
6. Restaurar al final parámetros por defecto (modo `AUTOMATICO`, umbral `90`, retardo `5`).

---

## 16. Mockups e indicadores sugeridos para el informe

El enunciado **exige mockups de reportes**, no necesariamente un dashboard funcional. Deben corresponder a consultas posibles de DynamoDB.

| Reporte/mockup | Datos y acceso | Utilidad |
|---|---|---|
| Evolución de llenado por día/hora | `Query` `basurero_historial` por `thingName` + rango de `timestampId`; `fillPercent` | Predecir necesidad de vaciado |
| Últimos eventos del basurero | `Query` por Thing, ordenar `timestampId`, filtrar `recordType=EVENTO` | Auditoría del actuador |
| Aperturas por origen | Registros EVENTO con `origin=edge/voz/nube` | Distinguir automatización de intervención de usuario |
| Bloqueos/desbloqueos por capacidad | Eventos de bloqueo, si firmware/nube efectivamente los publican | Evaluar ocupación y seguridad |
| Comparación entre Things | Consultas separadas por cada PK `thingName` | Mostrar independencia Multi-Thing |

La existencia de eventos de bloqueo/desbloqueo como registros históricos **debe verificarse**: no asumir que se guardan solo porque la Lambda actualiza `desired.capacityLock`. Si se requieren para el reporte, se debe publicar un evento real o registrarlo explícitamente.

---

## 17. Qué aún falta para una entrega completa y sólida

1. **Exportar y archivar versiones definitivas**: Python de las tres Lambdas, tres sentencias SQL, JSON del modelo Alexa, permisos IAM y estructura real de ambos tipos de registros DynamoDB, sin secretos.
2. **Realizar prueba formal de desconexión/reconexión**: desconectar red, medir tiempo, confirmar lógica Edge y sincronización del Shadow tras volver a conectar.
3. **Medir integridad y latencia del almacenamiento**: mensajes enviados frente a registros escritos, tiempos con relojes/identificadores comparables. El enunciado presenta referencias **≥ 99 % de integridad** y **≤ 5 segundos de latencia**: son metas, **no resultados ya obtenidos**.
4. **Probar almacenamiento de eventos y procedencia** con muestras reales de `edge`, `voz` y `nube` cuando este último origen exista realmente.
5. **Revisar `reported.fillAlertThreshold=90` y `reported.autoCloseSeconds=5`** al cerrar la demo.
6. **Documentar costes estimados** de publicaciones IoT, invocaciones Lambda y lecturas/escrituras DynamoDB por frecuencia de reporte; revisar límites vigentes de servicios antes de poner números en el informe.
7. **Preparar mockups** con consultas justificadas, y diagramas requeridos: arquitectura, clases, secuencias, estados, circuito y bloques.
8. **Revisar eventos duplicados, invalidaciones, timeouts y cambios rápidos de IR2**; distinguir fallos de sensores, ejecución edge y permisos cloud.
9. **Opcional según estrategia de defensa**: probar con dos cuentas reales de Alexa; la simulación de segundo `userId` ya prueba la lógica de enrutamiento del backend, pero no una sesión Alexa real adicional.
10. **Asegurar confidencialidad** de certificados/claves y revisar el repositorio antes de compartirlo con el docente.

---

## 18. Respuestas cortas para defender tu parte de AWS/Alexa

**¿Por qué usamos tres Lambdas?**  
Porque cada una hace algo distinto: Alexa atiende usuarios y modifica/consulta Shadows; almacenamiento valida y guarda telemetría/eventos; capacidad ejecuta la regla 90/80. Así separamos responsabilidades y permisos.

**¿Por qué hay tres IoT Rules si hay tres Lambdas?**  
Las cantidades coinciden por casualidad. Dos reglas (telemetría y eventos) llaman a **una sola Lambda de almacenamiento**; la tercera (capacidad) llama a **otra Lambda de control**. La Lambda de Alexa no depende de IoT Rules: la invoca Alexa Skills Kit.

**¿Qué hace `topic(2)`?**  
Extrae la segunda parte del tópico `basurero/<thingName>/telemetria` o `/eventos`, que contiene el nombre del Thing. Así identificamos el origen de cada mensaje sin codificar nombres fijos.

**¿Qué hace `SELECT *` en las reglas?**  
Preserva el contenido del mensaje y permite agregar campos como `thingName`, `recordType` y `receivedAt` antes de invocar la Lambda.

**¿Qué diferencia hay entre MQTT e IoT Rules?**  
MQTT es el mecanismo de publicación/suscripción; IoT Rules evalúa los mensajes recibidos y dispara acciones AWS, por ejemplo invocar Lambda.

**¿Qué es `desired`, `reported` y `delta`?**  
`desired`: lo que se solicita; `reported`: último estado declarado por el dispositivo; `delta`: diferencias pendientes de aplicar/confirmar.

**¿Cómo sabe Alexa cuál basurero controlar?**  
Obtiene el `userId`, consulta la PK correspondiente en `basurero_usuarios`, recibe `thingName` y lee/escribe el Shadow de ese Thing. No usa un Thing fijo.

**¿Qué es Multi-Thing?**  
Una misma Skill y backend sirve a múltiples Things porque el enrutamiento es dinámico: `userId` en DynamoDB para voz y `topic(2)` en reglas. Probamos un ESP32 físico y otro Thing simulado.

**¿Por qué dos tablas DynamoDB?**  
Una contiene asociaciones actuales usuario–Thing y contadores; la otra guarda el histórico temporal por dispositivo. Son patrones de acceso distintos.

**¿Por qué las claves `thingName` y `timestampId` del historial?**  
Porque interesa consultar las mediciones y eventos de un Thing específico ordenados por fecha y, si el formato lo permite, restringidos a un período.

**¿En qué difiere IAM de la política IoT del certificado?**  
IAM autoriza funciones Lambda a acceder a recursos AWS. La IoT Policy del certificado autoriza al cliente MQTT del ESP32 a conectar, publicar, suscribirse y recibir en tópicos concretos.

**¿Qué política cambiamos para Multi-Thing?**  
La del rol de `basurero_control_capacidad`: autorizaba únicamente el ARN del Thing 01 y se amplió para incluir el ARN del Thing 02. Sin eso, la regla SQL podía dispararse, pero la Lambda no tenía permiso para actualizar el segundo Shadow.

**¿Qué pasa cuando llega 95 %, luego 85 %, luego 80 %?**  
Con umbral 90, a 95 se bloquea, a 85 se mantiene bloqueado y a 80 se libera. Esto se llama histéresis y evita cambios repetitivos cerca del umbral.

**¿Por qué Alexa puede decir que solicitó abrir pero la tapa no se mueve?**  
Porque Alexa confirma la escritura de la solicitud en `desired`, no la ejecución mecánica; el firmware puede rechazarla por capacidad u obstáculo. El estado real/estimado se comprueba en `reported` y en el equipo.

**¿Qué demostramos si el segundo Thing se queda en `delta`?**  
Que AWS conserva la diferencia pendiente entre `desired` y `reported`; no hay un segundo ESP32 que confirme físicamente el cambio.

**¿Qué hace `CloudWatch`?**  
Permite revisar logs de Lambda y errores de validación, acceso a DynamoDB, fallo de IoT Data o invocaciones.

---

## 19. Anexo: mapa de recursos para un nuevo chat

```text
AWS Account ID: 243809381986
Region: us-east-2
IoT endpoint: a1z8p2mejgol72-ats.iot.us-east-2.amazonaws.com

Things:
  basurero-grupo3-01  -> ESP32 físico, certificado + política IoT
  basurero-grupo3-02  -> simulado, creado sin certificado propio

IoT Rules:
  basurero_regla_telemetria  -> basurero_almacenamiento
  basurero_regla_eventos     -> basurero_almacenamiento
  basurero_regla_capacidad   -> basurero_control_capacidad

Lambda:
  basurero_alexa
  basurero_almacenamiento
  basurero_control_capacidad

DynamoDB:
  basurero_usuarios   PK userId
  basurero_historial  PK thingName, SK timestampId

Alexa:
  Skill: Basurero Inteligente
  Invocation: basurero inteligente
  Locale: es-MX
  Skill ID: amzn1.ask.skill.45cc9bbe-d6bd-4d10-bc69-31cdeda23d95
  Endpoint Lambda ARN:
    arn:aws:lambda:us-east-2:243809381986:function:basurero_alexa

Multi-Thing codes used in the practice:
  7314 -> basurero-grupo3-01
  8426 -> basurero-grupo3-02

Critical IAM adjustment:
  BasureroControlCapacidadRolePolicy -> ARNs of both Things
```

**Para continuar:** «Estoy trabajando en mi Práctica 4 J-IOT, Basurero Inteligente. Tengo dos Things (01 físico, 02 simulado), tres reglas IoT, tres Lambdas y dos tablas DynamoDB. Lee este documento completo antes de proponer cambios. Aún necesito finalizar la prueba formal offline, validar eventos por origen y preparar evidencias/mockups del informe. No confundas las pruebas simuladas del Thing 02 con hardware real.»

---

## 20. Fuentes y límites de este resumen

- **Enunciado de práctica:** `Práctica_4.md` (disponible en esta conversación al elaborar el resumen).
- **Implementación Alexa:** `Texto pegado.txt` (versión previa al intent de bloqueo; contiene imports, `boto3`, funciones y manejadores de intents).
- **Política IoT:** `BasureroP4IoTPolicy.json` (plantilla con `ACCOUNT_ID` como marcador de posición).
- **Contexto histórico:** `CONTEXTO_COMPLETO_JIOT_PRACTICAS_3_Y_4.md` (incluye propuestas antiguas que aquí se distinguen de pruebas efectivas posteriores).
- **Evidencia operativa:** resultados de pruebas Lambda, respuestas de Alexa, capturas de Shadows y DynamoDB, y logs seriales compartidos durante el trabajo.

No se dispuso de un export final verificable de **las tres Lambdas desplegadas**, **el modelo Alexa completo exportado**, **la configuración IAM completa** ni **la implementación más reciente del firmware** al redactar este documento. Cuando el grupo los exporte, deben usarse para ajustar nombres/campos concretos y no dejar como definitivos los ejemplos de este archivo.
