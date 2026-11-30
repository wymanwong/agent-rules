"""Minimal GraphQL read surface for HotelOps (no external GraphQL runtime).

Supports a fixed query set via POST /api/graphql. Mutations stay on REST.
"""

from __future__ import annotations

import re
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from hotelops_api.domain import PropertyId
from hotelops_api.reports import REPORT_CATALOG
from hotelops_api.security import require_property_id, require_user
from hotelops_api.store import User, store

router = APIRouter(tags=["graphql"])


class GraphQLRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4000)
    variables: dict[str, Any] | None = None
    operationName: str | None = None


def _wants(query: str, field: str) -> bool:
    return bool(re.search(rf"\b{re.escape(field)}\b", query))


def _resolve(
    query: str,
    *,
    user: User,
    property_id: PropertyId,
    variables: dict[str, Any] | None,
) -> dict[str, Any]:
    variables = variables or {}
    data: dict[str, Any] = {}

    if _wants(query, "me"):
        data["me"] = {
            "id": user.id,
            "email": user.email,
            "displayName": user.display_name,
            "role": user.role.value,
        }

    if _wants(query, "property"):
        prop = store.property_settings(property_id)
        data["property"] = {
            "id": prop.id,
            "name": prop.name,
            "timezone": prop.timezone,
            "notes": prop.notes,
        }

    if _wants(query, "dashboard"):
        widgets = store.dashboard_widgets(property_id)
        data["dashboard"] = {
            "openCleaningOrders": widgets["open_cleaning_orders"],
            "dndExceededRooms": widgets["dnd_exceeded_rooms"],
            "pendingJobs": widgets["pending_jobs"],
            "tasksheetCount": widgets["tasksheet_count"],
            "assignedRoomsToday": widgets["assigned_rooms_today"],
            "openMaintenanceOrders": widgets["open_maintenance_orders"],
            "openServiceOrders": widgets["open_service_orders"],
            "openIncidents": widgets["open_incidents"],
        }

    if _wants(query, "cleaningOrders"):
        tab = str(variables.get("tab") or "open")
        if tab not in {"today", "open", "closed"}:
            tab = "open"
        data["cleaningOrders"] = [
            {
                "id": o.id,
                "orderNumber": o.order_number,
                "status": o.status.value,
                "roomStatusCode": o.room_status_code.value if o.room_status_code else None,
                "assignedTo": str(o.assigned_to) if o.assigned_to else None,
            }
            for o in store.cleaning_orders_for(property_id, tab=tab)
        ]

    if _wants(query, "staff"):
        data["staff"] = [
            {
                "id": u.id,
                "email": u.email,
                "displayName": u.display_name,
                "role": u.role.value,
            }
            for u in store.staff_for(property_id)
        ]

    if _wants(query, "reports"):
        data["reports"] = [{"id": r["id"], "name": r["name"]} for r in REPORT_CATALOG]

    if _wants(query, "pushStatus"):
        from hotelops_api.fcm import fcm_server_key

        devices = [d for d in store.devices.values() if d.property_id == property_id]
        data["pushStatus"] = {
            "fcmConfigured": fcm_server_key() is not None,
            "deviceCount": len(devices),
            "fcmDeviceCount": len([d for d in devices if d.platform == "fcm"]),
            "inboxCount": len([m for m in store.push_messages if m.property_id == property_id]),
        }

    if not data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="unsupported query — use me, property, dashboard, cleaningOrders, staff, reports, pushStatus",
        )
    return data


@router.post("/api/graphql")
def graphql(
    body: GraphQLRequest,
    user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> dict[str, Any]:
    q = body.query.strip()
    if not q.lower().startswith("query") and "{" not in q:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="query required")
    try:
        data = _resolve(q, user=user, property_id=property_id, variables=body.variables)
    except HTTPException:
        raise
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return {"data": data}


@router.get("/api/graphql/schema")
def graphql_schema(_user: User = Depends(require_user)) -> dict[str, Any]:
    return {
        "description": "HotelOps read-only GraphQL subset",
        "endpoint": "POST /api/graphql",
        "fields": [
            "me { id email displayName role }",
            "property { id name timezone notes }",
            "dashboard { openCleaningOrders dndExceededRooms pendingJobs tasksheetCount assignedRoomsToday openMaintenanceOrders openServiceOrders openIncidents }",
            "cleaningOrders(tab) { id orderNumber status roomStatusCode assignedTo }",
            "staff { id email displayName role }",
            "reports { id name }",
            "pushStatus { fcmConfigured deviceCount fcmDeviceCount inboxCount }",
        ],
    }
