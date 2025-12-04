# Sentinel Gateway

Day-1 MVP for Project Sentinel: An AI gateway for Vertex AI (Gemini).
Day-2 Observability: Datadog Tracing, Logging, and Metrics.

## Why Sentinel? (The Problem & Solution)

**The Problem**: Companies are adopting LLMs (like Gemini) fast. But giving every team or tenant direct access is risky. One bad script, infinite loop, or abusive user can rack up huge bills ($$$) or leak sensitive data.

**The Solution**: Sentinel Gateway sits *between* your users and the LLM. It acts as a smart traffic cop that enforces policies in real-time.

**Key Benefits**:
*   **💰 Cost Control**: Automatically stops tenants who spend too much.
*   **👀 Visibility**: See exactly who is spending what via Datadog dashboards.
*   **🛡️ Self-Healing**: No 3am pager calls. The system fixes itself by blocking abusive tenants automatically when Datadog alerts trigger.

### 💡 Real-World Example
Imagine an intern writes a script to test a new feature but accidentally creates an **infinite loop**, calling Gemini 100 times per second.

*   **Without Sentinel**: You wake up to a **$10,000 bill** from Google Cloud. 💸
*   **With Sentinel**:
    1.  Datadog detects the cost spike within seconds.
    2.  It fires an alert to the **Remediator**.
    3.  The Remediator **suspends** the intern's tenant ID immediately.
    4.  The Gateway blocks all further requests.
    5.  **Result**: You wake up to a $5 bill and a safe system. ✅

### What is a “tenant” in Sentinel?

In Sentinel, a **tenant** is a logical owner of LLM usage – for example a team, a customer, an internal tool, or an API key. Every request to `/chat` includes a `tenant_id`, and all metrics and policies are tracked per tenant.

This lets us:

- See exactly how much each tenant is spending.
- Define per-tenant limits and suspend only the misbehaving ones.
- Keep other tenants and the rest of the project running normally.

> GCP budgets and card limits protect you at the project or billing-account level.
> Sentinel protects you per-tenant, in near real time.

### How does Sentinel save money vs just using GCP budgets?

Cloud providers and credit cards already offer budget controls, but they work at a **coarse level**:

- A GCP budget watches spend for an entire project or billing account.
- A card limit can stop *all* charges when you hit a threshold.
- Alerts often arrive after money has already been spent, and the typical reaction is to throttle or shut down the whole project.

Sentinel adds a finer-grained, **application-level safety net**:

- Every LLM request is tagged with a `tenant_id` and emits `sentinel.llm.cost_usd{tenant:<id>}` to Datadog.
- Datadog monitors can watch spend per tenant in near real time (e.g. “if tenant-demo spends more than $2 in 5 minutes, alert”).
- When a monitor fires, Datadog calls the Sentinel Remediator, which marks just that tenant as **SUSPENDED**.
- The Gateway immediately returns HTTP 403 for that tenant, while all other tenants keep working.

In other words:

- **GCP budgets / card limits** protect you from blowing up the entire project’s bill.
- **Sentinel** protects you from one bad script or noisy tenant by isolating and cutting them off quickly, without taking down everyone else.

## Live Demo

When the demo is live, you can try Sentinel here:

- **Gateway UI (chat)**: https://sentinel-gateway-rlrzbv6piq-uc.a.run.app/ui
- **Remediator Health**: https://sentinel-remediator-rlrzbv6piq-uc.a.run.app/health

> **Note**: These are live links to the Hackathon deployment. You can test the full self-healing flow here!

## Setup

### Prerequisites
- Python 3.11+
- Google Cloud SDK (`gcloud`)
- Docker (optional, for local container testing)
- Datadog Agent (for Day 2 observability)

### Day 2 - Datadog Observability

New environment variables are available to configure Datadog:

