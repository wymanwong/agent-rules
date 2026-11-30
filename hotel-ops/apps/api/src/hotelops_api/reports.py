"""Column builders for operational reports."""

from __future__ import annotations

from collections import Counter
from datetime import date
from typing import Any

from hotelops_api.domain import (
    CleaningOrderStatus,
    LocationKind,
    PropertyId,
    RoomStatusCode,
)
from hotelops_api.dnd import duration_minutes


ReportId = str

REPORT_CATALOG: list[dict[str, str]] = [
    {"id": "daily_cleaning_stats", "name": "Daily Cleaning Stats"},
    {"id": "room_status", "name": "Room Status"},
    {"id": "hk_productivity", "name": "HK Productivity"},
    {"id": "dnd_duration", "name": "DND Duration"},
    {"id": "inspection", "name": "Inspection"},
    {"id": "job_summary", "name": "Job Summary"},
    {"id": "maintenance_summary", "name": "Maintenance Summary"},
    {"id": "concierge_summary", "name": "Concierge Summary"},
    {"id": "services_summary", "name": "Guest Services Summary"},
]


def build_report(
    store: Any,
    *,
    report_id: ReportId,
    property_id: PropertyId,
    building_id: str | None = None,
    work_date: date | None = None,
) -> dict[str, Any]:
    work_date = work_date or date.today()
    if report_id == "daily_cleaning_stats":
        return _daily_cleaning_stats(store, property_id, work_date)
    if report_id == "room_status":
        return _room_status(store, property_id, building_id)
    if report_id == "hk_productivity":
        return _hk_productivity(store, property_id, work_date)
    if report_id == "dnd_duration":
        return _dnd_duration(store, property_id)
    if report_id == "inspection":
        return _inspection(store, property_id, work_date)
    if report_id == "job_summary":
        return _job_summary(store, property_id, work_date)
    if report_id == "maintenance_summary":
        return _maintenance_summary(store, property_id, work_date)
    if report_id == "concierge_summary":
        return _concierge_summary(store, property_id, work_date)
    if report_id == "services_summary":
        return _services_summary(store, property_id, work_date)
    raise ValueError(f"unknown report: {report_id}")


def _daily_cleaning_stats(store: Any, property_id: PropertyId, work_date: date) -> dict[str, Any]:
    columns = ["status", "count"]
    counts: Counter[str] = Counter()
    for order in store.cleaning_orders.values():
        if order.property_id != property_id:
            continue
        if order.created_at.date() != work_date:
            continue
        counts[order.status.value] += 1
    rows = [[status, str(counts.get(status, 0))] for status in CleaningOrderStatus]
    return {"report_id": "daily_cleaning_stats", "columns": columns, "rows": rows, "work_date": work_date.isoformat()}


def _room_status(store: Any, property_id: PropertyId, building_id: str | None) -> dict[str, Any]:
    columns = ["building", "floor", "location", "room_status", "stay_status"]
    rows: list[list[str]] = []
    for loc in store.locations_for(property_id):
        if loc.kind != LocationKind.ROOM:
            continue
        if building_id and str(loc.building_id) != building_id:
            continue
        building = store.buildings[loc.building_id]
        floor = store.floors[loc.floor_id]
        rows.append(
            [
                building.name,
                floor.name,
                loc.name,
                loc.room_status_code.value if loc.room_status_code else "",
                loc.stay_status.value,
            ]
        )
    return {"report_id": "room_status", "columns": columns, "rows": rows, "work_date": date.today().isoformat()}


def _hk_productivity(store: Any, property_id: PropertyId, work_date: date) -> dict[str, Any]:
    columns = ["attendant_id", "completed", "in_progress", "open"]
    stats: dict[str, Counter[str]] = {}
    for order in store.cleaning_orders.values():
        if order.property_id != property_id or order.created_at.date() != work_date:
            continue
        aid = str(order.assigned_to or "unassigned")
        stats.setdefault(aid, Counter())[order.status.value] += 1
    rows = []
    for aid, c in sorted(stats.items()):
        rows.append(
            [
                aid,
                str(c.get(CleaningOrderStatus.COMPLETE.value, 0)),
                str(c.get(CleaningOrderStatus.IN_PROGRESS.value, 0)),
                str(c.get(CleaningOrderStatus.OPEN.value, 0)),
            ]
        )
    return {"report_id": "hk_productivity", "columns": columns, "rows": rows, "work_date": work_date.isoformat()}


def _dnd_duration(store: Any, property_id: PropertyId) -> dict[str, Any]:
    columns = ["location", "dnd_minutes", "mur_minutes"]
    rows: list[list[str]] = []
    for loc in store.locations_for(property_id):
        dnd = duration_minutes(loc.dnd_activated_at)
        mur = duration_minutes(loc.mur_activated_at)
        if dnd is None and mur is None:
            continue
        rows.append([loc.name, str(dnd or ""), str(mur or "")])
    return {"report_id": "dnd_duration", "columns": columns, "rows": rows, "work_date": date.today().isoformat()}


