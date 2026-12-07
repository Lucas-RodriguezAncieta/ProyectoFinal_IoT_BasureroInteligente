# Dashboard del Basurero Inteligente

Dashboard desarrollado con Streamlit, Python y Boto3
para el Proyecto Final de IoT.

## Funcionalidades

- Consulta directa a DynamoDB.
- Filtros por Thing y rango de fechas.
- Indicadores de telemetria y eventos.
- Grafico del porcentaje de llenado.
- Eventos clasificados por origen.
- Alertas indicativas de capacidad.
- Exportacion de resultados a CSV.

## Requisitos

Python 3 y una identidad AWS autenticada
con permisos de solo lectura en DynamoDB.

## Instalacion

pip install -r dashboard_basurero/requirements.txt

## Ejecucion

Desde la raiz del repositorio:

AWS_PROFILE=basurero-dashboard python -m streamlit run dashboard_basurero/dashboard.py

El perfil indicado es un ejemplo local. Cada integrante
debe configurar su propia sesion AWS.

## AWS

Region: us-east-2
Tabla: basurero_historial

PK: thingName
SK: timestampId

## Actualizacion

El dashboard consulta directamente DynamoDB.
Utiliza cache de 60 segundos y dispone de un
boton para forzar una consulta nueva.

## Limitaciones

El historial puede contener datos de pruebas
simuladas. Los resultados del ESP32 fisico
deben identificarse y validarse por separado.

No colocar credenciales AWS en el repositorio.
