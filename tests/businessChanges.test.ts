import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {screenerBusinessChanges,type ScreenerBusinessSnapshot} from '../src/data/businessChanges.ts';
const snapshots=JSON.parse(readFileSync(new URL('../src/data/screenerBusinessHighlights.json',import.meta.url),'utf8')) as Record<string,ScreenerBusinessSnapshot>;
test('Force Motors preserves Screener reported growth, precision and distinct annual period',()=>{
  const rows=screenerBusinessChanges(snapshots.FORCEMOT);
  assert.deepEqual(rows.map(row=>row.comparison),['16.4%','27.2%','30% → 36%']);
  assert.match(rows[1].evidence,/screenshot/);
  assert.match(rows[2].detail,/Annual observations, not TTM/);
});
test('CGCL uses reported ratios and labels quarterly comparison separately',()=>{
  const rows=screenerBusinessChanges(snapshots.CGCL);
  assert.deepEqual(rows.map(row=>row.comparison),['53%','83%','30% → 33%']);
  assert.match(rows[2].detail,/not TTM/);
});
test('other providers, missing evidence and non-positive highlights have no fallback',()=>{
  assert.deepEqual(screenerBusinessChanges({...snapshots.FORCEMOT,sourceUrl:'https://finance.yahoo.com/'}),[]);
  assert.deepEqual(screenerBusinessChanges({...snapshots.FORCEMOT,highlights:[]}),[]);
  const snapshot=structuredClone(snapshots.FORCEMOT);
  snapshot.highlights[0].positive=false;snapshot.highlights[1].evidence='';snapshot.highlights[2].comparison='';
  assert.deepEqual(screenerBusinessChanges(snapshot),[]);
});

test('standalone source snapshots are never displayed as consolidated fundamentals',()=>{
  assert.deepEqual(screenerBusinessChanges({...snapshots.FORCEMOT,sourceUrl:'https://www.screener.in/company/FORCEMOT/'}),[]);
  assert.deepEqual(screenerBusinessChanges({...snapshots.FORCEMOT,financialType:'standalone'}),[]);
});
