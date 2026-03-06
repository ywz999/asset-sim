import React from 'react';
import ReactDOM from 'react-dom/client';
import './index.css';
import Dashboard from './Dashboard';

let container = document.getElementById('root');
if (!container) {
  console.warn("Root element not found in index.html. Creating one dynamically.");
  container = document.createElement('div');
  container.id = 'root';
  document.body.appendChild(container);
}

const root = ReactDOM.createRoot(container);
root.render(
  <React.StrictMode>
    <Dashboard />
  </React.StrictMode>
);