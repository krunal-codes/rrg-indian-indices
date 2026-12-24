import { formatDisplayDate } from '../data/displayDate';
import React, { useCallback, useMemo, useRef, useState } from 'react';
import { useAppDatasets } from '../data/liveData';
import { Nifty500PhaseView } from './Nifty500PhaseView';
import type { ConnectedChartWindow } from '../data/chartConnection';
import { RiskRegimeModule } from './RiskRegimeModule';
import { MarketRiskView } from './MarketRiskView';

export const MarketOverview: React.FC<{ onOpenIndiaRrg?: () => void }> = ({ onOpenIndiaRrg }) => {
  const { terminal: intel } = useAppDatasets();
  const { riskRegime: regime } = useAppDatasets();
  const resourcesRef = useRef<HTMLDialogElement>(null);
  const [resourceTarget, setResourceTarget] = useState<HTMLDivElement | null>(null);
  const [cursorDate, setCursorDate] = useState<string | null>(null);
  const [chartWindow, setChartWindow] = useState<ConnectedChartWindow | null>(null);
  const handleChartWindowChange = useCallback((window: ConnectedChartWindow | null) => {
    setChartWindow((previous) => previous?.startDate === window?.startDate && previous?.endDate === window?.endDate ? previous : window);
  }, []);
  const [analysisDate, setAnalysisDate] = useState<string | null>(null);
  const latestDate = intel.nifty500Phase?.latestDate ?? regime.weekly.timeline.filter((p) => !p.isPartial).at(-1)?.isoDate ?? '';
  const firstDate = regime.monthly.timeline[0]?.isoDate ?? '';
  const dates = useMemo(() => Array.from(new Set([
    ...regime.monthly.timeline.map((p) => p.isoDate),
    ...regime.weekly.timeline.map((p) => p.isoDate),
    ...(intel.nifty500Phase?.series ?? []).map((p) => p.date),
  ])).filter((date) => date >= firstDate && date <= latestDate).sort(), [regime, intel, firstDate, latestDate]);
  const selectedDate = analysisDate ?? latestDate;
  const selectedIndex = Math.max(0, dates.reduce((found, date, index) => date <= selectedDate ? index : found, -1));
  const setSharedDate = (date: string | null) => {
    setCursorDate(null);
    setAnalysisDate(date ? (date < firstDate ? firstDate : date > latestDate ? latestDate : date) : null);
  };

  const handleDateInput = (event: React.FormEvent<HTMLInputElement>) => {
    const date = event.currentTarget.value;
    if (date >= firstDate && date <= latestDate) setSharedDate(date);
  };

  if(!firstDate||!latestDate||!dates.length)return <section className="terminal-page" role="status"><h1>Market Overview</h1><p>Market overview history is unavailable. Use Refresh Market Data to fetch available observations. Missing data is not estimated.</p></section>;

  return (
    <div className="market-overview terminal-page">
      <header className="overview-heading">
        <h1>Market Overview</h1>
        <button type="button" className="watchlist-chip" onClick={() => resourcesRef.current?.showModal()}>Resources</button>
      </header>

      <section className="overview-date-controls" aria-label="Connected historical analysis">
        <div className="overview-date-row">
          <label htmlFor="overview-date">As of
            <input id="overview-date" type="date" min={firstDate} max={latestDate} value={selectedDate}
              onInput={handleDateInput} onChange={handleDateInput}
              onBlur={(event) => {
                if (event.currentTarget.value !== selectedDate) setSharedDate(event.currentTarget.value || null);
              }} />
          </label>
          <button type="button" className="watchlist-chip" onClick={() => setSharedDate(null)}
            disabled={!analysisDate && !cursorDate}>Latest</button>
          <span role="status">{cursorDate ? `Cursor: ${formatDisplayDate(cursorDate)}` : analysisDate ? 'Historical analysis' : 'Latest available observations'}</span>
        </div>
        <input type="range" aria-label="Connected analysis date" min={0} max={dates.length - 1}
          value={selectedIndex} onChange={(event) => setSharedDate(dates[Number(event.target.value)])} />
      </section>

      <section id="overview-price" aria-label="Price and market phase">
        <Nifty500PhaseView compact embedded chartsOnly analysisDate={analysisDate} showBreadth showFlows
          cursorDate={cursorDate} onCursorDateChange={setCursorDate} onChartWindowChange={handleChartWindowChange}
          onOpenIndiaRrg={onOpenIndiaRrg} />
      </section>

      <section id="overview-rotation" aria-label="Relative rotation and risk regime">
        <RiskRegimeModule compact embedded chartsOnly resourceTarget={resourceTarget} showBreadth={false} analysisDate={analysisDate}
          onAnalysisDateChange={setSharedDate} cursorDate={cursorDate} onCursorDateChange={setCursorDate}
          connectedWindow={chartWindow} />
      </section>

      <dialog aria-labelledby="overview-resources-title" ref={resourcesRef} id="overview-resources" className="overview-resources terminal-card">
        <div className="overview-resources-heading"><h2 id="overview-resources-title">Resources &amp; calculations</h2>
          <button type="button" className="watchlist-chip" onClick={() => resourcesRef.current?.close()}>Close</button>
        </div>
        <div className="overview-resource-content">
          <section aria-label="Methodology and data coverage">
            <h2>Methodology &amp; data</h2>
            <p>RRG-style: 10/30 SMA RS-Ratio and 9 SMA RS-Momentum versus Nifty 50 TRI. The four baskets determine the −8 to +8 regime score.</p>
            <p>Market phase uses price versus 200-day SMA, its 20-day slope, 50-day SMA, three-month momentum and 52-week drawdown.</p>
            <p>Price, breadth and cash flows share the same range and hover cursor; the RRG and regime timeline follow that cursor. Shared dates use the latest observation on or before the selected date. Weekly and monthly rotation dates can differ from daily price and breadth dates. Price history starts October 2016; breadth starts September 2016.</p>
            <p>Breadth uses current index constituents with a 200-trading-day eligibility requirement. Delisted historical members are absent (survivorship bias). Source: {intel.marketRisk.breadth.nifty500Above200Dma?.source ?? 'niftyindices.com + Yahoo Finance'}.</p>
            <p>Cash-flow history covers ten years of paired FII/DII cash-market data, compiled by Moneycontrol from provisional exchange figures. Bars show reported monthly totals, not daily point-in-time cumulative flows. Missing months are unavailable rather than substituted from another month. <a href="https://www.moneycontrol.com/stocks/marketstats/fii_dii_activity/" target="_blank" rel="noreferrer">Source &amp; history</a></p>
            <p>Stress and valuations are latest snapshots, not historical reconstructions. Backtest reports use the full supplied research sample.</p>
          </section>
          <div ref={setResourceTarget} className="overview-calculation-resources" />
          <MarketRiskView embedded showBreadth={false} />
        </div>
      </dialog>
    </div>
  );
};
