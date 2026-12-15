import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {buildStockAnalysisPrompt,type StockAnalysisContext} from '../src/data/stockAnalysisPrompt.ts';
const stock=JSON.parse(readFileSync(new URL('../src/data/stage2Stocks.json',import.meta.url),'utf8')).stocks.find((row:{symbol:string})=>row.symbol==='CGCL');
const context:StockAnalysisContext={stock:{...stock,stage:'Stage 3',savedDataAsOf:'2026-12-11'},asOf:'2026-12-11',sectorTimeframe:'monthly',stockTimeframe:'weekly',dvmState:'Unavailable',rotation:{
  sectors:[{id:'FIN',name:'Financial sector',benchmark:'NIFTY_500',series:{monthly:{status:'available',asOf:'2026-11-30',quadrant:'Lagging',points:[]}}},{id:'OTHER',name:'DO NOT EXPORT',benchmark:'NIFTY_500',series:{}}],
  stocks:{CGCL:{sector:'FIN',benchmark:'FIN',series:{weekly:{status:'short_window',asOf:'2026-12-11',quadrant:'Leading',points:[{date:'2026-12-11',rsRatio:101,rsMomentum:102,partial:true}]}}},UNSELECTED:{benchmark:'DO NOT EXPORT',series:{}}}
}};
const now=new Date('2026-12-13T10:00:00Z');

test('analysis includes selected stock current Stage and actual benchmark/partial rotation, not other stocks',()=>{
  const prompt=buildStockAnalysisPrompt(context,now);
  const packet=JSON.parse(prompt.split('DASHBOARD DATA SNAPSHOT (verify dates; this is not a live feed)\n')[1]);
  assert.equal(packet.stock.symbol,'CGCL');
  assert.equal(packet.dashboardTechnicalContext.stage,'Stage 3');
  assert.equal(packet.dashboardTechnicalContext.daysInStage2,null);
  assert.equal(packet.dashboardTechnicalContext.stockRotation.benchmark,'FIN');
  assert.equal(packet.dashboardTechnicalContext.sectorRotation.benchmark,'NIFTY_500');
  assert.equal(packet.dashboardTechnicalContext.sectorRotation.monthly.quadrant,'Lagging');
  assert.equal(packet.dashboardTechnicalContext.stockRotation.weekly.recentPoints[0].partial,true);
  assert.doesNotMatch(prompt,/DO NOT EXPORT|UNSELECTED/);
  assert.ok(!('marketCapCr' in packet.dashboardTechnicalContext));
});

test('analysis requests Screener MCP red flags and reported TTM, without pretending analysis already ran',()=>{
  const prompt=buildStockAnalysisPrompt(context,now);
  assert.match(prompt,/connected Screener.in MCP/);
  assert.match(prompt,/Do NOT substitute growth calculated/);
  assert.match(prompt,/at least six seconds apart/);
  assert.match(prompt,/FII\/DII ownership changes/);
  assert.match(prompt,/not proof of no risks/);
  assert.match(prompt,/No unsupported fair-value target/);
  assert.match(prompt,/INSUFFICIENT DATA/);
  assert.match(prompt,/Unavailable; obtain source data/);
});
