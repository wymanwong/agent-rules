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


def test_inventory_return(client: TestClient) -> None:
    token = _auth(client)
    items = client.get("/api/fm/inventory", headers=_headers(token)).json()
    item = next(row for row in items if row["on_loan"] >= 1)
    returned = client.post(
        f"/api/fm/inventory/{item['id']}/return",
        headers=_headers(token),
        json={"quantity": 1},
    )
    assert returned.status_code == 200
    assert returned.json()["on_loan"] == item["on_loan"] - 1


def test_incident_investigate_then_close(client: TestClient) -> None:
    token = _auth(client)
    created = client.post(
        "/api/duty/incidents",
        headers=_headers(token),
        json={"title": "Noise complaint"},
    )
    assert created.status_code == 201
    incident_id = created.json()["id"]
    inv = client.post(f"/api/duty/incidents/{incident_id}/investigate", headers=_headers(token))
    assert inv.status_code == 200
    assert inv.json()["status"] == "INVESTIGATING"
    closed = client.post(f"/api/duty/incidents/{incident_id}/close", headers=_headers(token))
    assert closed.status_code == 200
    assert closed.json()["status"] == "CLOSED"
    again = client.post(f"/api/duty/incidents/{incident_id}/investigate", headers=_headers(token))
    assert again.status_code == 400


def test_lost_found_close_and_create_staff(client: TestClient) -> None:
    token = _auth(client)
    lf = client.post(
        "/api/lost-found",
        headers=_headers(token),
        json={"description": "Umbrella"},
    )
    assert lf.status_code == 201
    closed = client.post(f"/api/lost-found/{lf.json()['id']}/close", headers=_headers(token))
    assert closed.status_code == 200
    assert closed.json()["status"] == "CLOSED"

    created = client.post(
        "/api/staff",
        headers=_headers(token),
        json={
            "email": "inspector.kim@example.com",
            "display_name": "Kim Inspector",
            "role": "inspector",
            "password": "password",
        },
    )
    assert created.status_code == 201
    assert created.json()["role"] == "inspector"
    login = client.post(
        "/api/security/authenticate",
        json={"email": "inspector.kim@example.com", "password": "password"},
    )
    assert login.status_code == 201
    dup = client.post(
        "/api/staff",
        headers=_headers(token),
        json={
            "email": "inspector.kim@example.com",
            "display_name": "Kim Inspector",
            "role": "inspector",
            "password": "password",
        },
    )
    assert dup.status_code == 400
