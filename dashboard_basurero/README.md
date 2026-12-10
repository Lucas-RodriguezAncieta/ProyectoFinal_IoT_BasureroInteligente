# Dashboard del Basurero Inteligente

**Proyecto Final — Internet de las Cosas (SIS-234)**

## 1. Descripción

El Dashboard del Basurero Inteligente es una aplicación desarrollada en Python utilizando Streamlit, cuyo propósito es visualizar y analizar los datos generados por el prototipo físico ESP32 y almacenados en Amazon DynamoDB.

El dashboard permite monitorear el porcentaje de llenado, analizar los eventos de funcionamiento, identificar patrones de utilización y consultar el historial de los dispositivos registrados en AWS IoT Core.

Su objetivo principal es **apoyar la toma de decisiones**, especialmente respecto al vaciado del basurero, la identificación de períodos de mayor actividad y la detección de situaciones que requieren atención.

La aplicación consulta DynamoDB directamente mediante Boto3, utilizando una identidad AWS con permisos restringidos de lectura.

## 2. Tecnologías utilizadas

| Tecnología | Función |
|---|---|
| Python | Lenguaje de programación del dashboard |
| Streamlit | Construcción de la interfaz web y las visualizaciones |
| Pandas | Procesamiento y organización de los registros |
| Boto3 | Acceso a Amazon DynamoDB desde Python |
| AWS IoT Core | Recepción de mensajes MQTT del ESP32 |
| AWS IoT Rules | Enrutamiento de telemetrías y eventos |
| AWS Lambda | Validación y almacenamiento de los mensajes |
| Amazon DynamoDB | Almacenamiento del historial de funcionamiento |
| AWS IAM | Control de permisos para consultar los datos |

Se seleccionó Streamlit porque permite construir dashboards interactivos utilizando Python, integrarse con Boto3 y ejecutar la aplicación localmente sin necesidad de contratar un servicio adicional de visualización.

## 3. Arquitectura y flujo de datos

El dashboard forma parte de la arquitectura general del Basurero Inteligente.

```text
ESP32 físico
    |
    | MQTT sobre TLS
    v
AWS IoT Core
    |
    v
AWS IoT Rules
    |
    v
Lambda: basurero_almacenamiento
    |
    v
DynamoDB: basurero_historial
    |
    | Consultas Query
    v
Boto3 (Python)
    |
    v
Pandas
    |
    v
Dashboard Streamlit
```

El ESP32 publica periódicamente telemetrías y genera eventos relacionados con el funcionamiento del basurero.

AWS IoT Core recibe los mensajes y las reglas de telemetría y eventos invocan la función `basurero_almacenamiento`, encargada de validarlos y guardarlos en DynamoDB.

Posteriormente, el dashboard consulta los registros mediante Boto3 y utiliza Pandas para procesarlos y construir las visualizaciones.

El dashboard **no modifica DynamoDB ni envía comandos al ESP32**. Su función es exclusivamente consultar y presentar información.

## 4. Modelo de datos de DynamoDB

La aplicación utiliza la tabla existente:

**`basurero_historial`**

| Elemento | Configuración |
|---|---|
| Región | `us-east-2` (Ohio) |
| Clave de partición (PK) | `thingName` |
| Clave de ordenamiento (SK) | `timestampId` |

El campo `timestampId` comienza con una fecha ISO 8601 en UTC, seguida del tipo de registro y una huella identificadora.

Ejemplo:

```text
2026-12-09T19:14:22.000Z#TELEMETRIA#hash
```

Esto permite consultar registros por dispositivo y rango temporal.

Entre los campos almacenados se encuentran:

- `thingName`: identificador del dispositivo.
- `timestampId`: clave de ordenamiento temporal.
- `recordType`: tipo de registro (`TELEMETRIA` o `EVENTO`).
- `messageId`: identificador de publicación MQTT, cuando está disponible.
- `fillPercent`: porcentaje estimado de llenado.
- `distanceCm`: distancia medida por el sensor ultrasónico.
- `lidState`: estado reportado de la tapa.
- `mode`: modo de funcionamiento.
- `event`: tipo de evento.
- `origin`: origen del evento (`edge`, `voz`, `nube`).
- `detail`: información complementaria del evento.

No todos los campos aparecen en cada registro. Las telemetrías contienen mediciones, mientras que los eventos describen acciones o situaciones del dispositivo.

### Consultas implementadas

El dashboard utiliza la operación `Query` de DynamoDB con:

- Igualdad sobre la clave de partición `thingName`.
- Rango sobre la clave de ordenamiento `timestampId`.
- Paginación mediante `LastEvaluatedKey`.
- Lectura consistente (`ConsistentRead=True`).

