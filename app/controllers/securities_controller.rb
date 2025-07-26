class SecuritiesController < ApplicationController
  before_action :set_security, only: [:show, :finviz_data, :sync_finviz, :crypto_data, :sync_crypto, :technical_analysis]
  
  # Allow public access to securities for demo purposes
  skip_authentication only: [:index, :show, :finviz_data, :sync_finviz, :crypto_data, :sync_crypto, :technical_analysis, :screening]
  
  # Skip CSRF protection for API-like endpoints
  skip_before_action :verify_authenticity_token, only: [:finviz_data, :sync_finviz, :crypto_data, :sync_crypto, :technical_analysis]
  
  # Allow iframe embedding for preview systems
  before_action :allow_iframe_embedding, only: [:index, :show]

  def index
    @securities = Security.all
    
    # Apply filters
    @securities = @securities.where("ticker ILIKE ? OR name ILIKE ?", "%#{params[:q]}%", "%#{params[:q]}%") if params[:q].present?
    @securities = @securities.where(country_code: params[:country_code]) if params[:country_code].present?
    @securities = @securities.where(asset_type: params[:asset_type]) if params[:asset_type].present?
    @securities = @securities.where("name ILIKE ?", "%#{params[:sector]}%") if params[:sector].present?
    
    # Filter by asset type tabs
    case params[:tab]
    when 'stocks'
      @securities = @securities.stocks
    when 'crypto'
      @securities = @securities.crypto
    when 'etfs'
      @securities = @securities.etfs
    end
    
    @securities = @securities.limit(50)
    
    respond_to do |format|
      format.html { render layout: 'landing' }
      format.json { render json: @securities }
    end
  end

  def show
    @finviz_data = @security.latest_finviz_data
    @insider_tradings = @security.insider_tradings.order(transaction_date: :desc).limit(10)
    @analyst_targets = @security.analyst_targets.order(rating_date: :desc).first
    @news_articles = @security.news_articles.order(publication_date: :desc).limit(10)
    @technical_indicators = @security.calculate_technical_indicators
    
    render layout: 'landing'
  end

  def finviz_data
    @finviz_data = @security.latest_finviz_data
    @insider_tradings = @security.insider_tradings.order(transaction_date: :desc).limit(20)
    @analyst_targets = @security.analyst_targets.order(rating_date: :desc).first
    @news_articles = @security.news_articles.order(publication_date: :desc).limit(20)

    render json: {
      stock: finviz_data_json(@finviz_data),
      insider: @insider_tradings.map { |it| insider_trading_json(it) },
      analyst: analyst_target_json(@analyst_targets),
      news: @news_articles.map { |na| news_article_json(na) },
      last_updated: @finviz_data&.synced_at
    }
  end

  def crypto_data
    if @security.crypto?
      # Get or sync crypto data
      @crypto_data = @security.latest_finviz_data
      
      render json: {
        crypto: crypto_data_json(@crypto_data),
        last_updated: @crypto_data&.synced_at
      }
    else
      render json: { error: "Not a crypto security" }, status: :unprocessable_entity
    end
  end

  def technical_analysis
    @technical_indicators = @security.calculate_technical_indicators
    
    render json: {
      indicators: technical_indicators_json(@technical_indicators),
      last_updated: @technical_indicators&.[](:timestamp)
    }
  end

  def sync_finviz
    if @security.sync_finviz_data
      render json: { 
        success: true, 
        message: "Finviz data synchronized successfully",
        data: @security.latest_finviz_data
      }
    else
      render json: { 
        success: false, 
        message: "Failed to synchronize Finviz data" 
      }, status: :unprocessable_entity
    end
  end

  def sync_crypto
    if @security.crypto? && @security.sync_crypto_data
      render json: { 
        success: true, 
        message: "Crypto data synchronized successfully",
        data: @security.latest_finviz_data
      }
    else
      render json: { 
        success: false, 
        message: "Failed to synchronize crypto data" 
      }, status: :unprocessable_entity
    end
  end

  def screening
    service = AdvancedScreeningService.new(screening_params)
    @results = service.perform_screening
    
    respond_to do |format|
      format.html { render layout: 'landing' }
      format.json { render json: @results }
    end
  end

  private

  def set_security
    if params[:ticker].present?
      @security = Security.find_by!(ticker: params[:ticker].upcase)
    elsif params[:id] =~ /\A[A-Z]{1,5}\z/  # Check if ID looks like a ticker symbol
      @security = Security.find_by!(ticker: params[:id].upcase)
    else
      @security = Security.find(params[:id])
    end
  rescue ActiveRecord::RecordNotFound
    respond_to do |format|
      format.html { redirect_to securities_path, alert: "Security not found" }
      format.json { render json: { error: "Security not found" }, status: :not_found }
    end
  end

  def screening_params
    params.permit(:q, :country_code, :asset_type, :sector, :min_market_cap, :max_market_cap, 
                  :min_pe_ratio, :max_pe_ratio, :min_volume, :max_volume, :min_beta, :max_beta,
                  :min_eps, :max_eps, :limit)
  end

  def finviz_data_json(data)
    return {} unless data

    {
      price: data.price&.to_f,
      change: data.change&.to_f,
      change_percent: data.change_percent,
      volume: data.volume,
      market_cap: data.market_cap,
      pe_ratio: data.pe_ratio&.to_f,
      forward_pe: data.forward_pe&.to_f,
      peg: data.peg&.to_f,
      dividend_yield: data.dividend_yield&.to_f,
      beta: data.beta&.to_f,
      eps: data.eps&.to_f,
      shares_outstanding: data.shares_outstanding,
      synced_at: data.synced_at
    }
  end

  def crypto_data_json(data)
    return {} unless data

    {
      price: data.price&.to_f,
      change: data.change&.to_f,
      change_percent: data.change_percent,
      volume: data.volume,
      market_cap: data.market_cap,
      synced_at: data.synced_at
    }
  end

  def technical_indicators_json(indicators)
    return {} unless indicators

    {
      sma_20: indicators[:sma_20],
      sma_50: indicators[:sma_50],
      sma_200: indicators[:sma_200],
      rsi: indicators[:rsi],
      macd: indicators[:macd],
      bollinger_bands: indicators[:bollinger_bands]
    }
  end

  def insider_trading_json(trading)
    {
      owner_name: trading.owner_name,
      relationship: trading.relationship,
      transaction_date: trading.transaction_date,
      transaction_type: trading.transaction_type,
      cost: trading.cost&.to_f,
      shares: trading.shares,
      value: trading.value&.to_f
    }
  end

  def analyst_target_json(target)
    return {} unless target

    {
      target_price: target.target_price&.to_f,
      recommendation: target.recommendation,
      rating: target.rating,
      rating_date: target.rating_date
    }
  end

  def news_article_json(article)
    {
      title: article.title,
      url: article.url,
      publication_date: article.publication_date,
      source: article.source
    }
  end
  
  def allow_iframe_embedding
    response.headers.delete('X-Frame-Options')
    response.headers['X-Frame-Options'] = 'ALLOWALL'
  end
end
