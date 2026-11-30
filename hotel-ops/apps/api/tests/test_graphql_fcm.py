import os
from unittest import mock

from fastapi.testclient import TestClient

from hotelops_api.fcm import deliver_fcm


def _auth(client: TestClient, email: str = "supervisor@example.com") -> str:
    response = client.post(
        "/api/security/authenticate",
        json={"email": email, "password": "password"},
    )
    assert response.status_code == 201
    return response.json()["token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_graphql_me_property_dashboard(client: TestClient) -> None:
    token = _auth(client)
    response = client.post(
        "/api/graphql",
        headers=_headers(token),
        json={
            "query": "{ me { id email displayName role } property { id name timezone } dashboard { openCleaningOrders openServiceOrders } staff { email role } reports { id } pushStatus { fcmConfigured } }"
        },
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["me"]["email"] == "supervisor@example.com"
    assert data["property"]["id"] == "prop-harbour"
    assert "openCleaningOrders" in data["dashboard"]
    assert any(row["email"] == "attendant@example.com" for row in data["staff"])
    assert len(data["reports"]) >= 5
    assert data["pushStatus"]["fcmConfigured"] is False


def test_graphql_cleaning_orders_variable(client: TestClient) -> None:
    token = _auth(client)
    locations = client.get("/api/locations", headers=_headers(token)).json()
    services = client.get("/api/cleaning/services", headers=_headers(token)).json()
    created = client.post(
        "/api/cleaning/orders",
        headers=_headers(token),
        json={"location_ids": [locations[0]["id"]], "service_ids": [services[0]["id"]]},
    )
    assert created.status_code == 201
    gql = client.post(
        "/api/graphql",
        headers=_headers(token),
        json={
            "query": "query ($tab: String) { cleaningOrders(tab: $tab) { id orderNumber status } }",
            "variables": {"tab": "open"},
        },
    )
    assert gql.status_code == 200
    assert any(row["id"] == created.json()["id"] for row in gql.json()["data"]["cleaningOrders"])


def test_graphql_schema_catalog(client: TestClient) -> None:
    token = _auth(client)
    schema = client.get("/api/graphql/schema", headers=_headers(token))
    assert schema.status_code == 200
    assert schema.json()["endpoint"] == "POST /api/graphql"


def test_fcm_stub_without_key() -> None:
    with mock.patch.dict(os.environ, {"FCM_SERVER_KEY": ""}, clear=False):
        receipt = deliver_fcm(device_tokens=["tok-1"], title="Hi", body="There")
    assert receipt["status"] == "stub"


def test_push_status_and_delivery_fields(client: TestClient) -> None:
    token = _auth(client)
    client.post(
        "/api/push/devices",
        headers=_headers(token),
        json={"device_id": "tok-supervisor", "platform": "fcm"},
    )
    locations = client.get("/api/locations", headers=_headers(token)).json()
    job = client.post(
        "/api/jobs",
        headers=_headers(token),
        json={"location_id": locations[0]["id"], "title": "Push probe"},
    )
    assert job.status_code == 201
    pending = client.post(f"/api/jobs/{job.json()['id']}/pending", headers=_headers(token))
    assert pending.status_code == 200

    inbox = client.get("/api/push/inbox", headers=_headers(token))
    assert inbox.status_code == 200
    assert len(inbox.json()) >= 1
    assert inbox.json()[-1]["delivery_status"] == "stub"

    status = client.get("/api/push/status", headers=_headers(token))
    assert status.status_code == 200
    assert status.json()["fcm_configured"] is False
    assert status.json()["fcm_device_count"] >= 1
