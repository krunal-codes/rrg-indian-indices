# SBI, Kotak and Axis primary source review

December 12, 2026 (India). Research staging only; no production admission.

Three official FY2025 documents are frozen under `data/dvmg/current/nifty500/next-bank-review/`, outside the active input manifest. Full PDF pages SBI291–292, Kotak22/33 and Axis453–454 were rendered and visually inspected. The offline audit reconstructs native text exactly, verifies PDF/text/render/retrieval hashes and exact page guards, checks current ISIN and feature accounting scope, and verifies the active snapshot, every active input and historical database remain unchanged.

| Bank | Matching consolidated review | Finding | Admission requirement |
|---|---|---|---|
| SBI | PDF292 (printed290), context291 | Explicit FY2025/FY2024 investment income/profit non-comparability; insurance exceptions; prior transition impact not ascertainable | Strict parsing of exact ordinal day-first date; latest FY2026 comparison and perimeter review |
| Kotak | PDF22, consolidated notes8/10 | Explicit prior-period non-comparability, insurance exceptions and subsidiary-to-associate divestment | Clean primary date or separately reproducible pinned OCR; latest FY2026 comparison and exceptional profit/perimeter review |
| Axis | PDF454, section4; consolidated scope453 | Explicit previous-year non-comparability; subsidiary/associate qualifications | Strict parsing of exact day-first date; latest FY2026 comparison and perimeter review |

Kotak PDF33 was reviewed and rejected for consolidated application: note13 identifies that section as standalone results. Mentioning consolidated results elsewhere on the page does not establish consolidated scope. Native date extraction on the accepted page contains letter-I/ordinal and split-word artifacts; no correction is silently substituted.

For each bank, the current NII acceleration, PAT acceleration and NII consistency observations cross FY2024/FY2025. These are prospective exclusion candidates, not admitted changes. The FY2025 notes alone do not certify the latest FY2026/FY2025 comparison. No reserve amount was converted into a normalized series, no provider history was merged, and no original publication clock was inferred.

Repeat: `python3 scripts/audit_dvmg_bank_review_staging.py`. Exact source URLs, hashes, page guards, unresolved admission requirements and current feature-window diagnostics are recorded in `current-next-bank-source-review.json` and the staged `review.json`.

Acceptance: 565 Python tests, 41 JavaScript/TypeScript tests, production build and staged offline reconstruction passed. Browser refreshed current-0.11, checked ICICI Growth unavailable at0% with annual exclusion source page16 and retained reported observations, then restored the full500 market-cap-descending view; no console errors. These checks do not admit the three staged reviews. Historical database digest remains `70c94db900f43de8db9fd20a54c5cafb8225b1d9f1499412e2cae6df2deca603`.

Next: resolve official FY2026 consolidated filings for these banks, inspect complete comparison/perimeter notes, then implement narrowly tested exact date support or separately pinned OCR before a new versioned admission. Preserve current-0.11 and all prior claims/source bytes.
