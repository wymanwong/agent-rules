from fastapi import APIRouter, Depends, HTTPException, Query, status

from hotelops_api.co_machine import legal_actions
from hotelops_api.domain import (
    CleaningOrderId,
    CleaningServiceId,
    LocationId,
    LocationKind,
    PropertyId,
    Role,
    UserId,
)
from hotelops_api.schemas import (
    CleaningOrderCreate,
    CleaningOrderOut,
    CleaningServiceOut,
    EscalateRequest,
    OfflineSyncRequest,
    OfflineSyncResponse,
    OfflineSyncResultItem,
    ReassignRequest,
    RoomIndicatorRow,
    StatusConsoleRow,
)
from hotelops_api.security import require_property_id, require_roles, require_user
from hotelops_api.store import CleaningOrder, User, store

router = APIRouter(prefix="/api/cleaning", tags=["cleaning"])


def _dt(value) -> str | None:
    return value.isoformat() if value else None


def _order_out(order: CleaningOrder) -> CleaningOrderOut:
    location_names = [
        store.locations[lid].name for lid in order.location_ids if lid in store.locations
    ]
    service_names = [
        store.cleaning_services[sid].name
        for sid in order.service_ids
        if sid in store.cleaning_services
    ]
    return CleaningOrderOut(
        id=order.id,
        order_number=order.order_number,
        property_id=order.property_id,
        location_ids=[str(x) for x in order.location_ids],
        location_names=location_names,
        service_ids=[str(x) for x in order.service_ids],
        service_names=service_names,
        assigned_to=str(order.assigned_to) if order.assigned_to else None,
        status=order.status,
        room_status_code=order.room_status_code,
        stay_status=order.stay_status,
        additional_info=order.additional_info,
        created_at=order.created_at.isoformat(),
        started_at=_dt(order.started_at),
        paused_at=_dt(order.paused_at),
        completed_at=_dt(order.completed_at),
        legal_actions=legal_actions(order.status),
        escalations=list(order.escalations or []),
    )


