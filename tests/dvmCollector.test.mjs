import test from 'node:test';
import assert from 'node:assert/strict';
import { queueDvmStocks, createRequestGate, verifiedSearchUrl } from '../scripts/dvm_collector.mjs';

test('queue prioritizes saved, Pre/Early Stage 2, Stage 2, above-SMA, excludes below-200-DMA, and skips fresh observations', () => {
  const now = Date.parse('2026-12-08T18:00:00Z');
  const stocks = [
    {symbol:'BELOW',stage:'Stage 4',above200Sma:false},
    {symbol:'SMA',above200Sma:true},
    {symbol:'STAGE',stage:'Stage 2',above200Sma:true},
    {symbol:'EARLY',stage:'Stage 1',above200Sma:false},
    {symbol:'FRESH',above200Sma:true},
    {symbol:'FAILED',above200Sma:true},
  ];
  const fresh = {status:'available',lastAttemptStatus:'available',fetchedAt:'2026-12-08T16:00:00Z'};
  const result = queueDvmStocks(
    stocks,
    [{symbol:'SAVED',snapshot:{symbol:'SAVED'}}],
    {FRESH:fresh,FAILED:{...fresh,lastAttemptStatus:'blocked'}},
    now,
    {EARLY:'Pre-Stage 2'},
  );
  assert.deepEqual(result.map(row=>row.symbol), ['SAVED','EARLY','STAGE','FAILED','SMA']);
  assert.equal(queueDvmStocks([{symbol:'FRESH',above200Sma:true}],[],{FRESH:fresh},now+24*3600000).length,1);
});

test('shared action gate spaces lookup/navigation starts and refuses rates above the ceiling', async () => {
  let now=0;
  const starts=[];
  const gate=createRequestGate({now:()=>now,sleep:async ms=>{now+=ms;}});
  for(let i=0;i<3;i++){await gate();starts.push(now);now+=100;}
  assert.deepEqual(starts,[0,3000,6000]);
  assert.throws(()=>createRequestGate({perMinute:21}));
  const slow=createRequestGate({perMinute:10,now:()=>now,sleep:async ms=>{now+=ms;}});
  await slow();const first=now;await slow();assert.equal(now-first,6000);
});

test('URL discovery requires exact NSE symbol and rejects cross-site/alias links', () => {
  assert.equal(verifiedSearchUrl('DLF','/equity/337/DLF/dlf-ltd/'),'https://trendlyne.com/equity/337/DLF/dlf-ltd/');
  assert.throws(()=>verifiedSearchUrl('DLF','/equity/337/DLFX/dlf-ltd/'));
  assert.throws(()=>verifiedSearchUrl('DLF','https://example.com/equity/337/DLF/dlf-ltd/'));
});
