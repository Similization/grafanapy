from __future__ import annotations

from typing import Any, Optional

from grafanapy.api.snapshots import SnapshotRef
from grafanapy.snapshots.builder import SnapshotBuilderCore, build_snapshot_payload
from grafanapy.snapshots.models import SnapshotBuildOptions


class SnapshotBuilder:
    """Sync UI-like snapshot builder (uses Grafana backend query API)."""

    def __init__(self, client) -> None:
        self._client = client
        self._core = SnapshotBuilderCore()

    def create_ui_like_dashboard_snapshot(self, dashboard_uid: str, *, options: SnapshotBuildOptions) -> SnapshotRef:
        raw = self._client.dashboards.get_by_uid(dashboard_uid)
        dash_model = raw.get("dashboard")
        if not isinstance(dash_model, dict):
            raise ValueError("Unexpected dashboard response shape: missing 'dashboard'")

        built = self._core.build_dashboard_snapshot_model(
            dashboard_model=dash_model,
            options=options,
            ds_query_func=self._client.ds.query,
        )

        payload = build_snapshot_payload(
            dashboard_model=built,
            name=self._core.make_default_name(options.name),
            expires=options.expires_seconds,
            external=options.external,
        )
        return self._client.snapshots_api.create(payload)

