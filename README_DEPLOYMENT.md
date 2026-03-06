# AWS Lambda Deployment Guide

This guide explains how to deploy your daily stock portfolio update script to AWS Lambda.

## Overview

Your `daily_run.py` script has been packaged for AWS Lambda deployment with:
- **Lambda Handler**: [lambda_handler.py](lambda_handler.py)
- **Database Storage**: S3 (the SQLite database is downloaded/uploaded each run)
- **Scheduling**: EventBridge (runs daily at 4:05 PM PST)
- **Infrastructure**: AWS SAM (Serverless Application Model)

## Architecture

1. **EventBridge** triggers Lambda at 4:05 PM PST daily
2. **Lambda** downloads the database from S3
3. **Lambda** runs your stock analysis and portfolio rebalancing
4. **Lambda** uploads the updated database back to S3
5. **CloudWatch Logs** stores execution logs (30-day retention)

## Important Notes

### Time Zone Configuration

The EventBridge schedule is configured for **4:05 PM PST**:
- The cron expression `cron(5 0 * * ? *)` runs at 00:05 UTC
- PST is UTC-8, so 00:05 UTC = 4:05 PM PST (previous day)
- **Note**: During Daylight Saving Time (PDT), you may need to adjust to `cron(5 1 * * ? *)`

### API Keys Security

**IMPORTANT**: Your API keys are currently hardcoded in the source files:
- [get_tickers.py](get_tickers.py:9) - Line 9
- [get_stock_price.py](get_stock_price.py:6) - Line 6

For production deployment, you should:
1. Move API keys to AWS Secrets Manager or SSM Parameter Store
2. Update the code to fetch them at runtime
3. Remove hardcoded keys from source files

## Prerequisites

1. **AWS Account** with appropriate permissions
2. **AWS CLI** installed and configured
   ```bash
   aws configure
   ```
3. **AWS SAM CLI** installed
   - Install: https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html
   - Verify: `sam --version`

## Deployment Steps

### Step 1: Install SAM CLI (if not already installed)

**macOS:**
```bash
brew install aws-sam-cli
```

**Linux/Windows:** Follow the [official guide](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)

### Step 2: Deploy the Infrastructure

Run the deployment script:
```bash
./deploy.sh
```

This will:
- Build the SAM application
- Create an S3 bucket for the database
- Deploy the Lambda function
- Set up the EventBridge schedule
- Configure CloudWatch logging

### Step 3: Upload Your Database

After deployment, upload your existing database to S3:
```bash
./upload_initial_db.sh
```

### Step 4: Test the Function

Test the Lambda function manually:
```bash
aws lambda invoke \
  --function-name daily-stock-portfolio-update \
  --region us-west-2 \
  output.json

cat output.json
```

### Step 5: Monitor Logs

View real-time logs:
```bash
aws logs tail /aws/lambda/daily-stock-portfolio-update --follow --region us-west-2
```

## Configuration

### Change the Schedule

Edit [template.yaml](template.yaml) and modify the `Schedule` parameter:

```yaml
Schedule: 'cron(5 0 * * ? *)'  # 4:05 PM PST
```

EventBridge cron format: `cron(minute hour day-of-month month day-of-week year)`

Examples:
- `cron(5 0 * * ? *)` - 4:05 PM PST daily
- `cron(0 1 * * ? *)` - 5:00 PM PST daily
- `cron(30 23 * * ? *)` - 3:30 PM PST daily

### Change the Region

Edit [deploy.sh](deploy.sh) and update:
```bash
REGION="us-west-2"  # Change to your preferred region
```

### Change the S3 Bucket Name

Edit [deploy.sh](deploy.sh) and [upload_initial_db.sh](upload_initial_db.sh):
```bash
S3_BUCKET="your-custom-bucket-name"
```

## File Structure

```
/Users/ywz/stock/
├── daily_run.py              # Original script
├── lambda_handler.py         # Lambda entry point (NEW)
├── get_tickers.py           # Stock screener API
├── get_stock_price.py       # Price fetching API
├── database.py              # SQLite database connector
├── requirements.txt         # Python dependencies (NEW)
├── template.yaml            # SAM/CloudFormation template (NEW)
├── deploy.sh                # Deployment script (NEW)
├── upload_initial_db.sh     # DB upload script (NEW)
└── sa_growth_stocks.db      # Your SQLite database
```

## Cost Estimates

**Approximate monthly costs:**
- Lambda: ~$0.20 (30 invocations × 5 seconds × 512MB)
- S3: ~$0.02 (storage + requests)
- CloudWatch Logs: ~$0.50 (depends on log volume)
- **Total: ~$0.72/month**

*Costs may vary based on execution time and data transfer*

## Troubleshooting

### Issue: "No previous holdings found"

**Solution:** Make sure you uploaded the database to S3:
```bash
./upload_initial_db.sh
```

### Issue: API rate limits or timeouts

**Solution:** Increase Lambda timeout in [template.yaml](template.yaml):
```yaml
Timeout: 600  # Increase from 300 to 600 seconds
```

### Issue: Database file not found

**Solution:** Verify S3 bucket and file:
```bash
aws s3 ls s3://stock-portfolio-db/
```

### Issue: Permission errors

**Solution:** The Lambda function needs S3 permissions (already configured in template.yaml via `S3CrudPolicy`)

## Updating the Code

After making changes to your Python files:

1. Redeploy:
   ```bash
   ./deploy.sh
   ```

2. Test:
   ```bash
   aws lambda invoke --function-name daily-stock-portfolio-update output.json
   ```

## Cleanup

To remove all AWS resources:

```bash
# Delete the CloudFormation stack
aws cloudformation delete-stack --stack-name stock-portfolio-stack --region us-west-2

# Delete the S3 bucket (after emptying it)
aws s3 rm s3://stock-portfolio-db --recursive
aws s3 rb s3://stock-portfolio-db
```

## Next Steps

1. **Secure API Keys**: Move to AWS Secrets Manager
2. **Add Monitoring**: Set up CloudWatch alarms for failures
3. **Add Notifications**: Configure SNS to email you daily results
4. **Add Error Handling**: Implement retry logic and better error messages
5. **Database Backups**: Enable S3 versioning (already configured)

## Support

For issues with:
- **AWS SAM**: https://github.com/aws/aws-sam-cli/issues
- **AWS Lambda**: https://docs.aws.amazon.com/lambda/
- **This deployment**: Check CloudWatch Logs for error details
