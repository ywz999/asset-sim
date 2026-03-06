import json
import boto3
import os
from datetime import datetime
from get_tickers import get_screened_tickers
from database import FinanceDbConnector
from get_stock_price import get_stock_price

# S3 configuration
S3_BUCKET = os.environ.get('S3_BUCKET_NAME')
DB_FILE = 'sa_growth_stocks.db'
LOCAL_DB_PATH = f'/tmp/{DB_FILE}'

# Default user ID for the lambda (can be overridden by env var)
TARGET_USER_ID = os.environ.get('TARGET_USER_ID', 'demo-user')

s3_client = boto3.client('s3')

def download_db_from_s3():
    """Download the SQLite database from S3 to Lambda's /tmp directory"""
    try:
        s3_client.download_file(S3_BUCKET, DB_FILE, LOCAL_DB_PATH)
        print(f"Downloaded database from s3://{S3_BUCKET}/{DB_FILE}")
    except s3_client.exceptions.NoSuchKey:
        print("Database not found in S3, will create new one")
    except Exception as e:
        print(f"Error downloading database: {e}")
        raise

def upload_db_to_s3():
    """Upload the SQLite database from /tmp back to S3"""
    try:
        s3_client.upload_file(LOCAL_DB_PATH, S3_BUCKET, DB_FILE)
        print(f"Uploaded database to s3://{S3_BUCKET}/{DB_FILE}")
    except Exception as e:
        print(f"Error uploading database: {e}")
        raise

def run_daily_update():
    """Main logic for daily portfolio update"""
    today = datetime.now().strftime("%Y-%m-%d")

    # Open database using FinanceDbConnector
    db = FinanceDbConnector(LOCAL_DB_PATH)

    # Get current assets
    assets = db.get_assets(TARGET_USER_ID)
    
    current_total_value = 0.0
    old_tickers = set()

    for asset in assets:
        if asset['type'] in ['stock', 'cash']:
            current_total_value += asset['value']
            if asset['type'] == 'stock':
                old_tickers.add(asset['name'])

    if current_total_value == 0:
        print("No assets found or total value is 0.")
        db.close()
        return {
            'status': 'error',
            'message': 'No assets found for user'
        }

    print(f"Total Book Value as of {today}: {current_total_value}")

    # Get the latest best stocks
    new_tickers = get_screened_tickers()
    if not new_tickers:
        print("No tickers retrieved from screener.")
        new_tickers = set(['SBIL'])

    # Get prices
    all_tickers = new_tickers | old_tickers
    prices = get_stock_price(list(all_tickers))

    # Calculate market value
    current_market_value = 0.0
    for asset in assets:
        if asset['type'] == 'cash':
            current_market_value += asset['value']
        elif asset['type'] == 'stock':
            price = prices.get(asset['name'], 0)
            meta = json.loads(asset['metadata']) if asset['metadata'] else {}
            shares = meta.get('shares', 0)
            current_market_value += shares * price

    print(f"Total Market Value as of {today}: {current_market_value}")

    # Rebalance
    db.delete_assets_by_type(TARGET_USER_ID, 'stock')
    db.delete_assets_by_type(TARGET_USER_ID, 'cash')

    num = len(new_tickers)
    equal_investment = current_market_value / num
    cash = current_market_value
    
    for t in new_tickers:
        price = prices.get(t, 0)
        if price > 0:
            shares = equal_investment // price
            cost = shares * price
            cash -= cost
            
            meta = json.dumps({"shares": shares, "price": price, "date_acquired": today})
            db.add_asset(TARGET_USER_ID, t, 'stock', cost, metadata=json.loads(meta))
            
    db.add_asset(TARGET_USER_ID, "USD", "cash", cash)

    # Close the connection
    db.close()

    print(f"Updated holdings stored for {today}.")

    return {
        'status': 'success',
        'date': today,
        'total_value': current_market_value,
        'new_tickers': list(new_tickers)
    }

def lambda_handler(event, context):
    """
    AWS Lambda handler function
    This is the entry point when Lambda is invoked
    """
    print(f"Lambda function invoked at {datetime.now()}")

    try:
        # Download database from S3
        download_db_from_s3()

        # Run the daily update
        result = run_daily_update()

        # Upload updated database back to S3
        upload_db_to_s3()

        return {
            'statusCode': 200,
            'body': json.dumps(result)
        }

    except Exception as e:
        print(f"Error in lambda_handler: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({
                'status': 'error',
                'message': str(e)
            })
        }
