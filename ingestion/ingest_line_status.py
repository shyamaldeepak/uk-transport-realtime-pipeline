"""Poll TfL Line Status for a configured set of lines and land raw JSON in Postgres."""
from __future__ import annotations

import json
import logging
import os

from db import get_connection
from tfl_client import TflClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DEFAULT_LINES = [
    "bakerloo",
    "central",
    "circle",
    "district",
    "hammersmith-city",
    "jubilee",
    "metropolitan",
    "northern",
    "piccadilly",
    "victoria",
    "waterloo-city",
]


def lines() -> list[str]:
    env_value = os.environ.get("TFL_LINES")
    if not env_value:
        return DEFAULT_LINES
    return [line for line in env_value.split(",") if line]


def run() -> int:
    client = TflClient()
    rows_inserted = 0
    with get_connection() as conn:
        with conn.cursor() as cur:
            try:
                payload = client.line_status(lines())
            except Exception:
                logger.exception("Failed to fetch line status")
                return 0
            for line_entry in payload:
                cur.execute(
                    """
                    INSERT INTO raw.tfl_line_status (line_id, payload)
                    VALUES (%s, %s)
                    """,
                    (line_entry.get("id", "unknown"), json.dumps(line_entry)),
                )
                rows_inserted += 1
        conn.commit()
    logger.info("Ingested status for %d lines", rows_inserted)
    return rows_inserted


if __name__ == "__main__":
    run()
