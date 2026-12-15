# Phase 3 recovered listing and exact-session evidence

December 11, 2026 (India). Recovered VAML's original listing notice and checked
four original NSE daily files. This resolves the specific missing-document gap
from the previous increment without certifying unsampled dates or historical
publication times.

## Original listing recovered

The discovery page links to an official [NSE ZIP archive](https://nsearchives.nseindia.com/content/circulars/CML74659.zip),
not a standalone PDF. The earlier PDF URL's 404 remains a correct observation.
The ZIP contains `CML74659.pdf` and a separate shareholding document. The listing
PDF was preserved independently, its bytes verified against the exact ZIP member,
and all three relevant pages rendered and visually reviewed. The shareholding
document is retained as unreviewed raw evidence and was not admitted.

The listing notice names VAML, ISIN INE1CDF01017 and BE series, with admission
effective June 15, 2026. Its annexure now provides a direct exchange statement
of the ISIN and initial series, strengthening the earlier issuer-only listing
assertion. The notice also describes demerger-related cancellation of the
previous capital; this does not justify splicing the earlier shell's financials
to the subsequent operating business.

The [discovery link](https://noticeblue.com/circulars/c34dd473-37dd-409f-aa23-f5d0380c059e)
was checked in the browser. Its summary was used to find the original file, not
as the authority for admitted identity values. Those values come from the
preserved original exchange PDF.

## Exact daily observations

NSE's [reports page](https://www.nseindia.com/all-reports) identifies the CM UDiFF
common final bhavcopy as the successor to the older daily format. Retrieved four
dated official ZIPs and validated the expected single CSV member, unique required
headers, all received rows' trading/business dates, and target symbol/ISIN,
market, instrument type and series. Ambiguous or conflicting target rows fail
closed. No first-match symbol selection, stale carry-forward or debt substitution.

| Session | VAML in received CM file | ISIN | Observed series |
|---|---|---|---|
| June 12, 2026 | No row | No matching row | Unavailable |
| June 15, 2026 | One row with trades reported | INE1CDF01017 | BE |
| June 29, 2026 | One row with trades reported | INE1CDF01017 | BE |
| June 30, 2026 | One row with trades reported | INE1CDF01017 | EQ |

The sampled boundary rows corroborate the previously preserved June 30 transfer
announcement. June 12 is explicitly absence **within the received CM file**,
without claiming absence from every exchange, market segment or document.
Unsampled June 16 remains unavailable in this original-source session view,
even though the earlier separate vendor response included that date. No implied
daily coverage or interpolation was created.

The admitted payloads contain identity, source member/line reference, full-row
hash and a trades-reported boolean, without quote amounts, volume exports or
executable fills. Raw full daily files remain ignored local evidence. No price
observations or production series were added.

## Admission and query behaviour

Six append-only event observations were added: one exchange listing claim, four
exact-session observations and one evidence-recovery record. The recovery links
to the earlier missing-source issue, which is preserved unchanged. Existing
claims are not rewritten, and their original knowledge clocks are retained.

The exact-session view exposes evidence status separately from security presence.
Conflicting rows yield no selected series. It always returns no certified
continuous interval, no permission for historical joins and no executable fill.
Agreement on sampled dates cannot establish every intervening day, completeness
of identity history, public availability of these bytes in June or continuity
to the predecessor business.

First admission: `2026-12-11T05:10:43.510331Z` (10:40:43 India). All new records
are hidden at a cutoff one microsecond earlier. Original-vintage mode remains
empty. All previous rows remain unchanged; financial observations stay at 172,
price observations at two and security references at 529. Current event count is
17, with three evidence issues, 113 sources and 95 artifacts.

Logical digest:
`676da5768499a3115bb44d9a3733fe9e7f77f1b45e7e8ce780ab43964059bcc6`.
Pre-admission backup:
`data/dvmg/backups/evidence-before-sessions-2026-12-11T051043446143Z.sqlite`.
Keep raw originals, frozen evidence, snapshot and backups together.

## Reproduction and verification

```sh
python3 scripts/dvmg_series_sessions.py query --as-of now --session-date 2026-06-30
python3 scripts/audit_dvmg_sessions.py
```

- [Download attempts and exact official URLs](phase-3/series-sessions/retrieval-manifest.json)
- [Extracted-member lineage](phase-3/series-sessions/listing-member-manifest.json)
- [Reviewed batch](phase-3/series-sessions/batch.json)
- [First admission and backup](phase-3/series-sessions/import-validation.json)
- [Current-store validation](phase-3/series-sessions/store-validation.json)

Four synthetic-fixture tests cover exact row/absence handling, empty or wrong
files, conflicting identities, non-equity instruments, duplicate rows, invalid
counts, listing identity, knowledge cutoffs and no interpolation. **202 Python
tests passed** (271 existing pandas warnings), **41 JS/TS tests passed**, production
build passed. Final four focused tests passed after the explicit security-presence
output was added. Actual dry run, live import, source hashes, row retention,
cutoffs, fresh rebuild and idempotent replay passed. Browser discovery-link check
succeeded; PDF content was verified through local rendering. No frontend code
changed and no new localhost visual-pass claim is made.

Five public downloads succeeded; no new DalalOS calls, payment, subscription
change or dependency. Earlier stale vendor evidence remains candidate-only.
No historical publication certification or Phase 4 work was introduced.

Next within Phase 3: define narrowly scoped use of original session identity
observations while preserving the separate knowledge cutoff, then extend a
bounded contiguous session window with an explicit exchange calendar. Publication
lineage and predecessor/post-demerger financial comparability remain independent
gaps; sampled series confirmation does not resolve them.
