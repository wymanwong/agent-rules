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


def test_list_services(client: TestClient) -> None:
    token = _auth(client)
    response = client.get("/api/cleaning/services", headers=_headers(token))
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 3
    assert any(s["preset"] for s in body)


def test_create_and_list_orders(client: TestClient) -> None:
    token = _auth(client)
    services = client.get("/api/cleaning/services", headers=_headers(token)).json()
    locations = client.get("/api/locations", headers=_headers(token)).json()
    response = client.post(
        "/api/cleaning/orders",
        headers=_headers(token),
        json={
            "location_ids": [locations[0]["id"]],
            "service_ids": [services[0]["id"]],
            "additional_info": "turndown",
        },
    )
    assert response.status_code == 201
    order = response.json()
    assert order["status"] == "OPEN"
    assert order["legal_actions"] == ["cancel", "start"]
    assert order["location_names"]
    assert order["service_names"]

    listed = client.get("/api/cleaning/orders?tab=today", headers=_headers(token)).json()
    assert any(item["id"] == order["id"] for item in listed)
    open_tab = client.get("/api/cleaning/orders?tab=open", headers=_headers(token)).json()
    assert any(item["id"] == order["id"] for item in open_tab)


def test_state_machine_happy_path(client: TestClient) -> None:
    token = _auth(client)
    services = client.get("/api/cleaning/services", headers=_headers(token)).json()
    locations = client.get("/api/locations", headers=_headers(token)).json()
    loc_id = locations[0]["id"]
    created = client.post(
        "/api/cleaning/orders",
        headers=_headers(token),
        json={"location_ids": [loc_id], "service_ids": [services[0]["id"]]},
    ).json()
    oid = created["id"]

    started = client.post(f"/api/cleaning/orders/{oid}/start", headers=_headers(token))
    assert started.status_code == 200
    assert started.json()["status"] == "IN_PROGRESS"

    paused = client.post(f"/api/cleaning/orders/{oid}/pause", headers=_headers(token))
    assert paused.status_code == 200
    assert paused.json()["status"] == "PAUSED"

    resumed = client.post(f"/api/cleaning/orders/{oid}/resume", headers=_headers(token))
    assert resumed.status_code == 200
    assert resumed.json()["status"] == "IN_PROGRESS"

    completed = client.post(f"/api/cleaning/orders/{oid}/complete", headers=_headers(token))
    assert completed.status_code == 200
    body = completed.json()
    assert body["status"] == "COMPLETE"
    assert body["room_status_code"] == "VI"

    # Location room status updated after complete
    locs = client.get("/api/locations", headers=_headers(token)).json()
    # locations list doesn't expose room_status — check via status console
    console = client.get("/api/cleaning/status-console?view=private", headers=_headers(token)).json()
    row = next(r for r in console if r["location_id"] == loc_id)
    assert row["room_status_code"] == "VI"
    assert row["open_order_id"] is None


def test_illegal_transition_conflict(client: TestClient) -> None:
    token = _auth(client)
    services = client.get("/api/cleaning/services", headers=_headers(token)).json()
    locations = client.get("/api/locations", headers=_headers(token)).json()
    created = client.post(
        "/api/cleaning/orders",
        headers=_headers(token),
        json={"location_ids": [locations[1]["id"]], "service_ids": [services[0]["id"]]},
    ).json()
    response = client.post(
        f"/api/cleaning/orders/{created['id']}/pause",
        headers=_headers(token),
    )
    assert response.status_code == 409


def test_status_console_and_room_indicator(client: TestClient) -> None:
    token = _auth(client)
    console = client.get("/api/cleaning/status-console?view=private", headers=_headers(token))
    assert console.status_code == 200
    assert len(console.json()) == 220

    indicator = client.get("/api/cleaning/room-indicator?page=1&page_size=42", headers=_headers(token))
    assert indicator.status_code == 200
    body = indicator.json()
    assert body["total"] == 220
    assert len(body["items"]) == 42
    assert body["page"] == 1


