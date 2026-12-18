import { validateStockUrl, createDvmReader } from './trendlyne_dvm.mjs';

export function queueDvmStocks(stocks, saved, cache, now = Date.now(), topDownStages = {}) {
  const rows = new Map(stocks.map(row => [row.symbol, row]));
  for (const entry of saved) rows.set(entry.symbol, rows.get(entry.symbol) || entry.snapshot || entry);
  const savedSymbols = new Set(saved.map(row => row.symbol));
  const isEarlyTopDown = symbol => topDownStages[symbol] === 'Pre-Stage 2' || topDownStages[symbol] === 'Early Stage 2';
  const eligible = row =>
    savedSymbols.has(row.symbol)
    || isEarlyTopDown(row.symbol)
    || row.stage === 'Stage 2'
    || row.above200Sma === true;
  return [...rows.values()].filter(row => {
    if (!eligible(row)) return false;
    const cached = cache[row.symbol];
    return !cached || cached.status !== 'available' || cached.lastAttemptStatus !== 'available'
      || !Number.isFinite(Date.parse(cached.fetchedAt)) || now - Date.parse(cached.fetchedAt) >= 24 * 3600000;
  }).sort((a, b) => {
    const priority = row =>
      savedSymbols.has(row.symbol) ? 0
      : isEarlyTopDown(row.symbol) ? 1
      : row.stage === 'Stage 2' ? 2
      : 3;
    return priority(a) - priority(b) || a.symbol.localeCompare(b.symbol);
  });
}

export function createRequestGate({ perMinute = 20, now = () => performance.now(), sleep = ms => new Promise(resolve => setTimeout(resolve, ms)) } = {}) {
  if (!Number.isFinite(perMinute) || perMinute <= 0 || perMinute > 20) throw new Error('Rate must be between 0 and 20');
  let last = -Infinity;
  return async () => {
    const delay = 60000 / perMinute - (now() - last);
    if (delay > 0) await sleep(delay);
    last = now();
  };
}

export function verifiedSearchUrl(symbol, href) {
  const sourceUrl = new URL(href, 'https://trendlyne.com').href;
  return validateStockUrl(symbol, sourceUrl);
}

const escape = text => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

/** Only rendered search results; no guessed IDs or hidden provider endpoints. */
export async function resolveDvmUrl(page, symbol, gate) {
  await gate();
  await page.getByRole('searchbox', { name: 'Search Stock, IPO, MF', exact: true }).fill(symbol);
  const result = page.getByRole('link', { name: new RegExp(`NSE\\s*:\\s*${escape(symbol)}(?:\\s|$)`, 'i') });
  await result.first().waitFor({ state: 'visible', timeout: 10000 });
  // Reject ambiguous matches, symbol substrings, aliases and search redirects.
  const candidates = await result.all();
  const urls = new Set();
  for (const item of candidates) {
    const href = await item.getAttribute('href');
    if (href) {
      try { urls.add(verifiedSearchUrl(symbol, href)); } catch { /* Not this exact NSE stock. */ }
    }
  }
  if (urls.size !== 1) throw new Error('No unique verified stock overview URL');
  return [...urls][0];
}

export async function collectDvm({ page, targets, urls, onResult, onProgress, onUrl = async () => {}, rate = 20, requestGate }) {
  const gate = requestGate || createRequestGate({ perMinute: rate });
  const seed = 'https://trendlyne.com/equity/337/DLF/dlf-ltd/';
  await gate();
  const response = await page.goto(seed, { waitUntil: 'domcontentloaded', timeout: 30000 });
  if ([403, 429].includes(response?.status())) return { state: 'blocked', message: `Trendlyne returned HTTP ${response.status()}. No automatic retries.` };
  const body = await page.locator('body').innerText();
  if (/verify (?:that )?you are human|unusual traffic|too many requests|access denied|complete the captcha/i.test(body)) {
    return { state: 'blocked', message: 'Browser access challenge; manual review required.' };
  }
  // Both lookup actions and stock navigations share the gate. Website assets are
  // outside this ceiling; lookups mean actual stock throughput can be lower.
  const gatedPage = new Proxy(page, { get(target, prop) {
    if (prop === 'goto') return async (...args) => { await gate(); return target.goto(...args); };
    const value = target[prop];
    return typeof value === 'function' ? value.bind(target) : value;
  } });
  const read = createDvmReader({ page: gatedPage, stocksPerMinute: rate });
  let completed = 0, available = 0, unresolved = 0;
  for (const stock of targets) {
    await onProgress({ currentSymbol: stock.symbol, completed, available, unresolved });
    let sourceUrl;
    try {
      sourceUrl = urls[stock.symbol] ? validateStockUrl(stock.symbol, urls[stock.symbol]) : await resolveDvmUrl(page, stock.symbol, gate);
      urls[stock.symbol] = sourceUrl;
      await onUrl(stock.symbol, sourceUrl);
    } catch {
      unresolved++;
      completed++;
      await onProgress({ currentSymbol: stock.symbol, completed, available, unresolved, message: `No verified page resolved for ${stock.symbol}` });
      continue;
    }
    const [row] = await read([{ symbol: stock.symbol, sourceUrl }], onResult);
    completed++;
    if (row.status === 'available') available++;
    await onProgress({ currentSymbol: stock.symbol, completed, available, unresolved });
    if (row.status === 'blocked') return { state: 'blocked', completed, available, unresolved, message: row.error };
    if (row.status !== 'available' && await page.getByRole('link', { name: 'Login / Sign up', exact: true }).isVisible()) {
      return { state: 'needs_login', completed, available, unresolved, message: 'Sign in in the collector browser, then resume. Existing scores retained.' };
    }
    if (row.error?.includes('Unexpected redirect')) return { state: 'needs_attention', completed, available, unresolved, message: 'Unexpected Trendlyne redirect; collection stopped. Check the browser session before resuming.' };
  }
  return { state: 'complete', completed, available, unresolved, message: unresolved ? `Finished with ${unresolved} unresolved stocks; unavailable scores were not estimated.` : 'Queue finished; missing provider scores remain explicitly unavailable.' };
}