| Variable | Description | Default |
|----------|-------------|---------|
| `DD_SERVICE` | Service name in Datadog | `sentinel-gateway` |
| `DD_ENV` | Environment (dev, prod) | `dev` |
| `DD_VERSION` | App version | `0.1.0` |
| `DATADOG_STATSD_HOST` | Host for StatsD metrics | `127.0.0.1` |
| `DATADOG_ENABLED` | Enable/Disable metrics | `true` |

#### Local Verification with Datadog (Mac Native Agent)

1. **Ensure Datadog Agent is Running**:
   The Agent should be running in the background after installation. You can check its status:
   ```bash
   datadog-agent status
   ```

2. **Run App**:
   Since the Agent is running natively on your Mac, it listens on `localhost` by default.
   ```bash
   export DD_AGENT_HOST=localhost
   export DATADOG_STATSD_HOST=localhost
   uvicorn app.main:app --reload
   ```

3. **Verify**:
   - **Logs**: Check console for JSON logs with `[REDACTED_EMAIL]` masking.
   - **Traces**: Go to Datadog APM -> Services -> `sentinel-gateway`.
   - **Metrics**: Query `sentinel.llm.latency_ms` in Metric Explorer.

### 1. Configure GCP
Run the included setup script to set your project and enable APIs:

```bash
chmod +x setup_gcp.sh
```

### 2. Local Development

1. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Set Environment Variables:
   ```bash
   export GCP_PROJECT_ID=your-gcp-project-id
   export GCP_LOCATION=us-central1
   # Optional
   # export GEMINI_MODEL_ID=gemini-1.5-flash
   ```

## Running Automated Checks

### Unit Tests
Run the pytest suite to verify logic in isolation (no running server required):
```bash
python -m pytest
```

### Smoke Tests
Run the smoke check script against a running local instance:
```bash
# Ensure server is running
uvicorn app.main:app --reload

# Run smoke checks
python scripts/run_smoke_checks.py
```
## Day 3: Self-Healing with Remediator

### 1. New Environment Variables
- `SENTINEL_WEBHOOK_SECRET`: Secret key for validating Datadog webhooks (default: `supersecret123`).

### 2. Running the Services
You need to run both the Gateway and the Remediator service.

**Terminal 1: Gateway**
```bash
uvicorn app.main:app --reload --port 8000
```

**Terminal 2: Remediator**
```bash
uvicorn remediator.main:app --reload --port 8100
```

### 3. Simulating Remediation
You can simulate Datadog alerts to test the self-healing logic without waiting for real metrics.

1. **Send a Chat Request** (Success):
   ```bash
   curl -X POST http://localhost:8000/chat \
     -H "Content-Type: application/json" \
     -d '{"message": "Hello", "tenant_id": "tenant-demo"}'
   ```

2. **Simulate Cost Spike** (Triggers Remediation):
   ```bash
   curl -X POST http://localhost:8100/simulate-remediation \
     -H "Content-Type: application/json" \
     -d '{"tenant_id": "tenant-demo", "scenario": "cost_spike"}'
   ```
   *Response should indicate `set_status:SUSPENDED`.*

3. **Send Chat Request Again** (Blocked):
   ```bash
   curl -X POST http://localhost:8000/chat \
     -H "Content-Type: application/json" \
     -d '{"message": "Hello", "tenant_id": "tenant-demo"}'
   ```
   *Response should be 403 Forbidden.*

### 4. Datadog Webhook Configuration
- **URL**: `http://<your-remediator-url>/datadog-webhook`
- **Headers**: `X-SENTINEL-SECRET: supersecret123`
- **Payload**: Standard Datadog JSON payload.

## Day 4: Real Gemini Integration & Cost Tracking

### 1. Environment Variables
To enable real Gemini calls (incurring costs), set:
```bash
export USE_MOCK_LLM=false
export GCP_PROJECT_ID=your-gcp-project-id
export GCP_LOCATION=us-central1
export GEMINI_MODEL_ID=gemini-1.5-flash
```

