# KPI catalogue

Grain and filters apply throughout. Use the one-row-per-PO-line fact unless a raw event is named. Dashboard slicers intersect demand cohort, supplier, category and origin. Report monetary values in PKR and use snapshot 31 October 2026. Recompute ratios from their numerators and denominators after filtering. A missing denominator displays a blank marker. Dates use calendar days.

| KPI | Formula and grain | Scope and exclusions |
|---|---|---|
| PR approval and PR-to-PO time | Mean of PR approval date minus PR creation date, and issue date minus PR creation date, per call-off | Includes all generated released PRs. Rejected and cancelled PRs are out of model scope. |
| RFQ cycle and competitiveness | Mean award date minus RFQ open. Competitive share = lines with more than one bid ÷ lines. | Single-source requests remain in total. Compare by sourcing method for interpretation. |
| Bid score | 45% technical score + 55% commercial score. Commercial = 100 × cheapest PKR quote ÷ bidder PKR quote. | One record per supplier bid. Join the selected winner using bid ID, avoiding repeated PO spend. |
| Contract compliance | On-contract line flags ÷ total lines. | Emergency direct is off-contract even when a benchmark reference is available. Includes internal releases as governance coverage. |
| External committed spend | Sum ordered quantity × negotiated PKR unit price × (1 − agreed discount), rounded per line. | Excludes interunit shadow value and modeled tax. Includes open and fulfilled lines. |
| External actual spend | Sum billed net invoices minus credit reductions. | Tax-exclusive. Credits posted by snapshot only. Includes unresolved overcharges until credited. |
| Paid and AP | Allocated cash. AP = gross invoice incl. tax − gross credits − paid cash. | Only external invoices. Aggregate allocations by invoice before joining. |
| Overdue AP | Outstanding gross balance for invoices with due date before cutoff. | Match-held and partially paid balances remain until credits or cash post. |
| Purchase price variance | Ordered quantity × (negotiated unit price − agreement benchmark), pre-discount. | External only. Negative favorable. Same exchange rate for reference and actual at release. |
| Negotiated savings | Reference price × order quantity − net commitment. | External ordered base; includes contract discount effect. |
| Realised savings | Reference price × accepted quantity covered by posted invoices − net invoices after credits. | External invoiced base. Compare to negotiated savings only with basis difference disclosed. |
| Discount compliance | Eligible invoiced quantity × PO price × agreed rate compared with recognised discount after correcting discount-related invoices. | Separate price and quantity exceptions. Do not treat the entire commitment-to-invoice gap as missed discounts. |
| Invoice leakage and mismatches | Net invoices after credits − accepted quantity × PO price after agreed discount. Count exceptions and open holds separately. | Billed receipt slices only. An invoice with an unposted credit remains in leakage. |
| OTIF and lead variance | Due PO lines whose entire order quantity was received by promise and then accepted ÷ lines promised by snapshot. Variance = final GRN date − promised date for fully received lines. | Includes internal flows and service entries unless origin/category filtered. Partial or rejected lots can fail OTIF. GRN time is tested against promise and known QA status as of snapshot. |
| Ready by production need | Lines with all required quantity QA-cleared at required-by ÷ lines due to production. | Material-readiness proxy. No substitution, production scheduling, or inventory buffer allocation in this metric. |
| Quantity acceptance | Accepted ÷ (received − pending) within a material and unit. Supplier scorecard uses mean of those ratios **per inspected line** to avoid pooling meters, kg and pieces. | Excludes pending-only lines. Includes partial acceptance. |
| Open orders and critical risk | Ordered less physically received per line. Open count = lines with positive open qty. Critical risk = high-criticality due lines that were not ready. | Rejected and pending quantities are tracked separately from physically open quantities. Sum quantity only within common UOM. |
| NCR recovery | Open case count and mean closed days = sum closure days ÷ closed cases. | Quality cases can be multiple per PO line. Communications are chronological events and carry no spend. |
| Spend concentration | Top-three external supplier commitments ÷ selected external commitment. Individual supplier share uses the same denominator. | Report interunit exposure separately. Scorecard's segment uses continuity for denim, critical where >13% of lines are high-risk, and routine otherwise. |
| Scenario service and economic cost | Exposure-weighted full-line readiness. Economic cost = modeled procurement cash + 1.5 × exposure basis × (1 − readiness). | Scenario analysis uses denim, metal trim and MRO only. Cash includes transfer valuation and excludes tax, qualification costs and hedging. |
