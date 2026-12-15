import {StrictMode} from 'react';
import {createRoot} from 'react-dom/client';
import './index.css';
import {ErrorBoundary} from './components/ErrorBoundary';
const root=createRoot(document.getElementById('root')!);
root.render(<div className="app-recovery" role="status"><h1>Loading your market workspace…</h1><p>Loading saved observations and research tools.</p></div>);
Promise.all([import('./App.tsx'),import('./data/savedStocks')]).then(([{default:App},{SavedStocksProvider}])=>{
 root.render(<StrictMode><ErrorBoundary><SavedStocksProvider><App/></SavedStocksProvider></ErrorBoundary></StrictMode>);
}).catch(()=>{
 root.render(<section className="app-recovery" role="alert"><h1>The workspace couldn’t load</h1><p>Check your connection and reload. Your saved data is preserved.</p><button className="watchlist-chip" onClick={()=>window.location.reload()}>Reload app</button></section>);
});
