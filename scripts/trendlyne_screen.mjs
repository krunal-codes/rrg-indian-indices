/** Read only rendered screener rows; never infer stocks from queries or recommendation links. */
export function validateScreenUrl(value) {
  const url = new URL(value);
  if (url.protocol !== 'https:' || !['trendlyne.com','www.trendlyne.com'].includes(url.hostname) || url.port || url.username || url.password
      || !/^\/fundamentals\/stock-screener\/\d+\/[A-Za-z0-9_-]+\/$/.test(url.pathname)) throw new Error('Use a Trendlyne stock-screener results link');
  url.hash = '';
  url.searchParams.delete('pageNumber');
  return url.href;
}
export function symbolFromStockLink(href) {
  const url = new URL(href,'https://trendlyne.com');
  if (!['trendlyne.com','www.trendlyne.com'].includes(url.hostname)) return null;
  const match = /^\/equity\/\d+\/([^/]+)\/[^/]+\/$/.exec(url.pathname);
  if (!match) return null;
  const symbol = decodeURIComponent(match[1]).toUpperCase();
  return /^[A-Z0-9&_-]{1,30}$/.test(symbol) && !/^(NIFTY|BSESENSEX|SENSEX)/.test(symbol) ? symbol : null;
}
// Self-contained for Playwright evaluateAll: reads visible cells by named columns.
export function renderedScoreRows(rows) {
  const out=[];
  for (const row of rows) {
    const table=row.closest('table');
    const headers=Array.from(table?.querySelectorAll('thead th, thead td')||[]).map(el=>(el.innerText||'').toLowerCase().replace(/\s+/g,''));
    const cells=Array.from(row.querySelectorAll('td'));
    const stock=Array.from(row.querySelectorAll('a[href]')).find(el=>/\/equity\/\d+\/[^/]+\/[^/]+\//.test(el.getAttribute('href')||''));
    if(!stock)continue;
    const result={href:stock.getAttribute('href')};
    for(const metric of ['durability','valuation','momentum']) {
      const index=headers.findIndex(h=>h.startsWith(metric+'score'));
      const text=index>=0 ? (cells[index]?.innerText||'').trim() : '';
      const match=/^(\d+(?:\.\d+)?)\s*(?:\/\s*100)?$/.exec(text);
      const value=match?Number(match[1]):null;
      result[metric]=value!==null&&value>=0&&value<=100?value:null;
    }
    out.push(result);
  }
  return out;
}
export async function readTrendlyneScreen(page, sourceUrl, {gate=async()=>{}, maxPages=50}={}) {
  const source = validateScreenUrl(sourceUrl);
  let next = source;
  const symbols = [], scores = new Map(), seen = new Set(), visited = new Set();
  let total = null, title = '';
  for (let count=0; next; count++) {
    if (count>=maxPages || visited.has(next)) throw new Error('Screen pagination did not finish. No partial list was imported.');
    visited.add(next);
    await gate();
    const response = await page.goto(next,{waitUntil:'domcontentloaded',timeout:30000});
    if ([401,403,429].includes(response?.status())) throw new Error(`Trendlyne returned HTTP ${response.status()}. Import stopped; use its CSV export if browser access is unavailable.`);
    const current = new URL(page.url());
    if (current.origin !== new URL(source).origin || current.pathname !== new URL(source).pathname) throw new Error('Trendlyne redirected away from the screen. Sign-in or screen access may be required; no list was imported.');
    const table = page.getByRole('table',{name:/^Stocks matching /});
    try {await table.waitFor({state:'visible',timeout:20000});}
    catch {throw new Error('Trendlyne results are not accessible in the reader browser. Sign-in may be required. You can also import its CSV export.');}
    const body = await page.locator('body').innerText();
    if (/verify (?:that )?you are human|unusual traffic|access denied|complete the captcha/i.test(body)) throw new Error('Trendlyne access challenge. Import stopped without retries.');
    const entries = /([\d,]+)\s+Entries\b/i.exec(body);
    if (!entries) throw new Error('Cannot verify the Trendlyne result count. No partial list was imported.');
    const pageTotal=Number(entries[1].replaceAll(',',''));
    if (total!==null && total!==pageTotal) throw new Error('Trendlyne results changed while reading pages. Please import again.');
    total=pageTotal;
    title=await page.getByRole('heading',{level:1}).innerText();
    const observed=await table.getByRole('row').evaluateAll(renderedScoreRows);
    for(const row of observed) {
      const symbol=row.href&&symbolFromStockLink(row.href);
      if(!symbol)continue;
      const count=['durability','valuation','momentum'].filter(key=>row[key]!==null).length;
      const stockUrl=new URL(row.href,current);stockUrl.search='';stockUrl.hash='';stockUrl.hostname='trendlyne.com';
      scores.set(symbol,{symbol,durability:row.durability,valuation:row.valuation,momentum:row.momentum,sourceUrl:stockUrl.href,sourceScreenUrl:source,scoreAsOf:null,fetchedAt:new Date().toISOString(),status:count===3?'available':count?'partial':'unavailable'});
    }
    const hrefs=await table.getByRole('link').evaluateAll(links=>links.map(a=>a.getAttribute('href')));
    let added=0;
    for (const href of hrefs) {
      const symbol=href && symbolFromStockLink(href);
      if (symbol && !seen.has(symbol)) {seen.add(symbol);symbols.push(symbol);added++;}
    }
    if (!added && total!==0) throw new Error('No new stock rows on a result page. No partial list was imported.');
    const nextLink=page.getByRole('link',{name:'Next page',exact:true});
    next=null;
    if (await nextLink.count() && await nextLink.getAttribute('aria-disabled')!=='true') {
      const href=await nextLink.getAttribute('href');
      if (href) {
        const candidate=new URL(href,current);
        if (candidate.origin!==current.origin || candidate.pathname!==current.pathname || !/^\d+$/.test(candidate.searchParams.get('pageNumber')||'')) throw new Error('Unrecognized pagination destination');
        const merged=new URL(source); merged.searchParams.set('pageNumber',candidate.searchParams.get('pageNumber')); next=merged.href;
      }
    }
  }
  if (symbols.length!==total) throw new Error(`Trendlyne reported ${total} results but ${symbols.length} unique stock symbols were readable. No partial list was imported.`);
  return {symbols,scores:symbols.flatMap(symbol=>scores.has(symbol)?[scores.get(symbol)]:[]),title,total,sourceUrl:source,source:'Trendlyne',importedAt:new Date().toISOString()};
}
