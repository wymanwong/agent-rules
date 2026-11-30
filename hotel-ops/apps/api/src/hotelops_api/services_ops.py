"""Guest services: posting, minibar, other — plus IRGS-style facility booking stub."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from hotelops_api.domain import LocationId, PropertyId, Role, UserId
from hotelops_api.security import require_property_id, require_roles, require_user
from hotelops_api.store import User, store

router = APIRouter(prefix="/api/services", tags=["guest-services"])


class ServiceOrderCreate(BaseModel):
    kind: str = Field(pattern="^(guest|posting|minibar|other|facility)$")
    title: str = Field(min_length=1, max_length=120)
    guest_name: str = Field(default="", max_length=80)
    location_id: str | None = None
    notes: str = Field(default="", max_length=400)


class ServiceOrderOut(BaseModel):
    id: str
    kind: str
    title: str
    guest_name: str
    location_id: str | None
    notes: str
    status: str
    created_at: str


class ChecklistItemOut(BaseModel):
    id: str
    label: str
    passed: bool | None


class ChecklistOut(BaseModel):
    order_id: str
    items: list[ChecklistItemOut]


class ChecklistUpdate(BaseModel):
    item_id: str
    passed: bool


@router.get("/orders")
def list_service_orders(
    kind: str | None = None,
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[ServiceOrderOut]:
    rows = store.service_orders_for(property_id, kind=kind)
    return [
        ServiceOrderOut(
            id=o.id,
            kind=o.kind,
            title=o.title,
            guest_name=o.guest_name,
            location_id=str(o.location_id) if o.location_id else None,
            notes=o.notes,
            status=o.status,
            created_at=o.created_at.isoformat(),
        )
        for o in rows
    ]


@router.post("/orders", status_code=status.HTTP_201_CREATED)
def create_service_order(
    body: ServiceOrderCreate,
    _user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN, Role.ATTENDANT)),
    property_id: PropertyId = Depends(require_property_id),
) -> ServiceOrderOut:
    try:
        order = store.create_service_order(
            property_id=property_id,
            kind=body.kind,
            title=body.title,
            guest_name=body.guest_name,
            notes=body.notes,
            location_id=LocationId(body.location_id) if body.location_id else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return ServiceOrderOut(
        id=order.id,
        kind=order.kind,
        title=order.title,
        guest_name=order.guest_name,
        location_id=str(order.location_id) if order.location_id else None,
        notes=order.notes,
        status=order.status,
        created_at=order.created_at.isoformat(),
    )


@router.post("/orders/{order_id}/complete")
def complete_service_order(
    order_id: str,
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> ServiceOrderOut:
    try:
        order = store.complete_service_order(order_id, property_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="order not found") from exc
    return ServiceOrderOut(
        id=order.id,
        kind=order.kind,
        title=order.title,
        guest_name=order.guest_name,
        location_id=str(order.location_id) if order.location_id else None,
        notes=order.notes,
        status=order.status,
        created_at=order.created_at.isoformat(),
    )


@router.get("/checklist/{order_id}")
def get_checklist(
    order_id: str,
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> ChecklistOut:
    try:
        items = store.checklist_for(order_id, property_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="order not found") from exc
    return ChecklistOut(
        order_id=order_id,
        items=[ChecklistItemOut(id=i.id, label=i.label, passed=i.passed) for i in items],
    )


@router.post("/checklist/{order_id}")
def update_checklist(
    order_id: str,
    body: ChecklistUpdate,
    user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN, Role.INSPECTOR)),
    property_id: PropertyId = Depends(require_property_id),
) -> ChecklistOut:
    try:
        items = store.set_checklist_item(
            order_id,
            property_id,
            item_id=body.item_id,
            passed=body.passed,
            inspector_id=UserId(user.id),
        )
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="not found") from exc
    return ChecklistOut(
        order_id=order_id,
        items=[ChecklistItemOut(id=i.id, label=i.label, passed=i.passed) for i in items],
    )
