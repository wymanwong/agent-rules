"""In-memory seed store. Replace with Postgres in a later PR."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, timedelta

from hotelops_api.co_machine import transition as co_transition
from hotelops_api.dnd import duration_minutes, is_exceeded
from hotelops_api.matrix import Assignment, MatrixPattern, assign_rooms
from hotelops_api.domain import (
    ROOM_STATUS_NAMES,
    BuildingId,
    CleaningOrderId,
    CleaningOrderStatus,
    CleaningServiceId,
    FloorId,
    JobOrderId,
    JobOrderStatus,
    LocationId,
    LocationKind,
    LostFoundId,
    LostFoundStatus,
    MaintenanceOrderId,
    MaintenanceOrderStatus,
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


@dataclass
class PushMessage:
    id: str
    property_id: PropertyId
    kind: str
    title: str
    body: str
    created_at: datetime
    recipient_user_ids: list[UserId]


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
        self.devices: dict[str, DeviceRegistration] = {}
        self.push_messages: list[PushMessage] = []
        self.sync_receipts: set[str] = set()
        self.matrix_patterns: dict[PropertyId, list[MatrixPattern]] = {}
        self.tasksheets: dict[tuple[PropertyId, date, UserId], Tasksheet] = {}
        self._co_seq = 0
        self._job_seq = 0
        self._lf_seq = 0
        self._mo_seq = 0
        self._push_seq = 0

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
        self.devices.clear()
        self.push_messages.clear()
        self.sync_receipts.clear()
        self.matrix_patterns.clear()
        self.tasksheets.clear()
        self._co_seq = 0
        self._job_seq = 0
        self._lf_seq = 0
        self._mo_seq = 0
        self._push_seq = 0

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
        recipients = [uid for uid in recipient_user_ids if uid]
        if not recipients:
            # Broadcast to all devices on property when no assignee.
            recipients = list({d.user_id for d in self.devices.values() if d.property_id == property_id})
        self._push_seq += 1
        msg = PushMessage(
            id=f"push-{self._push_seq}",
            property_id=property_id,
            kind=kind,
            title=title,
            body=body,
            created_at=datetime.now(UTC),
            recipient_user_ids=recipients,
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
        return {
            "open_cleaning_orders": open_cos,
            "dnd_exceeded_rooms": dnd,
            "pending_jobs": pending_jobs,
            "tasksheet_count": len(sheets),
            "assigned_rooms_today": assigned_rooms,
        }


store = Store()