def _inspection(store: Any, property_id: PropertyId, work_date: date) -> dict[str, Any]:
    columns = ["order_number", "locations", "room_status", "completed_at"]
    rows: list[list[str]] = []
    for order in store.cleaning_orders_for(property_id, tab="closed"):
        if order.status != CleaningOrderStatus.COMPLETE:
            continue
        if order.completed_at and order.completed_at.date() != work_date:
            continue
        if order.room_status_code not in {RoomStatusCode.VI, RoomStatusCode.OI}:
            continue
        names = ",".join(store.locations[lid].name for lid in order.location_ids if lid in store.locations)
        rows.append(
            [
                order.order_number,
                names,
                order.room_status_code.value if order.room_status_code else "",
                order.completed_at.isoformat() if order.completed_at else "",
            ]
        )
    return {"report_id": "inspection", "columns": columns, "rows": rows, "work_date": work_date.isoformat()}


def _job_summary(store: Any, property_id: PropertyId, work_date: date) -> dict[str, Any]:
    columns = ["order_number", "title", "status", "courtesy_call", "location"]
    rows: list[list[str]] = []
    for job in store.jobs_for(property_id):
        if job.created_at.date() != work_date:
            continue
        loc = store.locations.get(job.location_id)
        rows.append(
            [
                job.order_number,
                job.title,
                job.status.value,
                "yes" if job.courtesy_call else "no",
                loc.name if loc else "",
            ]
        )
    return {"report_id": "job_summary", "columns": columns, "rows": rows, "work_date": work_date.isoformat()}


def _maintenance_summary(store: Any, property_id: PropertyId, work_date: date) -> dict[str, Any]:
    columns = ["id", "title", "status", "location", "created_at"]
    rows: list[list[str]] = []
    for order in store.maintenance_for(property_id):
        if order.created_at.date() != work_date:
            continue
        loc = store.locations.get(order.location_id)
        rows.append(
            [
                str(order.id),
                order.title,
                order.status.value,
                loc.name if loc else "",
                order.created_at.isoformat(),
            ]
        )
    return {
        "report_id": "maintenance_summary",
        "columns": columns,
        "rows": rows,
        "work_date": work_date.isoformat(),
    }


def _concierge_summary(store: Any, property_id: PropertyId, work_date: date) -> dict[str, Any]:
    columns = ["order_number", "kind", "guest", "status"]
    rows: list[list[str]] = []
    for order in store.concierge_for(property_id):
        if order.created_at.date() != work_date:
            continue
        rows.append([order.order_number, order.kind.value, order.guest_name, order.status.value])
    return {
        "report_id": "concierge_summary",
        "columns": columns,
        "rows": rows,
        "work_date": work_date.isoformat(),
    }


def _services_summary(store: Any, property_id: PropertyId, work_date: date) -> dict[str, Any]:
    columns = ["kind", "title", "guest", "status"]
    rows: list[list[str]] = []
    for order in store.service_orders_for(property_id):
        if order.created_at.date() != work_date:
            continue
        rows.append([order.kind, order.title, order.guest_name, order.status])
    return {
        "report_id": "services_summary",
        "columns": columns,
        "rows": rows,
        "work_date": work_date.isoformat(),
    }


def to_csv(payload: dict[str, Any]) -> str:
    lines = [",".join(payload["columns"])]
    for row in payload["rows"]:
        lines.append(",".join(_csv_escape(cell) for cell in row))
    return "\n".join(lines) + "\n"


def _csv_escape(value: str) -> str:
    if any(ch in value for ch in ",\"\n"):
        return '"' + value.replace('"', '""') + '"'
    return value


def to_pdf(payload: dict[str, Any], title: str) -> bytes:
    """Minimal single-page PDF (no external deps)."""
    lines = [title, f"Date: {payload.get('work_date', '')}", ""]
    lines.append(" | ".join(payload["columns"]))
    lines.append("-" * 72)
    for row in payload["rows"][:80]:
        lines.append(" | ".join(row))
    if len(payload["rows"]) > 80:
        lines.append(f"... {len(payload['rows']) - 80} more rows")
    content_lines = []
    y = 800
    content_lines.append("BT /F1 10 Tf 40 820 Td (HotelOps Report) Tj ET")
    for line in lines:
        safe = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        content_lines.append(f"BT /F1 9 Tf 40 {y} Td ({safe[:110]}) Tj ET")
        y -= 12
        if y < 40:
            break
    stream = "\n".join(content_lines).encode("latin-1", errors="replace")
    objects: list[bytes] = []
    objects.append(b"1 0 obj<< /Type /Catalog /Pages 2 0 R >>endobj\n")
    objects.append(b"2 0 obj<< /Type /Pages /Kids [3 0 R] /Count 1 >>endobj\n")
    objects.append(
        b"3 0 obj<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>endobj\n"
    )
    objects.append(b"4 0 obj<< /Length " + str(len(stream)).encode() + b" >>stream\n" + stream + b"\nendstream\nendobj\n")
    objects.append(b"5 0 obj<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>endobj\n")
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(out))
        out.extend(obj)
    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n".encode())
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode())
    out.extend(f"trailer<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode())
    return bytes(out)
