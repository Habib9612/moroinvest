import asyncio
import os
from dotenv import load_dotenv
import motor.motor_asyncio
from datetime import datetime, timedelta
import random

# Load environment variables
load_dotenv()

# MongoDB connection
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017/moroinvest")
client = motor.motor_asyncio.AsyncIOMotorClient(MONGO_URL)
db = client.moroinvest

async def seed_price_data():
    """Seed sample price data for testing technical analysis"""
    
    # Sample tickers to add price data for
    tickers = ["AAPL", "MSFT", "GOOGL", "TSLA", "BTC", "ETH"]
    
    # Base prices
    base_prices = {
        "AAPL": 180.0,
        "MSFT": 380.0,
        "GOOGL": 140.0,
        "TSLA": 250.0,
        "BTC": 45000.0,
        "ETH": 3200.0
    }
    
    # Generate 200 days of price data for each ticker
    for ticker in tickers:
        print(f"Generating price data for {ticker}...")
        
        base_price = base_prices[ticker]
        current_price = base_price
        
        for i in range(200):
            # Generate realistic price movement
            change_percent = random.uniform(-0.05, 0.05)  # ±5% daily change
            current_price *= (1 + change_percent)
            
            # Date going backwards from today
            date = datetime.utcnow() - timedelta(days=200 - i)
            
            price_doc = {
                "ticker": ticker,
                "price": current_price,
                "date": date,
                "currency": "USD",
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            }
            
            # Insert price data
            await db.price_history.insert_one(price_doc)
        
        print(f"✅ Generated 200 price points for {ticker}")
    
    print("\nPrice data seeding completed!")

if __name__ == "__main__":
    asyncio.run(seed_price_data())