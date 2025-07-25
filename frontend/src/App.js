import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './App.css';

const API_BASE_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001';

function App() {
  const [securities, setSecurities] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [serverStatus, setServerStatus] = useState('checking');
  const [finvizData, setFinvizData] = useState({});
  const [loadingFinviz, setLoadingFinviz] = useState({});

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
        const response = await axios.get(`${API_BASE_URL}/securities`);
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
  }, [serverStatus]);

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

  if (loading) {
    return (
      <div className="App">
        <header className="header">
          <div className="container">
            <h1>moroinvest</h1>
            <p>Professional Investment Analysis Platform</p>
          </div>
        </header>
        <main className="main-content">
          <div className="container">
            <div className="loading">Loading securities...</div>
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
            <h1>moroinvest</h1>
            <p>Professional Investment Analysis Platform</p>
            <span className={`status-indicator ${serverStatus === 'online' ? 'status-online' : 'status-offline'}`}>
              Server {serverStatus}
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
          <h1>moroinvest</h1>
          <p>Professional Investment Analysis Platform</p>
          <span className={`status-indicator ${serverStatus === 'online' ? 'status-online' : 'status-offline'}`}>
            Server {serverStatus}
          </span>
        </div>
      </header>
      
      <main className="main-content">
        <div className="container">
          <h2>Securities Portfolio</h2>
          <p>Track and analyze your favorite securities with real-time market data from Finviz.</p>
          
          <div className="securities-grid">
            {securities.map((security) => (
              <div key={security.ticker} className="security-card">
                <div className="security-ticker">{security.ticker}</div>
                <div className="security-name">{security.name}</div>
                {security.sector && (
                  <div className="security-sector">{security.sector}</div>
                )}
                
                <button
                  className="btn"
                  onClick={() => fetchFinvizData(security.ticker)}
                  disabled={loadingFinviz[security.ticker]}
                >
                  {loadingFinviz[security.ticker] ? 'Loading...' : 'Get Market Data'}
                </button>
                
                {finvizData[security.ticker] && !finvizData[security.ticker].error && (
                  <div className="finviz-data">
                    <h4>Market Data</h4>
                    {(() => {
                      const data = formatFinvizData(finvizData[security.ticker]);
                      return data ? (
                        <div>
                          <p><strong>Price:</strong> {data.price}</p>
                          <p><strong>Change:</strong> {data.change}</p>
                          <p><strong>Volume:</strong> {data.volume}</p>
                          <p><strong>Market Cap:</strong> {data.marketCap}</p>
                          <p><strong>P/E Ratio:</strong> {data.peRatio}</p>
                          <p><strong>Beta:</strong> {data.beta}</p>
                          <button
                            className="btn"
                            onClick={() => syncFinvizData(security.ticker)}
                            disabled={loadingFinviz[security.ticker]}
                            style={{ marginTop: '0.5rem', padding: '0.5rem 1rem', fontSize: '0.9rem' }}
                          >
                            {loadingFinviz[security.ticker] ? 'Syncing...' : 'Refresh Data'}
                          </button>
                        </div>
                      ) : (
                        <p>No market data available</p>
                      );
                    })()}
                  </div>
                )}
                
                {finvizData[security.ticker] && finvizData[security.ticker].error && (
                  <div className="finviz-data">
                    <h4>Error</h4>
                    <p>{finvizData[security.ticker].error}</p>
                  </div>
                )}
              </div>
            ))}
          </div>
          
          {securities.length === 0 && (
            <div className="loading">
              No securities found. The database might be empty.
            </div>
          )}
        </div>
      </main>
    </div>
  );
}

export default App;