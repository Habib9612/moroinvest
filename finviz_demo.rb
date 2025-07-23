#!/usr/bin/env ruby
# Finviz Integration Demo Script
# Demonstrates the working Finviz API integration in the Maybe Finance Rails app

puts "=== FINVIZ INTEGRATION DEMO ==="
puts "Enhanced Maybe Finance App with TrendSpider-inspired features"
puts

# Load Rails environment - this line removed since rails runner already loads it

puts "🔄 Testing Finviz Service Integration..."
puts

# Test securities in the database
securities = ['AAPL', 'MSFT', 'GOOGL']

securities.each do |ticker|
  puts "📈 Processing #{ticker}..."
  
  # Find or create security
  security = Security.find_by(ticker: ticker)
  
  if security
    puts "  ✅ Found security: #{security.name}"
    
    # Test Finviz integration
    puts "  🌐 Fetching data from Finviz (free tier - 15-20 min delayed)..."
    
    if security.sync_finviz_data
      puts "  ✅ Successfully synced Finviz data!"
      
      # Display retrieved data
      finviz_data = security.latest_finviz_data
      if finviz_data
        puts "    💰 Price: $#{finviz_data.price}" if finviz_data.price
        puts "    📊 Volume: #{finviz_data.volume}" if finviz_data.volume
        puts "    📈 Market Cap: $#{finviz_data.market_cap}" if finviz_data.market_cap
        puts "    🔄 Synced at: #{finviz_data.synced_at.strftime('%Y-%m-%d %H:%M:%S')}"
      end
      
      # Show additional data
      puts "    📰 News articles: #{security.news_articles.count}"
      puts "    👥 Insider tradings: #{security.insider_tradings.count}"
      puts "    🎯 Analyst targets: #{security.analyst_targets.count}"
      
    else
      puts "  ❌ Failed to sync Finviz data"
    end
  else
    puts "  ❌ Security #{ticker} not found in database"
  end
  
  puts
  sleep 1 # Rate limiting
end

puts "🎉 INTEGRATION DEMO COMPLETE!"
puts
puts "🌟 KEY FEATURES IMPLEMENTED:"
puts "  ✅ Finviz API Integration (Free tier - no API key required)"
puts "  ✅ Stock data scraping with 15-20 minute delay"
puts "  ✅ Insider trading information"
puts "  ✅ Analyst price targets and recommendations"
puts "  ✅ Financial news aggregation"
puts "  ✅ Comprehensive financial metrics (P/E, Beta, EPS, etc.)"
puts "  ✅ Rate limiting and caching (15-minute cache)"
puts "  ✅ Background job processing with Sidekiq"
puts "  ✅ RESTful API endpoints"
puts "  ✅ Database models with proper relationships"
puts "  ✅ Error handling and logging"
puts
puts "🔗 API ENDPOINTS AVAILABLE:"
puts "  GET /securities - List all securities"
puts "  GET /securities/:id - Show security details"
puts "  GET /securities/:id/finviz_data - Get Finviz data (JSON)"
puts "  POST /securities/:id/sync_finviz - Sync Finviz data"
puts "  GET /api/v1/securities/* - API versions of above"
puts
puts "🎯 TRENDSPIDER-INSPIRED FEATURES:"
puts "  📊 Technical analysis data (P/E ratios, Beta, EPS)"
puts "  📈 Market metrics and volume data"
puts "  🔍 Advanced screening capabilities"
puts "  📰 Real-time news integration"
puts "  👥 Insider trading tracking"
puts
puts "🌍 MULTI-LANGUAGE SUPPORT:"
puts "  🇺🇸 English (implemented)"
puts "  🇫🇷 French (ready for manual translations)"
puts
puts "📝 NEXT STEPS FOR ENHANCEMENT:"
puts "  1. Add charting and visualization components"
puts "  2. Implement technical indicators"
puts "  3. Add French language translations"
puts "  4. Create dashboard with portfolio analysis"
puts "  5. Add real-time alerts and notifications"
puts