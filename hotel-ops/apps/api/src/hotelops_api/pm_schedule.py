"""Preventive maintenance next-due calculation."""

from __future__ import annotations

from datetime import date, timedelta


def next_due(last_done: date | None, *, interval_days: int, today: date | None = None) -> date:
    if interval_days < 1:
        raise ValueError("interval_days must be >= 1")
    base = last_done or (today or date.today())
    if last_done is None:
        return base
    return last_done + timedelta(days=interval_days)


def is_due(next_due_date: date, *, today: date | None = None) -> bool:
    return next_due_date <= (today or date.today())
