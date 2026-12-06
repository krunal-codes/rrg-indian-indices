import { useState, useRef, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Search,
  Plus,
  Calculator,
  NotebookPen,
  Bell,
  Clock,
  AlertCircle,
  X,
} from 'lucide-react';
import { stage2StocksData, sectorsAll, userProfile, subscriptionStatus } from '../data/wealthlabData';

interface TopBarProps {
  onSelectSymbol?: (symbol: string) => void;
  onAddWidgetClick?: () => void;
}

export function TopBar({ onSelectSymbol, onAddWidgetClick }: TopBarProps) {
  const navigate = useNavigate();
  const [query, setQuery] = useState('');
  const [searchOpen, setSearchOpen] = useState(false);
  const [accountOpen, setAccountOpen] = useState(false);
  const calcDialogRef = useRef<HTMLDialogElement>(null);

  // Position size calculator state
  const [capital, setCapital] = useState(1000000);
  const [riskPct, setRiskPct] = useState(1.0);
  const [entryPrice, setEntryPrice] = useState(99.99);
  const [stopLoss, setStopLoss] = useState(92.0);

  const searchRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const onDocClick = (e: MouseEvent) => {
      if (searchRef.current && !searchRef.current.contains(e.target as Node)) {
        setSearchOpen(false);
      }
    };
    document.addEventListener('mousedown', onDocClick);
    return () => document.removeEventListener('mousedown', onDocClick);
  }, []);

  const trimmed = query.trim().toLowerCase();
  const matchedStocks = trimmed
    ? stage2StocksData.stocks
        .filter(
          (s) =>
            s.symbol.toLowerCase().includes(trimmed) ||
            s.name.toLowerCase().includes(trimmed)
        )
        .slice(0, 8)
    : [];
  const matchedSectors = trimmed
    ? sectorsAll.filter((sec) => sec.name.toLowerCase().includes(trimmed)).slice(0, 4)
    : [];

  const riskAmount = (capital * riskPct) / 100;
  const riskPerShare = Math.max(0.01, entryPrice - stopLoss);
  const shares = Math.floor(riskAmount / riskPerShare);
  const positionValue = shares * entryPrice;

  const userInitial = (userProfile.name?.[0] || 'K').toUpperCase();

  return (
    <>
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white">
        <div className="flex h-14 items-center justify-between gap-4 px-4">
          {/* Brand */}
          <Link to="/dashboard" className="flex items-center gap-2.5 shrink-0">
            <img src="/logo.svg" alt="WealthLab Logo" className="h-9 w-8 object-contain" />
            <div className="leading-tight">
              <div className="text-[16px] font-bold tracking-tight text-slate-900">
                WealthLab
              </div>
              <div className="text-[11px] font-medium text-slate-500">
                Alpha Edge™ + Stage 2 Analytics
              </div>
            </div>
          </Link>

          {/* Search */}
          <div ref={searchRef} className="relative flex-1 max-w-md">
            <div className="flex items-center rounded-xl border border-slate-200 bg-white px-3 py-1.5 shadow-xs focus-within:border-blue-500 focus-within:ring-2 focus-within:ring-blue-500/15">
              <Search className="h-4 w-4 text-slate-400 shrink-0" />
              <input
                type="search"
                value={query}
                onFocus={() => setSearchOpen(true)}
                onChange={(e) => {
                  setQuery(e.target.value);
                  setSearchOpen(true);
                }}
                placeholder="Search stocks or industries.."
                className="w-full bg-transparent px-2.5 text-[13px] text-slate-800 placeholder:text-slate-400 focus:outline-none"
              />
            </div>

            {searchOpen && trimmed.length > 0 && (
              <div className="absolute left-0 right-0 top-full z-50 mt-1.5 max-h-80 overflow-y-auto rounded-xl border border-slate-200 bg-white p-1.5 shadow-lg">
                {matchedStocks.length === 0 && matchedSectors.length === 0 ? (
                  <div className="px-3 py-4 text-center text-xs text-slate-500">
                    No matching stocks or industries found
                  </div>
                ) : (
                  <>
                    {matchedStocks.map((s) => (
                      <button
                        key={s.symbol}
                        type="button"
                        onClick={() => {
                          setSearchOpen(false);
                          setQuery('');
                          if (onSelectSymbol) {
                            onSelectSymbol(s.symbol);
                          } else {
                            navigate(`/stocks/${encodeURIComponent(s.symbol)}`);
                          }
                        }}
                        className="flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-xs hover:bg-slate-50"
                      >
                        <div>
                          <div className="font-semibold text-slate-900">{s.symbol}</div>
                          <div className="text-[11px] text-slate-500">{s.name}</div>
                        </div>
                        <div className="text-right">
                          <div className="font-semibold text-slate-800">₹{s.current_price.toFixed(2)}</div>
                          <div className="text-[10px] font-medium text-emerald-600">
                            RS {s.rs_percentile}
                          </div>
                        </div>
                      </button>
                    ))}
                    {matchedSectors.map((sec) => (
                      <button
                        key={sec.name}
                        type="button"
                        onClick={() => {
                          setSearchOpen(false);
                          setQuery('');
                          navigate('/industries');
                        }}
                        className="flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-xs hover:bg-slate-50"
                      >
                        <div>
                          <div className="font-semibold text-blue-700">{sec.name}</div>
                          <div className="text-[11px] text-slate-500">
                            Sector · {sec.total_stocks} stocks
                          </div>
                        </div>
                        <span className="rounded bg-blue-50 px-1.5 py-0.5 text-[10px] font-semibold text-blue-700">
                          S2 {sec.stage2_percentage}%
                        </span>
                      </button>
                    ))}
                  </>
                )}
              </div>
            )}
          </div>

          {/* Right actions */}
          <div className="flex items-center gap-2 shrink-0">
            <button
              type="button"
              onClick={onAddWidgetClick}
              className="flex items-center gap-1.5 rounded-lg bg-[#2563eb] px-3.5 py-1.5 text-[13px] font-semibold text-white shadow-xs hover:bg-blue-700 transition-colors"
            >
              <Plus className="h-4 w-4" />
              <span>Add Widget</span>
            </button>

            <button
              type="button"
              onClick={() => calcDialogRef.current?.showModal()}
              aria-label="Position Size Calculator"
              title="Position Size Calculator"
              className="flex h-8 w-8 items-center justify-center rounded-lg text-slate-600 hover:bg-slate-100 hover:text-slate-900"
            >
              <Calculator className="h-4 w-4" />
            </button>

            <Link
              to="/notes"
              aria-label="My Notes"
              title="My Notes"
              className="flex h-8 w-8 items-center justify-center rounded-lg text-slate-600 hover:bg-slate-100 hover:text-slate-900"
            >
              <NotebookPen className="h-4 w-4" />
            </Link>

            <Link
              to="/alerts"
              aria-label="Notifications"
              title="Notifications"
              className="flex h-8 w-8 items-center justify-center rounded-lg text-slate-600 hover:bg-slate-100 hover:text-slate-900"
            >
              <Bell className="h-4 w-4" />
            </Link>

            <button
              type="button"
              aria-label="Time Machine — view past market data"
              title="Time Machine — view past market data"
              onClick={() => navigate('/stage2-history')}
              className="flex h-8 w-8 items-center justify-center rounded-lg text-slate-600 hover:bg-slate-100 hover:text-slate-900"
            >
              <Clock className="h-4 w-4" />
            </button>

            <div className="relative">
              <button
                type="button"
                onClick={() => setAccountOpen((v) => !v)}
                aria-label="Account, unread updates in What's New"
                className="relative flex h-8 w-8 items-center justify-center rounded-full bg-blue-50 text-xs font-bold text-blue-700 ring-1 ring-blue-200 hover:bg-blue-100"
              >
                {userInitial}
                <span className="absolute -right-0.5 -top-0.5 h-2 w-2 rounded-full bg-rose-500 ring-2 ring-white" />
              </button>

              {accountOpen && (
                <div className="absolute right-0 top-full z-50 mt-2 w-56 rounded-xl border border-slate-200 bg-white p-2 shadow-lg">
                  <div className="border-b border-slate-100 px-2.5 py-2">
                    <div className="text-xs font-semibold text-slate-900">{userProfile.name}</div>
                    <div className="text-[11px] text-slate-500 truncate">{userProfile.email}</div>
                  </div>
                  <Link
                    to="/profile"
                    onClick={() => setAccountOpen(false)}
                    className="mt-1 block rounded-lg px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    Profile &amp; Preferences
                  </Link>
                  <Link
                    to="/plan"
                    onClick={() => setAccountOpen(false)}
                    className="block rounded-lg px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    Subscription Plan
                  </Link>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Trial Banner */}
        {subscriptionStatus.is_trial && (
          <div className="flex items-center justify-between bg-[#b45309] px-4 py-1.5 text-white">
            <div className="flex items-center gap-2 text-[13px] font-semibold">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>Trial Ends in {subscriptionStatus.days_remaining} Days</span>
            </div>
            <Link
              to="/plan"
              className="rounded-md bg-[#f59e0b] px-3 py-1 text-xs font-bold text-slate-950 shadow-xs hover:bg-amber-400 transition-colors"
            >
              Upgrade Now
            </Link>
          </div>
        )}
      </header>

      {/* Position Size Calculator Modal */}
      <dialog
        ref={calcDialogRef}
        aria-labelledby="calc-dialog-title"
        className="m-auto w-full max-w-md rounded-2xl border border-slate-200 bg-white p-0 shadow-2xl"
      >
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-3.5">
          <h1 id="calc-dialog-title" className="text-sm font-bold text-slate-900">
            Position Size Calculator
          </h1>
          <form method="dialog">
            <button
              type="submit"
              aria-label="Close"
              className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
            >
              <X className="h-4 w-4" />
            </button>
          </form>
        </div>
        <div className="space-y-3 p-5 text-xs">
          <div className="grid grid-cols-2 gap-3">
            <label className="space-y-1">
              <span className="font-semibold text-slate-600">Portfolio Capital (₹)</span>
              <input
                type="number"
                value={capital}
                onChange={(e) => setCapital(Number(e.target.value) || 0)}
                className="w-full rounded-lg border border-slate-200 px-2.5 py-1.5 font-medium text-slate-900"
              />
            </label>
            <label className="space-y-1">
              <span className="font-semibold text-slate-600">Risk per Trade (%)</span>
              <input
                type="number"
                step="0.25"
                value={riskPct}
                onChange={(e) => setRiskPct(Number(e.target.value) || 0)}
                className="w-full rounded-lg border border-slate-200 px-2.5 py-1.5 font-medium text-slate-900"
              />
            </label>
            <label className="space-y-1">
              <span className="font-semibold text-slate-600">Entry Price (₹)</span>
              <input
                type="number"
                step="0.05"
                value={entryPrice}
                onChange={(e) => setEntryPrice(Number(e.target.value) || 0)}
                className="w-full rounded-lg border border-slate-200 px-2.5 py-1.5 font-medium text-slate-900"
              />
            </label>
            <label className="space-y-1">
              <span className="font-semibold text-slate-600">Stop Loss (₹)</span>
              <input
                type="number"
                step="0.05"
                value={stopLoss}
                onChange={(e) => setStopLoss(Number(e.target.value) || 0)}
                className="w-full rounded-lg border border-slate-200 px-2.5 py-1.5 font-medium text-slate-900"
              />
            </label>
          </div>
          <div className="grid grid-cols-3 gap-2 rounded-xl bg-slate-50 p-3 border border-slate-200">
            <div>
              <div className="text-[10px] font-semibold uppercase text-slate-500">Qty (Shares)</div>
              <div className="mt-0.5 text-base font-bold text-slate-900">{shares.toLocaleString('en-IN')}</div>
            </div>
            <div>
              <div className="text-[10px] font-semibold uppercase text-slate-500">Position Size</div>
              <div className="mt-0.5 text-base font-bold text-blue-600">
                ₹{Math.round(positionValue).toLocaleString('en-IN')}
              </div>
            </div>
            <div>
              <div className="text-[10px] font-semibold uppercase text-slate-500">Max Risk</div>
              <div className="mt-0.5 text-base font-bold text-rose-600">
                ₹{Math.round(riskAmount).toLocaleString('en-IN')}
              </div>
            </div>
          </div>
        </div>
      </dialog>
    </>
  );
}
