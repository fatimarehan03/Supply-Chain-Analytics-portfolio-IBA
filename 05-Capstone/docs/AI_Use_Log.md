# AI use log: capstone

| Step | AI assistance | What was checked or changed by hand |
|---|---|---|
| Integration design | Claude (Anthropic) drafted the forecast → BOM → inventory → procurement join and the control tower layout | Joins verified on material ID; the 18× M4 scale and M3 SKU crosswalk were found during review and disclosed instead of mixing raw quantities |
| ML target | AI first proposed "late vs supplier promise" | Tested: ROC-AUC ≈ 0.52, so rejected. Switched to "not ready by need date", which matches the production decision |
| Leakage | AI listed candidate features | Removed every field recorded after PO issue (receipts, QA, lead-time variance, delay driver, OTIF, NCR, invoice, payment). Supplier history uses only receipts dated before each issue date |
| Evaluation | AI produced ROC/PR metrics | Added the business-rule baseline, a frozen threshold from validation months, and the 30 Sep 2026 back-test; reported false negatives and the buffer-days caveat |
| Risk register | AI drafted risks | Likelihood tied to observed rates where possible; evidence column added |
| ESG | AI suggested water and energy indicators | Not in the data, so marked as a data gap rather than invented. CO2e factors labelled ASSUMED with ranges |
| Dashboard | AI generated HTML/SVG code | Checked every tab renders with no console errors, keyboard navigation, data tables and dark mode |

All numbers in the dashboard are produced by `src/capstone.py` from the repository's milestone files; none were typed in by hand.
