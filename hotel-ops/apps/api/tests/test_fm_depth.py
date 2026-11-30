from fastapi.testclient import TestClient


def _auth(client: TestClient) -> str:
    response = client.post(
        "/api/security/authenticate",
        json={"email": "supervisor@example.com", "password": "password"},
    )
    assert response.status_code == 201
    return response.json()["token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_meter_reading_roundtrip(client: TestClient) -> None:
    token = _auth(client)
    listed = client.get("/api/fm/meters", headers=_headers(token))
    assert listed.status_code == 200
    assert len(listed.json()) >= 1

    created = client.post(
        "/api/fm/meters",
        headers=_headers(token),
        json={"meter_name": "Chiller power", "reading": 88.2, "unit": "kWh"},
    )
    assert created.status_code == 201
    assert created.json()["meter_name"] == "Chiller power"
    again = client.get("/api/fm/meters", headers=_headers(token)).json()
    assert any(row["meter_name"] == "Chiller power" for row in again)


def test_mo_complete_and_inventory_loan(client: TestClient) -> None:
    token = _auth(client)
    mos = client.get("/api/maintenance/orders", headers=_headers(token)).json()
    assert len(mos) >= 1
    open_mo = next(row for row in mos if row["status"] == "OPEN")
    started = client.post(
        f"/api/maintenance/orders/{open_mo['id']}/start",
        headers=_headers(token),
        json={"photo_url": "https://example.com/x.jpg"},
    )
    assert started.status_code == 200
    done = client.post(
        f"/api/maintenance/orders/{open_mo['id']}/complete",
        headers=_headers(token),
    )
    assert done.status_code == 200
    assert done.json()["status"] == "COMPLETE"

    inv = client.get("/api/fm/inventory", headers=_headers(token)).json()
    assert len(inv) >= 1
    before = inv[0]["on_loan"]
    loaned = client.post(
        f"/api/fm/inventory/{inv[0]['id']}/loan",
        headers=_headers(token),
        json={"quantity": 1},
    )
    assert loaned.status_code == 200
    assert loaned.json()["on_loan"] == before + 1


def test_courtesy_job_flag(client: TestClient) -> None:
    token = _auth(client)
    locations = client.get("/api/locations", headers=_headers(token)).json()
    job = client.post(
        "/api/jobs",
        headers=_headers(token),
        json={
            "location_id": locations[0]["id"],
            "title": "Turndown courtesy",
            "courtesy_call": True,
            "due_in_minutes": 30,
        },
    )
    assert job.status_code == 201
    assert job.json()["courtesy_call"] is True
