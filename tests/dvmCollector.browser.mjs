// All Trendlyne URLs are intercepted with a test-only HTML fixture; no provider
// requests, account logins, production writes or fabricated production metrics.
import test from 'node:test';
import assert from 'node:assert/strict';
import { chromium } from 'playwright';
import { collectDvm, resolveDvmUrl } from '../scripts/dvm_collector.mjs';

const fixture = `<!doctype html><html><body><input type="search" aria-label="Search Stock, IPO, MF"><a href="/equity/630/INFY/infosys-ltd/">Infosys Ltd.(INFY) NSE : INFY 1.0%</a><main><div><a href="#">Durability score</a><div>0 / 100</div></div><div><a href="#">Valuation Score</a><div>42.5 / 100</div></div><div><a href="#">Momentum Score</a><div>100 / 100</div></div></main></body></html>`;

test('real Playwright page exercises lookup, reader and persistence callback against an isolated fixture', async()=>{
  const browser=await chromium.launch();
  try{
    const page=await browser.newPage();
    await page.route('https://trendlyne.com/**',route=>route.fulfill({status:200,contentType:'text/html',body:fixture}));
    const persisted=[];
    const result=await collectDvm({page,targets:[{symbol:'DLF'}],urls:{DLF:'https://trendlyne.com/equity/337/DLF/dlf-ltd/'},onResult:async row=>persisted.push(row),onProgress:async()=>{},requestGate:async()=>{}});
    assert.equal(result.state,'complete');
    assert.deepEqual([persisted[0].durability,persisted[0].valuation,persisted[0].momentum],[0,42.5,100]);
    assert.equal(await resolveDvmUrl(page,'INFY',async()=>{}),'https://trendlyne.com/equity/630/INFY/infosys-ltd/');
  }finally{await browser.close();}
});

test('403 preflight exits before lookups, score reads or cache writes', async()=>{
  const browser=await chromium.launch();
  try{
    const page=await browser.newPage();
    await page.route('https://trendlyne.com/**',route=>route.fulfill({status:403,body:'Forbidden'}));
    let writes=0;
    const result=await collectDvm({page,targets:[{symbol:'DLF'}],urls:{},onResult:async()=>{writes++;},onProgress:async()=>{},requestGate:async()=>{}});
    assert.equal(result.state,'blocked');
    assert.equal(writes,0);
  }finally{await browser.close();}
});
