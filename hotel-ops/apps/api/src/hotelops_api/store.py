"""In-memory seed store for PR-02. Replace with Postgres in a later PR."""

from __future__ import annotations

from dataclasses import dataclass

from hotelops_api.domain import PropertyId, Role, UserId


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


class Store:
    def __init__(self) -> None:
        self.properties: dict[PropertyId, Property] = {}
        self.users_by_email: dict[str, User] = {}
        self.refresh_tokens: dict[str, UserId] = {}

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


store = Store()
