from datetime import date, timedelta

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


def test_pm_next_due_unit() -> None:
    from hotelops_api.pm_schedule import is_due, next_due

    today = date(2026, 11, 30)
    assert next_due(today - timedelta(days=40), interval_days=30, today=today) == today - timedelta(days=10)
    assert is_due(today - timedelta(days=1), today=today) is True
    assert is_due(today + timedelta(days=5), today=today) is False


def test_pm_calendar_due_and_mo_photo(client: TestClient) -> None:
    token = _auth(client)
    pm = client.get("/api/fm/pm?due_only=true", headers=_headers(token))
    assert pm.status_code == 200
    assert len(pm.json()) >= 1
    assert all(row["due"] for row in pm.json())

    locations = client.get("/api/locations", headers=_headers(token)).json()
    mo = client.post(
        "/api/maintenance/orders",
        headers=_headers(token),
        json={"location_id": locations[0]["id"], "title": "Leak"},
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
        json={"photo_url": "https://example.com/p.jpg"},
    )
    assert ok.status_code == 200
    listed = client.get("/api/maintenance/orders", headers=_headers(token)).json()
    assert any(row["id"] == mo["id"] and row["status"] == "IN_PROGRESS" for row in listed)


def test_concierge_baggage_and_duty(client: TestClient) -> None:
    token = _auth(client)
    baggage = client.post(
        "/api/concierge/orders",
        headers=_headers(token),
        json={
            "kind": "baggage",
            "guest_name": "Lee",
            "description": "2 suitcases",
        },
    )
    assert baggage.status_code == 201
    assert baggage.json()["kind"] == "baggage"
    listed = client.get("/api/concierge/orders", headers=_headers(token)).json()
    assert len(listed) >= 1

    duty = client.post(
        "/api/duty/log",
        headers=_headers(token),
        json={"body": "Night shift handoff"},
    )
    assert duty.status_code == 201
    incident = client.post(
        "/api/duty/incidents",
        headers=_headers(token),
        json={"title": "Slip near lobby", "notes": "wet floor"},
    )
    assert incident.status_code == 201


def test_map_overlay_perf_under_100ms(client: TestClient) -> None:
    import time

    token = _auth(client)
    tree = client.get("/api/locations/tree", headers=_headers(token)).json()
    floor_id = tree["buildings"][0]["floors"][0]["id"]
    headers = _headers(token)
    client.get(f"/api/map/overlay?floor_id={floor_id}", headers=headers)
    started = time.perf_counter()
    response = client.get(f"/api/map/overlay?floor_id={floor_id}", headers=headers)
    elapsed_ms = (time.perf_counter() - started) * 1000
    assert response.status_code == 200
    body = response.json()
    assert body["counts"]["rooms"] == 10
    assert "open_cleaning_orders" in body["counts"]
    assert len(body["cells"]) == 10
    assert elapsed_ms < 100, f"map overlay took {elapsed_ms:.1f} ms"


def test_inventory_loan(client: TestClient) -> None:
    token = _auth(client)
    items = client.get("/api/fm/inventory", headers=_headers(token)).json()
    assert len(items) >= 1
    item = items[0]
    loaned = client.post(
        f"/api/fm/inventory/{item['id']}/loan",
        headers=_headers(token),
        json={"quantity": 1},
    )
    assert loaned.status_code == 200
    assert loaned.json()["on_loan"] == item["on_loan"] + 1
