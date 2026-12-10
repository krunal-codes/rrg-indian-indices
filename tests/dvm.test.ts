import test from 'node:test';
import assert from 'node:assert/strict';
import { dvmGrade, dvmStatus, type DvmScore } from '../src/data/dvm.ts';

test('DVM freshness uses retrieval time and failed refreshes never look current', () => {
  const now = Date.parse('2026-12-08T18:00:00Z');
  const row = { status: 'available', lastAttemptStatus: 'available', fetchedAt: '2026-12-08T16:00:00Z' } as DvmScore;
  assert.equal(dvmStatus(row, now), 'Retrieved');
  assert.equal(dvmStatus({ ...row, fetchedAt: '2026-12-06T16:00:00Z' }, now), 'Stale');
  assert.equal(dvmStatus({ ...row, lastAttemptStatus: 'blocked' }, now), 'Stale');
  assert.equal(dvmStatus({ ...row, fetchedAt: 'invalid' }, now), 'Stale');
  assert.equal(dvmStatus(undefined, now), 'Unavailable');
  assert.equal(dvmStatus({ ...row, status: 'partial', lastAttemptStatus: 'partial' }, now), 'Partial');
});

test('DVM colors use distinct official cutoffs with neutral boundary values',()=>{
 for(const [metric,low,high] of [['durability',35,55],['valuation',30,50],['momentum',30,59]] as const) {
  assert.equal(dvmGrade(metric,low-0.1),'low');assert.equal(dvmGrade(metric,low),'neutral');
  assert.equal(dvmGrade(metric,high),'neutral');assert.equal(dvmGrade(metric,high+0.1),'good');
  assert.equal(dvmGrade(metric,null),'unavailable');assert.equal(dvmGrade(metric,NaN),'unavailable');
 }
});
