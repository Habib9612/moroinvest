class CryptoService
  include HTTParty
  
  BASE_URI = 'https://api.coingecko.com/api/v3'
  FINVIZ_CRYPTO_URL = 'https://finviz.com/crypto.ashx'
  
  headers 'User-Agent' => 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
  
  def initialize(ticker)
    @ticker = ticker.upcase
    @request_interval = ENV.fetch('FINVIZ_REQUEST_INTERVAL', '5').to_i
  end
  
  def fetch_crypto_data
    Rails.cache.fetch("crypto_data_#{@ticker}", expires_in: 15.minutes) do
      begin
        sleep @request_interval # Rate limiting
        
        # Try multiple sources
        data = fetch_from_finviz || fetch_from_coingecko || fetch_fallback_data
        
        {
          ticker: @ticker,
          price: data[:price],
          change: data[:change],
          change_percent: data[:change_percent],
          volume: data[:volume],
          market_cap: data[:market_cap],
          timestamp: Time.current
        }
      rescue => e
        Rails.logger.error "CryptoService Error for #{@ticker}: #{e.message}"
        Rails.logger.error e.backtrace.join("\n")
        nil
      end
    end
  end
  
  private
  
  def fetch_from_finviz
    response = self.class.get(FINVIZ_CRYPTO_URL, query: { t: @ticker })
    return nil unless response.success?
    
    doc = Nokogiri::HTML(response.body)
    
    # Extract crypto data from Finviz crypto page
    price_element = doc.at('.snapshot-table2 tr td.snapshot-td2')
    return nil unless price_element
    
    {
      price: extract_crypto_price(doc),
      change: extract_crypto_change(doc),
      change_percent: extract_crypto_change_percent(doc),
      volume: extract_crypto_volume(doc),
      market_cap: extract_crypto_market_cap(doc)
    }
  rescue => e
    Rails.logger.error "Finviz crypto fetch error: #{e.message}"
    nil
  end
  
  def fetch_from_coingecko
    # Map ticker to CoinGecko ID
    coin_id = ticker_to_coingecko_id(@ticker)
    return nil unless coin_id
    
    response = self.class.get("#{BASE_URI}/simple/price", 
      query: {
        ids: coin_id,
        vs_currencies: 'usd',
        include_market_cap: true,
        include_24hr_vol: true,
        include_24hr_change: true
      }
    )
    
    return nil unless response.success?
    
    data = response.parsed_response[coin_id]
    return nil unless data
    
    {
      price: data['usd'],
      change: data['usd_24h_change'],
      change_percent: "#{data['usd_24h_change']&.round(2)}%",
      volume: data['usd_24h_vol'],
      market_cap: data['usd_market_cap']
    }
  rescue => e
    Rails.logger.error "CoinGecko fetch error: #{e.message}"
    nil
  end
  
  def fetch_fallback_data
    # Fallback data structure
    {
      price: 0.0,
      change: 0.0,
      change_percent: "0.00%",
      volume: 0,
      market_cap: 0
    }
  end
  
  def ticker_to_coingecko_id(ticker)
    # Map common crypto tickers to CoinGecko IDs
    mapping = {
      'BTC' => 'bitcoin',
      'ETH' => 'ethereum',
      'ADA' => 'cardano',
      'DOT' => 'polkadot',
      'LINK' => 'chainlink',
      'LTC' => 'litecoin',
      'BCH' => 'bitcoin-cash',
      'XRP' => 'ripple',
      'USDT' => 'tether',
      'USDC' => 'usd-coin',
      'SOL' => 'solana',
      'AVAX' => 'avalanche-2',
      'MATIC' => 'matic-network',
      'ATOM' => 'cosmos',
      'UNI' => 'uniswap'
    }
    
    mapping[ticker]
  end
  
  # Crypto-specific extraction methods for Finviz
  def extract_crypto_price(doc)
    price_element = doc.at('.snapshot-table2 tr td.snapshot-td2')
    return nil unless price_element
    
    price_text = price_element.text.strip
    parse_currency(price_text)
  end
  
  def extract_crypto_change(doc)
    change_element = doc.at('.snapshot-table2 tr td.snapshot-td2:contains("Change")')
    return nil unless change_element
    
    change_text = change_element.next_element&.text&.strip
    change_text&.split(' ')&.first&.to_f
  end
  
  def extract_crypto_change_percent(doc)
    change_element = doc.at('.snapshot-table2 tr td.snapshot-td2:contains("Change")')
    return nil unless change_element
    
    change_text = change_element.next_element&.text&.strip
    percent_match = change_text&.match(/\(([+-]?[\d.]+%)\)/)
    percent_match&.[](1)
  end
  
  def extract_crypto_volume(doc)
    volume_element = doc.at('.snapshot-table2 tr td.snapshot-td2:contains("Volume")')
    return nil unless volume_element
    
    volume_text = volume_element.next_element&.text&.strip
    parse_number(volume_text)
  end
  
  def extract_crypto_market_cap(doc)
    mc_element = doc.at('.snapshot-table2 tr td.snapshot-td2:contains("Market Cap")')
    return nil unless mc_element
    
    mc_text = mc_element.next_element&.text&.strip
    parse_number(mc_text)
  end
  
  # Utility methods
  def parse_currency(text)
    return nil if text.nil? || text.empty? || text == '-'
    
    # Remove currency symbols and commas, extract number
    cleaned = text.gsub(/[$,]/, '')
    cleaned.to_f
  end
  
  def parse_number(text)
    return nil if text.nil? || text.empty? || text == '-'
    
    # Handle abbreviations like 1.23B, 456.7M, 78.9K
    if text.match(/([0-9.]+)([BMK])/i)
      number = $1.to_f
      suffix = $2.upcase
      
      case suffix
      when 'B'
        number * 1_000_000_000
      when 'M'
        number * 1_000_000
      when 'K'
        number * 1_000
      else
        number
      end
    else
      text.gsub(/[^0-9.-]/, '').to_f
    end
  end
end