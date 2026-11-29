from enum import StrEnum
from typing import NewType

PropertyId = NewType("PropertyId", str)
UserId = NewType("UserId", str)
BuildingId = NewType("BuildingId", str)
FloorId = NewType("FloorId", str)
LocationId = NewType("LocationId", str)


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
