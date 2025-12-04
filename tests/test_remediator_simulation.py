from fastapi.testclient import TestClient
from remediator.main import app
from app.services.tenant import get_tenant_config

client = TestClient(app)

def test_simulate_cost_spike():
    tenant_id = "sim-tenant-1"
    
    # 1. Simulate Cost Spike
    payload = {
        "tenant_id": tenant_id,
        "scenario": "cost_spike"
    }
    response = client.post("/simulate-remediation", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "remediation_applied"
    assert "set_status:SUSPENDED" in data["actions"]
    
    # 2. Verify effect on Tenant Store
    config = get_tenant_config(tenant_id)
    assert config.status == "SUSPENDED"

def test_simulate_latency_spike():
    tenant_id = "sim-tenant-2"
    
    # 1. Simulate Latency Spike
    payload = {
        "tenant_id": tenant_id,
        "scenario": "latency_spike"
    }
    response = client.post("/simulate-remediation", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "remediation_applied"
    assert "set_model:gemini-1.5-flash" in data["actions"]
    
    # 2. Verify effect on Tenant Store
    config = get_tenant_config(tenant_id)
    assert config.model_id == "gemini-1.5-flash"
