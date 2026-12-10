import { Star } from 'lucide-react';
import { useSavedStocks } from '../data/savedStocks';
export function SaveStockButton({symbol}:{symbol:string}) {
  const saved = useSavedStocks();
  const normalized = symbol.toUpperCase().replace(/\.NS$/, '');
  const isSaved = saved.payload.stocks.some(s=>s.symbol===normalized);
  return <button type="button" className={`stock-save-btn${isSaved?' is-saved':''}`} disabled={saved.loading||saved.pending} aria-pressed={isSaved} aria-label={`${isSaved?'Unsave':'Save'} ${normalized}`} title={isSaved?'Remove from Saved Stocks':'Save stock'} onClick={e=>{e.stopPropagation();void saved.toggle(normalized);}}><Star size={15} fill={isSaved?'currentColor':'none'}/></button>;
}
