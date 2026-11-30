from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str = "supervisor@example.com") -> str:
    response = client.post(
        "/api/security/authenticate",
        json={"email": email, "password": "password"},
    )
    assert response.status_code == 201
    return response.json()["token"]


def test_harbour_has_220_locations(client: TestClient) -> None:
    token = _auth(client)
    response = client.get("/api/locations", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert len(response.json()) == 220


def test_location_tree_counts(client: TestClient) -> None:
    token = _auth(client)
    response = client.get("/api/locations/tree", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    body = response.json()
    assert body["location_count"] == 220
    assert len(body["buildings"]) == 2


def test_room_status_nine_active(client: TestClient) -> None:
    token = _auth(client)
    response = client.get("/api/room-status", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 9
    assert all(item["active"] for item in body)


def test_deactivate_room_status(client: TestClient) -> None:
    token = _auth(client)
    response = client.patch(
        "/api/room-status/PU",
        headers={"Authorization": f"Bearer {token}"},
        json={"active": False},
    )
    assert response.status_code == 200
    assert response.json() == {"code": "PU", "name": "Pickup", "active": False}


def test_tenant_isolation_locations(client: TestClient) -> None:
    harbour_token = _auth(client, "supervisor@example.com")
    switch = client.post(
        "/api/session/property/prop-garden",
        headers={"Authorization": f"Bearer {harbour_token}"},
    )
    garden_token = switch.json()["token"]
    garden_locations = client.get(
        "/api/locations",
        headers={"Authorization": f"Bearer {garden_token}"},
    ).json()
    assert len(garden_locations) == 20
    assert all(loc["property_id"] == "prop-garden" for loc in garden_locations)


def test_create_location(client: TestClient) -> None:
    token = _auth(client)
    tree = client.get("/api/locations/tree", headers={"Authorization": f"Bearer {token}"}).json()
    building = tree["buildings"][0]
    floor = building["floors"][0]
    response = client.post(
        "/api/locations",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "building_id": building["id"],
            "floor_id": floor["id"],
            "name": "VIP-1",
            "category": "Suite",
            "kind": "room",
        },
    )
    assert response.status_code == 201
    assert response.json()["name"] == "VIP-1"
    listed = client.get("/api/locations", headers={"Authorization": f"Bearer {token}"}).json()
    assert len(listed) == 221


def test_location_list_perf_under_150ms(client: TestClient) -> None:
    import time

    token = _auth(client)
    headers = {"Authorization": f"Bearer {token}"}
    # warm
    client.get("/api/locations", headers=headers)
    started = time.perf_counter()
    response = client.get("/api/locations", headers=headers)
    elapsed_ms = (time.perf_counter() - started) * 1000
    assert response.status_code == 200
    assert elapsed_ms < 150, f"location list took {elapsed_ms:.1f} ms"
