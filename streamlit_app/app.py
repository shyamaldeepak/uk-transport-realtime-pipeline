"""Streamlit dashboard for the UK Transport (TfL) real-time pipeline.

Reads from the dbt marts schema (clean, tested tables) rather than parsing
raw JSONB — dbt owns transformation, this just visualizes the result.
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
def load_disruptions() -> pd.DataFrame:
    query = """
        select line_name, status_description, reason, ingested_at
        from marts.fct_disruptions
        order by line_name;
    """
    with get_connection() as conn:
        return pd.read_sql(query, conn)


@st.cache_data(ttl=30)
def load_line_count() -> int:
    query = "select count(*) as n from marts.dim_lines;"
    with get_connection() as conn:
        return int(pd.read_sql(query, conn)["n"].iloc[0])


@st.cache_data(ttl=30)
def load_arrivals() -> pd.DataFrame:
    query = """
        select
            station_name,
            line_name,
            destination_name,
            platform_name,
            seconds_to_arrival,
            ingested_at
        from marts.fct_arrivals
        order by seconds_to_arrival asc;
    """
    with get_connection() as conn:
        return pd.read_sql(query, conn)


@st.cache_data(ttl=30)
def load_reliability() -> pd.DataFrame:
    query = """
        select day, station_name, line_name, avg_seconds_to_arrival,
               arrivals_tracked, disruption_count
        from marts.mart_station_reliability
        order by day desc, station_name;
    """
    with get_connection() as conn:
        return pd.read_sql(query, conn)


@st.cache_data(ttl=30)
def load_ingestion_history() -> pd.DataFrame:
    query = """
        select date_trunc('minute', ingested_at) as minute, count(*) as snapshots
        from raw.tfl_arrivals
        group by 1
        order by 1;
    """
    with get_connection() as conn:
        return pd.read_sql(query, conn)


#
st.title("UK Transport Live Dashboard")
st.caption(
    "Live London Underground arrivals + line status, polled from the TfL "
    "Unified API every 2 minutes and modeled with dbt. See the project "
    "README for the full pipeline."
)

if st.button("Refresh now"):
    st.cache_data.clear()

try:
    disruptions = load_disruptions()
    total_lines = load_line_count()
    arrivals = load_arrivals()
    reliability = load_reliability()
    history = load_ingestion_history()
except Exception as exc:
    st.error(
        f"Could not read from the marts schema: {exc}\n\n"
        "Has `dbt build` run yet? See README for how to trigger the "
        "dbt_transform DAG."
    )
    st.stop()

if arrivals.empty:
    st.warning(
        "No data yet — the ingestion + dbt DAGs may not have run. See "
        "README for how to trigger them."
    )
    st.stop()

disrupted = len(disruptions)
good_service = max(total_lines - disrupted, 0)

col1, col2, col3 = st.columns(3)
col1.metric("Lines with good service", good_service)
col2.metric("Lines with disruptions", disrupted)
col3.metric("Arrival predictions tracked", len(arrivals))

st.subheader("Current disruptions")
if disruptions.empty:
    st.success("No disruptions right now — good service across the network.")
else:
    st.dataframe(disruptions, use_container_width=True, hide_index=True)

st.subheader("Next arrivals (soonest first)")
stations = sorted(arrivals["station_name"].dropna().unique())
station_filter = st.multiselect("Filter by station", stations)
filtered = (
    arrivals[arrivals["station_name"].isin(station_filter)] if station_filter else arrivals
)
filtered = filtered.assign(minutes_to_arrival=(filtered["seconds_to_arrival"] / 60).round(1))
st.dataframe(
    filtered[
        ["station_name", "line_name", "destination_name", "platform_name", "minutes_to_arrival"]
    ],
    use_container_width=True,
    hide_index=True,
)

st.subheader("Station reliability (dbt mart)")
st.caption("Average predicted wait and disruption count, from `marts.mart_station_reliability`.")
st.dataframe(reliability, use_container_width=True, hide_index=True)

st.subheader("Ingestion activity (proof the pipeline is live)")
st.line_chart(history.set_index("minute")["snapshots"])
