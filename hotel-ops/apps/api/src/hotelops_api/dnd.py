"""DND / MUR duration helpers."""

from __future__ import annotations

from datetime import UTC, datetime


def duration_minutes(activated_at: datetime | None, *, now: datetime | None = None) -> int | None:
    if activated_at is None:
        return None
    current = now or datetime.now(UTC)
    if activated_at.tzinfo is None:
        activated_at = activated_at.replace(tzinfo=UTC)
    if current.tzinfo is None:
        current = current.replace(tzinfo=UTC)
    seconds = (current - activated_at).total_seconds()
    if seconds < 0:
        return 0
    return int(seconds // 60)


def is_exceeded(
    activated_at: datetime | None,
    *,
    threshold_minutes: int,
    now: datetime | None = None,
) -> bool:
    mins = duration_minutes(activated_at, now=now)
    if mins is None:
        return False
    return mins >= threshold_minutes
