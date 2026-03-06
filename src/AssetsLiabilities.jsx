import React, { useState, useEffect, useCallback, useMemo } from 'react';
import { PieChart, Pie, Cell, Tooltip, Legend, ResponsiveContainer } from 'recharts';

const AssetsLiabilities = ({ token }) => {
  const [assets, setAssets] = useState([]);
  const [liabilities, setLiabilities] = useState([]);
  const [loading, setLoading] = useState(true);
  
  // Form states
  const [newAsset, setNewAsset] = useState({ name: '', type: 'stock', value: '', metadata: '' });
  const [newLiability, setNewLiability] = useState({ name: '', type: 'mortgage', principal: '', metadata: '' });

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [assetsRes, liabRes] = await Promise.all([
        fetch('/api/assets', { headers: { 'Authorization': `Bearer ${token}` } }),
        fetch('/api/liabilities', { headers: { 'Authorization': `Bearer ${token}` } })
      ]);
      
      if (assetsRes.ok) setAssets(await assetsRes.json());
      if (liabRes.ok) setLiabilities(await liabRes.json());
    } catch (error) {
      console.error("Error fetching data", error);
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const assetAllocationData = useMemo(() => {
    if (!assets || assets.length === 0) return [];
    
    const allocation = assets.reduce((acc, asset) => {
      const type = asset.type || 'uncategorized';
      acc[type] = (acc[type] || 0) + asset.value;
      return acc;
    }, {});

    return Object.keys(allocation).map(key => ({
      name: key.charAt(0).toUpperCase() + key.slice(1).replace('_', ' '),
      value: allocation[key]
    }));
  }, [assets]);

  const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042', '#8884d8'];

  const handleAddAsset = async (e) => {
    e.preventDefault();
    try {
      let meta = null;
      if (newAsset.metadata) {
        try {
            meta = JSON.parse(newAsset.metadata);
        } catch (e) {
            alert("Invalid JSON in metadata");
            return;
        }
      }

      const response = await fetch('/api/assets', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
        body: JSON.stringify({
            ...newAsset, 
            value: parseFloat(newAsset.value),
            metadata: meta
        })
      });
      
      if (!response.ok) throw new Error("Failed to add asset");

      setNewAsset({ name: '', type: 'stock', value: '', metadata: '' });
      fetchData();
    } catch (err) {
      alert("Error adding asset: " + err.message);
    }
  };

  const handleDeleteAsset = async (id) => {
    if(!window.confirm("Delete this asset?")) return;
    await fetch(`/api/assets/${id}`, { method: 'DELETE', headers: { 'Authorization': `Bearer ${token}` } });
    fetchData();
  };

  const handleAddLiability = async (e) => {
    e.preventDefault();
    try {
      let meta = null;
      if (newLiability.metadata) {
        try {
            meta = JSON.parse(newLiability.metadata);
        } catch (e) {
            alert("Invalid JSON in metadata");
            return;
        }
      }

      const response = await fetch('/api/liabilities', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
        body: JSON.stringify({
            ...newLiability, 
            principal: parseFloat(newLiability.principal),
            metadata: meta
        })
      });

      if (!response.ok) throw new Error("Failed to add liability");

      setNewLiability({ name: '', type: 'mortgage', principal: '', metadata: '' });
      fetchData();
    } catch (err) {
      alert("Error adding liability: " + err.message);
    }
  };

  const handleDeleteLiability = async (id) => {
    if(!window.confirm("Delete this liability?")) return;
    await fetch(`/api/liabilities/${id}`, { method: 'DELETE', headers: { 'Authorization': `Bearer ${token}` } });
    fetchData();
  };

  const inputClass = "mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border";
  const labelClass = "block text-sm font-medium text-gray-700";

  if (loading) return <div className="p-4">Loading...</div>;

  return (
    <div className="space-y-8">
      {/* Asset Allocation Chart */}
      {assetAllocationData.length > 0 && (
        <div className="bg-white p-6 rounded-lg shadow-md">
          <h2 className="text-xl font-bold mb-4 text-gray-800">Asset Allocation</h2>
          <div className="h-80 w-full">
            <ResponsiveContainer>
              <PieChart>
                <Pie
                  data={assetAllocationData}
                  cx="50%"
                  cy="50%"
                  labelLine={false}
                  outerRadius={100}
                  fill="#8884d8"
                  dataKey="value"
                  nameKey="name"
                  label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                >
                  {assetAllocationData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip formatter={(value) => `$${value.toLocaleString()}`} />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Assets Section */}
      <div className="bg-white p-6 rounded-lg shadow-md">
        <h2 className="text-xl font-bold mb-4 text-gray-800">Assets</h2>
        <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200 mb-4">
                <thead className="bg-gray-50">
                    <tr>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Name</th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Type</th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Value</th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Action</th>
                    </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                    {assets.map(asset => (
                        <tr key={asset.id}>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">{asset.name}</td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{asset.type}</td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">${asset.value.toLocaleString()}</td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">
                                <button onClick={() => handleDeleteAsset(asset.id)} className="text-red-600 hover:text-red-900">Delete</button>
                            </td>
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>

        <form onSubmit={handleAddAsset} className="grid grid-cols-1 md:grid-cols-5 gap-4 items-end border-t pt-4">
            <div>
                <label className={labelClass}>Name</label>
                <input type="text" value={newAsset.name} onChange={e => setNewAsset({...newAsset, name: e.target.value})} className={inputClass} required />
            </div>
            <div>
                <label className={labelClass}>Type</label>
                <select value={newAsset.type} onChange={e => setNewAsset({...newAsset, type: e.target.value})} className={inputClass}>
                    <option value="stock">Stock</option>
                    <option value="cash">Cash</option>
                    <option value="rsu">RSU</option>
                    <option value="real_estate">Real Estate</option>
                </select>
            </div>
            <div>
                <label className={labelClass}>Value</label>
                <input type="number" value={newAsset.value} onChange={e => setNewAsset({...newAsset, value: e.target.value})} className={inputClass} required />
            </div>
            <div>
                <label className={labelClass}>Metadata (JSON)</label>
                <input type="text" value={newAsset.metadata} onChange={e => setNewAsset({...newAsset, metadata: e.target.value})} className={inputClass} placeholder='{"ticker": "AAPL"}' />
            </div>
            <button type="submit" className="bg-indigo-600 text-white py-2 px-4 rounded-md hover:bg-indigo-700">Add Asset</button>
        </form>
      </div>

      {/* Liabilities Section */}
      <div className="bg-white p-6 rounded-lg shadow-md">
        <h2 className="text-xl font-bold mb-4 text-gray-800">Liabilities</h2>
        <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200 mb-4">
                <thead className="bg-gray-50">
                    <tr>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Name</th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Type</th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Principal</th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Action</th>
                    </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                    {liabilities.map(liab => (
                        <tr key={liab.id}>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">{liab.name}</td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{liab.type}</td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">${liab.principal.toLocaleString()}</td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">
                                <button onClick={() => handleDeleteLiability(liab.id)} className="text-red-600 hover:text-red-900">Delete</button>
                            </td>
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>

        <form onSubmit={handleAddLiability} className="grid grid-cols-1 md:grid-cols-5 gap-4 items-end border-t pt-4">
            <div>
                <label className={labelClass}>Name</label>
                <input type="text" value={newLiability.name} onChange={e => setNewLiability({...newLiability, name: e.target.value})} className={inputClass} required />
            </div>
            <div>
                <label className={labelClass}>Type</label>
                <select value={newLiability.type} onChange={e => setNewLiability({...newLiability, type: e.target.value})} className={inputClass}>
                    <option value="mortgage">Mortgage</option>
                    <option value="loan">Loan</option>
                </select>
            </div>
            <div>
                <label className={labelClass}>Principal</label>
                <input type="number" value={newLiability.principal} onChange={e => setNewLiability({...newLiability, principal: e.target.value})} className={inputClass} required />
            </div>
            <div>
                <label className={labelClass}>Metadata (JSON)</label>
                <input type="text" value={newLiability.metadata} onChange={e => setNewLiability({...newLiability, metadata: e.target.value})} className={inputClass} placeholder='{"rate": 0.03}' />
            </div>
            <button type="submit" className="bg-indigo-600 text-white py-2 px-4 rounded-md hover:bg-indigo-700">Add Liability</button>
        </form>
      </div>
    </div>
  );
};

export default AssetsLiabilities;