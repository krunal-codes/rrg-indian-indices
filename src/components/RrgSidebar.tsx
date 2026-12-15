import React, { useMemo, useState } from 'react';
import { Search, X } from 'lucide-react';
import { STOCK_QUICK_GROUPS } from '../data/rrgData';
import nseCatalog from '../data/nseClassificationCatalog.json';
import {nseGroupDrillId} from '../data/nseClassification';
const nifty500SubIndustries=nseCatalog.basic;
const nseIndustries=nseCatalog.industry;
const nseSectors=nseCatalog.sector;
import type {
  AssetType,
  Quadrant,
  RrgInstrument,
  RrgUniverse,
  Timeframe,
} from '../types/rrg';
import { getQuadrant, pickReferenceEndDate, resolveSeriesWindow } from '../types/rrg';
import { IndiaFlag } from './IndiaFlag';

interface RrgSidebarProps {
  universe?: RrgUniverse;
  activeTab: AssetType;
  onTabChange: (tab: AssetType) => void;
  allInstruments: RrgInstrument[];
  selectedInstruments: RrgInstrument[];
  timeframe: Timeframe;
  windowEndIndex: number;
  onAddInstrument: (id: string) => void;
  onAddInstruments: (ids: string[]) => void;
  onReplaceSelection?: (ids: string[]) => void;
  onRemoveInstrument: (id: string) => void;
  onAddWatchlist: (watchlistName: string) => void;
  customWatchlists?: Array<{ name: string; ids: string[] }>;
  onSaveCustomWatchlist?: (name: string) => void;
  onDeleteCustomWatchlist?: (name: string) => void;
  onDrillSectorStocks?: (sectorId: string) => void;
  onLoadSubIndustriesIndex?: (level?:'sector'|'industry'|'basic') => void;
}


const INDIA_ASSET_TABS: AssetType[] = ['Index', 'Stock', 'ETF'];
const WORLD_ASSET_TABS: AssetType[] = ['Index', 'ETF'];
const INDEX_WATCHLIST_CHIPS = ['Broad Market', 'Sectoral', 'Thematic', 'Strategy'];
const ETF_WATCHLIST_CHIPS = ['Alternative Assets'];
const WORLD_CATEGORY_CHIPS = [
  'All Markets',
  'Global Macro Proxies',
  'Americas',
  'Europe',
  'Asia-Pacific',
  'Emerging Markets',
  'Precious Metals',
  'Industrial Commodities',
  'Energy',
  'Government Bonds',
  'Corporate Bonds',
  'Currencies',
  'Risk Assets',
  'Defensive Assets',
];

const QUADRANT_PILL_CLASS: Record<Quadrant, string> = {
  Leading: 'pill-leading',
  Improving: 'pill-improving',
  Weakening: 'pill-weakening',
  Lagging: 'pill-lagging',
};

