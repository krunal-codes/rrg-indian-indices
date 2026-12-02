import React, { useMemo, useState } from 'react';
import { Search, X } from 'lucide-react';
import { STOCK_QUICK_GROUPS, TOP_DOWN_PRESETS } from '../data/rrgData';
import nifty500SubIndustries from '../data/nifty500SubIndustries.json';
import type {
  AssetType,
  Quadrant,
  RrgInstrument,
  RrgUniverse,
  Timeframe,
} from '../types/rrg';
import { getQuadrant, pickReferenceEndDate, resolveSeriesWindow } from '../types/rrg';
import { getTerminalIntelligence } from '../data/terminalData';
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
  onLoadSubIndustriesIndex?: () => void;
}

const NIFTY500_SECTOR_DRILL_OPTIONS = [
  { id: 'NIFTY_IT', label: 'Nifty IT (25)' },
  { id: 'NIFTY_FMCG', label: 'Nifty FMCG (28)' },
  { id: 'NIFTY_PHARMA', label: 'Nifty Pharma / Healthcare (44)' },
  { id: 'NIFTY_AUTO', label: 'Nifty Auto (40)' },
  { id: 'NIFTY_BANK', label: 'Nifty Bank / FinServ (98)' },
  { id: 'NIFTY_CAPITAL_GOODS', label: 'Nifty Capital Goods (70)' },
  { id: 'NIFTY_CHEMICALS', label: 'Nifty Chemicals (26)' },
  { id: 'NIFTY_METAL', label: 'Nifty Metal (20)' },
  { id: 'NIFTY_POWER', label: 'Nifty Power (19)' },
  { id: 'NIFTY_OIL_GAS', label: 'Nifty Oil & Gas (19)' },
  { id: 'NIFTY_CONSUMER_DURABLES', label: 'Nifty Consumer Durables (16)' },
  { id: 'NIFTY_CONSUMER_SERVICES', label: 'Nifty Consumer Services (23)' },
  { id: 'NIFTY_REALTY', label: 'Nifty Realty (14)' },
  { id: 'NIFTY_CONSTRUCTION', label: 'Nifty Construction (13)' },
  { id: 'NIFTY_CEMENT', label: 'Nifty Cement (11)' },
  { id: 'NIFTY_TELECOMMUNICATIONS', label: 'Nifty Telecom (11)' },
  { id: 'NIFTY_MEDIA', label: 'Nifty Media (4)' },
  { id: 'NIFTY_50', label: 'Nifty 50 (50)' },
  { id: 'NIFTY_MIDCAP_150', label: 'Nifty Midcap 150 (150)' },
  { id: 'NIFTY_SMALLCAP_250', label: 'Nifty Smallcap 250 (250)' },
  { id: 'ind:Services', label: 'Industry: Services (14)' },
  { id: 'ind:Textiles', label: 'Industry: Textiles (5)' },
  { id: 'ind:Chemicals', label: 'Industry: Chemicals (26)' },
  { id: 'ind:Diversified', label: 'Industry: Diversified (1)' },
];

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

  const whaleResearchWatchlists = useMemo(() => {
    if (universe !== 'india' || activeTab !== 'Index') return [];
    const sectors = allInstruments.filter(
      (i) => i.assetType === 'Index' && i.watchlist === 'Sectoral',
    );
    const nsdlSectors = getTerminalIntelligence().institutionalFlows.nsdlSectorFpi.sectors;
    const inflowIds = new Set<string>();
    const sustainedInflowIds = new Set<string>();
    const outflowIds = new Set<string>();
    for (const row of nsdlSectors) {
      for (const id of row.matchedRrgIds) {
        if (row.latestFortnightCr > 0) inflowIds.add(id);
        if (row.latestFortnightCr > 0 && row.m3Cr > 0) sustainedInflowIds.add(id);
        if (row.latestFortnightCr < 0 && row.m3Cr < 0) outflowIds.add(id);
      }
    }

    const earlyAccum: string[] = [];
    const sustainedLead: string[] = [];
    const distrib: string[] = [];
    const improvingNoFlow: string[] = [];
    const inflowNoRs: string[] = [];
    const crowdedLeading: string[] = [];

    for (const s of sectors) {
      const { endPoint: pt } = resolveSeriesWindow(
        s.series[timeframe],
        windowEndIndex,
        0,
      );
      if (!pt) continue;
      const q = getQuadrant(pt.rsRatio, pt.rsMomentum);
      const hasInflow = inflowIds.has(s.id);
      const hasSustained = sustainedInflowIds.has(s.id);
      const hasOutflow = outflowIds.has(s.id);

      if (q === 'Improving' && hasInflow) earlyAccum.push(s.id);
      else if (q === 'Improving') improvingNoFlow.push(s.id);
      if (q === 'Leading' && pt.rsRatio >= 103.5) crowdedLeading.push(s.id);
      if (q === 'Leading' && hasSustained) sustainedLead.push(s.id);
      if ((q === 'Weakening' || q === 'Lagging') && hasOutflow) distrib.push(s.id);
      if ((q === 'Weakening' || q === 'Lagging') && hasInflow) inflowNoRs.push(s.id);
    }

    return [
      { label: 'Potential early accumulation', ids: earlyAccum, note: 'Improving RS + positive latest NSDL fortnight FPI inflow' },
      { label: 'Sustained institutional leadership', ids: sustainedLead, note: 'Leading RS + positive 1F & 3M NSDL FPI inflows' },
      { label: 'Potential institutional distribution', ids: distrib, note: 'Weakening/Lagging RS + 1F & 3M NSDL FPI outflows' },
      { label: 'Improving RS without inflows', ids: improvingNoFlow, note: 'Improving RS without positive latest NSDL inflow' },
      { label: 'Inflows without improving RS', ids: inflowNoRs, note: 'Positive latest NSDL FPI inflow despite Weakening/Lagging RS' },
      { label: 'Potentially crowded (RS ≥ 103.5)', ids: crowdedLeading, note: 'Stretched Leading; verify valuations/earnings in Sharpely/Trendlyne' },
    ];
  }, [universe, activeTab, allInstruments, timeframe, windowEndIndex]);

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
                <div className="watchlist-title">All Nifty 500 Sector Stocks (Weekly / Monthly):</div>
                <div className="select-wrap full-w">
                  <select
                    aria-label="Drill into any Nifty 500 sector's stocks"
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
                      Select sector or sub-industry (94)...
                    </option>
                    <optgroup label="NSE Sectors & Broad Industries">
                      {NIFTY500_SECTOR_DRILL_OPTIONS.map((opt) => (
                        <option key={opt.id} value={opt.id}>
                          {opt.label}
                        </option>
                      ))}
                    </optgroup>
                    <optgroup label={`Granular Sub-Industries (${nifty500SubIndustries.length})`}>
                      {nifty500SubIndustries.map((sub) => (
                        <option key={sub.id} value={sub.id}>
                          {sub.label}
                        </option>
                      ))}
                    </optgroup>
                  </select>
                </div>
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
              <div style={{ marginBottom: 10 }}>
                <div className="watchlist-title">Top-Down Funnel:</div>
                <div className="watchlist-chips">
                  {TOP_DOWN_PRESETS.map((p) => (
                    <button
                      key={p.label}
                      type="button"
                      className="watchlist-chip"
                      title={p.note}
                      onClick={() => onReplaceSelection(p.ids)}
                    >
                      {p.label}
                    </button>
                  ))}
                  {onLoadSubIndustriesIndex && (
                    <button
                      type="button"
                      className="watchlist-chip"
                      title="Load all 94 granular Nifty 500 Sub-Industries onto Index RRG (Weekly & Monthly)"
                      onClick={onLoadSubIndustriesIndex}
                    >
                      3. Sub-Industries (All 94)
                    </button>
                  )}
                </div>
              </div>
            )}
            <div className="watchlist-title">
              {universe === 'world'
                ? 'Quickly load by category:'
                : activeTab === 'Index'
                  ? 'Add all by NSE index family:'
                  : 'Quickly add from your watchlists:'}
            </div>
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
            {whaleResearchWatchlists.length > 0 && (
              <div className="research-lens-box">
                <div className="watchlist-title" style={{ marginBottom: 6 }}>
                  Research Classifications (Non-Signal):
                </div>
                <div className="watchlist-chips">
                  {whaleResearchWatchlists.map((w) => (
                    <button
                      key={w.label}
                      type="button"
                      className="watchlist-chip"
                      disabled={w.ids.length === 0}
                      title={`${w.note} (${w.ids.length} matched)`}
                      onClick={() => onAddInstruments(w.ids)}
                    >
                      {w.label} ({w.ids.length})
                    </button>
                  ))}
                </div>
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
                <span className="pill-name">
                  {inst.name}
                  {!pt && firstDate ? ` (starts ${firstDate})` : ''}
                </span>
                {inst.id.startsWith('SUB_') && onDrillSectorStocks && (
                  <button
                    type="button"
                    className="watchlist-chip"
                    style={{ marginLeft: 'auto', padding: '1px 6px', fontSize: 11 }}
                    title={`Drill into ${inst.name} constituent stocks`}
                    onClick={() => onDrillSectorStocks(`sub:${inst.name}`)}
                  >
                    Stocks →
                  </button>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Tip & Note Card */}
      <div className="sidebar-card tip-note-card">
        <p className="tip-text">
          <strong>Tip:</strong> Click and Drag an area of the chart to zoom.
        </p>
        <p className="note-text">
          <strong>Methodology:</strong> This RRG-style chart plots 10/30 SMA relative
          strength (RS-Ratio) against 9-period ratio momentum (RS-Momentum), centered at
          100. Leaders sit in green (Leading); fading momentum rotates clockwise into
          yellow (Weakening), then red (Lagging), and recovering momentum into blue
          (Improving).
        </p>
      </div>
    </aside>
  );
};
