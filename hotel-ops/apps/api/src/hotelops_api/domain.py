from enum import StrEnum
from typing import NewType

PropertyId = NewType("PropertyId", str)
UserId = NewType("UserId", str)


class Role(StrEnum):
    ATTENDANT = "attendant"
    INSPECTOR = "inspector"
    SUPERVISOR = "supervisor"
    ADMIN = "admin"