De esta manera, puede obtener los registros de uno o varios Things durante un intervalo de fechas sin realizar un escaneo completo de la tabla.

## 5. Funcionalidades e indicadores

### 5.1. Indicadores generales

El dashboard presenta:

- Número total de registros.
- Cantidad de telemetrías.
- Cantidad de eventos.
- Porcentaje máximo de llenado registrado.

Estos indicadores permiten conocer el volumen de información recopilada y las condiciones observadas durante el período seleccionado.

El llenado máximo es un valor histórico del intervalo consultado, no necesariamente el llenado actual.

### 5.2. Evolución del nivel de llenado

Se utiliza un gráfico de dispersión para representar el porcentaje de llenado frente al tiempo.

Cada punto corresponde a una medición almacenada en DynamoDB.

Se eligió este tipo de gráfico para evitar interpolar valores entre períodos sin mediciones.

**Decisión que permite tomar:** identificar tendencias de acumulación de residuos y determinar cuándo conviene programar el vaciado del recipiente.

### 5.3. Último nivel registrado por Thing

Se muestra la medición más reciente disponible para cada dispositivo seleccionado, junto con su fecha UTC.

**Decisión que permite tomar:** identificar qué basurero requiere atención prioritaria.

Es importante considerar la fecha del último registro, ya que un dispositivo sin conexión podría conservar mediciones antiguas.

### 5.4. Estado de capacidad

El dashboard genera alertas indicativas a partir del porcentaje de llenado:

| Llenado registrado | Interpretación |
|---|---|
| Menor al 80 % | Nivel inferior al umbral de aviso |
| Entre 80 % y menos de 90 % | Nivel cercano al límite |
| 90 % o más | Nivel alto; revisar el vaciado |

Estas alertas permiten identificar recipientes que necesitan revisión.

**Nota:** las alertas del dashboard son informativas. No equivalen al estado confirmado de `capacityLock` en el Device Shadow, cuya lógica automática utiliza histéresis.

### 5.5. Eventos por origen

Se utiliza un gráfico de barras que clasifica los eventos según su origen:

- `edge`: eventos producidos por la lógica local del ESP32.
- `voz`: acciones relacionadas con comandos de Alexa.
- `nube`: eventos originados por procesos de la nube.

**Decisión que permite tomar:** conocer cómo se utiliza el basurero e identificar patrones de interacción.

Por ejemplo, una cantidad elevada de eventos `edge` puede indicar un uso frecuente de la apertura automática.

### 5.6. Historial detallado

Se presenta una tabla que contiene los registros recuperados, ordenados por fecha descendente.

La tabla incluye las mediciones, los eventos y el campo `messageId`.

Los identificadores permiten rastrear publicaciones individuales y facilitan las pruebas de integridad al compararlos con los mensajes emitidos por el ESP32.

### 5.7. Exportación a CSV

El dashboard incorpora un botón para descargar los registros filtrados en formato CSV.

Esto facilita el análisis adicional de los datos y la conservación de evidencias.

## 6. Filtros disponibles

La aplicación dispone de dos filtros principales.

**Filtro por Thing:**

Permite seleccionar uno o ambos dispositivos:

- `basurero-grupo3-01`: Thing asociado al prototipo físico.
- `basurero-grupo3-02`: Thing utilizado para simulaciones.

**Filtro por rango de fechas:**

Permite seleccionar la fecha inicial y final de los registros que se desean visualizar.

Las fechas se interpretan en UTC, de acuerdo con el formato almacenado en DynamoDB.

Todos los indicadores, gráficos y tablas se calculan utilizando los registros del período y los dispositivos seleccionados.

El hecho de seleccionar el Thing físico no garantiza que todos sus registros sean mediciones físicas, ya que también pueden existir publicaciones de prueba realizadas sobre sus tópicos.

## 7. Actualización de datos

El dashboard consulta directamente Amazon DynamoDB mediante Boto3.

La función de consulta utiliza:

```python
@st.cache_data(ttl=60, show_spinner=False)
```

Esto establece una caché de **60 segundos**.

El usuario también dispone del botón **Actualizar desde AWS**, que limpia la caché y ejecuta nuevamente la consulta.

La aplicación no utiliza una suscripción MQTT ni recibe actualizaciones automáticamente en tiempo real. Los datos se renuevan cuando se ejecuta una nueva consulta, al vencerse la caché en una nueva ejecución o al utilizar el botón de actualización.

La configuración de 60 segundos corresponde a la duración de la caché, no a una latencia de actualización medida.

## 8. Seguridad y permisos IAM

Para el acceso a DynamoDB se creó una política de mínimo privilegio:

**Política:** `BasureroDashboardReadOnlyPolicy`

**Rol:** `BasureroDashboardReadOnlyRole`

