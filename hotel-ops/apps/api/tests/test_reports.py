import time

from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str = "supervisor@example.com") -> str:
    response = client.post(
        "/api/security/authenticate",
        json={"email": email, "password": "password"},
    )
    assert response.status_code == 201
    return response.json()["token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_report_builders_unit() -> None:
    from hotelops_api.domain import PropertyId
    from hotelops_api.reports import REPORT_CATALOG, build_report
    from hotelops_api.security import hash_password
    from hotelops_api.store import Store

    s = Store()
    s.seed(password_hash=hash_password("password"))
    pid = PropertyId("prop-harbour")
    for report in REPORT_CATALOG:
        payload = build_report(s, report_id=report["id"], property_id=pid)
        assert payload["columns"]
        assert "rows" in payload
    room = build_report(s, report_id="room_status", property_id=pid)
    assert len(room["rows"]) == 220


def test_room_status_pdf_under_3s(client: TestClient) -> None:
    token = _auth(client)
    tree = client.get("/api/locations/tree", headers=_headers(token)).json()
    building_id = tree["buildings"][0]["id"]
    started = time.perf_counter()
    response = client.get(
        f"/api/reports/room_status/export?fmt=pdf&building_id={building_id}",
        headers=_headers(token),
    )
    elapsed_ms = (time.perf_counter() - started) * 1000
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/pdf")
    assert response.content[:4] == b"%PDF"
    assert elapsed_ms < 3000, f"pdf export took {elapsed_ms:.1f} ms"


def test_csv_export_and_saved_reports(client: TestClient) -> None:
    token = _auth(client)
    csv_resp = client.get(
        "/api/reports/daily_cleaning_stats/export?fmt=csv",
        headers=_headers(token),
    )
    assert csv_resp.status_code == 200
    assert "status,count" in csv_resp.text

    saved = client.post(
        "/api/reports/saved",
        headers=_headers(token),
        json={"name": "My Room Status", "report_id": "room_status"},
    )
    assert saved.status_code == 201
    listed = client.get("/api/reports/saved", headers=_headers(token)).json()
    assert any(item["name"] == "My Room Status" for item in listed)


def test_metabase_and_archives(client: TestClient) -> None:
    token = _auth(client)
    embed = client.get("/api/metabase/embed", headers=_headers(token))
    assert embed.status_code == 200
    assert "embed_url" in embed.json()
    assert "sig=" in embed.json()["embed_url"]

    archives = client.get("/api/archives", headers=_headers(token))
    assert archives.status_code == 200
    assert isinstance(archives.json(), list)


def test_messenger_roundtrip_under_1s(client: TestClient) -> None:
    token = _auth(client)
    started = time.perf_counter()
    created = client.post(
        "/api/messenger/messages",
        headers=_headers(token),
        json={"body": "hello floor"},
    )
    history = client.get("/api/messenger/history", headers=_headers(token))
    elapsed_ms = (time.perf_counter() - started) * 1000
    assert created.status_code == 201
    assert any(m["body"] == "hello floor" for m in history.json())
    assert elapsed_ms < 1000, f"messenger round-trip took {elapsed_ms:.1f} ms"

    with client.websocket_connect(
        f"/ws/messenger?token={token}&property_id=prop-harbour"
    ) as ws:
        # history replay includes prior message
        first = ws.receive_json()
        assert first["body"]
        ws.send_text('{"body":"ws ping"}')
        got = ws.receive_json()
        assert got["body"] == "ws ping"
