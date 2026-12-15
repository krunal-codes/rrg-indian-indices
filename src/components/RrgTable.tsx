import React, { useMemo, useState } from 'react';
import { ArrowDown, ArrowUp, ArrowUpDown, ExternalLink } from 'lucide-react';
import type {
  BenchmarkInfo,
  CurrencyMode,
  Quadrant,
  RrgInstrument,
  RrgUniverse,
  Timeframe,
} from '../types/rrg';
import { getQuadrant, parseRrgDateMs, pickReferenceEndDate, resolveSeriesWindow } from '../types/rrg';
import { IndiaFlag } from './IndiaFlag';
import { SaveStockButton } from './SaveStockButton';
import { useSavedStocks } from '../data/savedStocks';
import { StockMiniTrend } from './StockMiniTrend';
import { DvmScores, useDvmScores } from './DvmScores';
import { stockLinks } from '../data/stockLinks';
import { useStockMiniCharts } from '../data/stockMiniCharts';

interface RrgTableProps {
  instruments: RrgInstrument[];
  checkedIds: Set<string>;
  onToggleOne: (id: string) => void;
  onToggleAll: (checked: boolean) => void;
  timeframe: Timeframe;
  windowEndIndex: number;
  tailLength: number;
  benchmark: BenchmarkInfo;
  universe?: RrgUniverse;
  currencyMode?: CurrencyMode;
}

type SortDir = 'none' | 'ascending' | 'descending';

const QUADRANT_ORDER: Record<Quadrant, number> = {
  Leading: 0,
  Improving: 1,
  Weakening: 2,
  Lagging: 3,
};

const QUADRANT_ROW_CLASS: Record<Quadrant, string> = {
  Leading: 'row-leading',
  Improving: 'row-improving',
  Weakening: 'row-weakening',
  Lagging: 'row-lagging',
};

