import assert from 'node:assert/strict';
import test from 'node:test';
import { getQuadrant, resolveSeriesWindow } from '../src/types/rrg.ts';
import { classifyScoreWithThresholds, computeSimulatedRegime } from '../src/data/riskRegimeHelpers.ts';

test('getQuadrant classifies all four quadrants and 100.00 boundaries', () => {
  assert.equal(getQuadrant(100, 100), 'Leading');
  assert.equal(getQuadrant(100, 99.99), 'Weakening');
  assert.equal(getQuadrant(99.99, 99.99), 'Lagging');
  assert.equal(getQuadrant(99.99, 100), 'Improving');
});

test('resolveSeriesWindow aligns mixed-length series by reference end date', () => {
  const shortSeries = [
    { date: '31st Aug 2026', price: 10 },
    { date: '30th Sep 2026', price: 11 },
    { date: '31st Oct 2026', price: 12 },
    { date: '30th Nov 2026', price: 13 },
  ];
  const { slice, endPoint, startPoint } = resolveSeriesWindow(
    shortSeries,
    57,
    2,
    '31st Oct 2026',
  );
  assert.equal(endPoint?.date, '31st Oct 2026');
  assert.equal(endPoint?.price, 12);
  assert.equal(startPoint?.date, '31st Aug 2026');
  assert.equal(slice.length, 3);
});

import fs from 'node:fs';
import path from 'node:path';

test('generated terminal JSON payloads pass structural & quadrant invariants', () => {
  const root = path.resolve(import.meta.dirname, '..');
  const world = JSON.parse(fs.readFileSync(path.join(root, 'src/data/worldIndicesBootstrap.json'), 'utf8'));
  const intel = JSON.parse(fs.readFileSync(path.join(root, 'src/data/terminalIntelligence.json'), 'utf8'));
  const crisis = JSON.parse(fs.readFileSync(path.join(root, 'src/data/crisisReplay.json'), 'utf8'));

  const macroProxies = world.instruments.filter((i: { categories?: string[] }) =>
    i.categories?.includes('Global Macro Proxies'),
  );
  assert.ok(macroProxies.length >= 9);
  assert.equal(intel.marketRisk.valuations.length, 4);
  assert.ok(!('nseStockDisclosures' in intel.institutionalFlows));
  assert.ok(intel.institutionalFlows.nsdlSectorFpi.fortnightsCount >= 20);
  assert.ok(intel.institutionalFlows.nsdlSectorFpi.sectors.length >= 20);
  assert.ok(intel.institutionalFlows.nsdlMonthly2026.length >= 10);
  assert.ok(intel.institutionalFlows.nsdlDailyMtd.length >= 1);
  assert.ok(intel.marketRisk.breadth.nifty500Above200Dma);
  assert.equal(intel.marketRisk.breadth.nifty500Above200Dma.constituentCount, 500);
  assert.equal(intel.marketRisk.breadth.byIndex?.NIFTY_50?.constituentCount, 50);
  assert.equal(intel.marketRisk.breadth.byIndex?.NIFTY_MIDCAP_150?.constituentCount, 150);
  assert.equal(intel.marketRisk.breadth.byIndex?.NIFTY_SMALLCAP_250?.constituentCount, 250);
  assert.ok(intel.marketRisk.breadth.nifty500Above200Dma.series.length >= 2000);
  assert.ok(intel.rotationIntelligence && intel.rotationIntelligence.sectors.length >= 30);
  const fmcg = intel.rotationIntelligence.sectors.find((s: { id: string }) => s.id === 'NIFTY_FMCG');
  assert.ok(fmcg && typeof fmcg.headingDeg === 'number' && fmcg.pctAbove50Dma !== null);
  assert.ok(Array.isArray(fmcg.pctAbove200Dma4w) && fmcg.pctAbove200Dma4w.length === 4);
  assert.ok(['Risk-On', 'Mild Risk-On', 'Neutral / Mixed', 'Risk-Off'].includes(intel.rotationIntelligence.rotationCharacter.label));
  const lastBreadth = intel.marketRisk.breadth.nifty500Above200Dma.series.at(-1);
  assert.ok(lastBreadth && lastBreadth.aboveCount >= 0 && lastBreadth.aboveCount <= lastBreadth.evaluatedCount);
  assert.equal(crisis.crises.length, 5);

  for (const c of crisis.crises) {
    for (const snap of c.rrgSnapshot) {
      assert.equal(getQuadrant(snap.rsRatio, snap.rsMomentum), snap.quadrant);
    }
  }
});

test('resolveSeriesWindow does not jump short series into future before start date (Feb vs Mar 2025)', () => {
  const silverMonthly = [
    { date: '31st Mar 2025', price: 97.6 },
    { date: '30th Apr 2025', price: 91.62 },
    { date: '30th Nov 2026', price: 147.49 },
  ];
  const feb = resolveSeriesWindow(silverMonthly, 36, 12, '28th Feb 2025');
  assert.equal(feb.slice.length, 0);
  assert.equal(feb.endPoint, undefined);

  const mar = resolveSeriesWindow(silverMonthly, 37, 12, '31st Mar 2025');
  assert.equal(mar.slice.length, 1);
  assert.equal(mar.endPoint?.date, '31st Mar 2025');
  assert.equal(mar.endPoint?.price, 97.6);
});

test('risk regime simulation scores all 4 baskets correctly without silver and classifies -8..+8 thresholds', () => {
  const thresholds = { riskOnMin: 5, mildRiskOnMin: 2, neutralMin: -1, mildRiskOffMin: -4 };
  const allRiskOn = computeSimulatedRegime(
    { RISK_APPETITE: 'Leading', CYCLICALS: 'Leading', DEFENSIVES: 'Lagging', GOLD_ETF: 'Lagging' },
    thresholds,
  );
  assert.equal(allRiskOn.totalScore, 8);
  assert.equal(allRiskOn.regime, 'Risk-On');

  const allRiskOff = computeSimulatedRegime(
    { RISK_APPETITE: 'Lagging', CYCLICALS: 'Lagging', DEFENSIVES: 'Leading', GOLD_ETF: 'Leading' },
    thresholds,
  );
  assert.equal(allRiskOff.totalScore, -8);
  assert.equal(allRiskOff.regime, 'Risk-Off');

  assert.equal(classifyScoreWithThresholds(4, thresholds).regime, 'Mild Risk-On');
  assert.equal(classifyScoreWithThresholds(0, thresholds).regime, 'Neutral / Mixed');
  assert.equal(classifyScoreWithThresholds(-3, thresholds).regime, 'Mild Risk-Off');

  const root = path.resolve(import.meta.dirname, '..');
  const rr = JSON.parse(fs.readFileSync(path.join(root, 'src/data/riskRegimeData.json'), 'utf8'));
  assert.equal(rr.monthly.instruments.length, 4);
  assert.ok(!rr.monthly.instruments.some((i: { id: string }) => i.id.includes('SILVER')));
  assert.equal(rr.monthly.summary.confirmedDate, '30th Nov 2026');
  assert.ok(rr.monthly.backtest.fullSample.monthsAnalyzed >= 190);
});
