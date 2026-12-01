import React, { useMemo, useState } from 'react';
import { Search, X } from 'lucide-react';
import { STOCK_QUICK_GROUPS } from '../data/rrgData';
import type {
  AssetType,
  Quadrant,
  RrgInstrument,
  RrgUniverse,
  Timeframe,
} from '../types/rrg';
import { getQuadrant } from '../types/rrg';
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
  onRemoveInstrument: (id: string) => void;
  onAddWatchlist: (watchlistName: string) => void;
}

const INDIA_ASSET_TABS: AssetType[] = ['Index', 'Stock', 'ETF'];
const WORLD_ASSET_TABS: AssetType[] = ['Index', 'ETF'];
const INDEX_WATCHLIST_CHIPS = ['Broad Market', 'Sectoral', 'Thematic', 'Strategy'];
const ETF_WATCHLIST_CHIPS = ['Alternative Assets'];
const WORLD_INDEX_CHIPS = ['All Markets', 'Americas', 'Europe', 'Asia-Pacific'];
const WORLD_ETF_CHIPS = ['Commodities'];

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
  onRemoveInstrument,
  onAddWatchlist,
}) => {
  const [searchQuery, setSearchQuery] = useState('');
  const [searchOpen, setSearchOpen] = useState(false);

  const assetTabs = universe === 'world' ? WORLD_ASSET_TABS : INDIA_ASSET_TABS;
  const chips =
    universe === 'world'
      ? activeTab === 'Index'
        ? WORLD_INDEX_CHIPS
        : WORLD_ETF_CHIPS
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
      if (inst.assetType !== activeTab) return false;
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
            <div className="watchlist-title">Quickly add items from:</div>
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
                  Select sector, index, industry group, watchlist, or WealthView.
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
            <div className="watchlist-title">
              {universe === 'world' && activeTab === 'Index'
                ? 'Quickly load markets by region:'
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
            const series = inst.series[timeframe];
            const pt = series[Math.min(windowEndIndex, series.length - 1)];
            const quadrant = getQuadrant(pt.rsRatio, pt.rsMomentum);

            return (
              <div
                key={inst.id}
                className={`symbol-pill ${QUADRANT_PILL_CLASS[quadrant]}`}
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
                <span className="pill-name">{inst.name}</span>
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
          <strong>Note:</strong> RRG® charts show you the relative strength and momentum
          for a group of stocks. Stocks with strong relative strength and momentum appear
          in the green Leading quadrant. As relative momentum fades, they typically move
          into the yellow Weakening quadrant. If relative strength then fades, they move
          into the red Lagging quadrant. Finally, when momentum starts to pick up again,
          they shift into the blue Improving quadrant. The terms &ldquo;Relative Rotation
          Graph&rdquo; and &ldquo;RRG&rdquo; are registered trademarks of{' '}
          <a
            href="https://www.relativerotationgraphs.com/"
            target="_blank"
            rel="noreferrer"
            className="rrg-research-link"
          >
            RRG Research
          </a>
          .
        </p>
      </div>
    </aside>
  );
};
