from datetime import date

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


def test_pm_complete_and_calendar(client: TestClient) -> None:
    token = _auth(client)
    due = client.get("/api/fm/pm?due_only=true", headers=_headers(token))
    assert due.status_code == 200
    assert len(due.json()) >= 1
    pm_id = due.json()[0]["id"]
    before = due.json()[0]["next_due"]

    done = client.post(f"/api/fm/pm/{pm_id}/complete", headers=_headers(token))
    assert done.status_code == 200
    assert done.json()["last_done"] == date.today().isoformat()
    assert done.json()["next_due"] != before
    assert done.json()["due"] is False

    cal = client.get("/api/fm/pm/calendar", headers=_headers(token))
    assert cal.status_code == 200
    body = cal.json()
    assert body["year"] == date.today().year
    assert body["month"] == date.today().month
    assert isinstance(body["days"], dict)
    assert len(body["days"]) >= 28


def test_create_pm_and_cleaning_dashboard(client: TestClient) -> None:
    token = _auth(client)
    assets = client.get("/api/fm/assets", headers=_headers(token))
    assert assets.status_code == 200
    asset_id = assets.json()[0]["id"]
    created = client.post(
        "/api/fm/pm",
        headers=_headers(token),
        json={"asset_id": asset_id, "title": "Belt inspection", "interval_days": 14},
    )
    assert created.status_code == 201
    assert created.json()["title"] == "Belt inspection"

    dash = client.get("/api/dashboard/cleaning", headers=_headers(token))
    assert dash.status_code == 200
    payload = dash.json()
    assert "by_status" in payload
    assert "open_total" in payload
    assert "dnd_active" in payload


def test_close_incident(client: TestClient) -> None:
    token = _auth(client)
    created = client.post(
        "/api/duty/incidents",
        headers=_headers(token),
        json={"title": "Slip in lobby"},
    )
    assert created.status_code == 201
    incident_id = created.json()["id"]
    closed = client.post(f"/api/duty/incidents/{incident_id}/close", headers=_headers(token))
    assert closed.status_code == 200
    assert closed.json()["status"] == "CLOSED"
