# KPI catalogue

Fatima Rehan · ERP 29142 · MGT-353

| KPI | Formula and grain | Filters / exclusions / double-count checks |
|---|---|---|
| Gross demand | Sum requested pairs per day for finished SKU; separately sum planned use for a material in its own UOM | Do not combine pairs with metres, pieces or kilograms. Component plans are constrained through production. |
| Customer fill rate | Sum fulfilled pairs ÷ sum gross ordered pairs over selected dates | Finished SKU only. Never average daily fill ratios. Excludes returns from numerator and denominator. |
| Stockout days | Count dates with finished lost sales; component flags identify a material unable to cover its own line requirement | Count distinct dates for finished stockouts. One demand day may have multiple component bottlenecks. |
| Observed cycle service proxy | Share of nonoverlapping seven-day holdout windows with zero finished stockouts | This is a weekly reliability proxy, not a supplier replenishment-cycle probability. |
| Supplier on-time rate | Completed POs received in full by expected date ÷ completed POs | By supplier/material. Open POs excluded from the sample; partial receipts stay rolled up to one PO. |
| Lead time | Final receipt date minus order date in calendar days; mean and sample SD | Completed POs only. In training, final receipt must precede the holdout. |
| Production gap | Sum planned minus actual good pairs by day | Compare per line and day. Sum only once, not at each causal bottleneck. |
| Inventory position | Closing on hand + open ordered quantity − backorders at day-end | By SKU/location in its own unit. Allocated stock is shown separately and is zero in this scope. |
| Reorder alerts | Inventory position at or below proposed ROP at cutoff | Distinguish operational component thresholds from finished-goods advisory values. |
| Lead-time demand / safety stock | d × L; fixed-lead σ = σd√L; variable-lead σ = √(Lσd² + d²σL²); safety stock = zσ | Calendar-day mean/SD. Formula assumes independence. MRO policy uses empirical quantiles and spare floors. |
| Reorder point | Ceil(lead-time demand + safety stock) for regular demand | MRO uses max(empirical quantile, spare floor). ROP is a trigger, not on-hand balance. |
| EOQ and feasible lot | √(2 × annual demand × order cost ÷ annual holding per unit); round up to order multiple, honor MOQ and capacity | Annual demand = 365 × mean. Holding includes storage per year. Capacity is reserved for on-order stock. |
| Average working capital | Average across dates of daily sum of closing quantity × unit value | Holds RM and FG at different physical stages. For ending capital, use only the last date and never sum stock snapshots through time. |
| Inventory turns | Trailing 365-day issues ÷ average units for an item; CEO system proxy = annualized FG issue value ÷ mean modeled chain inventory value | SKU turns use matching units; CEO ratio documents its full-chain stock denominator. |
| Days inventory / supply | CEO = 365 ÷ annualized system turns; SKU supply = end balance ÷ trailing 365-day average issues | Missing if no issues or zero denominator. Distinguish trailing supply from projected lead time. |
| ABC/XYZ | ABC ranked by trailing annual component issue value using cumulative 80% and 95% boundaries; XYZ uses demand CV cutoffs 0.5 and 1.0 | Rank components separately; FG is flagged FG. Sparse or zero demand goes to Z. Curves include crossing item in the current class. |
| Aging / slow mover | FIFO stock quantity and value older than 90 days; slow mover has positive stock and no issues in the last 90 days | At snapshot date. Aged stock is a review flag. Never sum accumulated age across days. |
| Relevant cost | Ordering + holding + lost pairs × PKR 650 for holdout | Shortage cost is an exposure assumption. Avoid adding foregone revenue or production-gap cost again. |
| Avoided stockout exposure | Baseline lost-pair exposure minus candidate exposure for the same scenario | No claim of realized savings. Separate one-time working capital investment from operating cost. |
