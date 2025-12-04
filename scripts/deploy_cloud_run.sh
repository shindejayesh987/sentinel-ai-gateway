#!/usr/bin/env bash
set -euo pipefail

# --- Configuration ---
GCP_REGION="${GCP_REGION:-us-central1}"

# --- Validation ---
if [ -z "${GCP_PROJECT_ID:-}" ]; then
    echo "❌ Error: GCP_PROJECT_ID is not set."
    echo "Usage: export GCP_PROJECT_ID=<your-project-id>; bash scripts/deploy_cloud_run.sh"
    exit 1
fi

echo "🚀 Starting deployment to Google Cloud Run..."
echo "   Project: $GCP_PROJECT_ID"
echo "   Region:  $GCP_REGION"

# --- Setup ---
echo "🔧 Configuring gcloud..."
gcloud config set project "$GCP_PROJECT_ID"

echo "🔌 Enabling required services..."
gcloud services enable run.googleapis.com cloudbuild.googleapis.com

# --- Deploy Gateway ---
echo "📦 Building Sentinel Gateway..."
GATEWAY_IMAGE="gcr.io/${GCP_PROJECT_ID}/sentinel-gateway"
gcloud builds submit --tag "$GATEWAY_IMAGE" .

echo "🚀 Deploying Sentinel Gateway..."
gcloud run deploy sentinel-gateway \
  --image "$GATEWAY_IMAGE" \
  --platform managed \
  --region "$GCP_REGION" \
  --allow-unauthenticated \
  --set-env-vars GCP_PROJECT_ID="$GCP_PROJECT_ID",GCP_LOCATION=us-central1 \
  --set-env-vars GEMINI_MODEL_ID="${GEMINI_MODEL_ID:-gemini-1.5-flash}" \
  --set-env-vars USE_MOCK_LLM="${USE_MOCK_LLM:-false}" \
  --set-env-vars DD_SERVICE=sentinel-gateway,DD_ENV="${DD_ENV:-prod}",DD_VERSION="${DD_VERSION:-1.0.0}",DD_SITE="${DD_SITE:-us5.datadoghq.com}" \
  --set-env-vars DD_API_KEY="${DD_API_KEY:-}" \
  --quiet

GATEWAY_URL=$(gcloud run services describe sentinel-gateway --platform managed --region "$GCP_REGION" --format 'value(status.url)')

# --- Deploy Remediator ---
echo "📦 Building Sentinel Remediator..."
REMEDIATOR_IMAGE="gcr.io/${GCP_PROJECT_ID}/sentinel-remediator"
gcloud builds submit . --config cloudbuild.remediator.yaml --substitutions _IMAGE="$REMEDIATOR_IMAGE"

echo "🚀 Deploying Sentinel Remediator..."
gcloud run deploy sentinel-remediator \
  --image "$REMEDIATOR_IMAGE" \
  --platform managed \
  --region "$GCP_REGION" \
  --allow-unauthenticated \
  --set-env-vars SENTINEL_WEBHOOK_SECRET="${SENTINEL_WEBHOOK_SECRET:-your-sentinel-webhook-secret}" \
  --quiet

REMEDIATOR_URL=$(gcloud run services describe sentinel-remediator --platform managed --region "$GCP_REGION" --format 'value(status.url)')

# --- Summary ---
echo
echo "✅ Deployment Complete!"
echo "---------------------------------------------------"
echo "🌐 Sentinel Gateway:    ${GATEWAY_URL}"
echo "   - UI:                ${GATEWAY_URL}/ui"
echo "   - Health:            ${GATEWAY_URL}/health"
echo
echo "🌐 Sentinel Remediator: ${REMEDIATOR_URL}"
echo "   - Webhook Target:    ${REMEDIATOR_URL}/datadog-webhook"
echo "---------------------------------------------------"
