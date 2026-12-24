import test from 'node:test';
import assert from 'node:assert/strict';
import { buildBandhanCsv, buildVlrtCsv, sanitizeCsvCell } from '../src/utils/strategyHelpers.ts';

test('sanitizeCsvCell neutralizes spreadsheet formula injection', () => {
  assert.equal(sanitizeCsvCell('=CMD()'), `"'=CMD()"`);
  assert.equal(sanitizeCsvCell('+SUM(A1)'), `"'+SUM(A1)"`);
  assert.equal(sanitizeCsvCell('-100'), `"'-100"`);
  assert.equal(sanitizeCsvCell('@test'), `"'@test"`);
  assert.equal(sanitizeCsvCell('Normal Corp'), 'Normal Corp');
});

test('buildVlrtCsv and buildBandhanCsv format rows safely', () => {
  const vCsv = buildVlrtCsv([
    {
      symbol: 'TEST',
      name: '=EVIL',
      sector: 'IT',
      industry: 'Software',
      subIndustry: 'IT Services',
      sectorType: 'non_financial',
      marketCapCr: 1500,
      price: 250,
      sma200: 230,
      distSma200Pct: 8.7,
      stageLabel: 'Early Stage 2',
      earlyStage2: true,
      preStage2: false,
      belowSma200: false,
      status: 'ENTRY_SIGNAL',
      score: 82.5,
      vScore: 70,
      lScore: 80,
      rScore: 85,
      tScore: 90,
      valMetric: 'P/E',
      valMultiple: 18,
      valPeerScope: 'Sector: IT',
      valPeerCount: 12,
      ownValObs: 24,
      rvol: 1.5,
      valTrend: 1.4,
      medTradedValCr: 12,
      rs12: 15,
      rs6: 10,
      acceleration: 5,
      rrgGrouping: 'Sector',
      rrgGroupName: 'IT',
      monthlyQuadrant: 'Improving',
      weeklyQuadrant: 'Improving',
      priority: 'P1',
      whyNow: 'Early Stage 2',
      lastSignalDate: '2026-12-17',
      latestQuarterPeriod: 'Sep 2026',
      latestQuarterPubDate: '2026-11-14',
      latestFyPeriod: 'Mar 2026',
      qSalesYoyPct: 18,
      qPatYoyPct: 24,
      qTurnaroundFlag: false,
      interestCoverage: 12,
      missingFields: [],
      failedChecks: [],
      ruleVersion: 'vlrt_v1.0',
    },
  ]);
  assert.ok(vCsv.includes('"' + "'=EVIL" + '"'));
  assert.ok(vCsv.includes('ENTRY_SIGNAL'));
  assert.ok(vCsv.includes('Valuation Peer Group,Valuation Peer Count'));
  assert.ok(vCsv.includes('P/E,18,Sector: IT,12'));

  const bCsv = buildBandhanCsv([
    {
      symbol: 'BTEST',
      name: 'Bandhan Co',
      sector: 'Auto',
      industry: 'Auto',
      subIndustry: 'Auto',
      sectorType: 'non_financial',
      marketCapCr: 3000,
      price: 500,
      sma200: 460,
      distSma200Pct: 8.7,
      stageLabel: 'Early Stage 2',
      earlyStage2: true,
      preStage2: false,
      belowSma200: false,
      status: 'WATCH',
      routes: ['GARP Compounder'],
      qualityScore: 36,
      qualityTier: 'L2',
      score: 75,
      qualityBreakdown: {
        returnsOnCapital: 8,
        growth: 8,
        earningsReliability: 8,
        execution: 6,
        governance: 6,
        reviewDate: '2026-12-17',
      },
      scenarios4y: {
        valid: true,
        base: { growthPct: 20, exitMultiple: 20, priceMultiple4y: 2.07, expectedCagrPct: 20 },
        bear: { growthPct: 10, exitMultiple: 16, priceMultiple4y: 1.17, expectedCagrPct: 4 },
        bull: { growthPct: 25, exitMultiple: 22, priceMultiple4y: 2.68, expectedCagrPct: 28 },
      },
      medTradedValCr: 15,
      roceLatestPct: 22,
      roeLatestPct: 19,
      debtEquity: 0.2,
      cfoPat3yRatio: 1.05,
      salesCagr3yPct: 18,
      epsCagr3yPct: 22,
      turnaroundQueue: false,
      specialistQueue: false,
      lastSignalDate: '2026-12-17',
      latestQuarterPeriod: 'Sep 2026',
      latestFyPeriod: 'Mar 2026',
      missingFields: [],
      failedChecks: [],
      ruleVersion: 'bandhan_v1.0',
    },
  ]);
  assert.ok(bCsv.includes('GARP Compounder'));
  assert.ok(bCsv.includes('2.07'));
});
