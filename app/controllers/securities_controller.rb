class SecuritiesController < ApplicationController
  before_action :set_security, only: [:show, :finviz_data, :sync_finviz]
  
  # Allow public access to securities for demo purposes
  skip_authentication only: [:index, :show, :finviz_data, :sync_finviz]
  
  # Skip CSRF protection for API-like endpoints
  skip_before_action :verify_authenticity_token, only: [:finviz_data, :sync_finviz]
  
  # Allow iframe embedding for preview systems
  before_action :allow_iframe_embedding, only: [:index, :show]

  def index
    if params[:q].present?
      @securities = Security.where("ticker ILIKE ? OR name ILIKE ?", "%#{params[:q]}%", "%#{params[:q]}%")
    else
      @securities = Security.all
    end
    
    @securities = @securities.where(country_code: "US") if params[:country_code] == "US"
    @securities = @securities.limit(20)
    
    render layout: 'landing'
  end

  def show
    @finviz_data = @security.latest_finviz_data
    @insider_tradings = @security.insider_tradings.order(transaction_date: :desc).limit(10)
    @analyst_targets = @security.analyst_targets.order(rating_date: :desc).first
    @news_articles = @security.news_articles.order(publication_date: :desc).limit(10)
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
