# Model, independent checks and limitations

Illustrative model built from public information and synthetic data. Not company internal data.

## Decision boundaries and baseline

The SKU is one packed pair of NML-MJ-IND-ST-W32L32 under the approved BOM NML-BOM-MJ-001 v1.0. Two years use the same 33,078-pair annual demand level as a controlled experiment. Each annual integer total is split by twelve normalized seasonal indices and ten zone weights using largest remainder. The order generator breaks fulfilled monthly pairs into independent customer releases and groups these into four lane batches each month. The small releases describe allocations to consolidated freight, where a shipment line can contain one pair. Four weekly batches carry all release lines on each modelled delivery lane.

The as-is rule opens D0 only. It allocates forecast pairs in fixed zone ID order, prioritising P1 before the P2 toll option. It screens for delivery time and remaining lane, DC and production capacity. Scenarios preserve this rule. The base deterministic cost estimate includes production, both road legs, handling, monthly fixed, cycle stock and safety stock. The synthetic order ledger records only the D0-to-zone delivery leg. Its freight uses the higher of planned pair charges and the minimum per reserved slot, then allocates cents across orders by quantity. Timing and damage are simulated independently from the planning clock. Order-level OTIF should be interpreted independently of deterministic planning fill.

## Transportation LP

For each month let x[p,z] ≥ 0 be direct road pairs from finishing source p to zone z. Minimize the sum of x[p,z] × (production[p] + direct_freight[p,z]). Fulfil zone demand exactly in the strict solve. Constrain each plant's total both by the contractual minimum when operating and by the smaller of dispatch and fabric-constrained production capacity. For each road lane, flow cannot exceed reserved fleet pair capacity. Exclude paths that miss the zone delivery limit. The direct LP is a cost benchmark with no intermediate DC. Its contract and road restrictions match the base comparison. SciPy `linprog` with HiGHS is used for Simplex-compatible LP implementation. For Excel Solver, create one decision cell per eligible plant/zone path, use SUMPRODUCT for cost and SUMIF subtotals for zone, plant and lane constraints. Select Simplex LP and assume nonnegative decision variables.

## Location-allocation MILP

Let y[d] be 1 when DC d is open for the 24-month horizon. Let x[m,p,d,z] ≥ 0 be pairs on a selected plant-to-DC-to-zone path in month m. The allowed set includes only paths with eligible component lanes and inbound lead + one DC service day + outbound lead ≤ the zone commitment. Route encoding supplies the same volume to the inbound and outbound legs and enforces DC flow balance by construction.

Minimize production + inbound freight + outbound freight + DC handling + cycle-stock holding + monthly fixed activation + safety-stock holding. Sum variable costs over paths and fixed/buffer holding over months × open DCs. Setup is shown separately and deducted from year-one savings. Each plant has monthly maximum and conditional minimum constraints. Each zone demand equality sums all path volumes ending there. Each physical lane capacity sums volumes across all paths consuming it. For each DC-month, throughput ≤ y[d] × throughput_cap and throughput × dwell/days + y[d] × buffer ≤ y[d] × storage_cap. Each active DC reserves the source buffer rather than transferring inventory stock between locations.

The discount scenario adds one binary for each trunk-month plus a discounted-flow variable. That variable equals total trunk flow when activated, is zero otherwise, and must reach 1,300 pairs to receive a 12% reduction. The as-is rule retains non-commitment rates. It cannot benefit from the assumed discount without renegotiating. The underlying planning rate prices pooled capacity continuously. Booking integer slots, carton rounding, minimums for low lane loads and carrier scheduling are outside the strategic solver. The shipment generator separately costs actual rounded batches, where the minimum is tested. A path solution can contain fractional monthly pair-equivalents and requires release-level rounding before dispatch.

The strict solve requires full coverage. When it is infeasible, recovery first minimises total lost volume, then minimises the same cost subject to the minimum shortage. If capacity and service constraints also prevent meeting the plant commitment, the extreme service sensitivity explicitly waives that minimum. The zero-surviving-DC locked design is reported infeasible with zero service and zero distribution spend. Scenario-optimised footprints permit reconfiguration over the full horizon, with same-candidate and locked-footprint comparators distinguished. In a closure, the remaining optimised footprint cannot borrow capacity from the as-is DC without a callable arrangement.

## Inventory and fuel calculations

- Holding value = PKR 2,311.76 × 20% + PKR 92.4704 annual storage allowance = PKR 554.8224/pair/year. The per-pair storage allowance represents inventory services distinct from fixed facility commitment in this example and requires rate-card validation. Site planning stock = 80.423 + 3 × monthly throughput/calendar days for open DCs. Monthly carrying cost = stock × annual cost ÷ 12. The original normal ROP is 261 pairs. The applied legacy value is 175 pairs. Treat the higher ROP as a service planning reference while actual replenishment lead and holding policy are validated.
- Road km = max(12, rounded 1.27 × great-circle km). Validate the estimate against actual routings and freight quotes. Direct and multi-leg service checks use rounded days at 460 road km/day.
- Fuel adjusts the exposed share of the distance component. The effective rate is the larger of pair-plus-distance charges and the slot minimum divided by the 120-pair slot capacity. Historical shipment billing checks actual reserved slot count.
- Annualisation divides the two-year totals by two. Fill = served pairs / unconstrained pairs. Comparable annual savings are reported only where both alternatives fully cover demand. Lower spending during disruption coincides with unmet demand.

## Executed validation

`outputs/validation.json` records 16,440 release lines, 66,156 pairs, 24 months and 10 zones. Assertions check shipment/order uniqueness, foreign keys, positive quantities, dates, damage bounds, demand-month reconciliation, carrier batch allocation, row and volume conservation across joins, annual mean seasonality, flows, lane maxima, plant limits, DC storage and throughput, route service, trunk commitments, and cost components.

| Independent result | Recalculation |
| --- | --- |
| Tiny feasible transportation example | Two plants serve 100 pairs at PKR 12 and PKR 17. Cheapest A is limited to 60. Send 60 from A and 40 from B. Total PKR 1,400 matches HiGHS. |
| Packaging conversion | 1,000 / 20 = 50 cartons. Partial order cartons round up at release stage. |
| Source reorder point | Ceiling(2 × 90.1661 + 2.05375 × √2 × 27.6897) = 261. |
| January 2027 baseline cost | PKR 5,741,668.95 after multiplying path quantities by component rates and adding D0 fixed and holding costs once. |
| First release tonne-km | First order gross shipped pairs × 0.00085 × its lane road km = 0.1955 tonne-km. |
| Workbook vs Python | Cost Audit independently sums row-level variable costs, plus one monthly DC fixed/buffer charge. Compare three plan differences in column W. |

## Limitations

The simulated setup estimates have limited precision. Fuel behaviour, political disruptions, seasonality, outlet mix, customer lanes, route km and toll qualification require validation. Company records would need to show weekly buyer releases, carton weight, carrier invoices and service events, actual depot costs, labour commitments, production qualifications, shipment deadlines and fallback rights. Data values and planning estimates in this study are academic and synthetic. Native Excel Power Query queries are supplied as editable M and set up locally because the folder path is machine specific. The HTML views provide portable interactive filters. Python uses the HiGHS LP/MILP engine distributed with SciPy.
