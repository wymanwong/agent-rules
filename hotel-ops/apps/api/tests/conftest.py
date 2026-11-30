import os

# Keep the shared Store ephemeral for the pytest suite.
os.environ["HOTELOPS_DATA_PATH"] = "memory"

import pytest
from fastapi.testclient import TestClient

from hotelops_api.main import app


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client
