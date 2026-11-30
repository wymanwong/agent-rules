from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status

from hotelops_api.domain import (
    AssetId,
    FloorId,
    IncidentStatus,
    InventoryItemId,
    LocationId,
    PropertyId,
    Role,
    UserId,
)
from hotelops_api.pm_schedule import is_due
from hotelops_api.schemas import (
    AssetOut,
    CleaningDashboardOut,
    ConciergeCreate,
    ConciergeOut,
    DutyLogCreate,
    DutyLogOut,
    IncidentCreate,
    IncidentOut,
    InventoryLoan,
    InventoryOut,
    MaintenanceOut,
    MapOverlayOut,
    MeterReadingCreate,
    MeterReadingOut,
    PmCalendarOut,
    PmOrderCreate,
    PmOrderOut,
)
from hotelops_api.security import require_property_id, require_roles, require_user
from hotelops_api.store import User, store

router = APIRouter(tags=["fm-concierge"])


@router.get("/api/maintenance/orders")
def list_maintenance(
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[MaintenanceOut]:
    return [
        MaintenanceOut(
            id=o.id,
            property_id=o.property_id,
            location_id=o.location_id,
            title=o.title,
            status=o.status,
            photo_url=o.photo_url,
            created_at=o.created_at.isoformat(),
            started_at=o.started_at.isoformat() if o.started_at else None,
        )
        for o in store.maintenance_for(property_id)
    ]


@router.get("/api/fm/assets")
def list_assets(
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[AssetOut]:
    return [
        AssetOut(
            id=a.id,
            name=a.name,
            tag=a.tag,
            location_id=str(a.location_id) if a.location_id else None,
        )
        for a in store.assets_for(property_id)
    ]


@router.get("/api/fm/inventory")
def list_inventory(
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[InventoryOut]:
    return [
        InventoryOut(
            id=i.id,
            name=i.name,
            quantity=i.quantity,
            on_loan=i.on_loan,
            available=i.quantity - i.on_loan,
        )
        for i in store.inventory_for(property_id)
    ]


@router.post("/api/fm/inventory/{item_id}/loan")
def loan_item(
    item_id: str,
    body: InventoryLoan,
    _user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN, Role.ATTENDANT)),
    property_id: PropertyId = Depends(require_property_id),
) -> InventoryOut:
    try:
        item = store.loan_inventory(InventoryItemId(item_id), property_id, body.quantity)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="item not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return InventoryOut(
        id=item.id,
        name=item.name,
        quantity=item.quantity,
        on_loan=item.on_loan,
        available=item.quantity - item.on_loan,
    )


@router.post("/api/fm/inventory/{item_id}/return")
def return_item(
    item_id: str,
    body: InventoryLoan,
    _user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN, Role.ATTENDANT)),
    property_id: PropertyId = Depends(require_property_id),
) -> InventoryOut:
    try:
        item = store.return_inventory(InventoryItemId(item_id), property_id, body.quantity)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="item not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return InventoryOut(
        id=item.id,
        name=item.name,
        quantity=item.quantity,
        on_loan=item.on_loan,
        available=item.quantity - item.on_loan,
    )


