import uuid
import logging
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from ddtrace import tracer, patch_all
from app.config import Config
from app.models import ChatRequest, ChatResponse
from app.utils.logging import setup_logging
from app.utils.metrics import setup_metrics
from app.services.tenant import get_tenant_config
from app.services.llm_client import llm_client

"""
Sentinel Gateway Service
------------------------
FastAPI app exposing the Sentinel Gateway for LLM requests.
It handles:
- Routing requests to Vertex AI (Gemini) or Mock LLM.
- Enforcing tenant policies (Active/Suspended).
- Emitting telemetry (traces, logs, metrics) to Datadog.
- Serving the Web UI.
"""

# Initialize Datadog tracing
# Patching modules for auto-instrumentation
patch_all(logging=True)

# Setup logging and metrics
setup_logging()
setup_metrics()

logger = logging.getLogger("sentinel-gateway")

app = FastAPI(title="Sentinel Gateway", version="0.1.0")

@app.on_event("startup")
async def startup_event():
    # Validate config on startup
    try:
        Config.validate()
        logger.info("Configuration validated successfully.")
    except ValueError as e:
        logger.error(f"Startup failed: {e}")

@app.middleware("http")
async def trace_middleware(request: Request, call_next):
    # Extract info for tracing
    # Note: We can't easily read body here without consuming it, 
    # so we rely on the endpoint to add tenant_id to the span later if needed.
    # But we can generate request_id.
    request_id = str(uuid.uuid4())
    
    # Start a span for the request if not already started by ddtrace middleware
    # ddtrace-fastapi usually handles the root span, but we can add tags to the current span.
    span = tracer.current_span()
    if span:
        span.set_tag("request.id", request_id)
        span.set_tag("http.route", request.url.path)
        span.set_tag("http.method", request.method)
    
    # Attach request_id to request state for access in endpoints
    request.state.request_id = request_id
    
    response = await call_next(request)
    return response

@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "sentinel-gateway"}

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, raw_request: Request):
    request_id = getattr(raw_request.state, "request_id", str(uuid.uuid4()))
    tenant_id = request.tenant_id
    
    # Add tags to the active span
    span = tracer.current_span()
    if span:
        span.set_tag("tenant.id", tenant_id)
    
    # Log incoming request (masked handled by llm_client mostly, but good to have here too)
    logger.info(f"Incoming chat request", extra={"tenant_id": tenant_id, "request_id": request_id, "route": "/chat"})
    
    # 1. Check Tenant Status
    tenant_config = get_tenant_config(tenant_id)
    
    if tenant_config.status == "SUSPENDED":
        logger.warning(f"Suspended tenant {tenant_id} attempted chat", 
                       extra={"tenant_id": tenant_id, "request_id": request_id})
        return JSONResponse(
            status_code=403,
            content={
                "error": "Tenant suspended by Sentinel policy",
                "tenant_id": tenant_id,
                "request_id": request_id
            }
        )

    # 2. Determine Model
    target_model = tenant_config.model_id or Config.GEMINI_MODEL_ID

    # 3. Call LLM
    try:
        # Pass request_id for tracing
        reply_text, model_used, input_tokens, output_tokens, cost_usd = await llm_client.generate_reply(
            request.message, tenant_id, model_id=target_model, request_id=request_id
        )
    except Exception as e:
        # Error logged in client
        return JSONResponse(
            status_code=502,
            content={"error": "Upstream LLM error", "request_id": request_id}
        )

    # 3. Return Response
    return ChatResponse(
        reply=reply_text,
        model=model_used,
        tenant_id=tenant_id,
        request_id=request_id
    )

# --- Web UI & Static Files ---
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pathlib import Path
import datetime

# Mount static files
app.mount("/static", StaticFiles(directory=str(Path(__file__).parent / "static")), name="static")

@app.get("/ui", response_class=HTMLResponse)
async def serve_ui():
    """Serves the simple Web UI."""
    index_path = Path(__file__).parent / "static" / "index.html"
    return index_path.read_text(encoding="utf-8")

@app.get("/status")
async def get_status():
    """Returns the current service status and mode."""
    return {
        "service": "sentinel-gateway",
        "mode": "mock" if Config.MOCK_LLM else "real",
        "default_model": Config.GEMINI_MODEL_ID,
        "time": datetime.datetime.now().isoformat()
    }