@router.get("/services")
def list_services(
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[CleaningServiceOut]:
    return [
        CleaningServiceOut(id=s.id, name=s.name, preset=s.preset)
        for s in store.services_for(property_id)
    ]


@router.get("/orders")
def list_orders(
    tab: str = Query(default="today", pattern="^(today|open|closed)$"),
    assigned_to: str | None = Query(default=None),
    user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[CleaningOrderOut]:
    assignee: UserId | None = None
    if assigned_to == "me":
        assignee = UserId(user.id)
    elif assigned_to:
        assignee = UserId(assigned_to)
    return [
        _order_out(o)
        for o in store.cleaning_orders_for(property_id, tab=tab, assigned_to=assignee)
    ]


@router.get("/orders/{order_id}")
def get_order(
    order_id: str,
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> CleaningOrderOut:
    order = store.cleaning_orders.get(CleaningOrderId(order_id))
    if order is None or order.property_id != property_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="order not found")
    return _order_out(order)


@router.post("/orders", status_code=status.HTTP_201_CREATED)
def create_order(
    body: CleaningOrderCreate,
    user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN, Role.ATTENDANT)),
    property_id: PropertyId = Depends(require_property_id),
) -> CleaningOrderOut:
    assigned = UserId(body.assigned_to) if body.assigned_to else UserId(user.id)
    try:
        order = store.create_cleaning_order(
            property_id=property_id,
            location_ids=[LocationId(x) for x in body.location_ids],
            service_ids=[CleaningServiceId(x) for x in body.service_ids],
            assigned_to=assigned,
            additional_info=body.additional_info,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return _order_out(order)


def _transition(order_id: str, action: str, property_id: PropertyId) -> CleaningOrderOut:
    try:
        order = store.apply_co_action(CleaningOrderId(order_id), action, property_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="order not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return _order_out(order)


@router.post("/orders/{order_id}/start")
def start_order(
    order_id: str,
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> CleaningOrderOut:
    return _transition(order_id, "start", property_id)


@router.post("/orders/{order_id}/pause")
def pause_order(
    order_id: str,
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> CleaningOrderOut:
    return _transition(order_id, "pause", property_id)


@router.post("/orders/{order_id}/resume")
def resume_order(
    order_id: str,
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> CleaningOrderOut:
    return _transition(order_id, "resume", property_id)


@router.post("/orders/{order_id}/complete")
def complete_order(
    order_id: str,
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> CleaningOrderOut:
    return _transition(order_id, "complete", property_id)


@router.post("/orders/{order_id}/escalate")
def escalate_order(
    order_id: str,
    body: EscalateRequest,
    user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN, Role.ATTENDANT)),
    property_id: PropertyId = Depends(require_property_id),
) -> CleaningOrderOut:
    try:
        order = store.escalate_cleaning_order(
            order_id,
            property_id,
            note=body.note,
            by=UserId(user.id),
        )
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="order not found") from exc
    return _order_out(order)


@router.post("/orders/{order_id}/reassign")
def reassign_order(
    order_id: str,
    body: ReassignRequest,
    _user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN)),
    property_id: PropertyId = Depends(require_property_id),
) -> CleaningOrderOut:
    try:
        order = store.reassign_cleaning_order(
            order_id,
            property_id,
            assigned_to=UserId(body.assigned_to),
        )
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="order not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return _order_out(order)


@router.post("/orders/sync")
def sync_orders(
    body: OfflineSyncRequest,
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> OfflineSyncResponse:
    results: list[OfflineSyncResultItem] = []
    for item in body.items:
        try:
            order, applied = store.apply_co_action_idempotent(
                client_id=item.client_id,
                order_id=CleaningOrderId(item.order_id),
                action=item.action,
                property_id=property_id,
            )
            results.append(
                OfflineSyncResultItem(
                    client_id=item.client_id,
                    order_id=order.id,
                    status=order.status.value,
                    applied=applied,
                )
            )
        except KeyError:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"order not found: {item.order_id}")
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return OfflineSyncResponse(results=results)


@router.get("/status-console")
def status_console(
    view: str = Query(default="private", pattern="^(private|common)$"),
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[StatusConsoleRow]:
    kind = LocationKind.ROOM if view == "private" else LocationKind.COMMON
    open_by_loc: dict[str, CleaningOrder] = {}
    for order in store.cleaning_orders_for(property_id, tab="open"):
        for lid in order.location_ids:
            open_by_loc[str(lid)] = order

    rows: list[StatusConsoleRow] = []
    for loc in store.locations_for(property_id):
        if loc.kind != kind:
            continue
        building = store.buildings[loc.building_id]
        floor = store.floors[loc.floor_id]
        open_order = open_by_loc.get(str(loc.id))
        rows.append(
            StatusConsoleRow(
                location_id=loc.id,
                location_name=loc.name,
                building_name=building.name,
                floor_name=floor.name,
                stay_status=loc.stay_status,
                room_status_code=loc.room_status_code,
                kind=loc.kind,
                open_order_id=open_order.id if open_order else None,
                open_order_number=open_order.order_number if open_order else None,
            )
        )
    return rows


@router.get("/room-indicator")
def room_indicator(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=42, ge=1, le=100),
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> dict:
    rooms = [loc for loc in store.locations_for(property_id) if loc.kind == LocationKind.ROOM]
    total = len(rooms)
    start = (page - 1) * page_size
    chunk = rooms[start : start + page_size]
    items = [
        RoomIndicatorRow(
            location_id=loc.id,
            location_name=loc.name,
            building_name=store.buildings[loc.building_id].name,
            floor_name=store.floors[loc.floor_id].name,
            category=loc.category,
            room_status_code=loc.room_status_code,
            stay_status=loc.stay_status,
        )
        for loc in chunk
    ]
    return {"page": page, "page_size": page_size, "total": total, "items": items}