@router.get("/api/fm/pm")
def list_pm(
    due_only: bool = Query(default=False),
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[PmOrderOut]:
    today = date.today()
    rows = []
    for pm in store.pm_orders_for(property_id, due_only=due_only):
        asset = store.assets[pm.asset_id]
        rows.append(
            PmOrderOut(
                id=pm.id,
                asset_id=pm.asset_id,
                asset_name=asset.name,
                title=pm.title,
                interval_days=pm.interval_days,
                last_done=pm.last_done.isoformat() if pm.last_done else None,
                next_due=pm.next_due.isoformat(),
                due=is_due(pm.next_due, today=today),
            )
        )
    return rows


@router.post("/api/fm/pm", status_code=status.HTTP_201_CREATED)
def create_pm(
    body: PmOrderCreate,
    _user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN)),
    property_id: PropertyId = Depends(require_property_id),
) -> PmOrderOut:
    try:
        pm = store.create_pm(
            property_id=property_id,
            asset_id=AssetId(body.asset_id),
            title=body.title,
            interval_days=body.interval_days,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    asset = store.assets[pm.asset_id]
    return PmOrderOut(
        id=pm.id,
        asset_id=pm.asset_id,
        asset_name=asset.name,
        title=pm.title,
        interval_days=pm.interval_days,
        last_done=pm.last_done.isoformat() if pm.last_done else None,
        next_due=pm.next_due.isoformat(),
        due=is_due(pm.next_due),
    )


@router.post("/api/fm/pm/{pm_id}/complete")
def complete_pm(
    pm_id: str,
    _user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN, Role.ATTENDANT)),
    property_id: PropertyId = Depends(require_property_id),
) -> PmOrderOut:
    try:
        pm = store.complete_pm(pm_id, property_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="pm not found") from exc
    asset = store.assets[pm.asset_id]
    return PmOrderOut(
        id=pm.id,
        asset_id=pm.asset_id,
        asset_name=asset.name,
        title=pm.title,
        interval_days=pm.interval_days,
        last_done=pm.last_done.isoformat() if pm.last_done else None,
        next_due=pm.next_due.isoformat(),
        due=is_due(pm.next_due),
    )


@router.get("/api/fm/pm/calendar")
def pm_calendar(
    year: int | None = Query(default=None),
    month: int | None = Query(default=None),
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> PmCalendarOut:
    today = date.today()
    y = year or today.year
    m = month or today.month
    try:
        payload = store.pm_calendar(property_id, year=y, month=m)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return PmCalendarOut(**payload)


@router.get("/api/dashboard/cleaning")
def cleaning_dashboard(
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> CleaningDashboardOut:
    return CleaningDashboardOut(**store.cleaning_dashboard(property_id))


@router.post("/api/duty/incidents/{incident_id}/investigate")
def investigate_incident(
    incident_id: str,
    _user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN)),
    property_id: PropertyId = Depends(require_property_id),
) -> IncidentOut:
    try:
        case = store.set_incident_status(incident_id, property_id, IncidentStatus.INVESTIGATING)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="incident not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return IncidentOut(
        id=case.id,
        title=case.title,
        status=case.status,
        notes=case.notes,
        created_at=case.created_at.isoformat(),
    )


@router.post("/api/duty/incidents/{incident_id}/close")
def close_incident(
    incident_id: str,
    _user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN)),
    property_id: PropertyId = Depends(require_property_id),
) -> IncidentOut:
    try:
        case = store.close_incident(incident_id, property_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="incident not found") from exc
    return IncidentOut(
        id=case.id,
        title=case.title,
        status=case.status,
        notes=case.notes,
        created_at=case.created_at.isoformat(),
    )


