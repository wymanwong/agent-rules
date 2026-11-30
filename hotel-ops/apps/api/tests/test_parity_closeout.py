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


def test_job_start_and_complete(client: TestClient) -> None:
    token = _auth(client)
    locations = client.get("/api/locations", headers=_headers(token)).json()
    created = client.post(
        "/api/jobs",
        headers=_headers(token),
        json={"location_id": locations[0]["id"], "title": "Extra towels", "courtesy_call": False},
    )
    assert created.status_code == 201
    job_id = created.json()["id"]
    started = client.post(f"/api/jobs/{job_id}/start", headers=_headers(token))
    assert started.status_code == 200
    assert started.json()["status"] == "IN_PROGRESS"
    done = client.post(f"/api/jobs/{job_id}/complete", headers=_headers(token))
    assert done.status_code == 200
    assert done.json()["status"] == "COMPLETE"


def test_concierge_complete_and_lost_found_claim(client: TestClient) -> None:
    token = _auth(client)
    baggage = client.post(
        "/api/concierge/orders",
        headers=_headers(token),
        json={"kind": "baggage", "guest_name": "Ng", "description": "1 bag"},
    )
    assert baggage.status_code == 201
    done = client.post(
        f"/api/concierge/orders/{baggage.json()['id']}/complete",
        headers=_headers(token),
    )
    assert done.status_code == 200
    assert done.json()["status"] == "COMPLETE"

    lf = client.post(
        "/api/lost-found",
        headers=_headers(token),
        json={"description": "Phone charger"},
    )
    assert lf.status_code == 201
    claimed = client.post(f"/api/lost-found/{lf.json()['id']}/claim", headers=_headers(token))
    assert claimed.status_code == 200
    assert claimed.json()["status"] == "CLAIMED"
