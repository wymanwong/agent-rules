from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status

from hotelops_api.domain import FloorId, PropertyId, Role
from hotelops_api.matrix import MatrixPattern
from hotelops_api.schemas import (
    DashboardWidgetsOut,
    MatrixPatternOut,
    MatrixPatternsUpdate,
    TasksheetOut,
)
from hotelops_api.security import require_property_id, require_roles, require_user
from hotelops_api.store import Tasksheet, User, store

router = APIRouter(prefix="/api", tags=["matrix"])


def _pattern_out(pattern: MatrixPattern) -> MatrixPatternOut:
    floor = store.floors[FloorId(pattern.floor_id)]
    building = store.buildings[floor.building_id]
    user = store.get_user(pattern.attendant_id)
    return MatrixPatternOut(
        floor_id=pattern.floor_id,
        floor_name=floor.name,
        building_name=building.name,
        attendant_id=pattern.attendant_id,
        attendant_name=user.display_name if user else pattern.attendant_id,
    )


def _sheet_out(sheet: Tasksheet) -> TasksheetOut:
    location_names = [
        store.locations[lid].name for lid in sheet.location_ids if lid in store.locations
    ]
    order_numbers = [
        store.cleaning_orders[oid].order_number
        for oid in sheet.order_ids
        if oid in store.cleaning_orders
    ]
    return TasksheetOut(
        attendant_id=sheet.attendant_id,
        attendant_name=sheet.attendant_name,
        work_date=sheet.work_date.isoformat(),
        location_count=len(sheet.location_ids),
        order_count=len(sheet.order_ids),
        location_names=location_names[:40],
        order_numbers=order_numbers[:40],
    )


@router.get("/matrix/patterns")
def list_patterns(
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[MatrixPatternOut]:
    return [_pattern_out(p) for p in store.patterns_for(property_id)]


@router.put("/matrix/patterns")
def update_patterns(
    body: MatrixPatternsUpdate,
    _user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN)),
    property_id: PropertyId = Depends(require_property_id),
) -> list[MatrixPatternOut]:
    try:
        patterns = [
            MatrixPattern(floor_id=p.floor_id, attendant_id=p.attendant_id) for p in body.patterns
        ]
        stored = store.set_patterns(property_id, patterns)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return [_pattern_out(p) for p in stored]


@router.post("/matrix/run")
def run_matrix(
    _user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN)),
    property_id: PropertyId = Depends(require_property_id),
) -> list[TasksheetOut]:
    try:
        sheets = store.run_matrix(property_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    # Notify floor devices (FCM stub inbox)
    store.fanout_push(
        property_id=property_id,
        kind="tasksheet_assigned",
        title="Tasksheet updated",
        body=f"Matrix assigned {sum(len(s.location_ids) for s in sheets)} rooms",
        recipient_user_ids=[s.attendant_id for s in sheets],
    )
    return [_sheet_out(s) for s in sheets]


@router.get("/tasksheets")
def list_tasksheets(
    work_date: str | None = Query(default=None),
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[TasksheetOut]:
    parsed: date | None = None
    if work_date:
        parsed = date.fromisoformat(work_date)
    return [_sheet_out(s) for s in store.tasksheets_for(property_id, work_date=parsed)]


@router.get("/dashboard/widgets")
def dashboard_widgets(
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> DashboardWidgetsOut:
    return DashboardWidgetsOut(**store.dashboard_widgets(property_id))
