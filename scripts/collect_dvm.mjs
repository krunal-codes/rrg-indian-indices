import { chromium } from 'playwright';
import { readFile, writeFile, mkdir, rename, open, unlink, chmod } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { collectDvm, queueDvmStocks } from './dvm_collector.mjs';
import { persistDvmResult } from './dvm_cache_writer.mjs';

const root = fileURLToPath(new URL('../', import.meta.url));
const runtime = path.join(root, '.runtime');
const statusPath = path.join(runtime, 'dvm-status.json');
const lockPath = path.join(runtime, 'dvm-worker.lock');
const args = process.argv.slice(2);
const login = args.includes('--login');
const headless = !login && args.includes('--headless');
const value = flag => args.includes(flag) ? args[args.indexOf(flag) + 1] : undefined;
const limit = value('--limit') ? Number(value('--limit')) : Infinity;
const rate = Number(value('--rate') || 20);
if (!(limit > 0) || !Number.isFinite(rate) || rate <= 0 || rate > 20) throw new Error('Invalid limit/rate');

async function readJson(file, fallback) {
  try { return JSON.parse(await readFile(file, 'utf8')); }
  catch (error) { if (error.code === 'ENOENT') return fallback; throw error; }
}
async function atomicJson(file, data) {
  const temporary = `${file}.${process.pid}.tmp`;
  await writeFile(temporary, JSON.stringify(data, null, 2) + '\n', { mode: 0o600 });
  await rename(temporary, file);
}
await mkdir(runtime, { recursive: true });
try {
  const lock = await open(lockPath, 'wx', 0o600);
  await lock.writeFile(String(process.pid));
  await lock.close();
} catch (error) {
  if (error.code !== 'EEXIST') throw error;
  const pid = Number(await readFile(lockPath, 'utf8'));
  let alive = true;
  try { process.kill(pid, 0); } catch (failure) { alive = failure.code !== 'ESRCH'; }
  if (alive) throw new Error('A DVM collector already owns this browser profile');
  await unlink(lockPath);
  const lock = await open(lockPath, 'wx', 0o600);
  await lock.writeFile(String(process.pid));
  await lock.close();
}
let context;
let state = { state: 'starting', pid: process.pid, startedAt: new Date().toISOString(), total: 0, completed: 0, available: 0, unresolved: 0 };
async function update(patch) {
  state = { ...state, ...patch, updatedAt: new Date().toISOString() };
  await atomicJson(statusPath, state);
}
try {
  await update({ message: 'Preparing the missing/stale score queue' });
  const stage = await readJson(path.join(root, 'src/data/stage2Stocks.json'), { stocks: [] });
  const topDown = await readJson(path.join(root, 'src/data/topDown.json'), { stocks: [] });
  const topDownStages = Object.fromEntries((topDown.stocks || []).map(s => [s.symbol, s.stage]));
  const saved = await readJson(path.join(root, 'data/saved_stocks.json'), { entries: [] });
  const cache = await readJson(path.join(root, 'data/trendlyne_dvm.json'), { stocks: {} });
  const targets = queueDvmStocks(stage.stocks, saved.entries, cache.stocks, Date.now(), topDownStages).slice(0, limit);
  await update({ total: targets.length });
  if (!targets.length && !login) {
    await update({ state: 'complete', message: 'All covered stocks were retrieved within 24 hours; nothing to fetch.' });
  } else {
    const profile = path.join(runtime, 'dvm-browser-profile');
    await mkdir(profile, { recursive: true, mode: 0o700 });
    await chmod(profile, 0o700);
    context = await chromium.launchPersistentContext(profile, { headless, viewport: { width: 1280, height: 900 } });
    context.setDefaultTimeout(10000);
    const page = context.pages()[0] || await context.newPage();
    if (login) {
      const response = await page.goto('https://trendlyne.com/features/', { waitUntil: 'domcontentloaded', timeout: 30000 });
      await update({ state: 'needs_login', message: response?.status() === 403 ? 'The collector login browser also received HTTP 403. No collection is running. Close the browser after reviewing normal site access.' : 'Use the open collector browser to sign in, then close that browser window. Resume from the dashboard afterward.' });
      // Credentials are entered by the user; no terminal input or session copying.
      await new Promise(resolve => context.on('close', resolve));
      context = null;
      await update({ state: 'ready', message: 'Collector browser closed. Click Fetch DVM to test access and resume.' });
    } else {
      const urlPath = path.join(root, 'data/trendlyne_dvm_urls.json');
      const urls = await readJson(urlPath, {});
      for (const row of Object.values(cache.stocks)) urls[row.symbol] = row.sourceUrl;
      await update({ state: 'running', message: `Fetching at up to ${rate} browser actions/minute; saved and Stage 2 stocks first` });
      const result = await collectDvm({ page, targets, urls, rate, onResult: persistDvmResult,
        onProgress: update, onUrl: async () => atomicJson(urlPath, urls) });
      await update(result);
    }
  }
} catch (error) {
  await update({ state: 'failed', message: error.message.slice(0, 300) });
  process.exitCode = 1;
} finally {
  await context?.close().catch(() => {});
  await unlink(lockPath).catch(() => {});
}
