import React from 'react';

const SettingsModal = ({ isOpen, onClose, settings, onSettingsChange, onSave }) => {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 z-50 flex justify-center items-center p-4">
      <div className="bg-white p-6 rounded-lg shadow-xl w-full max-w-md">
        <h2 className="text-xl font-bold mb-4">Monte Carlo Settings</h2>
        
        <div className="space-y-4">
          <div>
            <label htmlFor="distribution" className="block text-sm font-medium text-gray-700">
              Random Variable Distribution
            </label>
            <select
              id="distribution"
              name="distribution"
              value={settings.distribution || 'normal'}
              onChange={onSettingsChange}
              className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm p-2 border"
            >
              <option value="normal">Normal Distribution</option>
              <option value="log-normal" disabled>Log-Normal (coming soon)</option>
            </select>
            <p className="text-xs text-gray-500 mt-1">
              Determines the shape of random market shocks. Normal is standard.
            </p>
          </div>

          <div className="opacity-50">
            <label className="block text-sm font-medium text-gray-700">
              Asset Correlation Matrix
            </label>
            <textarea
              rows="3"
              className="mt-1 block w-full rounded-md border-gray-300 shadow-sm sm:text-sm p-2 border cursor-not-allowed"
              placeholder="Feature coming soon for multi-asset simulations..."
              disabled
            ></textarea>
          </div>
        </div>

        <div className="mt-6 flex justify-end">
          <button
            type="button"
            onClick={onSave}
            className="bg-indigo-600 py-2 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white hover:bg-indigo-700"
          >
            Done
          </button>
        </div>
      </div>
    </div>
  );
};

export default SettingsModal;