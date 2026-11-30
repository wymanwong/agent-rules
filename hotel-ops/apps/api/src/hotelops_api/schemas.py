from pydantic import BaseModel, EmailStr, Field

from hotelops_api.domain import CleaningOrderStatus, LocationKind, Role, RoomStatusCode, StayStatus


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


class CleaningServiceOut(BaseModel):
    id: str
    name: str
    preset: bool


class CleaningOrderCreate(BaseModel):
    location_ids: list[str] = Field(min_length=1)
    service_ids: list[str] = Field(min_length=1)
    assigned_to: str | None = None
    additional_info: str = ""


class CleaningOrderOut(BaseModel):
    id: str
    order_number: str
    property_id: str
    location_ids: list[str]
    location_names: list[str]
    service_ids: list[str]
    service_names: list[str]
    assigned_to: str | None
    status: CleaningOrderStatus
    room_status_code: RoomStatusCode | None
    stay_status: StayStatus
    additional_info: str
    created_at: str
    started_at: str | None
    paused_at: str | None
    completed_at: str | None
    legal_actions: list[str]


class StatusConsoleRow(BaseModel):
    location_id: str
    location_name: str
    building_name: str
    floor_name: str
    stay_status: StayStatus
    room_status_code: RoomStatusCode | None
    kind: LocationKind
    open_order_id: str | None
    open_order_number: str | None


class RoomIndicatorRow(BaseModel):
    location_id: str
    location_name: str
    building_name: str
    floor_name: str
    category: str
    room_status_code: RoomStatusCode | None
    stay_status: StayStatus
