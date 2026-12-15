# Phase 3 exchange-source verification

December 11, 2026 (India). Completed the bounded follow-up to the
[ten-company filing sample](phase-3-filing-sample.md). This increment stays in
Phase 3 and introduces no scores, financial features or production data changes.

## Recovered coverage

One DalalOS retry for UNITDSPR succeeded with the exact requested ISIN and one
consolidated FY2026 period. The earlier failed envelope is retained unchanged.
The ten-company sample now has a returned period for every security: eight
consolidated and two separately requested standalone. Historical first-publication
availability remains uncertified for all of them.

Retrieved the eight remaining exact source URLs returned by DalalOS, with no
guessed URL variants. All eight downloads succeeded. Together with the previous
BSE and VAML originals, source files are preserved for all ten sample companies.
Source identity checks now cover all ten; this does not establish historical
identifier validity intervals or first-publication byte identity.

## Restricted numerical comparison

Added an offline comparator for seven selected fields: revenue from operations,
group net profit, owners' net profit, assets, liabilities, owners' equity and
operating cash flow. It checks exact annual duration or closing instant, source
entity and monetary unit. RECLTD's NBFC XML is parsed separately from HTML
inline filings, without treating NBFC revenue or leverage as manufacturing metrics.

| Company | Basis | Exact matches | Unavailable comparisons |
|---|---|---:|---:|
| POWERINDIA | Standalone | 6 | 1 |
| POLYCAB | Consolidated | 7 | 0 |
| IDEA | Consolidated | 6 | 1 |
| INDHOTEL | Consolidated | 7 | 0 |
| LODHA | Consolidated | 7 | 0 |
| RECLTD | Consolidated / NBFC | 6 | 1 |
| SHREECEM | Consolidated | 7 | 0 |
| UNITDSPR | Consolidated | 7 | 0 |
| Total for this increment | | **53** | **3** |

No compared pair differs. POWERINDIA and IDEA do not supply the selected owners'
profit fact/field in these files/responses. RECLTD's primary revenue-from-operations
fact has no value in the exact requested vendor field. Each remains unavailable;
group profit, total income or another revenue field is not substituted.
The prior BSE check adds seven exact pairs, for 60 total across the two increments.
VAML remains an identity/scope review only, without numerical comparison.

Inline handling is deliberately restricted to the observed 2020 Indian dot-decimal
transform and literal decimals, explicit signs and scales. Namespace rebinding,
unsupported formats, nil/continued numeric facts, duplicate audited facts and
ambiguous contexts fail closed. Missing primary/provider facts remain missing.
Repeated unselected concepts outside the seven selected fields are not validated
or imported. This is not a general XBRL processor or taxonomy validation.

## Material scope limits

Browser review of the [original UNITDSPR filing](https://www.bseindia.com/XBRLFILES/IFIndasDuplicateUploadDocument/Integrated_Finance_Ind_As_532432_1452026212756_IFIndAs.html)
confirmed the identity, consolidated basis, year-to-date column and reported
units. Its notes distinguish reported revenue including excise duty from segment
revenue on a net basis. Those notes and explicit gross/net comparability flags
are preserved; exact numerical agreement does not establish common revenue
definitions across companies. No normalized revenue is computed here.

The previous VAML pre-demerger/no-operation flags remain in force. No parent
history is spliced, and no pre-listing trade prices are inferred. A working
current exchange URL and vendor `filed_at` are not historical publication proof.

## Reproduction and validation

```sh
python3 scripts/audit_dvmg_exchange_sample.py
```

- [Detailed comparisons and source hashes](phase-3/filing-verification/validation.json)
- [UNITDSPR retry capture manifest](phase-3/filing-verification/capture-manifest.json)
- [Eight-source retrieval manifest](phase-3/filing-verification/primary-retrieval.json)

`collect_dvmg_filing_sources.py --collect` performed the bounded downloads. It
refuses to overwrite the existing attempt manifest or automatically retry, and
stops on HTTP 401/403/429. Use the offline audit to reproduce the results without
new provider/network calls. Raw originals remain ignored local data and must be
backed up with the manifests. Previous reports and failed attempts are preserved.

Eleven new synthetic test cases cover Indian grouping, negative scaling, zero,
unsupported formats, nil/continuation, quarter/annual separation, missing facts,
units, duplicates and namespace rebinding. Validation: **190 Python tests passed**
(271 existing pandas warnings), **41 JS/TS tests passed**, production build passed.
Final offline audit and focused tests passed after adding source-scope notes.
Browser source review succeeded; prior localhost preview remains a separate
unresolved limitation, with no frontend changes in this increment.

One DalalOS call and eight public downloads; no provider payment, subscription
change or dependency addition. Total credit consumption is not fully measured.
The evidence database digest remains
`a0f0418553ec178759d99593a9e6523ac9ab9495565dc157325452a63334d062`.
Zero financial facts were admitted; source matches alone do not satisfy the
remaining financial scope and historical publication checks.

Next within Phase 3: define reviewed admission records for the verified facts,
with explicit revenue definitions, per-source observation times, unavailable
fields and independent accounting scope. Preserve VAML's exception separately.
Then establish historical identity validity intervals and publication/version
lineage before extending periods or universe breadth. Phase 4 remains unstarted.
