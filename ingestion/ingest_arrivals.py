"""Poll TfL StopPoint Arrivals for a configured set of stations and land raw JSON in Postgres."""
from __future__ import annotations

import json
import logging
import os

from db import get_connection
from tfl_client import TflClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Starter set of major London Underground stations (StopPoint / Naptan IDs).
# Verify/extend via: https://api.tfl.gov.uk/StopPoint/Search/<name>
DEFAULT_STOP_POINTS = {
    "940GZZLUKSX": "King's Cross St. Pancras",
    "940GZZLUOXC": "Oxford Circus",
    "940GZZLULVT": "Liverpool Street",
    "940GZZLUWLO": "Waterloo",
    "940GZZLUVIC": "Victoria",
}


def stop_points() -> dict[str, str]:
    env_value = os.environ.get("TFL_STOP_POINTS")
    if not env_value:
        return DEFAULT_STOP_POINTS
    return {code: code for code in env_value.split(",") if code}


def run() -> int:
    client = TflClient()
    rows_inserted = 0
    with get_connection() as conn:
        with conn.cursor() as cur:
            for stop_point_id, name in stop_points().items():
                try:
                    payload = client.arrivals(stop_point_id)
                except Exception:
                    logger.exception("Failed to fetch arrivals for %s (%s)", stop_point_id, name)
                    continue
                cur.execute(
                    """
                    INSERT INTO raw.tfl_arrivals (stop_point_id, payload)
                    VALUES (%s, %s)
                    """,
                    (stop_point_id, json.dumps(payload)),
                )
                rows_inserted += 1
                logger.info("Ingested %d arrival predictions for %s", len(payload), name)
        conn.commit()
    return rows_inserted


if __name__ == "__main__":
    run()
