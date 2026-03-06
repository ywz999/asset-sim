import React, { useMemo } from 'react';
import {
  ComposedChart,
  Line,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer
} from 'recharts';

/**
 * Helper to bin raw data into a histogram format for Recharts
 */
const createHistogramData = (values, binCount = 20) => {
  if (!values || values.length === 0) return [];
  
  const min = Math.min(...values);
  const max = Math.max(...values);
  const step = (max - min) / binCount;
  
  // Initialize bins
  const bins = Array.from({ length: binCount }, (_, i) => ({
    rangeStart: min + i * step,
    rangeEnd: min + (i + 1) * step,
    name: `${(min + i * step).toLocaleString(undefined, { maximumFractionDigits: 0 })}`,
    count: 0
  }));

  // Fill bins
  values.forEach(v => {
    const binIndex = Math.min(
      Math.floor((v - min) / step),
      binCount - 1
    );
    if (binIndex >= 0) bins[binIndex].count++;
  });

  return bins;
};

/**
 * Formatter for currency
 */
const formatCurrency = (value) => {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0,
    notation: "compact", 
    compactDisplay: "short"
  }).format(value);
};

const SimulationResults = ({ data, comparisonData, onSave, isSaved, isSaving, onClearComparison }) => {
  // 1. Prepare Projection Data
  // We stack two areas to create a "floating" band.
  // Bottom Area (invisible): 0 to p10
  // Top Area (visible): p10 to p90 (height = p90 - p10)
  // We also merge comparison data if available
  const projectionData = useMemo(() => {
    if (!data) return [];

    const maxMonths = comparisonData 
      ? Math.max(data.months.length, comparisonData.months.length) 
      : data.months.length;

    const results = [];
    for (let i = 0; i < maxMonths; i++) {
      const item = {
        month: i,
        year: (i / 12).toFixed(1),
      };

      if (i < data.months.length) {
        item.median = data.median_path[i];
        item.p10 = data.p10_path[i];
        item.spread = data.p90_path[i] - data.p10_path[i];
      }

      if (comparisonData && i < comparisonData.months.length) {
        item.comp_median = comparisonData.median_path[i];
      }
      results.push(item);
    }
    return results;
  }, [data, comparisonData]);

  // 2. Prepare Histogram Data
  const histogramData = useMemo(() => {
    if (!data) return [];
    return createHistogramData(data.final_distribution);
  }, [data]);

  if (!data) return <div className="p-4">No simulation data available.</div>;

  return (
    <div className="w-full space-y-8 p-4">
      <div className="flex justify-between items-center">
        <h2 className="text-2xl font-bold text-gray-800">Simulation Results</h2>
        <div className="flex space-x-2">
          {comparisonData && (
            <button
              onClick={onClearComparison}
              className="px-4 py-2 text-sm font-medium text-gray-700 bg-gray-100 rounded-md hover:bg-gray-200 focus:outline-none"
            >
              Clear Comparison
            </button>
          )}
          {data && (
            <button
              onClick={onSave}
              disabled={isSaving || isSaved}
              className={`px-4 py-2 text-sm font-medium text-white rounded-md shadow-sm transition-colors
                ${isSaved ? 'bg-green-600 cursor-not-allowed' : ''}
                ${isSaving ? 'bg-indigo-400 cursor-not-allowed' : ''}
                ${!isSaving && !isSaved ? 'bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500' : ''}
              `}
            >
              {isSaving ? 'Saving...' : isSaved ? 'Saved' : 'Save Simulation'}
            </button>
          )}
        </div>
      </div>
      
      {/* --- Summary Metrics --- */}
      {data.goal_probability !== null && data.goal_amount && (
        <div className="bg-white p-6 rounded-lg shadow-md">
          <h3 className="text-lg font-semibold mb-2">Goal Analysis</h3>
          <div className="flex items-baseline">
            <p className="text-4xl font-bold text-indigo-600">
              {data.goal_probability.toFixed(1)}%
            </p>
            <p className="ml-2 text-gray-600">
              chance to reach {formatCurrency(data.goal_amount)}
            </p>
          </div>
        </div>
      )}

      
      {/* --- Projection Chart --- */}
      <div className="bg-white p-6 rounded-lg shadow-md">
        <h3 className="text-lg font-semibold mb-4">Portfolio Growth Projection (Monte Carlo)</h3>
        <div className="h-96 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={projectionData} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis 
                dataKey="year" 
                label={{ value: 'Years', position: 'insideBottomRight', offset: -5 }} 
              />
              <YAxis tickFormatter={formatCurrency} />
              <Tooltip formatter={(value) => formatCurrency(value)} />
              <Legend />

              {/* Invisible area to push the next area up to the p10 line */}
              <Area 
                type="monotone" 
                dataKey="p10" 
                stackId="1" 
                stroke="none" 
                fill="none" 
                legendType="none" 
                tooltipType="none"
              />
              
              {/* The Confidence Interval Band (p10 to p90) */}
              <Area 
                type="monotone" 
                dataKey="spread" 
                stackId="1" 
                stroke="none" 
                fill="#8884d8" 
                fillOpacity={0.3} 
                name="10th-90th Percentile" 
              />

              {/* The Median Line */}
              <Line type="monotone" dataKey="median" stroke="#ff7300" strokeWidth={2} dot={false} name="Median" />
              
              {/* The Comparison Median Line */}
              {comparisonData && (
                <Line 
                  type="monotone" 
                  dataKey="comp_median" 
                  stroke="#82ca9d" 
                  strokeDasharray="5 5" 
                  strokeWidth={2} 
                  dot={false} 
                  name="Comparison Median" 
                />
              )}
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* --- Distribution Histogram --- */}
      <div className="bg-white p-6 rounded-lg shadow-md">
        <h3 className="text-lg font-semibold mb-4">Final Value Distribution</h3>
        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={histogramData}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="name" tick={{fontSize: 12}} interval={2} />
              <YAxis allowDecimals={false} label={{ value: 'Frequency', angle: -90, position: 'insideLeft' }} />
              <Tooltip />
              <Bar dataKey="count" fill="#82ca9d" name="Simulations" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
};

export default SimulationResults;