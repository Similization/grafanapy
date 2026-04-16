from __future__ import annotations

from typing import Any, Optional

from grafanapy.api import AsyncDashboardAPI, AsyncDatasourceQueryAPI, AsyncHealthAPI, AsyncSnapshotAPI
from grafanapy.snapshots import AsyncSnapshotBuilder
from grafanapy.transport import AsyncHttpxTransport
from grafanapy.transport.base import GrafanaAuth, GrafanaServer, RequestOptions


class AsyncGrafanaClient:
    """Asynchronous Grafana client (httpx-based)."""

    def __init__(
        self,
        host: str = "localhost",
        port: int = 3000,
        token: Optional[str] = None,
        login: Optional[str] = None,
        password: Optional[str] = None,
        protocol: str = "http",
        **httpx_kwargs: Any,
    ):
        server = GrafanaServer(host=host, port=int(port), protocol=protocol)
        auth = GrafanaAuth(token=token, login=login, password=password)
        options = RequestOptions(timeout_s=90.0)

        self.transport = AsyncHttpxTransport(server=server, auth=auth, options=options, **httpx_kwargs)

        # Low-level API
        self.health = AsyncHealthAPI(self.transport)
        self.dashboards = AsyncDashboardAPI(self.transport)
        self.ds = AsyncDatasourceQueryAPI(self.transport)
        self.snapshots_api = AsyncSnapshotAPI(self.transport)

        # High-level services (will be added: ui-like snapshots builder)
        self.snapshots = AsyncSnapshotBuilder(self)

    async def close(self) -> None:
        await self.transport.aclose()

    async def __aenter__(self) -> AsyncGrafanaClient:
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self.close()
