import test from 'node:test';
import assert from 'node:assert/strict';
import { matchesStockScreen, stockScreenDays, matchesVolumeFilter } from '../src/data/stageScreen.ts';
import type { Stage2StockRow } from '../src/types/terminal.ts';

test('SMA mode includes an early Stage 1 recovery and uses crossing days, not Stage 2 days', () => {
  const row = { stage: 'Stage 1', above200Sma: true, daysAbove200Sma: 12, daysInStage2: 0 } as Stage2StockRow;
  assert.equal(matchesStockScreen(row, 'Above 200-day SMA'), true);
  assert.equal(matchesStockScreen(row, 'Stage 2'), false);
  assert.equal(stockScreenDays(row, 'Above 200-day SMA'), 12);
  assert.equal(stockScreenDays(row, 'Stage 1'), 0);
});

test('missing SMA history and below-SMA stocks are excluded without inferring from stage', () => {
  for (const above200Sma of [undefined, null, false]) {
    assert.equal(matchesStockScreen({ stage: 'Stage 2', above200Sma } as Stage2StockRow, 'Above 200-day SMA'), false);
  }
  assert.equal(stockScreenDays({} as Stage2StockRow, 'Above 200-day SMA'), null);
});


test('volume filter requires an observed spike within the last five sessions and All preserves missing data', () => {
  const row = { volumeSignal: { recentSpike: { sessionsAgo: 4, ratio: 2 } } } as Stage2StockRow;
  assert.equal(matchesVolumeFilter(row, 'recent'), true);
  assert.equal(matchesVolumeFilter({ volumeSignal: { recentSpike: { sessionsAgo: 5, ratio: 2 } } } as Stage2StockRow, 'recent'), false);
  assert.equal(matchesVolumeFilter({} as Stage2StockRow, 'recent'), false);
  assert.equal(matchesVolumeFilter({} as Stage2StockRow, 'all'), true);
});
