
import boto3
import pandas as pd
import streamlit as st
import os


from datetime import date
from boto3.dynamodb.conditions import Key
from botocore.exceptions import BotoCoreError, ClientError

# ==================================================
# CONFIGURACION AWS
# ==================================================


AWS_PROFILE = os.getenv("AWS_PROFILE")
AWS_REGION = "us-east-2"
TABLE_NAME = "basurero_historial"

THINGS = [
    "basurero-grupo3-01",
    "basurero-grupo3-02"
]

st.set_page_config(
    page_title="Dashboard Basurero Inteligente",
    page_icon="🗑️",
    layout="wide"
)

st.title("🗑️ Dashboard del Basurero Inteligente")
st.caption("Proyecto Final IoT | AWS IoT Core + Lambda + DynamoDB")


# ==================================================
# CONSULTAR DYNAMODB DIRECTAMENTE
# ==================================================

@st.cache_data(ttl=60, show_spinner=False)
def consultar_dynamodb(things, inicio, fin):

    sesion = boto3.Session(
        profile_name=AWS_PROFILE,
        region_name=AWS_REGION
    )

    tabla = sesion.resource("dynamodb").Table(TABLE_NAME)

    registros = []

    for thing in things:

        parametros = {
            "KeyConditionExpression": (
                Key("thingName").eq(thing)
                & Key("timestampId").between(
                    inicio,
                    fin + "~"
                )
            ),
            "ConsistentRead": True
        }

        while True:
            respuesta = tabla.query(**parametros)

            registros.extend(respuesta.get("Items", []))

            if "LastEvaluatedKey" not in respuesta:
                break

            parametros["ExclusiveStartKey"] = (
                respuesta["LastEvaluatedKey"]
            )

    return registros


# ==================================================
# FILTROS
# ==================================================

st.sidebar.header("Filtros")

seleccion = st.sidebar.multiselect(
    "Seleccionar Thing",
    THINGS,
    default=THINGS
)

periodo = st.sidebar.date_input(
    "Rango de fechas (UTC)",
    value=(date(2026, 11, 21), date.today())
)

if len(periodo) != 2:
    st.info("Selecciona una fecha inicial y final.")
    st.stop()

inicio, fin = periodo

if inicio > fin:
    st.error("La fecha inicial no puede superar la final.")
    st.stop()

if not seleccion:
    st.warning("Selecciona al menos un Thing.")
    st.stop()

if st.sidebar.button(
    "🔄 Actualizar desde AWS",
    use_container_width=True
):
    consultar_dynamodb.clear()

# ==================================================
# OBTENER DATOS
# ==================================================

try:
    with st.spinner("Consultando DynamoDB..."):
        registros = consultar_dynamodb(
            tuple(seleccion),
            inicio.isoformat(),
            fin.isoformat()
        )

except (ClientError, BotoCoreError, Exception) as error:
    st.error("No se pudo consultar DynamoDB.")
    st.code(str(error))
    st.stop()

if not registros:
    st.warning("No hay registros para los filtros elegidos.")
    st.stop()

df = pd.DataFrame(registros)

df["fechaUTC"] = pd.to_datetime(
    df["timestampId"].str.split("#").str[0],
    utc=True,
    errors="coerce"
)

df["fillPercent"] = pd.to_numeric(
    df.get("fillPercent"),
    errors="coerce"
)

df = df.dropna(subset=["fechaUTC"])

telemetrias = df[
    df["recordType"] == "TELEMETRIA"
].copy()

eventos = df[
    df["recordType"] == "EVENTO"
].copy()

datos_llenado = telemetrias.dropna(
    subset=["fillPercent"]
).copy()

# ==================================================
# INDICADORES
# ==================================================

st.success(
    f"Consulta realizada: {len(df)} registros obtenidos de DynamoDB."
)

st.subheader("Indicadores generales")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Registros", len(df))
c2.metric("Telemetrías", len(telemetrias))
c3.metric("Eventos", len(eventos))

if not datos_llenado.empty:
    c4.metric(
        "Llenado máximo",
        f"{datos_llenado['fillPercent'].max():.1f} %"
    )
else:
    c4.metric("Llenado máximo", "N/D")

# ==================================================
# GRAFICO DE LLENADO
# ==================================================

st.subheader("Evolución del nivel de llenado")

if not datos_llenado.empty:

    st.scatter_chart(
        datos_llenado.sort_values("fechaUTC"),
        x="fechaUTC",
        y="fillPercent",
        color="thingName"
    )

    st.caption(
        "Cada punto representa una medición almacenada. "
        "No se interpolan períodos sin datos."
    )

else:
    st.info("Sin lecturas de llenado para este período.")

# ==================================================
# ULTIMO NIVEL POR THING
# ==================================================

st.subheader("Último nivel registrado por Thing")

if not datos_llenado.empty:

    ultimos = (
        datos_llenado
        .sort_values("fechaUTC")
        .groupby("thingName")
        .tail(1)
    )

    st.dataframe(
        ultimos[
            ["thingName", "fechaUTC", "fillPercent"]
        ],
        hide_index=True
    )

# ==================================================
# ALERTAS DE LLENADO
# ==================================================

st.subheader("Estado de capacidad")

if not datos_llenado.empty:

    for _, fila in ultimos.iterrows():

        thing = fila["thingName"]
        porcentaje = float(fila["fillPercent"])

        if porcentaje >= 90:
            st.error(
                f"{thing}: {porcentaje:.1f}% - "
                "Nivel alto, revisar vaciado."
            )

        elif porcentaje >= 80:
            st.warning(
                f"{thing}: {porcentaje:.1f}% - "
                "Nivel cercano al umbral."
            )

        else:
            st.info(
                f"{thing}: {porcentaje:.1f}% - "
                "Nivel inferior al umbral."
            )

st.caption(
    "Estas alertas son indicativas. No representan "
    "el estado confirmado de capacityLock en Device Shadow."
)

# ==================================================
# EVENTOS POR ORIGEN
# ==================================================

st.subheader("Eventos por origen")

if not eventos.empty:

    conteos = (
        eventos["origin"]
        .fillna("desconocido")
        .value_counts()
        .rename_axis("Origen")
        .reset_index(name="Cantidad")
    )

    st.bar_chart(
        conteos,
        x="Origen",
        y="Cantidad"
    )

else:
    st.info("No hay eventos en este período.")

# ==================================================
# HISTORIAL
# ==================================================

st.subheader("Historial de registros")

df = df.sort_values(
    "fechaUTC",
    ascending=False
)

columnas = [
    "thingName",
    "fechaUTC",
    "recordType",
    "messageId",
    "fillPercent",
    "distanceCm",
    "lidState",
    "mode",
    "event",
    "origin",
    "detail"
]

columnas_disponibles = [
    columna for columna in columnas
    if columna in df.columns
]

st.dataframe(
    df[columnas_disponibles],
    hide_index=True
)

st.download_button(
    "Descargar CSV filtrado",
    data=df.to_csv(index=False).encode("utf-8"),
    file_name="basurero_reporte.csv",
    mime="text/csv"
)

st.divider()

st.caption(
    "Fuente: DynamoDB en AWS us-east-2. "
    "Consulta directa con Boto3. "
    "Caché de 60 segundos y actualización manual disponible. "
    "El historial puede incluir pruebas simuladas."
)
