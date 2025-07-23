class FinvizSyncJob < ApplicationJob
  queue_as :default
  
  # Retry up to 3 times with exponential backoff
  retry_on StandardError, wait: :exponentially_longer, attempts: 3

  def perform(security_id)
    security = Security.find(security_id)
    
    Rails.logger.info "Starting Finviz sync for #{security.ticker}"
    
    if security.sync_finviz_data
      Rails.logger.info "Successfully synced Finviz data for #{security.ticker}"
    else
      Rails.logger.error "Failed to sync Finviz data for #{security.ticker}"
      raise "Finviz sync failed for #{security.ticker}"
    end
    
    # Add delay to respect rate limits
    sleep(ENV.fetch('FINVIZ_REQUEST_INTERVAL', '5').to_i)
  end
end