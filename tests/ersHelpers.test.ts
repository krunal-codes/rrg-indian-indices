import test from 'node:test';
import assert from 'node:assert/strict';
import { DEFAULT_ERS_FILTERS, buildErsCsv, filterErsStocks, sortErsStocks } from '../src/utils/ersHelpers.ts';
import type { ErsStockRow } from '../src/types/ers.ts';

const SAMPLE_ROWS: ErsStockRow[] = [
  {
    rank: 1,
    symbol: 'LEADER1',
    name: 'Leader One Ltd',
    marketCapCr: 2500,
    liquidityCr: 12,
    sector: 'Industrials',
    industry: 'Capital Goods',
    subIndustry: 'Heavy Electricals',
    classificationAvailable: true,
    price: 450,
    dist200DmaPct: 18,
    above200Dma: true,
    stockRet12w: 32,
    benchRet12w: 5,
    rawRs12w: 25.71,
    rsP1: 3,
    rsP2: 7,
    rsP3: 14,
    prevAccel: 4,
    latestAccel: 7,
    weightedAccel: 6.1,
    rsScore: 95,
    accelScore: 92,
    ersScore: 93.5,
    ersChange1w: 4.5,
    ersChange4w: 18.0,
    ersChange12w: 35.0,
    consecutiveImprovementWeeks: 4,
    opportunityCategory: 'Emerging Leader',
    prevOpportunityCategory: 'Early Recovery',
    isNewEmergingLeader: true,
    stage: 'Early Stage 2',
    trail: [],
  },
  {
    rank: 2,
    symbol: 'UNCLS1',
    name: '=FORMULA_INJECTION',
    marketCapCr: 900,
    liquidityCr: 2,
    sector: 'Unclassified',
    industry: 'Unclassified',
    subIndustry: 'Unclassified',
    classificationAvailable: false,
    price: 120,
    dist200DmaPct: -4,
    above200Dma: false,
    stockRet12w: -2,
    benchRet12w: 5,
    rawRs12w: -6.67,
    rsP1: -8,
    rsP2: -3,
    rsP3: 5,
    prevAccel: 5,
    latestAccel: 8,
    weightedAccel: 7.1,
    rsScore: 40,
    accelScore: 94,
    ersScore: 67.0,
    ersChange1w: 8.0,
    ersChange4w: 24.0,
    ersChange12w: 20.0,
    consecutiveImprovementWeeks: 3,
    opportunityCategory: 'Early Recovery',
    prevOpportunityCategory: 'Underperformer',
    isNewEmergingLeader: false,
    stage: 'Pre-Stage 2',
    trail: [],
  },
];

test('quick screeners filter emerging leaders, early recovery, unclassified, and new leaders', () => {
  assert.equal(filterErsStocks(SAMPLE_ROWS, { ...DEFAULT_ERS_FILTERS, screener: 'emerging-leaders' }).length, 1);
  assert.equal(filterErsStocks(SAMPLE_ROWS, { ...DEFAULT_ERS_FILTERS, screener: 'early-recovery' })[0].symbol, 'UNCLS1');
  assert.equal(filterErsStocks(SAMPLE_ROWS, { ...DEFAULT_ERS_FILTERS, screener: 'unclassified' })[0].symbol, 'UNCLS1');
  assert.equal(filterErsStocks(SAMPLE_ROWS, { ...DEFAULT_ERS_FILTERS, screener: 'pre-stage2' })[0].symbol, 'UNCLS1');
  assert.equal(filterErsStocks(SAMPLE_ROWS, { ...DEFAULT_ERS_FILTERS, screener: 'early-stage2' })[0].symbol, 'LEADER1');
  assert.equal(filterErsStocks(SAMPLE_ROWS, { ...DEFAULT_ERS_FILTERS, screener: 'new-emerging' })[0].symbol, 'LEADER1');
  assert.equal(filterErsStocks(SAMPLE_ROWS, { ...DEFAULT_ERS_FILTERS, screener: 'fastest-improving' })[0].symbol, 'UNCLS1');
});

test('sortErsStocks orders numerically and handles null values', () => {
  const sorted = sortErsStocks(SAMPLE_ROWS, 'ersScore', false);
  assert.equal(sorted[0].symbol, 'LEADER1');
  const sortedAsc = sortErsStocks(SAMPLE_ROWS, 'ersScore', true);
  assert.equal(sortedAsc[0].symbol, 'UNCLS1');
});

test('buildErsCsv exports all columns and neutralizes formula injection', () => {
  const csv = buildErsCsv(SAMPLE_ROWS);
  assert.ok(csv.includes('Rank,Symbol,Company Name'));
  assert.ok(csv.includes("'=FORMULA_INJECTION"));
});
