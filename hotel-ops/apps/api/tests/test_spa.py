from pathlib import Path

import pytest
from fastapi.testclient import TestClient


def _dist() -> Path | None:
    from hotelops_api.main import web_dist_dir

    return web_dist_dir()


@pytest.mark.skipif(_dist() is None, reason="web dist not built (run pnpm build:web)")
def test_spa_shell_and_api_same_origin(client: TestClient) -> None:
    root = client.get("/")
    assert root.status_code == 200
    assert "text/html" in root.headers.get("content-type", "")
    assert b"HotelOps" in root.content or b"root" in root.content

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    auth = client.post(
        "/api/security/authenticate",
        json={"email": "supervisor@example.com", "password": "password"},
    )
    assert auth.status_code == 201
