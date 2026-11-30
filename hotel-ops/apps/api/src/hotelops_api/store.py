"""In-memory operational store with optional SQLite snapshot persistence.

Set HOTELOPS_DATA_PATH to a .db file to survive process restarts.
Relational Postgres remains a later hardening step.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, timedelta

from hotelops_api.co_machine import transition as co_transition
from hotelops_api.dnd import duration_minutes, is_exceeded
from hotelops_api.matrix import Assignment, MatrixPattern, assign_rooms
from hotelops_api.pm_schedule import is_due, next_due
from hotelops_api.domain import (
    ROOM_STATUS_NAMES,
    AssetId,
    BuildingId,
    CleaningOrderId,
    CleaningOrderStatus,
    CleaningServiceId,
    ConciergeKind,
    ConciergeOrderId,
    ConciergeStatus,
    DutyLogId,
    FloorId,
    IncidentId,
    IncidentStatus,
    InventoryItemId,
    JobOrderId,
    JobOrderStatus,
    LocationId,
    LocationKind,
    LostFoundId,
    LostFoundStatus,
    MaintenanceOrderId,
    MaintenanceOrderStatus,
    PmOrderId,
    PropertyId,
    Role,
    RoomStatusCode,
    StayStatus,
    UserId,
)


@dataclass(frozen=True, slots=True)
class Property:
    id: PropertyId
    name: str
    timezone: str = "Asia/Macau"
    notes: str = ""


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
    room_status_code: RoomStatusCode | None = None
    stay_status: StayStatus = StayStatus.VACANT
    dnd_activated_at: datetime | None = None
    mur_activated_at: datetime | None = None


@dataclass
class JobOrder:
    id: JobOrderId
    property_id: PropertyId
    location_id: LocationId
    title: str
    status: JobOrderStatus
    assigned_to: UserId | None
    courtesy_call: bool
    created_at: datetime
    due_at: datetime | None = None
    pending_at: datetime | None = None
    last_push_at: datetime | None = None
    order_number: str = ""


@dataclass
class LostFoundItem:
    id: LostFoundId
    property_id: PropertyId
    location_id: LocationId | None
    description: str
    status: LostFoundStatus
    created_at: datetime


@dataclass
class MaintenanceOrder:
    id: MaintenanceOrderId
    property_id: PropertyId
    location_id: LocationId
    title: str
    status: MaintenanceOrderStatus
    photo_url: str | None
    created_at: datetime
    started_at: datetime | None = None
    assigned_to: UserId | None = None


@dataclass
class Asset:
    id: AssetId
    property_id: PropertyId
    name: str
    location_id: LocationId | None
    tag: str


@dataclass
class InventoryItem:
    id: InventoryItemId
    property_id: PropertyId
    name: str
    quantity: int
    on_loan: int = 0


@dataclass
class PmOrder:
    id: PmOrderId
    property_id: PropertyId
    asset_id: AssetId
    title: str
    interval_days: int
    last_done: date | None
    next_due: date


@dataclass
class ConciergeOrder:
    id: ConciergeOrderId
    property_id: PropertyId
    kind: ConciergeKind
    guest_name: str
    description: str
    status: ConciergeStatus
    location_id: LocationId | None
    created_at: datetime
    order_number: str = ""


@dataclass
class DutyLogEntry:
    id: DutyLogId
    property_id: PropertyId
    author_id: UserId
    body: str
    created_at: datetime


@dataclass
class IncidentCase:
    id: IncidentId
    property_id: PropertyId
    title: str
    status: IncidentStatus
    created_at: datetime
    notes: str = ""


@dataclass
class MeterReading:
    id: str
    property_id: PropertyId
    meter_name: str
    location_id: LocationId | None
    reading: float
    unit: str
    recorded_at: datetime
    recorded_by: UserId


@dataclass
class ServiceOrder:
    id: str
    property_id: PropertyId
    kind: str
    title: str
    guest_name: str
    location_id: LocationId | None
    notes: str
    status: str
    created_at: datetime


@dataclass
class ChecklistItem:
    id: str
    order_id: CleaningOrderId
    label: str
    passed: bool | None = None


@dataclass
class SavedReport:
    id: str
    property_id: PropertyId
    user_id: UserId
    name: str
    report_id: str
    building_id: str | None
    created_at: datetime


@dataclass
class ChatMessage:
    id: str
    property_id: PropertyId
    user_id: UserId
    display_name: str
    body: str
    created_at: datetime


@dataclass
class PushMessage:
    id: str
    property_id: PropertyId
    kind: str
    title: str
    body: str
    created_at: datetime
    recipient_user_ids: list[UserId]
    delivery_status: str = "stub"
    delivery_detail: str = ""
    read: bool = False


@dataclass
class DeviceRegistration:
    device_id: str
    user_id: UserId
    property_id: PropertyId
    platform: str  # fcm | stub (FCM only; real send deferred until FCM_SERVER_KEY)


@dataclass
class Tasksheet:
    property_id: PropertyId
    work_date: date
    attendant_id: UserId
    attendant_name: str
    location_ids: list[LocationId]
    order_ids: list[CleaningOrderId]


@dataclass
class RoomStatusConfig:
    property_id: PropertyId
    code: RoomStatusCode
    name: str
    active: bool = True


@dataclass(frozen=True, slots=True)
class CleaningService:
    id: CleaningServiceId
    property_id: PropertyId
    name: str
    preset: bool = False


@dataclass
class CleaningOrder:
    id: CleaningOrderId
    property_id: PropertyId
    location_ids: list[LocationId]
    service_ids: list[CleaningServiceId]
    assigned_to: UserId | None
    status: CleaningOrderStatus
    room_status_code: RoomStatusCode | None
    stay_status: StayStatus
    created_at: datetime
    started_at: datetime | None = None
    paused_at: datetime | None = None
    completed_at: datetime | None = None
    additional_info: str = ""
    order_number: str = ""
    escalations: list[str] | None = None


class Store:
    def __init__(self) -> None:
        self.properties: dict[PropertyId, Property] = {}
        self.users_by_email: dict[str, User] = {}
        self.refresh_tokens: dict[str, UserId] = {}
        self.buildings: dict[BuildingId, Building] = {}
        self.floors: dict[FloorId, Floor] = {}
        self.locations: dict[LocationId, Location] = {}
        self.room_statuses: dict[tuple[PropertyId, RoomStatusCode], RoomStatusConfig] = {}
        self.cleaning_services: dict[CleaningServiceId, CleaningService] = {}
        self.cleaning_orders: dict[CleaningOrderId, CleaningOrder] = {}
        self.job_orders: dict[JobOrderId, JobOrder] = {}
        self.lost_found: dict[LostFoundId, LostFoundItem] = {}
        self.maintenance_orders: dict[MaintenanceOrderId, MaintenanceOrder] = {}
        self.assets: dict[AssetId, Asset] = {}
        self.inventory: dict[InventoryItemId, InventoryItem] = {}
        self.pm_orders: dict[PmOrderId, PmOrder] = {}
        self.concierge_orders: dict[ConciergeOrderId, ConciergeOrder] = {}
        self.duty_logs: dict[DutyLogId, DutyLogEntry] = {}
        self.incidents: dict[IncidentId, IncidentCase] = {}
        self.devices: dict[str, DeviceRegistration] = {}
        self.push_messages: list[PushMessage] = []
        self.sync_receipts: set[str] = set()
        self.matrix_patterns: dict[PropertyId, list[MatrixPattern]] = {}
        self.tasksheets: dict[tuple[PropertyId, date, UserId], Tasksheet] = {}
        self.saved_reports: dict[str, SavedReport] = {}
        self.chat_messages: list[ChatMessage] = []
        self.meter_readings: dict[str, MeterReading] = {}
        self.service_orders: dict[str, ServiceOrder] = {}
        self.checklists: dict[CleaningOrderId, list[ChecklistItem]] = {}
        self._co_seq = 0
        self._job_seq = 0
        self._lf_seq = 0
        self._mo_seq = 0
        self._push_seq = 0
        self._asset_seq = 0
        self._inv_seq = 0
        self._pm_seq = 0
        self._cg_seq = 0
        self._duty_seq = 0
        self._inc_seq = 0
        self._saved_report_seq = 0
        self._chat_seq = 0
        self._meter_seq = 0
        self._svc_seq = 0

    def seed(self, password_hash: str) -> None:
        self.properties.clear()
        self.users_by_email.clear()
        self.refresh_tokens.clear()
        self.buildings.clear()
        self.floors.clear()
        self.locations.clear()
        self.room_statuses.clear()
        self.cleaning_services.clear()
        self.cleaning_orders.clear()
        self.job_orders.clear()
        self.lost_found.clear()
        self.maintenance_orders.clear()
        self.assets.clear()
        self.inventory.clear()
        self.pm_orders.clear()
        self.concierge_orders.clear()
        self.duty_logs.clear()
        self.incidents.clear()
        self.devices.clear()
        self.push_messages.clear()
        self.sync_receipts.clear()
        self.matrix_patterns.clear()
        self.tasksheets.clear()
        self.saved_reports.clear()
        self.chat_messages.clear()
        self.meter_readings.clear()
        self.service_orders.clear()
        self.checklists.clear()
        self._co_seq = 0
        self._job_seq = 0
        self._lf_seq = 0
        self._mo_seq = 0
        self._push_seq = 0
        self._asset_seq = 0
        self._inv_seq = 0
        self._pm_seq = 0
        self._cg_seq = 0
        self._duty_seq = 0
        self._inc_seq = 0
        self._saved_report_seq = 0
        self._chat_seq = 0
        self._meter_seq = 0
        self._svc_seq = 0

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
        self._seed_services(p1.id)
        self._seed_services(p2.id)
        self._seed_dnd_samples(p1.id)
        self._seed_matrix(p1.id)
        self._seed_fm(p1.id)

    def _seed_room_statuses(self, property_id: PropertyId) -> None:
        for code, name in ROOM_STATUS_NAMES.items():
            self.room_statuses[(property_id, code)] = RoomStatusConfig(
                property_id=property_id,
                code=code,
                name=name,
                active=True,
            )

    def _seed_services(self, property_id: PropertyId) -> None:
        for sid, name, preset in (
            (f"svc-{property_id}-daily", "Daily Assignment", True),
            (f"svc-{property_id}-eng", "Engineering Touch Up", True),
            (f"svc-{property_id}-checkout", "Checkout Clean", False),
        ):
            service = CleaningService(
                id=CleaningServiceId(sid),
                property_id=property_id,
                name=name,
                preset=preset,
            )
            self.cleaning_services[service.id] = service

    def _seed_fm(self, property_id: PropertyId) -> None:
        loc = next(
            (loc for loc in self.locations.values() if loc.property_id == property_id),
            None,
        )
        self._asset_seq += 1
        asset = Asset(
            id=AssetId(f"asset-{property_id}-{self._asset_seq}"),
            property_id=property_id,
            name="AHU-1",
            location_id=loc.id if loc else None,
            tag="HVAC-01",
        )
        self.assets[asset.id] = asset
        self._inv_seq += 1
        item = InventoryItem(
            id=InventoryItemId(f"inv-{property_id}-{self._inv_seq}"),
            property_id=property_id,
            name="Spare filter",
            quantity=12,
            on_loan=2,
        )
        self.inventory[item.id] = item
        today = date.today()
        due = next_due(today - timedelta(days=40), interval_days=30, today=today)
        self._pm_seq += 1
        pm = PmOrder(
            id=PmOrderId(f"pm-{property_id}-{self._pm_seq}"),
            property_id=property_id,
            asset_id=asset.id,
            title="AHU filter change",
            interval_days=30,
            last_done=today - timedelta(days=40),
            next_due=due,
        )
        self.pm_orders[pm.id] = pm
        self._mo_seq += 1
        if loc is not None:
            mo = MaintenanceOrder(
                id=MaintenanceOrderId(f"mo-{property_id}-{self._mo_seq}"),
                property_id=property_id,
                location_id=loc.id,
                title="Seed HVAC inspection",
                status=MaintenanceOrderStatus.OPEN,
                photo_url=None,
                created_at=datetime.now(UTC),
            )
            self.maintenance_orders[mo.id] = mo
        self._meter_seq += 1
        self.meter_readings[f"meter-{property_id}-{self._meter_seq}"] = MeterReading(
            id=f"meter-{property_id}-{self._meter_seq}",
            property_id=property_id,
            meter_name="Main water",
            location_id=loc.id if loc else None,
            reading=1042.5,
            unit="m3",
            recorded_at=datetime.now(UTC) - timedelta(days=1),
            recorded_by=UserId("user-supervisor"),
        )
        for kind, title in (
            ("guest", "Extra towels"),
            ("posting", "Late checkout fee"),
            ("minibar", "Restock soft drinks"),
            ("facility", "Boardroom A booking"),
            ("other", "Flower delivery"),
        ):
            self._svc_seq += 1
            sid = f"svc-{property_id}-{self._svc_seq}"
            self.service_orders[sid] = ServiceOrder(
                id=sid,
                property_id=property_id,
                kind=kind,
                title=title,
                guest_name="Seed Guest",
                location_id=loc.id if loc else None,
                notes="",
                status="OPEN",
                created_at=datetime.now(UTC),
            )

    def _seed_matrix(self, property_id: PropertyId) -> None:
        # Tower A floors → attendant; Tower B floors fall through to round-robin.
        patterns = [
            MatrixPattern(floor_id=str(fid), attendant_id="user-attendant")
            for fid, floor in self.floors.items()
            if floor.property_id == property_id and "harbour-a" in str(floor.building_id)
        ]
        self.matrix_patterns[property_id] = patterns

    def _seed_dnd_samples(self, property_id: PropertyId) -> None:
        # Mark a few Harbour rooms DND/MUR so filters have fixtures.
        now = datetime.now(UTC)
        samples = [
            ("loc-1050", 45, None),  # DND exceeded at 30m threshold
            ("loc-1051", 10, None),  # DND under threshold
            ("loc-1052", None, 20),  # MUR only
        ]
        for loc_id, dnd_mins, mur_mins in samples:
            lid = LocationId(loc_id)
            loc = self.locations.get(lid)
            if loc is None or loc.property_id != property_id:
                continue
            dnd_at = now.replace(microsecond=0) - timedelta(minutes=dnd_mins) if dnd_mins is not None else None
            mur_at = now.replace(microsecond=0) - timedelta(minutes=mur_mins) if mur_mins is not None else None
            self.locations[lid] = replace(
                loc,
                stay_status=StayStatus.OCCUPIED,
                dnd_activated_at=dnd_at,
                mur_activated_at=mur_at,
            )

    def _seed_harbour_locations(self, property_id: PropertyId) -> None:
        tower_a = Building(id=BuildingId("bldg-harbour-a"), property_id=property_id, name="Tower A")
        tower_b = Building(id=BuildingId("bldg-harbour-b"), property_id=property_id, name="Tower B")
        self.buildings[tower_a.id] = tower_a
        self.buildings[tower_b.id] = tower_b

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
                    # Match observed SJM mix: many VD, some OD
                    code = RoomStatusCode.VD if room_no % 5 else RoomStatusCode.OD
                    self.locations[loc_id] = Location(
                        id=loc_id,
                        property_id=property_id,
                        building_id=building.id,
                        floor_id=floor_id,
                        name=str(room_no),
                        category="Guest Room",
                        kind=LocationKind.ROOM,
                        room_status_code=code,
                        stay_status=StayStatus.VACANT,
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
                room_status_code=RoomStatusCode.VC,
                stay_status=StayStatus.VACANT,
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

    def staff_for(self, property_id: PropertyId) -> list[User]:
        return sorted(
            (u for u in self.users_by_email.values() if property_id in u.property_ids),
            key=lambda u: (u.role.value, u.display_name),
        )

    def create_staff(
        self,
        *,
        property_id: PropertyId,
        email: str,
        display_name: str,
        role: Role,
        password_hash: str,
    ) -> User:
        key = email.strip().lower()
        if key in self.users_by_email:
            raise ValueError("email already exists")
        if role not in {Role.ATTENDANT, Role.INSPECTOR, Role.SUPERVISOR, Role.ADMIN}:
            raise ValueError("invalid role")
        slug = "".join(ch for ch in key.split("@")[0] if ch.isalnum()) or "user"
        user_id = UserId(f"user-{slug}")
        n = 2
        while any(u.id == user_id for u in self.users_by_email.values()):
            user_id = UserId(f"user-{slug}-{n}")
            n += 1
        user = User(
            id=user_id,
            email=key,
            display_name=display_name.strip() or slug,
            role=role,
            password_hash=password_hash,
            property_ids=(property_id,),
        )
        self.users_by_email[key] = user
        return user

    def property_settings(self, property_id: PropertyId) -> Property:
        prop = self.properties.get(property_id)
        if prop is None:
            raise KeyError(property_id)
        return prop

    def update_property_settings(
        self,
        property_id: PropertyId,
        *,
        name: str | None = None,
        timezone: str | None = None,
        notes: str | None = None,
    ) -> Property:
        prop = self.property_settings(property_id)
        updated = Property(
            id=prop.id,
            name=(name if name is not None else prop.name).strip() or prop.name,
            timezone=(timezone if timezone is not None else prop.timezone).strip() or prop.timezone,
            notes=notes if notes is not None else prop.notes,
        )
        self.properties[property_id] = updated
        return updated

    def escalate_cleaning_order(
        self,
        order_id: str,
        property_id: PropertyId,
        *,
        note: str,
        by: UserId,
    ) -> CleaningOrder:
        oid = CleaningOrderId(order_id)
        order = self.cleaning_orders.get(oid)
        if order is None or order.property_id != property_id:
            raise KeyError(order_id)
        stamp = datetime.now(UTC).isoformat(timespec="seconds")
        line = f"[{stamp}] {by}: {note.strip()}"
        if order.escalations is None:
            order.escalations = []
        order.escalations.append(line)
        if order.additional_info:
            order.additional_info = f"{order.additional_info}\n{line}"
        else:
            order.additional_info = line
        return order

    def reassign_cleaning_order(
        self,
        order_id: str,
        property_id: PropertyId,
        *,
        assigned_to: UserId,
    ) -> CleaningOrder:
        order = self.cleaning_orders.get(CleaningOrderId(order_id))
        if order is None or order.property_id != property_id:
            raise KeyError(order_id)
        if order.status in {CleaningOrderStatus.COMPLETE, CleaningOrderStatus.CANCELLED}:
            raise ValueError("order is closed")
        assignee = self.get_user(assigned_to)
        if assignee is None or property_id not in assignee.property_ids:
            raise ValueError("assignee not on property")
        order.assigned_to = UserId(assignee.id)
        return order

    def set_password(self, user_id: UserId | str, password_hash: str) -> User:
        user = self.get_user(user_id)
        if user is None:
            raise KeyError(user_id)
        updated = replace(user, password_hash=password_hash)
        self.users_by_email[user.email] = updated
        return updated

    def search(self, property_id: PropertyId, query: str, *, limit: int = 20) -> list[dict[str, str]]:
        needle = query.strip().lower()
        if len(needle) < 2:
            raise ValueError("query too short")
        hits: list[dict[str, str]] = []

        def add(kind: str, item_id: str, title: str, detail: str) -> None:
            if len(hits) >= limit:
                return
            blob = f"{title} {detail}".lower()
            if needle in blob:
                hits.append({"kind": kind, "id": item_id, "title": title, "detail": detail})

        for loc in self.locations_for(property_id):
            add("location", str(loc.id), loc.name, loc.kind.value)
        for order in self.cleaning_orders.values():
            if order.property_id != property_id:
                continue
            add("cleaning_order", str(order.id), order.order_number, order.status.value)
        for job in self.jobs_for(property_id):
            add("job", str(job.id), job.order_number or job.title, job.title)
        for case in self.incidents_for(property_id):
            add("incident", str(case.id), case.title, case.status.value)
        for svc in self.service_orders_for(property_id):
            add("service", svc.id, svc.title, f"{svc.kind} {svc.guest_name}")
        return hits

    def set_stay_status(self, location_id: str, property_id: PropertyId, stay_status: StayStatus) -> Location:
        loc = self.locations.get(LocationId(location_id))
        if loc is None or loc.property_id != property_id:
            raise KeyError(location_id)
        if loc.kind != LocationKind.ROOM:
            raise ValueError("stay status applies to rooms")
        updated = replace(loc, stay_status=stay_status)
        self.locations[updated.id] = updated
        return updated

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
            room_status_code=RoomStatusCode.VD,
            stay_status=StayStatus.VACANT,
        )
        self.locations[loc_id] = location
        return location

    def services_for(self, property_id: PropertyId) -> list[CleaningService]:
        return [s for s in self.cleaning_services.values() if s.property_id == property_id]

    def create_cleaning_order(
        self,
        *,
        property_id: PropertyId,
        location_ids: list[LocationId],
        service_ids: list[CleaningServiceId],
        assigned_to: UserId | None,
        additional_info: str = "",
    ) -> CleaningOrder:
        if not location_ids:
            raise ValueError("at least one location required")
        if not service_ids:
            raise ValueError("at least one service required")
        for lid in location_ids:
            loc = self.locations.get(lid)
            if loc is None or loc.property_id != property_id:
                raise ValueError(f"location not in property: {lid}")
        for sid in service_ids:
            svc = self.cleaning_services.get(sid)
            if svc is None or svc.property_id != property_id:
                raise ValueError(f"service not in property: {sid}")

        primary = self.locations[location_ids[0]]
        self._co_seq += 1
        order_id = CleaningOrderId(f"co-{property_id}-{self._co_seq}")
        order = CleaningOrder(
            id=order_id,
            property_id=property_id,
            location_ids=list(location_ids),
            service_ids=list(service_ids),
            assigned_to=assigned_to,
            status=CleaningOrderStatus.OPEN,
            room_status_code=primary.room_status_code,
            stay_status=primary.stay_status,
            created_at=datetime.now(UTC),
            additional_info=additional_info,
            order_number=f"CO-{date.today().strftime('%Y%m%d')}-{self._co_seq:04d}",
        )
        self.cleaning_orders[order_id] = order
        return order

    def cleaning_orders_for(
        self,
        property_id: PropertyId,
        *,
        tab: str = "today",
        assigned_to: UserId | None = None,
    ) -> list[CleaningOrder]:
        today = date.today()
        orders = [o for o in self.cleaning_orders.values() if o.property_id == property_id]
        if assigned_to is not None:
            orders = [o for o in orders if o.assigned_to == assigned_to]
        if tab == "open":
            orders = [o for o in orders if o.status in {CleaningOrderStatus.OPEN, CleaningOrderStatus.IN_PROGRESS, CleaningOrderStatus.PAUSED}]
        elif tab == "closed":
            orders = [o for o in orders if o.status in {CleaningOrderStatus.COMPLETE, CleaningOrderStatus.CANCELLED}]
        else:  # today
            orders = [o for o in orders if o.created_at.date() == today]
        return sorted(orders, key=lambda o: o.created_at, reverse=True)

    def apply_co_action(self, order_id: CleaningOrderId, action: str, property_id: PropertyId) -> CleaningOrder:
        order = self.cleaning_orders.get(order_id)
        if order is None or order.property_id != property_id:
            raise KeyError(order_id)
        next_status = co_transition(order.status, action)
        now = datetime.now(UTC)
        if action == "start":
            order.started_at = now
            order.paused_at = None
        elif action == "pause":
            order.paused_at = now
        elif action == "resume":
            order.paused_at = None
        elif action == "complete":
            order.completed_at = now
            # After passed inspection path: vacant -> VI, occupied -> OI
            for lid in order.location_ids:
                loc = self.locations[lid]
                inspected = (
                    RoomStatusCode.VI
                    if loc.stay_status == StayStatus.VACANT
                    else RoomStatusCode.OI
                )
                self.locations[lid] = replace(loc, room_status_code=inspected)
            order.room_status_code = (
                RoomStatusCode.VI if order.stay_status == StayStatus.VACANT else RoomStatusCode.OI
            )
        order.status = next_status
        return order

    def apply_co_action_idempotent(
        self,
        *,
        client_id: str,
        order_id: CleaningOrderId,
        action: str,
        property_id: PropertyId,
    ) -> tuple[CleaningOrder, bool]:
        """Returns (order, applied). Duplicate client_id is a no-op replay."""
        if client_id in self.sync_receipts:
            order = self.cleaning_orders.get(order_id)
            if order is None or order.property_id != property_id:
                raise KeyError(order_id)
            return order, False
        order = self.apply_co_action(order_id, action, property_id)
        self.sync_receipts.add(client_id)
        return order, True

    def set_location_signal(
        self,
        location_id: LocationId,
        property_id: PropertyId,
        *,
        dnd: bool | None = None,
        mur: bool | None = None,
    ) -> Location:
        loc = self.locations.get(location_id)
        if loc is None or loc.property_id != property_id:
            raise KeyError(location_id)
        now = datetime.now(UTC)
        dnd_at = loc.dnd_activated_at
        mur_at = loc.mur_activated_at
        if dnd is True:
            dnd_at = now
        elif dnd is False:
            dnd_at = None
        if mur is True:
            mur_at = now
        elif mur is False:
            mur_at = None
        updated = replace(loc, dnd_activated_at=dnd_at, mur_activated_at=mur_at)
        self.locations[location_id] = updated
        return updated

    def dnd_mur_rows(
        self,
        property_id: PropertyId,
        *,
        filter_mode: str = "all",
        threshold_minutes: int = 30,
        now: datetime | None = None,
    ) -> list[dict]:
        current = now or datetime.now(UTC)
        rows: list[dict] = []
        for loc in self.locations_for(property_id):
            if loc.kind != LocationKind.ROOM:
                continue
            dnd_mins = duration_minutes(loc.dnd_activated_at, now=current)
            mur_mins = duration_minutes(loc.mur_activated_at, now=current)
            dnd_exceeded = is_exceeded(
                loc.dnd_activated_at, threshold_minutes=threshold_minutes, now=current
            )
            mur_exceeded = is_exceeded(
                loc.mur_activated_at, threshold_minutes=threshold_minutes, now=current
            )
            if filter_mode == "dnd_exceeded" and not dnd_exceeded:
                continue
            if filter_mode == "mur_exceeded" and not mur_exceeded:
                continue
            if filter_mode == "active" and dnd_mins is None and mur_mins is None:
                continue
            building = self.buildings[loc.building_id]
            floor = self.floors[loc.floor_id]
            rows.append(
                {
                    "location_id": loc.id,
                    "location_name": loc.name,
                    "building_name": building.name,
                    "floor_name": floor.name,
                    "dnd_activated_at": loc.dnd_activated_at.isoformat() if loc.dnd_activated_at else None,
                    "mur_activated_at": loc.mur_activated_at.isoformat() if loc.mur_activated_at else None,
                    "dnd_minutes": dnd_mins,
                    "mur_minutes": mur_mins,
                    "dnd_exceeded": dnd_exceeded,
                    "mur_exceeded": mur_exceeded,
                }
            )
        return rows

    def create_job(
        self,
        *,
        property_id: PropertyId,
        location_id: LocationId,
        title: str,
        assigned_to: UserId | None,
        courtesy_call: bool = False,
        due_at: datetime | None = None,
    ) -> JobOrder:
        loc = self.locations.get(location_id)
        if loc is None or loc.property_id != property_id:
            raise ValueError("location not in property")
        self._job_seq += 1
        job_id = JobOrderId(f"job-{property_id}-{self._job_seq}")
        job = JobOrder(
            id=job_id,
            property_id=property_id,
            location_id=location_id,
            title=title,
            status=JobOrderStatus.OPEN,
            assigned_to=assigned_to,
            courtesy_call=courtesy_call,
            created_at=datetime.now(UTC),
            due_at=due_at,
            order_number=f"JO-{date.today().strftime('%Y%m%d')}-{self._job_seq:04d}",
        )
        self.job_orders[job_id] = job
        return job

    def jobs_for(self, property_id: PropertyId) -> list[JobOrder]:
        return sorted(
            (j for j in self.job_orders.values() if j.property_id == property_id),
            key=lambda j: j.created_at,
            reverse=True,
        )

    def mark_job_pending(self, job_id: JobOrderId, property_id: PropertyId) -> JobOrder:
        job = self.job_orders.get(job_id)
        if job is None or job.property_id != property_id:
            raise KeyError(job_id)
        job.status = JobOrderStatus.PENDING
        job.pending_at = datetime.now(UTC)
        self.fanout_push(
            property_id=property_id,
            kind="job_pending",
            title=f"Job pending {job.order_number}",
            body=job.title,
            recipient_user_ids=[job.assigned_to] if job.assigned_to else [],
        )
        job.last_push_at = datetime.now(UTC)
        return job

    def start_job(self, job_id: JobOrderId, property_id: PropertyId) -> JobOrder:
        job = self.job_orders.get(job_id)
        if job is None or job.property_id != property_id:
            raise KeyError(job_id)
        if job.status not in {JobOrderStatus.OPEN, JobOrderStatus.PENDING}:
            raise ValueError(f"cannot start from {job.status.value}")
        job.status = JobOrderStatus.IN_PROGRESS
        return job

    def complete_job(self, job_id: JobOrderId, property_id: PropertyId) -> JobOrder:
        job = self.job_orders.get(job_id)
        if job is None or job.property_id != property_id:
            raise KeyError(job_id)
        if job.status == JobOrderStatus.COMPLETE:
            return job
        job.status = JobOrderStatus.COMPLETE
        return job

    def reassign_job(self, job_id: JobOrderId, property_id: PropertyId, *, assigned_to: UserId) -> JobOrder:
        job = self.job_orders.get(job_id)
        if job is None or job.property_id != property_id:
            raise KeyError(job_id)
        if job.status == JobOrderStatus.COMPLETE:
            raise ValueError("job is complete")
        assignee = self.get_user(assigned_to)
        if assignee is None or property_id not in assignee.property_ids:
            raise ValueError("assignee not on property")
        job.assigned_to = UserId(assignee.id)
        return job

    def complete_concierge(self, order_id: str, property_id: PropertyId) -> ConciergeOrder:
        order = self.concierge_orders.get(ConciergeOrderId(order_id))
        if order is None or order.property_id != property_id:
            raise KeyError(order_id)
        order.status = ConciergeStatus.COMPLETE
        return order

    def claim_lost_found(self, item_id: str, property_id: PropertyId) -> LostFoundItem:
        item = self.lost_found.get(LostFoundId(item_id))
        if item is None or item.property_id != property_id:
            raise KeyError(item_id)
        item.status = LostFoundStatus.CLAIMED
        return item

    def close_lost_found(self, item_id: str, property_id: PropertyId) -> LostFoundItem:
        item = self.lost_found.get(LostFoundId(item_id))
        if item is None or item.property_id != property_id:
            raise KeyError(item_id)
        item.status = LostFoundStatus.CLOSED
        return item

    def mark_push_read(self, push_id: str, property_id: PropertyId) -> PushMessage:
        for message in self.push_messages:
            if message.id == push_id and message.property_id == property_id:
                message.read = True
                return message
        raise KeyError(push_id)

    def register_device(
        self, *, device_id: str, user_id: UserId, property_id: PropertyId, platform: str
    ) -> DeviceRegistration:
        reg = DeviceRegistration(
            device_id=device_id,
            user_id=user_id,
            property_id=property_id,
            platform=platform,
        )
        self.devices[device_id] = reg
        return reg

    def fanout_push(
        self,
        *,
        property_id: PropertyId,
        kind: str,
        title: str,
        body: str,
        recipient_user_ids: list[UserId | None],
    ) -> PushMessage:
        from hotelops_api.fcm import deliver_fcm

        recipients = [uid for uid in recipient_user_ids if uid]
        if not recipients:
            # Broadcast to all devices on property when no assignee.
            recipients = list({d.user_id for d in self.devices.values() if d.property_id == property_id})
        tokens = [
            d.device_id
            for d in self.devices.values()
            if d.property_id == property_id and d.platform == "fcm" and d.user_id in set(recipients)
        ]
        if not recipients:
            tokens = [
                d.device_id
                for d in self.devices.values()
                if d.property_id == property_id and d.platform == "fcm"
            ]
        receipt = deliver_fcm(
            device_tokens=tokens,
            title=title,
            body=body,
            data={"kind": kind, "property_id": str(property_id)},
        )
        self._push_seq += 1
        msg = PushMessage(
            id=f"push-{self._push_seq}",
            property_id=property_id,
            kind=kind,
            title=title,
            body=body,
            created_at=datetime.now(UTC),
            recipient_user_ids=recipients,
            delivery_status=str(receipt.get("status") or "stub"),
            delivery_detail=str(receipt.get("detail") or ""),
        )
        self.push_messages.append(msg)
        return msg

    def tick_pending_pushes(
        self, property_id: PropertyId, *, now: datetime | None = None, interval_minutes: int = 3
    ) -> list[PushMessage]:
        """Simulate FCM/APNs pending reminder every N minutes."""
        current = now or datetime.now(UTC)
        fired: list[PushMessage] = []
        for job in self.jobs_for(property_id):
            if job.status != JobOrderStatus.PENDING or job.pending_at is None:
                continue
            last = job.last_push_at or job.pending_at
            if (current - last).total_seconds() < interval_minutes * 60:
                continue
            msg = self.fanout_push(
                property_id=property_id,
                kind="job_pending_reminder",
                title=f"Still pending {job.order_number}",
                body=job.title,
                recipient_user_ids=[job.assigned_to] if job.assigned_to else [],
            )
            job.last_push_at = current
            fired.append(msg)
        # Deadline 70%: remaining window <= 30% of total duration
        for job in self.jobs_for(property_id):
            if job.due_at is None or job.status in {JobOrderStatus.COMPLETE}:
                continue
            total = (job.due_at - job.created_at).total_seconds()
            if total <= 0:
                continue
            remaining = (job.due_at - current).total_seconds()
            if remaining < 0:
                continue
            if remaining / total > 0.30:
                continue
            # fire once per job via kind+id uniqueness in recent pushes
            already = any(
                m.kind == "job_deadline_70" and job.order_number in m.title
                for m in self.push_messages
            )
            if already:
                continue
            fired.append(
                self.fanout_push(
                    property_id=property_id,
                    kind="job_deadline_70",
                    title=f"Deadline 70% {job.order_number}",
                    body=job.title,
                    recipient_user_ids=[job.assigned_to] if job.assigned_to else [],
                )
            )
        return fired

    def create_lost_found(
        self,
        *,
        property_id: PropertyId,
        location_id: LocationId | None,
        description: str,
    ) -> LostFoundItem:
        if location_id is not None:
            loc = self.locations.get(location_id)
            if loc is None or loc.property_id != property_id:
                raise ValueError("location not in property")
        self._lf_seq += 1
        item = LostFoundItem(
            id=LostFoundId(f"lf-{property_id}-{self._lf_seq}"),
            property_id=property_id,
            location_id=location_id,
            description=description,
            status=LostFoundStatus.OPEN,
            created_at=datetime.now(UTC),
        )
        self.lost_found[item.id] = item
        return item

    def lost_found_for(self, property_id: PropertyId) -> list[LostFoundItem]:
        return sorted(
            (i for i in self.lost_found.values() if i.property_id == property_id),
            key=lambda i: i.created_at,
            reverse=True,
        )

    def create_maintenance_order(
        self, *, property_id: PropertyId, location_id: LocationId, title: str
    ) -> MaintenanceOrder:
        loc = self.locations.get(location_id)
        if loc is None or loc.property_id != property_id:
            raise ValueError("location not in property")
        self._mo_seq += 1
        order = MaintenanceOrder(
            id=MaintenanceOrderId(f"mo-{property_id}-{self._mo_seq}"),
            property_id=property_id,
            location_id=location_id,
            title=title,
            status=MaintenanceOrderStatus.OPEN,
            photo_url=None,
            created_at=datetime.now(UTC),
        )
        self.maintenance_orders[order.id] = order
        return order

    def start_maintenance(
        self, order_id: MaintenanceOrderId, property_id: PropertyId, photo_url: str | None
    ) -> MaintenanceOrder:
        order = self.maintenance_orders.get(order_id)
        if order is None or order.property_id != property_id:
            raise KeyError(order_id)
        if not photo_url:
            raise ValueError("photo required to start maintenance order")
        order.photo_url = photo_url
        order.status = MaintenanceOrderStatus.IN_PROGRESS
        order.started_at = datetime.now(UTC)
        return order

    def complete_maintenance(
        self, order_id: MaintenanceOrderId, property_id: PropertyId
    ) -> MaintenanceOrder:
        order = self.maintenance_orders.get(order_id)
        if order is None or order.property_id != property_id:
            raise KeyError(order_id)
        if order.status != MaintenanceOrderStatus.IN_PROGRESS:
            raise ValueError("maintenance order must be in progress")
        order.status = MaintenanceOrderStatus.COMPLETE
        return order

    def meter_readings_for(self, property_id: PropertyId) -> list[MeterReading]:
        return sorted(
            (m for m in self.meter_readings.values() if m.property_id == property_id),
            key=lambda m: m.recorded_at,
            reverse=True,
        )

    def add_meter_reading(
        self,
        *,
        property_id: PropertyId,
        meter_name: str,
        reading: float,
        unit: str,
        recorded_by: UserId,
        location_id: LocationId | None = None,
    ) -> MeterReading:
        if location_id is not None:
            loc = self.locations.get(location_id)
            if loc is None or loc.property_id != property_id:
                raise ValueError("location not in property")
        self._meter_seq += 1
        row = MeterReading(
            id=f"meter-{property_id}-{self._meter_seq}",
            property_id=property_id,
            meter_name=meter_name.strip(),
            location_id=location_id,
            reading=reading,
            unit=unit.strip() or "unit",
            recorded_at=datetime.now(UTC),
            recorded_by=recorded_by,
        )
        self.meter_readings[row.id] = row
        return row

    def service_orders_for(self, property_id: PropertyId, *, kind: str | None = None) -> list[ServiceOrder]:
        rows = [o for o in self.service_orders.values() if o.property_id == property_id]
        if kind:
            rows = [o for o in rows if o.kind == kind]
        return sorted(rows, key=lambda o: o.created_at, reverse=True)

    def create_service_order(
        self,
        *,
        property_id: PropertyId,
        kind: str,
        title: str,
        guest_name: str = "",
        notes: str = "",
        location_id: LocationId | None = None,
    ) -> ServiceOrder:
        if location_id is not None:
            loc = self.locations.get(location_id)
            if loc is None or loc.property_id != property_id:
                raise ValueError("location not in property")
        self._svc_seq += 1
        order = ServiceOrder(
            id=f"svc-{property_id}-{self._svc_seq}",
            property_id=property_id,
            kind=kind,
            title=title.strip(),
            guest_name=guest_name.strip(),
            location_id=location_id,
            notes=notes.strip(),
            status="OPEN",
            created_at=datetime.now(UTC),
        )
        self.service_orders[order.id] = order
        return order

    def complete_service_order(self, order_id: str, property_id: PropertyId) -> ServiceOrder:
        order = self.service_orders.get(order_id)
        if order is None or order.property_id != property_id:
            raise KeyError(order_id)
        order.status = "COMPLETE"
        return order

    _DEFAULT_CHECKLIST = (
        "Beds made",
        "Bathroom clean",
        "Floor vacuumed",
        "Amenities stocked",
        "Trash emptied",
        "Lights/AC checked",
        "Safe empty",
        "Mini-bar reset",
        "Windows/curtains",
        "Door lock test",
    )

    def checklist_for(self, order_id: str, property_id: PropertyId) -> list[ChecklistItem]:
        oid = CleaningOrderId(order_id)
        order = self.cleaning_orders.get(oid)
        if order is None or order.property_id != property_id:
            raise KeyError(order_id)
        if oid not in self.checklists:
            self.checklists[oid] = [
                ChecklistItem(id=f"{order_id}-i{i}", order_id=oid, label=label, passed=None)
                for i, label in enumerate(self._DEFAULT_CHECKLIST, start=1)
            ]
        return list(self.checklists[oid])

    def set_checklist_item(
        self,
        order_id: str,
        property_id: PropertyId,
        *,
        item_id: str,
        passed: bool,
        inspector_id: UserId,
    ) -> list[ChecklistItem]:
        items = self.checklist_for(order_id, property_id)
        found = False
        for item in items:
            if item.id == item_id:
                item.passed = passed
                found = True
                break
        if not found:
            raise KeyError(item_id)
        _ = inspector_id
        self.checklists[CleaningOrderId(order_id)] = items
        return items

    def patterns_for(self, property_id: PropertyId) -> list[MatrixPattern]:
        return list(self.matrix_patterns.get(property_id, []))

    def set_patterns(self, property_id: PropertyId, patterns: list[MatrixPattern]) -> list[MatrixPattern]:
        for p in patterns:
            if FloorId(p.floor_id) not in self.floors:
                raise ValueError(f"unknown floor: {p.floor_id}")
            if self.get_user(p.attendant_id) is None:
                raise ValueError(f"unknown attendant: {p.attendant_id}")
        self.matrix_patterns[property_id] = list(patterns)
        return self.patterns_for(property_id)

    def run_matrix(self, property_id: PropertyId, *, work_date: date | None = None) -> list[Tasksheet]:
        work_date = work_date or date.today()
        rooms = [
            (str(loc.id), str(loc.floor_id))
            for loc in self.locations_for(property_id)
            if loc.kind == LocationKind.ROOM
        ]
        attendants = [
            u
            for u in self.users_by_email.values()
            if u.role == Role.ATTENDANT and property_id in u.property_ids
        ]
        if not attendants:
            raise ValueError("no attendants for property")
        attendant_ids = [str(u.id) for u in attendants]
        assignments = assign_rooms(
            rooms=rooms,
            patterns=self.patterns_for(property_id),
            attendant_ids=attendant_ids,
        )
        daily = next(
            (s for s in self.services_for(property_id) if s.preset and "daily" in s.name.lower()),
            None,
        )
        if daily is None:
            daily = self.services_for(property_id)[0]

        # Clear prior sheets for this day
        for key in list(self.tasksheets.keys()):
            if key[0] == property_id and key[1] == work_date:
                del self.tasksheets[key]

        by_attendant: dict[str, list[Assignment]] = {}
        for a in assignments:
            by_attendant.setdefault(a.attendant_id, []).append(a)

        sheets: list[Tasksheet] = []
        for attendant in attendants:
            rows = by_attendant.get(str(attendant.id), [])
            location_ids: list[LocationId] = []
            order_ids: list[CleaningOrderId] = []
            for row in rows:
                order = self.create_cleaning_order(
                    property_id=property_id,
                    location_ids=[LocationId(row.location_id)],
                    service_ids=[daily.id],
                    assigned_to=UserId(attendant.id),
                    additional_info=f"matrix {work_date.isoformat()}",
                )
                location_ids.append(LocationId(row.location_id))
                order_ids.append(order.id)
            sheet = Tasksheet(
                property_id=property_id,
                work_date=work_date,
                attendant_id=UserId(attendant.id),
                attendant_name=attendant.display_name,
                location_ids=location_ids,
                order_ids=order_ids,
            )
            self.tasksheets[(property_id, work_date, UserId(attendant.id))] = sheet
            sheets.append(sheet)
        return sheets

    def tasksheets_for(self, property_id: PropertyId, *, work_date: date | None = None) -> list[Tasksheet]:
        work_date = work_date or date.today()
        return [
            sheet
            for (pid, d, _), sheet in self.tasksheets.items()
            if pid == property_id and d == work_date
        ]

    def dashboard_widgets(self, property_id: PropertyId) -> dict:
        open_cos = len(self.cleaning_orders_for(property_id, tab="open"))
        dnd = len(self.dnd_mur_rows(property_id, filter_mode="dnd_exceeded"))
        pending_jobs = len([j for j in self.jobs_for(property_id) if j.status.value == "PENDING"])
        sheets = self.tasksheets_for(property_id)
        assigned_rooms = sum(len(s.location_ids) for s in sheets)
        open_mo = len(
            [m for m in self.maintenance_for(property_id) if m.status.value != "COMPLETE"]
        )
        open_svc = len([s for s in self.service_orders_for(property_id) if s.status == "OPEN"])
        open_incidents = len(
            [i for i in self.incidents_for(property_id) if i.status.value != "CLOSED"]
        )
        return {
            "open_cleaning_orders": open_cos,
            "dnd_exceeded_rooms": dnd,
            "pending_jobs": pending_jobs,
            "tasksheet_count": len(sheets),
            "assigned_rooms_today": assigned_rooms,
            "open_maintenance_orders": open_mo,
            "open_service_orders": open_svc,
            "open_incidents": open_incidents,
        }

    def maintenance_for(self, property_id: PropertyId) -> list[MaintenanceOrder]:
        return sorted(
            (o for o in self.maintenance_orders.values() if o.property_id == property_id),
            key=lambda o: o.created_at,
            reverse=True,
        )

    def assets_for(self, property_id: PropertyId) -> list[Asset]:
        return [a for a in self.assets.values() if a.property_id == property_id]

    def inventory_for(self, property_id: PropertyId) -> list[InventoryItem]:
        return [i for i in self.inventory.values() if i.property_id == property_id]

    def loan_inventory(self, item_id: InventoryItemId, property_id: PropertyId, qty: int) -> InventoryItem:
        item = self.inventory.get(item_id)
        if item is None or item.property_id != property_id:
            raise KeyError(item_id)
        available = item.quantity - item.on_loan
        if qty < 1 or qty > available:
            raise ValueError("insufficient quantity")
        item.on_loan += qty
        return item

    def return_inventory(self, item_id: InventoryItemId, property_id: PropertyId, qty: int) -> InventoryItem:
        item = self.inventory.get(item_id)
        if item is None or item.property_id != property_id:
            raise KeyError(item_id)
        if qty < 1 or qty > item.on_loan:
            raise ValueError("nothing to return")
        item.on_loan -= qty
        return item

    def pm_orders_for(self, property_id: PropertyId, *, due_only: bool = False) -> list[PmOrder]:
        today = date.today()
        rows = [p for p in self.pm_orders.values() if p.property_id == property_id]
        if due_only:
            rows = [p for p in rows if is_due(p.next_due, today=today)]
        return sorted(rows, key=lambda p: p.next_due)

    def create_pm(
        self,
        *,
        property_id: PropertyId,
        asset_id: AssetId,
        title: str,
        interval_days: int,
        last_done: date | None = None,
    ) -> PmOrder:
        asset = self.assets.get(asset_id)
        if asset is None or asset.property_id != property_id:
            raise ValueError("asset not in property")
        today = date.today()
        self._pm_seq += 1
        pm = PmOrder(
            id=PmOrderId(f"pm-{property_id}-{self._pm_seq}"),
            property_id=property_id,
            asset_id=asset_id,
            title=title,
            interval_days=interval_days,
            last_done=last_done,
            next_due=next_due(last_done, interval_days=interval_days, today=today),
        )
        self.pm_orders[pm.id] = pm
        return pm

    def complete_pm(self, pm_id: str, property_id: PropertyId, *, done_on: date | None = None) -> PmOrder:
        pm = self.pm_orders.get(PmOrderId(pm_id))
        if pm is None or pm.property_id != property_id:
            raise KeyError(pm_id)
        done = done_on or date.today()
        pm.last_done = done
        pm.next_due = next_due(done, interval_days=pm.interval_days, today=done)
        return pm

    def pm_calendar(self, property_id: PropertyId, *, year: int, month: int) -> dict:
        from calendar import monthrange

        if month < 1 or month > 12:
            raise ValueError("month out of range")
        days_in_month = monthrange(year, month)[1]
        by_day: dict[str, list[dict[str, str]]] = {f"{year:04d}-{month:02d}-{d:02d}": [] for d in range(1, days_in_month + 1)}
        for pm in self.pm_orders_for(property_id):
            if pm.next_due.year != year or pm.next_due.month != month:
                continue
            key = pm.next_due.isoformat()
            asset = self.assets.get(pm.asset_id)
            by_day.setdefault(key, []).append(
                {
                    "id": str(pm.id),
                    "title": pm.title,
                    "asset_name": asset.name if asset else str(pm.asset_id),
                }
            )
        return {"year": year, "month": month, "days": by_day}

    def close_incident(self, incident_id: str, property_id: PropertyId) -> IncidentCase:
        return self.set_incident_status(incident_id, property_id, IncidentStatus.CLOSED)

    def set_incident_status(
        self, incident_id: str, property_id: PropertyId, next_status: IncidentStatus
    ) -> IncidentCase:
        case = self.incidents.get(IncidentId(incident_id))
        if case is None or case.property_id != property_id:
            raise KeyError(incident_id)
        if case.status == IncidentStatus.CLOSED and next_status != IncidentStatus.CLOSED:
            raise ValueError("incident already closed")
        case.status = next_status
        return case

    def cleaning_dashboard(self, property_id: PropertyId, *, work_date: date | None = None) -> dict:
        work_date = work_date or date.today()
        counts: dict[str, int] = {s.value: 0 for s in CleaningOrderStatus}
        for order in self.cleaning_orders.values():
            if order.property_id != property_id:
                continue
            if order.created_at.date() != work_date:
                continue
            counts[order.status.value] = counts.get(order.status.value, 0) + 1
        open_total = sum(
            counts.get(s.value, 0)
            for s in (CleaningOrderStatus.OPEN, CleaningOrderStatus.IN_PROGRESS, CleaningOrderStatus.PAUSED)
        )
        return {
            "work_date": work_date.isoformat(),
            "by_status": counts,
            "open_total": open_total,
            "completed": counts.get(CleaningOrderStatus.COMPLETE.value, 0),
            "dnd_active": len(self.dnd_mur_rows(property_id, filter_mode="dnd_exceeded")),
        }

    def create_concierge(
        self,
        *,
        property_id: PropertyId,
        kind: ConciergeKind,
        guest_name: str,
        description: str,
        location_id: LocationId | None,
    ) -> ConciergeOrder:
        if location_id is not None:
            loc = self.locations.get(location_id)
            if loc is None or loc.property_id != property_id:
                raise ValueError("location not in property")
        self._cg_seq += 1
        order = ConciergeOrder(
            id=ConciergeOrderId(f"cg-{property_id}-{self._cg_seq}"),
            property_id=property_id,
            kind=kind,
            guest_name=guest_name,
            description=description,
            status=ConciergeStatus.OPEN,
            location_id=location_id,
            created_at=datetime.now(UTC),
            order_number=f"CG-{date.today().strftime('%Y%m%d')}-{self._cg_seq:04d}",
        )
        self.concierge_orders[order.id] = order
        return order

    def concierge_for(self, property_id: PropertyId) -> list[ConciergeOrder]:
        return sorted(
            (o for o in self.concierge_orders.values() if o.property_id == property_id),
            key=lambda o: o.created_at,
            reverse=True,
        )

    def add_duty_log(self, *, property_id: PropertyId, author_id: UserId, body: str) -> DutyLogEntry:
        self._duty_seq += 1
        entry = DutyLogEntry(
            id=DutyLogId(f"duty-{property_id}-{self._duty_seq}"),
            property_id=property_id,
            author_id=author_id,
            body=body,
            created_at=datetime.now(UTC),
        )
        self.duty_logs[entry.id] = entry
        return entry

    def duty_logs_for(self, property_id: PropertyId) -> list[DutyLogEntry]:
        return sorted(
            (e for e in self.duty_logs.values() if e.property_id == property_id),
            key=lambda e: e.created_at,
            reverse=True,
        )

    def create_incident(self, *, property_id: PropertyId, title: str, notes: str = "") -> IncidentCase:
        self._inc_seq += 1
        case = IncidentCase(
            id=IncidentId(f"inc-{property_id}-{self._inc_seq}"),
            property_id=property_id,
            title=title,
            status=IncidentStatus.OPEN,
            created_at=datetime.now(UTC),
            notes=notes,
        )
        self.incidents[case.id] = case
        return case

    def incidents_for(self, property_id: PropertyId) -> list[IncidentCase]:
        return sorted(
            (c for c in self.incidents.values() if c.property_id == property_id),
            key=lambda c: c.created_at,
            reverse=True,
        )

    def map_overlay(self, property_id: PropertyId, floor_id: FloorId) -> dict:
        floor = self.floors.get(floor_id)
        if floor is None or floor.property_id != property_id:
            raise KeyError(floor_id)
        rooms = [
            loc
            for loc in self.locations.values()
            if loc.property_id == property_id and loc.floor_id == floor_id and loc.kind == LocationKind.ROOM
        ]
        room_ids = {loc.id for loc in rooms}
        open_co = 0
        for order in self.cleaning_orders.values():
            if order.property_id != property_id:
                continue
            if order.status not in {
                CleaningOrderStatus.OPEN,
                CleaningOrderStatus.IN_PROGRESS,
                CleaningOrderStatus.PAUSED,
            }:
                continue
            if any(lid in room_ids for lid in order.location_ids):
                open_co += 1
        open_jobs = sum(
            1
            for j in self.job_orders.values()
            if j.property_id == property_id
            and j.location_id in room_ids
            and j.status != JobOrderStatus.COMPLETE
        )
        open_mo = sum(
            1
            for m in self.maintenance_orders.values()
            if m.property_id == property_id
            and m.location_id in room_ids
            and m.status != MaintenanceOrderStatus.COMPLETE
        )
        # Simple SVG grid positions for rooms on the floor
        cells = []
        for idx, loc in enumerate(sorted(rooms, key=lambda r: r.name)):
            col = idx % 10
            row = idx // 10
            cells.append(
                {
                    "location_id": loc.id,
                    "name": loc.name,
                    "x": 20 + col * 36,
                    "y": 20 + row * 28,
                    "room_status_code": loc.room_status_code.value if loc.room_status_code else None,
                }
            )
        return {
            "floor_id": floor.id,
            "floor_name": floor.name,
            "building_name": self.buildings[floor.building_id].name,
            "counts": {
                "rooms": len(rooms),
                "open_cleaning_orders": open_co,
                "open_jobs": open_jobs,
                "open_maintenance_orders": open_mo,
            },
            "cells": cells,
        }

    def save_report(
        self,
        *,
        property_id: PropertyId,
        user_id: UserId,
        name: str,
        report_id: str,
        building_id: str | None,
    ) -> SavedReport:
        self._saved_report_seq += 1
        saved = SavedReport(
            id=f"sr-{property_id}-{self._saved_report_seq}",
            property_id=property_id,
            user_id=user_id,
            name=name,
            report_id=report_id,
            building_id=building_id,
            created_at=datetime.now(UTC),
        )
        self.saved_reports[saved.id] = saved
        return saved

    def saved_reports_for(self, property_id: PropertyId, user_id: UserId) -> list[SavedReport]:
        return sorted(
            (
                s
                for s in self.saved_reports.values()
                if s.property_id == property_id and s.user_id == user_id
            ),
            key=lambda s: s.created_at,
            reverse=True,
        )

    def archives_for(self, property_id: PropertyId, *, work_date: date | None = None) -> list[dict]:
        work_date = work_date or date.today()
        items: list[dict] = []
        for order in self.cleaning_orders.values():
            if order.property_id != property_id:
                continue
            if order.status not in {CleaningOrderStatus.COMPLETE, CleaningOrderStatus.CANCELLED}:
                continue
            if order.created_at.date() != work_date:
                continue
            items.append(
                {
                    "kind": "cleaning_order",
                    "id": order.id,
                    "label": order.order_number,
                    "status": order.status.value,
                    "created_at": order.created_at.isoformat(),
                }
            )
        for job in self.job_orders.values():
            if job.property_id != property_id or job.status != JobOrderStatus.COMPLETE:
                continue
            if job.created_at.date() != work_date:
                continue
            items.append(
                {
                    "kind": "job_order",
                    "id": job.id,
                    "label": job.order_number,
                    "status": job.status.value,
                    "created_at": job.created_at.isoformat(),
                }
            )
        return sorted(items, key=lambda i: i["created_at"], reverse=True)

    def add_chat(
        self, *, property_id: PropertyId, user_id: UserId, display_name: str, body: str
    ) -> ChatMessage:
        self._chat_seq += 1
        msg = ChatMessage(
            id=f"chat-{self._chat_seq}",
            property_id=property_id,
            user_id=user_id,
            display_name=display_name,
            body=body,
            created_at=datetime.now(UTC),
        )
        self.chat_messages.append(msg)
        return msg

    def chat_for(self, property_id: PropertyId, *, limit: int = 100) -> list[ChatMessage]:
        rows = [m for m in self.chat_messages if m.property_id == property_id]
        return rows[-limit:]


store = Store()
