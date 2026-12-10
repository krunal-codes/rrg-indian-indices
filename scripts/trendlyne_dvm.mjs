/** Phase-one reader for an already authenticated Playwright page.
 * No credentials, private endpoints, browser-profile copying, or access-control bypass.
 * Caller owns the browser/session and supplies verified stock overview URLs.
 */
export function scoreFromLabel(element) {
  for (let node = element, depth = 0; node && depth < 6; node = node.parentElement, depth++) {
    const text = node.innerText || '';
    // Never climb into the combined DVM panel and pick another metric's value.
    if ((text.match(/(?:Durability|Valuation|Momentum)\s+score/gi) || []).length > 1) return null;
    const match = text.match(/(?:^|\s)(\d+(?:\.\d+)?)\s*\/\s*100(?:\s|$)/);
    if (match) {
      const value = Number(match[1]);
      return value >= 0 && value <= 100 ? value : null;
    }
  }
  return null;
}

const metrics = ['durability', 'valuation', 'momentum'];
const sleepDefault = ms => new Promise(resolve => setTimeout(resolve, ms));

export function validateStockUrl(symbol, sourceUrl) {
  const url = new URL(sourceUrl);
  if (url.origin !== 'https://trendlyne.com' || url.search || url.hash || url.username || url.password
      || !/^[A-Z0-9&_.-]+$/.test(symbol)
      || !new RegExp(`^/equity/\\d+/${symbol.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}/[^/]+/$`).test(url.pathname)) {
    throw new Error('Expected a verified Trendlyne stock overview URL matching the symbol');
  }
  return url.href;
}

/** Serial queue: at most 20 stock navigations per minute; slower is configurable.
 * Preserve the same reader instance across batches to retain request spacing.
 * onResult can persist each result atomically in a future dashboard integration.
 */
export function createDvmReader({ page, stocksPerMinute = 20, timeoutMs = 15000,
  sleep = sleepDefault, monotonicNow = () => performance.now(),
  timestamp = () => new Date().toISOString() }) {
  if (!(stocksPerMinute > 0 && stocksPerMinute <= 20) || !(timeoutMs > 0)) {
    throw new Error('Use 0 < stocksPerMinute <= 20 and a positive timeout');
  }
  let lastStart = -Infinity;
  let running = false;
  return async function readBatch(stocks, onResult = async () => {}) {
    if (running) throw new Error('A batch is already running');
    const inputs = stocks.map(({ symbol, sourceUrl }) => ({ symbol, sourceUrl: validateStockUrl(symbol, sourceUrl) }));
    running = true;
    const rows = [];
    try {
      for (const stock of inputs) {
        const delay = 60000 / stocksPerMinute - (monotonicNow() - lastStart);
        if (delay > 0) await sleep(delay);
        lastStart = monotonicNow();
        const row = { ...stock, durability: null, valuation: null, momentum: null,
          status: 'unavailable', fetchedAt: null, scoreAsOf: null, error: null };
        let stop = false;
        try {
          const response = await page.goto(stock.sourceUrl, { waitUntil: 'domcontentloaded', timeout: 30000 });
          const code = response?.status();
          if (code === 429 || code === 403) {
            row.status = 'blocked';
            row.error = `HTTP ${code}; batch stopped. Resume later after reviewing provider access.`;
            stop = true;
          } else if (code >= 400) {
            row.error = `HTTP ${code}`;
          } else {
            const deadline = monotonicNow() + timeoutMs;
            do {
              const body = await page.locator('body').innerText({ timeout: 3000 });
              if (/verify (?:that )?you are human|unusual traffic|too many requests|access denied|complete the captcha/i.test(body)) {
                row.status = 'blocked';
                for (const metric of metrics) row[metric] = null;
                row.error = 'Access challenge; batch stopped for manual review.';
                stop = true;
                break;
              }
              if (await page.url() !== stock.sourceUrl) {
                for (const metric of metrics) row[metric] = null;
                row.error = 'Unexpected redirect; batch stopped for session/stock verification.';
                stop = true;
                break;
              }
              for (const metric of metrics) {
                try {
                  row[metric] = await page.getByRole('link', { name: new RegExp(`^${metric} score$`, 'i') })
                    .evaluate(scoreFromLabel, undefined, { timeout: 1000 });
                } catch { row[metric] = null; }
              }
              if (metrics.every(metric => row[metric] !== null)) {
                row.status = 'available';
                break;
              }
              if (monotonicNow() >= deadline) break;
              await sleep(Math.min(500, deadline - monotonicNow()));
            } while (monotonicNow() <= deadline);
            if (row.status === 'unavailable' && !row.error) {
              row.status = metrics.some(metric => row[metric] !== null) ? 'partial' : 'unavailable';
              row.error = 'One or more visible scores unavailable before timeout; no values inferred.';
            }
          }
        } catch {
          row.error = 'Navigation or page read failed; no automatic retry.';
        }
        row.fetchedAt = timestamp(); // Retrieval time, never presented as provider score date.
        rows.push(row);
        await onResult(row);
        if (stop) break;
      }
      return rows;
    } finally { running = false; }
  };
}
