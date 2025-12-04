from pydantic import BaseModel
from typing import Any, Dict, List, Optional

class DatadogMonitorEvent(BaseModel):
    title: str
    text: str
    tags: List[str] = []
    priority: Optional[str] = None
    alert_type: Optional[str] = None

class DatadogWebhookPayload(BaseModel):
    # Generic wrapper for Datadog webhook payload
    event: Optional[DatadogMonitorEvent] = None
    # Raw payload for flexibility
    raw: Dict[str, Any] = {}
    
    # For simulation endpoint
    tenant_id: Optional[str] = None
    scenario: Optional[str] = None
