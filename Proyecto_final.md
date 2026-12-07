# Proyecto Final — Sistema IoT con AWS, Alexa y Reportes para la Toma de Decisiones

**Carrera:** Ingeniería de Sistemas
**Asignatura:** SIS-234
**Modalidad:** los mismos grupos de la Práctica 4 (2 o 3 integrantes)
**Fecha límite de entrega:** jueves 10 de diciembre de 2026, 17:45

---

## 1. Nombre de la Actividad Evaluativa

**Diseño, construcción e integración de un Sistema IoT completo: objeto inteligente configurable mediante portal cautivo, AWS (IoT Core, IoT Rules, Lambda y DynamoDB), Alexa y reportes implementados para la toma de decisiones.**

---

## 2. Descripción del Proyecto

El Proyecto Final es una **extensión de la Práctica 4**. Cada grupo parte del sistema que desarrolló en las Prácticas 3 y 4 —objeto inteligente, *Thing*, Device Shadow, skill de Alexa, funciones Lambda, reglas de AWS IoT, tablas de DynamoDB, lógica de control Edge / Nube y mockups de reportes— y lo completa para obtener un **Sistema IoT terminado**, compuesto por:

- **Uno o varios Objetos Inteligentes**, según lo requiera la aplicación (la cantidad debe justificarse en el informe), con sensores y actuadores que cumplan una funcionalidad práctica, registrados como *Things* en **AWS IoT Core** y sincronizados mediante su **Device Shadow**, que se conectan a una **red WiFi parametrizable mediante un portal cautivo** (librería **WiFiManager**).
- **1 skill de Alexa (frontend)**, utilizada a través del **simulador de pruebas** (pestaña *Test*) de la Alexa Developer Console.
- **1 función AWS Lambda (backend de la skill)**, que consulta y modifica el Shadow del objeto inteligente vinculado a cada usuario.
- **Reglas de AWS IoT + funciones AWS Lambda** que procesan y almacenan los datos en **Amazon DynamoDB** y ejecutan la lógica de negocio en la Nube, si el caso de uso lo requiere.
- **Reportes y dashboards implementados**, que presentan información relevante para la **toma de decisiones** a partir de los datos reales almacenados en DynamoDB.
- **Un prototipo construido y presentado** de forma ordenada, segura y representativa del caso de uso (ver §4.4).

Se mantienen la arquitectura, las restricciones sobre los componentes (LEDs no como únicos actuadores, uso justificado del sensor ultrasónico, actuadores a ≤ 12 V DC), el mecanismo de vinculación usuario ↔ *Thing* y las condiciones de seguridad de la **Práctica 4 (§3)** y de la **Práctica 3 (§3)**.

Si el grupo decide **ampliar o modificar el caso de uso** de la Práctica 4 (p. ej. agregar un segundo objeto inteligente, sensores o actuadores), debe justificar el cambio en el informe.

```mermaid
flowchart LR
    U(["Usuario"])
    AX["Skill de Alexa<br/>(simulador de pruebas)"]
    L["AWS Lambda<br/>Backend de la skill"]
    DBV[("DynamoDB<br/>Vinculaciones")]
    subgraph AWS["AWS IoT Core"]
        SH[("Device Shadow<br/>desired / reported")]
        R{{"IoT Rules"}}
    end
    LS["AWS Lambda<br/>Almacenamiento y<br/>lógica de negocio"]
    DBH[("DynamoDB<br/>Histórico")]
    AD["Acceso a datos<br/>(exportación, API<br/>o consulta)"]
    DS["Reportes y<br/>dashboards"]
    PC["Portal cautivo<br/>(WiFiManager)"]
    OI["Objeto Inteligente<br/>Sensores + Actuadores<br/>Lógica Edge<br/><i>Cliente MQTT (TLS)</i>"]

    U -- "voz / texto" --> AX
    AX -- "intent + slots + userId" --> L
    L --> DBV
    L -- "Get / UpdateThingShadow" --> SH
    U -. "configura WiFi" .-> PC
    PC -. "credenciales" .-> OI
    OI -- "reported" --> SH
    SH -- "delta (desired)" --> OI
    SH --> R
    R -- "invoca" --> LS
    LS --> DBH
    LS -. "desired" .-> SH
    DBH --> AD
    AD --> DS
    U -- "consulta" --> DS
```

