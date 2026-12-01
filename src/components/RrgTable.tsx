import React, { useMemo, useState } from 'react';
import { ArrowDown, ArrowUp, ArrowUpDown } from 'lucide-react';
import type {
  BenchmarkInfo,
  Quadrant,
  RrgInstrument,
  RrgUniverse,
  Timeframe,
} from '../types/rrg';
import { getQuadrant } from '../types/rrg';
import { IndiaFlag } from './IndiaFlag';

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

function formatPrice(val: number, universe: RrgUniverse, ticker?: string): string {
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
  return ticker === 'ACWI' || ticker === 'GLD' ? `$ ${formatted}` : formatted;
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
}) => {
  const [sortDir, setSortDir] = useState<SortDir>('none');
  const [statusMessage, setStatusMessage] = useState('');

  const rows = useMemo(() => {
    const mapped = instruments.map((inst) => {
      const series = inst.series[timeframe];
      const endIdx = Math.min(windowEndIndex, series.length - 1);
      const startIdx = Math.max(0, endIdx - tailLength);
      const pt = series[endIdx];
      const startPt = series[startIdx];
      const changePct =
        tailLength > 0 && startPt && startPt.price > 0
          ? ((pt.price / startPt.price) - 1) * 100
          : inst.changePct;
      const quadrant = getQuadrant(pt.rsRatio, pt.rsMomentum);
      return {
        instrument: inst,
        rsRatio: pt.rsRatio,
        rsMomentum: pt.rsMomentum,
        price: pt.price,
        changePct,
        quadrant,
      };
    });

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
  }, [instruments, timeframe, windowEndIndex, tailLength, sortDir]);

  const benchmarkDisplay = useMemo(() => {
    const bSeries = benchmark.series?.[timeframe];
    if (!bSeries || bSeries.length === 0) {
      return { price: benchmark.price, changePct: benchmark.changePct };
    }
    const refSeries = instruments[0]?.series[timeframe];
    const refEndDate =
      refSeries && refSeries.length > 0
        ? refSeries[Math.min(windowEndIndex, refSeries.length - 1)]?.date
        : undefined;
    const matchedIdx = refEndDate
      ? bSeries.findIndex((pt) => pt.date === refEndDate)
      : -1;
    const endIdx =
      matchedIdx >= 0 ? matchedIdx : bSeries.length - 1;
    const startIdx = Math.max(0, endIdx - tailLength);
    const endPt = bSeries[endIdx];
    const startPt = bSeries[startIdx];
    const changePct =
      tailLength > 0 && startPt && startPt.price > 0
        ? ((endPt.price / startPt.price) - 1) * 100
        : benchmark.changePct;
    return { price: endPt.price, changePct };
  }, [benchmark, instruments, timeframe, windowEndIndex, tailLength]);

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
      className="table-wrapper"
    >
      <div role="status" className="sr-only">
        {statusMessage}
      </div>

      <table className="rrg-table">
        <caption id="rrg-table-caption" className="sr-only">
          Relative Rotation Graph sector metrics
        </caption>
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
              JdK RS-Ratio
            </th>
            <th scope="col" className="col-num">
              JdK RS-Momentum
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
          </tr>
        </thead>
        <tbody>
          {rows.map(({ instrument, rsRatio, rsMomentum, price, changePct, quadrant }) => {
            const isChecked = checkedIds.has(instrument.id);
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
                    {instrument.flag ? (
                      <span className="emoji-flag" aria-hidden="true">
                        {instrument.flag}
                      </span>
                    ) : (
                      <IndiaFlag size={18} />
                    )}
                    <span>{instrument.name}</span>
                  </div>
                </th>
                <td className="col-num">{rsRatio.toFixed(2)}</td>
                <td className="col-num">{rsMomentum.toFixed(2)}</td>
                <td className="col-num">
                  {formatPrice(price, universe, instrument.yfTicker)}
                </td>
                <td className="col-num">{changePct.toFixed(2)} %</td>
              </tr>
            );
          })}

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
              </div>
            </th>
            <td className="col-num" />
            <td className="col-num" />
            <td className="col-num">
              {formatPrice(benchmarkDisplay.price, universe, benchmark.yfTicker)}
            </td>
            <td className="col-num">{benchmarkDisplay.changePct.toFixed(2)} %</td>
          </tr>
        </tbody>
      </table>
    </div>
  );
};
