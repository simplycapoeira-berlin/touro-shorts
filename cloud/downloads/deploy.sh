#!/usr/bin/env bash
# One-time setup (safe to re-run): private bucket, a service account that may only read it and sign
# links, and the download function. Run on a computer where gcloud is signed in:
#   cloud/downloads/deploy.sh <gcp-project> <bucket> [region]
# Keep the printed ACCESS_KEY: re-running with ACCESS_KEY=<key> keeps the same one.
set -euo pipefail
PROJECT=$1 BUCKET=$2 REGION=${3:-europe-west3}
SA="touro-downloads@$PROJECT.iam.gserviceaccount.com"
KEY=${ACCESS_KEY:-$(openssl rand -hex 16)}
gcloud config set project "$PROJECT" >/dev/null
gcloud services enable run.googleapis.com cloudfunctions.googleapis.com cloudbuild.googleapis.com \
  artifactregistry.googleapis.com iamcredentials.googleapis.com storage.googleapis.com
gcloud storage buckets describe "gs://$BUCKET" >/dev/null 2>&1 ||
  gcloud storage buckets create "gs://$BUCKET" --location="$REGION" --uniform-bucket-level-access --public-access-prevention
gcloud iam service-accounts describe "$SA" >/dev/null 2>&1 ||
  gcloud iam service-accounts create touro-downloads --display-name="Touro Shorts downloads"
gcloud storage buckets add-iam-policy-binding "gs://$BUCKET" --member="serviceAccount:$SA" \
  --role=roles/storage.objectViewer >/dev/null
gcloud iam service-accounts add-iam-policy-binding "$SA" --member="serviceAccount:$SA" \
  --role=roles/iam.serviceAccountTokenCreator >/dev/null  # signs download links without a key file
gcloud functions deploy touro-downloads --gen2 --runtime=python313 --region="$REGION" \
  --source="$(dirname "$0")" --entry-point=downloads --trigger-http --allow-unauthenticated \
  --service-account="$SA" --memory=256Mi --set-env-vars="BUCKET=$BUCKET,ACCESS_KEY=$KEY"
echo "URL=$(gcloud functions describe touro-downloads --region="$REGION" --format='value(serviceConfig.uri)')"
echo "ACCESS_KEY=$KEY"
