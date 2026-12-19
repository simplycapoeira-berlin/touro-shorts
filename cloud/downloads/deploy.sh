#!/usr/bin/env bash
# One-time setup (safe to re-run): the private bronze, silver and gold buckets, a service account
# that may only read gold and sign links, and the download function. Run where gcloud is signed in:
#   cloud/downloads/deploy.sh <gcp-project> <bucket-prefix> [region]
# Keep the printed ACCESS_KEY: re-running with ACCESS_KEY=<key> keeps the same one.
set -euo pipefail
PROJECT=$1 PREFIX=$2 REGION=${3:-europe-west3} BUCKET="$2-gold"
SA="touro-downloads@$PROJECT.iam.gserviceaccount.com"
KEY=${ACCESS_KEY:-$(openssl rand -hex 16)}
gcloud config set project "$PROJECT" >/dev/null
gcloud services enable run.googleapis.com cloudfunctions.googleapis.com cloudbuild.googleapis.com \
  artifactregistry.googleapis.com iamcredentials.googleapis.com storage.googleapis.com
for LAYER in bronze silver gold; do
  gcloud storage buckets describe "gs://$PREFIX-$LAYER" >/dev/null 2>&1 ||
    gcloud storage buckets create "gs://$PREFIX-$LAYER" --location="$REGION" \
      --uniform-bucket-level-access --public-access-prevention
done
gcloud iam service-accounts describe "$SA" >/dev/null 2>&1 ||
  gcloud iam service-accounts create touro-downloads --display-name="Touro Shorts downloads"
gcloud storage buckets add-iam-policy-binding "gs://$BUCKET" --member="serviceAccount:$SA" \
  --role=roles/storage.objectViewer >/dev/null  # gold only: bronze and silver stay with the studio
gcloud iam service-accounts add-iam-policy-binding "$SA" --member="serviceAccount:$SA" \
  --role=roles/iam.serviceAccountTokenCreator >/dev/null  # signs download links without a key file
gcloud functions deploy touro-downloads --gen2 --runtime=python313 --region="$REGION" \
  --source="$(dirname "$0")" --entry-point=downloads --trigger-http --allow-unauthenticated \
  --service-account="$SA" --memory=256Mi --set-env-vars="BUCKET=$BUCKET,ACCESS_KEY=$KEY"
echo "URL=$(gcloud functions describe touro-downloads --region="$REGION" --format='value(serviceConfig.uri)')"
echo "ACCESS_KEY=$KEY"
echo "TOURO_BUCKETS=$PREFIX  # for the studio: export it where touro-shorts push/promote run"
