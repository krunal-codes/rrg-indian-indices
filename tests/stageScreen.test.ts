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

test('recent transition screen requires observed Stage 1 origin and at most five current trading sessions',()=>{
  const row={stage:'Stage 2',daysInStage2:5,stage2EntrySessionsAgo:4,stage2EntryDate:'2026-12-07',stage2EntryAsOf:'2026-12-11',stage2EntryKnown:true,stage2EntryFrom:'Stage 1'} as Stage2StockRow;
  assert.equal(matchesStockScreen(row,'Recent Stage 1 → 2','2026-12-11'),true);
  for(const change of [{stage2EntrySessionsAgo:5},{stage2EntrySessionsAgo:null},{stage2EntryFrom:'Stage 3'},{stage2EntryFrom:'Stage 4'},{stage2EntryKnown:false},{daysInStage2:6},{daysInStage2:0},{stage:'Stage 3'},{stage2EntryAsOf:'2026-12-10'},{stage2EntryDate:null}]){
    assert.equal(matchesStockScreen({...row,...change} as Stage2StockRow,'Recent Stage 1 → 2','2026-12-11'),false);
  }
  assert.equal(stockScreenDays(row,'Recent Stage 1 → 2'),5);
});

test('Above 200-day SMA excludes Pre-Stage 2, Early Stage 2, and Established Stage 2', () => {
  const row = { stage: 'Stage 2', above200Sma: true, daysAbove200Sma: 45, daysInStage2: 20 } as Stage2StockRow;
  for (const tdStage of ['Pre-Stage 2', 'Early Stage 2', 'Established Stage 2']) {
    assert.equal(matchesStockScreen(row, 'Above 200-day SMA', '2026-12-21', tdStage), false);
  }
  assert.equal(matchesStockScreen(row, 'Above 200-day SMA', '2026-12-21', 'No setup'), true);
});
