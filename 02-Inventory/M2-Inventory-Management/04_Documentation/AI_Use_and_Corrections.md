# AI use and corrections

Fatima Rehan · ERP 29142 · MGT-353

The student specified the company and product, supplied the Milestone 2 brief, requested the corrected name and ERP, requested evidence-based BOM revisions, and approved the revised BOM. The model generated the code and artifacts below. Checks reported here are tool-assisted; the files show the arithmetic for a student to reproduce independently.

| Prompt or instruction applied | AI contribution | Review / correction |
|---|---|---|
| Brief's BOM discovery prompt, applied to Nishat Mills N-Denim and the W32 × L32 men’s jeans | Proposed BOM, materials, process links and gross/net structure | Revised denim cutting efficiency with an industry comparator; changed final yield and zipper specification; preserved separate wash and MRO resource links. Approval is recorded in the BOM dialogue. |
| Brief's inventory synthesis prompt using approved version 1.0 and seed 42 | Generated 730 days of normalized, linked inventory data | Explicitly distinguished weekly booked benchmark and latent demand uplift. Fixed the process-consumable schema index during validation. Treated months with partial cartons as whole-carton physical needs. |
| Compare current and proposed replenishment without look-ahead | Python model, policy sensitivities and Excel audit | Isolated daily volatility by preserving weekly demand totals. Dropped open PO durations from observed lead-time estimates and separated training from holdout. |
| Design one dashboard view per management audience | Generated interactive offline HTML and three static exports | Checked formulas, scenario outputs, role filters and no-duplicate trend aggregations. Documentation states when native Power Query refresh is required. |
| Verify the submission package | Produced technical notes and audited archive structure | Reconciled row balance, receipts, PO status, BOM math, density, holdout fill, ROP and EOQ. Current baseline and alternate outcomes remain illustrative. |
