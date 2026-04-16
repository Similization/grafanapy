from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, ConfigDict


class HealthInfo(BaseModel):
    model_config = ConfigDict(extra="allow")

    database: Optional[str] = None
    version: Optional[str] = None
    commit: Optional[str] = None


class HealthAPI:
    def __init__(self, transport) -> None:
        self._t = transport

    def get(self) -> HealthInfo:
        resp = self._t.get("/api/health")
        return HealthInfo.model_validate(resp.json())


class AsyncHealthAPI:
    def __init__(self, transport) -> None:
        self._t = transport

    async def get(self) -> HealthInfo:
        resp = await self._t.get("/api/health")
        return HealthInfo.model_validate(resp.json())

