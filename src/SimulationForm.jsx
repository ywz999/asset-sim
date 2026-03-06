import React, { useState, useEffect } from 'react';
import SettingsModal from './SettingsModal';

const SimulationForm = ({ onSimulationComplete, initialParams, token, mode = 'portfolio' }) => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  
  // Form state
  const [formData, setFormData] = useState({
    years: 10,
    initial_value: 10000,
    annual_contribution: 12000,
    mean_return_pct: 8.0, // Displayed as %
    std_dev_pct: 15.0,    // Displayed as %
    num_simulations: 1000,
    goal_amount: '1000000',
    real_estate_growth_rate: 3.0,
    events: [], // Array of { name, amount, year }
    distribution: 'normal'
  });

  // When historical data is loaded, pre-fill the form
  useEffect(() => {
    if (initialParams) {
      setFormData({
        ...initialParams,
        events: initialParams.events || [],
        distribution: initialParams.distribution || 'normal'
      });
    }
  }, [initialParams]);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: value
    }));
  };

  // --- Event Handlers ---
  const handleEventChange = (index, field, value) => {
    const newEvents = [...formData.events];
    newEvents[index] = { ...newEvents[index], [field]: value };
    setFormData(prev => ({ ...prev, events: newEvents }));
  };

  const addEvent = () => {
    setFormData(prev => ({ ...prev, events: [...(prev.events || []), { name: '', amount: 0, year: 1 }] }));
  };

  const removeEvent = (index) => {
    const newEvents = [...formData.events];
    newEvents.splice(index, 1);
    setFormData(prev => ({ ...prev, events: newEvents }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    // Prepare payload: convert percentages to decimals
    let payload = {
      years: parseInt(formData.years),
      annual_contribution: parseFloat(formData.annual_contribution),
      mean_return: parseFloat(formData.mean_return_pct) / 100.0,
      std_dev: parseFloat(formData.std_dev_pct) / 100.0,
      num_simulations: parseInt(formData.num_simulations),
      distribution: formData.distribution,
    };

    let endpoint = '/api/simulate/portfolio';

    if (mode === 'portfolio') {
      payload.initial_value = parseFloat(formData.initial_value);
      payload.goal_amount = formData.goal_amount ? parseFloat(formData.goal_amount) : null;
      endpoint = '/api/simulate/portfolio';
    } else if (mode === 'networth') {
      // Net Worth mode: initial values come from DB, so we don't send initial_value
      payload.real_estate_growth_rate = parseFloat(formData.real_estate_growth_rate) / 100.0;
      payload.events = (formData.events || []).map(e => ({
        name: e.name,
        amount: parseFloat(e.amount),
        year: parseInt(e.year)
      }));
      endpoint = '/api/simulate/networth';
    }

    try {
      const response = await fetch(endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        throw new Error(`Error: ${response.statusText}`);
      }

      const data = await response.json();
      // Pass both the user-facing params and the results up
      onSimulationComplete({ params: formData, results: data });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const inputClass = "mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border";
  const labelClass = "block text-sm font-medium text-gray-700";

  return (
    <div className="bg-white p-6 rounded-lg shadow-md">
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-xl font-bold text-gray-800">{mode === 'networth' ? 'Net Worth Parameters' : 'Portfolio Parameters'}</h2>
        <button 
          type="button" 
          onClick={() => setIsSettingsOpen(true)}
          className="text-sm font-medium text-indigo-600 hover:text-indigo-800"
        >
          Advanced Settings
        </button>
      </div>
      
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className={labelClass}>Years to Simulate</label>
            <input type="number" name="years" value={formData.years} onChange={handleChange} className={inputClass} required />
          </div>
          
          <div>
            <label className={labelClass}>Number of Simulations</label>
            <input type="number" name="num_simulations" value={formData.num_simulations} onChange={handleChange} className={inputClass} required />
          </div>

          {mode === 'portfolio' && (
            <div>
              <label className={labelClass}>Initial Portfolio Value ($)</label>
              <input type="number" name="initial_value" value={formData.initial_value} onChange={handleChange} className={inputClass} required />
            </div>
          )}

          <div>
            <label className={labelClass}>Annual Contribution ($)</label>
            <input type="number" name="annual_contribution" value={formData.annual_contribution} onChange={handleChange} className={inputClass} required />
          </div>

          <div>
            <label className={labelClass}>Expected Return (%)</label>
            <input type="number" step="0.1" name="mean_return_pct" value={formData.mean_return_pct} onChange={handleChange} className={inputClass} required />
          </div>

          <div>
            <label className={labelClass}>Volatility / Std Dev (%)</label>
            <input type="number" step="0.1" name="std_dev_pct" value={formData.std_dev_pct} onChange={handleChange} className={inputClass} required />
          </div>

          {mode === 'portfolio' && (
            <div>
              <label className={labelClass}>Financial Goal ($)</label>
              <input type="number" name="goal_amount" value={formData.goal_amount} onChange={handleChange} className={inputClass} placeholder="e.g. 1000000" />
            </div>
          )}

          {mode === 'networth' && (
            <div>
              <div>
                <label className={labelClass}>Real Estate Growth (%)</label>
                <input type="number" step="0.1" name="real_estate_growth_rate" value={formData.real_estate_growth_rate} onChange={handleChange} className={inputClass} required />
              </div>
            </div>
          )}
        </div>

        {/* --- One-time Events Section --- */}
        {mode === 'networth' && (
          <div className="border-t pt-4 mt-4">
            <div className="flex justify-between items-center mb-2">
              <h3 className="text-sm font-medium text-gray-700">One-time Financial Events</h3>
              <button type="button" onClick={addEvent} className="text-xs text-indigo-600 hover:text-indigo-800 font-medium">+ Add Event</button>
            </div>
            
            {formData.events && formData.events.length > 0 ? (
              <div className="space-y-2">
                {formData.events.map((event, idx) => (
                  <div key={idx} className="flex gap-2 items-center">
                    <input type="text" placeholder="Name (e.g. Inheritance)" value={event.name} onChange={(e) => handleEventChange(idx, 'name', e.target.value)} className={`${inputClass} flex-grow`} required />
                    <div className="w-24">
                      <input type="number" placeholder="Year" value={event.year} onChange={(e) => handleEventChange(idx, 'year', e.target.value)} className={inputClass} required min="0" />
                    </div>
                    <div className="w-32">
                      <input type="number" placeholder="Amount" value={event.amount} onChange={(e) => handleEventChange(idx, 'amount', e.target.value)} className={inputClass} required />
                    </div>
                    <button type="button" onClick={() => removeEvent(idx)} className="text-red-500 hover:text-red-700 px-2">
                      &times;
                    </button>
                  </div>
                ))}
                <p className="text-xs text-gray-500 mt-1">Use negative amounts for large expenses (e.g. -50000 for a wedding).</p>
              </div>
            ) : (
              <p className="text-xs text-gray-400 italic">No events added. Click "+ Add Event" to model inheritances or large expenses.</p>
            )}
          </div>
        )}

        <div>
          {error && (
            <div className="p-3 bg-red-100 text-red-700 rounded text-sm mb-4">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className={`w-full flex justify-center py-2 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white 
              ${loading ? 'bg-indigo-400 cursor-not-allowed' : 'bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500'}`}
          >
            {loading ? 'Running Simulation...' : 'Run Simulation'}
          </button>
        </div>

      </form>

      <SettingsModal 
        isOpen={isSettingsOpen} 
        onClose={() => setIsSettingsOpen(false)}
        settings={formData}
        onSettingsChange={handleChange}
        onSave={() => setIsSettingsOpen(false)}
      />
    </div>
  );
};

export default SimulationForm;