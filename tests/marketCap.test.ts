import test from 'node:test';
import assert from 'node:assert/strict';
import { matchesMarketCap } from '../src/data/marketCap.ts';

test('market-cap ranges have nonoverlapping inclusive lower bounds', () => {
  assert.equal(matchesMarketCap(4999.99, 'under5000'), true);
  assert.equal(matchesMarketCap(5000, 'under5000'), false);
  assert.equal(matchesMarketCap(5000, '5000to20000'), true);
  assert.equal(matchesMarketCap(20000, '5000to20000'), false);
  assert.equal(matchesMarketCap(20000, '20000to100000'), true);
  assert.equal(matchesMarketCap(100000, '20000to100000'), false);
  assert.equal(matchesMarketCap(100000, 'over100000'), true);
});
test('missing values stay visible under All or Unavailable and never become small caps', () => {
  for (const value of [null, undefined, 0, -1, Number.NaN, Number.POSITIVE_INFINITY]) {
    assert.equal(matchesMarketCap(value, 'all'), true);
    assert.equal(matchesMarketCap(value, 'unavailable'), true);
    assert.equal(matchesMarketCap(value, 'under5000'), false);
  }
});
