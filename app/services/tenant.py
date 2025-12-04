import json
import os
from pydantic import BaseModel
from typing import Optional, Dict, List
from google.cloud import storage
from app.config import Config

"""
Tenant Service
--------------
Manages tenant configuration and status (ACTIVE/SUSPENDED).
Persists state to Google Cloud Storage (GCS) to share state between Gateway and Remediator services.
Falls back to local file if GCS is not configured.
"""

class TenantConfig(BaseModel):
    tenant_id: str
    status: str = "ACTIVE"          # "ACTIVE" or "SUSPENDED"
    model_id: Optional[str] = None  # e.g., "gemini-1.5-flash"

DB_FILE = "tenants.json"
BUCKET_NAME = f"{Config.GCP_PROJECT_ID}-sentinel-state" if Config.GCP_PROJECT_ID else None

def _load_db() -> Dict[str, TenantConfig]:
    # Try GCS first if configured
    if BUCKET_NAME:
        try:
            client = storage.Client(project=Config.GCP_PROJECT_ID)
            bucket = client.bucket(BUCKET_NAME)
            blob = bucket.blob(DB_FILE)
            if blob.exists():
                data = json.loads(blob.download_as_text())
                return {k: TenantConfig(**v) for k, v in data.items()}
        except Exception as e:
            print(f"GCS Load Error: {e}")
            # Fallback to local or empty? Better to return empty or try local as backup
            pass

    # Fallback to local file
    if not os.path.exists(DB_FILE):
        return {}
    try:
        with open(DB_FILE, "r") as f:
            data = json.load(f)
            return {k: TenantConfig(**v) for k, v in data.items()}
    except Exception:
        return {}

def _save_db(data: Dict[str, TenantConfig]):
    json_data = {k: v.dict() for k, v in data.items()}
    
    print(f"DEBUG: Saving DB. Project: {Config.GCP_PROJECT_ID}, Bucket: {BUCKET_NAME}")

    # Save to GCS if configured
    if BUCKET_NAME:
        try:
            client = storage.Client(project=Config.GCP_PROJECT_ID)
            bucket = client.bucket(BUCKET_NAME)
            blob = bucket.blob(DB_FILE)
            blob.upload_from_string(json.dumps(json_data, indent=2), content_type="application/json")
            print(f"DEBUG: Successfully saved to GCS: {BUCKET_NAME}/{DB_FILE}")
        except Exception as e:
            print(f"GCS Save Error: {e}")
    else:
        print("DEBUG: Skipping GCS save (BUCKET_NAME is None)")

    # Always save to local file as well (for cache/backup)
    with open(DB_FILE, "w") as f:
        json.dump(json_data, f, indent=2)

def get_tenant_config(tenant_id: str) -> TenantConfig:
    """
    Return existing tenant config or create a default ACTIVE one.
    """
    configs = _load_db()
    if tenant_id not in configs:
        # Create default config for new/unknown tenants
        config = TenantConfig(tenant_id=tenant_id)
        configs[tenant_id] = config
        _save_db(configs)
        return config
    return configs[tenant_id]

def set_tenant_status(tenant_id: str, status: str) -> TenantConfig:
    """
    Update status (ACTIVE/SUSPENDED) for a tenant and return updated config.
    """
    configs = _load_db()
    # Ensure exists
    if tenant_id not in configs:
        configs[tenant_id] = TenantConfig(tenant_id=tenant_id)
    
    configs[tenant_id].status = status
    _save_db(configs)
    return configs[tenant_id]

def set_tenant_model(tenant_id: str, model_id: str) -> TenantConfig:
    """
    Set/override the model for a tenant.
    """
    configs = _load_db()
    if tenant_id not in configs:
        configs[tenant_id] = TenantConfig(tenant_id=tenant_id)
        
    configs[tenant_id].model_id = model_id
    _save_db(configs)
    return configs[tenant_id]

def list_tenants() -> List[TenantConfig]:
    """
    Return all known tenant configs (for debugging/demo).
    """
    configs = _load_db()
    return list(configs.values())

