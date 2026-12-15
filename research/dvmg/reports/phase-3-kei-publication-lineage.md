# Phase 3 KEI publication-lineage check

December 11, 2026 (India). Completed a bounded timing/provenance review of the
already-preserved KEI original/revised standalone XML pair. The result supports
current reproducibility, **not original-vintage certification**.

## Fresh observations

Made one exact one-day NSE metadata request for August 3, 2026, recaptured both
metadata-linked XML URLs and made one bounded Internet Archive index query.
Original attempts and prior bytes remain unchanged. Current response headers
were restricted to Date, Last-Modified, ETag, Content-Type and Content-Length.
No credentials, cookies or other account headers were captured.

| Evidence | Original-labelled 181927 | Revision-labelled 181957 |
|---|---|---|
| Metadata creation/broadcast claim, India | 20:48:35 / 20:48:35 | 22:20:25 / missing |
| Metadata fields compared with prior capture | Match | Match |
| Current XML hash compared with prior capture | Match | Match |
| Server's current Last-Modified claim, India | 20:48:40 | 22:20:30 |
| Difference from metadata candidate clock | +5 seconds | +5 seconds |
| Literal XML filename clock | 08:48:35, unzoned | 10:20:24, unzoned |
| Literal HTML filename clock | 20:48:35, unzoned | 22:20:25, unzoned |

All displayed event clocks above refer to August 3, 2026 as claimed by the
metadata, header or filename—not as independently certified publication times.
The metadata JSON retains the raw fields and standalone scope; the separately
returned consolidated filing is not substituted into this pair.

The two [original-labelled](https://nsearchives.nseindia.in/corporate/xbrl/INTEGRATED_FILING_INDAS_1707263_03082026084835_WEB.xml)
and [revision-labelled](https://nsearchives.nseindia.in/corporate/xbrl/INTEGRATED_FILING_INDAS_1707294_03082026102024_WEB.xml)
objects still match their earlier December 11 SHA-256 hashes. This verifies
stability between the two local captures, not which bytes were served in August.
The earlier 150-fact snapshots and two-field numerical difference remain intact;
no revision facts or financial values were overwritten.

The current HTTP ETags have the `W/` prefix. Neither those validators nor server
modification claims independently attest historical first availability. The XML
filename diagnostics differ from metadata by 12 hours, and by one additional
second for the revision. Their time format/timezone is not certified, so no
AM/PM correction or inferred publication time is applied. HTML filename agreement
also does not prove historical byte identity.

## Scoped archive result

The single CDX query covered only the exact original-labelled `.in` XML URL,
August 3–4, 2026, with at most two index results. It returned an empty JSON list.
That is a negative result for this query only. The revised URL, alternate hosts,
HTML renderings, attached PDFs and other archives were not comprehensively
searched. No archive capture bytes were retrieved or verified. It is not proof
that no contemporary capture exists elsewhere.

Both lineage observations therefore retain two explicit requirements:

1. An independently verifiable contemporary exact-byte availability witness.
2. Evidence addressing completeness of the intervening version chain.

Exchange metadata timestamps, original/revision labels, file naming, current
cache headers, repeated hashes and an empty archive query do not satisfy those
requirements alone. No historical trading-start timestamp is inferred from the
evening metadata claims. The schema still prohibits financial publication
certification; all original-vintage queries remain empty.

## Admission and checks

Added two `publication_lineage_observation` event records and one explicit
evidence issue. Prior financial, price, revision and identity records are retained
unchanged. The issue records an unverified witness/chain, without claiming
publication never occurred. No new revision relationship or replacement values
were inferred from the recapture.

First admission: `2026-12-11T07:49:29.792373Z` (13:19:29 India). Availability is
the conservative local admission/review/source clock, without backdating to
metadata or HTTP dates. The consolidated current-store command now reconstructs
and replays **six** reviewed batches, checks prior-row preservation and verifies
the publication view cannot authorize historical backtests.

```sh
python3 scripts/dvmg_publication_lineage.py query --as-of now
python3 scripts/check_dvmg_phase3.py
```

- [Current exchange recaptures and allowed headers](phase-3/kei-publication/recapture-manifest.json)
- [Scoped archive query and preserved empty response](phase-3/kei-publication/archive-attempt.json)
- [Reviewed assessment batch](phase-3/kei-publication/batch.json)
- [First admission and backup](phase-3/kei-publication/import-validation.json)
- [Updated six-batch consolidated checks](phase-3/coverage-ledger/checks.json)
- [Updated acquisition-gap list](phase-3/coverage-ledger/acquisition-gaps.json)

The ledger explicitly records this completed bounded probe as insufficient and
requires a new witness before repeating the same queries. Earlier stage reports
retain their original baselines. The current store has 34 events, five issues,
172 financial observations, 300 revision facts, two membership snapshots and two
price observations; 139 sources, 116 artifacts and 529 security references.
Four issues remain unresolved; one earlier source gap has recovery evidence.

Logical digest:
`36da2dd4c6bfcd05e3236440420048dbf957c39c12981240ba9960d4f10f8c36`.
Pre-admission backup:
`data/dvmg/backups/evidence-before-publication-2026-12-11T074929722528Z.sqlite`.
Preserve raw inputs, frozen artifacts, snapshot and backups together.

## Validation and next work

Three new synthetic lineage tests cover missing broadcast, wrong/duplicate metadata
identity, unzoned filenames, explicit HTTP timezones, byte changes and refusal to
certify from headers/index rows. A report-writing scope error was found by the
consolidated run and corrected, with a new end-to-end coverage-writer regression.
**216 Python tests passed** (271 existing pandas warnings), **41 JS/TS tests
passed**, production build passed. Final lineage tests, six-batch reconstruction,
fresh rebuild/replays, ledger output and acquisition-status checks passed.

Browser inspection of the exact one-day exchange metadata response succeeded.
No frontend code or production price/financial cache changed. Four public requests,
zero DalalOS calls, no payment/subscription change and no dependencies.

Phase 3 remains incomplete and Phase 4 is unstarted. Next useful work is one
bounded, explicitly based multi-period financial window for an already reviewed
issuer, while retaining the publication gap. Do not repeat the same unsuccessful
archive scope or promote repeated current captures into historical certification.
