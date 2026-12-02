from fastapi.testclient import TestClient
from app.main import app

def test_liveness():
    client = TestClient(app)
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json()["status"] == "alive"

def test_home_page():
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert "OpenAuth SSO" in response.text
