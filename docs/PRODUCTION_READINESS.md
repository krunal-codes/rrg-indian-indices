# App verification and subscription readiness

Verified December 14, 2026. Target experience: ₹1,000–₹2,000 per month. This audit does **not** certify the app for paid public launch.

## Verified product work

- All nine workspaces load in the compiled production build, including at 390px phone width. Tested screen navigation, reload/deep links, filters, pagination, dialogs, Top-Down priorities, saved-stock persistence/removal and CSV export. No page overflow or console errors in the final tested paths.
- Navigation is URL based, supports browser history, retains the current workspace on reload and offers one workspace selector on phones.
- Module and startup failures have recovery screens. A failed lazy module cannot blank the entire shell. Market data is never replaced with demo values.
- Latest-request cancellation prevents delayed industry/group responses or notices appearing after switching screens.
- Production code and observed data ship as separate hashed assets. The previous 48.9MB single HTML/JavaScript build is replaced by a 0.8KB HTML shell, roughly 218KB React runtime, 111KB app module and independent data assets. These sizes describe code delivery, **not** total download: initial historical datasets still total roughly 43MB raw / 6–8MB compressed. More progressive loading remains useful before large-scale launch.
- Production server delivers the compiled build and API on the same loopback origin with compressed responses, immutable hashed-asset caching, JSON ETags, restricted local origins, bounded JSON requests and private-path protection. It is a single-user local server, **not** an authenticated multi-tenant SaaS deployment.
- Top-Down serves the last observed snapshot while one worker recalculates, explicitly labels that state and retains the old snapshot if calculation fails. A measured compressed production response was about 0.1 seconds instead of a baseline request exceeding 90 seconds.
- Source/collector details are collapsed, empty stock-group tables are hidden, published-index rotation is optional, and obsolete command-search wording is removed. Essential source dates, missing evidence and provisional score labels remain visible.
- Current stock-screen market caps use verified consolidated Screener overviews only. Missing caps remain unavailable. Original Yahoo cache and archived DVMG/source evidence are preserved. Stage prices, stages and technical fields did not change during the market-cap migration.

## Verification evidence

Run `npm test`, `npm run build` and the Python test suite in the README. Dataset integrity: `python3 scripts/audit_app_data.py`. Shared India/Top-Down parity: `python3 scripts/audit_top_down_nse_sync.py` in the configured Python environment.

Reports are in `research/app-audit/`; shared membership/273 confirmed coordinate checks are in `research/top-down/nse-shared-parity-2026-12-14.json`. Dependency audit returned zero published npm vulnerabilities at the audit time. This is not a penetration test or a guarantee of defect-free software.

## Gaps before charging customers

| Required capability | Actual state / launch consequence |
|---|---|
| Accounts and customer isolation | No authentication or per-customer storage. Saved stocks and provider operations are global local state. Must be replaced before multiple customers access the service. |
| Subscription billing | No checkout, verified payment webhooks, entitlement enforcement, cancellation/refund workflow or invoices. Prices have not been configured or published. |
| Commercial data permissions | Provider terms and redistribution rights have not been verified for a paid service. Free access does not establish commercial redistribution permission. |
| Hosting and operations | No public deployment, TLS/domain setup, managed data ingestion, monitored uptime, restore-tested backups, incident handling or capacity/load testing. Local Python HTTP delivery is a verification target, not the public production hosting design. |
| Reliable scheduled data | Refresh is on demand. Some macro series are stale; some prices, classifications, volumes and Screener fundamentals/caps are missing. These remain visibly unavailable, not estimated. Provider sign-in/cooldowns still require operator handling. |
| Research/product claims | DVMG remains provisional and bounded; no backtests were requested. Do not market scores or technical setups as certified returns, investment-success probabilities or all-market coverage. Customer support, terms and privacy documentation require completion for the actual operating model. |

The next implementation phase should build accounts/isolation and operator-only ingestion first, then subscription entitlements and payment integration in test mode, then managed deployment and commercial source permissions. Publishing, payments, provider agreements and paid infrastructure require concrete review before activation. No public service or subscription was created during this audit.

## Run the compiled app locally

```sh
npm run build
npm run serve
```

Open http://127.0.0.1:8802/ (set `RRG_APP_PORT` to choose another local port). The production server owns its API; a separate development API/Vite process is not needed. Source refreshes do not rebuild bundled fallback assets automatically: rebuild before distributing a new release. Deploy releases atomically and retain prior hashed assets while old browser sessions are open; recovery UI handles a missing old module by asking for reload.
