
# moroinvest 📈

**Professional Investment Analysis Platform**

A comprehensive financial analysis platform that combines personal finance management with advanced market research capabilities. Built with Ruby on Rails and enhanced with TrendSpider-inspired tools and Finviz integration.

![moroinvest Logo](public/moroinvest-logo.svg)

---

## 🌟 Features

### 💰 **Core Financial Management**
- **Personal Finance Tracking**: Budgeting, account management, and transaction tracking
- **Portfolio Management**: Investment portfolio tracking with performance analytics  
- **Financial Planning**: Comprehensive financial planning and goal tracking

### 📊 **Advanced Market Analysis**
- **Real-time Stock Data**: Live market data via Finviz integration (15-20 minute delay)
- **Technical Analysis**: TrendSpider-inspired analysis tools and financial metrics
- **Insider Trading Tracking**: Monitor insider transactions and ownership changes
- **Analyst Price Targets**: Professional analyst recommendations and ratings
- **Financial News Integration**: Real-time news and market-moving events
- **Advanced Screening**: Custom stock screening and filtering capabilities

### 🔧 **Technical Features**
- **Background Job Processing**: Automated data synchronization with rate limiting
- **Caching System**: 15-minute Redis cache for optimal performance
- **RESTful API**: Comprehensive API endpoints for all functionality
- **Multi-language Support**: English/French support with manual translations
- **Responsive Design**: Mobile-friendly interface with professional styling

---

## 🚀 Live Demo

**Visit the live application:**
- **Frontend**: http://localhost:3000 (redirects to full app)
- **Main Application**: http://localhost:8001
- **Securities Analysis**: http://localhost:8001/securities

---

## 🛠 Tech Stack

### **Backend**
- **Ruby on Rails 7.2** - Full-stack web framework
- **PostgreSQL** - Primary database with UUID primary keys
- **Redis** - Caching and session management
- **Sidekiq** - Background job processing
- **Puma** - Application server

### **Frontend**  
- **Rails Views** - Server-side rendered HTML
- **Enhanced CSS** - Professional responsive styling
- **JavaScript/Stimulus** - Interactive frontend components
- **Custom SVG Logo** - Professional branding

### **Integrations**
- **Finviz API** - Free-tier market data (web scraping)
- **Rate Limiting** - 5-second intervals between requests
- **Error Handling** - Comprehensive logging and retry mechanisms

---

## 📦 Installation

### Prerequisites
- Ruby 3.1.2+
- PostgreSQL 15+  
- Redis (optional, for caching)
- Node.js (for asset compilation)

### Quick Start

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd moroinvest
   ```

2. **Install dependencies**
   ```bash
   bundle install
   ```

3. **Setup database**
   ```bash
   rails db:create
   rails db:migrate
   rails db:seed
   ```

4. **Start the application**
   ```bash
   rails server --port 8001 --binding 0.0.0.0
   ```

5. **Visit the application**
   - Open http://localhost:8001 in your browser
   - Explore securities at http://localhost:8001/securities

---

## 📊 API Documentation

### Securities Endpoints

**Base URL**: `http://localhost:8001/api/v1`

#### Get Securities List
```http
GET /securities
```

#### Get Security Details  
```http
GET /securities/:id
```

#### Get Finviz Data
```http
GET /securities/:id/finviz_data
```

**Response Example:**
```json
{
  "stock": {
    "price": 229.48,
    "change": -0.84,
    "change_percent": "-0.37%",
    "volume": 45234567,
    "market_cap": 3175000000000,
    "pe_ratio": 33.18,
    "beta": 1.17,
    "eps": 6.41
  },
  "insider": [
    {
      "owner_name": "John Doe",
      "relationship": "Director", 
      "transaction_date": "2025-07-20",
      "transaction_type": "Purchase",
      "shares": 1000,
      "value": 229480.00
    }
  ],
  "analyst": {
    "target_price": 250.00,
    "recommendation": "Buy",
    "rating": "Strong Buy"
  }
}
```

---

## 🔄 Background Jobs

### Finviz Data Synchronization

```ruby
# Manual sync for a security
security = Security.find_by(ticker: 'AAPL')
security.sync_finviz_data

# Background job processing
FinvizSyncJob.perform_later(security.id)
```

---

## 🧪 Testing

### Run Test Suite
```bash
rails test
```

### Manual Testing
```bash
# Test Finviz integration
rails runner "
  security = Security.find_by(ticker: 'AAPL')
  puts security.sync_finviz_data ? 'Success!' : 'Failed!'
"
```

---

## 🚀 Deployment

### Production Setup

1. **Environment Configuration**
   ```env
   RAILS_ENV=production
   SECRET_KEY_BASE=your_secret_key
   DATABASE_URL=postgresql://user:pass@host:port/database
   ```

2. **Asset Compilation**
   ```bash
   rails assets:precompile
   ```

---

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

---

## 📄 License

This project is licensed under the MIT License.

---

## 🙏 Acknowledgments

- **Maybe Finance** - Original personal finance application foundation
- **Finviz** - Free market data API integration
- **TrendSpider** - Inspiration for technical analysis tools

---

**Built with ❤️ for investors and financial professionals**

*moroinvest - Your Professional Investment Analysis Platform*
