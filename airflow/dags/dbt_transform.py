"""Run `dbt build` (seed + run + test) against the raw TfL landing tables.

Scheduled every 10 minutes — offset from the 2-minute ingestion cadence so
there's always fresh raw data to transform. `dbt build` is cheap and
idempotent at this data volume (sub-second), so a time-based schedule is
simpler than wiring up Airflow Datasets for this project's scale.
"""
from __future__ import annotations

import datetime

from airflow.decorators import dag
from airflow.operators.bash import BashOperator

DBT_DIR = "/opt/airflow/dbt"

default_args = {
    "owner": "data-eng",
    "retries": 1,
    "retry_delay": datetime.timedelta(minutes=1),
}


@dag(
    dag_id="dbt_transform",
    description="Run dbt build against the raw TfL landing tables",
    schedule="*/10 * * * *",
    start_date=datetime.datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    default_args=default_args,
    tags=["tfl", "dbt"],
)
def dbt_transform():
    BashOperator(
        task_id="dbt_build",
        bash_command=f"cd {DBT_DIR} && dbt build --profiles-dir .",
    )


dbt_transform()
