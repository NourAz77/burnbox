from fastapi.testclient import TestClient

from main import app


def test_health():
    # Not used as a context manager, so the lifespan (and the database) is skipped.
    response = TestClient(app).get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
