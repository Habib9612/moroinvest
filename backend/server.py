from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
import os
from dotenv import load_dotenv
import motor.motor_asyncio
from typing import List, Optional
from pydantic import BaseModel
import requests
from bs4 import BeautifulSoup
import json
from datetime import datetime, timedelta
import asyncio
import logging

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="moroinvest API",
    description="Professional Investment Analysis Platform API",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MongoDB connection
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017/moroinvest")
client = motor.motor_asyncio.AsyncIOMotorClient(MONGO_URL)
db = client.moroinvest

# Templates
templates = Jinja2Templates(directory="templates")

# Pydantic models
class Security(BaseModel):
    id: str
    ticker: str
    name: str
    sector: Optional[str] = None
    created_at: datetime = datetime.utcnow()
    updated_at: datetime = datetime.utcnow()

class FinvizData(BaseModel):
    ticker: str
    stock: dict
    insider: List[dict]
    analyst: dict
    news: List[dict]
    last_updated: datetime

class SecurityCreate(BaseModel):
    ticker: str
    name: str
    sector: Optional[str] = None

# Finviz scraper functions
def scrape_finviz_data(ticker: str) -> dict:
    """Scrape stock data from Finviz"""
    try:
        url = f"https://finviz.com/quote.ashx?t={ticker}"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Extract stock data
        stock_data = {}
        
        # Find the main stock price
        price_element = soup.find('td', {'class': 'snapshot-td2'})
        if price_element:
            stock_data['price'] = price_element.text.strip()
        
        # Extract key metrics from the table
        table = soup.find('table', {'class': 'snapshot-table2'})
        if table:
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all('td')
                for i in range(0, len(cells), 2):
                    if i + 1 < len(cells):
                        key = cells[i].text.strip()
                        value = cells[i + 1].text.strip()
                        stock_data[key.lower().replace(' ', '_')] = value
        
        return {
            'stock': stock_data,
            'insider': [],  # This would require additional scraping
            'analyst': {'target_price': None, 'recommendation': None},
            'news': [],  # This would require additional scraping
            'last_updated': datetime.utcnow()
        }
        
    except Exception as e:
        logger.error(f"Error scraping Finviz data for {ticker}: {str(e)}")
        return {
            'stock': {'error': str(e)},
            'insider': [],
            'analyst': {'target_price': None, 'recommendation': None},
            'news': [],
            'last_updated': datetime.utcnow()
        }

# Routes
@app.get("/")
async def root():
    """Root endpoint"""
    return {"message": "moroinvest API - Professional Investment Analysis Platform"}

@app.get("/up")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok", "timestamp": datetime.utcnow()}

@app.get("/securities")
async def get_securities():
    """Get all securities"""
    try:
        cursor = db.securities.find({})
        securities = []
        async for doc in cursor:
            doc['id'] = str(doc['_id'])
            if '_id' in doc:
                del doc['_id']
            securities.append(doc)
        return securities
    except Exception as e:
        logger.error(f"Error fetching securities: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/securities")
async def create_security(security: SecurityCreate):
    """Create a new security"""
    try:
        security_dict = security.dict()
        security_dict['created_at'] = datetime.utcnow()
        security_dict['updated_at'] = datetime.utcnow()
        
        result = await db.securities.insert_one(security_dict)
        security_dict['id'] = str(result.inserted_id)
        if '_id' in security_dict:
            del security_dict['_id']
        
        return security_dict
    except Exception as e:
        logger.error(f"Error creating security: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/securities/{ticker}")
