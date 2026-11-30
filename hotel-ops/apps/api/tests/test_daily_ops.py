from datetime import UTC, datetime, timedelta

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


def test_dnd_duration_unit() -> None:
    from hotelops_api.dnd import duration_minutes, is_exceeded

    now = datetime(2026, 11, 30, 12, 0, tzinfo=UTC)
    activated = now - timedelta(minutes=45)
    assert duration_minutes(activated, now=now) == 45
    assert is_exceeded(activated, threshold_minutes=30, now=now) is True
    assert is_exceeded(activated, threshold_minutes=60, now=now) is False
    assert duration_minutes(None, now=now) is None


def test_dnd_exceeded_filter(client: TestClient) -> None:
    token = _auth(client)
    all_rows = client.get("/api/dnd-mur?filter=all", headers=_headers(token)).json()
    assert any(r["location_name"] == "1050" and r["dnd_exceeded"] for r in all_rows)
    exceeded = client.get(
        "/api/dnd-mur?filter=dnd_exceeded&threshold_minutes=30",
        headers=_headers(token),
    ).json()
    assert len(exceeded) >= 1
    assert all(r["dnd_exceeded"] for r in exceeded)


def test_job_pending_fires_push(client: TestClient) -> None:
    token = _auth(client)
    client.post(
        "/api/push/devices",
        headers=_headers(token),
        json={"device_id": "dev-supervisor-1", "platform": "stub"},
    )
    locations = client.get("/api/locations", headers=_headers(token)).json()
    created = client.post(
        "/api/jobs",
        headers=_headers(token),
        json={
            "location_id": locations[0]["id"],
            "title": "Extra towels",
            "courtesy_call": True,
            "due_in_minutes": 60,
        },
    )
    assert created.status_code == 201
    job = created.json()
    pending = client.post(f"/api/jobs/{job['id']}/pending", headers=_headers(token))
    assert pending.status_code == 200
    assert pending.json()["status"] == "PENDING"
    inbox = client.get("/api/push/inbox", headers=_headers(token)).json()
    assert any(m["kind"] == "job_pending" for m in inbox)


def test_push_fanout_100_under_3s(client: TestClient) -> None:
    import time

    token = _auth(client)
    for i in range(100):
        client.post(
            "/api/push/devices",
            headers=_headers(token),
            json={"device_id": f"dev-{i}", "platform": "fcm"},
        )
    locations = client.get("/api/locations", headers=_headers(token)).json()
    job = client.post(
        "/api/jobs",
        headers=_headers(token),
        json={"location_id": locations[1]["id"], "title": "Fanout job", "assigned_to": None},
    ).json()
    # clear assignee so fanout uses all property devices
    from hotelops_api.domain import JobOrderId
    from hotelops_api.store import store

    store.job_orders[JobOrderId(job["id"])].assigned_to = None
    started = time.perf_counter()
    response = client.post(f"/api/jobs/{job['id']}/pending", headers=_headers(token))
    elapsed_ms = (time.perf_counter() - started) * 1000
    assert response.status_code == 200
    inbox = client.get("/api/push/inbox", headers=_headers(token)).json()
    last = inbox[-1]
    assert len(last["recipient_user_ids"]) >= 1
    assert elapsed_ms < 3000, f"fan-out took {elapsed_ms:.1f} ms"


def test_offline_sync_idempotent(client: TestClient) -> None:
    token = _auth(client, "attendant@example.com")
    services = client.get("/api/cleaning/services", headers=_headers(token)).json()
    locations = client.get("/api/locations", headers=_headers(token)).json()
    order = client.post(
        "/api/cleaning/orders",
        headers=_headers(token),
        json={"location_ids": [locations[5]["id"]], "service_ids": [services[0]["id"]]},
    ).json()
    payload = {
        "items": [
            {"client_id": "cid-1", "order_id": order["id"], "action": "start"},
            {"client_id": "cid-2", "order_id": order["id"], "action": "complete"},
        ]
    }
    first = client.post("/api/cleaning/orders/sync", headers=_headers(token), json=payload)
    assert first.status_code == 200
    assert first.json()["results"][0]["applied"] is True
    assert first.json()["results"][1]["status"] == "COMPLETE"
    second = client.post("/api/cleaning/orders/sync", headers=_headers(token), json=payload)
    assert second.status_code == 200
    assert second.json()["results"][0]["applied"] is False
    assert second.json()["results"][1]["applied"] is False


def test_lost_found_and_mo_photo_required(client: TestClient) -> None:
    token = _auth(client)
    locations = client.get("/api/locations", headers=_headers(token)).json()
    lf = client.post(
        "/api/lost-found",
        headers=_headers(token),
        json={"location_id": locations[0]["id"], "description": "Gold watch"},
    )
    assert lf.status_code == 201
    mo = client.post(
        "/api/maintenance/orders",
        headers=_headers(token),
        json={"location_id": locations[0]["id"], "title": "AC repair"},
    ).json()
    denied = client.post(
        f"/api/maintenance/orders/{mo['id']}/start",
        headers=_headers(token),
        json={},
    )
    assert denied.status_code == 400
    ok = client.post(
        f"/api/maintenance/orders/{mo['id']}/start",
        headers=_headers(token),
        json={"photo_url": "https://example.com/photo.jpg"},
    )
    assert ok.status_code == 200
    assert ok.json()["status"] == "IN_PROGRESS"
