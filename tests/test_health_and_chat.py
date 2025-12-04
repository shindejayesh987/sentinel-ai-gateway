from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_endpoint_ok():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "service" in data
    assert data["service"] == "sentinel-gateway"

def test_chat_success():
    payload = {
        "message": "Hello Sentinel",
        "tenant_id": "tenant-test"
    }
    response = client.post("/chat", json=payload)
    assert response.status_code == 200
    data = response.json()
    
    assert "reply" in data
    assert isinstance(data["reply"], str)
    assert "reply" in data
    assert isinstance(data["reply"], str)
    assert len(data["reply"]) > 0  # Ensure reply is not empty
    
    assert "model" in data
    assert "tenant_id" in data
    assert data["tenant_id"] == "tenant-test"
    
    assert "request_id" in data
    assert len(data["request_id"]) > 0

def test_chat_missing_message():
    # Missing message field
    payload = {
        "tenant_id": "tenant-test"
    }
    response = client.post("/chat", json=payload)
    # FastAPI/Pydantic returns 422 for validation errors
    assert response.status_code == 422

def test_chat_missing_tenant_id():
    # Missing tenant_id field
    payload = {
        "message": "Hello"
    }
    response = client.post("/chat", json=payload)
    assert response.status_code == 422
