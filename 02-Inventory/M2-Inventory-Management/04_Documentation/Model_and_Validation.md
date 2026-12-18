# Model design and validation

Fatima Rehan · ERP 29142 · Nishat Mills Limited (NML)

Illustrative model built from public information and synthetic data. Not company internal data.

## Evidence and model scope

- Nishat's site documents 100% cotton denim and the Bhikki denim operation. It separately describes industrial sewing, wet processing and drying. The teaching inventory network uses an assumed garment plant and an assumed separate finished-goods warehouse. [N-Denim](https://nishatmillsltd.com/denim/) · [Garments](https://nishatmillsltd.com/garments/)
- NML is the PSX ticker. The FY2026 annual report separates the Denim and Garments reportable segments. [PSX](https://dps.psx.com.pk/company/NML) · [FY2026 annual report, pp. 9 and 61](https://nishatmillsltd.com/wp-content/uploads/2026/10/Annual-Report-2026.pdf)
- The full evidence and assumption register is in `00_BOM/evidence_register.csv`, `material_master.csv` and the BOM review. Supplier categories are anonymous assumptions. The carton holds 20 pairs. Each BOM material has its own SKU, UOM, lead time, value, lot and capacity.

## Daily transaction model

Daily grain is date × one stocked item × one accountable stocking location. There are 26 daily series over 730 days. The network has one finished item, 15 direct/pack items, two wash consumables and eight intermittent maintenance items. Component and MRO demand is internal. Only the finished-good series contributes to lost customer sales and customer fill. 104 Milestone 1 weekly bookings disaggregate to 728 days with pinned weekly totals. Two synthetic opening bridge days complete 730 days. Previously stockout-tagged weeks receive a 15% uplift to approximate latent demand. This is a modeling assumption, not measured unmet demand. The generator uses seed 42.

The 155-pair daily production ceiling represents an illustrative sustained line/cross-dock capacity. Sales orders are observed the same day before a stylized cut decision. A shortage of any BOM input restricts good output. The BOM drives planned requirements and consumption; discrete units use cumulative rounding so daily rounding does not inflate long-run usage. FG receipts are produced good output. For simplicity, in-process stock and internal transfer lag are zero. Supplier lead time is observed in whole calendar days from order to final receipt. Alternate lead instances can be late or partial. Remaining open quantity is retained. Orders are initiated against on-hand plus open orders. Lost sales are never silently treated as backorders.

## Training, holdout and comparison

- **Training:** 5 October 2024–5 April 2026, 548 days. Fit each SKU's daily mean and sample SD. Supplier statistics use purchases completed by the cutoff. Where observations are sparse, assume promised lead time and zero estimated SD when necessary.
- **Holdout:** 6 April–4 October 2026, 182 days. Both policies begin with identical physical lots and open purchase commitments. Current and candidate policies use identical demand paths and fixed seed draws keyed by item and order date. Policy choice may change order timing, which changes which dated draws are realized.
- The current thresholds are deliberately mixed between understocked and overstocked rules to make a diagnosed teaching case. A baseline fill of 66.87% describes this scenario and cannot be attributed to the company.
- Scenario lead time +30% scales promised new-order lead time and modeled buffers. The supplier shock adds 11 days to new denim and metal-trim orders released in the simulated disruption window. Starting open orders retain their due dates. The volatility scenario scales within-week daily deviations by 25% before integer rounding, keeping weekly totals fixed. Each policy is scored against the same scenario path.
- Criticality service targets are 98% high, 95% medium and 90% low. Uniform target scenarios let all items use 90%, 95% or 98%. These are continuous-review buffer targets, not a guarantee on the observed customer-unit fill rate.
- The EOQ formula assumes steady demand, stable costs, no discounts and a single order setup expense. MOQ, order multiple and capacity are imposed after calculation. Normal lead-demand protection assumes independent daily demand and supplier lead time. Correlation, seasonal booking clusters, batch purchases, spoilage and correlated failures call for empirically sampled lead demand, simulation or other stock models. The MRO rule uses rolling empirical lead-window demand quantiles with one/two spare floors. FG ROP is advisory; production uses the same make-to-target rule in both policies.
- The dataset treats routine materials as non-perishable for the holding period and flags age >90 days as a review candidate, not automatic obsolescence. An actual wash-chemical shelf life would require FEFO limits and expiry fields backed by batch data. FIFO governs the model’s age calculations.

## Verification and external data needed

The validator checks keys and row counts, joins, conservation of stock and demand, nonnegative quantities and capacity, PO/receipt sums, calendar order dates, weekly demand and holdout parity. See `02_Analysis/validation.json` and `independent_checks.csv` for exact results. The Excel model separately reproduces ROP and EOQ for 26 items and 10 headline holdout measures.

Before implementing, obtain daily unconstrained order lines, shade-lot and WIP history, approved buyer tech packs, item-location stock and allocations, purchase line revisions, receipt timestamps, incoming quality holds, vendor MOQs, scheduling calendars, line downtime, scrap history, basis for shortage contribution, and validated unit and holding costs.
