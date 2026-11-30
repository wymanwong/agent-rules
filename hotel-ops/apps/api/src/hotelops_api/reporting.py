from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from fastapi.responses import Response
from pydantic import BaseModel, Field

from hotelops_api.domain import PropertyId, Role, UserId
from hotelops_api.persist import save_store
from hotelops_api.reports import REPORT_CATALOG, build_report, to_csv, to_pdf
from hotelops_api.security import JWT_SECRET, decode_token, require_property_id, require_user
from hotelops_api.store import User, store

router = APIRouter(tags=["reporting"])

METABASE_SITE = os.environ.get("HOTELOPS_METABASE_SITE", "https://metabase.example.local")


class SavedReportCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    report_id: str
    building_id: str | None = None


class SavedReportOut(BaseModel):
    id: str
    name: str
    report_id: str
    building_id: str | None
    created_at: str


class ChatOut(BaseModel):
    id: str
    user_id: str
    display_name: str
    body: str
    created_at: str


class ChatPost(BaseModel):
    body: str = Field(min_length=1, max_length=500)


class ConnectionManager:
    def __init__(self) -> None:
        self.rooms: dict[str, set[WebSocket]] = {}

    async def connect(self, property_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self.rooms.setdefault(property_id, set()).add(websocket)

    def disconnect(self, property_id: str, websocket: WebSocket) -> None:
        peers = self.rooms.get(property_id)
        if not peers:
            return
        peers.discard(websocket)
        if not peers:
            del self.rooms[property_id]

    async def broadcast(self, property_id: str, payload: dict) -> None:
        dead: list[WebSocket] = []
        for ws in self.rooms.get(property_id, set()):
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(property_id, ws)


manager = ConnectionManager()


@router.get("/api/reports")
def list_reports(_user: User = Depends(require_user)) -> list[dict[str, str]]:
    return REPORT_CATALOG


@router.get("/api/reports/saved")
def list_saved(
    user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[SavedReportOut]:
    return [
        SavedReportOut(
            id=s.id,
            name=s.name,
            report_id=s.report_id,
            building_id=s.building_id,
            created_at=s.created_at.isoformat(),
        )
        for s in store.saved_reports_for(property_id, UserId(user.id))
    ]


@router.post("/api/reports/saved", status_code=status.HTTP_201_CREATED)
def create_saved(
    body: SavedReportCreate,
    user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> SavedReportOut:
    if body.report_id not in {r["id"] for r in REPORT_CATALOG}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="unknown report")
    saved = store.save_report(
        property_id=property_id,
        user_id=UserId(user.id),
        name=body.name,
        report_id=body.report_id,
        building_id=body.building_id,
    )
    return SavedReportOut(
        id=saved.id,
        name=saved.name,
        report_id=saved.report_id,
        building_id=saved.building_id,
        created_at=saved.created_at.isoformat(),
    )


@router.get("/api/reports/{report_id}")
def get_report(
    report_id: str,
    building_id: str | None = Query(default=None),
    work_date: str | None = Query(default=None),
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> dict:
    parsed = date.fromisoformat(work_date) if work_date else None
    try:
        return build_report(
            store,
            report_id=report_id,
            property_id=property_id,
            building_id=building_id,
            work_date=parsed,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/api/reports/{report_id}/export")
def export_report(
    report_id: str,
    fmt: str = Query(default="csv", pattern="^(csv|pdf)$"),
    building_id: str | None = Query(default=None),
    work_date: str | None = Query(default=None),
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> Response:
    parsed = date.fromisoformat(work_date) if work_date else None
    try:
        payload = build_report(
            store,
            report_id=report_id,
            property_id=property_id,
            building_id=building_id,
            work_date=parsed,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    title = next((r["name"] for r in REPORT_CATALOG if r["id"] == report_id), report_id)
    if fmt == "csv":
        return Response(
            content=to_csv(payload),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{report_id}.csv"'},
        )
    return Response(
        content=to_pdf(payload, title),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{report_id}.pdf"'},
    )


@router.get("/api/metabase/embed")
def metabase_embed(
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> dict[str, str]:
    """Stub signed Metabase URL — real Metabase site optional via HOTELOPS_METABASE_SITE."""
    exp = int(time.time()) + 3600
    payload = f"{property_id}:{exp}"
    sig = hmac.new(JWT_SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()[:24]
    url = f"{METABASE_SITE}/embed/dashboard/hotelops?property={property_id}&exp={exp}&sig={sig}"
    return {"embed_url": url, "property_id": property_id}


@router.get("/api/archives")
def archives(
    work_date: str | None = Query(default=None),
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[dict]:
    parsed = date.fromisoformat(work_date) if work_date else None
    return store.archives_for(property_id, work_date=parsed)


@router.get("/api/messenger/history")
def messenger_history(
    _user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> list[ChatOut]:
    return [
        ChatOut(
            id=m.id,
            user_id=m.user_id,
            display_name=m.display_name,
            body=m.body,
            created_at=m.created_at.isoformat(),
        )
        for m in store.chat_for(property_id)
    ]


@router.post("/api/messenger/messages", status_code=status.HTTP_201_CREATED)
async def post_message(
    body: ChatPost,
    user: User = Depends(require_user),
    property_id: PropertyId = Depends(require_property_id),
) -> ChatOut:
    msg = store.add_chat(
        property_id=property_id,
        user_id=UserId(user.id),
        display_name=user.display_name,
        body=body.body,
    )
    payload = {
        "id": msg.id,
        "user_id": msg.user_id,
        "display_name": msg.display_name,
        "body": msg.body,
        "created_at": msg.created_at.isoformat(),
    }
    await manager.broadcast(str(property_id), payload)
    return ChatOut(**payload)


@router.websocket("/ws/messenger")
async def messenger_ws(websocket: WebSocket, token: str = Query(...), property_id: str = Query(...)):
    try:
        payload = decode_token(token)
        if payload.get("typ") != "access":
            await websocket.close(code=4401)
            return
        user = store.get_user(payload["sub"])
        if user is None or PropertyId(property_id) not in user.property_ids:
            await websocket.close(code=4403)
            return
    except Exception:
        await websocket.close(code=4401)
        return

    await manager.connect(property_id, websocket)
    try:
        for msg in store.chat_for(PropertyId(property_id)):
            await websocket.send_json(
                {
                    "id": msg.id,
                    "user_id": msg.user_id,
                    "display_name": msg.display_name,
                    "body": msg.body,
                    "created_at": msg.created_at.isoformat(),
                }
            )
        while True:
            raw = await websocket.receive_text()
            data = json.loads(raw)
            body = str(data.get("body", "")).strip()
            if not body:
                continue
            msg = store.add_chat(
                property_id=PropertyId(property_id),
                user_id=UserId(user.id),
                display_name=user.display_name,
                body=body[:500],
            )
            save_store(store)
            out = {
                "id": msg.id,
                "user_id": msg.user_id,
                "display_name": msg.display_name,
                "body": msg.body,
                "created_at": msg.created_at.isoformat(),
            }
            await manager.broadcast(property_id, out)
    except WebSocketDisconnect:
        manager.disconnect(property_id, websocket)
    except Exception:
        manager.disconnect(property_id, websocket)
