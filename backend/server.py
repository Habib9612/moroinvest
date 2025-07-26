from fastapi import FastAPI, HTTPException, Request, Query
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
import redis
from functools import wraps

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

# Redis connection for caching
try:
    redis_client = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379"))
    redis_client.ping()
    logger.info("Redis connected successfully")
except Exception as e:
    logger.warning(f"Redis connection failed: {e}")
    redis_client = None

# Templates
templates = Jinja2Templates(directory="templates")

# Pydantic models
class Security(BaseModel):
    id: str
    ticker: str
    name: str
    sector: Optional[str] = None
    asset_type: Optional[str] = "stock"  # stock, crypto, etf
    created_at: datetime = datetime.utcnow()
    updated_at: datetime = datetime.utcnow()

class FinvizData(BaseModel):
    ticker: str
    stock: dict
    insider: List[dict]
    analyst: dict
    news: List[dict]
    last_updated: datetime

class CryptoData(BaseModel):
    ticker: str
    price: float
    change: float
    change_percent: str
    volume: float
    market_cap: float
    last_updated: datetime

class SecurityCreate(BaseModel):
    ticker: str
    name: str
    sector: Optional[str] = None
    asset_type: Optional[str] = "stock"

class TechnicalIndicators(BaseModel):
    sma_20: Optional[float] = None
    sma_50: Optional[float] = None
    sma_200: Optional[float] = None
    rsi: Optional[float] = None
    macd: Optional[float] = None
    bollinger_upper: Optional[float] = None
    bollinger_lower: Optional[float] = None

# Cache decorator
def cache_result(expiry_minutes=15):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            if not redis_client:
                return await func(*args, **kwargs)
            
            cache_key = f"{func.__name__}:{':'.join(map(str, args))}"
            cached_result = redis_client.get(cache_key)
            
            if cached_result:
                try:
                    return json.loads(cached_result)
                except json.JSONDecodeError:
                    pass
            
            result = await func(*args, **kwargs)
            
            try:
                redis_client.setex(cache_key, expiry_minutes * 60, json.dumps(result, default=str))
            except Exception as e:
                logger.warning(f"Cache write failed: {e}")
            
            return result
        return wrapper
    return decorator

# Enhanced Finviz scraper with crypto support
class FinvizService:
    def __init__(self, ticker: str):
        self.ticker = ticker.upper()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    @cache_result(expiry_minutes=15)
    async def scrape_stock_data(self) -> dict:
        """Scrape stock data from Finviz"""
        try:
            url = f"https://finviz.com/quote.ashx?t={self.ticker}"
            response = self.session.get(url, timeout=10)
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
            
            # Extract insider trading data
            insider_data = await self.scrape_insider_data(soup)
            
            # Extract analyst targets
            analyst_data = await self.scrape_analyst_data(soup)
            
            # Extract news
            news_data = await self.scrape_news_data()
            
            return {
                'stock': stock_data,
                'insider': insider_data,
                'analyst': analyst_data,
                'news': news_data,
                'last_updated': datetime.utcnow()
            }
            
        except Exception as e:
            logger.error(f"Error scraping Finviz data for {self.ticker}: {str(e)}")
            return {
                'stock': {'error': str(e)},
                'insider': [],
                'analyst': {'target_price': None, 'recommendation': None},
                'news': [],
                'last_updated': datetime.utcnow()
            }
    
    async def scrape_insider_data(self, soup) -> List[dict]:
        """Scrape insider trading data"""
        try:
            insider_rows = soup.find_all('tr', class_='insider-table-row')
            insiders = []
            
            for row in insider_rows:
                cells = row.find_all('td')
                if len(cells) >= 6:
                    insiders.append({
                        'owner_name': cells[0].text.strip(),
                        'relationship': cells[1].text.strip(),
                        'date': cells[2].text.strip(),
                        'transaction': cells[3].text.strip(),
                        'cost': cells[4].text.strip(),
                        'shares': cells[5].text.strip(),
                        'value': cells[6].text.strip() if len(cells) > 6 else None
                    })
            
            return insiders[:10]  # Return top 10
            
        except Exception as e:
            logger.error(f"Error scraping insider data: {e}")
            return []
    
    async def scrape_analyst_data(self, soup) -> dict:
        """Scrape analyst target data"""
        try:
            # Look for analyst target price
            target_element = soup.find('td', string='Target Price')
            target_price = None
            if target_element:
                target_price = target_element.find_next_sibling('td').text.strip()
            
            # Look for recommendation
            rec_element = soup.find('td', string='Recommendation')
            recommendation = None
            if rec_element:
                recommendation = rec_element.find_next_sibling('td').text.strip()
            
            return {
                'target_price': target_price,
                'recommendation': recommendation,
                'analyst_rating': None
            }
            
        except Exception as e:
            logger.error(f"Error scraping analyst data: {e}")
            return {'target_price': None, 'recommendation': None, 'analyst_rating': None}
    
    async def scrape_news_data(self) -> List[dict]:
        """Scrape news data"""
        try:
            news_url = f"https://finviz.com/quote.ashx?t={self.ticker}"
            response = self.session.get(news_url, timeout=10)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            news_items = []
            news_table = soup.find('table', id='news-table')
            
            if news_table:
                rows = news_table.find_all('tr')
                for row in rows:
                    link = row.find('a')
                    if link:
                        news_items.append({
                            'title': link.text.strip(),
                            'url': link.get('href'),
                            'date': datetime.utcnow().strftime('%Y-%m-%d'),
                            'source': 'Finviz'
                        })
            
            return news_items[:20]  # Return top 20
            
        except Exception as e:
            logger.error(f"Error scraping news data: {e}")
            return []
    
    @cache_result(expiry_minutes=15)
    async def scrape_crypto_data(self) -> dict:
        """Scrape crypto data from Finviz"""
        try:
            url = f"https://finviz.com/crypto.ashx?t={self.ticker}"
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract crypto data
            crypto_data = {}
            
            # Find price element
            price_element = soup.find('td', {'class': 'snapshot-td2'})
            if price_element:
                crypto_data['price'] = price_element.text.strip()
            
            # Extract additional crypto metrics
            table = soup.find('table', {'class': 'snapshot-table2'})
            if table:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all('td')
                    for i in range(0, len(cells), 2):
                        if i + 1 < len(cells):
                            key = cells[i].text.strip()
                            value = cells[i + 1].text.strip()
                            crypto_data[key.lower().replace(' ', '_')] = value
            
            return {
                'crypto': crypto_data,
                'last_updated': datetime.utcnow()
            }
            
        except Exception as e:
            logger.error(f"Error scraping crypto data for {self.ticker}: {str(e)}")
            return {
                'crypto': {'error': str(e)},
                'last_updated': datetime.utcnow()
            }

