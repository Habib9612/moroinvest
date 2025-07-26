import React, { useState, useEffect } from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  ReferenceLine,
  Area,
  AreaChart,
  BarChart,
  Bar,
  ComposedChart
} from 'recharts';

const AdvancedChart = ({ ticker, finvizData, technicalData, cryptoData }) => {
  const [chartData, setChartData] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [timeframe, setTimeframe] = useState('1M');
  const [chartType, setChartType] = useState('line');
  const [indicators, setIndicators] = useState({
    sma20: true,
    sma50: false,
    rsi: false,
    bollinger: false,
    volume: false
  });

  useEffect(() => {
    if (ticker) {
      generateAdvancedChartData();
    }
  }, [ticker, finvizData, technicalData, cryptoData, timeframe]);

  const generateAdvancedChartData = () => {
    setLoading(true);
    setError(null);

    try {
      const dataPoints = getDataPointsForTimeframe(timeframe);
      const basePrice = getBasePrice();
      
      const data = [];
      let currentPrice = basePrice;
      let volume = 1000000;
      
      for (let i = 0; i < dataPoints; i++) {
        const date = new Date();
        date.setDate(date.getDate() - (dataPoints - i));
        
        // Generate realistic price movement with trends
        const trendFactor = Math.sin(i / 10) * 0.02;
        const randomFactor = (Math.random() - 0.5) * 0.05;
        const priceChange = trendFactor + randomFactor;
        
        currentPrice *= (1 + priceChange);
        volume = Math.floor(volume * (0.8 + Math.random() * 0.4));
        
        // Calculate technical indicators
        const sma20 = calculateSMA(data, 20, 'price');
        const sma50 = calculateSMA(data, 50, 'price');
        const rsi = calculateRSI(data, 14);
        const bollinger = calculateBollingerBands(data, 20);
        
        const point = {
          date: date.toISOString().split('T')[0],
          timestamp: date.getTime(),
          price: currentPrice,
          volume: volume,
          high: currentPrice * 1.02,
          low: currentPrice * 0.98,
          open: data[i-1]?.price || currentPrice,
          close: currentPrice,
          sma20: sma20,
          sma50: sma50,
          rsi: rsi,
          bollingerUpper: bollinger.upper,
          bollingerLower: bollinger.lower,
          bollingerMiddle: bollinger.middle,
          macd: calculateMACD(data, i),
          signal: calculateSignal(data, i)
        };
        
        data.push(point);
      }
      
      setChartData(data);
    } catch (err) {
      setError('Failed to generate chart data');
      console.error('Advanced chart data generation error:', err);
    } finally {
      setLoading(false);
    }
  };

  const getBasePrice = () => {
    if (finvizData?.stock?.price) {
      return parseFloat(finvizData.stock.price);
    } else if (cryptoData?.crypto?.price) {
      return parseFloat(cryptoData.crypto.price);
    }
    return 100;
  };

  const getDataPointsForTimeframe = (timeframe) => {
    const points = {
      '1D': 24,
      '1W': 7,
      '1M': 30,
      '3M': 90,
      '6M': 180,
      '1Y': 365,
      '2Y': 730
    };
    return points[timeframe] || 30;
  };

  const calculateSMA = (data, period, field) => {
    if (data.length < period) return null;
    const values = data.slice(-period).map(item => item[field]);
    return values.reduce((sum, val) => sum + val, 0) / period;
  };

  const calculateRSI = (data, period = 14) => {
    if (data.length < period + 1) return 50;
    
    let gains = 0;
    let losses = 0;
    
    for (let i = data.length - period; i < data.length; i++) {
      const change = data[i].price - data[i-1].price;
      if (change > 0) gains += change;
      else losses += Math.abs(change);
    }
    
    const avgGain = gains / period;
    const avgLoss = losses / period;
    
    if (avgLoss === 0) return 100;
    
    const rs = avgGain / avgLoss;
    return 100 - (100 / (1 + rs));
  };

  const calculateBollingerBands = (data, period = 20) => {
    if (data.length < period) return { upper: null, lower: null, middle: null };
    
    const prices = data.slice(-period).map(item => item.price);
    const mean = prices.reduce((sum, price) => sum + price, 0) / period;
    const variance = prices.reduce((sum, price) => sum + Math.pow(price - mean, 2), 0) / period;
    const stdDev = Math.sqrt(variance);
    
    return {
      upper: mean + (stdDev * 2),
      lower: mean - (stdDev * 2),
      middle: mean
    };
  };

  const calculateMACD = (data, index) => {
    // Simplified MACD calculation
    const ema12 = calculateEMA(data, 12, index);
    const ema26 = calculateEMA(data, 26, index);
    return ema12 - ema26;
  };

  const calculateSignal = (data, index) => {
    // Signal line is EMA of MACD
    return calculateEMA(data, 9, index, 'macd');
  };

  const calculateEMA = (data, period, index, field = 'price') => {
    if (index < period) return data[index][field];
    
    const multiplier = 2 / (period + 1);
    let ema = data[index - period][field];
    
    for (let i = index - period + 1; i <= index; i++) {
      ema = (data[i][field] * multiplier) + (ema * (1 - multiplier));
    }
    
    return ema;
  };

  const toggleIndicator = (indicator) => {
    setIndicators(prev => ({
      ...prev,
      [indicator]: !prev[indicator]
    }));
  };

  const formatXAxisLabel = (tickItem) => {
    if (timeframe === '1D') {
      return new Date(tickItem).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    }
    return new Date(tickItem).toLocaleDateString();
  };

  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      return (
        <div className="advanced-chart-tooltip">
          <p className="tooltip-label">{`${formatXAxisLabel(label)}`}</p>
          {payload.map((pld, index) => (
            <p key={index} className="tooltip-item" style={{ color: pld.color }}>
              {`${pld.name}: ${typeof pld.value === 'number' ? pld.value.toFixed(2) : pld.value}`}
            </p>
          ))}
        </div>
      );
    }
    return null;
  };

  const renderChart = () => {
    if (chartType === 'candlestick') {
      return (
        <ResponsiveContainer width="100%" height={400}>
          <ComposedChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis 
              dataKey="timestamp" 
              type="number" 
              scale="time" 
              domain={['dataMin', 'dataMax']}
              tickFormatter={formatXAxisLabel}
              stroke="#64748b"
            />
            <YAxis stroke="#64748b" />
            <Tooltip content={<CustomTooltip />} />
            <Legend />
            
            {/* Candlestick simulation using bars */}
            <Bar dataKey="high" fill="#10b981" />
            <Bar dataKey="low" fill="#ef4444" />
            
            {indicators.sma20 && (
              <Line
                type="monotone"
                dataKey="sma20"
                stroke="#f59e0b"
                strokeWidth={2}
                dot={false}
                name="SMA 20"
              />
            )}
            
            {indicators.sma50 && (
              <Line
                type="monotone"
                dataKey="sma50"
                stroke="#ef4444"
                strokeWidth={2}
                dot={false}
                name="SMA 50"
              />
            )}
          </ComposedChart>
        </ResponsiveContainer>
      );
    }

    if (chartType === 'area') {
      return (
        <ResponsiveContainer width="100%" height={400}>
          <AreaChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="date" stroke="#64748b" />
            <YAxis stroke="#64748b" />
            <Tooltip content={<CustomTooltip />} />
            <Legend />
            
            <Area
              type="monotone"
              dataKey="price"
              stroke="#667eea"
              fill="#667eea"
              fillOpacity={0.3}
              strokeWidth={2}
              name="Price"
            />
            
            {indicators.sma20 && (
              <Area
                type="monotone"
                dataKey="sma20"
                stroke="#f59e0b"
                fill="transparent"
                strokeWidth={1}
                strokeDasharray="5 5"
                name="SMA 20"
              />
            )}
          </AreaChart>
        </ResponsiveContainer>
      );
    }

    // Default line chart
    return (
      <ResponsiveContainer width="100%" height={400}>
        <LineChart data={chartData}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis dataKey="date" stroke="#64748b" />
          <YAxis stroke="#64748b" />
          <Tooltip content={<CustomTooltip />} />
          <Legend />
          
          <Line
            type="monotone"
            dataKey="price"
            stroke="#667eea"
            strokeWidth={3}
            dot={false}
            name="Price"
          />
          
          {indicators.sma20 && (
            <Line
              type="monotone"
              dataKey="sma20"
              stroke="#f59e0b"
              strokeWidth={2}
              dot={false}
              strokeDasharray="5 5"
              name="SMA 20"
            />
          )}
          
          {indicators.sma50 && (
            <Line
              type="monotone"
              dataKey="sma50"
              stroke="#ef4444"
              strokeWidth={2}
              dot={false}
              strokeDasharray="10 5"
              name="SMA 50"
            />
          )}
          
          {indicators.bollinger && (
            <>
              <Line
                type="monotone"
                dataKey="bollingerUpper"
                stroke="#8b5cf6"
                strokeWidth={1}
                dot={false}
                strokeDasharray="3 3"
                name="Bollinger Upper"
              />
              <Line
                type="monotone"
                dataKey="bollingerLower"
                stroke="#8b5cf6"
                strokeWidth={1}
                dot={false}
                strokeDasharray="3 3"
                name="Bollinger Lower"
              />
            </>
          )}
          
          {indicators.rsi && technicalData?.rsi && (
            <>
              <ReferenceLine y={70} stroke="#ef4444" strokeDasharray="2 2" />
              <ReferenceLine y={30} stroke="#10b981" strokeDasharray="2 2" />
            </>
          )}
        </LineChart>
      </ResponsiveContainer>
    );
  };

  const renderVolumeChart = () => {
    if (!indicators.volume) return null;
    
    return (
      <div className="volume-chart">
        <h4>Volume</h4>
        <ResponsiveContainer width="100%" height={150}>
          <BarChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="date" stroke="#64748b" />
            <YAxis stroke="#64748b" />
            <Tooltip />
            <Bar dataKey="volume" fill="#64748b" fillOpacity={0.7} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    );
  };

  const renderRSIChart = () => {
    if (!indicators.rsi) return null;
    
    return (
      <div className="rsi-chart">
        <h4>RSI (14)</h4>
        <ResponsiveContainer width="100%" height={150}>
          <LineChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="date" stroke="#64748b" />
            <YAxis domain={[0, 100]} stroke="#64748b" />
            <Tooltip />
            <Line
              type="monotone"
              dataKey="rsi"
              stroke="#8b5cf6"
              strokeWidth={2}
              dot={false}
              name="RSI"
            />
            <ReferenceLine y={70} stroke="#ef4444" strokeDasharray="2 2" />
            <ReferenceLine y={30} stroke="#10b981" strokeDasharray="2 2" />
          </LineChart>
        </ResponsiveContainer>
      </div>
    );
  };

  if (loading) {
    return (
      <div className="advanced-chart-container">
        <div className="chart-loading">
          <div className="loading-spinner"></div>
          <p>Loading advanced chart...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="advanced-chart-container">
        <div className="chart-error">
          <p>Error: {error}</p>
          <button onClick={generateAdvancedChartData} className="btn btn-primary">
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="advanced-chart-container">
      <div className="chart-header">
        <h3>{ticker} - Advanced Chart</h3>
        <div className="chart-controls">
          <div className="timeframe-selector">
            {['1D', '1W', '1M', '3M', '6M', '1Y', '2Y'].map(tf => (
              <button
                key={tf}
                className={`timeframe-btn ${timeframe === tf ? 'active' : ''}`}
                onClick={() => setTimeframe(tf)}
              >
                {tf}
              </button>
            ))}
          </div>
          
          <div className="chart-type-selector">
            <select value={chartType} onChange={(e) => setChartType(e.target.value)}>
              <option value="line">Line Chart</option>
              <option value="area">Area Chart</option>
              <option value="candlestick">Candlestick</option>
            </select>
          </div>
        </div>
      </div>
      
      <div className="indicators-panel">
        <h4>Technical Indicators</h4>
        <div className="indicators-grid">
          {Object.entries(indicators).map(([key, value]) => (
            <label key={key} className="indicator-checkbox">
              <input
                type="checkbox"
                checked={value}
                onChange={() => toggleIndicator(key)}
              />
              {key.toUpperCase()}
            </label>
          ))}
        </div>
      </div>
      
      <div className="main-chart">
        {renderChart()}
      </div>
      
      {renderVolumeChart()}
      {renderRSIChart()}
      
      <div className="chart-stats">
        <div className="stats-grid">
          <div className="stat">
            <span className="stat-label">Current Price:</span>
            <span className="stat-value">${chartData[chartData.length - 1]?.price.toFixed(2)}</span>
          </div>
          <div className="stat">
            <span className="stat-label">24h Change:</span>
            <span className="stat-value">
              {chartData.length > 1 ? 
                `${((chartData[chartData.length - 1].price - chartData[chartData.length - 2].price) / chartData[chartData.length - 2].price * 100).toFixed(2)}%` : 
                'N/A'
              }
            </span>
          </div>
          <div className="stat">
            <span className="stat-label">Volume:</span>
            <span className="stat-value">{chartData[chartData.length - 1]?.volume.toLocaleString()}</span>
          </div>
          <div className="stat">
            <span className="stat-label">RSI:</span>
            <span className="stat-value">{chartData[chartData.length - 1]?.rsi.toFixed(2)}</span>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AdvancedChart;