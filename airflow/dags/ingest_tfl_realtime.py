"""Poll TfL for live arrivals + line status and land raw data in Postgres.

Cadence is 2 minutes: a pragmatic "real-time-ish" micro-batch, not true
streaming (see DESIGN.md section 4). The ingestion scripts themselves live in
ingestion/ and are imported here rather than duplicated.
"""
from __future__ import annotations

import datetime

from airflow.decorators import dag, task

default_args = {
    "owner": "data-eng",
    "retries": 2,
    "retry_delay": datetime.timedelta(seconds=30),
}


@dag(
    dag_id="ingest_tfl_realtime",
    description="Poll TfL Unified API for arrivals + line status",
    schedule="*/2 * * * *",
    start_date=datetime.datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    default_args=default_args,
    tags=["tfl", "ingestion"],
)
def ingest_tfl_realtime():
    @task
    def ingest_arrivals() -> int:
        from ingest_arrivals import run

        return run()

    @task
    def ingest_line_status() -> int:
        from ingest_line_status import run

        return run()

    ingest_arrivals()
    ingest_line_status()


ingest_tfl_realtime()
