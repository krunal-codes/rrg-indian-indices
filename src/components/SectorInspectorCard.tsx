import { formatDisplayDate } from '../data/displayDate';
import React from 'react';
import {nseGroupDrillId} from '../data/nseClassification';
import { X } from 'lucide-react';
import { getTerminalIntelligence } from '../data/terminalData';
import type { RrgInstrument, Timeframe } from '../types/rrg';
import { getQuadrant, resolveSeriesWindow } from '../types/rrg';

interface SectorInspectorCardProps {
  instrument: RrgInstrument;
  timeframe: Timeframe;
  windowEndIndex: number;
  refEndDate?: string;
  onClose: () => void;
  onDrillStocks?: (sectorOrSubId: string) => void;
}

export const SectorInspectorCard: React.FC<SectorInspectorCardProps> = ({
  instrument,
  timeframe,
  windowEndIndex,
  refEndDate,
  onClose,
  onDrillStocks,
}) => {
  const { endPoint, startPoint } = resolveSeriesWindow(
    instrument.series[timeframe],
    windowEndIndex,
    1,
    refEndDate,
  );
  if (!endPoint) return null;

  const q = getQuadrant(endPoint.rsRatio, endPoint.rsMomentum);
  const prevQ = startPoint ? getQuadrant(startPoint.rsRatio, startPoint.rsMomentum) : q;
  const rotRow = getTerminalIntelligence().rotationIntelligence?.sectors.find(
    (s) => s.id === instrument.id,
  );

  const isSub = instrument.id.startsWith('SUB_');
  const drillId = nseGroupDrillId(instrument.id) ?? (isSub
    ? `sub:${instrument.name}`
    : rotRow?.constituentCount && rotRow.constituentCount > 0
      ? instrument.id
      : null);

  const breadthVal = timeframe === 'monthly'
    ? (rotRow?.pctAbove200DmaMonthly ?? rotRow?.pctAbove200Dma)
    : rotRow?.pctAbove200Dma;

  return (
    <div className="sector-inspector-card" aria-label="Selected sector intelligence">
      <div className="inspector-head">
        <div>
          <h3 className="inspector-title">{instrument.name}</h3>
          <div className="inspector-sub">
            {q} {prevQ !== q ? `(${prevQ} → ${q})` : ''} · {formatDisplayDate(endPoint.date)}
          </div>
        </div>
        <button type="button" className="pill-remove" aria-label="Close inspector" onClick={onClose}>
          <X size={14} />
        </button>
      </div>

      <div className="inspector-grid">
        <div className="inspector-stat">
          <div className="inspector-k">RS-Ratio</div>
          <div className="inspector-v">{endPoint.rsRatio.toFixed(2)}</div>
        </div>
        <div className="inspector-stat">
          <div className="inspector-k">RS-Momentum</div>
          <div className="inspector-v">{endPoint.rsMomentum.toFixed(2)}</div>
        </div>
        {rotRow && (
          <>
            <div className="inspector-stat">
              <div className="inspector-k">&gt;200D Breadth</div>
              <div className="inspector-v">
                {breadthVal !== null && breadthVal !== undefined
                  ? `${Math.round(breadthVal)}% (${rotRow.constituentCount ?? '—'})`
                  : 'Single-Asset ETF'}
              </div>
            </div>
            <div className="inspector-stat">
              <div className="inspector-k">NSDL FPI (1F)</div>
              <div className="inspector-v">
                {rotRow.nsdlLatest1FCr !== null && rotRow.nsdlLatest1FCr !== undefined
                  ? `${rotRow.nsdlLatest1FCr >= 0 ? '+' : '-'}₹${Math.abs(Math.round(rotRow.nsdlLatest1FCr)).toLocaleString('en-IN')} Cr`
                  : '—'}
              </div>
            </div>
          </>
        )}
      </div>

      {rotRow?.nsdlSector && (
        <div className="attrib-banner">
          <strong>NSDL Attribution:</strong> Verified FPI flow reflects broad <em>{rotRow.nsdlSector}</em> category ({rotRow.nsdlLatestPeriod ?? 'latest fortnight'}), not sub-sector-specific attribution.
        </div>
      )}

      {drillId && onDrillStocks && (
        <div className="inspector-actions">
          <button
            type="button"
            className="inspector-drill-btn"
            onClick={() => onDrillStocks(drillId)}
          >
            Drill into {instrument.name.replace(/^Nifty\s+/i, '')} Stocks →
          </button>
        </div>
      )}
    </div>
  );
};
