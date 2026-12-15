# Empty NSE categories: constituent verification

Checked December 15, 2026. **No constituent or assignment was added to the 10 empty categories.** None of the verified records supports adding an eligible NSE member to these empty categories. Fresh official downloads for main-board, SME, InvIT, and REIT masters all succeeded on December 15.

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

- All 3,273 saved mapped stock identities map once; all archived source-file hashes match their recorded evidence.
- Newly downloaded NSE main-board master: **2,651 rows**, observed December 15. Two identities absent from the saved universe are `MEHTAHITEC` (`INE1FZX01016`, series `BE`) and `MILEGEARS` (`INE1V5E01021`, series `EQ`), both with December 15 listing dates. Live NSE quote pages on `https://www.nseindia.in` confirm both currently display `-` for Macro-Economic Sector, Sector, Industry, and Basic Industry (`Index: NA`). They were admitted to India RRG (`data/india-rrg/classification/nse-universe-2026-12-15.json`, total 3,275: 3,273 mapped, 2 explicitly `pending`/unpriced) without inferring categories.
- Fresh December 15 downloads for SME (**587**), static InvIT (**5**), and static REIT (**3**) succeeded (HTTP 200) and are byte-for-byte identical to the December 14 masters (`0` missing ISINs; `INVITS_L.csv` still lists `INDINFR`, officially renamed to `INTERISE` per `NSE/CML/64913`).
- Top-Down source isolation: `config/top_down.json`, `scripts/top_down.py`, `scripts/nse_industry_rrg.py`, and `scripts/nse_data_flow.py` now bind Top-Down explicitly to its preserved December 14 classification (`data/india-rrg/classification/nse-universe-2026-12-14.json`) and price overlay (`data/india-rrg/adjusted-daily.csv.gz`), isolating it from India RRG-only classification updates (`config/india_rrg.json`).
- Live NSE quote classification dialogs for IRCTC and GICRE matched the saved assignments. Other likely candidates were checked against archived official assignments.

## Reproducible result

Machine-readable evidence: `research/india-rrg/empty-categories-2026-12-15/audit.json`; fresh equity CSV retained beside it. Targeted classification/data-flow Python checks: **30 passed**. Frontend checks: **77 passed**; production build passed. Browser verified official security-list downloads and both candidate classification dialogs.

Sources: [NSE securities available for trading](https://www.nseindia.in/static/market-data/securities-available-for-trading), [NSE classification structure](https://www.niftyindices.com/resources/industry-classification), [IRCTC official quote](https://www.nseindia.in/get-quote/equity/IRCTC/Indian-Railway-Catering-And-Tourism-Corporation-Limited), [GICRE official quote](https://www.nseindia.in/get-quote/equity/GICRE/General-Insurance-Corporation-of-India).