> El diagrama es referencial: cada grupo debe elaborar su propio diagrama de arquitectura y de secuencia (§3.2). Toda interacción de Alexa y de la lógica de la Nube con el objeto inteligente sigue pasando por el Shadow.

### 2.1 Requerimientos Funcionales Mínimos

**Se mantienen los requerimientos RF1 a RF9 de la Práctica 3 y RF10 a RF15 de la Práctica 4**, aplicados a todos los objetos, sensores y actuadores del sistema. RF15 (diseño de reportes) se reemplaza por RF17. Adicionalmente, el sistema deberá cumplir, como mínimo, con los siguientes requerimientos:

**Configuración de red del objeto inteligente**

- **RF16.** Conectarse a una red WiFi **parametrizable mediante un portal cautivo** implementado con la librería **WiFiManager**: si el objeto no tiene credenciales guardadas o no logra conectarse a la red configurada, debe levantar un punto de acceso propio con un portal donde el usuario ingresa el SSID y la contraseña; las credenciales deben **persistir** entre reinicios, y debe existir un mecanismo documentado para **volver a abrir el portal** (p. ej. un pulsador mantenido al encender) sin reprogramar el objeto. Se pueden agregar parámetros propios al portal (p. ej. el código de vinculación), justificándolos en el informe.

**Reportes y dashboards**

- **RF17.** **Implementar** los reportes y dashboards diseñados en la Práctica 4 (con los ajustes que correspondan), construidos con los **datos reales** almacenados en DynamoDB por el prototipo. Deben presentar **indicadores útiles para la toma de decisiones** del usuario del caso de uso (p. ej. tendencias, promedios, valores fuera de rango, tiempo de funcionamiento de un actuador, cantidad de eventos por origen `voz` / `edge` / `nube`, alertas), y permitir al menos **filtrar por *Thing*** y por **rango de fechas**.
- **RF18.** Documentar y automatizar, en lo posible, el **flujo de datos desde DynamoDB hasta los reportes** (p. ej. exportación a CSV/JSON, una función Lambda o API de solo lectura, consulta con el SDK desde un notebook), indicando la **frecuencia de actualización** de los datos que muestran.

La **herramienta de visualización es de libre elección**: Amazon QuickSight, Tableau, Power BI, Grafana, Jupyter Notebooks, una aplicación web propia o un **artefacto de Claude**, entre otras. La elección debe justificarse en el informe. En ningún caso la herramienta debe exponer **claves de acceso de AWS** ni permitir escribir en las tablas o en el Shadow.

**Atención de observaciones**

- **RF19.** Atender las **observaciones y recomendaciones de la revisión de la Práctica 4** de cada grupo. El informe debe incluir una tabla con cada observación, la acción realizada (o la justificación si no se atendió) y la evidencia (commit, prueba o sección del informe).

> Nota: el caso de uso, los indicadores y la herramienta de visualización los define cada grupo; lo obligatorio son RF1 a RF19 y las restricciones sobre los componentes.

### 2.2 Requerimientos No Funcionales

**Se mantienen los requerimientos no funcionales de las Prácticas 3 y 4** (estabilidad, exactitud de medición, tiempo de respuesta, frecuencia de reporte, reconexión y sincronización, integridad y latencia de almacenamiento, tiempo de respuesta de la lógica automática, operación sin conexión y costo). Adicionalmente, cada grupo deberá declarar y **verificar en la sección de Pruebas y Validaciones**:

- **Estabilidad prolongada:** operación continua del sistema completo durante un tiempo mínimo declarado (referencia: ≥ 30 minutos) sin reinicios ni bloqueos, con los datos de ese periodo almacenados y visibles en los reportes.
- **Configuración de red:** tiempo para configurar el objeto en una red nueva mediante el portal cautivo y comportamiento ante credenciales incorrectas o una red no disponible.
- **Actualidad de los reportes:** tiempo máximo declarado desde que un dato queda almacenado en DynamoDB hasta que aparece en los reportes, coherente con la frecuencia de actualización declarada en RF18.
- **Costo:** se amplía la estimación de la Práctica 4 con el costo de la herramienta y del acceso a datos de los reportes.