export const RrgSidebar: React.FC<RrgSidebarProps> = ({
  universe = 'india',
  activeTab,
  onTabChange,
  allInstruments,
  selectedInstruments,
  timeframe,
  windowEndIndex,
  onAddInstrument,
  onAddInstruments,
  onReplaceSelection,
  onRemoveInstrument,
  onAddWatchlist,
  customWatchlists = [],
  onSaveCustomWatchlist,
  onDeleteCustomWatchlist,
  onDrillSectorStocks,
  onLoadSubIndustriesIndex,
}) => {
  const [searchQuery, setSearchQuery] = useState('');
  const [searchOpen, setSearchOpen] = useState(false);
  const [newWatchlistName, setNewWatchlistName] = useState('');

  const assetTabs = universe === 'world' ? WORLD_ASSET_TABS : INDIA_ASSET_TABS;
  const chips =
    universe === 'world'
      ? WORLD_CATEGORY_CHIPS
      : activeTab === 'Index'
        ? INDEX_WATCHLIST_CHIPS
        : ETF_WATCHLIST_CHIPS;

  const selectedIds = useMemo(
    () => new Set(selectedInstruments.map((i) => i.id)),
    [selectedInstruments],
  );

  const searchResults = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return allInstruments.filter((inst) => {
      if (universe !== 'world' && inst.assetType !== activeTab) return false;
      if (selectedIds.has(inst.id)) return false;
      if (!q) return true;
      return (
        inst.name.toLowerCase().includes(q) ||
        inst.shortCode.toLowerCase().includes(q)
      );
    });
  }, [allInstruments, activeTab, selectedIds, searchQuery]);

  const searchPlaceholder =
    activeTab === 'Index'
      ? 'Search and add indices'
      : activeTab === 'Stock'
        ? 'Search and add stocks'
        : 'Search and add ETFs';

  return (
    <aside className="rrg-sidebar">
      {/* Instrument Selector Card */}
      <div className="sidebar-card">
        {/* Segmented Control */}
        <div className="segmented-control" role="tablist" aria-label="Asset type">
          {assetTabs.map((tab) => (
            <button
              key={tab}
              type="button"
              role="tab"
              aria-selected={activeTab === tab}
              className={`seg-btn ${activeTab === tab ? 'active' : ''}`}
              onClick={() => {
                onTabChange(tab);
                setSearchQuery('');
              }}
            >
              {tab}
            </button>
          ))}
        </div>

        {/* Watchlists / Quick-Add */}
        {activeTab === 'Stock' ? (
          <div className="watchlist-section">
            {universe === 'india' && onDrillSectorStocks && (
              <div style={{ marginBottom: 10 }}>
                <div className="watchlist-title">Sector / industry stocks (Weekly / Monthly)</div>
                <div className="select-wrap full-w">
                  <select
                    aria-label="NSE classification stocks"
                    className="sharp-select full-w"
                    defaultValue=""
                    onChange={(e) => {
                      const sid = e.target.value;
                      if (sid) {
                        onDrillSectorStocks(sid);
                        e.target.value = '';
                      }
                    }}
                  >
                    <option value="" disabled>
                      Select sector, industry or basic industry...
                    </option>
                    <optgroup label="NSE Sectors">
                      {nseSectors.map(group=><option key={group.id} value={group.id} disabled={group.count===0}>{group.label}{group.count===0?' · no verified members':''}</option>)}
                    </optgroup>
                    <optgroup label="NSE Industries">
                      {nseIndustries.map(group=><option key={group.id} value={group.id} disabled={group.count===0}>{group.label}{group.count===0?' · no verified members':''}</option>)}
                    </optgroup>
                    <optgroup label="NSE Basic Industries">
                      {nifty500SubIndustries.map((sub) => (
                        <option key={sub.id} value={sub.id} disabled={sub.count===0}>
                          {sub.label}{sub.count===0?' · no verified members':''}
                        </option>
                      ))}
                    </optgroup>
                    {nseCatalog.unmapped.length>0&&<option value="nse-unclassified">Classification pending ({nseCatalog.unmapped.length})</option>}
                  </select>
                </div>
                <details className="nse-coverage-note"><summary>Coverage</summary><p>Official NSE catalog: {nseSectors.length} sectors, {nseIndustries.length} industries and {nifty500SubIndustries.length} basic industries. Stocks mapped: {nseSectors.reduce((sum,g)=>sum+g.count,0).toLocaleString('en-IN')} securities; {nseCatalog.unmapped.length} await classification. Sources: {Object.entries(nseCatalog.mappingSources).map(([name,count])=>`${name} ${count.toLocaleString('en-IN')}`).join(' · ')}.</p><p>Chart counts are smaller when baskets lack observed prices, contain one member or lack full 10/30/9 history. Monthly charts need more history than weekly. Initially, up to 20 Leading/Improving groups are plotted. The Stock tab lists the full catalog and verified member counts.</p><a href="https://www.niftyindices.com/resources/industry-classification" target="_blank" rel="noreferrer">NSE classification ↗</a></details>
              </div>
            )}
            <div className="watchlist-title">Starter Leader Presets (replaces chart):</div>
            <div className="watchlist-chips" style={{ marginBottom: 8 }}>
              {STOCK_QUICK_GROUPS.map((g) => (
                <button
                  key={g.label}
                  type="button"
                  className="watchlist-chip"
                  onClick={() => (onReplaceSelection ?? onAddInstruments)(g.ids)}
                >
                  {g.label}
                </button>
              ))}
            </div>
            <div className="select-wrap full-w">
              <select
                aria-label="Quickly add stocks from group"
                className="sharp-select full-w"
                defaultValue=""
                onChange={(e) => {
                  const group = STOCK_QUICK_GROUPS.find(
                    (g) => g.label === e.target.value,
                  );
                  if (group) {
                    onAddInstruments(group.ids);
                    e.target.value = '';
                  }
                }}
              >
                <option value="" disabled>
                  Append preset stock group...
                </option>
                {STOCK_QUICK_GROUPS.map((g) => (
                  <option key={g.label} value={g.label}>
                    {g.label}
                  </option>
                ))}
              </select>
            </div>
          </div>
        ) : (
          <div className="watchlist-section">
            {universe === 'india' && activeTab === 'Index' && onReplaceSelection && (
              <div style={{ marginBottom: 12 }}>
                <div className="watchlist-title">NSE classification</div>
                <div className="funnel-steps">
                  {onLoadSubIndustriesIndex&&([['sector','NSE Sectors'],['industry','NSE Industries'],['basic','NSE Basic Industries']] as const).map(([level,label],index)=><button key={level} type="button" className="funnel-step-btn" title={`Load ${label} observed stock baskets against Nifty 50 TRI`} onClick={()=>onLoadSubIndustriesIndex(level)}><span className="funnel-step-num">{index+1}</span><span className="funnel-step-label">{label} ({nseCatalog[level].length})</span><span className="funnel-step-arrow" aria-hidden="true">→</span></button>)}
                </div>
                <details className="nse-coverage-note"><summary>Coverage</summary><p>Official NSE catalog: {nseSectors.length} sectors, {nseIndustries.length} industries and {nifty500SubIndustries.length} basic industries. Stocks mapped: {nseSectors.reduce((sum,g)=>sum+g.count,0).toLocaleString('en-IN')} securities; {nseCatalog.unmapped.length} await classification. Sources: {Object.entries(nseCatalog.mappingSources).map(([name,count])=>`${name} ${count.toLocaleString('en-IN')}`).join(' · ')}.</p><p>Chart counts are smaller when baskets lack observed prices, contain one member or lack full 10/30/9 history. Monthly charts need more history than weekly. Initially, up to 20 Leading/Improving groups are plotted. The Stock tab lists the full catalog and verified member counts.</p><a href="https://www.niftyindices.com/resources/industry-classification" target="_blank" rel="noreferrer">NSE classification ↗</a></details>
              </div>
            )}
            <div className="watchlist-title">
              {universe === 'world'
                ? 'Quickly load by category:'
                : activeTab === 'Index'
                  ? 'Add NSE Index Family'
                  : 'Quickly add from your watchlists:'}
            </div>
            {universe === 'india' && activeTab === 'Index' ? (
              <div className="nse-family-grid">
                {chips.map((chip) => (
                  <button
                    key={chip}
                    type="button"
                    className="nse-family-btn"
                    title={`Add all ${chip} indices to the chart`}
                    onClick={() => onAddWatchlist(chip)}
                  >
                    + {chip}
                  </button>
                ))}
              </div>
            ) : (
              <div className="watchlist-chips">
                {chips.map((chip) => (
                  <button
                    key={chip}
                    type="button"
                    className="watchlist-chip"
                    onClick={() => onAddWatchlist(chip)}
                  >
                    {chip}
                  </button>
                ))}
              </div>
            )}
            {onSaveCustomWatchlist && (
              <div className="custom-wl-box">
                <div className="custom-wl-row">
                  <input
                    type="text"
                    className="custom-wl-input"
                    placeholder="Save current selection..."
                    value={newWatchlistName}
                    onChange={(e) => setNewWatchlistName(e.target.value)}
                  />
                  <button
                    type="button"
                    className="custom-wl-save"
                    disabled={!newWatchlistName.trim() || selectedInstruments.length === 0}
                    onClick={() => {
                      const trimmed = newWatchlistName.trim();
                      if (!trimmed) return;
                      onSaveCustomWatchlist(trimmed);
                      setNewWatchlistName('');
                    }}
                  >
                    Save
                  </button>
                </div>
                {customWatchlists.length > 0 && (
                  <div className="watchlist-chips" style={{ marginTop: 6 }}>
                    {customWatchlists.map((wl) => (
                      <span key={wl.name} className="custom-wl-chip">
                        <button
                          type="button"
                          className="custom-wl-load"
                          onClick={() => onAddInstruments(wl.ids)}
                          title={`Load ${wl.ids.length} items`}
                        >
                          {wl.name}
                        </button>
                        {onDeleteCustomWatchlist && (
                          <button
                            type="button"
                            className="custom-wl-del"
                            aria-label={`Delete watchlist ${wl.name}`}
                            onClick={() => onDeleteCustomWatchlist(wl.name)}
                          >
                            <X size={11} />
                          </button>
                        )}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* Search Input */}
        <div className="search-wrap">
          <Search size={15} className="search-icon" aria-hidden="true" />
          <input
            type="text"
            className="search-input"
            placeholder={searchPlaceholder}
            value={searchQuery}
            onFocus={() => setSearchOpen(true)}
            onBlur={() => {
              setTimeout(() => setSearchOpen(false), 160);
            }}
            onChange={(e) => {
              setSearchQuery(e.target.value);
              setSearchOpen(true);
            }}
          />
          {searchOpen && searchResults.length > 0 && (
            <div className="search-dropdown" role="listbox">
              {searchResults.map((inst) => (
                <button
                  key={inst.id}
                  type="button"
                  className="search-option"
                  onMouseDown={(e) => {
                    e.preventDefault();
                    onAddInstrument(inst.id);
                    setSearchQuery('');
                    setSearchOpen(false);
                  }}
                >
                  {inst.flag ? (
                    <span className="emoji-flag" aria-hidden="true">
                      {inst.flag}
                    </span>
                  ) : (
                    <IndiaFlag size={16} />
                  )}
                  <span>{inst.name}</span>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Selected Symbols Pills */}
        {selectedInstruments.length > 0 && (
          <div className="selected-pills-header">
            <span>Selected ({selectedInstruments.length})</span>
            {selectedInstruments.length > 12 && (
              <span>Scroll list</span>
            )}
          </div>
        )}
        <div className="selected-pills">
          {selectedInstruments.map((inst) => {
            const refEndDate = pickReferenceEndDate(
              selectedInstruments,
              timeframe,
              windowEndIndex,
            );
            const { endPoint: pt } = resolveSeriesWindow(
              inst.series[timeframe],
              windowEndIndex,
              0,
              refEndDate,
            );
            const quadrant = pt ? getQuadrant(pt.rsRatio, pt.rsMomentum) : null;
            const firstDate = inst.series[timeframe]?.[0]?.date;

            return (
              <div
                key={inst.id}
                className={`symbol-pill ${quadrant ? QUADRANT_PILL_CLASS[quadrant] : ''}`}
                title={!pt && firstDate ? `RRG history starts ${firstDate}` : undefined}
              >
                <button
                  type="button"
                  className="pill-remove"
                  aria-label={`Remove ${inst.name}`}
                  onClick={() => onRemoveInstrument(inst.id)}
                >
                  <X size={13} />
                </button>
                {inst.flag ? (
                  <span className="emoji-flag" aria-hidden="true">
                    {inst.flag}
                  </span>
                ) : (
                  <IndiaFlag size={18} />
                )}
                <span className="pill-name" title={inst.name}>
                  {inst.name}
                  {!pt ? firstDate ? ` (starts ${firstDate})` : ` · No ${timeframe} signal` : ''}
                </span>
                {(inst.id.startsWith('SUB_')||inst.id.startsWith('IND_NSE_')||inst.id.startsWith('SEC_NSE_')) && onDrillSectorStocks && (
                  <button
                    type="button"
                    className="pill-drill-btn"
                    title={`Drill into ${inst.name} constituent stocks`}
                    onClick={() => onDrillSectorStocks(nseGroupDrillId(inst.id)??`sub:${inst.name}`)}
                  >
                    Stocks →
                  </button>
                )}
              </div>
            );
          })}
        </div>
      </div>

    </aside>
  );
};
