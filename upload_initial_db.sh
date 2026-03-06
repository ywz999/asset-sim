#!/bin/bash

# Script to upload the initial database to S3
# Run this once before deploying the Lambda function

BUCKET_NAME="stock-portfolio-db"
DB_FILE="sa_growth_stocks.db"

echo "Uploading $DB_FILE to S3 bucket: $BUCKET_NAME"

# Check if database file exists
if [ ! -f "$DB_FILE" ]; then
    echo "Error: Database file $DB_FILE not found!"
    exit 1
fi

# Upload to S3
aws s3 cp "$DB_FILE" "s3://$BUCKET_NAME/$DB_FILE"

if [ $? -eq 0 ]; then
    echo "Successfully uploaded database to S3"
else
    echo "Failed to upload database"
    exit 1
fi