**Condiciones de las mediciones** (a partir de lo observado en las revisiones de la Práctica 4):

- Cada medición de tiempo se repite **al menos 10 veces** y se informan la **media y el máximo**; una sola corrida no permite verificar un requerimiento.
- La **integridad del almacenamiento** se mide **por identificador** (p. ej. un contador `seq` o `messageId` en cada mensaje), cruzando uno a uno los mensajes publicados con los registros de DynamoDB, y no solo comparando cantidades.
- Las mediciones se realizan con el **objeto físico**, no con un *Thing* simulado; un requerimiento que no se midió se declara **"No verificado"**, no "Aprobado".
- Las **evidencias** (logs del monitor serie, exportaciones de CloudWatch y DynamoDB, fotografías y videos) se suben **al repositorio** o se enlazan desde él con acceso verificado antes de la entrega.

El código debe ser **legible, modular (orientado a objetos en el objeto inteligente; funcional/serverless y organizado por responsabilidades en las funciones Lambda), documentado y conforme a las convenciones de codificación del lenguaje utilizado**.

**Seguridad:** se mantienen las condiciones de la Práctica 4 (§3.3). En el Proyecto Final se espera que el grupo **aplique** el principio de mínimo privilegio a la política de AWS IoT, a los roles IAM de cada función Lambda y de cada regla, y al acceso a datos de los reportes; si mantiene permisos más amplios, debe justificarlo en el informe.

---

## 3. Entregables

### 3.1 Prototipo Funcional
Se deberá presentar el o los objetos inteligentes **completamente operativos e integrados** a AWS y Alexa (puede realizarse a pequeña escala), junto con la **demostración y explicación de los reportes y dashboards** implementados con datos reales.

### 3.2 Informe Técnico

El informe se entrega en **formato Markdown**, dentro del repositorio (ver sección 5), con la misma estructura de la **Práctica 4 (§4.2)**, actualizada al sistema final y con los siguientes agregados:

1. **Caso de Uso y Requerimientos**
   - Descripción del caso de uso final y de su ampliación respecto a la Práctica 4
   - Requerimientos funcionales (RF1–RF19) y no funcionales, con valores medibles
2. **Análisis y Diseño**
   - Todos los diagramas y especificaciones exigidos en la Práctica 4 (§4.2), actualizados
   - Diagrama de estados o de actividades del **arranque y configuración de red** (portal cautivo, reconexión y reapertura del portal)
   - Diseño de los **reportes y dashboards**: indicadores, decisión que apoya cada uno, consulta o patrón de acceso de DynamoDB del que se obtiene y flujo de datos hasta la herramienta (RF18)
3. **Desarrollo e Implementación**
   - Lo exigido en la Práctica 4 (§4.2), actualizado
   - Implementación del portal cautivo (WiFiManager) y de los parámetros propios, si existen
   - Implementación de los reportes: herramienta elegida y su justificación, acceso a los datos y permisos
4. **Pruebas y Validaciones** (con las condiciones de §2.2)
5. **Resultados**, incluidos los indicadores obtenidos en los reportes con los datos del prototipo
6. **Atención de observaciones de la Práctica 4** (tabla de RF19)
7. **Conclusiones**
8. **Recomendaciones**
9. **Anexos**

> Se permite el uso de herramientas de IA para programar y redactar, pero el grupo es responsable de todo lo que entrega: el informe debe describir lo que realmente se implementó y midió, sin notas pendientes ni texto sin revisar, y cada integrante debe poder defenderlo completo.

---

## 4. Evaluación

### 4.1 Ponderación

| Componente | Peso | Escala | Puntaje del componente |
|-------------|:----:|--------|------------------------|
| Informe Técnico | 20 % | 4 criterios de 0 a 4 (16 puntos máximo) | `(puntos obtenidos / 16) × 20` |
| Demo | 20 % | Un nivel global de 0 a 4 | `(nivel obtenido / 4) × 20` |
| Construcción y buena presentación del prototipo | 20 % | Un nivel global de 0 a 5 | `nivel obtenido × 4` (0, 4, 8, 12, 16, 20) |
| Defensa Individual | 40 % | Un nivel global de 0 a 5 | `nivel obtenido × 8` (0, 8, 16, 24, 32, 40) |

