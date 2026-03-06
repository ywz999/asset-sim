#!/bin/bash

# GCP Deployment Script for Free Tier Optimization
# Uses Cloud Run (Web App) + Cloud Storage (DB Persistence) + Cloud Scheduler (Daily Job)

set -e

# --- CONFIGURATION ---
PROJECT_ID=$(gcloud config get-value project)
REGION="us-central1" # Low cost region
APP_NAME="stock-portfolio"
BUCKET_NAME="${PROJECT_ID}-stock-db"
DB_FILE="sa_growth_stocks.db"
IMAGE_URL="gcr.io/${PROJECT_ID}/${APP_NAME}"

echo "Deploying to Project: $PROJECT_ID in Region: $REGION"

# 1. Enable Required Services
echo "Enabling APIs..."
gcloud services enable run.googleapis.com \
    cloudbuild.googleapis.com \
    artifactregistry.googleapis.com \
    cloudscheduler.googleapis.com \
    compute.googleapis.com

# 2. Create Cloud Storage Bucket for Database (if not exists)
if ! gsutil ls -b "gs://${BUCKET_NAME}" > /dev/null 2>&1; then
    echo "Creating bucket gs://${BUCKET_NAME}..."
    gsutil mb -l ${REGION} "gs://${BUCKET_NAME}"
else
    echo "Bucket gs://${BUCKET_NAME} already exists."
fi

# 3. Upload Initial Database if missing
if ! gsutil ls "gs://${BUCKET_NAME}/${DB_FILE}" > /dev/null 2>&1; then
    echo "Uploading initial database..."
    if [ -f "${DB_FILE}" ]; then
        gsutil cp "${DB_FILE}" "gs://${BUCKET_NAME}/${DB_FILE}"
    else
        echo "Warning: Local ${DB_FILE} not found. App might start with empty DB."
    fi
fi

# 4. Build and Push Docker Image
echo "Building and Pushing Container Image..."
gcloud builds submit --tag "${IMAGE_URL}" .

# 5. Deploy Web App (Cloud Run Service)
# We mount the GCS bucket to /mnt/gcs so SQLite can read/write persistently
echo "Deploying Web App to Cloud Run..."
gcloud run deploy "${APP_NAME}-web" \
    --image "${IMAGE_URL}" \
    --region "${REGION}" \
    --platform managed \
    --allow-unauthenticated \
    --execution-environment gen2 \
    --add-volume name=db-volume,type=cloud-storage,bucket=${BUCKET_NAME} \
    --add-volume-mount volume=db-volume,mount-path=/mnt/gcs \
    --set-env-vars DB_FILE_PATH="/mnt/gcs/${DB_FILE}" \
    --port 8080

# 6. Deploy Daily Update Job (Cloud Run Job)
# Reuses the same image but runs the daily_run.py script
echo "Deploying Daily Update Job..."
gcloud run jobs deploy "${APP_NAME}-daily-job" \
    --image "${IMAGE_URL}" \
    --region "${REGION}" \
    --execution-environment gen2 \
    --add-volume name=db-volume,type=cloud-storage,bucket=${BUCKET_NAME} \
    --add-volume-mount volume=db-volume,mount-path=/mnt/gcs \
    --set-env-vars DB_FILE_PATH="/mnt/gcs/${DB_FILE}" \
    --command python \
    --args daily_run.py

# 7. Schedule the Job (Daily at 4:05 PM PST -> 00:05 UTC)
echo "Scheduling Daily Job..."
SERVICE_ACCOUNT=$(gcloud run jobs describe "${APP_NAME}-daily-job" --region ${REGION} --format 'value(template.spec.template.spec.serviceAccountName)')

# Create scheduler job if it doesn't exist, otherwise update it
if ! gcloud scheduler jobs describe "${APP_NAME}-scheduler" --location ${REGION} > /dev/null 2>&1; then
    gcloud scheduler jobs create http "${APP_NAME}-scheduler" \
        --location "${REGION}" \
        --schedule "5 0 * * *" \
        --uri "https://${REGION}-run.googleapis.com/apis/run.googleapis.com/v1/namespaces/${PROJECT_ID}/jobs/${APP_NAME}-daily-job:run" \
        --http-method POST \
        --oauth-service-account-email "${SERVICE_ACCOUNT}"
else
    echo "Scheduler job already exists."
fi

echo "========================================================"
echo "Deployment Complete!"
echo "Web App URL: $(gcloud run services describe ${APP_NAME}-web --region ${REGION} --format 'value(status.url)')"
echo "Database Bucket: gs://${BUCKET_NAME}"
echo "========================================================"