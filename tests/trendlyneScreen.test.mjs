import test from 'node:test';
import assert from 'node:assert/strict';
import {readTrendlyneScreen,validateScreenUrl,symbolFromStockLink,renderedScoreRows} from '../scripts/trendlyne_screen.mjs';
const source='https://trendlyne.com/fundamentals/stock-screener/656976/high-dvm-2k-1-1-mcap-under-radar/';
const link=s=>`/equity/100/${s}/stock/`;
function harness(pages) {
 let current, row, i=0;
 const calls=[];
 const page={goto:async url=>{calls.push(url);current=url;row=pages[i++];return {status:()=>row.status??200};},url:()=>row.redirect??current,
 locator:()=>({innerText:async()=>`${row.total??3} Entries`}),
 getByRole:(role,options)=>{
  if(role==='table')return {waitFor:async()=>{},getByRole:role=>({evaluateAll:async()=>role==='row'?(row.scores??[]):(row.links??[])})};
  if(role==='heading')return {innerText:async()=> 'Test screen'};
  if(role==='link'&&options.name==='Next page')return {count:async()=>1,getAttribute:async a=>a==='aria-disabled'?(row.next?'false':'true'):row.next};
  throw new Error('Unexpected fixture selector');
 }};
 return {page,calls};
}
test('validates result links and refuses third-party or non-screen destinations',()=>{
 assert.equal(validateScreenUrl(source+'?pageNumber=2&group=all'),source+'?group=all');
 for (const bad of [source.replace('trendlyne.com','evil.test'),source.replace('https:','http:'),source.replace('656976/','x/'), 'https://trendlyne.com/equity/100/ABC/a/'])assert.throws(()=>validateScreenUrl(bad));
 assert.equal(symbolFromStockLink(link('M%26M')),'M&M');
 assert.equal(symbolFromStockLink('/equity/group-insider-trading-sast/'),null);
 assert.equal(symbolFromStockLink('/fundamentals/stock-screener/1/x/'),null);
});
test('imports all rendered pages, preserves link filters and ignores table badges',async()=>{
 const {page,calls}=harness([{links:[link('DLF'),'/fundamentals/stock-screener/1/x/',link('ITC')],next:'?pageNumber=2'},{links:[link('INFY')]}]);
 const result=await readTrendlyneScreen(page,source+'?group=all');
 assert.deepEqual(result.symbols,['DLF','ITC','INFY']);
 assert.equal(result.total,3); assert.match(calls[1],/group=all.*pageNumber=2/);
});
test('never imports a partial or changing list',async()=>{
 for (const pages of [[{links:[link('DLF')],total:3}],[{links:[link('DLF')],next:'?pageNumber=2',total:3},{links:[link('ITC')],total:2}]]) {
  const {page}=harness(pages); await assert.rejects(readTrendlyneScreen(page,source),/No partial|changed/);
 }
});
test('provider block and login redirect stop without retry',async()=>{
 for (const data of [{status:403},{status:429},{redirect:'https://trendlyne.com/accounts/login/'}]) {
  const {page,calls}=harness([data]);await assert.rejects(readTrendlyneScreen(page,source),/HTTP|redirected/);assert.equal(calls.length,1);
 }
});
test('pagination loops and untrusted destinations fail closed',async()=>{
 for(const next of ['https://evil.test/?pageNumber=2','?pageNumber=1']){
  const {page}=harness([{links:[link('DLF')],next},{links:[link('ITC')],next}]);
  await assert.rejects(readTrendlyneScreen(page,source),/pagination|partial|new stock/);
 }
});


test('visible DVM cells are matched by header regardless of column order',()=>{
 const headers=['Stock','Momentum Score','Durability Score','Valuation Score'];
 const linkNode={getAttribute:()=>link('DLF')};
 const row={closest:()=>({querySelectorAll:()=>headers.map(innerText=>({innerText}))}),querySelectorAll:selector=>selector==='td'?['DLF','61.1','70','27.8'].map(innerText=>({innerText})):[linkNode]};
 assert.deepEqual(renderedScoreRows([row])[0],{href:link('DLF'),durability:70,valuation:27.8,momentum:61.1});
 row.querySelectorAll=selector=>selector==='td'?['DLF','-','101','0'].map(innerText=>({innerText})):[linkNode];
 assert.deepEqual(renderedScoreRows([row])[0],{href:link('DLF'),durability:null,valuation:0,momentum:null});
});
test('the complete multi-page import also returns observed scores and source links',async()=>{
 const {page}=harness([{total:1,links:[link('DLF')],scores:[{href:link('DLF'),durability:70,valuation:27.8,momentum:61.1}]}]);
 const result=await readTrendlyneScreen(page,source);
 assert.equal(result.scores[0].status,'available');assert.equal(result.scores[0].sourceScreenUrl,source);assert.equal(result.scores[0].symbol,'DLF');
});
