# Empty NSE categories: constituent verification

Checked December 15, 2026. **No constituent or assignment was added.** None of the verified records supports adding an eligible NSE member to these empty categories. Fresh verification is incomplete for SME/REIT/InvIT because their downloads timed out; this is not an assertion that no such members can ever exist.

## Categories checked

| Level | Category | Finding |
| --- | --- | --- |
| Industry | Public Services | No saved eligible constituent. Its basic industries are Urban Local Bodies and Development Authority; neither is a label for public-sector companies generally. |
| Basic industry | Urban Local Bodies | No saved eligible constituent. Municipal issuers/debt securities must not be represented as listed equity stocks. |
| Basic industry | Development Authority | No saved eligible constituent. Do not substitute listed infrastructure developers or housing-finance companies. |
| Basic industry | Securitisation | No saved eligible constituent. Official definition describes trusts issuing pass-through certificates, not every listed finance company. |
| Basic industry | Railways | No saved eligible constituent. Live NSE confirms IRCTC → Consumer Services → Leisure Services → Tour Travel Related Services. Other railway-related stocks remain in their verified finance, logistics, telecom or construction categories. |
| Basic industry | Other Insurance Companies | No saved eligible constituent. Live NSE confirms GICRE → Financial Services → Insurance → General Insurance. Life/general insurers must not be moved to fill the residual category. |
| Basic industry | Food Storage Facilities | No saved eligible constituent. Asian Warehousing is a candidate reported outside the NSE universe; no NSE listing/assignment was admitted. |
| Basic industry | Multi Utilities | No saved eligible constituent. Rajesh Power Services is a candidate reported outside the NSE universe; no NSE listing/assignment was admitted. |
| Basic industry | Emergency Services | No saved eligible constituent; no official eligible candidate established. |
| Basic industry | Other Utilities | No saved eligible constituent; existing water/waste-management companies retain their verified specific categories. |

## Evidence and freshness

- All 3,273 saved stock identities map once; all **3,302 archived source-file hashes** match their recorded evidence.
- Newly downloaded NSE main-board master: **2,651 rows**, observed December 15. Two identities absent from the saved universe are MEHTAHITEC and MILEGEARS, both with December 15 listing dates. Neither was assigned to a category by inference; their official classifications were not verified in this targeted task.
- Saved official December 14 masters: SME **587**, static InvIT **5**, static REIT **3**; no missing master ISINs. The broader saved universe also includes previously verified market-watch trust members beyond these static lists.
- Fresh SME/InvIT/REIT downloads timed out through ordinary download methods. They were not silently replaced with unofficial lists or labelled fresh. A complete December 15 universe assertion is therefore pending provider availability and new-listing classification verification.
- Live NSE quote classification dialogs for IRCTC and GICRE matched the saved assignments. Other likely candidates were checked against archived official assignments.
- India RRG configuration, classification assignments and prices were unchanged. Top-Down and other modules were unchanged.

## Reproducible result

Machine-readable evidence: `research/india-rrg/empty-categories-2026-12-15/audit.json`; fresh equity CSV retained beside it. Targeted classification/data-flow Python checks: **30 passed**. Frontend checks: **77 passed**; production build passed. Browser verified official security-list downloads and both candidate classification dialogs.

Sources: [NSE securities available for trading](https://www.nseindia.in/static/market-data/securities-available-for-trading), [NSE classification structure](https://www.niftyindices.com/resources/industry-classification), [IRCTC official quote](https://www.nseindia.in/get-quote/equity/IRCTC/Indian-Railway-Catering-And-Tourism-Corporation-Limited), [GICRE official quote](https://www.nseindia.in/get-quote/equity/GICRE/General-Insurance-Corporation-of-India).
