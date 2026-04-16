from __future__ import annotations

from grafanapy.api.snapshots import SnapshotRef
from grafanapy.snapshots.builder import SnapshotBuilderCore, _iter_panels, build_snapshot_payload
from grafanapy.snapshots.models import SnapshotBuildOptions


class AsyncSnapshotBuilder:
    """Async UI-like snapshot builder (uses Grafana backend query API)."""

    def __init__(self, client) -> None:
        self._client = client
        self._core = SnapshotBuilderCore()

    async def create_ui_like_dashboard_snapshot(self, dashboard_uid: str, *, options: SnapshotBuildOptions) -> SnapshotRef:
        raw = await self._client.dashboards.get_by_uid(dashboard_uid)
        dash_model = raw.get("dashboard")
        if not isinstance(dash_model, dict):
            raise ValueError("Unexpected dashboard response shape: missing 'dashboard'")

        # inline await inside loop to keep core transport-agnostic
        from_ms, to_ms = options.time_range.to_epoch_ms()
        self._core._prepare_dashboard(dash_model, variables=options.variables)

        if options.query_strategy in ("via_grafana", "hybrid"):
            for panel in _iter_panels(dash_model):
                q = self._core._build_ds_query_payload_for_panel(
                    panel=panel,
                    from_ms=from_ms,
                    to_ms=to_ms,
                    variables=options.variables,
                    max_data_points=options.max_data_points,
                    interval_ms=options.interval_ms,
                )
                if not q:
                    continue
                raw_result = await self._client.ds.query(q)
                from grafanapy.snapshots.normalizers import normalize_ds_query_response

                panel["snapshotData"] = normalize_ds_query_response(
                    raw_result, full_points=options.full_points, fill=options.fill
                )

        payload = build_snapshot_payload(
            dashboard_model=dash_model,
            name=self._core.make_default_name(options.name),
            expires=options.expires_seconds,
            external=options.external,
        )
        return await self._client.snapshots_api.create(payload)

