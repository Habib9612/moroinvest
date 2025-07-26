import asyncio
import os
from dotenv import load_dotenv
import motor.motor_asyncio
from datetime import datetime

# Load environment variables
load_dotenv()

# MongoDB connection
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017/moroinvest")
client = motor.motor_asyncio.AsyncIOMotorClient(MONGO_URL)
db = client.moroinvest

async def seed_crypto_securities():
    """Seed additional crypto securities to the database"""
    
    # Additional crypto securities
    crypto_securities = [
        {"ticker": "SOL", "name": "Solana", "sector": "Cryptocurrency", "asset_type": "crypto"},
        {"ticker": "AVAX", "name": "Avalanche", "sector": "Cryptocurrency", "asset_type": "crypto"},
        {"ticker": "MATIC", "name": "Polygon", "sector": "Cryptocurrency", "asset_type": "crypto"},
        {"ticker": "UNI", "name": "Uniswap", "sector": "Cryptocurrency", "asset_type": "crypto"},
        {"ticker": "ATOM", "name": "Cosmos", "sector": "Cryptocurrency", "asset_type": "crypto"},
        {"ticker": "LTC", "name": "Litecoin", "sector": "Cryptocurrency", "asset_type": "crypto"},
        {"ticker": "BCH", "name": "Bitcoin Cash", "sector": "Cryptocurrency", "asset_type": "crypto"},
        {"ticker": "XRP", "name": "Ripple", "sector": "Cryptocurrency", "asset_type": "crypto"},
        {"ticker": "DOGE", "name": "Dogecoin", "sector": "Cryptocurrency", "asset_type": "crypto"},
        {"ticker": "SHIB", "name": "Shiba Inu", "sector": "Cryptocurrency", "asset_type": "crypto"},
    ]
    
    # Add additional stocks
    additional_stocks = [
        {"ticker": "PLTR", "name": "Palantir Technologies", "sector": "Technology", "asset_type": "stock"},
        {"ticker": "AMD", "name": "Advanced Micro Devices", "sector": "Technology", "asset_type": "stock"},
        {"ticker": "INTC", "name": "Intel Corporation", "sector": "Technology", "asset_type": "stock"},
        {"ticker": "CRM", "name": "Salesforce Inc", "sector": "Technology", "asset_type": "stock"},
        {"ticker": "ORCL", "name": "Oracle Corporation", "sector": "Technology", "asset_type": "stock"},
        {"ticker": "BABA", "name": "Alibaba Group", "sector": "Technology", "asset_type": "stock"},
        {"ticker": "JNJ", "name": "Johnson & Johnson", "sector": "Healthcare", "asset_type": "stock"},
        {"ticker": "PFE", "name": "Pfizer Inc", "sector": "Healthcare", "asset_type": "stock"},
        {"ticker": "JPM", "name": "JPMorgan Chase", "sector": "Financial Services", "asset_type": "stock"},
        {"ticker": "V", "name": "Visa Inc", "sector": "Financial Services", "asset_type": "stock"},
    ]
    
    # Add ETFs
    etfs = [
        {"ticker": "IVV", "name": "iShares Core S&P 500 ETF", "sector": "ETF", "asset_type": "etf"},
        {"ticker": "VTI", "name": "Vanguard Total Stock Market ETF", "sector": "ETF", "asset_type": "etf"},
        {"ticker": "ARKK", "name": "ARK Innovation ETF", "sector": "ETF", "asset_type": "etf"},
        {"ticker": "TQQQ", "name": "ProShares UltraPro QQQ", "sector": "ETF", "asset_type": "etf"},
        {"ticker": "SPXL", "name": "Direxion Daily S&P 500 Bull 3X", "sector": "ETF", "asset_type": "etf"},
    ]
    
    # Combine all securities
    all_securities = crypto_securities + additional_stocks + etfs
    
    # Add created_at and updated_at timestamps
    for security in all_securities:
        security['created_at'] = datetime.utcnow()
        security['updated_at'] = datetime.utcnow()
    
    # Insert securities that don't already exist
    inserted_count = 0
    for security in all_securities:
        existing = await db.securities.find_one({"ticker": security["ticker"]})
        if not existing:
            await db.securities.insert_one(security)
            inserted_count += 1
            print(f"Inserted: {security['ticker']} - {security['name']}")
        else:
            print(f"Already exists: {security['ticker']} - {security['name']}")
    
    print(f"\nSeeding completed! Inserted {inserted_count} new securities.")

if __name__ == "__main__":
    asyncio.run(seed_crypto_securities())