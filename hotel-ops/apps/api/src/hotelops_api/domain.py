from enum import StrEnum
from typing import NewType

PropertyId = NewType("PropertyId", str)
UserId = NewType("UserId", str)
BuildingId = NewType("BuildingId", str)
FloorId = NewType("FloorId", str)
LocationId = NewType("LocationId", str)
CleaningOrderId = NewType("CleaningOrderId", str)
CleaningServiceId = NewType("CleaningServiceId", str)
JobOrderId = NewType("JobOrderId", str)
LostFoundId = NewType("LostFoundId", str)
MaintenanceOrderId = NewType("MaintenanceOrderId", str)
PmOrderId = NewType("PmOrderId", str)
AssetId = NewType("AssetId", str)
InventoryItemId = NewType("InventoryItemId", str)
ConciergeOrderId = NewType("ConciergeOrderId", str)
DutyLogId = NewType("DutyLogId", str)
IncidentId = NewType("IncidentId", str)


class Role(StrEnum):
    ATTENDANT = "attendant"
    INSPECTOR = "inspector"
    SUPERVISOR = "supervisor"
    ADMIN = "admin"


class LocationKind(StrEnum):
    ROOM = "room"
    COMMON = "common"


class RoomStatusCode(StrEnum):
    OC = "OC"
    OD = "OD"
    OI = "OI"
    VC = "VC"
    VD = "VD"
    VI = "VI"
    OO = "OO"
    OS = "OS"
    PU = "PU"


ROOM_STATUS_NAMES: dict[RoomStatusCode, str] = {
    RoomStatusCode.OC: "Occupied Clean",
    RoomStatusCode.OD: "Occupied Dirty",
    RoomStatusCode.OI: "Occupied Inspected",
    RoomStatusCode.VC: "Vacant Clean",
    RoomStatusCode.VD: "Vacant Dirty",
    RoomStatusCode.VI: "Vacant Inspected",
    RoomStatusCode.OO: "Out Of Order",
    RoomStatusCode.OS: "Out Of Service",
    RoomStatusCode.PU: "Pickup",
}


class CleaningOrderStatus(StrEnum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    PAUSED = "PAUSED"
    COMPLETE = "COMPLETE"
    CANCELLED = "CANCELLED"


class StayStatus(StrEnum):
    VACANT = "VACANT"
    OCCUPIED = "OCCUPIED"
    ARRIVAL = "ARRIVAL"
    DEPARTURE = "DEPARTURE"


class JobOrderStatus(StrEnum):
    OPEN = "OPEN"
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETE = "COMPLETE"


class LostFoundStatus(StrEnum):
    OPEN = "OPEN"
    CLAIMED = "CLAIMED"
    CLOSED = "CLOSED"


class MaintenanceOrderStatus(StrEnum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETE = "COMPLETE"


class ConciergeKind(StrEnum):
    BAGGAGE = "baggage"
    PARCEL = "parcel"
    PROPERTY_LF = "property_lf"


class ConciergeStatus(StrEnum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETE = "COMPLETE"


class IncidentStatus(StrEnum):
    OPEN = "OPEN"
    INVESTIGATING = "INVESTIGATING"
    CLOSED = "CLOSED"
