from app.services.tenant import get_tenant_config, set_tenant_status, set_tenant_model

def test_get_tenant_config_defaults():
    # Ensure fresh state if possible, or use unique tenant
    tenant_id = "test-tenant-1"
    config = get_tenant_config(tenant_id)
    assert config.tenant_id == tenant_id
    assert config.status == "ACTIVE"
    assert config.model_id is None

def test_set_tenant_status():
    tenant_id = "test-tenant-2"
    set_tenant_status(tenant_id, "SUSPENDED")
    config = get_tenant_config(tenant_id)
    assert config.status == "SUSPENDED"
    
    set_tenant_status(tenant_id, "ACTIVE")
    config = get_tenant_config(tenant_id)
    assert config.status == "ACTIVE"

def test_set_tenant_model():
    tenant_id = "test-tenant-3"
    set_tenant_model(tenant_id, "gemini-ultra")
    config = get_tenant_config(tenant_id)
    assert config.model_id == "gemini-ultra"
