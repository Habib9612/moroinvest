class AdvancedScreeningService
  def initialize(params = {})
    @params = params
  end
  
  def perform_screening
    securities = Security.includes(:finviz_data)
    
    # Apply filters
    securities = apply_basic_filters(securities)
    securities = apply_financial_filters(securities)
    securities = apply_technical_filters(securities)
    
    # Sort and limit results
    securities = securities.limit(@params[:limit] || 50)
    
    # Return with additional data
    securities.map do |security|
      {
        security: security,
        finviz_data: security.latest_finviz_data,
        technical_indicators: calculate_technical_indicators(security),
        score: calculate_screening_score(security)
      }
    end
  end
  
  private
  
  def apply_basic_filters(securities)
    securities = securities.where(country_code: @params[:country_code]) if @params[:country_code]
    securities = securities.where("name ILIKE ?", "%#{@params[:search]}%") if @params[:search]
    securities = securities.where(exchange_operating_mic: @params[:exchange]) if @params[:exchange]
    
    securities
  end
  
  def apply_financial_filters(securities)
    return securities unless has_financial_filters?
    
    securities = securities.joins(:finviz_data)
    
    if @params[:min_market_cap]
      securities = securities.where("finviz_data.market_cap >= ?", @params[:min_market_cap])
    end
    
    if @params[:max_market_cap]
      securities = securities.where("finviz_data.market_cap <= ?", @params[:max_market_cap])
    end
    
    if @params[:min_pe_ratio]
      securities = securities.where("finviz_data.pe_ratio >= ?", @params[:min_pe_ratio])
    end
    
    if @params[:max_pe_ratio]
      securities = securities.where("finviz_data.pe_ratio <= ?", @params[:max_pe_ratio])
    end
    
    if @params[:min_volume]
      securities = securities.where("finviz_data.volume >= ?", @params[:min_volume])
    end
    
    if @params[:max_volume]
      securities = securities.where("finviz_data.volume <= ?", @params[:max_volume])
    end
    
    if @params[:min_beta]
      securities = securities.where("finviz_data.beta >= ?", @params[:min_beta])
    end
    
    if @params[:max_beta]
      securities = securities.where("finviz_data.beta <= ?", @params[:max_beta])
    end
    
    if @params[:min_eps]
      securities = securities.where("finviz_data.eps >= ?", @params[:min_eps])
    end
    
    if @params[:max_eps]
      securities = securities.where("finviz_data.eps <= ?", @params[:max_eps])
    end
    
    securities
  end
  
  def apply_technical_filters(securities)
    return securities unless has_technical_filters?
    
    # This would require a more complex implementation with technical indicators
    # For now, return the securities as-is
    securities
  end
  
  def has_financial_filters?
    [
      :min_market_cap, :max_market_cap,
      :min_pe_ratio, :max_pe_ratio,
      :min_volume, :max_volume,
      :min_beta, :max_beta,
      :min_eps, :max_eps
    ].any? { |param| @params[param].present? }
  end
  
  def has_technical_filters?
    [
      :min_rsi, :max_rsi,
      :min_macd, :max_macd,
      :above_sma_20, :below_sma_20,
      :above_sma_50, :below_sma_50
    ].any? { |param| @params[param].present? }
  end
  
  def calculate_technical_indicators(security)
    service = TechnicalAnalysisService.new(security)
    service.calculate_indicators
  rescue => e
    Rails.logger.error "Error calculating technical indicators for #{security.ticker}: #{e.message}"
    nil
  end
  
  def calculate_screening_score(security)
    score = 0
    finviz_data = security.latest_finviz_data
    
    return score unless finviz_data
    
    # Simple scoring based on various factors
    score += 10 if finviz_data.pe_ratio && finviz_data.pe_ratio < 20
    score += 10 if finviz_data.pe_ratio && finviz_data.pe_ratio > 5
    score += 5 if finviz_data.beta && finviz_data.beta < 1.5
    score += 5 if finviz_data.eps && finviz_data.eps > 0
    score += 15 if finviz_data.market_cap && finviz_data.market_cap > 1_000_000_000
    score += 5 if finviz_data.volume && finviz_data.volume > 1_000_000
    
    # Add technical analysis score
    technical_indicators = calculate_technical_indicators(security)
    if technical_indicators
      score += 5 if technical_indicators[:rsi] && technical_indicators[:rsi] < 70
      score += 5 if technical_indicators[:rsi] && technical_indicators[:rsi] > 30
    end
    
    score
  end
end