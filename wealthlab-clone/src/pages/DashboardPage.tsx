import { useState, useRef } from 'react';
import { Plus, X } from 'lucide-react';
import { dashboardTabs, tabWidgetsMap } from '../data/wealthlabData';
import type { DashboardTab, DashboardWidget } from '../types/wealthlab';
import { StockCandleChartWidget } from '../components/widgets/StockCandleChartWidget';
import { FundamentalsCardWidget } from '../components/widgets/FundamentalsCardWidget';
import { StocksTableWidget } from '../components/widgets/StocksTableWidget';
import { ShareholdingCardWidget } from '../components/widgets/ShareholdingCardWidget';
import { EarningsUpdatesWidget, AnnouncementsFeedWidget } from '../components/widgets/FeedsWidgets';
import { IndustryExplorerWidget } from '../components/widgets/IndustryExplorerWidget';

interface DashboardPageProps {
  selectedSymbol: string;
  onSelectSymbol: (symbol: string) => void;
  addWidgetSignal: number;
}

export function DashboardPage({ selectedSymbol, onSelectSymbol, addWidgetSignal }: DashboardPageProps) {
  const [tabs, setTabs] = useState<DashboardTab[]>(dashboardTabs);
  const [activeTabId, setActiveTabId] = useState<number>(16262); // CANSLIM active by default
  const [widgetsByTab, setWidgetsByTab] = useState<Record<number, DashboardWidget[]>>(tabWidgetsMap);
  const addDialogRef = useRef<HTMLDialogElement>(null);

  // Open Add Widget modal if triggered from TopBar
  const lastSignalRef = useRef(addWidgetSignal);
  if (addWidgetSignal !== lastSignalRef.current) {
    lastSignalRef.current = addWidgetSignal;
    setTimeout(() => addDialogRef.current?.showModal(), 0);
  }

  const activeWidgets = widgetsByTab[activeTabId] ?? tabWidgetsMap[16262];

  const handleCreateTab = () => {
    if (tabs.length >= 15) return;
    const nextId = Math.max(...tabs.map((t) => t.id)) + 1;
    const name = `Screen ${tabs.length + 1}`;
    setTabs((prev) => [...prev, { id: nextId, name, sort_order: prev.length }]);
    setWidgetsByTab((prev) => ({ ...prev, [nextId]: tabWidgetsMap[16262] }));
    setActiveTabId(nextId);
  };

  const handleRemoveWidget = (widgetId: string) => {
    setWidgetsByTab((prev) => ({
      ...prev,
      [activeTabId]: (prev[activeTabId] ?? []).filter((w) => w.id !== widgetId),
    }));
  };

  const handleAddWidget = (type: DashboardWidget['type']) => {
    const newWidget: DashboardWidget = {
      id: `w_${Date.now()}`,
      type,
      config: { symbol: selectedSymbol },
      grid: { x: 0, y: 0, w: 8, h: 6 },
    };
    setWidgetsByTab((prev) => ({
      ...prev,
      [activeTabId]: [...(prev[activeTabId] ?? []), newWidget],
    }));
    addDialogRef.current?.close();
  };

  return (
    <div className="flex flex-1 flex-col overflow-hidden bg-[#f3f5f9]">
      {/* Dashboard Tab Strip */}
      <div className="flex items-center justify-between border-b border-slate-200 bg-white px-4">
        <div className="flex items-center gap-1 overflow-x-auto">
          {tabs.map((tab) => {
            const isActive = tab.id === activeTabId;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => setActiveTabId(tab.id)}
                className={`relative px-3.5 py-2.5 text-[13px] font-semibold transition-colors ${
                  isActive
                    ? 'text-blue-600'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {tab.name}
                {isActive && (
                  <span className="absolute inset-x-2 bottom-0 h-0.5 rounded-full bg-blue-600" />
                )}
              </button>
            );
          })}
          <button
            type="button"
            onClick={handleCreateTab}
            className="ml-1 flex items-center gap-1 rounded-md px-2.5 py-1.5 text-xs font-semibold text-slate-500 hover:bg-slate-100 hover:text-slate-900"
          >
            <Plus className="h-3.5 w-3.5" />
            <span>New</span>
          </button>
        </div>

        <div className="text-xs font-semibold text-slate-400">
          {tabs.length} / 15
        </div>
      </div>

      {/* Main Dashboard Grid matching WealthLab screenshot */}
      <div className="wl-scroll flex-1 overflow-y-auto p-3">
        {activeTabId === 16262 ? (
          <div className="grid grid-cols-1 gap-3 lg:grid-cols-12">
            {/* Left column (chart + bottom row) */}
            <div className="flex flex-col gap-3 lg:col-span-6">
              <div className="h-[360px]">
                <StockCandleChartWidget symbol={selectedSymbol} onSelectSymbol={onSelectSymbol} />
              </div>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div className="h-[270px]">
                  <ShareholdingCardWidget />
                </div>
                <div className="h-[270px]">
                  <EarningsUpdatesWidget />
                </div>
              </div>
            </div>

            {/* Middle column (Fundamentals tall card) */}
            <div className="h-[642px] lg:col-span-3">
              <FundamentalsCardWidget symbol={selectedSymbol} />
            </div>

            {/* Right column (Stocks Table + Announcements Feed) */}
            <div className="flex flex-col gap-3 lg:col-span-3">
              <div className="h-[360px]">
                <StocksTableWidget
                  selectedSymbol={selectedSymbol}
                  onSelectSymbol={onSelectSymbol}
                />
              </div>
              <div className="h-[270px]">
                <AnnouncementsFeedWidget />
              </div>
            </div>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-3 lg:grid-cols-12">
            {activeWidgets.map((w) => {
              const colSpan = w.grid.w >= 12 ? 'lg:col-span-6' : w.grid.w >= 9 ? 'lg:col-span-5' : 'lg:col-span-4';
              return (
                <div key={w.id} className={`h-[360px] ${colSpan}`}>
                  {w.type === 'stock-candle-chart' && (
                    <StockCandleChartWidget symbol={selectedSymbol} onSelectSymbol={onSelectSymbol} />
                  )}
                  {w.type === 'fundamentals-card' && (
                    <FundamentalsCardWidget symbol={selectedSymbol} onRemove={() => handleRemoveWidget(w.id)} />
                  )}
                  {w.type === 'stocks-table' && (
                    <StocksTableWidget
                      title={(w.config.title as string) || '49 / 2,265 stocks'}
                      selectedSymbol={selectedSymbol}
                      onSelectSymbol={onSelectSymbol}
                    />
                  )}
                  {w.type === 'shareholding-card' && (
                    <ShareholdingCardWidget onRemove={() => handleRemoveWidget(w.id)} />
                  )}
                  {w.type === 'earnings-updates-feed' && <EarningsUpdatesWidget />}
                  {w.type === 'announcements-feed' && <AnnouncementsFeedWidget />}
                  {(w.type === 'industry-explorer' ||
                    w.type === 'sector-growth-chart' ||
                    w.type === 'rs-movers' ||
                    w.type === 'stage-transitions' ||
                    w.type === 'rotation-signal-card') && <IndustryExplorerWidget />}
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Add Widget Dialog */}
      <dialog
        ref={addDialogRef}
        aria-labelledby="add-widget-title"
        className="m-auto w-full max-w-md rounded-2xl border border-slate-200 bg-white p-0 shadow-2xl"
      >
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-3.5">
          <h1 id="add-widget-title" className="text-sm font-bold text-slate-900">
            Add Widget to Dashboard
          </h1>
          <form method="dialog">
            <button type="submit" aria-label="Close" className="rounded-lg p-1 text-slate-400 hover:bg-slate-100">
              <X className="h-4 w-4" />
            </button>
          </form>
        </div>
        <div className="grid grid-cols-2 gap-2.5 p-5 text-xs">
          {(
            [
              ['stock-candle-chart', 'Stock Candlestick Chart'],
              ['fundamentals-card', 'Fundamentals & Ratios'],
              ['stocks-table', 'Stage 2 Stocks Table'],
              ['shareholding-card', 'Shareholding Pattern'],
              ['earnings-updates-feed', 'Earnings Updates Feed'],
              ['announcements-feed', 'Company Filings Feed'],
              ['industry-explorer', 'Industry Explorer'],
            ] as Array<[DashboardWidget['type'], string]>
          ).map(([type, label]) => (
            <button
              key={type}
              type="button"
              onClick={() => handleAddWidget(type)}
              className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-3 text-left font-semibold text-slate-800 hover:border-blue-500 hover:bg-blue-50/50"
            >
              {label}
            </button>
          ))}
        </div>
      </dialog>
    </div>
  );
}
