"""SQLite blob snapshot of the in-memory Store.

Set HOTELOPS_DATA_PATH to a file path (e.g. ./hotelops.db) to enable.
Empty / \"memory\" keeps the pure in-memory behaviour used by tests.
"""

from __future__ import annotations

import os
import pickle
import sqlite3
import threading
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from hotelops_api.store import Store

_LOCK = threading.Lock()

_ATTRS = (
    "properties",
    "users_by_email",
    "refresh_tokens",
    "buildings",
    "floors",
    "locations",
    "room_statuses",
    "cleaning_services",
    "cleaning_orders",
    "job_orders",
    "lost_found",
    "maintenance_orders",
    "assets",
    "inventory",
    "pm_orders",
    "concierge_orders",
    "duty_logs",
    "incidents",
    "devices",
    "push_messages",
    "sync_receipts",
    "matrix_patterns",
    "tasksheets",
    "saved_reports",
    "chat_messages",
    "meter_readings",
    "service_orders",
    "checklists",
    "_co_seq",
    "_job_seq",
    "_lf_seq",
    "_mo_seq",
    "_push_seq",
    "_asset_seq",
    "_inv_seq",
    "_pm_seq",
    "_cg_seq",
    "_duty_seq",
    "_inc_seq",
    "_saved_report_seq",
    "_chat_seq",
    "_meter_seq",
    "_svc_seq",
)


def data_path() -> Path | None:
    raw = os.environ.get("HOTELOPS_DATA_PATH", "").strip()
    if raw == "" or raw.lower() == "memory":
        return None
    return Path(raw).expanduser().resolve()


def _connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS store_snapshot ("
        "id INTEGER PRIMARY KEY CHECK (id = 1), "
        "payload BLOB NOT NULL, "
        "updated_at TEXT NOT NULL"
        ")"
    )
    conn.commit()
    return conn


def snapshot_dict(store: Store) -> dict[str, Any]:
    return {name: getattr(store, name) for name in _ATTRS}


def apply_snapshot(store: Store, payload: dict[str, Any]) -> None:
    for name in _ATTRS:
        if name in payload:
            setattr(store, name, payload[name])


def save_store(store: Store) -> bool:
    path = data_path()
    if path is None:
        return False
    blob = pickle.dumps(snapshot_dict(store), protocol=pickle.HIGHEST_PROTOCOL)
    with _LOCK:
        conn = _connect(path)
        try:
            conn.execute(
                "INSERT INTO store_snapshot (id, payload, updated_at) VALUES (1, ?, datetime('now')) "
                "ON CONFLICT(id) DO UPDATE SET payload = excluded.payload, updated_at = excluded.updated_at",
                (blob,),
            )
            conn.commit()
        finally:
            conn.close()
    return True


def load_store(store: Store) -> bool:
    path = data_path()
    if path is None or not path.exists():
        return False
    with _LOCK:
        conn = _connect(path)
        try:
            row = conn.execute("SELECT payload FROM store_snapshot WHERE id = 1").fetchone()
        finally:
            conn.close()
    if row is None:
        return False
    payload = pickle.loads(row[0])
    if not isinstance(payload, dict):
        return False
    apply_snapshot(store, payload)
    return True