### 2. Pricing Configuration
Cost estimation uses the following default constants (per 1M tokens):
- Input: $1.25
- Output: $5.00
Override via `GEMINI_PRICE_INPUT_PER_1M_TOKENS` and `GEMINI_PRICE_OUTPUT_PER_1M_TOKENS`.

### 3. Datadog Observability
New metrics and tags are available:
- **Metrics**:
  - `sentinel.llm.latency_ms`
  - `sentinel.llm.tokens_input`
  - `sentinel.llm.tokens_output`
  - `sentinel.llm.cost_usd`
- **Tags**: `tenant:<id>`, `model:<id>`

### 4. Running in Real Mode
Ensure you have Google Cloud credentials configured:
```bash
gcloud auth application-default login
```
Then restart the Gateway with `USE_MOCK_LLM=false`.

4. Run the server:
   ```bash
   uvicorn app.main:app --reload
   ```

5. Test:
   ```bash
   # Health
   curl http://localhost:8000/health

   # Chat
   curl -X POST http://localhost:8000/chat \
     -H "Content-Type: application/json" \
     -d '{"message": "Hello Gemini!", "tenant_id": "tenant-123"}'
   ```



## TODOs for Day 2
- [ ] Integrate Datadog tracing and metrics.
- [ ] Connect to real tenant store.
### 4. UI & Mode Testing
Run automated tests for the Web UI and mode behavior:
```bash
pytest tests/test_ui_and_modes.py -q
```

Run a quick smoke check for the UI (requires Gateway running):
```bash
python scripts/run_ui_smoke_check.py
```
## Cloud Run Deployment

### 1. Prerequisites
- Google Cloud SDK (`gcloud`) installed and authenticated.
- A GCP Project with billing enabled.
- Datadog API Key (optional, for observability).

### 2. Environment Variables
Set the following variables in your terminal:
```bash
export GCP_PROJECT_ID=<your-project-id>
export GCP_REGION=us-central1

# Datadog (Optional)
export DD_API_KEY=<your-datadog-api-key>
export DD_SITE=us5.datadoghq.com
export DD_ENV=prod

# Configuration
export USE_MOCK_LLM=false
export GEMINI_MODEL_ID=gemini-1.5-flash
export SENTINEL_WEBHOOK_SECRET=super-secret-value
```

### 3. Deploy
Run the deployment script:
```bash
bash scripts/deploy_cloud_run.sh
```
This will build and deploy both the Gateway and Remediator services.

### 4. Verify Deployment
- **Gateway UI**: Visit the printed Gateway URL + `/ui` (e.g., `https://sentinel-gateway-xyz.a.run.app/ui`).
- **Health Checks**: Verify `/health` on both services.

### 5. Datadog Webhook Integration
To enable self-healing in the cloud:
1.  **Create Webhook**: In Datadog Integrations, add a Webhook pointing to `<REMEDIATOR_URL>/datadog-webhook`.
    -   Header: `X-SENTINEL-SECRET: <your-secret>`
2.  **Create Monitor**: Set up a metric monitor (e.g., on `sentinel.llm.cost_usd`) to trigger the webhook on alert.
    -   Message: `@webhook-sentinel-remediator`

When the monitor triggers, the Remediator will suspend the tenant, and the Gateway will enforce the block.

## State Management & Troubleshooting

**Important**: Tenant state (ACTIVE/SUSPENDED) is persisted in a **Google Cloud Storage (GCS)** bucket to ensure consistency between the Gateway and Remediator services.

*   **Persistence**: If you suspend a tenant (e.g., `tenant-demo`) during a test, it will **remain suspended** even if you redeploy the services.
*   **Resetting State**: To unblock a tenant, you must manually update the `tenants.json` file in your GCS bucket (`<project-id>-sentinel-state`) or use the Remediator's logic to unsuspend it (if implemented).
*   **Quick Fix**: For a fresh demo, you can delete the `tenants.json` file from the bucket, and the system will recreate it with default settings.
