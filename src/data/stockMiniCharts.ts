import { readApiJson } from './apiResponse';
import { useEffect, useState } from 'react';
import type { StockTrend1y, VolumeSignal } from '../types/terminal';

export interface MiniChartRequest { id: string; symbol: string; asOf: string }
export interface StockMiniChartData {
  trend1y: StockTrend1y | null;
  volumeSignal: VolumeSignal | null;
  asOfDate: string | null;
  requestedAsOf: string;
}

// Keyed state hides the prior date immediately, including while scrubbing/playback.
export function useStockMiniCharts(requestKey: string, sourceVersion: unknown) {
  const [state, setState] = useState<{ key: string; charts: Record<string, StockMiniChartData>; loading: boolean }>({ key: '', charts: {}, loading: false });
  useEffect(() => {
    const requests = JSON.parse(requestKey) as MiniChartRequest[];
    const controller = new AbortController();
    if (!requests.length) {
      setState({ key: requestKey, charts: {}, loading: false });
      return () => controller.abort();
    }
    setState({ key: requestKey, charts: {}, loading: true });
    void fetch('/api/india/stock-mini-charts', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ requests }), signal: controller.signal,
    }).then(async response => {
      const data = await readApiJson(response);
      if (!response.ok || !data.ok) throw new Error(data.error || 'Chart unavailable');
      if (!controller.signal.aborted) setState({ key: requestKey, charts: data.charts, loading: false });
    }).catch(() => {
      if (!controller.signal.aborted) setState({ key: requestKey, charts: {}, loading: false });
    });
    return () => controller.abort();
  }, [requestKey, sourceVersion]);
  return state.key === requestKey ? state : { charts: {} as Record<string, StockMiniChartData>, loading: requestKey !== '[]' };
}