La **nota final** es la suma de los cuatro componentes, sobre 100.

Cada grupo dispone de **20 minutos** para su defensa, en los que se presentan el prototipo y la demo y se responden las preguntas individuales.

El Informe Técnico y la Demo se califican con el mismo esquema de las Prácticas 3 y 4. En todos los componentes, el nivel **0 — No presentado** aplica cuando lo evaluado no se entrega, no se presenta o no puede evidenciarse.

---

### 4.2 Rúbrica del Informe Técnico (20 %)

#### 4.2.1 Criterios de Evaluación

| Criterio | Puntuación |
|------------|--------------|
| Requerimientos, análisis y diseño | 0 – 4 |
| Desarrollo e implementación (código y documentación) | 0 – 4 |
| Pruebas y validaciones | 0 – 4 |
| Resultados, conclusiones y recomendaciones | 0 – 4 |

> El funcionamiento del prototipo en vivo se evalúa en la Demo (§4.3) y su construcción física en §4.4.

#### 4.2.2 Rúbrica Analítica

**Requerimientos, análisis y diseño**

| Nivel | Descripción |
|----------|---------------|
| **4 - Excelente** | Caso de uso real y bien justificado, incluida la cantidad y tipo de sensores y actuadores. Requerimientos RF1–RF19 y no funcionales completos, medibles y trazables al diseño. Incluye todos los diagramas exigidos en §3.2 (bloques, arquitectura, circuito, clases, secuencia, lógica de control y configuración de red), la especificación completa del Shadow, el diseño de las reglas de AWS IoT, un modelo de datos de DynamoDB coherente con los patrones de acceso, el diseño de la skill y el diseño de los reportes con la decisión que apoya cada indicador. La ubicación de la lógica (Edge / Nube), la frecuencia de reporte y la herramienta de visualización están justificadas. |
| **3 - Satisfactorio** | Caso de uso y requerimientos definidos; diagramas, modelo de datos y diseño de reportes claros que explican el funcionamiento general del sistema. |
| **2 - Satisfactorio con recomendaciones** | Caso de uso poco justificado, requerimientos imprecisos, diagramas incompletos o con poca claridad, o modelo de datos que no permite obtener la información de los reportes. |
| **1 - Necesita mejorar** | Falta uno o más diagramas esenciales, el modelo de datos o el diseño de los reportes, o los requerimientos no están definidos. |
| **0 - No presentado** | La sección no fue entregada. |

**Desarrollo e implementación (código y documentación)**

| Nivel | Descripción |
|----------|---------------|
| **4 - Excelente** | Código del objeto inteligente (modular, POO, con portal cautivo), de las funciones Lambda (organizado por responsabilidades) y de los reportes bien estructurado, documentado y con buenas prácticas. Configuraciones de AWS (IoT Core, reglas, Lambda, DynamoDB, IAM), de Alexa y del acceso a datos de los reportes documentadas, con mínimo privilegio aplicado o justificado y sin secretos expuestos. Las observaciones de la Práctica 4 están atendidas con evidencia. La implementación cubre todos los requerimientos declarados. |
| **3 - Satisfactorio** | Código estructurado y coherente con los requerimientos, con documentación básica de código y configuraciones. |
| **2 - Satisfactorio con recomendaciones** | Código con mala organización o sin convenciones claras, configuraciones documentadas de forma incompleta u observaciones de la Práctica 4 sin atender. |
| **1 - Necesita mejorar** | Código incompleto, sin documentación, que no corresponde a los requerimientos declarados o que expone credenciales. |
| **0 - No presentado** | No se entregó código fuente. |

**Pruebas y validaciones**

