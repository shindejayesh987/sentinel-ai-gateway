# Sentinel Gateway Architecture

## Overview

Sentinel Gateway is an AI gateway designed for Google Cloud Run, leveraging Vertex AI (Gemini) for LLM capabilities. It incorporates a **Self-Healing Infrastructure** pattern using Datadog for observability and automated remediation.

The system is designed to detect anomalies (such as cost spikes) and automatically take action (such as suspending a tenant) without human intervention. It supports both a **Mock Mode** for testing/demos and a **Real Mode** using actual Gemini models.

## Key Components

*   **Sentinel Gateway (Cloud Run)**
    *   A FastAPI service that exposes endpoints for `/chat`, `/ui`, `/status`, and `/health`.
    *   It routes requests to Vertex AI (Gemini) based on the tenant's configuration.
    *   It emits distributed traces, logs, and custom metrics (cost, tokens, latency) to Datadog.

*   **Web UI**
    *   A simple single-page interface served by the Gateway at `/ui`.
    *   Allows users to simulate a tenant, send chat messages, and view responses.
    *   Displays a "Tenant Suspended" error banner when the gateway blocks a request.

*   **Tenant Store**
    *   A persistence layer that manages tenant state (`ACTIVE` vs `SUSPENDED`).
    *   Uses **Google Cloud Storage (GCS)** to share state between the Gateway and Remediator services.
    *   The Gateway checks this store on every `/chat` request to enforce policies.

*   **Remediator (Cloud Run)**
    *   A separate FastAPI service that listens for webhooks at `/datadog-webhook`.
    *   It receives alerts from Datadog (e.g., "Cost Spike Detected") and updates the Tenant Store to suspend the offending tenant.
    *   It also provides a `/simulate-remediation` endpoint to trigger this logic manually for demos.

*   **Vertex AI / Gemini**
    *   The upstream LLM provider.
    *   The Gateway uses the Google Cloud Vertex AI SDK to generate content.
    *   Access is managed via the Cloud Run Service Account.

*   **Datadog**
    *   The observability platform.
    *   Receives traces and metrics (e.g., `sentinel.llm.cost_usd`) from the Gateway.
    *   Runs monitors that trigger webhooks to the Remediator when thresholds are breached.

## Request Flow (Happy Path)

1.  **User** opens the Web UI and sends a message with a specific `tenant_id`.
2.  **Gateway** checks the Tenant Store. If the tenant is `ACTIVE`, it proceeds.
3.  **Gateway** sends the prompt to **Vertex AI (Gemini)** (or generates a mock response).
4.  **Gateway** logs the request and records metrics (tokens, cost, latency) to **Datadog**.
5.  **Gateway** returns the LLM response to the UI.
6.  **Datadog** visualizes the metrics on a dashboard.

## Self-Healing Flow (Cost Anomaly)

1.  **Gateway** continues to report cost metrics to Datadog for all tenants.
2.  **Datadog Monitor** detects that `sentinel.llm.cost_usd` for a specific tenant has exceeded the defined threshold.
3.  **Datadog** fires a webhook to the **Remediator** (`/datadog-webhook`).
4.  **Remediator** parses the payload, extracts the `tenant_id`, and updates the Tenant Store (in GCS) to set the status to `SUSPENDED`.
5.  On the next `/chat` request from that tenant, the **Gateway** sees the `SUSPENDED` status.
6.  **Gateway** rejects the request with a `403 Forbidden` error.
7.  **Result**: The cost spike is stopped automatically.

> **Note**: For demos, you can use the `/simulate-remediation` endpoint to trigger Step 4 directly without waiting for Datadog.

## Deployment Topology

Both the Gateway and Remediator are deployed as serverless containers on **Google Cloud Run (fully managed)**.

*   **Containers**: Built from `Dockerfile` (Gateway) and `remediator/Dockerfile` (Remediator).
*   **Identity**: Both services run under a dedicated Service Account that has permissions to invoke Vertex AI and read/write to the GCS state bucket.
*   **Configuration**: Environment variables control behavior (e.g., `USE_MOCK_LLM`, `GCP_PROJECT_ID`, `DD_API_KEY`).

## Local Development vs Cloud

*   **Local Development**:
    *   Run via `uvicorn`.
    *   Set `USE_MOCK_LLM=true` to test without GCP credentials.
    *   State is stored in a local `tenants.json` file.

*   **Cloud Mode**:
    *   Run on Cloud Run.
    *   Set `USE_MOCK_LLM=false` to use real Gemini models.
    *   State is stored in a shared GCS bucket to ensure consistency between services.
