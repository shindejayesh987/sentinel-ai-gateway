import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.config import Config
from app.services import tenant as tenant_service
import app.services.llm_client as llm_client_module

client = TestClient(app)

def test_ui_page_renders():
    response = client.get("/ui")
    assert response.status_code == 200
    assert "Sentinel Gateway Demo" in response.text
    assert "Tenant ID" in response.text

def test_static_assets_available():
    # Check JS
    resp_js = client.get("/static/chat.js")
    assert resp_js.status_code == 200
    assert "/chat" in resp_js.text  # Sanity check content

    # Check CSS
    resp_css = client.get("/static/styles.css")
    assert resp_css.status_code == 200
    assert "body" in resp_css.text

def test_status_mock_mode(monkeypatch):
    monkeypatch.setattr(Config, "MOCK_LLM", True)
    response = client.get("/status")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "sentinel-gateway"
    assert data["mode"] == "mock"
    assert data["default_model"]

def test_status_real_mode(monkeypatch):
    monkeypatch.setattr(Config, "MOCK_LLM", False)
    response = client.get("/status")
    assert response.status_code == 200
    data = response.json()
    assert data["mode"] == "real"
    assert data["default_model"]

def test_chat_mock_mode(monkeypatch):
    monkeypatch.setattr(Config, "MOCK_LLM", True)
    payload = {
        "message": "Hello from mock test",
        "tenant_id": "tenant-ui-mock-test"
    }
    response = client.post("/chat", json=payload)
    assert response.status_code == 200
    data = response.json()
    
    assert "reply" in data
    assert "model" in data
    assert "request_id" in data
    assert data["tenant_id"] == "tenant-ui-mock-test"
    assert len(data["reply"]) > 0

@pytest.mark.asyncio
async def test_chat_real_mode_path(monkeypatch):
    # Simulate Real Mode but mock the actual LLM call to avoid external deps
    monkeypatch.setattr(Config, "MOCK_LLM", False)
    
    async def fake_generate_reply(message: str, tenant_id: str, model_id: str = None, request_id: str = None):
        return (
            "This is a FAKE REAL reply for testing.",
            model_id or Config.GEMINI_MODEL_ID,
            64,    # input_tokens
            32,    # output_tokens
            0.000123,  # cost_usd
        )
    
    # We need to patch the instance method on the global llm_client object
    monkeypatch.setattr(llm_client_module.llm_client, "generate_reply", fake_generate_reply)
    
    payload = {
        "message": "Hello from real-mode test",
        "tenant_id": "tenant-ui-real-test"
    }
    
    # TestClient handles async endpoints synchronously
    response = client.post("/chat", json=payload)
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["tenant_id"] == "tenant-ui-real-test"
    assert data["reply"].startswith("This is a FAKE REAL reply")
    assert data["model"]
    assert data["request_id"]

def test_chat_suspended_tenant_returns_403(monkeypatch):
    monkeypatch.setattr(Config, "MOCK_LLM", True)
    tenant_id = "tenant-ui-suspended"
    
    # Set tenant to SUSPENDED
    tenant_service.set_tenant_status(tenant_id, "SUSPENDED")
    
    payload = {
        "message": "Should be blocked",
        "tenant_id": tenant_id
    }
    response = client.post("/chat", json=payload)
    
    assert response.status_code == 403
    data = response.json()
    assert data["tenant_id"] == tenant_id
    assert "suspended" in data["error"].lower()
