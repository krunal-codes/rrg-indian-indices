import { readApiJson } from './apiResponse';
import { createContext, createElement, useContext, useEffect, useState, type ReactNode } from 'react';
import { useAppDatasets } from './liveData';
import type { Stage2StocksPayload } from '../types/terminal';
const empty: Stage2StocksPayload = {asOfDate:'',universe:'Saved Stocks',benchmark:'Per-sector',totalStocks:0,stocks:[],stageCounts:{'Stage 1':0,'Stage 2':0,'Stage 3':0,'Stage 4':0}};
function useSavedStockStore(source: unknown) {
  const [payload, setPayload] = useState(empty);
  const [loading, setLoading] = useState(true);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    void fetch('/api/saved-stocks', {signal:controller.signal}).then(async response=>{
      const data = await readApiJson(response);
      if (!response.ok || !data.ok) throw new Error(data.error || 'Could not load saved stocks');
      if (!controller.signal.aborted) {setPayload(data.payload); setError(null);}
    }).catch(e=>{if (!controller.signal.aborted) setError(e instanceof Error?e.message:'Could not load saved stocks');})
      .finally(()=>{if (!controller.signal.aborted) setLoading(false);});
    return ()=>controller.abort();
  },[source]);
  const toggle = async (symbol:string) => {
    if (pending || loading) return;
    setPending(true); setError(null);
    try {
      const response = await fetch('/api/saved-stocks', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:payload.stocks.some(s=>s.symbol===symbol)?'remove':'save',symbol})});
      const data = await readApiJson(response);
      if (!response.ok || !data.ok) throw new Error(data.error || 'Could not update saved stocks');
      setPayload(data.payload);
    } catch(e) { setError(e instanceof Error?e.message:'Could not update saved stocks'); }
    finally {setPending(false);}
  };
  return {payload, loading, pending, error, toggle};
}

const SavedContext = createContext<ReturnType<typeof useSavedStockStore> | null>(null);
export function SavedStocksProvider({children}: {children:ReactNode}) {
  const {stage2} = useAppDatasets();
  const store = useSavedStockStore(stage2);
  return createElement(SavedContext.Provider, {value:store}, children);
}
export function useSavedStocks() {
  const store = useContext(SavedContext);
  if (!store) throw new Error('SavedStocksProvider is required');
  return store;
}
