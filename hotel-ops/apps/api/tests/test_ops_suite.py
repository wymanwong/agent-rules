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


def test_dashboard_widgets_include_ops_counts(client: TestClient) -> None:
    token = _auth(client)
    widgets = client.get("/api/dashboard/widgets", headers=_headers(token))
    assert widgets.status_code == 200
    body = widgets.json()
    assert "open_maintenance_orders" in body
    assert "open_service_orders" in body
    assert "open_incidents" in body
    assert body["open_service_orders"] >= 1
    assert body["open_maintenance_orders"] >= 1
    assert isinstance(body["assigned_rooms_today"], int)


def test_guest_services_lifecycle(client: TestClient) -> None:
    token = _auth(client)
    created = client.post(
        "/api/services/orders",
        headers=_headers(token),
        json={"kind": "minibar", "title": "Restock 1201", "guest_name": "Chen"},
    )
    assert created.status_code == 201
    order_id = created.json()["id"]
    listed = client.get("/api/services/orders?kind=minibar", headers=_headers(token))
    assert listed.status_code == 200
    assert any(row["id"] == order_id for row in listed.json())

    done = client.post(f"/api/services/orders/{order_id}/complete", headers=_headers(token))
    assert done.status_code == 200
    assert done.json()["status"] == "COMPLETE"


def test_facility_and_posting_kinds(client: TestClient) -> None:
    token = _auth(client)
    for kind, title in (("facility", "Spa booking"), ("posting", "Late checkout fee"), ("other", "Umbrella")):
        resp = client.post(
            "/api/services/orders",
            headers=_headers(token),
            json={"kind": kind, "title": title},
        )
        assert resp.status_code == 201, resp.text
        assert resp.json()["kind"] == kind


def test_inspection_checklist(client: TestClient) -> None:
    token = _auth(client)
    locations = client.get("/api/locations", headers=_headers(token)).json()
    services = client.get("/api/cleaning/services", headers=_headers(token)).json()
    created = client.post(
        "/api/cleaning/orders",
        headers=_headers(token),
        json={
            "location_ids": [locations[0]["id"]],
            "service_ids": [services[0]["id"]],
        },
    )
    assert created.status_code == 201
    order_id = created.json()["id"]

    checklist = client.get(f"/api/services/checklist/{order_id}", headers=_headers(token))
    assert checklist.status_code == 200
    items = checklist.json()["items"]
    assert len(items) == 10
    assert all(item["passed"] is None for item in items)

    updated = client.post(
        f"/api/services/checklist/{order_id}",
        headers=_headers(token),
        json={"item_id": items[0]["id"], "passed": True},
    )
    assert updated.status_code == 200
    assert updated.json()["items"][0]["passed"] is True


def test_extra_report_catalog(client: TestClient) -> None:
    token = _auth(client)
    catalog = client.get("/api/reports", headers=_headers(token))
    assert catalog.status_code == 200
    ids = {row["id"] for row in catalog.json()}
    for report_id in ("job_summary", "maintenance_summary", "concierge_summary", "services_summary"):
        assert report_id in ids
        built = client.get(f"/api/reports/{report_id}", headers=_headers(token))
        assert built.status_code == 200
        assert built.json()["columns"]
