#!/usr/bin/env bash
# Interactive GCP project + dataset setup for WicketWise.
# Run: bash scripts/gcp_setup.sh
set -euo pipefail

PROJECT_ID="${1:-wicketwise-demo}"
DATASET="${2:-cricket}"
LOCATION="${3:-US}"

echo "=== WicketWise GCP Setup ==="
echo "  Project ID : $PROJECT_ID"
echo "  Dataset    : $DATASET"
echo "  Location   : $LOCATION"
echo ""

# 1. Check gcloud is installed
if ! command -v gcloud &>/dev/null; then
  echo "ERROR: gcloud CLI not found. Install from https://cloud.google.com/sdk/docs/install"
  exit 1
fi

# 2. Authenticate / confirm active account
echo "--- Step 1: Authenticate ---"
ACCOUNT=$(gcloud auth list --filter=status:ACTIVE --format="value(account)" 2>/dev/null || true)
if [ -z "$ACCOUNT" ]; then
  echo "No active account. Running gcloud auth login ..."
  gcloud auth login
  ACCOUNT=$(gcloud auth list --filter=status:ACTIVE --format="value(account)")
fi
echo "Active account: $ACCOUNT"
echo ""

# 3. Create project (or skip if it exists)
echo "--- Step 2: Create project ---"
if gcloud projects describe "$PROJECT_ID" &>/dev/null; then
  echo "Project '$PROJECT_ID' already exists, skipping creation."
else
  gcloud projects create "$PROJECT_ID" --name="WicketWise Demo"
  echo "Project '$PROJECT_ID' created."
fi
gcloud config set project "$PROJECT_ID"
echo ""

# 4. Billing — must be linked manually
echo "--- Step 3: Link billing ---"
echo "Billing cannot be linked automatically."
echo "Please go to: https://console.cloud.google.com/billing/linkedaccount?project=$PROJECT_ID"
echo ""
read -rp "Press Enter once billing is linked ..."
echo ""

# 5. Enable BigQuery API
echo "--- Step 4: Enable BigQuery API ---"
gcloud services enable bigquery.googleapis.com --project="$PROJECT_ID"
echo "BigQuery API enabled."
echo ""

# 6. Create dataset
echo "--- Step 5: Create dataset ---"
if bq --project_id="$PROJECT_ID" show "$DATASET" &>/dev/null; then
  echo "Dataset '$DATASET' already exists, skipping."
else
  bq --project_id="$PROJECT_ID" mk --location="$LOCATION" --dataset "$DATASET"
  echo "Dataset '$DATASET' created in $LOCATION."
fi
echo ""

# 7. Application Default Credentials for local development
echo "--- Step 6: Set up Application Default Credentials ---"
gcloud auth application-default login
echo ""

# 8. Print env vars
echo "=== Setup complete ==="
echo ""
echo "Add these to your environment (or .env file):"
echo ""
echo "  export GOOGLE_CLOUD_PROJECT=$PROJECT_ID"
echo "  export BIGQUERY_DATASET=$DATASET"
echo ""
echo "Next: run 'uv run python scripts/seed_bq.py' to create tables and load data."
