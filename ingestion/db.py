"""Postgres connection helper shared by the ingestion scripts."""
from __future__ import annotations

import os

import psycopg2


def get_connection():
    dsn = os.environ.get("TFL_POSTGRES_DSN")
    if not dsn:
        raise RuntimeError(
            "TFL_POSTGRES_DSN is not set. Example: "
            "postgresql://tfl_admin:tfl_admin@localhost:5432/tfl"
        )
    return psycopg2.connect(dsn)
