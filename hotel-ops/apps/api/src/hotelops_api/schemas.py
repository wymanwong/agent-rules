from pydantic import BaseModel, EmailStr, Field

from hotelops_api.domain import (
    CleaningOrderStatus,
    ConciergeKind,
    ConciergeStatus,
    IncidentStatus,
    JobOrderStatus,
    LocationKind,
    LostFoundStatus,
    MaintenanceOrderStatus,
    Role,
    RoomStatusCode,
    StayStatus,
)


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
    timezone: str = "Asia/Macau"
    notes: str = ""


class PropertySettingsUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    timezone: str | None = Field(default=None, min_length=1, max_length=64)
    notes: str | None = Field(default=None, max_length=400)


class StaffMemberOut(BaseModel):
    id: str
    email: str
    display_name: str
    role: Role


class StaffCreate(BaseModel):
    email: EmailStr
    display_name: str = Field(min_length=1, max_length=80)
    role: Role
    password: str = Field(min_length=6, max_length=80)


class EscalateRequest(BaseModel):
    note: str = Field(min_length=1, max_length=400)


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
    escalations: list[str] = []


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


class DndMurRow(BaseModel):
    location_id: str
    location_name: str
    building_name: str
    floor_name: str
    dnd_activated_at: str | None
    mur_activated_at: str | None
    dnd_minutes: int | None
    mur_minutes: int | None
    dnd_exceeded: bool
    mur_exceeded: bool


class LocationSignalUpdate(BaseModel):
    dnd: bool | None = None
    mur: bool | None = None


class JobOrderCreate(BaseModel):
    location_id: str
    title: str = Field(min_length=1, max_length=120)
    assigned_to: str | None = None
    courtesy_call: bool = False
    due_in_minutes: int | None = Field(default=None, ge=1, le=24 * 60)


class JobOrderOut(BaseModel):
    id: str
    order_number: str
    property_id: str
    location_id: str
    location_name: str
    title: str
    status: JobOrderStatus
    assigned_to: str | None
    courtesy_call: bool
    created_at: str
    due_at: str | None
    pending_at: str | None


class LostFoundCreate(BaseModel):
    location_id: str | None = None
    description: str = Field(min_length=1, max_length=240)


class LostFoundOut(BaseModel):
    id: str
    property_id: str
    location_id: str | None
    description: str
    status: LostFoundStatus
    created_at: str


class MaintenanceCreate(BaseModel):
    location_id: str
    title: str = Field(min_length=1, max_length=120)


class MaintenanceOut(BaseModel):
    id: str
    property_id: str
    location_id: str
    title: str
    status: MaintenanceOrderStatus
    photo_url: str | None
    created_at: str
    started_at: str | None


class MaintenanceStart(BaseModel):
    photo_url: str | None = None


class DeviceRegister(BaseModel):
    device_id: str = Field(min_length=1, max_length=120)
    platform: str = Field(default="fcm", pattern="^(fcm|stub)$")


class PushOut(BaseModel):
    id: str
    kind: str
    title: str
    body: str
    created_at: str
    recipient_user_ids: list[str]
    delivery_status: str = "stub"
    delivery_detail: str = ""
    read: bool = False


class OfflineSyncItem(BaseModel):
    client_id: str = Field(min_length=1, max_length=120)
    order_id: str
    action: str = Field(pattern="^(start|pause|resume|complete)$")


class OfflineSyncRequest(BaseModel):
    items: list[OfflineSyncItem] = Field(min_length=1)


class OfflineSyncResultItem(BaseModel):
    client_id: str
    order_id: str
    status: str
    applied: bool


class OfflineSyncResponse(BaseModel):
    results: list[OfflineSyncResultItem]


class MatrixPatternOut(BaseModel):
    floor_id: str
    floor_name: str
    building_name: str
    attendant_id: str
    attendant_name: str


class MatrixPatternIn(BaseModel):
    floor_id: str
    attendant_id: str


class MatrixPatternsUpdate(BaseModel):
    patterns: list[MatrixPatternIn]


class TasksheetOut(BaseModel):
    attendant_id: str
    attendant_name: str
    work_date: str
    location_count: int
    order_count: int
    location_names: list[str]
    order_numbers: list[str]


class DashboardWidgetsOut(BaseModel):
    open_cleaning_orders: int
    dnd_exceeded_rooms: int
    pending_jobs: int
    tasksheet_count: int
    assigned_rooms_today: int
    open_maintenance_orders: int = 0
    open_service_orders: int = 0
    open_incidents: int = 0


class AssetOut(BaseModel):
    id: str
    name: str
    tag: str
    location_id: str | None


class InventoryOut(BaseModel):
    id: str
    name: str
    quantity: int
    on_loan: int
    available: int


class InventoryLoan(BaseModel):
    quantity: int = Field(ge=1)


class PmOrderOut(BaseModel):
    id: str
    asset_id: str
    asset_name: str
    title: str
    interval_days: int
    last_done: str | None
    next_due: str
    due: bool


class PmOrderCreate(BaseModel):
    asset_id: str
    title: str = Field(min_length=1, max_length=120)
    interval_days: int = Field(ge=1, le=365)


class PmCalendarDayItem(BaseModel):
    id: str
    title: str
    asset_name: str


class PmCalendarOut(BaseModel):
    year: int
    month: int
    days: dict[str, list[PmCalendarDayItem]]


class CleaningDashboardOut(BaseModel):
    work_date: str
    by_status: dict[str, int]
    open_total: int
    completed: int
    dnd_active: int


class MeterReadingCreate(BaseModel):
    meter_name: str = Field(min_length=1, max_length=80)
    reading: float
    unit: str = Field(default="m3", min_length=1, max_length=16)
    location_id: str | None = None


class MeterReadingOut(BaseModel):
    id: str
    meter_name: str
    reading: float
    unit: str
    location_id: str | None
    recorded_at: str
    recorded_by: str


class ConciergeCreate(BaseModel):
    kind: ConciergeKind
    guest_name: str = Field(min_length=1, max_length=80)
    description: str = Field(min_length=1, max_length=240)
    location_id: str | None = None


class ConciergeOut(BaseModel):
    id: str
    order_number: str
    kind: ConciergeKind
    guest_name: str
    description: str
    status: ConciergeStatus
    location_id: str | None
    created_at: str


class DutyLogCreate(BaseModel):
    body: str = Field(min_length=1, max_length=500)


class DutyLogOut(BaseModel):
    id: str
    author_id: str
    author_name: str = ""
    body: str
    created_at: str


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=80)
    new_password: str = Field(min_length=6, max_length=80)


class ReassignRequest(BaseModel):
    assigned_to: str


class StayStatusUpdate(BaseModel):
    stay_status: StayStatus


class SearchHit(BaseModel):
    kind: str
    id: str
    title: str
    detail: str


class IncidentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    notes: str = ""


class IncidentOut(BaseModel):
    id: str
    title: str
    status: IncidentStatus
    notes: str
    created_at: str


class MapCell(BaseModel):
    location_id: str
    name: str
    x: int
    y: int
    room_status_code: str | None


class MapOverlayOut(BaseModel):
    floor_id: str
    floor_name: str
    building_name: str
    counts: dict[str, int]
    cells: list[MapCell]