| Nivel | Descripción |
|----------|---------------|
| **4 - Excelente** | Plan de pruebas completo que verifica los requerimientos funcionales (frases de la skill, portal cautivo, almacenamiento, cada regla de la lógica de control y reportes) y los valores declarados en los no funcionales, con las condiciones de §2.2 (repeticiones, integridad por identificador, objeto físico y evidencias en el repositorio) y análisis de errores. |
| **3 - Satisfactorio** | Plan de pruebas adecuado con documentación básica. |
| **2 - Satisfactorio con recomendaciones** | Plan incompleto con validaciones parciales o mediciones sin repeticiones. |
| **1 - Necesita mejorar** | Pruebas insuficientes. |
| **0 - No presentado** | No se documentaron pruebas. |

**Resultados, conclusiones y recomendaciones**

| Nivel | Descripción |
|----------|---------------|
| **4 - Excelente** | Resultados cuantificables, incluidos los indicadores de los reportes obtenidos con los datos del prototipo, análisis crítico (p. ej. de la decisión Edge / Nube y de las decisiones que permiten tomar los reportes), conclusiones fundamentadas y recomendaciones técnicas hacia un uso real. Anexos pertinentes. |
| **3 - Satisfactorio** | Resultados medibles con conclusiones coherentes. |
| **2 - Satisfactorio con recomendaciones** | Resultados limitados, conclusiones básicas, sin recomendaciones. |
| **1 - Necesita mejorar** | Resultados poco claros o no medibles. |
| **0 - No presentado** | La sección no fue entregada. |

---

### 4.3 Rúbrica de la Demo (20 %)

La demostración se califica de forma global con un único nivel de 0 a 4.

| Nivel | Descripción |
|----------|---------------|
| **4 - Excelente** | El sistema opera de forma completa y estable, con toda la interacción pasando por el Shadow: el objeto se configura en vivo en una red mediante el portal cautivo; la skill vincula el *Thing* y atiende las consultas y comandos de voz solicitados durante la demostración (incluidos el modo de operación y los parámetros de la lógica automática); la lógica de control se ejecuta en el Edge y/o en la Nube según lo diseñado, sin conflictos con los comandos de voz; los datos y eventos se almacenan en DynamoDB y los **reportes muestran los datos reales del prototipo**, incluidos los generados durante la demostración; el grupo explica qué decisiones permiten tomar. Se verifican los requerimientos no funcionales declarados, incluidas la reconexión con aplicación del `desired` pendiente y la operación sin conexión. |
| **3 - Satisfactorio** | El sistema cumple todos los requerimientos funcionales, con fallas menores que no impiden la demostración. |
| **2 - Satisfactorio con recomendaciones** | El sistema funciona parcialmente: alguna consulta, comando, regla automática, almacenamiento, configuración de red, sincronización con el Shadow o reporte no responde como fue especificado, la skill solo funciona con un *Thing* fijo, o los reportes no usan datos reales. |
| **1 - Necesita mejorar** | Prototipo no funcional o con fallas críticas durante la demostración. |
| **0 - No presentado** | No se presentó el prototipo. |

---

### 4.4 Rúbrica de Construcción y Buena Presentación del Prototipo (20 %)

Se califica de forma global con un único nivel de 0 a 5. Se evalúa el **objeto físico** y cómo se presenta, no su funcionamiento en la nube (evaluado en la Demo).

| Nivel | Descripción |
|----------|---------------|
| **5 - Excelente** | Prototipo terminado que representa el caso de uso real (maqueta, carcasa o soporte acorde a la aplicación). Montaje firme y ordenado: componentes fijados y cableado organizado, sin conexiones sueltas (se acepta protoboard). Los componentes están alimentados de forma segura, con actuadores a ≤ 12 V DC. Los elementos de interacción local (p. ej. pulsador de reapertura del portal, indicadores de estado) son accesibles. La presentación explica con claridad el problema, el caso de uso y el valor del sistema, dentro de los 20 minutos asignados al grupo (§4.1). |
| **4 - Muy bueno** | Prototipo completo y ordenado que representa el caso de uso, con detalles menores de acabado, cableado o presentación. |
| **3 - Satisfactorio** | Prototipo montado de forma aceptable (p. ej. protoboard ordenada sobre una base); representa el caso de uso solo de forma parcial o la presentación es poco clara. |
| **2 - Satisfactorio con recomendaciones** | Montaje desordenado o frágil, cableado suelto o confuso, sin relación visible con el caso de uso, o alimentación que provoca fallas o reinicios del prototipo. |
| **1 - Necesita mejorar** | Montaje inseguro o incompleto, con riesgo para los componentes o las personas, o presentación sin preparación. |
| **0 - No presentado** | No se presentó el prototipo. |

