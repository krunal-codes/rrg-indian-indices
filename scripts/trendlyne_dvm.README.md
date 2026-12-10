# DVM browser trial — phase one

The user requested a free, slow browser trial on December 8, 2026. Three live
stock overview pages yielded visible Durability, Valuation and Momentum scores.
Results and retrieval times are in `data/trendlyne_dvm_trial.json`. DLF is Stage 2
in the current local stock snapshot; INFY and RELIANCE are Stage 3 controls.

`trendlyne_dvm.mjs` exports `createDvmReader({ page })` for an existing authenticated
Playwright page. It has no new dependencies and does not start a browser, transfer
cookies, copy the in-app browser profile, or create an MCP. A future standalone
worker needs its own user-authenticated browser session. Browser login is not API
access or confirmation of permission to automate collection.

```js
import { createDvmReader } from './scripts/trendlyne_dvm.mjs';

// page: a Playwright Page whose login the user has already completed.
const readBatch = createDvmReader({ page, stocksPerMinute: 10 });
const rows = await readBatch([
  { symbol: 'DLF', sourceUrl: 'https://trendlyne.com/equity/337/DLF/dlf-ltd/' },
]);
```

Reuse one reader and page for a serial queue. A minimum six-second spacing applies
between stock navigations, including across batches; page-internal resource
requests are controlled by the website, so this is not ten HTTP requests/minute.
Slower rates are supported. Scores wait up to 15 seconds to load; missing scores
stay null with `partial`/`unavailable` status. HTTP 403/429, visible access challenges,
and unexpected redirects stop the batch for review rather than retrying past them.
The reader uses score labels and their nearest score container rather than hashed
CSS class names. It refuses to pick a neighboring score when one metric is absent.

`fetchedAt` records retrieval time, not the provider's score update date.
`scoreAsOf` remains null because the sampled score cards exposed no independent
score timestamp. This trial file is not imported by the application and must not
be presented as a live feed. No dashboard, API, scheduler, or Refresh All changes
are part of phase one. No claim of sustained bulk-fetch reliability is made.

Validation: the label/container extraction was checked live through the in-app
browser's Playwright interface on three stocks. The reusable module's queue,
parsing and failure handling are covered by offline tests; the complete module
has not yet been run in a separate authenticated Playwright browser.

Run tests: `node --test tests/trendlyneDvm.test.mjs`.

## Phase two — dashboard cache

Stage 2, Above 200-day SMA, custom results and Saved Stocks now read
`GET /api/india/dvm` from `data/trendlyne_dvm.json` (local and ignored by Git).
The initial cache contains the three verified trial rows plus LODHA read from
its live page on December 8. Other stocks explicitly show Unavailable. The
original trial evidence remains separate; the dashboard does not import it.

Scores appear next to the chart/Screener shortcut, link to the verified source,
carry an IST retrieval date, and become Stale after 36 hours or a failed update.
CSV exports include scores, status, retrieval timestamp and source URL. The
browser checks this local cache every 30 seconds and on window focus; those
checks make no Trendlyne requests. Refresh All does not start browser scraping.

To persist new browser observations from an authenticated Playwright page:

```js
import { persistDvmResult } from './scripts/dvm_cache_writer.mjs';
await readBatch(verifiedStocks, persistDvmResult);
```

Or import the exact JSON array captured by a browser session:

```sh
python3 scripts/dvm_cache.py --import-file /path/to/observed-results.json
```

The importer validates score ranges, symbol-to-source URLs and retrieval times,
locks concurrent writers, and replaces the cache atomically. Failed/partial
updates retain prior complete values with a failed-attempt marker. Corrupt
existing files are preserved and reported. Do not supply estimated scores.

There is no unattended authenticated browser worker yet. The in-app browser
session stays in the in-app browser; the UI/cache phase does not transfer that
login to a separate worker. Automatic full-universe coverage remains a later
phase, including verified URL discovery and a separately authenticated browser.

## Phase three — resumable collector

Install dependencies with `npm ci`; install the bundled Chromium if absent with
`npx playwright install chromium`. No paid provider or AI/MCP subscription is
added. The collector uses an isolated profile in `.runtime/dvm-browser-profile`
(mode 0700); it never reads an existing Chrome or in-app browser profile.

- Dashboard **Collector login** (or `npm run dvm:login`) opens the isolated browser.
  Complete ordinary sign-in yourself, then close that window to release the
  profile. This does not authorize bypassing a provider block or paywall.
- Dashboard **Fetch DVM** (or `npm run dvm:collect`) starts a background, finite
  collection pass. Missing/incomplete scores and complete retrievals older than
  24 hours are queued. Saved stocks are first, then Stage 2, then above-SMA and
  remaining snapshot stocks. Newly imported rows can enter via Saved Stocks.
- CLI supports `--limit 3`, `--rate 5` (maximum 10), and `--headless`. Normal collection
  uses the visible collector browser and its own ordinary login. Headless access
  is optional and may be rejected even when the visible browser works.
- The stock search UI supplies exact-symbol source URLs, persisted locally in
  `data/trendlyne_dvm_urls.json`. IDs are not guessed and no private API is called.
  Both search actions and navigations share a six-second minimum spacing, so
  resolving a new stock can reduce throughput below ten stocks/minute.
- Each observation commits immediately through the Python cache writer. Restart
  skips fresh complete observations. Three consecutive lookup/read failures,
  redirects, login requirements, HTTP 403/429 or visible access challenges stop
  the pass. There are no automatic block retries, proxy rotations or stealth.
- The dashboard reads local progress every five seconds. Status lives in
  `.runtime/dvm-status.json`; logs in `.runtime/dvm-collector.log`. One worker owns
  the browser profile at a time. An interrupted process is reported on reload.
- This is an on-demand finite pass, not a recurring scheduler or Refresh All step.

Live preflight on December 8: standalone Chromium received HTTP 403 on DLF before
scores could load. Therefore full-universe collection is blocked pending normal
provider access; it has not filled the 1,358 queued stocks. The four previously
verified in-app observations remain intact. An isolated HTML browser test checks
lookup, score extraction and callback persistence separately from that live
provider restriction; its metrics are test fixtures and never reach the cache.

The dashboard Collector login action successfully opened the visible isolated
browser on the normal Trendlyne features page (no HTTP 403 on that page). It is
waiting for the user to complete ordinary sign-in and close the browser window.
This is not evidence that the stock collection pass has succeeded.

After ordinary user sign-in, the visible collector completed a live three-stock
pass (AVANTIFEED, GODREJCP, PRESTIGE) and saved full observed scores. This resolves
the earlier pending-login blocker for the current visible session. The remaining
queue was started as a finite background pass; this does not establish successful
headless access or full-universe completion. Follow the dashboard progress.

## Current rate and live state (supersedes earlier ceilings)

Default/maximum controlled rate is now **20 browser actions/minute**, with a
three-second minimum gate. `--rate 10` retains the earlier slower setting. Both
searches and navigations count; website assets can generate additional requests.
Trendlyne's actual provider allowance is unknown.

The prior queue stopped after three partial score rows. A live retest at the new
setting still showed D/V dashes for ACMESOLAR, ACUTAAS and ADANIPORTS, with numeric
Momentum. No HTTP 403/429 was observed during that retest. The queue remains
paused pending investigation rather than treating missing D/V as confirmed
throttling. There are 16 complete and three partial cached observations at this
checkpoint. The sample's loading waits prevented measurement of sustained
20-action/minute throughput.
