from pydantic import BaseModel, EmailStr, Field

from hotelops_api.domain import Role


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
