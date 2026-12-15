# Phase 3 bounded session-window coverage

December 11, 2026 (India). Extended VAML's original-source identity evidence to
every planned session from June 15 through June 30, without extending historical
publication certification or calculating scores.

## Calendar and coverage

Preserved and visually reviewed the relevant page of the official
[NSE CM holiday circular](https://nsearchives.nseindia.com/content/circulars/CMTR71775.pdf).
It declares June 26 a holiday. The [equities weekday policy](https://www.nseindia.in/resources/exchange-communication-holidays)
was checked in the browser. The holiday page's dynamic table did not populate
there; the preserved circular supplies the holiday evidence.

The explicit review plan has 16 calendar dates: **11 planned sessions**, four
weekend dates and one declared holiday. This is a bounded weekday/holiday plan,
not certification that every exceptional opening or calendar amendment has been
independently excluded. Holiday/weekend dates are not counted as missing files.
If a received daily file contradicts a planned closure, the view reports a
calendar conflict rather than silently discarding the evidence.

Reused the three existing in-window daily files and downloaded the other eight
exact original NSE CM UDiFF files. All 11 received files pass the existing
date/header/member, symbol/ISIN, instrument and series checks. Their VAML rows
show BE on the ten planned sessions through June 29 and EQ on June 30. The
bounded reviewed-plan coverage is therefore **11/11**.

| Dates | Classification | Original row coverage |
|---|---|---|
| June 15–19 | Five planned sessions | BE on each date |
| June 20–21 | Weekend | Not required by the reviewed plan |
| June 22–25 | Four planned sessions | BE on each date |
| June 26 | Declared holiday | Not required by the reviewed plan |
| June 27–28 | Weekend | Not required by the reviewed plan |
| June 29 | Planned session | BE |
| June 30 | Planned session | EQ |

No daily row, quote, volume, missing value or earlier identity was synthesized.
Each actual date still requires its own original evidence; coverage is not
filled by interpolation. No calls were made for holiday/weekend files.

## Narrow local reconciliation

Added a resolver requiring an explicit date, symbol, ISIN, requested series and
aware knowledge cutoff. It permits a match only when a verified exact-session
observation is available at that cutoff, has the requested identity/series and
has no conflicting evidence. It returns the supporting observation keys.

For example, June 30 plus VAML/INE1CDF01017/EQ resolves for local evidence
reconciliation; the same request for BE remains unresolved. Holiday/weekend
dates, an unobserved July 1, wrong ISIN/symbol and unavailable cutoffs do not
receive permission. The resolver never changes the requested series to make a
match. Previously observed dates retain their original clocks.

This result supports local reconciliation only. Every response keeps historical
backtest and executable-fill permissions false. The window view also withholds
continuous validity certification: complete coverage of this review plan is not
first-publication proof, full identity history, settlement eligibility or
predecessor/post-demerger business continuity. VAML remains excluded from numeric
financial admission. Zero financial facts have original-publication certification.

## Store admission and commands

Imported nine append-only event observations: one bounded calendar scope and
eight new exact-session records. First admission was
`2026-12-11T05:19:47.682139Z` (10:49:47 India). The new calendar and daily records
are unavailable one microsecond before that cutoff. Existing daily observations
and all other previous rows remain unchanged.

Current store has 26 events, three evidence issues, 172 financial observations,
300 XML revision facts, two membership snapshots and two price observations.
There are 123 sources, 105 artifacts and 529 security references. No new prices,
financials or security mappings were created. Logical digest:
`4061d173e1d3942f0bc827ae32654dfaa349fe11d2b465284efa30765df2e893`.

Pre-admission backup:
`data/dvmg/backups/evidence-before-window-2026-12-11T051947618703Z.sqlite`.
Preserve raw originals, frozen artifacts, snapshots and backups together.

```sh
python3 scripts/dvmg_session_window.py query --as-of now
python3 scripts/dvmg_session_window.py resolve --as-of now --session-date 2026-06-30 --symbol VAML --isin INE1CDF01017 --series EQ
python3 scripts/audit_dvmg_window.py
```

The collector refuses automatic replay of saved attempts and stops on access or
quota HTTP errors. `prepare` preserves a fixed review batch; `import` verifies
sources again, backs up the database and admits transactionally. Replay remains
idempotent and preserves the first admission report.

- [Calendar retrieval](phase-3/session-window/calendar-retrieval.json)
- [Eight daily retrievals](phase-3/session-window/daily-retrieval.json)
- [Reviewed batch](phase-3/session-window/batch.json)
- [First import](phase-3/session-window/import-validation.json)
- [Current-store audit and date-level coverage](phase-3/session-window/store-validation.json)

## Verification and remaining work

Three synthetic-fixture tests cover holiday/weekend/special-open classification,
bounded calendars, missing sessions, unexpected closed-day evidence, knowledge
cutoffs and exact local identity matching without series substitution. **205
Python tests passed** (271 existing pandas warnings), **41 JS/TS tests passed**,
production build passed. Final focused tests and positive/negative CLI resolver
checks passed. Actual dry run, live import, source hashes, prior-row retention,
cutoff checks, fresh rebuild and replay passed. Browser weekday-policy check and
local calendar rendering completed; no frontend code or localhost visual-pass
claim was introduced.

Nine public downloads succeeded (calendar plus eight daily files), with no new
DalalOS calls, payments, subscription changes or dependencies. Earlier candidate
vendor responses remain separate from original exchange evidence.

Next within Phase 3: apply these bounded identity checks to another transition
or removed issuer, and investigate original-byte publication lineage independently.
The full Nifty 100/500/750 history, uniform financial windows and survivorship
coverage remain incomplete. No Phase 4 features or scoring have started.
