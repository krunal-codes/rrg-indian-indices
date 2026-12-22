import { readApiJson } from './apiResponse';
import { createContext, createElement, useContext, useEffect, useRef, useState, type ReactNode } from 'react';
import { useAppDatasets } from './liveData';
import type { Stage2StocksPayload } from '../types/terminal';
const empty: Stage2StocksPayload = {asOfDate:'',universe:'Saved Stocks',benchmark:'Per-sector',totalStocks:0,stocks:[],stageCounts:{'Stage 1':0,'Stage 2':0,'Stage 3':0,'Stage 4':0}};
function useSavedStockStore(source: unknown) {
  const [payload, setPayload] = useState(empty);
  const [loading, setLoading] = useState(true);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const mutationInFlight = useRef(false);
  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    void fetch('/api/saved-stocks', {signal:controller.signal}).then(async response=>{
      const data = await readApiJson(response);
      if (!response.ok || !data.ok) throw new Error(data.error || 'Could not load saved stocks');
      if (!controller.signal.aborted && !mutationInFlight.current) {setPayload(data.payload); setError(null);}
    }).catch(e=>{if (!controller.signal.aborted) setError(e instanceof Error?e.message:'Could not load saved stocks');})
      .finally(()=>{if (!controller.signal.aborted) setLoading(false);});
    return ()=>controller.abort();
  },[source]);
  const update = async (request: {action: 'save' | 'remove'; symbol: string} | {action: 'save'; symbols: string[]}) => {
    if (mutationInFlight.current || loading) return false;
    mutationInFlight.current = true;
    setPending(true);
    setError(null);
    try {
      const response = await fetch('/api/saved-stocks', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(request),
      });
      const data = await readApiJson(response);
      if (!response.ok || !data.ok) throw new Error(data.error || 'Could not update saved stocks');
      setPayload(data.payload);
      return true;
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not update saved stocks');
      return false;
    } finally {
      mutationInFlight.current = false;
      setPending(false);
    }
  };
  const toggle = (symbol: string) => update({
    action: payload.stocks.some(stock => stock.symbol === symbol) ? 'remove' : 'save',
    symbol,
  });
  const saveMany = (symbols: string[]) => update({action: 'save', symbols});
  return {payload, loading, pending, error, toggle, saveMany};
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
