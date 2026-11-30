import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from hotelops_api.cleaning import router as cleaning_router
from hotelops_api.daily_ops import router as daily_ops_router
from hotelops_api.domain import PropertyId, Role
from hotelops_api.fm import router as fm_router
from hotelops_api.graphql_api import router as graphql_router
from hotelops_api.locations import router as locations_router
from hotelops_api.persist import load_store, save_store
from hotelops_api.reporting import router as reporting_router
from hotelops_api.services_ops import router as services_router
from hotelops_api.staff import router as staff_router
from hotelops_api.tasksheet import router as tasksheet_router
from hotelops_api.schemas import (
    AuthenticateRequest,
    AuthenticateResponse,
    PropertyOut,
    RefreshRequest,
    SessionOut,
    UserOut,
)
from hotelops_api.security import (
    hash_password,
    issue_access_token,
    issue_refresh_token,
    require_property_id,
    require_roles,
    require_user,
    verify_password,
    decode_token,
)
from hotelops_api.store import User, store


def web_dist_dir() -> Path | None:
    raw = os.environ.get("HOTELOPS_WEB_DIST", "").strip()
    if raw:
        path = Path(raw).expanduser().resolve()
        return path if path.is_dir() else None
    # hotelops_api → src → api → apps → web/dist
    candidate = Path(__file__).resolve().parents[3] / "web" / "dist"
    return candidate if candidate.is_dir() else None


def _user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=user.role,
    )


def _property_out_list(user: User) -> list[PropertyOut]:
    return [
        PropertyOut(id=p.id, name=p.name, timezone=p.timezone, notes=p.notes)
        for p in store.properties_for(user)
    ]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if not load_store(store):
        store.seed(password_hash=hash_password("password"))
        save_store(store)
    try:
        yield
    finally:
        save_store(store)


app = FastAPI(title="HotelOps API", version="0.18.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173", "http://127.0.0.1:8081", "http://localhost:8081"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def persist_writes(request: Request, call_next):
    response = await call_next(request)
    if request.method in {"POST", "PUT", "PATCH", "DELETE"} and response.status_code < 500:
        save_store(store)
    return response


app.include_router(locations_router)
app.include_router(cleaning_router)
app.include_router(daily_ops_router)
app.include_router(tasksheet_router)
app.include_router(fm_router)
app.include_router(reporting_router)
app.include_router(services_router)
app.include_router(staff_router)
app.include_router(graphql_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/security/authenticate", status_code=status.HTTP_201_CREATED)
def authenticate(body: AuthenticateRequest) -> AuthenticateResponse:
    user = store.get_user_by_email(body.email)
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid credentials")

    properties = store.properties_for(user)
    if not properties:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="no properties assigned")

    if body.property_id:
        property_id = PropertyId(body.property_id)
        if property_id not in user.property_ids:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="property not allowed")
    else:
        property_id = properties[0].id

    return AuthenticateResponse(
        token=issue_access_token(user, property_id),
        refresh_token=issue_refresh_token(user),
        property_id=property_id,
        user=_user_out(user),
        properties=_property_out_list(user),
    )


@app.post("/api/security/refresh")
def refresh(body: RefreshRequest) -> AuthenticateResponse:
    payload = decode_token(body.refresh_token)
    if payload.get("typ") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="refresh token required")
    if body.refresh_token not in store.refresh_tokens:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="refresh token revoked")

    user = store.get_user(payload["sub"])
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="user not found")

    property_id = user.property_ids[0]
    del store.refresh_tokens[body.refresh_token]
    return AuthenticateResponse(
        token=issue_access_token(user, property_id),
        refresh_token=issue_refresh_token(user),
        property_id=property_id,
        user=_user_out(user),
        properties=_property_out_list(user),
    )


@app.get("/api/session")
def session(
    user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> SessionOut:
    prop = store.properties.get(property_id)
    if prop is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="property not found")
    return SessionOut(
        user=_user_out(user),
        property_id=property_id,
        property_name=prop.name,
        properties=_property_out_list(user),
    )


@app.post("/api/session/property/{property_id}")
def switch_property(
    property_id: str,
    user: User = Depends(require_user),
) -> AuthenticateResponse:
    pid = PropertyId(property_id)
    if pid not in user.property_ids:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="property not allowed")
    return AuthenticateResponse(
        token=issue_access_token(user, pid),
        refresh_token=issue_refresh_token(user),
        property_id=pid,
        user=_user_out(user),
        properties=_property_out_list(user),
    )


@app.get("/api/supervisor/ping")
def supervisor_ping(_user: User = Depends(require_roles(Role.SUPERVISOR, Role.ADMIN))) -> dict[str, str]:
    return {"ok": "supervisor"}


_WEB_DIST = web_dist_dir()
if _WEB_DIST is not None:
    assets = _WEB_DIST / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=assets), name="web-assets")

    @app.get("/")
    def web_index() -> FileResponse:
        return FileResponse(_WEB_DIST / "index.html")

    @app.get("/{full_path:path}")
    def web_spa(full_path: str) -> FileResponse:
        # API/WS routes are registered above; this is a last-resort SPA fallback.
        target = (_WEB_DIST / full_path).resolve()
        if full_path and target.is_file() and _WEB_DIST in target.parents:
            return FileResponse(target)
        return FileResponse(_WEB_DIST / "index.html")
