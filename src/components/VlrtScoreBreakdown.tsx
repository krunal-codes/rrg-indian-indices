import type { VlrtFactor, VlrtStockRow } from '../types/strategy';

export const VLRT_FACTORS: { key: VlrtFactor; label: string; first: string; second: string }[] = [
  { key: 'V', label: 'Value', first: 'Cheaper than peers (60%)', second: 'Cheaper than its own history (40%)' },
  { key: 'L', label: 'Liquidity', first: 'Recent volume rank (50%)', second: 'Recent trading value rank (50%)' },
  { key: 'R', label: 'Risk appetite', first: 'Market risk score (50%)', second: 'RRG group score (50%)' },
  { key: 'T', label: 'Timing', first: '12-week performance vs index rank (60%)', second: 'Change in relative momentum rank (40%)' },
];

export function VlrtScoreBreakdown({ row }: { row: VlrtStockRow }) {
  const scores = { V: row.vScore, L: row.lScore, R: row.rScore, T: row.tScore };
  const parts = row.scoreBreakdown;
  const points = parts && VLRT_FACTORS.map(({ key }) => parts[key].points);
  return (
    <div className="vlrt-score-breakdown">
      <p><strong>VLRT score {row.score ?? 'unavailable'}</strong>
        {row.score !== null && points?.every((value) => value !== null) && (
          <small>{points.map((value) => value?.toFixed(2)).join(' + ')} points. Totals use unrounded values.</small>
        )}
        {row.score === null && <small>All four parts are needed to calculate a total.</small>}
      </p>
      <small>
        {row.valMultiple !== null && `${row.valMetric} ${row.valMultiple}× · `}
        {row.ownValObs.toLocaleString('en-IN')} months of valuation data
        {row.rvol !== null && ` · Recent volume ${row.rvol}× its earlier average`}
        {row.valTrend !== null && ` · Recent trading value ${row.valTrend}× its earlier average`}
      </small>
      <dl>
        {VLRT_FACTORS.map(({ key, label, first, second }) => {
          const part = parts?.[key];
          return (
            <div key={key}>
              <dt>{label} <strong>{scores[key] ?? '—'}</strong>
                {part && <span> · {part.weightPct}% weight</span>}
              </dt>
              {part && (
                <dd>
                  {part.minimum !== null && (
                    <div>Minimum score {part.minimum} · {part.passes === null ? 'Missing' : part.passes ? 'Pass' : 'Below minimum'}</div>
                  )}
                  <div>{part.points === null ? 'Weighted points unavailable' : `${part.points.toFixed(2)} points toward the total`}</div>
                  <small>{first}: {part.inputs[0] ?? '—'} · {second}: {part.inputs[1] ?? '—'}</small>
                </dd>
              )}
            </div>
          );
        })}
      </dl>
    </div>
  );
}