# Technical analysis functions
class TechnicalAnalysis:
    @staticmethod
    def calculate_sma(prices: List[float], period: int) -> Optional[float]:
        """Calculate Simple Moving Average"""
        if len(prices) < period:
            return None
        return sum(prices[-period:]) / period
    
    @staticmethod
    def calculate_rsi(prices: List[float], period: int = 14) -> Optional[float]:
        """Calculate Relative Strength Index"""
        if len(prices) < period + 1:
            return None
        
        gains = []
        losses = []
        
        for i in range(1, len(prices)):
            change = prices[i] - prices[i-1]
            if change > 0:
                gains.append(change)
                losses.append(0)
            else:
                gains.append(0)
                losses.append(abs(change))
        
        avg_gain = sum(gains[-period:]) / period
        avg_loss = sum(losses[-period:]) / period
        
        if avg_loss == 0:
            return 100
        
        rs = avg_gain / avg_loss
        return 100 - (100 / (1 + rs))
    
    @staticmethod
    def calculate_bollinger_bands(prices: List[float], period: int = 20, std_dev: float = 2) -> dict:
        """Calculate Bollinger Bands"""
        if len(prices) < period:
            return {'upper': None, 'lower': None, 'middle': None}
        
        middle = sum(prices[-period:]) / period
        variance = sum((p - middle) ** 2 for p in prices[-period:]) / period
        std = variance ** 0.5
        
        return {
            'upper': middle + (std * std_dev),
            'lower': middle - (std * std_dev),
            'middle': middle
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
async def get_securities(
    q: Optional[str] = Query(None, description="Search query"),
    asset_type: Optional[str] = Query(None, description="Asset type filter"),
    sector: Optional[str] = Query(None, description="Sector filter"),
    limit: int = Query(20, description="Limit results")
):
    """Get all securities with advanced filtering"""
    try:
        # Build query
        query = {}
        if q:
            query["$or"] = [
                {"ticker": {"$regex": q, "$options": "i"}},
                {"name": {"$regex": q, "$options": "i"}}
            ]
        if asset_type:
            query["asset_type"] = asset_type
        if sector:
            query["sector"] = sector
        
        cursor = db.securities.find(query).limit(limit)
        securities = []
        async for doc in cursor:
            doc['id'] = str(doc['_id'])
            del doc['_id']
            # Convert datetime objects to strings
            if 'created_at' in doc:
                doc['created_at'] = doc['created_at'].isoformat()
            if 'updated_at' in doc:
                doc['updated_at'] = doc['updated_at'].isoformat()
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
            service = FinvizService(ticker)
            finviz_data = await service.scrape_stock_data()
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

@app.get("/securities/{ticker}/crypto_data")
async def get_crypto_data(ticker: str):
    """Get crypto data for a security"""
    try:
        # Check if we have cached data
        cached_data = await db.crypto_data.find_one({"ticker": ticker.upper()})
        
        # If no cached data or data is older than 15 minutes, fetch fresh data
        if not cached_data or datetime.utcnow() - cached_data['last_updated'] > timedelta(minutes=15):
            # Scrape fresh data
            service = FinvizService(ticker)
            crypto_data = await service.scrape_crypto_data()
            crypto_data['ticker'] = ticker.upper()
            
            # Update or insert into cache
            await db.crypto_data.update_one(
                {"ticker": ticker.upper()},
                {"$set": crypto_data},
                upsert=True
            )
            
            return crypto_data
        else:
            # Return cached data
            del cached_data['_id']
            return cached_data
            
    except Exception as e:
        logger.error(f"Error fetching crypto data for {ticker}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/securities/{ticker}/technical_analysis")
async def get_technical_analysis(ticker: str):
    """Get technical analysis for a security"""
    try:
        # Get price history from database
        price_history = await db.price_history.find(
            {"ticker": ticker.upper()},
            {"price": 1, "date": 1}
        ).sort("date", -1).limit(200).to_list(None)
        
        if not price_history:
            raise HTTPException(status_code=404, detail="No price history found")
        
        prices = [float(p['price']) for p in price_history]
        
        # Calculate technical indicators
        ta = TechnicalAnalysis()
        indicators = TechnicalIndicators(
            sma_20=ta.calculate_sma(prices, 20),
            sma_50=ta.calculate_sma(prices, 50),
            sma_200=ta.calculate_sma(prices, 200),
            rsi=ta.calculate_rsi(prices),
            bollinger_upper=ta.calculate_bollinger_bands(prices)['upper'],
            bollinger_lower=ta.calculate_bollinger_bands(prices)['lower']
        )
        
        return indicators
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error calculating technical analysis for {ticker}: {str(e)}")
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
        service = FinvizService(ticker)
        finviz_data = await service.scrape_stock_data()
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

@app.get("/crypto")
async def get_crypto_securities():
    """Get all crypto securities"""
    try:
        cursor = db.securities.find({"asset_type": "crypto"})
        securities = []
        async for doc in cursor:
            doc['id'] = str(doc['_id'])
            del doc['_id']
            # Convert datetime objects to strings
            if 'created_at' in doc:
                doc['created_at'] = doc['created_at'].isoformat()
            if 'updated_at' in doc:
                doc['updated_at'] = doc['updated_at'].isoformat()
            securities.append(doc)
        return securities
    except Exception as e:
        logger.error(f"Error fetching crypto securities: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/screening")
async def advanced_screening(
    min_market_cap: Optional[float] = Query(None, description="Minimum market cap"),
    max_market_cap: Optional[float] = Query(None, description="Maximum market cap"),
    min_pe_ratio: Optional[float] = Query(None, description="Minimum P/E ratio"),
    max_pe_ratio: Optional[float] = Query(None, description="Maximum P/E ratio"),
    sector: Optional[str] = Query(None, description="Sector filter"),
    asset_type: Optional[str] = Query(None, description="Asset type filter"),
    limit: int = Query(50, description="Limit results")
):
    """Advanced security screening"""
    try:
        # Build screening query
        pipeline = []
        
        # Match securities
        match_stage = {}
        if sector:
            match_stage["sector"] = sector
        if asset_type:
            match_stage["asset_type"] = asset_type
        
        if match_stage:
            pipeline.append({"$match": match_stage})
        
        # Join with finviz data
        pipeline.append({
            "$lookup": {
                "from": "finviz_data",
                "localField": "ticker",
                "foreignField": "ticker",
                "as": "finviz_data"
            }
        })
        
        # Unwind finviz data
        pipeline.append({"$unwind": {"path": "$finviz_data", "preserveNullAndEmptyArrays": True}})
        
        # Apply financial filters
        financial_filters = {}
        if min_market_cap is not None:
            financial_filters["finviz_data.stock.market_cap"] = {"$gte": min_market_cap}
        if max_market_cap is not None:
            financial_filters.setdefault("finviz_data.stock.market_cap", {})["$lte"] = max_market_cap
        if min_pe_ratio is not None:
            financial_filters["finviz_data.stock.pe_ratio"] = {"$gte": min_pe_ratio}
        if max_pe_ratio is not None:
            financial_filters.setdefault("finviz_data.stock.pe_ratio", {})["$lte"] = max_pe_ratio
        
        if financial_filters:
            pipeline.append({"$match": financial_filters})
        
        # Limit results
        pipeline.append({"$limit": limit})
        
        # Execute aggregation
        cursor = db.securities.aggregate(pipeline)
        results = []
        async for doc in cursor:
            doc['id'] = str(doc['_id'])
            if '_id' in doc:
                del doc['_id']
            results.append(doc)
        
        return results
        
    except Exception as e:
        logger.error(f"Error in advanced screening: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

# API v1 routes (for compatibility)
@app.get("/api/v1/securities")
async def api_get_securities(
    q: Optional[str] = Query(None, description="Search query"),
    asset_type: Optional[str] = Query(None, description="Asset type filter"),
    sector: Optional[str] = Query(None, description="Sector filter"),
    limit: int = Query(20, description="Limit results")
):
    """API v1: Get all securities"""
    return await get_securities(q, asset_type, sector, limit)

@app.get("/api/v1/securities/{ticker}")
async def api_get_security(ticker: str):
    """API v1: Get a specific security"""
    return await get_security(ticker)

@app.get("/api/v1/securities/{ticker}/finviz_data")
async def api_get_finviz_data(ticker: str):
    """API v1: Get Finviz data for a security"""
    return await get_finviz_data(ticker)

@app.get("/api/v1/securities/{ticker}/technical_analysis")
async def api_get_technical_analysis(ticker: str):
    """API v1: Get technical analysis for a security"""
    return await get_technical_analysis(ticker)

# Initialize database with sample data
async def init_db():
    """Initialize database with sample securities"""
    try:
        # Check if securities collection exists and has data
        count = await db.securities.count_documents({})
        if count == 0:
            # Insert sample securities including crypto
            sample_securities = [
                {"ticker": "AAPL", "name": "Apple Inc.", "sector": "Technology", "asset_type": "stock"},
                {"ticker": "MSFT", "name": "Microsoft Corporation", "sector": "Technology", "asset_type": "stock"},
                {"ticker": "GOOGL", "name": "Alphabet Inc.", "sector": "Technology", "asset_type": "stock"},
                {"ticker": "AMZN", "name": "Amazon.com Inc.", "sector": "Consumer Discretionary", "asset_type": "stock"},
                {"ticker": "TSLA", "name": "Tesla Inc.", "sector": "Consumer Discretionary", "asset_type": "stock"},
                {"ticker": "NVDA", "name": "NVIDIA Corporation", "sector": "Technology", "asset_type": "stock"},
                {"ticker": "META", "name": "Meta Platforms Inc.", "sector": "Technology", "asset_type": "stock"},
                {"ticker": "NFLX", "name": "Netflix Inc.", "sector": "Communication Services", "asset_type": "stock"},
                {"ticker": "SPY", "name": "SPDR S&P 500 ETF Trust", "sector": "ETF", "asset_type": "etf"},
                {"ticker": "QQQ", "name": "Invesco QQQ Trust", "sector": "ETF", "asset_type": "etf"},
                {"ticker": "BTC", "name": "Bitcoin", "sector": "Cryptocurrency", "asset_type": "crypto"},
                {"ticker": "ETH", "name": "Ethereum", "sector": "Cryptocurrency", "asset_type": "crypto"},
                {"ticker": "ADA", "name": "Cardano", "sector": "Cryptocurrency", "asset_type": "crypto"},
                {"ticker": "DOT", "name": "Polkadot", "sector": "Cryptocurrency", "asset_type": "crypto"},
                {"ticker": "LINK", "name": "Chainlink", "sector": "Cryptocurrency", "asset_type": "crypto"},
            ]
            
            for security in sample_securities:
                security['created_at'] = datetime.utcnow()
                security['updated_at'] = datetime.utcnow()
            
            await db.securities.insert_many(sample_securities)
            logger.info("Database initialized with sample securities")
        
        # Create indexes
        await db.securities.create_index("ticker", unique=True)
        await db.securities.create_index("asset_type")
        await db.securities.create_index("sector")
        await db.finviz_data.create_index("ticker", unique=True)
        await db.crypto_data.create_index("ticker", unique=True)
        await db.price_history.create_index([("ticker", 1), ("date", -1)])
        
    except Exception as e:
        logger.error(f"Error initializing database: {str(e)}")

@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    await init_db()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)