from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status

from hotelops_api.domain import (
    JobOrderId,
    LocationId,
    MaintenanceOrderId,
    PropertyId,
    Role,
    UserId,
)
from hotelops_api.schemas import (
    DeviceRegister,
    DndMurRow,
    JobOrderCreate,
    JobOrderOut,
    LocationSignalUpdate,
    LostFoundCreate,
    LostFoundOut,
    MaintenanceCreate,
    MaintenanceOut,
    MaintenanceStart,
    PushOut,
    ReassignRequest,
)
from hotelops_api.security import require_property_id, require_roles, require_user
from hotelops_api.store import JobOrder, User, store

router = APIRouter(prefix="/api", tags=["daily-ops"])


def _dt(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _job_out(job: JobOrder) -> JobOrderOut:
    loc = store.locations[job.location_id]
    return JobOrderOut(
        id=job.id,
        order_number=job.order_number,
        property_id=job.property_id,
        location_id=job.location_id,
        location_name=loc.name,
        title=job.title,
        status=job.status,
        assigned_to=str(job.assigned_to) if job.assigned_to else None,
        courtesy_call=job.courtesy_call,
        created_at=job.created_at.isoformat(),
        due_at=_dt(job.due_at),
        pending_at=_dt(job.pending_at),
    )


@router.get("/dnd-mur")
def list_dnd_mur(
    filter: str = Query(default="all", pattern="^(all|active|dnd_exceeded|mur_exceeded)$"),
    threshold_minutes: int = Query(default=30, ge=1, le=24 * 60),
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[DndMurRow]:
    return [DndMurRow(**row) for row in store.dnd_mur_rows(property_id, filter_mode=filter, threshold_minutes=threshold_minutes)]


@router.patch("/locations/{location_id}/signals")
def update_signals(
    location_id: str,
    body: LocationSignalUpdate,
    _user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN, Role.ATTENDANT)),
    property_id: PropertyId = Depends(require_property_id),
) -> DndMurRow:
    try:
        store.set_location_signal(
            LocationId(location_id),
            property_id,
            dnd=body.dnd,
            mur=body.mur,
        )
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="location not found") from exc
    rows = store.dnd_mur_rows(property_id, filter_mode="all")
    row = next((r for r in rows if r["location_id"] == location_id), None)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="location not found")
    return DndMurRow(**row)


