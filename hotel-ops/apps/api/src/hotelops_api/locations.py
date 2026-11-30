from fastapi import APIRouter, Depends, HTTPException, status

from hotelops_api.domain import BuildingId, FloorId, PropertyId, Role, RoomStatusCode, StayStatus
from hotelops_api.schemas import (
    BuildingOut,
    FloorOut,
    LocationCreate,
    LocationOut,
    LocationTreeOut,
    RoomStatusOut,
    RoomStatusUpdate,
    StayStatusUpdate,
)
from hotelops_api.security import require_property_id, require_roles, require_user
from hotelops_api.store import Location, User, store

router = APIRouter(prefix="/api", tags=["locations"])


def _location_out(loc: Location) -> LocationOut:
    building = store.buildings[loc.building_id]
    floor = store.floors[loc.floor_id]
    return LocationOut(
        id=loc.id,
        property_id=loc.property_id,
        building_id=loc.building_id,
        building_name=building.name,
        floor_id=loc.floor_id,
        floor_name=floor.name,
        name=loc.name,
        category=loc.category,
        kind=loc.kind,
    )


@router.get("/locations")
def list_locations(
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[LocationOut]:
    return [_location_out(loc) for loc in store.locations_for(property_id)]


@router.get("/locations/tree")
def location_tree(
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> LocationTreeOut:
    buildings = [b for b in store.buildings.values() if b.property_id == property_id]
    building_outs: list[BuildingOut] = []
    for building in sorted(buildings, key=lambda b: b.name):
        floors = [
            f for f in store.floors.values() if f.building_id == building.id and f.property_id == property_id
        ]
        floor_outs = [
            FloorOut(
                id=floor.id,
                name=floor.name,
                level=floor.level,
                location_count=sum(
                    1
                    for loc in store.locations.values()
                    if loc.floor_id == floor.id and loc.property_id == property_id
                ),
            )
            for floor in sorted(floors, key=lambda f: f.level)
        ]
        building_outs.append(BuildingOut(id=building.id, name=building.name, floors=floor_outs))
    return LocationTreeOut(
        property_id=property_id,
        buildings=building_outs,
        location_count=len(store.locations_for(property_id)),
    )


@router.post("/locations", status_code=status.HTTP_201_CREATED)
def create_location(
    body: LocationCreate,
    _user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN)),
    property_id: PropertyId = Depends(require_property_id),
) -> LocationOut:
    try:
        location = store.create_location(
            property_id=property_id,
            building_id=BuildingId(body.building_id),
            floor_id=FloorId(body.floor_id),
            name=body.name.strip(),
            category=body.category.strip() or "Guest Room",
            kind=body.kind,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return _location_out(location)


@router.patch("/locations/{location_id}/stay")
def update_stay(
    location_id: str,
    body: StayStatusUpdate,
    _user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN, Role.ATTENDANT)),
    property_id: PropertyId = Depends(require_property_id),
) -> dict[str, str]:
    try:
        loc = store.set_stay_status(location_id, property_id, body.stay_status)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="location not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return {"id": str(loc.id), "name": loc.name, "stay_status": loc.stay_status.value}


@router.get("/room-status")
def list_room_status(
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[RoomStatusOut]:
    return [
        RoomStatusOut(code=cfg.code, name=cfg.name, active=cfg.active)
        for cfg in store.room_statuses_for(property_id)
    ]


@router.patch("/room-status/{code}")
def update_room_status(
    code: RoomStatusCode,
    body: RoomStatusUpdate,
    _user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN)),
    property_id: PropertyId = Depends(require_property_id),
) -> RoomStatusOut:
    try:
        cfg = store.set_room_status_active(property_id, code, body.active)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="unknown code") from exc
    return RoomStatusOut(code=cfg.code, name=cfg.name, active=cfg.active)
