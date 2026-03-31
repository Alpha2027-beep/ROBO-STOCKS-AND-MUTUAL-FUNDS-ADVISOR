from pymongo import MongoClient, ASCENDING, DESCENDING
from dotenv import load_dotenv
import os

load_dotenv()
MONGO_URI = os.getenv("MONGO_URI")
if not MONGO_URI:
    # Do not raise here so devs can run the app without a configured DB for UI checks
    MONGO_URI = None

# Create client with a short server selection timeout so startup doesn't hang
if MONGO_URI:
    try:
        client = MongoClient(
            MONGO_URI,
            serverSelectionTimeoutMS=10000,
            connectTimeoutMS=10000,
            retryWrites=True,
            w='majority'
        )
        
        # Test the connection
        client.admin.command('ping')
        print("✓ MongoDB connection successful!")
        db = client["dreamwealth"]
            
    except Exception as e:
        print(f"✗ MongoDB connection failed: {str(e)[:150]}")
        print("Continuing without database access...")
        print("Note: App will work without database - data won't be saved")
        client = None
        db = None
else:
    client = None
    db = None

# Core collections
if db is not None:
    users = db["users"]
    user_plans = db["user_plans"]
else:
    # Fallback placeholders when DB is not configured/available
    users = None
    user_plans = None

# Financial assets
if db is not None:
    financial_assets_snapshots = db["financial_assets_snapshots"]
    equity_prices = db["equity_prices"]
    gold_prices = db["gold_prices"]
    debt_prices = db["debt_prices"]
else:
    financial_assets_snapshots = None
    equity_prices = None
    gold_prices = None
    debt_prices = None

# Managed portfolios
if db is not None:
    managed_portfolios = db["managed_portfolios"]
    mf_nav_series = db["mf_nav_series"]
else:
    managed_portfolios = None
    mf_nav_series = None

# Indexes (idempotent)
try:
    if users is not None:
        users.create_index([("email", ASCENDING)], unique=True, sparse=True)
    if user_plans is not None:
        user_plans.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])

    if equity_prices is not None:
        equity_prices.create_index([("date", ASCENDING)], unique=True)
    if gold_prices is not None:
        gold_prices.create_index([("date", ASCENDING)], unique=True)
    if debt_prices is not None:
        debt_prices.create_index([("date", ASCENDING)], unique=True)

    if managed_portfolios is not None:
        managed_portfolios.create_index([("scheme_code", ASCENDING)], unique=True)
    if mf_nav_series is not None:
        mf_nav_series.create_index([("scheme_code", ASCENDING), ("date", ASCENDING)], unique=True)
    if financial_assets_snapshots is not None:
        financial_assets_snapshots.create_index([("as_of", DESCENDING)])
except Exception as _err:
    # If the DB is unreachable or indexes fail, print a short warning and continue.
    # This prevents the Flask app from hanging at startup when Mongo is not available.
    print("Warning: MongoDB not available or index creation failed. Continuing without DB access.")
