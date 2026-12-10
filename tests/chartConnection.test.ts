import assert from 'node:assert/strict';
import test from 'node:test';
import fs from 'node:fs';
import path from 'node:path';
import { findPointOnOrBefore } from '../src/data/chartConnection.ts';

const root = path.resolve(import.meta.dirname, '..');
const terminal = JSON.parse(fs.readFileSync(path.join(root, 'src/data/terminalIntelligence.json'), 'utf8'));
const regime = JSON.parse(fs.readFileSync(path.join(root, 'src/data/riskRegimeData.json'), 'utf8'));
const dateOf = (point: { date: string }) => point.date;

test('shared weekend cursor selects available daily, weekly and monthly observations without looking ahead', () => {
  const date = '2025-03-02';
  const sources = [
    { points: terminal.nifty500Phase.series, dateOf },
    { points: terminal.marketRisk.breadth.byIndex.NIFTY_500.series, dateOf },
    { points: regime.weekly.timeline, dateOf: (point: { isoDate: string }) => point.isoDate },
    { points: regime.monthly.timeline, dateOf: (point: { isoDate: string }) => point.isoDate },
  ];
  for (const source of sources) {
    const index = findPointOnOrBefore(source.points, date, source.dateOf);
    assert.ok(index >= 0);
    assert.ok(source.dateOf(source.points[index]) <= date);
    if (index + 1 < source.points.length) assert.ok(source.dateOf(source.points[index + 1]) > date);
  }
  const monthlyIndex = findPointOnOrBefore(regime.monthly.timeline, date, (point: { isoDate: string }) => point.isoDate);
  assert.equal(regime.monthly.timeline[monthlyIndex].isoDate, '2025-02-28');
});

test('cursor before a source history is unavailable; after its end uses the final observation', () => {
  const points = terminal.nifty500Phase.series;
  assert.equal(findPointOnOrBefore(points, '2010-04-30', dateOf), -1);
  assert.equal(findPointOnOrBefore([], '2025-03-02', dateOf), -1);
  assert.equal(findPointOnOrBefore(points, '2099-01-01', dateOf), points.length - 1);
});
