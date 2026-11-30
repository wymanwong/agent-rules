from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str = "supervisor@example.com", password: str = "password") -> str:
    response = client.post(
        "/api/security/authenticate",
        json={"email": email, "password": password},
    )
    assert response.status_code == 201
    return response.json()["token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_reassign_and_search(client: TestClient) -> None:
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
    moved = client.post(
        f"/api/cleaning/orders/{order_id}/reassign",
        headers=_headers(token),
        json={"assigned_to": "user-attendant"},
    )
    assert moved.status_code == 200
    assert moved.json()["assigned_to"] == "user-attendant"

    found = client.get("/api/search", headers=_headers(token), params={"q": locations[0]["name"][:4]})
    assert found.status_code == 200
    assert any(row["kind"] == "location" for row in found.json())
    short = client.get("/api/search", headers=_headers(token), params={"q": "a"})
    assert short.status_code == 400


def test_password_change_and_duty_author(client: TestClient) -> None:
    token = _auth(client)
    changed = client.post(
        "/api/me/password",
        headers=_headers(token),
        json={"current_password": "password", "new_password": "secret12"},
    )
    assert changed.status_code == 200
    denied = client.post(
        "/api/security/authenticate",
        json={"email": "supervisor@example.com", "password": "password"},
    )
    assert denied.status_code == 401
    token = _auth(client, password="secret12")
    duty = client.post("/api/duty/log", headers=_headers(token), json={"body": "Handoff"})
    assert duty.status_code == 201
    assert duty.json()["author_name"] == "Dana Supervisor"
