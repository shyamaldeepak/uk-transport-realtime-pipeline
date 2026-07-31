"""Minimal client for the TfL Unified API (https://api.tfl.gov.uk)."""
from __future__ import annotations

import os
from typing import Any

import requests

BASE_URL = "https://api.tfl.gov.uk"


class TflClient:
    def __init__(self, app_key: str | None = None, timeout: int = 10) -> None:
        self.app_key = app_key if app_key is not None else os.environ.get("TFL_APP_KEY", "")
        self.timeout = timeout
        self.session = requests.Session()

    def _get(self, path: str, params: dict | None = None) -> Any:
        query = dict(params or {})
        if self.app_key:
            query["app_key"] = self.app_key
        response = self.session.get(f"{BASE_URL}{path}", params=query, timeout=self.timeout)
        response.raise_for_status()
        return response.json()

    def arrivals(self, stop_point_id: str) -> list[dict]:
        """Live predicted arrivals for a StopPoint (Naptan) ID."""
        return self._get(f"/StopPoint/{stop_point_id}/Arrivals")

    def line_status(self, line_ids: list[str]) -> list[dict]:
        """Current status/disruptions for one or more line IDs."""
        joined = ",".join(line_ids)
        return self._get(f"/Line/{joined}/Status")

    def stop_point(self, stop_point_id: str) -> dict:
        """Metadata (name, lat/lon, modes) for a StopPoint ID."""
        return self._get(f"/StopPoint/{stop_point_id}")