async def get_security(ticker: str):
    """Get a specific security by ticker"""
    try:
        doc = await db.securities.find_one({"ticker": ticker.upper()})
        if not doc:
            raise HTTPException(status_code=404, detail="Security not found")
        
        doc['id'] = str(doc['_id'])
        del doc['_id']
        return doc
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching security {ticker}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/securities/{ticker}/finviz_data")
async def get_finviz_data(ticker: str):
    """Get Finviz data for a security"""
    try:
        # Check if we have cached data
        cached_data = await db.finviz_data.find_one({"ticker": ticker.upper()})
        
        # If no cached data or data is older than 15 minutes, fetch fresh data
        if not cached_data or datetime.utcnow() - cached_data['last_updated'] > timedelta(minutes=15):
            # Scrape fresh data
            finviz_data = scrape_finviz_data(ticker.upper())
            finviz_data['ticker'] = ticker.upper()
            
            # Update or insert into cache
            await db.finviz_data.update_one(
                {"ticker": ticker.upper()},
                {"$set": finviz_data},
                upsert=True
            )
            
            return finviz_data
        else:
            # Return cached data
            del cached_data['_id']
            return cached_data
            
    except Exception as e:
        logger.error(f"Error fetching Finviz data for {ticker}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/securities/{ticker}/sync_finviz")
async def sync_finviz_data(ticker: str):
    """Manually sync Finviz data for a security"""
    try:
        # Check if security exists
        security = await db.securities.find_one({"ticker": ticker.upper()})
        if not security:
            raise HTTPException(status_code=404, detail="Security not found")
        
        # Scrape fresh data
        finviz_data = scrape_finviz_data(ticker.upper())
        finviz_data['ticker'] = ticker.upper()
        
        # Update cache
        await db.finviz_data.update_one(
            {"ticker": ticker.upper()},
            {"$set": finviz_data},
            upsert=True
        )
        
        return {"success": True, "message": f"Successfully synced data for {ticker.upper()}"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error syncing Finviz data for {ticker}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

# API v1 routes (for compatibility)
@app.get("/api/v1/securities")
async def api_get_securities():
    """API v1: Get all securities"""
    return await get_securities()

@app.get("/api/v1/securities/{ticker}")
async def api_get_security(ticker: str):
    """API v1: Get a specific security"""
    return await get_security(ticker)

@app.get("/api/v1/securities/{ticker}/finviz_data")
async def api_get_finviz_data(ticker: str):
    """API v1: Get Finviz data for a security"""
    return await get_finviz_data(ticker)

# Initialize database with sample data
async def init_db():
    """Initialize database with sample securities"""
    try:
        # Check if securities collection exists and has data
        count = await db.securities.count_documents({})
        if count == 0:
            # Insert sample securities
            sample_securities = [
                {"ticker": "AAPL", "name": "Apple Inc.", "sector": "Technology"},
                {"ticker": "MSFT", "name": "Microsoft Corporation", "sector": "Technology"},
                {"ticker": "GOOGL", "name": "Alphabet Inc.", "sector": "Technology"},
                {"ticker": "AMZN", "name": "Amazon.com Inc.", "sector": "Consumer Discretionary"},
                {"ticker": "TSLA", "name": "Tesla Inc.", "sector": "Consumer Discretionary"},
                {"ticker": "NVDA", "name": "NVIDIA Corporation", "sector": "Technology"},
                {"ticker": "META", "name": "Meta Platforms Inc.", "sector": "Technology"},
                {"ticker": "NFLX", "name": "Netflix Inc.", "sector": "Communication Services"},
                {"ticker": "SPY", "name": "SPDR S&P 500 ETF Trust", "sector": "ETF"},
                {"ticker": "QQQ", "name": "Invesco QQQ Trust", "sector": "ETF"},
            ]
            
            for security in sample_securities:
                security['created_at'] = datetime.utcnow()
                security['updated_at'] = datetime.utcnow()
            
            await db.securities.insert_many(sample_securities)
            logger.info("Database initialized with sample securities")
        
        # Create indexes
        await db.securities.create_index("ticker", unique=True)
        await db.finviz_data.create_index("ticker", unique=True)
        
    except Exception as e:
        logger.error(f"Error initializing database: {str(e)}")

@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    await init_db()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)