---

### 4.5 Rúbrica de la Defensa Individual (40 %)

Se califica de forma global y **por integrante**, con un único nivel de 0 a 5. Cada integrante responde preguntas sobre **cualquier parte del sistema**, no solo la que desarrolló; se toma en cuenta el historial de commits y lo señalado en la revisión de la Práctica 4.

| Nivel | Descripción |
|----------|---------------|
| **5 - Excelente** | Responde con precisión y profundidad, explica cualquier parte del código, del circuito, del portal cautivo, de la configuración de AWS (Shadow, reglas de AWS IoT, políticas y permisos, Lambda, DynamoDB), del modelo de datos, de la lógica de control (Edge / Nube), de la skill de Alexa y de los reportes, y justifica técnicamente las decisiones tomadas y las mediciones presentadas. Puede proponer y razonar cambios sobre el sistema. Su aporte al grupo es claro y verificable en el historial de commits. |
| **4 - Muy bueno** | Responde correctamente y con fundamento sobre todo el sistema, con dudas menores en algún aspecto puntual. Aporte verificable en el historial de commits. |
| **3 - Satisfactorio** | Responde correctamente sobre el conjunto del trabajo, pero con explicaciones generales o dudas en varios aspectos puntuales. |
| **2 - Satisfactorio con recomendaciones** | Conoce solo la parte en la que trabajó directamente; explicaciones superficiales del resto, o aporte poco evidente en el historial de commits. |
| **1 - Necesita mejorar** | No logra explicar el funcionamiento del sistema ni justificar las decisiones de diseño. |
| **0 - No presentado** | No se presentó a la defensa. |

---

## 5. Entrega Final

**Qué se entrega:** un repositorio GitHub que contenga:

- El **informe técnico** del Proyecto Final en formato Markdown, con la estructura de §3.2.
- El **código fuente** documentado del objeto inteligente, de las funciones Lambda y de los reportes (notebooks, código de la aplicación o del artefacto, consultas, scripts de exportación).
- Las **configuraciones** exportadas: modelo de interacción de la skill (JSON), política de AWS IoT, reglas de AWS IoT (SQL y acciones), políticas de los roles IAM, definición de las tablas de DynamoDB, configuración del acceso a datos de los reportes y plantilla de configuración del objeto inteligente (sin certificados ni credenciales).
- Los **reportes**: enlace de acceso (si son en línea) y capturas con datos reales; si la herramienta no permite versionar el reporte (p. ej. Power BI, QuickSight o un artefacto de Claude), se incluyen el archivo exportado o las capturas y la descripción de cómo se construyó.
- Los **anexos** (diagramas, esquemas, fotografías del prototipo y evidencias de las pruebas, incluidas muestras de los datos almacenados en DynamoDB).

Se puede continuar en el **mismo repositorio de las Prácticas 3 y 4**, siempre que el informe del Proyecto Final esté en un archivo propio y claramente identificado; los informes de las prácticas anteriores no deben sobrescribirse.

Cada integrante debe realizar **commits con su propia cuenta de GitHub** de forma distribuida durante todo el proyecto; el historial se utiliza como evidencia de su aporte en la Defensa Individual (§4.5).

**Cómo se entrega:** el **enlace del repositorio GitHub** se envía por el **LMS-UCB**.

**Cuándo:** hasta el **jueves 10 de diciembre de 2026 a las 17:45**.

> El repositorio debe estar accesible para el docente en la fecha de entrega. Solo se evalúa el contenido existente en el repositorio hasta esa fecha; un enlace inaccesible equivale a trabajo no entregado. La entrega del enlace por el LMS es responsabilidad de cada grupo, y basta con que la realice un integrante.
