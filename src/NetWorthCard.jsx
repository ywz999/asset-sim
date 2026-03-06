import React, { useState, useEffect } from 'react';

const NetWorthCard = ({ token }) => {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchSummary = async () => {
      try {
        const response = await fetch('/api/dashboard/summary', {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        if (response.ok) {
          const data = await response.json();
          setSummary(data);
        }
      } catch (error) {
        console.error("Failed to fetch dashboard summary:", error);
      } finally {
        setLoading(false);
      }
    };

    if (token) {
      fetchSummary();
    }
  }, [token]);

  if (loading) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8 animate-pulse">
        <div className="h-32 bg-gray-200 rounded-lg"></div>
        <div className="h-32 bg-gray-200 rounded-lg"></div>
        <div className="h-32 bg-gray-200 rounded-lg"></div>
      </div>
    );
  }

  if (!summary) return null;

  const formatCurrency = (val) => {
    return new Intl.NumberFormat('en-US', { 
      style: 'currency', 
      currency: 'USD', 
      maximumFractionDigits: 0 
    }).format(val);
  };

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
      <div className="bg-white p-6 rounded-lg shadow-md border-l-4 border-indigo-500">
        <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Net Worth</h3>
        <p className="text-3xl font-bold text-gray-900 mt-2">{formatCurrency(summary.net_worth)}</p>
      </div>
      
      <div className="bg-white p-6 rounded-lg shadow-md border-l-4 border-green-500">
        <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Total Assets</h3>
        <p className="text-2xl font-bold text-gray-900 mt-2">{formatCurrency(summary.total_assets)}</p>
        <div className="mt-1 text-sm text-gray-500">
          {summary.asset_count} {summary.asset_count === 1 ? 'item' : 'items'}
        </div>
      </div>

      <div className="bg-white p-6 rounded-lg shadow-md border-l-4 border-red-500">
        <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider">Total Liabilities</h3>
        <p className="text-2xl font-bold text-gray-900 mt-2">{formatCurrency(summary.total_liabilities)}</p>
        <div className="mt-1 text-sm text-gray-500">
          {summary.liability_count} {summary.liability_count === 1 ? 'item' : 'items'}
        </div>
      </div>
    </div>
  );
};

export default NetWorthCard;