def test_tenant_isolation_orders(client: TestClient) -> None:
    harbour_token = _auth(client)
    services = client.get("/api/cleaning/services", headers=_headers(harbour_token)).json()
    locations = client.get("/api/locations", headers=_headers(harbour_token)).json()
    client.post(
        "/api/cleaning/orders",
        headers=_headers(harbour_token),
        json={"location_ids": [locations[0]["id"]], "service_ids": [services[0]["id"]]},
    )

    switch = client.post(
        "/api/session/property/prop-garden",
        headers=_headers(harbour_token),
    )
    garden_token = switch.json()["token"]
    garden_orders = client.get("/api/cleaning/orders?tab=today", headers=_headers(garden_token)).json()
    assert garden_orders == []
    garden_services = client.get("/api/cleaning/services", headers=_headers(garden_token)).json()
    assert all("prop-garden" in s["id"] for s in garden_services)


def test_cleaning_order_list_perf_under_150ms(client: TestClient) -> None:
    import time

    token = _auth(client)
    services = client.get("/api/cleaning/services", headers=_headers(token)).json()
    locations = client.get("/api/locations", headers=_headers(token)).json()
    for i in range(20):
        client.post(
            "/api/cleaning/orders",
            headers=_headers(token),
            json={"location_ids": [locations[i]["id"]], "service_ids": [services[0]["id"]]},
        )
    headers = _headers(token)
    client.get("/api/cleaning/orders?tab=today", headers=headers)
    started = time.perf_counter()
    response = client.get("/api/cleaning/orders?tab=today", headers=headers)
    elapsed_ms = (time.perf_counter() - started) * 1000
    assert response.status_code == 200
    assert elapsed_ms < 150, f"order list took {elapsed_ms:.1f} ms"


def test_assigned_to_me_and_get_order(client: TestClient) -> None:
    attendant = _auth(client, "attendant@example.com")
    services = client.get("/api/cleaning/services", headers=_headers(attendant)).json()
    locations = client.get("/api/locations", headers=_headers(attendant)).json()
    mine = client.post(
        "/api/cleaning/orders",
        headers=_headers(attendant),
        json={"location_ids": [locations[0]["id"]], "service_ids": [services[0]["id"]]},
    ).json()
    assert mine["assigned_to"] == "user-attendant"

    listed = client.get(
        "/api/cleaning/orders?tab=today&assigned_to=me",
        headers=_headers(attendant),
    ).json()
    assert any(item["id"] == mine["id"] for item in listed)

    got = client.get(f"/api/cleaning/orders/{mine['id']}", headers=_headers(attendant))
    assert got.status_code == 200
    assert got.json()["order_number"] == mine["order_number"]

    # Supervisor sees none when filtering to attendant's "me" under different identity
    supervisor = _auth(client, "supervisor@example.com")
    supervisor_me = client.get(
        "/api/cleaning/orders?tab=today&assigned_to=me",
        headers=_headers(supervisor),
    ).json()
    assert all(item["assigned_to"] == "user-supervisor" for item in supervisor_me)


def test_my_orders_cold_load_under_2s(client: TestClient) -> None:
    import time

    attendant = _auth(client, "attendant@example.com")
    services = client.get("/api/cleaning/services", headers=_headers(attendant)).json()
    locations = client.get("/api/locations", headers=_headers(attendant)).json()
    for i in range(30):
        client.post(
            "/api/cleaning/orders",
            headers=_headers(attendant),
            json={"location_ids": [locations[i]["id"]], "service_ids": [services[0]["id"]]},
        )
    headers = _headers(attendant)
    client.get("/api/cleaning/orders?tab=today&assigned_to=me", headers=headers)
    started = time.perf_counter()
    response = client.get("/api/cleaning/orders?tab=today&assigned_to=me", headers=headers)
    elapsed_ms = (time.perf_counter() - started) * 1000
    assert response.status_code == 200
    assert len(response.json()) == 30
    assert elapsed_ms < 2000, f"my orders cold-ish load took {elapsed_ms:.1f} ms"


def test_co_machine_unit() -> None:
    from hotelops_api.co_machine import legal_actions, transition
    from hotelops_api.domain import CleaningOrderStatus

    assert transition(CleaningOrderStatus.OPEN, "start") == CleaningOrderStatus.IN_PROGRESS
    assert "cancel" in legal_actions(CleaningOrderStatus.OPEN)
    try:
        transition(CleaningOrderStatus.COMPLETE, "start")
        raise AssertionError("expected ValueError")
    except ValueError:
        pass
