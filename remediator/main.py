from fastapi import FastAPI, Header, HTTPException, Request
from remediator.config import settings
from remediator.models import DatadogWebhookPayload
from app.services.tenant import get_tenant_config, set_tenant_status, set_tenant_model, list_tenants
import logging

"""
Sentinel Remediator Service
---------------------------
FastAPI app handling automated remediation actions.
It listens for Datadog webhooks (alerts) and updates tenant policies (e.g., suspending a tenant on cost spike).
"""

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("sentinel-remediator")

app = FastAPI(title="Sentinel Remediator Service")

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "sentinel-remediator"}

@app.post("/datadog-webhook")
async def datadog_webhook(
    payload: DatadogWebhookPayload,
    x_sentinel_secret: str = Header(None, alias="X-SENTINEL-SECRET")
):
    # 1. Validate Secret
    if x_sentinel_secret != settings.SENTINEL_WEBHOOK_SECRET:
        raise HTTPException(status_code=401, detail="Invalid webhook secret")

    logger.info(f"Received webhook: {payload}")

    actions = []
    reason = "Unknown"
    tenant_id = None

    # 2. Extract Tenant ID from tags if present in event
    if payload.event and payload.event.tags:
        for tag in payload.event.tags:
            if tag.startswith("tenant:"):
                tenant_id = tag.split(":")[1]
                break
    
    # Fallback for simulation/manual payloads
    if not tenant_id and payload.tenant_id:
        tenant_id = payload.tenant_id

    if not tenant_id:
        return {"status": "ignored", "reason": "No tenant_id found in payload"}

    # 3. Determine Remediation Logic
    # Check event title or scenario
    title = payload.event.title if payload.event else ""
    scenario = payload.scenario if payload.scenario else ""
    
    full_context = (title + " " + scenario).lower()

    if "cost_spike" in full_context:
        # Rule: Suspend tenant on cost spike
        set_tenant_status(tenant_id, "SUSPENDED")
        actions.append("set_status:SUSPENDED")
        reason = "Detected Cost Spike"
    
    elif "latency_spike" in full_context:
        # Rule: Downgrade model on latency spike
        # Assuming gemini-1.5-flash is the faster/cheaper option
        set_tenant_model(tenant_id, "gemini-1.5-flash")
        actions.append("set_model:gemini-1.5-flash")
        reason = "Detected Latency Spike"
    
    else:
        return {"status": "ignored", "reason": "No matching remediation rule", "context": full_context}

    logger.info(f"Remediation applied for {tenant_id}: {actions} ({reason})")
    
    return {
        "status": "remediation_applied",
        "tenant_id": tenant_id,
        "actions": actions,
        "reason": reason
    }

@app.post("/simulate-remediation")
async def simulate_remediation(payload: DatadogWebhookPayload):
    """
    Simulate a remediation event without Datadog.
    Reuses the webhook logic but skips secret validation if needed (or we can just call the webhook handler internally).
    For simplicity, we'll just forward to the webhook handler logic by calling it directly 
    or just implementing the logic here if we want to bypass auth for dev.
    
    Let's just call the webhook logic directly to ensure consistency.
    """
    # We can just call the webhook handler, but we need to mock the header.
    # Or easier: just copy the logic since it's shared.
    # Let's use the same logic path.
    
    return await datadog_webhook(payload, x_sentinel_secret=settings.SENTINEL_WEBHOOK_SECRET)

@app.get("/tenants")
def debug_tenants():
    return list_tenants()
