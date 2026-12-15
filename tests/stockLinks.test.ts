import test from 'node:test';
import assert from 'node:assert/strict';
import { stockLinks } from '../src/data/stockLinks.ts';

test('Force Motors links select its NSE chart and Screener chart section', () => {
  const links = stockLinks('FORCEMOT');
  assert.equal(new URL(links.tradingView).searchParams.get('symbol'), 'NSE:FORCEMOT');
  assert.equal(links.screener, 'https://www.screener.in/company/FORCEMOT/consolidated/#chart');
});
test('chart links encode special NSE symbols and explicit BSE codes', () => {
  assert.equal(new URL(stockLinks('M&M').tradingView).searchParams.get('symbol'), 'NSE:M_M');
  assert.equal(new URL(stockLinks('BAJAJ-AUTO.NS').tradingView).searchParams.get('symbol'), 'NSE:BAJAJ_AUTO');
  assert.equal(new URL(stockLinks('500033').tradingView).searchParams.get('symbol'), 'BSE:500033');
  assert.equal(stockLinks('M&M').screener, 'https://www.screener.in/company/M%26M/consolidated/#chart');
});
