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
  ReferenceLine
} from 'recharts';

const SecurityChart = ({ ticker, finvizData, technicalData }) => {
  const [chartData, setChartData] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [timeframe, setTimeframe] = useState('1M');

  useEffect(() => {
    if (ticker) {
      generateChartData();
    }
  }, [ticker, finvizData, technicalData, timeframe]);

  const generateChartData = () => {
    setLoading(true);
    setError(null);

    try {
      // Generate sample price data with technical indicators
      const dataPoints = getDataPointsForTimeframe(timeframe);
      const basePrice = finvizData?.stock?.price ? parseFloat(finvizData.stock.price) : 100;
      
      const data = [];
      for (let i = 0; i < dataPoints; i++) {
        const date = new Date();
        date.setDate(date.getDate() - (dataPoints - i));
        
        // Generate realistic price movement
        const variation = (Math.random() - 0.5) * 0.1; // ±5% variation
        const price = basePrice * (1 + variation * (i / dataPoints));
        
        // Calculate technical indicators
        const sma20 = technicalData?.sma_20 ? 
          technicalData.sma_20 * (1 + variation * 0.5) : 
          price * 0.98;
        const sma50 = technicalData?.sma_50 ? 
          technicalData.sma_50 * (1 + variation * 0.3) : 
          price * 0.96;
        
        data.push({
          date: date.toISOString().split('T')[0],
          price: price,
          sma20: sma20,
          sma50: sma50,
          volume: Math.floor(Math.random() * 1000000) + 500000,
          rsi: technicalData?.rsi ? 
            technicalData.rsi + (Math.random() - 0.5) * 10 : 
            50 + (Math.random() - 0.5) * 30
        });
      }
      
      setChartData(data);
    } catch (err) {
      setError('Failed to generate chart data');
      console.error('Chart data generation error:', err);
    } finally {
      setLoading(false);
    }
  };

  const getDataPointsForTimeframe = (timeframe) => {
    switch (timeframe) {
      case '1D': return 24;
      case '1W': return 7;
      case '1M': return 30;
      case '3M': return 90;
      case '6M': return 180;
      case '1Y': return 365;
      default: return 30;
    }
  };

  const formatTooltipValue = (value, name) => {
    if (name === 'volume') {
      return [value.toLocaleString(), 'Volume'];
    }
    if (name === 'rsi') {
      return [value.toFixed(2), 'RSI'];
    }
    return [`$${value.toFixed(2)}`, name.toUpperCase()];
  };

  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      return (
        <div className="chart-tooltip">
          <p className="tooltip-label">{`Date: ${label}`}</p>
          {payload.map((pld, index) => (
            <p key={index} className="tooltip-item" style={{ color: pld.color }}>
              {formatTooltipValue(pld.value, pld.dataKey)[1]}: {formatTooltipValue(pld.value, pld.dataKey)[0]}
            </p>
          ))}
        </div>
      );
    }
    return null;
  };

  if (loading) {
    return (
      <div className="chart-container">
        <div className="chart-loading">
          <div className="loading-spinner"></div>
          <p>Loading chart data...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="chart-container">
        <div className="chart-error">
          <p>Error: {error}</p>
          <button onClick={generateChartData} className="btn btn-primary">
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="chart-container">
      <div className="chart-header">
        <h3>{ticker} - Price Chart</h3>
        <div className="timeframe-selector">
          {['1D', '1W', '1M', '3M', '6M', '1Y'].map(tf => (
            <button
              key={tf}
              className={`timeframe-btn ${timeframe === tf ? 'active' : ''}`}
              onClick={() => setTimeframe(tf)}
            >
              {tf}
            </button>
          ))}
        </div>
      </div>
      
      <ResponsiveContainer width="100%" height={400}>
        <LineChart
          data={chartData}
          margin={{ top: 5, right: 30, left: 20, bottom: 5 }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis
            dataKey="date"
            stroke="#64748b"
            fontSize={12}
            tickFormatter={(value) => new Date(value).toLocaleDateString()}
          />
          <YAxis
            stroke="#64748b"
            fontSize={12}
            tickFormatter={(value) => `$${value.toFixed(2)}`}
          />
          <Tooltip content={<CustomTooltip />} />
          <Legend />
          
          {/* Price line */}
          <Line
            type="monotone"
            dataKey="price"
            stroke="#667eea"
            strokeWidth={2}
            dot={false}
            name="Price"
          />
          
          {/* Technical indicators */}
          {technicalData?.sma_20 && (
            <Line
              type="monotone"
              dataKey="sma20"
              stroke="#f59e0b"
              strokeWidth={1}
              dot={false}
              strokeDasharray="5 5"
              name="SMA 20"
            />
          )}
          
          {technicalData?.sma_50 && (
            <Line
              type="monotone"
              dataKey="sma50"
              stroke="#ef4444"
              strokeWidth={1}
              dot={false}
              strokeDasharray="10 5"
              name="SMA 50"
            />
          )}
          
          {/* RSI reference lines */}
          {technicalData?.rsi && (
            <>
              <ReferenceLine y={70} stroke="#ef4444" strokeDasharray="2 2" />
              <ReferenceLine y={30} stroke="#10b981" strokeDasharray="2 2" />
            </>
          )}
        </LineChart>
      </ResponsiveContainer>
      
      {/* Technical indicators summary */}
      {technicalData && (
        <div className="technical-summary">
          <h4>Technical Indicators</h4>
          <div className="indicator-grid">
            {technicalData.sma_20 && (
              <div className="indicator">
                <span className="indicator-label">SMA 20:</span>
                <span className="indicator-value">${technicalData.sma_20.toFixed(2)}</span>
              </div>
            )}
            {technicalData.sma_50 && (
              <div className="indicator">
                <span className="indicator-label">SMA 50:</span>
                <span className="indicator-value">${technicalData.sma_50.toFixed(2)}</span>
              </div>
            )}
            {technicalData.rsi && (
              <div className="indicator">
                <span className="indicator-label">RSI:</span>
                <span className={`indicator-value ${technicalData.rsi > 70 ? 'overbought' : technicalData.rsi < 30 ? 'oversold' : ''}`}>
                  {technicalData.rsi.toFixed(2)}
                </span>
              </div>
            )}
            {technicalData.bollinger_upper && (
              <div className="indicator">
                <span className="indicator-label">Bollinger Upper:</span>
                <span className="indicator-value">${technicalData.bollinger_upper.toFixed(2)}</span>
              </div>
            )}
            {technicalData.bollinger_lower && (
              <div className="indicator">
                <span className="indicator-label">Bollinger Lower:</span>
                <span className="indicator-value">${technicalData.bollinger_lower.toFixed(2)}</span>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default SecurityChart;