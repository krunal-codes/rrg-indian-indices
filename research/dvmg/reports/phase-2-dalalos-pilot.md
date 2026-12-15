# Phase 2 — authenticated DalalOS pilot

Checked December 10, 2026 (India). Phase 2 remains partially accepted; no scoring or Phase 3 expansion.

## Connection and bounded scope

The installed MCP connection returned a successful ping. This follow-up made five read-only calls:
refresh health, one consolidated annual period each for TCS and Bajaj Finance, a KEI disclosure search,
and a KEI results-document listing for August 1–5, 2026. No API key was requested, copied or created.
No subscription or provider payment was made. The two financial responses each report one credit;
the empty document listing reports zero. Other responses do not expose a measured credit charge,
so total credit consumption is not certified.

The refresh response says `status=ok`, with no stale/stuck jobs or warnings, but separately labels
the quotes dataset `degraded`. This is background-job health, not proof that every company or value
is fresh. Both requested financial responses identify FY26 ending March 31, 2026, `stale=false`,
and December 10 cache/source-check dates. The saved payloads retain these distinctions.

## Financial comparison

The offline audit compares explicitly selected monetary fields with our previously reviewed
consolidated filing facts, converting vendor INR to INR crore using Decimal arithmetic.
Sixteen comparisons yield fifteen exact matches and one unresolved difference.

| Case | Result |
| --- | --- |
| TCS: revenue, total income, group/parent/NCI PAT, PBT, assets and CFO | Eight exact matches |
| Bajaj Finance: total income, interest income, group/parent/NCI PAT, assets and CFO | Seven exact matches |
| Bajaj Finance PBT | Vendor ₹25,800.19 crore; reviewed annual statement ₹25,816.65 crore; vendor minus reviewed = −₹16.46 crore |

The PBT difference is quarantined. The response defines its PBT field as before associates, but
does not provide an associates bridge for this NBFC period. A definition difference is possible;
it is not established as the explanation. Do not substitute this value into research PBT/tax identities.

The response calls Bajaj's ₹81,989.50 crore line `total_revenue`, but defines it as total income.
It matches our total-income fact, not the ₹81,982.38 crore revenue-from-operations fact.
Reported basic/diluted EPS are ₹30.60/₹30.51; these agree with the amounts previously read from
the annual statement, while the earlier Screener ₹30.56 discrepancy remains unresolved.

Vendor `stockholders_equity` is defined as parent equity, whereas our reviewed `total_equity`
includes NCI. Those fields were deliberately excluded from direct equality comparisons. For example,
TCS parent equity is ₹107,240 crore versus reviewed total equity ₹108,478 crore. No missing NCI
equity value is fabricated. NBFC cash flow is not treated as an industrial cash-conversion quality score.

## Publication and version evidence

Both financial responses provide source XBRL URLs and exchange `filed_at` timestamps. Their own
`document_check` is `not_confirmed` (`quarterly_results_only`), and their first-available timestamps
are October 21, 2026, with route `seeded` and `latency_trusted=false`. These are distinct from the
April filing timestamps. Neither validates first-publication bytes or a complete revision history.
All compared facts therefore remain non-PIT. Growth, book-value and other returned histories are
outside this one-period comparison and have not been certified or imported.

The KEI search returned zero matches for “revised inadvertently” in the narrow results window.
It scanned one indexed chunk in that window. The document listing also returned zero results
documents, while its type counts show other announcements in the window. These are coverage gaps,
not evidence that KEI had no revision: the earlier NSE metadata already documents one. The exposed
MCP tool inventory has no financial-versions endpoint; no REST key or broad paid history was used.

## Evidence and validation

- Full returned data payloads: `pilot-dalalos/` (provider envelopes, source links and cautions retained).
- Reproducible offline comparison: `python3 scripts/audit_dvmg_dalalos.py`.
- Comparison output: `pilot-dalalos/crosscheck.json`, with SHA-256 of both financial snapshots.
- Existing issuer facts and original files remain unchanged. The comparison does not certify the
  rest of either financial response, general provider accuracy, history completeness or data-use rights.
- Validation: offline comparison passed; six saved JSON reports parse; 140 Python tests passed
  (271 existing pandas warnings), 41 JS/TS tests passed, production build passed, tracked diff
  whitespace check passed. The first sandboxed JS run blocked localhost binding/file watching;
  the rerun with those permissions passed all checks.
- Browser: the existing Chrome app at `http://127.0.0.1:5181/dashboard` renders the RRG controls,
  chart container and populated index/sector tables. This observation does not establish the
  origin of its serving checkout or resolve the earlier separate in-app preview issue. No UI changed.

The next Phase 2 work remains exact numerical revision lineage, historical universe reconciliation
and the recovered DHFL FY2020 archive review. DHFL's preserved archive has not yet been promoted
to curated financial facts. Production integration and historical scores remain pending.
