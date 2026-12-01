import assert from 'node:assert/strict';
import test from 'node:test';
import { getQuadrant, resolveSeriesWindow } from '../src/types/rrg.ts';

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
