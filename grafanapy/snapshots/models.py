from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Mapping, Optional

from grafanapy.time import TimeRange


FillStrategy = Literal["null", "previous", "zero"]


@dataclass(frozen=True)
class SnapshotBuildOptions:
    name: str
    time_range: TimeRange = TimeRange()
    variables: Optional[Mapping[str, str]] = None

    expires_seconds: int = 30 * 24 * 60 * 60
    external: bool = True

    query_strategy: Literal["via_grafana", "direct", "hybrid"] = "hybrid"

    # /api/ds/query tuning
    max_data_points: int = 1000
    interval_ms: Optional[int] = None

    # Full points options (MVP: plumbing, minimal implementation)
    full_points: bool = True
    fill: FillStrategy = "null"

