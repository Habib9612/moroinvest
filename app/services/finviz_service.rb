class FinvizService
  include HTTParty
  
  # Finviz base URLs
  BASE_URI = 'https://finviz.com'
  QUOTE_URL = "#{BASE_URI}/quote.ashx"
  NEWS_URL = "#{BASE_URI}/news.ashx"
  CRYPTO_URL = "#{BASE_URI}/crypto.ashx"
  
  # Headers to avoid being blocked
  headers 'User-Agent' => 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'

  def initialize(ticker)
    @ticker = ticker.upcase
    @request_interval = ENV.fetch('FINVIZ_REQUEST_INTERVAL', '5').to_i
  end

  def fetch_all_data
    Rails.cache.fetch("finviz_data_#{@ticker}", expires_in: 15.minutes) do
      begin
        sleep @request_interval # Rate limiting
        
        {
          stock: fetch_stock_data,
          insider: fetch_insider_trading,
          analyst: fetch_analyst_targets,
          news: fetch_news,
          timestamp: Time.current
        }
      rescue => e
        Rails.logger.error "FinvizService Error for #{@ticker}: #{e.message}"
        Rails.logger.error e.backtrace.join("\n")
        nil
      end
    end
  end

  def fetch_crypto_data
    Rails.cache.fetch("finviz_crypto_#{@ticker}", expires_in: 15.minutes) do
      begin
        response = self.class.get(CRYPTO_URL, query: { t: @ticker })
        doc = Nokogiri::HTML(response.body)
        
        {
          price: extract_crypto_price(doc),
          change: extract_crypto_change(doc),
          volume: extract_crypto_volume(doc),
          market_cap: extract_crypto_market_cap(doc),
          timestamp: Time.current
        }
      rescue => e
        Rails.logger.error "FinvizService Crypto Error for #{@ticker}: #{e.message}"
        nil
      end
    end
  end

  private

  def fetch_stock_data
    doc = parse_quote_page
    return nil unless doc

    {
      price: extract_price(doc),
      change: extract_change(doc),
      change_percent: extract_change_percent(doc),
      volume: extract_volume(doc),
      market_cap: extract_market_cap(doc),
      pe_ratio: extract_pe_ratio(doc),
      forward_pe: extract_forward_pe(doc),
      peg: extract_peg(doc),
      dividend_yield: extract_dividend_yield(doc),
      beta: extract_beta(doc),
      eps: extract_eps(doc),
      shares_outstanding: extract_shares_outstanding(doc)
    }
  end

  def fetch_insider_trading
    doc = parse_quote_page
    return [] unless doc

    insider_rows = doc.css('table.fullview-table tr')
    insiders = []

    insider_rows.each do |row|
      cells = row.css('td')
      next if cells.length < 6

      insiders << {
        owner_name: cells[0]&.text&.strip,
        relationship: cells[1]&.text&.strip,
        date: parse_date(cells[2]&.text&.strip),
        transaction: cells[3]&.text&.strip,
        cost: parse_currency(cells[4]&.text&.strip),
        shares: parse_number(cells[5]&.text&.strip),
        value: parse_currency(cells[6]&.text&.strip)
      }
    end

    insiders.first(10) # Limit to 10 most recent
  end

  def fetch_analyst_targets
    doc = parse_quote_page
    return {} unless doc

    {
      target_price: extract_target_price(doc),
      recommendation: extract_recommendation(doc),
      analyst_rating: extract_analyst_rating(doc)
    }
  end

  def fetch_news
    begin
      response = self.class.get(NEWS_URL, query: { t: @ticker })
      doc = Nokogiri::HTML(response.body)
      
      news_items = []
      doc.css('table#news-table tr').each do |row|
        link = row.at('a')
        next unless link

        news_items << {
          title: link.text.strip,
          url: format_news_url(link['href']),
          date: extract_news_date(row),
          source: extract_news_source(row)
        }
      end

      news_items.first(20) # Limit to 20 most recent
    rescue => e
      Rails.logger.error "News fetch error: #{e.message}"
      []
    end
  end

  def parse_quote_page
    response = self.class.get(QUOTE_URL, query: { t: @ticker })
    return nil unless response.success?
    
    Nokogiri::HTML(response.body)
  rescue => e
    Rails.logger.error "Failed to parse quote page: #{e.message}"
    nil
  end

  # Data extraction methods
  def extract_price(doc)
    price_element = doc.at('.snapshot-table2 tr td.snapshot-td2:contains("Price")')
    return nil unless price_element
    
    price_text = price_element.next_element&.text&.strip
    parse_currency(price_text)
  end

  def extract_change(doc)
    change_element = doc.at('.snapshot-table2 tr td.snapshot-td2:contains("Change")')
    return nil unless change_element
    
    change_text = change_element.next_element&.text&.strip
    change_text&.split(' ')&.first
  end

  def extract_change_percent(doc)
    change_element = doc.at('.snapshot-table2 tr td.snapshot-td2:contains("Change")')
    return nil unless change_element
    
    change_text = change_element.next_element&.text&.strip
    percent_match = change_text&.match(/\(([+-]?[\d.]+%)\)/)
    percent_match&.[](1)
  end

  def extract_volume(doc)
    volume_element = doc.at('.snapshot-table2 tr td.snapshot-td2:contains("Volume")')
    return nil unless volume_element
    
    volume_text = volume_element.next_element&.text&.strip
    parse_number(volume_text)
  end

  def extract_market_cap(doc)
    mc_element = doc.at('.snapshot-table2 tr td.snapshot-td2:contains("Market Cap")')
    return nil unless mc_element
    
    mc_text = mc_element.next_element&.text&.strip
    parse_market_cap(mc_text)
  end

  def extract_pe_ratio(doc)
    pe_element = doc.at('.snapshot-table2 tr td.snapshot-td2:contains("P/E")')
    return nil unless pe_element
    
    pe_text = pe_element.next_element&.text&.strip
    parse_number(pe_text)
  end

  def extract_forward_pe(doc)
    fpe_element = doc.at('.snapshot-table2 tr td.snapshot-td2:contains("Forward P/E")')
    return nil unless fpe_element
    
    fpe_text = fpe_element.next_element&.text&.strip
    parse_number(fpe_text)
  end

  def extract_peg(doc)
    peg_element = doc.at('.snapshot-table2 tr td.snapshot-td2:contains("PEG")')
    return nil unless peg_element
    
    peg_text = peg_element.next_element&.text&.strip
    parse_number(peg_text)
  end

  def extract_dividend_yield(doc)
    div_element = doc.at('.snapshot-table2 tr td.snapshot-td2:contains("Dividend %")')
    return nil unless div_element
    
    div_text = div_element.next_element&.text&.strip
    div_text&.gsub('%', '')&.to_f
  end

  def extract_beta(doc)
    beta_element = doc.at('.snapshot-table2 tr td.snapshot-td2:contains("Beta")')
    return nil unless beta_element
    
    beta_text = beta_element.next_element&.text&.strip
    parse_number(beta_text)
  end

  def extract_eps(doc)
    eps_element = doc.at('.snapshot-table2 tr td.snapshot-td2:contains("EPS (ttm)")')
    return nil unless eps_element
    
    eps_text = eps_element.next_element&.text&.strip
    parse_number(eps_text)
  end

  def extract_shares_outstanding(doc)
    shares_element = doc.at('.snapshot-table2 tr td.snapshot-td2:contains("Shs Outstand")')
    return nil unless shares_element
    
    shares_text = shares_element.next_element&.text&.strip
    parse_market_cap(shares_text) # Same parsing logic as market cap
  end

  def extract_target_price(doc)
    target_element = doc.at('.snapshot-table2 tr td.snapshot-td2:contains("Target Price")')
    return nil unless target_element
    
    target_text = target_element.next_element&.text&.strip
    parse_currency(target_text)
  end

  def extract_recommendation(doc)
    rec_element = doc.at('.snapshot-table2 tr td.snapshot-td2:contains("Recomendation")')
    return nil unless rec_element
    
    rec_element.next_element&.text&.strip
  end

  def extract_analyst_rating(doc)
    # This would need to be extracted from a specific analyst section if available
    nil
  end

  def extract_news_date(row)
    date_cell = row.at('td')
    return nil unless date_cell
    
    date_text = date_cell.text.strip
    parse_date(date_text)
  rescue
    nil
  end

  def extract_news_source(row)
    source_element = row.at('td:nth-child(2)')
    source_element&.text&.strip
  end

  # Crypto-specific extraction methods
  def extract_crypto_price(doc)
    # Implement crypto price extraction
    nil
  end

  def extract_crypto_change(doc)
    # Implement crypto change extraction
    nil
  end

  def extract_crypto_volume(doc)
    # Implement crypto volume extraction
    nil
  end

  def extract_crypto_market_cap(doc)
    # Implement crypto market cap extraction
    nil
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

  def parse_market_cap(text)
    parse_number(text)
  end

  def parse_date(text)
    return nil if text.nil? || text.empty?
    
    Date.parse(text)
  rescue
    nil
  end

  def format_news_url(href)
    return href if href&.start_with?('http')
    
    "#{BASE_URI}#{href}"
  end
end