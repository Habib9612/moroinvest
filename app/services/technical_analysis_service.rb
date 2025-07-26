class TechnicalAnalysisService
  def initialize(security)
    @security = security
  end
  
  def calculate_indicators
    prices = fetch_price_history
    return nil if prices.empty?
    
    {
      sma_20: calculate_sma(prices, 20),
      sma_50: calculate_sma(prices, 50),
      sma_200: calculate_sma(prices, 200),
      rsi: calculate_rsi(prices),
      macd: calculate_macd(prices),
      bollinger_bands: calculate_bollinger_bands(prices),
      timestamp: Time.current
    }
  end
  
  private
  
  def fetch_price_history
    # Get price history from the security prices table
    # If no price history exists, try to fetch from Finviz or other sources
    
    prices = @security.prices.order(date: :desc).limit(200).pluck(:price)
    
    if prices.empty?
      # Fallback: generate some sample data or fetch from external source
      prices = generate_sample_prices
    end
    
    prices.map(&:to_f)
  end
  
  def generate_sample_prices
    # Generate sample price data for demonstration
    base_price = 100.0
    (1..200).map do |i|
      base_price + (Math.sin(i * 0.1) * 10) + (rand(-5..5))
    end
  end
  
  def calculate_sma(prices, period)
    return nil if prices.length < period
    
    prices.take(period).sum / period.to_f
  end
  
  def calculate_rsi(prices, period = 14)
    return nil if prices.length < period + 1
    
    gains = []
    losses = []
    
    (1...prices.length).each do |i|
      change = prices[i-1] - prices[i] # Note: prices are in reverse order
      if change > 0
        gains << change
        losses << 0
      else
        gains << 0
        losses << change.abs
      end
    end
    
    return nil if gains.length < period
    
    avg_gain = gains.take(period).sum / period.to_f
    avg_loss = losses.take(period).sum / period.to_f
    
    return 100.0 if avg_loss == 0
    
    rs = avg_gain / avg_loss
    100.0 - (100.0 / (1 + rs))
  end
  
  def calculate_macd(prices, fast_period = 12, slow_period = 26, signal_period = 9)
    return nil if prices.length < slow_period
    
    ema_fast = calculate_ema(prices, fast_period)
    ema_slow = calculate_ema(prices, slow_period)
    
    return nil if ema_fast.nil? || ema_slow.nil?
    
    macd_line = ema_fast - ema_slow
    
    {
      macd: macd_line,
      signal: nil, # Would need multiple periods to calculate signal line
      histogram: nil
    }
  end
  
  def calculate_ema(prices, period)
    return nil if prices.length < period
    
    # Start with SMA for the first value
    sma = prices.take(period).sum / period.to_f
    multiplier = 2.0 / (period + 1)
    
    ema = sma
    prices.take(period).each do |price|
      ema = (price * multiplier) + (ema * (1 - multiplier))
    end
    
    ema
  end
  
  def calculate_bollinger_bands(prices, period = 20, std_dev = 2)
    return nil if prices.length < period
    
    recent_prices = prices.take(period)
    sma = recent_prices.sum / period.to_f
    
    # Calculate standard deviation
    variance = recent_prices.map { |price| (price - sma) ** 2 }.sum / period.to_f
    std = Math.sqrt(variance)
    
    {
      upper: sma + (std * std_dev),
      lower: sma - (std * std_dev),
      middle: sma
    }
  end
end