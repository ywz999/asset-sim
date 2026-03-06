import React from 'react';

const formatCurrency = (value) => {
  if (value === null || value === undefined) return 'N/A';
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0,
    notation: "compact", 
    compactDisplay: "short"
  }).format(value);
};

const SimulationHistory = ({ history, onLoad, onCompare, isLoading }) => {
  return (
    <div className="bg-white p-6 rounded-lg shadow-md">
      <h2 className="text-xl font-bold mb-4 text-gray-800">Saved Simulations</h2>
      {isLoading ? (
        <p>Loading history...</p>
      ) : history.length === 0 ? (
        <p className="text-sm text-gray-500">No saved simulations found.</p>
      ) : (
        <ul className="space-y-3 max-h-96 overflow-y-auto">
          {history.map((sim) => (
            <li key={sim.id} className="p-3 bg-gray-50 rounded-md flex justify-between items-center">
              <div>
                <p className="font-semibold text-sm">
                  Goal: {formatCurrency(sim.parameters.goal_amount)}
                </p>
                <p className="text-xs text-gray-500">
                  Saved on: {new Date(sim.created_at).toLocaleDateString()}
                </p>
              </div>
              <div className="flex space-x-2">
                <button
                  onClick={() => onLoad(sim)}
                  className="px-3 py-1 text-sm font-medium text-indigo-600 bg-indigo-100 rounded-md hover:bg-indigo-200 focus:outline-none"
                >
                  Load
                </button>
                <button
                  onClick={() => onCompare(sim)}
                  className="px-3 py-1 text-sm font-medium text-green-600 bg-green-100 rounded-md hover:bg-green-200 focus:outline-none"
                >
                  Compare
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
};

export default SimulationHistory;