@router.get("/api/concierge/orders")
def list_concierge(
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[ConciergeOut]:
    return [
        ConciergeOut(
            id=o.id,
            order_number=o.order_number,
            kind=o.kind,
            guest_name=o.guest_name,
            description=o.description,
            status=o.status,
            location_id=str(o.location_id) if o.location_id else None,
            created_at=o.created_at.isoformat(),
        )
        for o in store.concierge_for(property_id)
    ]


@router.post("/api/concierge/orders", status_code=status.HTTP_201_CREATED)
def create_concierge(
    body: ConciergeCreate,
    _user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN, Role.ATTENDANT)),
    property_id: PropertyId = Depends(require_property_id),
) -> ConciergeOut:
    try:
        order = store.create_concierge(
            property_id=property_id,
            kind=body.kind,
            guest_name=body.guest_name,
            description=body.description,
            location_id=LocationId(body.location_id) if body.location_id else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return ConciergeOut(
        id=order.id,
        order_number=order.order_number,
        kind=order.kind,
        guest_name=order.guest_name,
        description=order.description,
        status=order.status,
        location_id=str(order.location_id) if order.location_id else None,
        created_at=order.created_at.isoformat(),
    )


@router.post("/api/concierge/orders/{order_id}/complete")
def complete_concierge(
    order_id: str,
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> ConciergeOut:
    try:
        order = store.complete_concierge(order_id, property_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="order not found") from exc
    return ConciergeOut(
        id=order.id,
        order_number=order.order_number,
        kind=order.kind,
        guest_name=order.guest_name,
        description=order.description,
        status=order.status,
        location_id=str(order.location_id) if order.location_id else None,
        created_at=order.created_at.isoformat(),
    )


@router.get("/api/duty/log")
def list_duty(
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[DutyLogOut]:
    return [
        DutyLogOut(
            id=e.id,
            author_id=e.author_id,
            author_name=(store.get_user(e.author_id).display_name if store.get_user(e.author_id) else str(e.author_id)),
            body=e.body,
            created_at=e.created_at.isoformat(),
        )
        for e in store.duty_logs_for(property_id)
    ]


@router.post("/api/duty/log", status_code=status.HTTP_201_CREATED)
def create_duty(
    body: DutyLogCreate,
    user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN)),
    property_id: PropertyId = Depends(require_property_id),
) -> DutyLogOut:
    entry = store.add_duty_log(property_id=property_id, author_id=UserId(user.id), body=body.body)
    return DutyLogOut(
        id=entry.id,
        author_id=entry.author_id,
        author_name=user.display_name,
        body=entry.body,
        created_at=entry.created_at.isoformat(),
    )


@router.get("/api/duty/incidents")
def list_incidents(
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[IncidentOut]:
    return [
        IncidentOut(
            id=c.id,
            title=c.title,
            status=c.status,
            notes=c.notes,
            created_at=c.created_at.isoformat(),
        )
        for c in store.incidents_for(property_id)
    ]


@router.post("/api/duty/incidents", status_code=status.HTTP_201_CREATED)
def create_incident(
    body: IncidentCreate,
    _user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN)),
    property_id: PropertyId = Depends(require_property_id),
) -> IncidentOut:
    case = store.create_incident(property_id=property_id, title=body.title, notes=body.notes)
    return IncidentOut(
        id=case.id,
        title=case.title,
        status=case.status,
        notes=case.notes,
        created_at=case.created_at.isoformat(),
    )


@router.get("/api/map/overlay")
def map_overlay(
    floor_id: str = Query(...),
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> MapOverlayOut:
    try:
        payload = store.map_overlay(property_id, FloorId(floor_id))
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="floor not found") from exc
    return MapOverlayOut(**payload)


@router.get("/api/fm/meters")
def list_meters(
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[MeterReadingOut]:
    return [
        MeterReadingOut(
            id=m.id,
            meter_name=m.meter_name,
            reading=m.reading,
            unit=m.unit,
            location_id=str(m.location_id) if m.location_id else None,
            recorded_at=m.recorded_at.isoformat(),
            recorded_by=str(m.recorded_by),
        )
        for m in store.meter_readings_for(property_id)
    ]


@router.post("/api/fm/meters", status_code=status.HTTP_201_CREATED)
def create_meter(
    body: MeterReadingCreate,
    user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN, Role.ATTENDANT)),
    property_id: PropertyId = Depends(require_property_id),
) -> MeterReadingOut:
    try:
        row = store.add_meter_reading(
            property_id=property_id,
            meter_name=body.meter_name,
            reading=body.reading,
            unit=body.unit,
            recorded_by=UserId(user.id),
            location_id=LocationId(body.location_id) if body.location_id else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return MeterReadingOut(
        id=row.id,
        meter_name=row.meter_name,
        reading=row.reading,
        unit=row.unit,
        location_id=str(row.location_id) if row.location_id else None,
        recorded_at=row.recorded_at.isoformat(),
        recorded_by=str(row.recorded_by),
    )
