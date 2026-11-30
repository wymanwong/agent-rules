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


def test_stay_status_and_job_reassign(client: TestClient) -> None:
    token = _auth(client)
    locations = client.get("/api/locations", headers=_headers(token)).json()
    room = next(row for row in locations if row["kind"] == "room")
    updated = client.patch(
        f"/api/locations/{room['id']}/stay",
        headers=_headers(token),
        json={"stay_status": "ARRIVAL"},
    )
    assert updated.status_code == 200
    assert updated.json()["stay_status"] == "ARRIVAL"

    job = client.post(
        "/api/jobs",
        headers=_headers(token),
        json={"location_id": room["id"], "title": "Extra pillows"},
    )
    assert job.status_code == 201
    moved = client.post(
        f"/api/jobs/{job.json()['id']}/reassign",
        headers=_headers(token),
        json={"assigned_to": "user-attendant"},
    )
    assert moved.status_code == 200
    assert moved.json()["assigned_to"] == "user-attendant"


def test_mark_push_read(client: TestClient) -> None:
    token = _auth(client)
    locations = client.get("/api/locations", headers=_headers(token)).json()
    job = client.post(
        "/api/jobs",
        headers=_headers(token),
        json={"location_id": locations[0]["id"], "title": "Read me"},
    )
    client.post(f"/api/jobs/{job.json()['id']}/pending", headers=_headers(token))
    inbox = client.get("/api/push/inbox", headers=_headers(token)).json()
    assert inbox
    target = inbox[-1]
    assert target["read"] is False
    marked = client.post(f"/api/push/{target['id']}/read", headers=_headers(token))
    assert marked.status_code == 200
    assert marked.json()["read"] is True
