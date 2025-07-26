class Security < ApplicationRecord
  include Provided

  before_validation :upcase_symbols

  has_many :trades, dependent: :nullify, class_name: "Trade"
  has_many :prices, dependent: :destroy
  has_many :insider_tradings, dependent: :destroy
  has_many :analyst_targets, dependent: :destroy
  has_many :news_articles, dependent: :destroy
  has_many :finviz_data, dependent: :destroy

  validates :ticker, presence: true
  validates :ticker, uniqueness: { scope: :exchange_operating_mic, case_sensitive: false }
  validates :asset_type, inclusion: { in: %w[stock crypto etf commodity] }

  scope :online, -> { where(offline: false) }
  scope :stocks, -> { where(asset_type: 'stock') }
  scope :crypto, -> { where(asset_type: 'crypto') }
  scope :etfs, -> { where(asset_type: 'etf') }
  scope :commodities, -> { where(asset_type: 'commodity') }

  def current_price
    @current_price ||= find_or_fetch_price
    return nil if @current_price.nil?
    Money.new(@current_price.price, @current_price.currency)
  end

  def latest_finviz_data
    finviz_data.order(synced_at: :desc).first
  end

  def crypto?
    asset_type == 'crypto'
  end

  def stock?
    asset_type == 'stock'
  end

  def etf?
    asset_type == 'etf'
  end

  def sync_finviz_data
    service = FinvizService.new(ticker)
    data = service.fetch_all_data
    
    return false unless data

    ActiveRecord::Base.transaction do
      # Update or create main finviz data record
      finviz_record = finviz_data.first_or_initialize
      finviz_record.update!(
        price: data[:stock][:price],
        change: data[:stock][:change]&.to_f,
        change_percent: data[:stock][:change_percent],
        volume: data[:stock][:volume],
        market_cap: data[:stock][:market_cap],
        pe_ratio: data[:stock][:pe_ratio],
        forward_pe: data[:stock][:forward_pe],
        peg: data[:stock][:peg],
        dividend_yield: data[:stock][:dividend_yield],
        beta: data[:stock][:beta],
        eps: data[:stock][:eps],
        shares_outstanding: data[:stock][:shares_outstanding],
        synced_at: data[:timestamp]
      )

      # Update insider trading data
      if data[:insider].present?
        insider_tradings.destroy_all # Clear old data
        data[:insider].each do |insider|
          insider_tradings.create!(
            owner_name: insider[:owner_name],
            relationship: insider[:relationship],
            transaction_date: insider[:date],
            transaction_type: insider[:transaction],
            cost: insider[:cost],
            shares: insider[:shares],
            value: insider[:value]
          )
        end
      end

      # Update analyst targets
      if data[:analyst].present?
        target = analyst_targets.first_or_initialize
        target.update!(
          target_price: data[:analyst][:target_price],
          recommendation: data[:analyst][:recommendation],
          rating: data[:analyst][:analyst_rating],
          rating_date: data[:timestamp]
        )
      end

      # Update news articles
      if data[:news].present?
        # Keep only the 20 most recent news items
        news_articles.destroy_all
        data[:news].each do |article|
          news_articles.create!(
            title: article[:title],
            url: article[:url],
            publication_date: article[:date],
            source: article[:source]
          )
        end
      end
    end

    true
  rescue => e
    Rails.logger.error "Failed to sync Finviz data for #{ticker}: #{e.message}"
    false
  end

  def sync_crypto_data
    return false unless crypto?
    
    service = CryptoService.new(ticker)
    data = service.fetch_crypto_data
    
    return false unless data

    ActiveRecord::Base.transaction do
      # Update or create finviz data record with crypto data
      finviz_record = finviz_data.first_or_initialize
      finviz_record.update!(
        price: data[:price],
        change: data[:change],
        change_percent: data[:change_percent],
        volume: data[:volume],
        market_cap: data[:market_cap],
        synced_at: data[:timestamp]
      )
    end

    true
  rescue => e
    Rails.logger.error "Failed to sync crypto data for #{ticker}: #{e.message}"
    false
  end

  def calculate_technical_indicators
    service = TechnicalAnalysisService.new(self)
    service.calculate_indicators
  end

  def to_combobox_option
    SynthComboboxOption.new(
      symbol: ticker,
      name: name,
      logo_url: logo_url,
      exchange_operating_mic: exchange_operating_mic,
      country_code: country_code
    )
  end

  private
    def upcase_symbols
      self.ticker = ticker.upcase
      self.exchange_operating_mic = exchange_operating_mic.upcase if exchange_operating_mic.present?
    end
end
