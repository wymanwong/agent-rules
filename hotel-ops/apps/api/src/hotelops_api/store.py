"""In-memory seed store. Replace with Postgres in a later PR."""

from __future__ import annotations

from dataclasses import dataclass

from hotelops_api.domain import (
    ROOM_STATUS_NAMES,
    BuildingId,
    FloorId,
    LocationId,
    LocationKind,
    PropertyId,
    Role,
    RoomStatusCode,
    UserId,
)


@dataclass(frozen=True, slots=True)
class Property:
    id: PropertyId
    name: str


@dataclass(frozen=True, slots=True)
class User:
    id: UserId
    email: str
    display_name: str
    role: Role
    password_hash: str
    property_ids: tuple[PropertyId, ...]


@dataclass(frozen=True, slots=True)
class Building:
    id: BuildingId
    property_id: PropertyId
    name: str


@dataclass(frozen=True, slots=True)
class Floor:
    id: FloorId
    property_id: PropertyId
    building_id: BuildingId
    name: str
    level: int


@dataclass(frozen=True, slots=True)
class Location:
    id: LocationId
    property_id: PropertyId
    building_id: BuildingId
    floor_id: FloorId
    name: str
    category: str
    kind: LocationKind


@dataclass
class RoomStatusConfig:
    property_id: PropertyId
    code: RoomStatusCode
    name: str
    active: bool = True


class Store:
    def __init__(self) -> None:
        self.properties: dict[PropertyId, Property] = {}
        self.users_by_email: dict[str, User] = {}
        self.refresh_tokens: dict[str, UserId] = {}
        self.buildings: dict[BuildingId, Building] = {}
        self.floors: dict[FloorId, Floor] = {}
        self.locations: dict[LocationId, Location] = {}
        self.room_statuses: dict[tuple[PropertyId, RoomStatusCode], RoomStatusConfig] = {}

    def seed(self, password_hash: str) -> None:
        p1 = Property(id=PropertyId("prop-harbour"), name="Harbour Tower")
        p2 = Property(id=PropertyId("prop-garden"), name="Garden Wing")
        self.properties = {p1.id: p1, p2.id: p2}

        users = [
            User(
                id=UserId("user-supervisor"),
                email="supervisor@example.com",
                display_name="Dana Supervisor",
                role=Role.SUPERVISOR,
                password_hash=password_hash,
                property_ids=(p1.id, p2.id),
            ),
            User(
                id=UserId("user-attendant"),
                email="attendant@example.com",
                display_name="Alex Attendant",
                role=Role.ATTENDANT,
                password_hash=password_hash,
                property_ids=(p1.id,),
            ),
        ]
        self.users_by_email = {u.email: u for u in users}

        self._seed_room_statuses(p1.id)
        self._seed_room_statuses(p2.id)
        self._seed_harbour_locations(p1.id)
        self._seed_garden_locations(p2.id)

    def _seed_room_statuses(self, property_id: PropertyId) -> None:
        for code, name in ROOM_STATUS_NAMES.items():
            self.room_statuses[(property_id, code)] = RoomStatusConfig(
                property_id=property_id,
                code=code,
                name=name,
                active=True,
            )

    def _seed_harbour_locations(self, property_id: PropertyId) -> None:
        tower_a = Building(id=BuildingId("bldg-harbour-a"), property_id=property_id, name="Tower A")
        tower_b = Building(id=BuildingId("bldg-harbour-b"), property_id=property_id, name="Tower B")
        self.buildings[tower_a.id] = tower_a
        self.buildings[tower_b.id] = tower_b

        # 11 floors × 10 rooms in A = 110, 11 floors × 10 in B = 110 → 220 rooms
        room_no = 1001
        for building, start_level in ((tower_a, 1), (tower_b, 1)):
            for level in range(start_level, start_level + 11):
                floor_id = FloorId(f"floor-{building.id}-{level}")
                self.floors[floor_id] = Floor(
                    id=floor_id,
                    property_id=property_id,
                    building_id=building.id,
                    name=f"L{level}",
                    level=level,
                )
                for _ in range(10):
                    loc_id = LocationId(f"loc-{room_no}")
                    self.locations[loc_id] = Location(
                        id=loc_id,
                        property_id=property_id,
                        building_id=building.id,
                        floor_id=floor_id,
                        name=str(room_no),
                        category="Guest Room",
                        kind=LocationKind.ROOM,
                    )
                    room_no += 1

    def _seed_garden_locations(self, property_id: PropertyId) -> None:
        wing = Building(id=BuildingId("bldg-garden"), property_id=property_id, name="Garden Wing")
        self.buildings[wing.id] = wing
        floor_id = FloorId("floor-garden-1")
        self.floors[floor_id] = Floor(
            id=floor_id,
            property_id=property_id,
            building_id=wing.id,
            name="L1",
            level=1,
        )
        for n in range(1, 21):
            loc_id = LocationId(f"loc-garden-{n}")
            self.locations[loc_id] = Location(
                id=loc_id,
                property_id=property_id,
                building_id=wing.id,
                floor_id=floor_id,
                name=f"G{n:02d}",
                category="Guest Room",
                kind=LocationKind.ROOM,
            )

    def get_user_by_email(self, email: str) -> User | None:
        return self.users_by_email.get(email.lower())

    def get_user(self, user_id: UserId | str) -> User | None:
        target = str(user_id)
        for user in self.users_by_email.values():
            if user.id == target:
                return user
        return None

    def properties_for(self, user: User) -> list[Property]:
        return [self.properties[pid] for pid in user.property_ids if pid in self.properties]

    def locations_for(self, property_id: PropertyId) -> list[Location]:
        return sorted(
            (loc for loc in self.locations.values() if loc.property_id == property_id),
            key=lambda loc: loc.name,
        )

    def room_statuses_for(self, property_id: PropertyId) -> list[RoomStatusConfig]:
        return [
            self.room_statuses[(property_id, code)]
            for code in RoomStatusCode
            if (property_id, code) in self.room_statuses
        ]

    def set_room_status_active(
        self, property_id: PropertyId, code: RoomStatusCode, active: bool
    ) -> RoomStatusConfig:
        key = (property_id, code)
        current = self.room_statuses.get(key)
        if current is None:
            raise KeyError(code)
        updated = RoomStatusConfig(
            property_id=property_id,
            code=code,
            name=current.name,
            active=active,
        )
        self.room_statuses[key] = updated
        return updated

    def create_location(
        self,
        *,
        property_id: PropertyId,
        building_id: BuildingId,
        floor_id: FloorId,
        name: str,
        category: str,
        kind: LocationKind,
    ) -> Location:
        building = self.buildings.get(building_id)
        floor = self.floors.get(floor_id)
        if building is None or building.property_id != property_id:
            raise ValueError("building not in property")
        if floor is None or floor.property_id != property_id or floor.building_id != building_id:
            raise ValueError("floor not in building")
        loc_id = LocationId(f"loc-custom-{name.lower()}-{len(self.locations)+1}")
        location = Location(
            id=loc_id,
            property_id=property_id,
            building_id=building_id,
            floor_id=floor_id,
            name=name,
            category=category,
            kind=kind,
        )
        self.locations[loc_id] = location
        return location


store = Store()
