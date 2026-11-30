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


def test_staff_directory(client: TestClient) -> None:
    token = _auth(client)
    staff = client.get("/api/staff", headers=_headers(token))
    assert staff.status_code == 200
    emails = {row["email"] for row in staff.json()}
    assert "supervisor@example.com" in emails
    assert "attendant@example.com" in emails


def test_property_settings_patch(client: TestClient) -> None:
    token = _auth(client)
    before = client.get("/api/property/settings", headers=_headers(token))
    assert before.status_code == 200
    assert before.json()["timezone"] == "Asia/Macau"

    patched = client.patch(
        "/api/property/settings",
        headers=_headers(token),
        json={"name": "Harbour Tower East", "timezone": "Asia/Hong_Kong", "notes": "Wing B online"},
    )
    assert patched.status_code == 200
    assert patched.json()["name"] == "Harbour Tower East"
    assert patched.json()["timezone"] == "Asia/Hong_Kong"
    assert patched.json()["notes"] == "Wing B online"


def test_escalate_cleaning_order(client: TestClient) -> None:
    token = _auth(client)
    locations = client.get("/api/locations", headers=_headers(token)).json()
    services = client.get("/api/cleaning/services", headers=_headers(token)).json()
    created = client.post(
        "/api/cleaning/orders",
        headers=_headers(token),
        json={"location_ids": [locations[0]["id"]], "service_ids": [services[0]["id"]]},
    )
    assert created.status_code == 201
    order_id = created.json()["id"]
    esc = client.post(
        f"/api/cleaning/orders/{order_id}/escalate",
        headers=_headers(token),
        json={"note": "Guest waiting at desk"},
    )
    assert esc.status_code == 200
    assert any("Guest waiting at desk" in line for line in esc.json()["escalations"])
    assert "Guest waiting at desk" in esc.json()["additional_info"]
