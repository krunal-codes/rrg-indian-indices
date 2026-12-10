import test from 'node:test';
import assert from 'node:assert/strict';
import { scoreFromLabel, validateStockUrl, createDvmReader } from '../scripts/trendlyne_dvm.mjs';

const stock = { symbol: 'INFY', sourceUrl: 'https://trendlyne.com/equity/630/INFY/infosys-ltd/' };
const label = (text, parentElement = null) => ({ innerText: text, parentElement });

test('visible score parsing accepts zero/100 and refuses missing, out-of-range and neighboring scores', () => {
  for (const score of [0, 42.5, 100]) {
    assert.equal(scoreFromLabel(label('Valuation Score', label(`Valuation Score\nMid Valuation\n${score} /\n100`))), score);
  }
  assert.equal(scoreFromLabel(label('Durability Score\n- / 100', label('Durability Score - / 100 Valuation Score 45 / 100'))), null);
  assert.equal(scoreFromLabel(label('Durability Score\n101 / 100')), null);
  assert.equal(scoreFromLabel(label('Durability Score\nNot eligible')), null);
});

test('stock URL validation rejects wrong symbol, third-party URLs and non-overview pages', () => {
  assert.equal(validateStockUrl(stock.symbol, stock.sourceUrl), stock.sourceUrl);
  for (const url of [stock.sourceUrl.replace('INFY', 'DLF'), stock.sourceUrl.replace('trendlyne.com', 'example.com'),
    stock.sourceUrl + '?token=secret', 'https://trendlyne.com/equity/dvm-help-modal/']) {
    assert.throws(() => validateStockUrl(stock.symbol, url));
  }
});

// Test-only browser adapter and clock; never used for production data.
function harness({ codes = [], values = [70, 42.5, 55.9], body = '', redirect = false } = {}) {
  let now = 0, index = 0, currentUrl;
  const starts = [];
  const page = {
    goto: async url => { starts.push(now); currentUrl = redirect ? 'https://trendlyne.com/login/' : url; return { status: () => codes[index++] ?? 200 }; },
    url: () => currentUrl,
    locator: () => ({ innerText: async () => body }),
    getByRole: (_role, { name }) => ({ evaluate: async () => values[['durability', 'valuation', 'momentum'].findIndex(m => name.test(`${m} score`))] }),
  };
  return { starts, read: createDvmReader({ page, monotonicNow: () => now, sleep: async ms => { now += ms; }, timeoutMs: 1000 }) };
}

test('queue spaces navigations by three seconds across batches and preserves retrieval provenance', async () => {
  const { starts, read } = harness();
  const rows = await read([stock, stock]);
  await read([stock]);
  assert.deepEqual(starts, [0, 3000, 6000]);
  assert.equal(rows[0].status, 'available');
  assert.equal(rows[0].scoreAsOf, null);
  assert.ok(rows[0].fetchedAt);
});

test('403/429 and visible challenges stop the batch without trying the next stock', async () => {
  for (const args of [{ codes: [429] }, { codes: [403] }, { body: 'Please verify you are human' }]) {
    const { starts, read } = harness(args);
    const rows = await read([stock, stock]);
    assert.equal(starts.length, 1);
    assert.equal(rows[0].status, 'blocked');
    assert.equal(rows[0].durability, null);
  }
});

test('partial scores stay explicitly partial; unexpected redirects stop subsequent requests', async () => {
  const rows = await harness({ values: [70, null, 55.9] }).read([stock]);
  assert.equal(rows[0].status, 'partial');
  assert.equal(rows[0].valuation, null);
  const redirected = await harness({ redirect: true }).read([stock, stock]);
  assert.equal(redirected.length, 1);
  assert.equal(redirected[0].status, 'unavailable');
});
