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


def test_assign_rooms_unit() -> None:
    from hotelops_api.matrix import MatrixPattern, assign_rooms

    rooms = [("r1", "f1"), ("r2", "f1"), ("r3", "f2"), ("r4", "f3")]
    patterns = [MatrixPattern(floor_id="f1", attendant_id="a1")]
    out = assign_rooms(rooms=rooms, patterns=patterns, attendant_ids=["a1", "a2"])
    assert out[0].attendant_id == "a1"
    assert out[1].attendant_id == "a1"
    assert {out[2].attendant_id, out[3].attendant_id} <= {"a1", "a2"}


def test_matrix_run_assigns_220_under_2s(client: TestClient) -> None:
    import time

    token = _auth(client)
    patterns = client.get("/api/matrix/patterns", headers=_headers(token))
    assert patterns.status_code == 200
    assert len(patterns.json()) > 0

    started = time.perf_counter()
    response = client.post("/api/matrix/run", headers=_headers(token))
    elapsed_ms = (time.perf_counter() - started) * 1000
    assert response.status_code == 200
    sheets = response.json()
    assert len(sheets) >= 1
    total_rooms = sum(s["location_count"] for s in sheets)
    assert total_rooms == 220
    assert elapsed_ms < 2000, f"matrix run took {elapsed_ms:.1f} ms"

    listed = client.get("/api/tasksheets", headers=_headers(token)).json()
    assert len(listed) == len(sheets)

    widgets = client.get("/api/dashboard/widgets", headers=_headers(token)).json()
    assert widgets["assigned_rooms_today"] == 220
    assert widgets["tasksheet_count"] >= 1

    # Attendant My Orders sees assignments
    attendant = _auth(client, "attendant@example.com")
    mine = client.get(
        "/api/cleaning/orders?tab=today&assigned_to=me",
        headers=_headers(attendant),
    ).json()
    assert len(mine) > 0

    inbox = client.get("/api/push/inbox", headers=_headers(token)).json()
    assert any(m["kind"] == "tasksheet_assigned" for m in inbox)


def test_reject_apns_platform(client: TestClient) -> None:
    token = _auth(client)
    response = client.post(
        "/api/push/devices",
        headers=_headers(token),
        json={"device_id": "x", "platform": "apns"},
    )
    assert response.status_code == 422
