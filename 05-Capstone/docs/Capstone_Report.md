# Capstone report: from data to decisions

**Nishat Mills Limited (PSX: NML) · men's denim jeans · MGT-353 · Fatima Rehan**

> Illustrative model built from public information and synthetic data. Not company internal data.

## 1. Company overview and supply chain map

Nishat Mills is a vertically integrated textile group listed on the Pakistan Stock Exchange, with spinning, weaving, denim (N-Denim), processing and garment operations. This portfolio follows **one export SKU**: men's 100% cotton indigo denim jeans, straight fit, W32 × L32 (NML-MJ-IND-ST-W32L32), assembled from interunit denim plus bought-in trims, packaging, process chemicals and machine spares. The company context comes from public information (annual report and company website, cited in each milestone's evidence file); all operational records are synthetic.

```
Cotton & yarn ─► N-Denim (Bhikki) ─► Garment unit (cut, sew, wash, finish, pack) ─► Export FG store ─► DC ─► Buyer zones
                        ▲                     ▲            ▲
          Interunit denim transfer   Trims & packaging   Chemicals & MRO spares
                                     (27 suppliers: local and import)
```

## 2. Business problem and decision questions

| Module | Decision question | Milestone |
|---|---|---|
| Forecasting | How many pairs to commit for the next 12 weeks, and how much to keep flexible? | M1 |
| Inventory | What reorder trigger and lot size protect service at least relevant cost? | M2 |
| Network | Which DC footprint and lane allocation serve demand at lowest landed cost? | M3 |
| Procurement | Where does source-to-pay lose money and time, and what sourcing change fixes it? | M4 |
| Capstone | Which POs will miss production, and what should management do this week? | Capstone |

## 3. Integrated data

| Source | Grain | Rows | Used for |
|---|---|---|---|
| M1 weekly demand | SKU-week | 104 | Forecast accuracy, demand chart |
| M1 forward forecast | SKU-week | 12 | Material requirement (× BOM) |
| M2 BOM v1.0 | material per pair | 25 lines | Forecast → material bridge |
| M2 policy and position | item-location | 26 | ROP, safety stock, reorder alerts, scenarios |
| M2 site daily value | site-day | 1,460 | Inventory trend |
| M3 plan flows | plant-DC-zone-month | per scenario | Transport emissions, network risk |
| M4 PO line fact | PO line | 10,000 | Procurement KPIs, supplier ranking, ML |

Joins use the material ID shared by the BOM, M2 and M4. **Data integrity notes:** M4 volumes use an 18× throughput teaching scale, so cross-module comparisons use rates, not raw quantities. M3 uses the same SKU and BOM v1.0; it supplies emissions and network context here. Milestone 1's demand history uses seed 353 and everything after it uses seed 42, and every milestone ships its own validation file.

## 4. Analytical methods

* **Forecasting (M1):** six methods on one 12-week holdout; SES α 0.60 chosen on bias and RMSE within a WAPE tie; regression on price, promotion, event and buyer accounts.
* **Inventory (M2):** σDLT = √(Lσd² + d̄²σL²), service-level z, EOQ with MOQ and pack multiples, ABC/XYZ, 182-day backtest, sensitivity.
* **Network (M3):** transportation LP and location-allocation MILP in PuLP with five scenarios.
* **Procurement (M4):** source-to-pay reconstruction, OTIF, PPV, savings and leakage, three-way match, AP ageing, supplier segmentation, stress tests.
* **Capstone:** two-stage PO miss-need triage (business rule, then a classifier for lines the rule calls safe), chosen from logistic regression and gradient boosting candidates on a time-based split, with a signal ablation; risk register; ESG indicators; live ROP scenario engine.

## 5. Key results

| KPI | Value | Signal |
|---|---|---|
| Forecast accuracy (100 − WAPE, 12-week holdout) | 82.6% | Adequate for a 12-week commitment with a flexible block |
| Customer fill rate | 66.9% baseline → 98.7% improved policy | Replenishment trigger, not demand, caused stockouts |
| Supplier OTIF | 51.2% | Far below an illustrative 95% target |
| PO lines ready by need date | 48.5% | Main operational risk |
| Items at or below ROP | 19 of 26 | Release PKR 1.37m of lots |
| Committed / invoiced / paid | PKR 1,517m / 1,496m net of credits / 1,610m incl. GST | Prices close to contract (price variance −0.05%) |
| Overdue payables | PKR 60.3m of 154.9m open | Clear invoices on hold |
| PO rule + model (test months) | Recall 82%, precision 77%; model adds 254 catches the rule misses | Only the buffer between promised and need date carries signal |

## 6. Recommendations and potential value

1. **Expedite the 26 open lines already past need date** (11 line-stopping). Value: avoids line stoppage on the SKU; each day of lost output at ~90 pairs/day is roughly PKR 0.2m of finished-goods value at the M2 standard cost of PKR 2,312 a pair.
2. **Move to the daily inventory-position trigger and release 19 lots (PKR 1.37m).** Value (M2 backtest): fill 66.9% → 98.7% and PKR 3.56m lower relevant cost over 182 days for PKR 1.91m more average stock.
3. **Gate PO release on the model's risk band.** High band: confirm dispatch and line up an alternate source; never release a line with less than about 5 days of buffer without a confirmed date. Value: rule + model catch 82% of misses versus 61% for the "promised after need" check alone.
4. **Pilot a qualified local backup source (55/45) for denim, metal trims and critical MRO** (M4). Judge the pilot on ready-by-need, not price.
5. **Clear 61+ day invoices on hold** to protect supplier goodwill (PKR 31.5m in the 61+ bucket).

None of these figures are guaranteed savings; they come from synthetic data and should be re-estimated with ERP history.

## 7. KPI definitions

See the "Method & data" tab of the control tower and each milestone's KPI catalogue. Forecast accuracy is defined here as 100% − WAPE.

## 8. Limitations

Synthetic data, one SKU, rule-based prescriptions, normal-approximation scenarios and assumed emission factors. The PO model can only use the date cushion: 18 other tested signals carry no information because the synthetic generator draws rejections and delivery noise at random. To validate: ERP PO history with need dates, receipt and QA timestamps, real stock positions, line-stoppage logs, and freight weights.

## 9. Authorship

Prepared by Fatima Rehan. AI assistance is disclosed in each milestone's AI log and in [AI_Use_Log.md](AI_Use_Log.md).
