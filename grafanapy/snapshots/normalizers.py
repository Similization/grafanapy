from __future__ import annotations

import math
from typing import Any, Mapping, MutableMapping, Optional


def _detect_time_field_index(fields: list[dict[str, Any]]) -> Optional[int]:
    for i, f in enumerate(fields):
        if f.get("type") == "time":
            return i
        name = (f.get("name") or "").lower()
        if name in ("time", "timestamp"):
            return i
    return None


def _align_series(
    *,
    ts: list[int],
    vs: list[Any],
    start_ms: int,
    end_ms: int,
    step_ms: int,
    fill: str,
) -> dict[str, list[Any]]:
    if step_ms <= 0:
        return {"ts": ts, "values": vs}

    # build map for quick lookup (latest wins)
    m: dict[int, Any] = {}
    for t, v in zip(ts, vs):
        if isinstance(t, (int, float)):
            m[int(t)] = v

    grid_ts: list[int] = []
    grid_vals: list[Any] = []

    prev = None
    t = start_ms - (start_ms % step_ms)
    while t <= end_ms:
        grid_ts.append(t)
        if t in m:
            prev = m[t]
            grid_vals.append(m[t])
        else:
            if fill == "previous":
                grid_vals.append(prev)
            elif fill == "zero":
                grid_vals.append(0)
            else:
                grid_vals.append(None)
        t += step_ms

    return {"ts": grid_ts, "values": grid_vals}


def _gcd(a: int, b: int) -> int:
    while b:
        a, b = b, a % b
    return abs(a)


def _infer_step_ms(ts: list[int], start_ms: int, end_ms: int) -> int:
    # Prefer deriving step from actual points.
    if len(ts) >= 3:
        diffs = [b - a for a, b in zip(ts, ts[1:]) if b > a]
        if diffs:
            g = diffs[0]
            for d in diffs[1:]:
                g = _gcd(g, d)
            if g > 0:
                return g

    if len(ts) == 2:
        diff = end_ms - start_ms
        if diff > 0 and diff % 2 == 0:
            # Heuristic: likely one missing midpoint.
            return diff // 2
        return max(1, diff)

    # Fallback: keep original points
    return 0


def normalize_ds_query_response(payload: Mapping[str, Any], *, full_points: bool, fill: str) -> dict[str, Any]:
    """
    Normalize Grafana `/api/ds/query` response for snapshot embedding.

    Supported shapes (best-effort):

    - DataFrame-like:
      `results[refId].frames[].schema.fields` + `frames[].data.values`

    - Series points:
      `results[refId].series[].points = [[value, ts], ...]`

    We align time series to a uniform time grid and fill missing points according to `fill`.
    Unknown shapes are preserved.
    """
    out: dict[str, Any] = dict(payload)
    if not full_points:
        return out

    results = out.get("results")
    if not isinstance(results, dict):
        return out

    for ref_id, res in list(results.items()):
        if not isinstance(res, dict):
            continue

        # Legacy-ish shape some datasources return:
        # results[refId].series = [{name: str, points: [[value, ts], ...]}, ...]
        series = res.get("series")
        if isinstance(series, list) and series:
            for s in series:
                if not isinstance(s, dict):
                    continue
                points = s.get("points")
                if not isinstance(points, list) or not points:
                    continue
                ts: list[int] = []
                vs: list[Any] = []
                for p in points:
                    if not isinstance(p, (list, tuple)) or len(p) < 2:
                        continue
                    v, t = p[0], p[1]
                    if isinstance(t, (int, float)):
                        ts.append(int(t))
                        vs.append(v)
                if len(ts) < 2:
                    continue
                start_ms = min(ts)
                end_ms = max(ts)
                step_ms = _infer_step_ms(sorted(ts), start_ms, end_ms)
                aligned = _align_series(ts=ts, vs=vs, start_ms=start_ms, end_ms=end_ms, step_ms=step_ms, fill=fill)
                s["points"] = [[v, t] for v, t in zip(aligned["values"], aligned["ts"])]

        frames = res.get("frames")
        if not isinstance(frames, list):
            continue

        for frame in frames:
            if not isinstance(frame, dict):
                continue
            schema = frame.get("schema") or {}
            fields = (schema.get("fields") or []) if isinstance(schema, dict) else []
            if not isinstance(fields, list) or not fields:
                continue
            time_idx = _detect_time_field_index([f for f in fields if isinstance(f, dict)])
            if time_idx is None:
                continue

            data = frame.get("data") or {}
            values = data.get("values") if isinstance(data, dict) else None
            if not isinstance(values, list) or len(values) <= time_idx:
                continue

            time_values = values[time_idx]
            if not isinstance(time_values, list) or not time_values:
                continue

            # pick the first non-time numeric field to normalize (MVP)
            val_idx = None
            for i, f in enumerate(fields):
                if i == time_idx or not isinstance(f, dict):
                    continue
                if f.get("type") in ("number", "int64", "float64"):
                    val_idx = i
                    break
            if val_idx is None or val_idx >= len(values) or not isinstance(values[val_idx], list):
                continue

            ts = [int(t) for t in time_values if isinstance(t, (int, float))]
            vs = list(values[val_idx])
            if not ts:
                continue

            start_ms = min(ts)
            end_ms = max(ts)
            step_ms = _infer_step_ms(ts, start_ms, end_ms)
            aligned = _align_series(ts=ts, vs=vs, start_ms=start_ms, end_ms=end_ms, step_ms=step_ms, fill=fill)

            # write back aligned arrays
            values[time_idx] = aligned["ts"]
            values[val_idx] = aligned["values"]

    return out

