#!/bin/bash

# Deployment script for the Lambda function using AWS SAM

set -e

STACK_NAME="stock-portfolio-stack"
S3_BUCKET="stock-portfolio-db"
REGION="us-west-2"  # Change to your preferred region

echo "========================================="
echo "Deploying Daily Stock Portfolio Update"
echo "========================================="

# Check if AWS CLI is installed
if ! command -v aws &> /dev/null; then
    echo "Error: AWS CLI is not installed. Please install it first."
    exit 1
fi

# Check if SAM CLI is installed
if ! command -v sam &> /dev/null; then
    echo "Error: AWS SAM CLI is not installed. Please install it first."
    echo "Visit: https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html"
    exit 1
fi

echo ""
echo "Step 1: Building SAM application..."
sam build

echo ""
echo "Step 2: Deploying to AWS..."
sam deploy \
    --stack-name "$STACK_NAME" \
    --region "$REGION" \
    --capabilities CAPABILITY_IAM \
    --parameter-overrides S3BucketName="$S3_BUCKET" \
    --resolve-s3

echo ""
echo "========================================="
echo "Deployment Complete!"
echo "========================================="
echo ""
echo "Next steps:"
echo "1. Upload your database to S3:"
echo "   ./upload_initial_db.sh"
echo ""
echo "2. Test the Lambda function:"
echo "   aws lambda invoke --function-name daily-stock-portfolio-update --region $REGION output.json"
echo ""
echo "3. View logs:"
echo "   aws logs tail /aws/lambda/daily-stock-portfolio-update --follow --region $REGION"
echo ""
