from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional, Union


TimeLike = Union[str, int, float, datetime]


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _parse_now_relative(expr: str, now: datetime) -> datetime:
    expr = expr.strip()
    if expr == "now":
        return now
    if not expr.startswith("now-"):
        raise ValueError(f"Unsupported time expression: {expr!r}")

    tail = expr[len("now-") :]
    num = ""
    unit = ""
    for ch in tail:
        if ch.isdigit():
            num += ch
        else:
            unit += ch
    if not num or not unit:
        raise ValueError(f"Unsupported time expression: {expr!r}")

    n = int(num)
    unit = unit.strip().lower()
    if unit == "s":
        delta = timedelta(seconds=n)
    elif unit == "m":
        delta = timedelta(minutes=n)
    elif unit == "h":
        delta = timedelta(hours=n)
    elif unit == "d":
        delta = timedelta(days=n)
    elif unit == "w":
        delta = timedelta(weeks=n)
    else:
        raise ValueError(f"Unsupported unit in time expression: {expr!r}")
    return now - delta


def to_epoch_ms(value: TimeLike, *, now: Optional[datetime] = None) -> int:
    if now is None:
        now = _now_utc()

    if isinstance(value, (int, float)):
        # assume seconds if too small, ms if already in ms
        v = float(value)
        return int(v if v > 10_000_000_000 else v * 1000)

    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return int(value.timestamp() * 1000)

    if isinstance(value, str):
        dt = _parse_now_relative(value, now=now)
        return int(dt.timestamp() * 1000)

    raise TypeError(f"Unsupported time type: {type(value)!r}")


@dataclass(frozen=True)
class TimeRange:
    from_: TimeLike = "now-6h"
    to: TimeLike = "now"

    def to_epoch_ms(self, *, now: Optional[datetime] = None) -> tuple[int, int]:
        start = to_epoch_ms(self.from_, now=now)
        end = to_epoch_ms(self.to, now=now)
        return start, end