function formatPrice(
  val: number,
  universe: RrgUniverse,
  currencyMode: CurrencyMode,
  currency?: string,
): string {
  if (universe === 'india') {
    return `₹ ${val.toLocaleString('en-IN', {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })}`;
  }
  const formatted = val.toLocaleString('en-US', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
  if (currencyMode === 'usd' || currency === 'USD') {
    return `$ ${formatted}`;
  }
  return currency ? `${formatted} ${currency}` : formatted;
}

export const RrgTable: React.FC<RrgTableProps> = ({
  instruments,
  checkedIds,
  onToggleOne,
  onToggleAll,
  timeframe,
  windowEndIndex,
  tailLength,
  benchmark,
  universe = 'india',
  currencyMode = 'usd',
}) => {
  const savedStocks = useSavedStocks();
  const [sortDir, setSortDir] = useState<SortDir>('none');
  const [statusMessage, setStatusMessage] = useState('');
  const showStockCharts = universe === 'india' && instruments.some(inst => inst.assetType === 'Stock');
  const dvm = useDvmScores(showStockCharts);

  const refEndDate = useMemo(
    () => pickReferenceEndDate(instruments, timeframe, windowEndIndex),
    [instruments, timeframe, windowEndIndex],
  );

  const rows = useMemo(() => {
    const mapped = instruments
      .map((inst) => {
        const series = inst.series[timeframe];
        const { slice, endPoint: pt, startPoint: startPt } = resolveSeriesWindow(
          series,
          windowEndIndex,
          tailLength,
          refEndDate,
        );
        if (!pt) return null;
        const changePct =
          tailLength > 0 && startPt && startPt.price > 0
            ? ((pt.price / startPt.price) - 1) * 100
            : inst.changePct;
        const quadrant = getQuadrant(pt.rsRatio, pt.rsMomentum);

        // Compute previous quadrant, transition date, and RS/Momentum direction
        const endIdx = series.indexOf(pt);
        const prevPt = endIdx > 0 ? series[endIdx - 1] : undefined;
        let prevQuadrant: Quadrant = quadrant;
        let transitionDate = '—';
        for (let k = endIdx - 1; k >= 0; k--) {
          const qk = getQuadrant(series[k].rsRatio, series[k].rsMomentum);
          if (qk !== quadrant) {
            prevQuadrant = qk;
            transitionDate = series[k + 1]?.date ?? pt.date;
            break;
          }
        }
        const rsDir = prevPt
          ? pt.rsRatio >= prevPt.rsRatio
            ? '↗'
            : '↘'
          : '•';
        const momDir = prevPt
          ? pt.rsMomentum >= prevPt.rsMomentum
            ? '↗'
            : '↘'
          : '•';

        return {
          instrument: inst,
          rsRatio: pt.rsRatio,
          rsMomentum: pt.rsMomentum,
          price: pt.price,
          changePct,
          quadrant,
          prevQuadrant,
          transitionDate,
          rsDir,
          momDir,
          sliceLen: slice.length,
          date: pt.date,
        };
      })
      .filter((row): row is NonNullable<typeof row> => row !== null);

    if (sortDir === 'ascending') {
      return [...mapped].sort((a, b) => a.changePct - b.changePct);
    }
    if (sortDir === 'descending') {
      return [...mapped].sort((a, b) => b.changePct - a.changePct);
    }
    return [...mapped].sort((a, b) => {
      const qDiff = QUADRANT_ORDER[a.quadrant] - QUADRANT_ORDER[b.quadrant];
      if (qDiff !== 0) return qDiff;
      return a.instrument.name.localeCompare(b.instrument.name);
    });
  }, [instruments, timeframe, windowEndIndex, tailLength, refEndDate, sortDir]);

  const miniRequestKey = useMemo(() => JSON.stringify(showStockCharts ? rows
    .filter(row => row.instrument.assetType === 'Stock' && parseRrgDateMs(row.date) !== null)
    .map(row => ({ id: row.instrument.id, symbol: row.instrument.yfTicker,
      asOf: new Date(parseRrgDateMs(row.date)!).toISOString().slice(0, 10) }))
    .sort((a, b) => a.id.localeCompare(b.id)) : []), [rows, showStockCharts]);
  const miniCharts = useStockMiniCharts(miniRequestKey, instruments);

  const benchmarkDisplay = useMemo(() => {
    const bSeries = benchmark.series?.[timeframe];
    if (!bSeries || bSeries.length === 0) {
      return { price: benchmark.price, changePct: benchmark.changePct };
    }
    const { endPoint: endPt, startPoint: startPt } = resolveSeriesWindow(
      bSeries,
      windowEndIndex,
      tailLength,
      refEndDate,
    );
    if (!endPt) {
      return { price: benchmark.price, changePct: benchmark.changePct };
    }
    const changePct =
      tailLength > 0 && startPt && startPt.price > 0
        ? ((endPt.price / startPt.price) - 1) * 100
        : benchmark.changePct;
    return { price: endPt.price, changePct };
  }, [benchmark, timeframe, windowEndIndex, tailLength, refEndDate]);

  const allChecked =
    instruments.length > 0 && instruments.every((inst) => checkedIds.has(inst.id));
  const someChecked =
    instruments.some((inst) => checkedIds.has(inst.id)) && !allChecked;

  const handleSortClick = () => {
    const nextDir: SortDir =
      sortDir === 'none'
        ? 'ascending'
        : sortDir === 'ascending'
          ? 'descending'
          : 'none';
    setSortDir(nextDir);
    setStatusMessage(
      nextDir === 'none'
        ? 'Reset sort order'
        : `Sorted by % Change, ${nextDir}, ${rows.length} rows`,
    );
  };

  return (
    <div
      tabIndex={0}
      role="region"
      aria-labelledby="rrg-table-caption"
      className={`table-wrapper${showStockCharts ? ' rrg-stock-table-wrap' : ''}`}
    >
      <div role="status" className="sr-only">
        {statusMessage}
      </div>

      {showStockCharts && savedStocks.error && <p className="neg-text" role="alert">{savedStocks.error}</p>}
      <table className={`rrg-table${showStockCharts ? ' rrg-stock-table' : ''}`}>
        <caption id="rrg-table-caption" className="sr-only">
          RRG-style relative strength metrics
        </caption>
        {showStockCharts && <colgroup>{[4, 18, 8, 8, 14, 9, 9, 30].map((width, i) => <col key={i} style={{ width: `${width}%` }} />)}</colgroup>}
        <thead>
          <tr>
            <th scope="col" className="col-check">
              <input
                type="checkbox"
                aria-label="Select all indices"
                checked={allChecked}
                ref={(el) => {
                  if (el) el.indeterminate = someChecked;
                }}
                onChange={(e) => onToggleAll(e.target.checked)}
              />
            </th>
            <th scope="col" className="col-name">
              Name
            </th>
            <th scope="col" className="col-num">
              RS-Ratio
            </th>
            <th scope="col" className="col-num">
              <span title="RS-Momentum">{showStockCharts ? 'RS-Mom.' : 'RS-Momentum'}</span>
            </th>
            <th scope="col" className="col-num">
              Transition
            </th>
            <th scope="col" className="col-num">
              Price
            </th>
            <th
              scope="col"
              className="col-num col-sortable"
              {...(sortDir !== 'none' ? { 'aria-sort': sortDir } : {})}
            >
              <button
                type="button"
                className="sort-btn"
                aria-description="Sortable"
                onClick={handleSortClick}
              >
                <span>% Change</span>
                <span className="sort-icon" aria-hidden="true">
                  {sortDir === 'ascending' ? (
                    <ArrowUp size={13} />
                  ) : sortDir === 'descending' ? (
                    <ArrowDown size={13} />
                  ) : (
                    <ArrowUpDown size={13} />
                  )}
                </span>
              </button>
            </th>
            {showStockCharts && <th scope="col" className="rrg-mini-heading">1Y trend · <span title="Latest cached DVM scores; independent of the RRG replay date">D/V/M</span> <span className="stage-chart-key"><span>Price</span><span>200 SMA</span></span></th>}
          </tr>
        </thead>
        <tbody>
          {rows.map(({ instrument, rsRatio, rsMomentum, price, changePct, quadrant, prevQuadrant, transitionDate, rsDir, momDir }) => {
            const isChecked = checkedIds.has(instrument.id);
            const chart = miniCharts.charts[instrument.id];
            return (
              <tr key={instrument.id} className={QUADRANT_ROW_CLASS[quadrant]}>
                <td className="col-check">
                  <input
                    type="checkbox"
                    aria-label={`Toggle ${instrument.name}`}
                    checked={isChecked}
                    onChange={() => onToggleOne(instrument.id)}
                  />
                </td>
                <th scope="row" className="col-name">
                  <div className="name-cell">
                    {universe === 'india' && instrument.assetType === 'Stock' && <SaveStockButton symbol={instrument.yfTicker} />}
                    {instrument.flag ? (
                      <span className="emoji-flag" aria-hidden="true">
                        {instrument.flag}
                      </span>
                    ) : (
                      <IndiaFlag size={18} />
                    )}
                    <span>{instrument.name}</span>
                    {instrument.returnBasis && (
                      <span
                        className="basis-badge"
                        title={
                          instrument.returnBasis === 'TR'
                            ? 'Total Return (dividend/split adjusted)'
                            : instrument.returnBasis === 'ADJ'
                              ? 'Derived basket of provider-adjusted stock prices; not a certified total-return index'
                            : instrument.returnBasis === 'PR'
                              ? 'Price Return (excludes dividends)'
                              : 'Adjusted ETF close'
                        }
                      >
                        {instrument.returnBasis}
                      </span>
                    )}
                    {(instrument.dataStatus === 'stale'||instrument.coverageNote) && instrument.observationAsOf && <span className="basis-badge warn" title={instrument.coverageNote || 'Latest session coverage incomplete; retained observed history'}>Observed {instrument.observationAsOf}</span>}
                    {instrument.dataStatus === 'short_window' && (
                      <span
                        className="basis-badge warn"
                        title="History shorter than 39 periods; proportional smoothing window used"
                      >
                        &lt;39p
                      </span>
                    )}
                  </div>
                </th>
                <td className="col-num" data-label="RS-Ratio">
                  {rsRatio.toFixed(2)} <span className="dir-arrow">{rsDir}</span>
                </td>
                <td className="col-num" data-label="RS-Momentum">
                  {rsMomentum.toFixed(2)} <span className="dir-arrow">{momDir}</span>
                </td>
                <td className="col-num transition-cell" data-label="Transition" title={`Prev: ${prevQuadrant} · Conviction r=${Math.hypot(rsRatio - 100, rsMomentum - 100).toFixed(1)}`}>
                  {prevQuadrant === 'Lagging' && quadrant === 'Improving' && (
                    <span className="quadrant-badge badge-improving" style={{ marginRight: 5, fontSize: 10, padding: '1px 5px' }}>
                      Curl-Up
                    </span>
                  )}
                  {transitionDate === '—' ? (
                    <span className="muted-dash">{quadrant}</span>
                  ) : (
                    <span>{prevQuadrant.slice(0, 4)}→{quadrant.slice(0, 4)} <span className={showStockCharts ? 'rrg-transition-date' : ''}>({transitionDate})</span></span>
                  )}
                  {!showStockCharts && <span className="muted-dash" style={{ marginLeft: 5, fontSize: 11 }}>
                    r={Math.hypot(rsRatio - 100, rsMomentum - 100).toFixed(1)}
                  </span>}
                </td>
                <td className="col-num" data-label="Price">
                  {formatPrice(price, universe, currencyMode, instrument.currency)}
                </td>
                <td className="col-num" data-label="% Change">{changePct.toFixed(2)} %</td>
                {showStockCharts && <td className="rrg-mini-cell" data-label="1Y price / 200-day SMA">
                  {instrument.assetType === 'Stock' ? <>
                    <div className="stage-chart-with-dvm"><div className="stage-chart-cell">
                      <a className="stage-chart-link" href={stockLinks(instrument.yfTicker).tradingView} target="_blank" rel="noopener noreferrer" title={`Open ${instrument.name} chart on TradingView`} aria-label={`Open ${instrument.name} chart on TradingView`}>
                        {miniCharts.loading ? <span className="rrg-mini-status">Loading chart…</span> : <StockMiniTrend trend={chart?.trend1y} symbol={instrument.shortCode} volumeSignal={chart?.volumeSignal} />}
                      </a>
                      <a className="stage-screener-link" href={stockLinks(instrument.yfTicker).screener} target="_blank" rel="noopener noreferrer" title={`View ${instrument.name} on Screener.in`} aria-label={`View ${instrument.name} on Screener`}><ExternalLink size={13} aria-hidden="true" /></a>
                    </div><DvmScores symbol={instrument.yfTicker.replace(/\.(NS|BO)$/i, '').toUpperCase()} row={dvm.stocks[instrument.yfTicker.replace(/\.(NS|BO)$/i, '').toUpperCase()]} loading={dvm.loading} serviceError={dvm.error} /></div>
                    {chart?.asOfDate && chart.asOfDate < chart.requestedAsOf && <span className="rrg-mini-asof">As of {chart.asOfDate}</span>}
                  </> : <span className="muted-dash">—</span>}
                </td>}
              </tr>
            );
          })}

          {/* Unavailable / not yet launched at selected historical date */}
          {instruments
            .filter((inst) => {
              const s = inst.series[timeframe];
              return s.length > 0 && !resolveSeriesWindow(s, windowEndIndex, tailLength, refEndDate).endPoint;
            })
            .map((inst) => (
              <tr key={`${inst.id}-unavail`} className="row-benchmark">
                <td className="col-check">
                  <input
                    type="checkbox"
                    aria-label={`Toggle ${inst.name}`}
                    checked={checkedIds.has(inst.id)}
                    onChange={() => onToggleOne(inst.id)}
                  />
                </td>
                <th scope="row" className="col-name">
                  <div className="name-cell">
                    {universe === 'india' && inst.assetType === 'Stock' && <SaveStockButton symbol={inst.yfTicker} />}
                    {inst.flag ? (
                      <span className="emoji-flag" aria-hidden="true">{inst.flag}</span>
                    ) : (
                      <IndiaFlag size={18} />
                    )}
                    <span>{inst.name}</span>
                  </div>
                </th>
                <td className="col-num muted-dash">—</td>
                <td className="col-num muted-dash">—</td>
                <td className="col-num transition-cell">
                  Starts {inst.series[timeframe][0]?.date}
                </td>
                <td className="col-num muted-dash">—</td>
                <td className="col-num muted-dash">—</td>
                {showStockCharts && <td className="rrg-mini-cell muted-dash">Chart unavailable at this date</td>}
              </tr>
            ))}

          {/* Benchmark summary row */}
          <tr className="row-benchmark">
            <td className="col-check" />
            <th scope="row" className="col-name">
              <div className="name-cell">
                {benchmark.flag ? (
                  <span className="emoji-flag" aria-hidden="true">
                    {benchmark.flag}
                  </span>
                ) : (
                  <IndiaFlag size={18} />
                )}
                <span>{benchmark.name}</span>
                {benchmark.returnBasis && (
                  <span className="basis-badge">{benchmark.returnBasis}</span>
                )}
              </div>
            </th>
            <td className="col-num" />
            <td className="col-num" />
            <td className="col-num" />
            <td className="col-num">
              {formatPrice(
                benchmarkDisplay.price,
                universe,
                currencyMode,
                benchmark.currency,
              )}
            </td>
            <td className="col-num">{benchmarkDisplay.changePct.toFixed(2)} %</td>
            {showStockCharts && <td className="rrg-mini-cell" />}
          </tr>
        </tbody>
      </table>
    </div>
  );
};
