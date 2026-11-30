"""Staff directory and property settings."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from hotelops_api.domain import PropertyId, Role
from hotelops_api.schemas import (
    PasswordChange,
    PropertyOut,
    PropertySettingsUpdate,
    SearchHit,
    StaffCreate,
    StaffMemberOut,
)
from hotelops_api.security import hash_password, require_property_id, require_roles, require_user, verify_password
from hotelops_api.store import User, store

router = APIRouter(tags=["staff-settings"])


@router.get("/api/staff")
def list_staff(
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[StaffMemberOut]:
    return [
        StaffMemberOut(
            id=u.id,
            email=u.email,
            display_name=u.display_name,
            role=u.role,
        )
        for u in store.staff_for(property_id)
    ]


@router.post("/api/staff", status_code=status.HTTP_201_CREATED)
def create_staff(
    body: StaffCreate,
    _user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN)),
    property_id: PropertyId = Depends(require_property_id),
) -> StaffMemberOut:
    try:
        user = store.create_staff(
            property_id=property_id,
            email=str(body.email),
            display_name=body.display_name,
            role=body.role,
            password_hash=hash_password(body.password),
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return StaffMemberOut(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=user.role,
    )


@router.post("/api/me/password")
def change_password(
    body: PasswordChange,
    user: User = Depends(require_user),
) -> dict[str, str]:
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="current password is wrong")
    store.set_password(user.id, hash_password(body.new_password))
    return {"status": "ok"}


@router.get("/api/search")
def search(
    q: str,
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[SearchHit]:
    try:
        rows = store.search(property_id, q)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return [SearchHit(**row) for row in rows]


@router.get("/api/property/settings")
def get_settings(
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> PropertyOut:
    try:
        prop = store.property_settings(property_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="property not found") from exc
    return PropertyOut(id=prop.id, name=prop.name, timezone=prop.timezone, notes=prop.notes)


@router.patch("/api/property/settings")
def patch_settings(
    body: PropertySettingsUpdate,
    _user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN)),
    property_id: PropertyId = Depends(require_property_id),
) -> PropertyOut:
    try:
        prop = store.update_property_settings(
            property_id,
            name=body.name,
            timezone=body.timezone,
            notes=body.notes,
        )
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="property not found") from exc
    return PropertyOut(id=prop.id, name=prop.name, timezone=prop.timezone, notes=prop.notes)
