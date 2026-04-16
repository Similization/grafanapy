from __future__ import annotations

from typing import Any, Mapping


class DatasourceQueryAPI:
    def __init__(self, transport) -> None:
        self._t = transport

    def query(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        # Grafana expects JSON body and usually `Content-Type: application/json`
        resp = self._t.post("/api/ds/query", json=dict(payload))
        return resp.json()


class AsyncDatasourceQueryAPI:
    def __init__(self, transport) -> None:
        self._t = transport

    async def query(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        resp = await self._t.post("/api/ds/query", json=dict(payload))
        return resp.json()

