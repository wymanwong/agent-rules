from pydantic import BaseModel, EmailStr, Field

from hotelops_api.domain import LocationKind, Role, RoomStatusCode


class AuthenticateRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)
    property_id: str | None = None


class UserOut(BaseModel):
    id: str
    email: EmailStr
    display_name: str
    role: Role


class PropertyOut(BaseModel):
    id: str
    name: str


class AuthenticateResponse(BaseModel):
    token: str
    refresh_token: str
    property_id: str
    user: UserOut
    properties: list[PropertyOut]


class RefreshRequest(BaseModel):
    refresh_token: str


class SessionOut(BaseModel):
    user: UserOut
    property_id: str
    property_name: str
    properties: list[PropertyOut]


class LocationOut(BaseModel):
    id: str
    property_id: str
    building_id: str
    building_name: str
    floor_id: str
    floor_name: str
    name: str
    category: str
    kind: LocationKind


class LocationCreate(BaseModel):
    building_id: str
    floor_id: str
    name: str = Field(min_length=1, max_length=64)
    category: str = "Guest Room"
    kind: LocationKind = LocationKind.ROOM


class BuildingOut(BaseModel):
    id: str
    name: str
    floors: list["FloorOut"]


class FloorOut(BaseModel):
    id: str
    name: str
    level: int
    location_count: int


class LocationTreeOut(BaseModel):
    property_id: str
    buildings: list[BuildingOut]
    location_count: int


class RoomStatusOut(BaseModel):
    code: RoomStatusCode
    name: str
    active: bool


class RoomStatusUpdate(BaseModel):
    active: bool
