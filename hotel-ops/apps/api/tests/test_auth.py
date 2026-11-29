from fastapi.testclient import TestClient


def test_authenticate_success(client: TestClient) -> None:
    response = client.post(
        "/api/security/authenticate",
        json={"email": "supervisor@example.com", "password": "password"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["property_id"] == "prop-harbour"
    assert body["user"]["role"] == "supervisor"
    assert body["token"]
    assert body["refresh_token"]
    assert len(body["properties"]) == 2


def test_authenticate_rejects_bad_password(client: TestClient) -> None:
    response = client.post(
        "/api/security/authenticate",
        json={"email": "supervisor@example.com", "password": "wrong"},
    )
    assert response.status_code == 401


def test_session_requires_token(client: TestClient) -> None:
    response = client.get("/api/session")
    assert response.status_code == 401


def test_session_with_token(client: TestClient) -> None:
    auth = client.post(
        "/api/security/authenticate",
        json={"email": "supervisor@example.com", "password": "password"},
    ).json()
    response = client.get(
        "/api/session",
        headers={"Authorization": f"Bearer {auth['token']}"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["property_name"] == "Harbour Tower"
    assert body["user"]["email"] == "supervisor@example.com"


def test_switch_property(client: TestClient) -> None:
    auth = client.post(
        "/api/security/authenticate",
        json={"email": "supervisor@example.com", "password": "password"},
    ).json()
    response = client.post(
        "/api/session/property/prop-garden",
        headers={"Authorization": f"Bearer {auth['token']}"},
    )
    assert response.status_code == 200
    assert response.json()["property_id"] == "prop-garden"

    session = client.get(
        "/api/session",
        headers={"Authorization": f"Bearer {response.json()['token']}"},
    ).json()
    assert session["property_name"] == "Garden Wing"


def test_attendant_blocked_from_supervisor_ping(client: TestClient) -> None:
    auth = client.post(
        "/api/security/authenticate",
        json={"email": "attendant@example.com", "password": "password"},
    ).json()
    response = client.get(
        "/api/supervisor/ping",
        headers={"Authorization": f"Bearer {auth['token']}"},
    )
    assert response.status_code == 403


def test_supervisor_ping_ok(client: TestClient) -> None:
    auth = client.post(
        "/api/security/authenticate",
        json={"email": "supervisor@example.com", "password": "password"},
    ).json()
    response = client.get(
        "/api/supervisor/ping",
        headers={"Authorization": f"Bearer {auth['token']}"},
    )
    assert response.status_code == 200
