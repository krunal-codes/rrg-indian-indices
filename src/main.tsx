import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import './index.css';
import App from './App.tsx';
import { SavedStocksProvider } from './data/savedStocks';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <SavedStocksProvider><App /></SavedStocksProvider>
  </StrictMode>,
);
