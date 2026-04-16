from __future__ import annotations

from typing import Any, Mapping, Optional

from pydantic import BaseModel, ConfigDict


class SnapshotRef(BaseModel):
    model_config = ConfigDict(extra="allow")

    key: Optional[str] = None
    deleteKey: Optional[str] = None
    url: Optional[str] = None
    deleteUrl: Optional[str] = None


class SnapshotAPI:
    def __init__(self, transport) -> None:
        self._t = transport

    def list(self) -> list[dict[str, Any]]:
        resp = self._t.get("/api/dashboard/snapshots")
        return resp.json()

    def create(self, payload: Mapping[str, Any]) -> SnapshotRef:
        resp = self._t.post("/api/snapshots", json=dict(payload))
        return SnapshotRef.model_validate(resp.json())

    def delete(self, delete_key: str) -> None:
        self._t.delete(f"/api/snapshots-delete/{delete_key}")


class AsyncSnapshotAPI:
    def __init__(self, transport) -> None:
        self._t = transport

    async def list(self) -> list[dict[str, Any]]:
        resp = await self._t.get("/api/dashboard/snapshots")
        return resp.json()

    async def create(self, payload: Mapping[str, Any]) -> SnapshotRef:
        resp = await self._t.post("/api/snapshots", json=dict(payload))
        return SnapshotRef.model_validate(resp.json())

    async def delete(self, delete_key: str) -> None:
        await self._t.delete(f"/api/snapshots-delete/{delete_key}")

