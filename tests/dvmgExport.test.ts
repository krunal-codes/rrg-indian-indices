import assert from 'node:assert/strict';
import test from 'node:test';
import { dvmgCsv } from '../src/utils/dvmgExport.ts';

test('DVMG export preserves independent unavailable scores and coverage without an overall score', () => {
  const score = { value: null, coverage: 0.4, status: 'partial' };
  const csv = dvmgCsv([{symbol: 'ABC', name: 'A, "quoted" company', model: 'non_financial', market_cap_cr: 1000, annual_revenue_cr: 200, queue: 'insufficient_data', patterns: [], scores: { D: score, V: score, M: score, G: score }}], '2026-12-12');
  assert.ok(csv.includes('A, ""quoted"" company'));
  assert.ok(csv.includes('"","0.4","partial"'));
  assert.ok(!csv.toLowerCase().includes('overall'));
  assert.equal(csv.split('\r\n').length, 2);
});

test('DVMG export neutralizes spreadsheet formula injection in company text', () => {
  const score = { value: 50, coverage: 1, status: 'available' };
  const csv = dvmgCsv([{symbol: '=CMD()', name: '@danger', model: 'non_financial', market_cap_cr: 1000, annual_revenue_cr: 200, queue: 'primary', patterns: [], scores: { D: score, V: score, M: score, G: score }}], '2026-12-12');
  assert.ok(csv.includes("'=CMD()"));
  assert.ok(csv.includes("'@danger"));
});
