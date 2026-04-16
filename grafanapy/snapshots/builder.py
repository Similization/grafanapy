from __future__ import annotations

import time
from typing import Any, Mapping, MutableMapping, Optional

from grafanapy.snapshots.models import SnapshotBuildOptions
from grafanapy.snapshots.normalizers import normalize_ds_query_response


def _apply_templating_variables(dashboard: MutableMapping[str, Any], variables: Mapping[str, str]) -> None:
    templating = dashboard.get("templating") or {}
    lst = templating.get("list") or []
    for var in lst:
        name = var.get("name")
        if not name or name not in variables:
            continue
        val = variables[name]
        var["current"] = {"text": val, "value": val, "selected": True}


def _iter_panels(dashboard: Mapping[str, Any]) -> list[MutableMapping[str, Any]]:
    """
    Return a flat list of *all* panels in a dashboard model.

    Grafana can nest panels in different ways depending on version/features:
    - top-level `dashboard["panels"]`
    - row panel: `panel["panels"]` (collapsed rows often keep children here)
    - older layouts: `dashboard["rows"]` with `row["panels"]`
    """

    out: list[MutableMapping[str, Any]] = []

    def visit(node: Any) -> None:
        if isinstance(node, dict):
            # A panel dict
            if "type" in node and ("id" in node or "targets" in node or "gridPos" in node):
                out.append(node)  # include row panels too; queries will be skipped if no targets

            for key in ("panels", "rows", "collapsed"):
                child = node.get(key)
                if isinstance(child, list):
                    for item in child:
                        visit(item)
        elif isinstance(node, list):
            for item in node:
                visit(item)

    visit(dashboard.get("panels") or [])
    visit(dashboard.get("rows") or [])
    return out


def _build_scoped_vars(variables: Optional[Mapping[str, str]]) -> dict[str, Any]:
    if not variables:
        return {}
    scoped: dict[str, Any] = {}
    for k, v in variables.items():
        scoped[k] = {"text": v, "value": v}
    return scoped


def _infer_interval_ms(from_ms: int, to_ms: int, max_data_points: int) -> int:
    span = max(0, to_ms - from_ms)
    if span == 0:
        return 1000
    return max(1, int(span / max(1, max_data_points)))


def build_snapshot_payload(
    *,
    dashboard_model: MutableMapping[str, Any],
    name: str,
    expires: int,
    external: bool,
) -> dict[str, Any]:
    return {
        "dashboard": dashboard_model,
        "name": name,
        "expires": expires,
        "external": external,
        "key": "",
        "deleteKey": "",
    }


class SnapshotBuilderCore:
    """
    Transport-agnostic snapshot builder.

    Concrete wrappers provide: get_dashboard(uid), ds_query(payload), create_snapshot(payload).
    """

    def __init__(self) -> None:
        pass

    def _prepare_dashboard(
        self,
        dashboard: MutableMapping[str, Any],
        *,
        variables: Optional[Mapping[str, str]],
    ) -> None:
        if variables:
            _apply_templating_variables(dashboard, variables)

    def _build_ds_query_payload_for_panel(
        self,
        *,
        panel: Mapping[str, Any],
        from_ms: int,
        to_ms: int,
        variables: Optional[Mapping[str, str]],
        max_data_points: int,
        interval_ms: Optional[int],
    ) -> Optional[dict[str, Any]]:
        targets = panel.get("targets") or []
        if not isinstance(targets, list) or not targets:
            return None

        scoped_vars = _build_scoped_vars(variables)
        interval = interval_ms or _infer_interval_ms(from_ms, to_ms, max_data_points)
        # Grafana expects epoch ms as strings in many cases.
        return {
            "from": str(from_ms),
            "to": str(to_ms),
            "intervalMs": interval,
            "maxDataPoints": max_data_points,
            "queries": [
                {
                    **t,
                    "refId": t.get("refId") or chr(ord("A") + i),
                    "scopedVars": scoped_vars,
                }
                for i, t in enumerate(targets)
                if isinstance(t, dict)
            ],
        }

    def build_dashboard_snapshot_model(
        self,
        *,
        dashboard_model: MutableMapping[str, Any],
        options: SnapshotBuildOptions,
        ds_query_func,
    ) -> MutableMapping[str, Any]:
        from_ms, to_ms = options.time_range.to_epoch_ms()

        self._prepare_dashboard(dashboard_model, variables=options.variables)

        if options.query_strategy in ("via_grafana", "hybrid"):
            for panel in _iter_panels(dashboard_model):
                q = self._build_ds_query_payload_for_panel(
                    panel=panel,
                    from_ms=from_ms,
                    to_ms=to_ms,
                    variables=options.variables,
                    max_data_points=options.max_data_points,
                    interval_ms=options.interval_ms,
                )
                if not q:
                    continue
                raw = ds_query_func(q)
                normalized = normalize_ds_query_response(raw, full_points=options.full_points, fill=options.fill)
                # This key is not fully standardized; we treat it as our embedded payload.
                panel["snapshotData"] = normalized

        return dashboard_model

    @staticmethod
    def make_default_name(name: str) -> str:
        return f"{name} — {time.strftime('%Y-%m-%d %H:%M')}"

