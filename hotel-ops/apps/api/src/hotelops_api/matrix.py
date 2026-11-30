"""Matrix auto-assign: floor patterns → attendant tasksheets."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class MatrixPattern:
    floor_id: str
    attendant_id: str


@dataclass(frozen=True, slots=True)
class Assignment:
    location_id: str
    floor_id: str
    attendant_id: str


def assign_rooms(
    *,
    rooms: list[tuple[str, str]],
    patterns: list[MatrixPattern],
    attendant_ids: list[str],
) -> list[Assignment]:
    """
    rooms: list of (location_id, floor_id)
    patterns: floor_id → attendant_id
    Unmatched floors round-robin across attendant_ids.
    """
    if not attendant_ids:
        raise ValueError("at least one attendant required")
    by_floor = {p.floor_id: p.attendant_id for p in patterns}
    rr = 0
    out: list[Assignment] = []
    for location_id, floor_id in rooms:
        attendant_id = by_floor.get(floor_id)
        if attendant_id is None or attendant_id not in attendant_ids:
            attendant_id = attendant_ids[rr % len(attendant_ids)]
            rr += 1
        out.append(
            Assignment(location_id=location_id, floor_id=floor_id, attendant_id=attendant_id)
        )
    return out
