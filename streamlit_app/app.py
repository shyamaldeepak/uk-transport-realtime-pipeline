"""Streamlit dashboard for the UK Transport (TfL) real-time pipeline.

Reads directly from the `raw` landing tables. This is a stand-in reporting
layer while the dbt staging/marts models (Phase 3) aren't built yet — once
they exist, this should query the marts schema instead of parsing JSONB
here.
"""
from __future__ import annotations

import os

import pandas as pd
import psycopg2
import streamlit as st

st.set_page_config(page_title="UK Transport Live Dashboard", layout="wide")

DEFAULT_DSN = "postgresql://tfl_admin:tfl_admin@localhost:5434/tfl"


def get_connection():
    dsn = os.environ.get("TFL_POSTGRES_DSN", DEFAULT_DSN)
    return psycopg2.connect(dsn)


@st.cache_data(ttl=30)
def load_line_status() -> pd.DataFrame:
    query = """
        WITH latest AS (
            SELECT DISTINCT ON (line_id) line_id, payload, ingested_at
            FROM raw.tfl_line_status
            ORDER BY line_id, ingested_at DESC
        )
        SELECT
            latest.line_id,
            latest.payload ->> 'name' AS line_name,
            status ->> 'statusSeverityDescription' AS status,
            status ->> 'reason' AS reason,
            latest.ingested_at
        FROM latest, jsonb_array_elements(latest.payload -> 'lineStatuses') AS status
        ORDER BY latest.line_id;
    """
    with get_connection() as conn:
        return pd.read_sql(query, conn)


@st.cache_data(ttl=30)
def load_arrivals() -> pd.DataFrame:
    query = """
        WITH latest AS (
            SELECT DISTINCT ON (stop_point_id) stop_point_id, payload, ingested_at
            FROM raw.tfl_arrivals
            ORDER BY stop_point_id, ingested_at DESC
        )
        SELECT
            elem ->> 'stationName' AS station,
            elem ->> 'lineName' AS line,
            elem ->> 'platformName' AS platform,
            elem ->> 'destinationName' AS destination,
            (elem ->> 'timeToStation')::int AS seconds_to_arrival,
            latest.ingested_at
        FROM latest, jsonb_array_elements(latest.payload) AS elem
        ORDER BY seconds_to_arrival ASC;
    """
    with get_connection() as conn:
        return pd.read_sql(query, conn)


@st.cache_data(ttl=30)
def load_ingestion_history() -> pd.DataFrame:
    query = """
        SELECT date_trunc('minute', ingested_at) AS minute, count(*) AS snapshots
        FROM raw.tfl_arrivals
        GROUP BY 1
        ORDER BY 1;
    """
    with get_connection() as conn:
        return pd.read_sql(query, conn)


st.title("UK Transport Live Dashboard")
st.caption(
    "Live London Underground arrivals + line status, polled from the TfL "
    "Unified API every 2 minutes. See the project README for the full "
    "pipeline."
)

if st.button("Refresh now"):
    st.cache_data.clear()

try:
    line_status = load_line_status()
    arrivals = load_arrivals()
    history = load_ingestion_history()
except Exception as exc:
    st.error(f"Could not read from Postgres: {exc}")
    st.stop()

if line_status.empty or arrivals.empty:
    st.warning(
        "No data yet — the ingestion DAG may not have run. See README for "
        "how to trigger it."
    )
    st.stop()

good_service = int((line_status["status"] == "Good Service").sum())
disrupted = len(line_status) - good_service

col1, col2, col3 = st.columns(3)
col1.metric("Lines with good service", good_service)
col2.metric("Lines with disruptions", disrupted)
col3.metric("Arrival predictions tracked", len(arrivals))

st.subheader("Line status")
st.dataframe(
    line_status[["line_name", "status", "reason", "ingested_at"]],
    use_container_width=True,
    hide_index=True,
)

st.subheader("Next arrivals (soonest first)")
stations = sorted(arrivals["station"].dropna().unique())
station_filter = st.multiselect("Filter by station", stations)
filtered = arrivals[arrivals["station"].isin(station_filter)] if station_filter else arrivals
filtered = filtered.assign(minutes_to_arrival=(filtered["seconds_to_arrival"] / 60).round(1))
st.dataframe(
    filtered[["station", "line", "destination", "platform", "minutes_to_arrival"]],
    use_container_width=True,
    hide_index=True,
)

st.subheader("Ingestion activity (proof the pipeline is live)")
st.line_chart(history.set_index("minute")["snapshots"])
