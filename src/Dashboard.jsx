import React, { useState, useEffect, useCallback } from 'react';
import SimulationForm from './SimulationForm';
import SimulationResults from './SimulationResults';
import SimulationHistory from './SimulationHistory';
import Auth from './Auth';
import AssetsLiabilities from './AssetsLiabilities';
import NetWorthCard from './NetWorthCard';
import NetWorthHistoryChart from './NetWorthHistoryChart';

const Dashboard = () => {
  // The currently active simulation (either new or loaded)
  // Shape: { id?, params, results }
  const [currentView, setCurrentView] = useState('simulation'); // 'simulation' | 'networth' | 'assets'
  const [token, setToken] = useState(localStorage.getItem('finance_token'));
  const [activeSimulation, setActiveSimulation] = useState(null);
  const [comparisonSimulation, setComparisonSimulation] = useState(null);
  
  // List of past simulations from the DB
  const [history, setHistory] = useState([]);
  
  const [loadingState, setLoadingState] = useState({
    history: false,
    saving: false,
  });

  const handleLogin = (accessToken) => {
    localStorage.setItem('finance_token', accessToken);
    setToken(accessToken);
  };

  const handleLogout = () => {
    localStorage.removeItem('finance_token');
    setToken(null);
    setHistory([]);
    setActiveSimulation(null);
    setComparisonSimulation(null);
  };

  // Fetch history from the API
  const fetchHistory = useCallback(async () => {
    if (!token) return;
    setLoadingState(prev => ({ ...prev, history: true }));
    try {
      const response = await fetch('/api/simulate/history', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (response.ok) {
        const data = await response.json();
        setHistory(data);
      }
    } catch (error) {
      console.error("Failed to fetch history:", error);
    } finally {
      setLoadingState(prev => ({ ...prev, history: false }));
    }
  }, [token]);

  // Run on mount
  useEffect(() => {
    fetchHistory();
  }, [fetchHistory, token]);

  // Called by SimulationForm when a new simulation is complete
  const handleSimulationComplete = (simData) => {
    // simData is { params, results }
    setActiveSimulation(simData);
  };

  // Called by SimulationResults to save the current run
  const handleSaveSimulation = async () => {
    if (!activeSimulation || activeSimulation.id) return; // Already saved or nothing to save

    setLoadingState(prev => ({ ...prev, saving: true }));
    try {
      const payload = {
        parameters: activeSimulation.params,
        results: activeSimulation.results, // This will be a controlled component
      };
      const response = await fetch('/api/simulate/save', {
        method: 'POST',
        headers: { 
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify(payload),
      });

      if (response.ok) {
        // Refresh history to get the new item with its ID
        await fetchHistory();
        // Mark the current simulation as saved by giving it an ID
        setActiveSimulation(prev => ({ ...prev, id: 'saved' }));
      }
    } catch (error) {
      console.error("Failed to save simulation:", error);
    } finally {
      setLoadingState(prev => ({ ...prev, saving: false }));
    }
  };

  // Called from SimulationHistory to load a past run
  const handleLoadSimulation = (simulationToLoad) => {
    setActiveSimulation(simulationToLoad);
  };

  // Called from SimulationHistory to compare a past run
  const handleCompareSimulation = (simulationToCompare) => {
    setComparisonSimulation(simulationToCompare);
  };

  if (!token) {
    return <Auth onLogin={handleLogin} />;
  }

  return (
    <div className="min-h-screen bg-gray-100 p-8">
      <div className="max-w-7xl mx-auto space-y-8">
        <header className="flex justify-between items-center">
          <h1 className="text-3xl font-bold text-gray-900">Financial Projection Dashboard</h1>
          <div className="flex items-center space-x-4">
            <nav className="flex space-x-4">
              <button 
                onClick={() => setCurrentView('simulation')}
                className={`px-3 py-2 rounded-md text-sm font-medium ${currentView === 'simulation' ? 'bg-indigo-100 text-indigo-700' : 'text-gray-600 hover:text-gray-800'}`}
              >
                Portfolio Sim
              </button>
              <button 
                onClick={() => setCurrentView('networth')}
                className={`px-3 py-2 rounded-md text-sm font-medium ${currentView === 'networth' ? 'bg-indigo-100 text-indigo-700' : 'text-gray-600 hover:text-gray-800'}`}
              >
                Net Worth
              </button>
              <button 
                onClick={() => setCurrentView('assets')}
                className={`px-3 py-2 rounded-md text-sm font-medium ${currentView === 'assets' ? 'bg-indigo-100 text-indigo-700' : 'text-gray-600 hover:text-gray-800'}`}
              >
                Assets & Liabilities
              </button>
            </nav>
            <button onClick={handleLogout} className="text-sm text-indigo-600 hover:text-indigo-800 border-l pl-4">
              Logout
            </button>
          </div>
        </header>
        
        <NetWorthCard token={token} />
        <NetWorthHistoryChart token={token} />
        
        {currentView === 'simulation' || currentView === 'networth' ? (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            <div className="lg:col-span-1 space-y-8">
              <SimulationForm 
                onSimulationComplete={handleSimulationComplete}
                initialParams={activeSimulation?.params}
                token={token}
                mode={currentView === 'networth' ? 'networth' : 'portfolio'}
              />
              <SimulationHistory 
                history={history}
                onLoad={handleLoadSimulation}
                onCompare={handleCompareSimulation}
                isLoading={loadingState.history}
              />
            </div>
            <div className="lg:col-span-2">
              <SimulationResults 
                data={activeSimulation?.results}
                comparisonData={comparisonSimulation?.results}
                onClearComparison={() => setComparisonSimulation(null)}
                onSave={handleSaveSimulation}
                isSaved={!!activeSimulation?.id}
                isSaving={loadingState.saving}
              />
            </div>
          </div>
        ) : (
          <AssetsLiabilities token={token} />
        )}
      </div>
    </div>
  );
};

export default Dashboard;