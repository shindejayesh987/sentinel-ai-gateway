#!/bin/bash

# Setup script for Project Sentinel (GCP)
# Usage: ./setup_gcp.sh <PROJECT_ID> <REGION>

PROJECT_ID=$1
REGION=${2:-us-central1}

if [ -z "$PROJECT_ID" ]; then
  echo "Usage: ./setup_gcp.sh <PROJECT_ID> [REGION]"
  echo "Please provide your Google Cloud Project ID."
  exit 1
fi

echo "=================================================="
echo "Setting up GCP Project: $PROJECT_ID in $REGION"
echo "=================================================="

# 1. Set the project
echo "[1/3] Setting default project..."
gcloud config set project "$PROJECT_ID"

# 2. Enable Vertex AI API
echo "[2/3] Enabling Vertex AI API (aiplatform.googleapis.com)..."
gcloud services enable aiplatform.googleapis.com

# 3. Application Default Credentials (ADC)
echo "[3/3] Checking Application Default Credentials..."
if [ ! -f "$HOME/.config/gcloud/application_default_credentials.json" ]; then
    echo "ADC not found. Initiating login..."
    echo "Please follow the browser prompt to authenticate."
    gcloud auth application-default login
else
    echo "ADC already set up."
fi

echo "=================================================="
echo "Setup Complete!"
echo "You can now run the Sentinel Gateway locally."
echo "Export these variables before running the app:"
echo "export GCP_PROJECT_ID=$PROJECT_ID"
echo "export GCP_LOCATION=$REGION"
echo "=================================================="
