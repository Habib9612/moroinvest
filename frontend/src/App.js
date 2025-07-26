import React, { useState, useEffect } from 'react';
import axios from 'axios';
import SecurityChart from './components/SecurityChart';
import AdvancedChart from './components/AdvancedChart';
import './App.css';
import './components/Chart.css';
import './components/AdvancedChart.css';

const API_BASE_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001';

function App() {
  const [securities, setSecurities] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [serverStatus, setServerStatus] = useState('checking');
  const [finvizData, setFinvizData] = useState({});
  const [cryptoData, setCryptoData] = useState({});
  const [technicalData, setTechnicalData] = useState({});
  const [loadingFinviz, setLoadingFinviz] = useState({});
  const [loadingCrypto, setLoadingCrypto] = useState({});
  const [loadingTechnical, setLoadingTechnical] = useState({});
  const [activeTab, setActiveTab] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [sectorFilter, setSectorFilter] = useState('');
  const [assetTypeFilter, setAssetTypeFilter] = useState('');
  const [screeningFilters, setScreeningFilters] = useState({
    minMarketCap: '',
    maxMarketCap: '',
    minPeRatio: '',
    maxPeRatio: '',
    sector: '',
    assetType: ''
  });
  const [screeningResults, setScreeningResults] = useState([]);
  const [showScreening, setShowScreening] = useState(false);
  const [language, setLanguage] = useState('en');
  const [expandedCharts, setExpandedCharts] = useState({});
  const [chartType, setChartType] = useState('basic'); // 'basic' or 'advanced'

  // Translations
  const translations = {
    en: {
      title: 'moroinvest',
      subtitle: 'Professional Investment Analysis Platform',
      serverOnline: 'Server online',
      serverOffline: 'Server offline',
      securitiesPortfolio: 'Securities Portfolio',
      description: 'Track and analyze your favorite securities with real-time market data from Finviz.',
      allSecurities: 'All Securities',
      stocks: 'Stocks',
      crypto: 'Crypto',
      etfs: 'ETFs',
      search: 'Search...',
      sector: 'Sector',
      allSectors: 'All Sectors',
      getMarketData: 'Get Market Data',
      getCryptoData: 'Get Crypto Data',
      getTechnicalAnalysis: 'Get Technical Analysis',
      showChart: 'Show Chart',
      hideChart: 'Hide Chart',
      basicChart: 'Basic Chart',
      advancedChart: 'Advanced Chart',
      refreshData: 'Refresh Data',
      syncing: 'Syncing...',
      loading: 'Loading...',
      marketData: 'Market Data',
      cryptoData: 'Crypto Data',
      technicalAnalysis: 'Technical Analysis',
      price: 'Price',
      change: 'Change',
      volume: 'Volume',
      marketCap: 'Market Cap',
      peRatio: 'P/E Ratio',
      beta: 'Beta',
      sma20: 'SMA 20',
      sma50: 'SMA 50',
      rsi: 'RSI',
      advancedScreening: 'Advanced Screening',
      screening: 'Screening',
      minMarketCap: 'Min Market Cap',
      maxMarketCap: 'Max Market Cap',
      minPeRatio: 'Min P/E Ratio',
      maxPeRatio: 'Max P/E Ratio',
      applyFilters: 'Apply Filters',
      clearFilters: 'Clear Filters',
      noResults: 'No results found',
      error: 'Error'
    },
    fr: {
      title: 'moroinvest',
      subtitle: 'Plateforme Professionnelle d\'Analyse d\'Investissement',
      serverOnline: 'Serveur en ligne',
      serverOffline: 'Serveur hors ligne',
      securitiesPortfolio: 'Portefeuille de Titres',
      description: 'Suivez et analysez vos titres préférés avec des données de marché en temps réel de Finviz.',
      allSecurities: 'Tous les Titres',
      stocks: 'Actions',
      crypto: 'Crypto',
      etfs: 'ETF',
      search: 'Rechercher...',
      sector: 'Secteur',
      allSectors: 'Tous les Secteurs',
      getMarketData: 'Obtenir Données Marché',
      getCryptoData: 'Obtenir Données Crypto',
      getTechnicalAnalysis: 'Obtenir Analyse Technique',
      showChart: 'Afficher Graphique',
      hideChart: 'Masquer Graphique',
      basicChart: 'Graphique Simple',
      advancedChart: 'Graphique Avancé',
      refreshData: 'Actualiser Données',
      syncing: 'Synchronisation...',
      loading: 'Chargement...',
      marketData: 'Données de Marché',
      cryptoData: 'Données Crypto',
      technicalAnalysis: 'Analyse Technique',
      price: 'Prix',
      change: 'Changement',
      volume: 'Volume',
      marketCap: 'Capitalisation',
      peRatio: 'Ratio P/E',
      beta: 'Beta',
      sma20: 'SMA 20',
      sma50: 'SMA 50',
      rsi: 'RSI',
      advancedScreening: 'Filtrage Avancé',
      screening: 'Filtrage',
      minMarketCap: 'Capitalisation Min',
      maxMarketCap: 'Capitalisation Max',
      minPeRatio: 'Ratio P/E Min',
      maxPeRatio: 'Ratio P/E Max',
      applyFilters: 'Appliquer Filtres',
      clearFilters: 'Effacer Filtres',
      noResults: 'Aucun résultat trouvé',
      error: 'Erreur'
    }
  };

  const t = translations[language];

  // Check server health
  useEffect(() => {
    const checkServerHealth = async () => {
      try {
        const response = await axios.get(`${API_BASE_URL}/up`);
        setServerStatus('online');
      } catch (error) {
        setServerStatus('offline');
      }
    };

    checkServerHealth();
    const interval = setInterval(checkServerHealth, 30000); // Check every 30 seconds
    return () => clearInterval(interval);
  }, []);

  // Fetch securities
  useEffect(() => {
    const fetchSecurities = async () => {
      try {
        setLoading(true);
        const params = new URLSearchParams();
        if (searchQuery) params.append('q', searchQuery);
        if (sectorFilter) params.append('sector', sectorFilter);
        if (assetTypeFilter) params.append('asset_type', assetTypeFilter);
        
        const response = await axios.get(`${API_BASE_URL}/securities?${params}`);
        setSecurities(response.data);
        setError(null);
      } catch (error) {
        setError('Failed to fetch securities. Please check if the server is running.');
        console.error('Error fetching securities:', error);
      } finally {
        setLoading(false);
      }
    };

    if (serverStatus === 'online') {
      fetchSecurities();
    }
  }, [serverStatus, searchQuery, sectorFilter, assetTypeFilter]);

  // Fetch Finviz data for a specific security
  const fetchFinvizData = async (ticker) => {
    try {
      setLoadingFinviz(prev => ({ ...prev, [ticker]: true }));
      const response = await axios.get(`${API_BASE_URL}/securities/${ticker}/finviz_data`);
      setFinvizData(prev => ({ ...prev, [ticker]: response.data }));
    } catch (error) {
      console.error(`Error fetching Finviz data for ${ticker}:`, error);
      setFinvizData(prev => ({ 
        ...prev, 
        [ticker]: { error: 'Failed to fetch Finviz data' } 
      }));
    } finally {
      setLoadingFinviz(prev => ({ ...prev, [ticker]: false }));
    }
  };

  // Fetch crypto data for a specific security
  const fetchCryptoData = async (ticker) => {
    try {
      setLoadingCrypto(prev => ({ ...prev, [ticker]: true }));
      const response = await axios.get(`${API_BASE_URL}/securities/${ticker}/crypto_data`);
      setCryptoData(prev => ({ ...prev, [ticker]: response.data }));
    } catch (error) {
      console.error(`Error fetching crypto data for ${ticker}:`, error);
      setCryptoData(prev => ({ 
        ...prev, 
        [ticker]: { error: 'Failed to fetch crypto data' } 
      }));
    } finally {
      setLoadingCrypto(prev => ({ ...prev, [ticker]: false }));
    }
  };

  // Fetch technical analysis for a specific security
  const fetchTechnicalData = async (ticker) => {
    try {
      setLoadingTechnical(prev => ({ ...prev, [ticker]: true }));
      const response = await axios.get(`${API_BASE_URL}/securities/${ticker}/technical_analysis`);
      setTechnicalData(prev => ({ ...prev, [ticker]: response.data }));
    } catch (error) {
      console.error(`Error fetching technical analysis for ${ticker}:`, error);
      setTechnicalData(prev => ({ 
        ...prev, 
        [ticker]: { error: 'Failed to fetch technical analysis' } 
      }));
    } finally {
      setLoadingTechnical(prev => ({ ...prev, [ticker]: false }));
    }
  };

  // Sync Finviz data
  const syncFinvizData = async (ticker) => {
    try {
      setLoadingFinviz(prev => ({ ...prev, [ticker]: true }));
      const response = await axios.post(`${API_BASE_URL}/securities/${ticker}/sync_finviz`);
      if (response.data.success) {
        // Refresh the data after sync
        await fetchFinvizData(ticker);
      }
    } catch (error) {
      console.error(`Error syncing Finviz data for ${ticker}:`, error);
    } finally {
      setLoadingFinviz(prev => ({ ...prev, [ticker]: false }));
    }
  };

  // Advanced screening
  const performAdvancedScreening = async () => {
    try {
      const params = new URLSearchParams();
      if (screeningFilters.minMarketCap) params.append('min_market_cap', screeningFilters.minMarketCap);
      if (screeningFilters.maxMarketCap) params.append('max_market_cap', screeningFilters.maxMarketCap);
      if (screeningFilters.minPeRatio) params.append('min_pe_ratio', screeningFilters.minPeRatio);
      if (screeningFilters.maxPeRatio) params.append('max_pe_ratio', screeningFilters.maxPeRatio);
      if (screeningFilters.sector) params.append('sector', screeningFilters.sector);
      if (screeningFilters.assetType) params.append('asset_type', screeningFilters.assetType);
      
      const response = await axios.get(`${API_BASE_URL}/screening?${params}`);
      setScreeningResults(response.data);
      setShowScreening(true);
    } catch (error) {
      console.error('Error performing advanced screening:', error);
    }
  };

  // Clear screening filters
  const clearScreeningFilters = () => {
    setScreeningFilters({
      minMarketCap: '',
      maxMarketCap: '',
      minPeRatio: '',
      maxPeRatio: '',
      sector: '',
      assetType: ''
    });
    setShowScreening(false);
    setScreeningResults([]);
  };

  // Toggle chart display
  const toggleChart = (ticker) => {
    setExpandedCharts(prev => ({
      ...prev,
      [ticker]: !prev[ticker]
    }));
  };

  // Filter securities based on active tab
  const getFilteredSecurities = () => {
    if (showScreening) {
      return screeningResults;
    }
    
    switch (activeTab) {
      case 'stocks':
        return securities.filter(s => s.asset_type === 'stock');
      case 'crypto':
        return securities.filter(s => s.asset_type === 'crypto');
      case 'etfs':
        return securities.filter(s => s.asset_type === 'etf');
      default:
        return securities;
    }
  };

  // Format data for display
  const formatFinvizData = (data) => {
    if (!data || !data.stock) return null;
    
    const stock = data.stock;
    return {
      price: stock.price || 'N/A',
      change: stock.change || 'N/A',
      volume: stock.volume || 'N/A',
      marketCap: stock.market_cap || stock['market cap'] || 'N/A',
      peRatio: stock.pe_ratio || stock['p/e'] || 'N/A',
      beta: stock.beta || 'N/A'
    };
  };

  const formatCryptoData = (data) => {
    if (!data || !data.crypto) return null;
    
    const crypto = data.crypto;
    return {
      price: crypto.price || 'N/A',
      change: crypto.change || 'N/A',
      volume: crypto.volume || 'N/A',
      marketCap: crypto.market_cap || 'N/A'
    };
  };

  const formatTechnicalData = (data) => {
    if (!data) return null;
    
    return {
      sma20: data.sma_20 ? data.sma_20.toFixed(2) : 'N/A',
      sma50: data.sma_50 ? data.sma_50.toFixed(2) : 'N/A',
      rsi: data.rsi ? data.rsi.toFixed(2) : 'N/A',
      bollingerUpper: data.bollinger_upper ? data.bollinger_upper.toFixed(2) : 'N/A',
      bollingerLower: data.bollinger_lower ? data.bollinger_lower.toFixed(2) : 'N/A'
    };
  };

  // Get unique sectors
  const getUniqueSectors = () => {
    const sectors = securities.map(s => s.sector).filter(Boolean);
    return [...new Set(sectors)];
  };

  if (loading) {
    return (
      <div className="App">
        <header className="header">
          <div className="container">
            <h1>{t.title}</h1>
            <p>{t.subtitle}</p>
          </div>
        </header>
        <main className="main-content">
          <div className="container">
            <div className="loading">{t.loading}</div>
          </div>
        </main>
      </div>
    );
  }

  if (error) {
    return (
      <div className="App">
        <header className="header">
          <div className="container">
            <h1>{t.title}</h1>
            <p>{t.subtitle}</p>
            <span className={`status-indicator ${serverStatus === 'online' ? 'status-online' : 'status-offline'}`}>
              {serverStatus === 'online' ? t.serverOnline : t.serverOffline}
            </span>
          </div>
        </header>
        <main className="main-content">
          <div className="container">
            <div className="error">{error}</div>
          </div>
        </main>
      </div>
    );
  }

  return (
    <div className="App">
      <header className="header">
        <div className="container">
          <h1>{t.title}</h1>
          <p>{t.subtitle}</p>
          <div className="header-controls">
            <select 
              value={language} 
              onChange={(e) => setLanguage(e.target.value)}
              className="language-selector"
            >
              <option value="en">English</option>
              <option value="fr">Français</option>
            </select>
            <span className={`status-indicator ${serverStatus === 'online' ? 'status-online' : 'status-offline'}`}>
              {serverStatus === 'online' ? t.serverOnline : t.serverOffline}
            </span>
          </div>
        </div>
      </header>
      
      <main className="main-content">
        <div className="container">
          <div className="content-header">
            <h2>{t.securitiesPortfolio}</h2>
            <p>{t.description}</p>
          </div>
          
          {/* Tabs */}
          <div className="tabs">
            <button 
              className={`tab ${activeTab === 'all' ? 'active' : ''}`}
              onClick={() => setActiveTab('all')}
            >
              {t.allSecurities}
            </button>
            <button 
              className={`tab ${activeTab === 'stocks' ? 'active' : ''}`}
              onClick={() => setActiveTab('stocks')}
            >
              {t.stocks}
            </button>
            <button 
              className={`tab ${activeTab === 'crypto' ? 'active' : ''}`}
              onClick={() => setActiveTab('crypto')}
            >
              {t.crypto}
            </button>
            <button 
              className={`tab ${activeTab === 'etfs' ? 'active' : ''}`}
              onClick={() => setActiveTab('etfs')}
            >
              {t.etfs}
            </button>
            <button 
              className={`tab ${showScreening ? 'active' : ''}`}
              onClick={() => setShowScreening(true)}
            >
              {t.screening}
            </button>
          </div>
          
          {/* Filters */}
          <div className="filters">
            <input
              type="text"
              placeholder={t.search}
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="search-input"
            />
            <select 
              value={sectorFilter} 
              onChange={(e) => setSectorFilter(e.target.value)}
              className="sector-filter"
            >
              <option value="">{t.allSectors}</option>
              {getUniqueSectors().map(sector => (
                <option key={sector} value={sector}>{sector}</option>
              ))}
            </select>
          </div>
          
          {/* Advanced Screening */}
          {showScreening && (
            <div className="screening-panel">
              <h3>{t.advancedScreening}</h3>
              <div className="screening-filters">
                <input
                  type="number"
                  placeholder={t.minMarketCap}
                  value={screeningFilters.minMarketCap}
                  onChange={(e) => setScreeningFilters(prev => ({ ...prev, minMarketCap: e.target.value }))}
                />
                <input
                  type="number"
                  placeholder={t.maxMarketCap}
                  value={screeningFilters.maxMarketCap}
                  onChange={(e) => setScreeningFilters(prev => ({ ...prev, maxMarketCap: e.target.value }))}
                />
                <input
                  type="number"
                  placeholder={t.minPeRatio}
                  value={screeningFilters.minPeRatio}
                  onChange={(e) => setScreeningFilters(prev => ({ ...prev, minPeRatio: e.target.value }))}
                />
                <input
                  type="number"
                  placeholder={t.maxPeRatio}
                  value={screeningFilters.maxPeRatio}
                  onChange={(e) => setScreeningFilters(prev => ({ ...prev, maxPeRatio: e.target.value }))}
                />
                <select
                  value={screeningFilters.sector}
                  onChange={(e) => setScreeningFilters(prev => ({ ...prev, sector: e.target.value }))}
                >
                  <option value="">{t.allSectors}</option>
                  {getUniqueSectors().map(sector => (
                    <option key={sector} value={sector}>{sector}</option>
                  ))}
                </select>
                <select
                  value={screeningFilters.assetType}
                  onChange={(e) => setScreeningFilters(prev => ({ ...prev, assetType: e.target.value }))}
                >
                  <option value="">All Types</option>
                  <option value="stock">Stock</option>
                  <option value="crypto">Crypto</option>
                  <option value="etf">ETF</option>
                </select>
              </div>
              <div className="screening-actions">
                <button className="btn btn-primary" onClick={performAdvancedScreening}>
                  {t.applyFilters}
                </button>
                <button className="btn btn-secondary" onClick={clearScreeningFilters}>
                  {t.clearFilters}
                </button>
              </div>
            </div>
          )}
          
          {/* Securities Grid */}
          <div className="securities-grid">
            {getFilteredSecurities().map((security) => (
              <div key={security.ticker} className="security-card">
                <div className="security-ticker">{security.ticker}</div>
                <div className="security-name">{security.name}</div>
                <div className="security-type">{security.asset_type?.toUpperCase()}</div>
                {security.sector && (
                  <div className="security-sector">{security.sector}</div>
                )}
                
                <div className="security-actions">
                  <button
                    className="btn btn-primary"
                    onClick={() => fetchFinvizData(security.ticker)}
                    disabled={loadingFinviz[security.ticker]}
                  >
                    {loadingFinviz[security.ticker] ? t.loading : t.getMarketData}
                  </button>
                  
                  <button
                    className="btn btn-secondary"
                    onClick={() => toggleChart(security.ticker)}
                  >
                    {expandedCharts[security.ticker] ? t.hideChart : t.showChart}
                  </button>
                  
                  {expandedCharts[security.ticker] && (
                    <div style={{display: 'flex', gap: '0.5rem'}}>
                      <button
                        className={`btn btn-sm ${chartType === 'basic' ? 'btn-primary' : 'btn-secondary'}`}
                        onClick={() => setChartType('basic')}
                      >
                        {t.basicChart}
                      </button>
                      <button
                        className={`btn btn-sm ${chartType === 'advanced' ? 'btn-primary' : 'btn-secondary'}`}
                        onClick={() => setChartType('advanced')}
                      >
                        {t.advancedChart}
                      </button>
                    </div>
                  )}
                  
                  {security.asset_type === 'crypto' && (
                    <button
                      className="btn btn-accent"
                      onClick={() => fetchCryptoData(security.ticker)}
                      disabled={loadingCrypto[security.ticker]}
                      style={{background: '#7c3aed'}}
                    >
                      {loadingCrypto[security.ticker] ? t.loading : t.getCryptoData}
                    </button>
                  )}
                  
                  {security.asset_type === 'stock' && (
                    <button
                      className="btn btn-accent"
                      onClick={() => fetchTechnicalData(security.ticker)}
                      disabled={loadingTechnical[security.ticker]}
                      style={{background: '#0ea5e9'}}
                    >
                      {loadingTechnical[security.ticker] ? t.loading : t.getTechnicalAnalysis}
                    </button>
                  )}
                  
                  {(!finvizData[security.ticker]?.synced_at || 
                    new Date(finvizData[security.ticker].synced_at) < new Date(Date.now() - 15 * 60 * 1000)) && (
                    <button
                      className="btn btn-primary"
                      onClick={() => syncFinvizData(security.ticker)}
                      disabled={loadingFinviz[security.ticker]}
                      style={{background: '#059669'}}
                    >
                      {loadingFinviz[security.ticker] ? t.syncing : t.refreshData}
                    </button>
                  )}
                </div>
                
                {/* Chart Display */}
                {expandedCharts[security.ticker] && (
                  <div style={{marginTop: '1.5rem'}}>
                    <SecurityChart 
                      ticker={security.ticker}
                      finvizData={finvizData[security.ticker]}
                      technicalData={technicalData[security.ticker]}
                    />
                  </div>
                )}
                
                {/* Market Data */}
                {finvizData[security.ticker] && !finvizData[security.ticker].error && (
                  <div className="data-section">
                    <h4>{t.marketData}</h4>
                    {(() => {
                      const data = formatFinvizData(finvizData[security.ticker]);
                      return data ? (
                        <div className="data-grid">
                          <div><strong>{t.price}:</strong> {data.price}</div>
                          <div><strong>{t.change}:</strong> {data.change}</div>
                          <div><strong>{t.volume}:</strong> {data.volume}</div>
                          <div><strong>{t.marketCap}:</strong> {data.marketCap}</div>
                          <div><strong>{t.peRatio}:</strong> {data.peRatio}</div>
                          <div><strong>{t.beta}:</strong> {data.beta}</div>
                          <button
                            className="btn btn-sm"
                            onClick={() => syncFinvizData(security.ticker)}
                            disabled={loadingFinviz[security.ticker]}
                          >
                            {loadingFinviz[security.ticker] ? t.syncing : t.refreshData}
                          </button>
                        </div>
                      ) : (
                        <p>No market data available</p>
                      );
                    })()}
                  </div>
                )}
                
                {/* Crypto Data */}
                {cryptoData[security.ticker] && !cryptoData[security.ticker].error && (
                  <div className="data-section">
                    <h4>{t.cryptoData}</h4>
                    {(() => {
                      const data = formatCryptoData(cryptoData[security.ticker]);
                      return data ? (
                        <div className="data-grid">
                          <div><strong>{t.price}:</strong> {data.price}</div>
                          <div><strong>{t.change}:</strong> {data.change}</div>
                          <div><strong>{t.volume}:</strong> {data.volume}</div>
                          <div><strong>{t.marketCap}:</strong> {data.marketCap}</div>
                        </div>
                      ) : (
                        <p>No crypto data available</p>
                      );
                    })()}
                  </div>
                )}
                
                {/* Technical Analysis */}
                {technicalData[security.ticker] && !technicalData[security.ticker].error && (
                  <div className="data-section">
                    <h4>{t.technicalAnalysis}</h4>
                    {(() => {
                      const data = formatTechnicalData(technicalData[security.ticker]);
                      return data ? (
                        <div className="data-grid">
                          <div><strong>{t.sma20}:</strong> {data.sma20}</div>
                          <div><strong>{t.sma50}:</strong> {data.sma50}</div>
                          <div><strong>{t.rsi}:</strong> {data.rsi}</div>
                          <div><strong>Bollinger Upper:</strong> {data.bollingerUpper}</div>
                          <div><strong>Bollinger Lower:</strong> {data.bollingerLower}</div>
                        </div>
                      ) : (
                        <p>No technical analysis available</p>
                      );
                    })()}
                  </div>
                )}
                
                {/* Error Messages */}
                {(finvizData[security.ticker]?.error || cryptoData[security.ticker]?.error || technicalData[security.ticker]?.error) && (
                  <div className="data-section">
                    <h4>{t.error}</h4>
                    <p>{finvizData[security.ticker]?.error || cryptoData[security.ticker]?.error || technicalData[security.ticker]?.error}</p>
                  </div>
                )}
              </div>
            ))}
          </div>
          
          {getFilteredSecurities().length === 0 && (
            <div className="no-results">
              <div className="no-results-icon">📈</div>
              <h3>{t.noResults}</h3>
              <p>Try adjusting your search criteria or filters.</p>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}

export default App;