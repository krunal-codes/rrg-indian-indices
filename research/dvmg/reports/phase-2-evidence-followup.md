# Phase 2 — Membership, revision and corporate-action follow-up

December 10, 2026 (India). This extends the [first pilot findings](phase-2-pilot-findings.md).
It remains Phase 2. No historical database expansion, scores, candidate weights or backtest has started.
Provider payments remain ₹0; no DalalOS request was made.

## Dated membership anchor

Preserved the [Axis Nifty 500 scheme document](https://www.axismf.com/1/5/464/2243/4299/SID_Axis_Nifty_500_Index_Fund_437d159f9f.pdf).
Its table is explicitly an index-constituent table as of September 30, 2026, rather than the fund's holdings.
The offline parser extracted 500 distinct identifiers on PDF pages 38–48. Reported weights sum to 100.02%,
consistent with two-decimal rounding; they are retained, never replaced with equal weights. Header and sample
pages were rendered and checked; the 500 individual rows have not all been visually reviewed.

All 500 map by exact ISIN to the current local file. That file has one additional security, HEGRAPHITE;
this is a difference between dates, not proof the current file is erroneous. Wrapped security names remain raw
fragments; current mapped names/symbols are separately labelled. The anchor includes REITs, whose financial
features require explicit applicability decisions. Document publication time is unverified: the September
as-of label alone does not make it usable as information available in September.

Evidence: [preserved-source manifest](pilot-followup/artifact-manifest.json),
[500-row anchor and current-file reconciliation](pilot-followup/membership-anchor.json).

The [official August 10 change notice](https://niftyindices.com/Press_Release/ind_prs10082026.pdf)
announces 27 additions and 27 removals, effective September 30 after September 29 close. All 27 additions
map into the dated anchor; all 27 removals are absent. This is stronger than the previously inspected
third-party eight-change summary. BBOX is the official Black Box symbol in this notice.
The [saved consistency check](pilot-followup/membership-change-reconciliation.json) does not construct an
unobserved pre-change universe. The official notice was read with the web tool; its local PDF download timed
out, so no raw hash is asserted. A second independently dated pre-change anchor and any intervening notices
are still required to validate the whole transition.

## Corporate action and cache price basis

Preserved the [NSE Tata Steel split circular](https://archives.nseindia.com/content/circulars/FAOP53104.pdf)
and original exchange bhavcopies for July 27/28, 2022. The circular states ten new shares per old share,
ex-date July 28 and record date July 29; the source page was visually checked. Bhavcopy rows are selected by
exact TATASTEEL/EQ, with their original identifiers retained.

| Observation | July 27 | July 28 |
|---|---:|---:|
| Exchange as-traded close | ₹959.40 | ₹100.35 |
| Local cache named `unadj`, rounded for display | ₹95.94 | ₹100.35 |
| Local adjusted cache, rounded for display | ₹87.20 | ₹91.21 |

The local `unadj` history is **already split-adjusted for this event**. Its pre-event value matches the original
close divided by ten; the post-event close matches directly, within floating-point precision. The correctly
split-reconciled one-session price return is approximately +4.596623%. Applying ten again to that cache
would double-count the split. Conversely, dividing the two exchange as-traded closes without accounting for
the extra shares would falsely show a large loss.

This validates one event's price basis, not dividends, all corporate actions, EPS/share history, the adjusted
cache's full methodology, or total returns. Both original bhavcopies carry INE081A01012; the current local
identifier differs. The audit preserves this observation without assuming the precise historical identifier
transition. Existing production caches and screeners were not rewritten.

Evidence: [split circular provenance](pilot-followup/corporate-action-source.json),
[original bhavcopy rows/hashes](pilot-followup/bhavcopy-sample.json),
[reproducible reconciliation](pilot-followup/split-reconciliation.json).

## DHFL terminal-outcome evidence

Preserved the [September 20, 2023 SEBI order](https://www.sebi.gov.in/sebi_data/attachdocs/sep-2023/1695275192533.pdf).
Pages 75–76 contain the regulator's own discussion and finding that the old equity was extinguished, rather
than only an earlier proposed plan or a party's submission. Those pages and the dated signature page 82 were
rendered and checked. This strengthens the outcome evidence. Exact implementation/settlement timing and
terminal cash remain unavailable in our structured record. Later knowledge is not backdated into a 2021
signal; no successor price history is linked to old DHFL equity.

Evidence: [terminal-outcome review](pilot-followup/terminal-outcome-review.json),
[download manifest](pilot-followup/followup-manifest.json).

## KEI revision check

The official archive's `.com` pages for standalone sequences
[181927](https://nsearchives.nseindia.com/corporate/ixbrl/INTEGRATED_FILING_INDAS_181927_03082026204835_iXBRL_WEB.html)
and [181957](https://nsearchives.nseindia.com/corporate/ixbrl/INTEGRATED_FILING_INDAS_181957_03082026222025_iXBRL_WEB.html)
were readable in both the web reader and browser. Their currently displayed June-quarter revenue and profit
headline fields agree. Other fields were not exhaustively compared. Matching headlines do not disprove the
exchange revision remark, identify the corrected fields, or prove that the original URL still exposes its
first-publication contents. Both local HTML downloads timed out. Raw XML remains unavailable.

[Display observations](pilot-followup/revision-observations.json) are separate from preserved source bytes.
The original/revised numerical chain is still unverified. All 37 previously curated PDF facts remain explicitly
non-PIT; none was promoted based on these display observations.

## Acceptance and next work

| Item | New result | Remaining gap |
|---|---|---|
| Dated full membership anchor | 500 identifiers and reported weights preserved | Exact publication time and independent pre-change anchor |
| Membership changes | 27 additions/removals consistent with post-anchor | Full adjacent transition, historical alias proof and raw notice preservation |
| Corporate-action sample | Split and original closes reconciled; cache basis diagnosed | Broader distributions, share/EPS adjustments and multi-event history |
| Delisted outcome | Completed old-equity extinguishment supported by later regulator finding | Contemporary timing and terminal settlement |
| Filing revision | Current original/revised URL headlines checked | Immutable original/revised bytes and complete numerical differences |

Continue Phase 2 with original version-chain recovery and missing issuer/accounting-class coverage. The
membership anchor makes a bounded Nifty-universe experiment feasible, but cannot justify continuous
historical membership or a five-year point-in-time financial dataset. Phase 3 remains behind the phase gate.

## Reproduction and validation

Offline, from the repository root, with Poppler installed and the ignored raw originals retained:

```sh
python3 scripts/audit_dvmg_membership.py
python3 scripts/audit_dvmg_corporate_action.py
uv run --with-requirements requirements-api.txt --with pytest pytest -q
node --test tests/*.test.mjs
node --experimental-strip-types --test tests/*.test.ts
npm run build
```

The audits check manifest hashes before extracting/reconciling. Membership parsing rejects incomplete,
duplicate or malformed identifier rows and ambiguous present-day mappings. Corporate-action reconciliation
re-reads original zipped rows, requires both adjacent dates, checks source/cache hashes and compares price
bases without filling observations. Tests cover these failure boundaries and prevent accidental double
adjustment. This is research code, not a generic corporate-action return engine.

138 Python tests, 41 JS/TS tests and production build passed; 271 existing pandas warnings remain. Browser
verified both KEI archive displays. No production UI code changed; the earlier local preview issue remains
unresolved. Five additional source files were preserved (three PDFs and two ZIPs); three local downloads timed
out. Prior-run manifests and artifacts remain intact. No source failure was bypassed.
