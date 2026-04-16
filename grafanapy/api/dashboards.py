from __future__ import annotations

from typing import Any


class DashboardAPI:
    def __init__(self, transport) -> None:
        self._t = transport

    def get_by_uid(self, uid: str) -> dict[str, Any]:
        resp = self._t.get(f"/api/dashboards/uid/{uid}")
        return resp.json()


class AsyncDashboardAPI:
    def __init__(self, transport) -> None:
        self._t = transport

    async def get_by_uid(self, uid: str) -> dict[str, Any]:
        resp = await self._t.get(f"/api/dashboards/uid/{uid}")
        return resp.json()