@router.get("/jobs")
def list_jobs(
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[JobOrderOut]:
    return [_job_out(j) for j in store.jobs_for(property_id)]


@router.post("/jobs", status_code=status.HTTP_201_CREATED)
def create_job(
    body: JobOrderCreate,
    user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN)),
    property_id: PropertyId = Depends(require_property_id),
) -> JobOrderOut:
    due_at = None
    if body.due_in_minutes is not None:
        due_at = datetime.now(UTC) + timedelta(minutes=body.due_in_minutes)
    try:
        job = store.create_job(
            property_id=property_id,
            location_id=LocationId(body.location_id),
            title=body.title,
            assigned_to=UserId(body.assigned_to) if body.assigned_to else UserId(user.id),
            courtesy_call=body.courtesy_call,
            due_at=due_at,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return _job_out(job)


@router.post("/jobs/{job_id}/pending")
def pending_job(
    job_id: str,
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> JobOrderOut:
    try:
        job = store.mark_job_pending(JobOrderId(job_id), property_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="job not found") from exc
    return _job_out(job)


@router.post("/jobs/{job_id}/start")
def start_job(
    job_id: str,
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> JobOrderOut:
    try:
        job = store.start_job(JobOrderId(job_id), property_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="job not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return _job_out(job)


@router.post("/jobs/{job_id}/complete")
def complete_job(
    job_id: str,
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> JobOrderOut:
    try:
        job = store.complete_job(JobOrderId(job_id), property_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="job not found") from exc
    return _job_out(job)


@router.post("/jobs/{job_id}/reassign")
def reassign_job(
    job_id: str,
    body: ReassignRequest,
    _user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN)),
    property_id: PropertyId = Depends(require_property_id),
) -> JobOrderOut:
    try:
        job = store.reassign_job(JobOrderId(job_id), property_id, assigned_to=UserId(body.assigned_to))
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="job not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return _job_out(job)


@router.get("/lost-found")
def list_lost_found(
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[LostFoundOut]:
    return [
        LostFoundOut(
            id=i.id,
            property_id=i.property_id,
            location_id=str(i.location_id) if i.location_id else None,
            description=i.description,
            status=i.status,
            created_at=i.created_at.isoformat(),
        )
        for i in store.lost_found_for(property_id)
    ]


@router.post("/lost-found", status_code=status.HTTP_201_CREATED)
def create_lost_found(
    body: LostFoundCreate,
    _user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN, Role.ATTENDANT)),
    property_id: PropertyId = Depends(require_property_id),
) -> LostFoundOut:
    try:
        item = store.create_lost_found(
            property_id=property_id,
            location_id=LocationId(body.location_id) if body.location_id else None,
            description=body.description,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return LostFoundOut(
        id=item.id,
        property_id=item.property_id,
        location_id=str(item.location_id) if item.location_id else None,
        description=item.description,
        status=item.status,
        created_at=item.created_at.isoformat(),
    )


@router.post("/lost-found/{item_id}/close")
def close_lost_found(
    item_id: str,
    _user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN)),
    property_id: PropertyId = Depends(require_property_id),
) -> LostFoundOut:
    try:
        item = store.close_lost_found(item_id, property_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="item not found") from exc
    return LostFoundOut(
        id=item.id,
        property_id=item.property_id,
        location_id=str(item.location_id) if item.location_id else None,
        description=item.description,
        status=item.status,
        created_at=item.created_at.isoformat(),
    )


@router.post("/lost-found/{item_id}/claim")
def claim_lost_found(
    item_id: str,
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> LostFoundOut:
    try:
        item = store.claim_lost_found(item_id, property_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="item not found") from exc
    return LostFoundOut(
        id=item.id,
        property_id=item.property_id,
        location_id=str(item.location_id) if item.location_id else None,
        description=item.description,
        status=item.status,
        created_at=item.created_at.isoformat(),
    )


@router.post("/maintenance/orders", status_code=status.HTTP_201_CREATED)
def create_mo(
    body: MaintenanceCreate,
    _user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN)),
    property_id: PropertyId = Depends(require_property_id),
) -> MaintenanceOut:
    try:
        order = store.create_maintenance_order(
            property_id=property_id,
            location_id=LocationId(body.location_id),
            title=body.title,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return MaintenanceOut(
        id=order.id,
        property_id=order.property_id,
        location_id=order.location_id,
        title=order.title,
        status=order.status,
        photo_url=order.photo_url,
        created_at=order.created_at.isoformat(),
        started_at=_dt(order.started_at),
    )


@router.post("/maintenance/orders/{order_id}/start")
def start_mo(
    order_id: str,
    body: MaintenanceStart,
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> MaintenanceOut:
    try:
        order = store.start_maintenance(MaintenanceOrderId(order_id), property_id, body.photo_url)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="order not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return MaintenanceOut(
        id=order.id,
        property_id=order.property_id,
        location_id=order.location_id,
        title=order.title,
        status=order.status,
        photo_url=order.photo_url,
        created_at=order.created_at.isoformat(),
        started_at=_dt(order.started_at),
    )


@router.post("/maintenance/orders/{order_id}/complete")
def complete_mo(
    order_id: str,
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> MaintenanceOut:
    try:
        order = store.complete_maintenance(MaintenanceOrderId(order_id), property_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="order not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return MaintenanceOut(
        id=order.id,
        property_id=order.property_id,
        location_id=order.location_id,
        title=order.title,
        status=order.status,
        photo_url=order.photo_url,
        created_at=order.created_at.isoformat(),
        started_at=_dt(order.started_at),
    )


@router.post("/push/devices", status_code=status.HTTP_201_CREATED)
def register_device(
    body: DeviceRegister,
    user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> dict:
    reg = store.register_device(
        device_id=body.device_id,
        user_id=UserId(user.id),
        property_id=property_id,
        platform=body.platform,
    )
    return {"device_id": reg.device_id, "platform": reg.platform}


@router.post("/push/tick")
def tick_push(
    _user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN)),
    property_id: PropertyId = Depends(require_property_id),
) -> list[PushOut]:
    msgs = store.tick_pending_pushes(property_id)
    return [
        PushOut(
            id=m.id,
            kind=m.kind,
            title=m.title,
            body=m.body,
            created_at=m.created_at.isoformat(),
            recipient_user_ids=[str(u) for u in m.recipient_user_ids],
            delivery_status=m.delivery_status,
            delivery_detail=m.delivery_detail,
            read=m.read,
        )
        for m in msgs
    ]


@router.get("/push/inbox")
def push_inbox(
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[PushOut]:
    return [
        PushOut(
            id=m.id,
            kind=m.kind,
            title=m.title,
            body=m.body,
            created_at=m.created_at.isoformat(),
            recipient_user_ids=[str(u) for u in m.recipient_user_ids],
            delivery_status=m.delivery_status,
            delivery_detail=m.delivery_detail,
            read=getattr(m, "read", False),
        )
        for m in store.push_messages
        if m.property_id == property_id
    ]


@router.post("/push/{push_id}/read")
def mark_push_read(
    push_id: str,
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> PushOut:
    try:
        message = store.mark_push_read(push_id, property_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="push not found") from exc
    return PushOut(
        id=message.id,
        kind=message.kind,
        title=message.title,
        body=message.body,
        created_at=message.created_at.isoformat(),
        recipient_user_ids=[str(u) for u in message.recipient_user_ids],
        delivery_status=message.delivery_status,
        delivery_detail=message.delivery_detail,
        read=message.read,
    )


@router.get("/push/status")
def push_status(
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> dict:
    from hotelops_api.fcm import fcm_server_key

    devices = [d for d in store.devices.values() if d.property_id == property_id]
    inbox = [m for m in store.push_messages if m.property_id == property_id]
    return {
        "fcm_configured": fcm_server_key() is not None,
        "device_count": len(devices),
        "fcm_device_count": len([d for d in devices if d.platform == "fcm"]),
        "inbox_count": len(inbox),
        "last_delivery_status": inbox[-1].delivery_status if inbox else None,
    }
