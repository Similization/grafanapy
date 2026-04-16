from __future__ import annotations

from typing import Any, Optional

from grafanapy.api import DashboardAPI, DatasourceQueryAPI, HealthAPI, SnapshotAPI
from grafanapy.snapshots import SnapshotBuilder
from grafanapy.transport import SyncHttpxTransport
from grafanapy.transport.base import GrafanaAuth, GrafanaServer, RequestOptions


class GrafanaClient:
    """Synchronous Grafana client (httpx-based)."""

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

        self.transport = SyncHttpxTransport(server=server, auth=auth, options=options, **httpx_kwargs)

        # Low-level API
        self.health = HealthAPI(self.transport)
        self.dashboards = DashboardAPI(self.transport)
        self.ds = DatasourceQueryAPI(self.transport)
        self.snapshots_api = SnapshotAPI(self.transport)

        # High-level services (will be added: ui-like snapshots builder)
        self.snapshots = SnapshotBuilder(self)

    def close(self) -> None:
        self.transport.close()

    def __enter__(self) -> GrafanaClient:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()