La política permite únicamente:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ConsultarHistorialBasurero",
      "Effect": "Allow",
      "Action": [
        "dynamodb:Query"
      ],
      "Resource": "ARN_DE_LA_TABLA_BASURERO_HISTORIAL"
    }
  ]
}
```

En AWS, el recurso corresponde al ARN de la tabla `basurero_historial` de la región `us-east-2`.

No se conceden mediante esta política permisos para insertar, modificar o eliminar elementos (verificado mediante prueba directa de `dynamodb:PutItem` con perfil `basurero-dashboard-readonly`, rechazada con `AccessDeniedException`).

La aplicación utiliza credenciales temporales obtenidas mediante un perfil de AWS CLI que asume el rol restringido.

No se incluyen contraseñas, claves de acceso AWS, certificados ni archivos de credenciales dentro del código fuente.

## 9. Instalación y ejecución

### Requisitos

- Python 3.
- AWS CLI versión 2.
- Acceso a la cuenta AWS del proyecto.
- Una identidad autorizada a asumir el rol de lectura de DynamoDB.
- Conexión a Internet.

### 9.1. Instalar dependencias

Desde la raíz del repositorio:

```bash
python -m pip install -r dashboard_basurero/requirements.txt
```

Las dependencias utilizadas son:

```text
streamlit
pandas
boto3
```

### 9.2. Autenticarse en AWS

En el entorno de desarrollo utilizado se configuró un perfil de autenticación llamado `basurero-dashboard`.

Para renovar su sesión:

```bash
aws login --profile basurero-dashboard
```

El dashboard utiliza un segundo perfil llamado `basurero-dashboard-readonly`, configurado para asumir `BasureroDashboardReadOnlyRole`.

Cada desarrollador debe contar con una identidad AWS autorizada y configurar sus propios perfiles.

Comprobar la identidad del perfil restringido:

```bash
aws sts get-caller-identity \
  --profile basurero-dashboard-readonly
```

El ARN devuelto debe identificar una sesión del rol `BasureroDashboardReadOnlyRole`.

### 9.3. Ejecutar el dashboard

Desde la raíz del repositorio:

```bash
AWS_PROFILE=basurero-dashboard-readonly \
python -m streamlit run dashboard_basurero/dashboard.py
```

La aplicación normalmente estará disponible en:

```text
http://localhost:8501
```

Si el puerto está ocupado, Streamlit puede utilizar otro, por ejemplo `8502`.

Para detener el servidor se utiliza `Ctrl + C` en la terminal.

### 9.4. Utilización

1. Abrir el dashboard desde el navegador.
2. Seleccionar el Thing.
3. Definir el rango de fechas UTC.
4. Consultar indicadores y gráficos.
5. Utilizar **Actualizar desde AWS** para recuperar nuevos registros.
6. Descargar el CSV filtrado cuando sea necesario.

## 10. Evidencias de funcionamiento

Se realizaron consultas directas a DynamoDB y se visualizó información generada por el prototipo ESP32 físico.

Las evidencias se almacenan en `dashboard_basurero/evidencias/`.

| Evidencia | Descripción |
|---|---|
| `01_dashboard_general.png` | Indicadores y evolución del llenado con filtros aplicados |
| `02_eventos_por_origen.png` | Última medición, estado de capacidad y clasificación de eventos |
| `03_historial_messageid.png` | Historial del dispositivo físico con identificadores `messageId` |
| `04_actualizacion_aws.png` | Actualización manual bajo demanda desde DynamoDB con perfil de solo lectura |

Las capturas corresponden a distintas consultas y rangos temporales. Los valores observados pueden variar con la llegada de nuevas mediciones.

El prototipo físico ha generado registros de telemetría y eventos que se visualizaron desde el dashboard, incluyendo eventos de apertura, cierre y detección de obstáculos.


## 11. Limitaciones y consideraciones

- El dashboard se ejecuta localmente y no dispone de una URL pública.
- Requiere una sesión AWS válida con permisos de lectura sobre DynamoDB.
- La actualización depende de las consultas realizadas por Streamlit.

## 12. Conclusión

El dashboard amplía las funcionalidades del Basurero Inteligente al transformar los datos recopilados por el ESP32 y almacenados en DynamoDB en información visual útil para su supervisión.

La integración entre AWS IoT Core, IoT Rules, Lambda, DynamoDB, Boto3 y Streamlit permite consultar telemetrías y eventos, identificar tendencias de llenado y apoyar decisiones relacionadas con el uso y mantenimiento del recipiente.

El uso de un rol IAM de solo lectura permite separar la visualización de la lógica de control, evitando que la aplicación necesite permisos para modificar el estado del dispositivo.
