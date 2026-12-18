# 05 · Final Capstone: Supply Chain Control Tower

**Fatima Rehan · IBA Karachi · MGT-353 Supply Chain Analytics · Faisal Jalal · Demonstration: 21 December 2026**
**Nishat Mills Limited (PSX: NML)** · men's 100% cotton indigo denim jeans (SKU NML-MJ-IND-ST-W32L32, BOM v1.0)

> Illustrative model built from public information and synthetic data. Not company internal data.

## Open the control tower

**[▶ Live Control Tower](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/05-Capstone/dashboard/Control_Tower.html)** · offline copy: [`dashboard/Control_Tower.html`](dashboard/Control_Tower.html) (download and double-click; no internet or software needed)

Seven views: **CEO overview**, **Procurement & suppliers**, **Inventory & demand**, **Predictive risk**, **Decision challenge** (live sliders), **Risk & ESG**, and **Method & data**. Keyboard: Tab to the view bar, then ← → to switch views. Every chart has a "Show data table" option and a dark mode.

## Business problem and answer

**Problem.** The jeans SKU loses service because materials arrive after production needs them, even though forecasts are reasonable and prices hold to contract.

| Layer | Question | Answer from the data |
|---|---|---|
| Descriptive | What is happening? | PKR 1,517m committed spend; supplier OTIF 51.2%; only **48.5%** of PO lines ready by the need date; 19 of 26 item-locations at or below ROP; PKR 60.3m payables overdue |
| Diagnostic | Why? | The buffer between promised date and need date drives misses: lines promised after need almost always miss, and 0–5 days of buffer is not enough. Prices are not the issue (PPV −PKR 0.74m, leakage PKR 1.21m) |
| Predictive | What is likely next? | The PO model ranks lines by miss risk at release (ROC-AUC 0.856, ~80% recall at ~80% precision on unseen months) |
| Prescriptive | What should we do? | (1) Expedite the 26 open lines already past need date, 11 of them line-stopping; (2) release 19 replenishment lots worth PKR 1.37m and move to the daily position trigger (fill 66.9% → 98.7% in Milestone 2); (3) gate every PO release on the model's risk band and qualify a local backup source (Milestone 4) |

Recommendations are documented business rules fed by model outputs; they are not mathematical optimisation (optimisation was done in Milestone 3).

## How the modules connect

```
Milestone 1 forecast ──► BOM v1.0 ──► Milestone 2 inventory ──► Milestone 4 procurement ──► PO risk model ──► Control Tower actions
636 pairs/week          1.465 m       ROP, safety stock,         10,000 PO lines,           miss-need risk     expedite / replenish /
(SES α 0.60)            denim/pair    position vs ROP            OTIF, readiness, AP        per PO line        review sourcing
```

Milestone 4 uses an 18× plant-throughput teaching scale over Milestone 2's single-line demand, so the control tower compares rates and percentages across modules rather than raw quantities. Milestone 3 network flows feed the transport-emission and network-risk indicators.

## Machine learning: which POs will miss production?

| Item | Detail |
|---|---|
| Target | PO line not accepted and available by its production need date (`required_by`). Lateness to supplier promise was tested first and was close to random (ROC-AUC ≈ 0.52), so it was rejected as a target |
| Features | Only facts known at PO issue: supplier, material, category, origin, criticality, sourcing method, bids, contract, PR/RFQ/approval cycle times, promised lead time, buffer days, supplier's miss rate on earlier receipts |
| Leakage guard | Receipt dates and quantities, QA, lead-time variance, delay driver, OTIF flags, NCR, invoice and payment fields are excluded |
| Split | Time-based: train on 7,647 lines issued 15 Oct 2024–30 Apr 2026, test on 2,327 lines issued 1 May–25 Oct 2026. Threshold picked on Feb–Apr 2026 for ~80% recall, then frozen |
| Result (test) | Logistic regression and gradient boosting both ROC-AUC 0.856, PR-AUC 0.88. Gradient boosting: recall 79.1%, precision 79.5%; 253 misses not flagged, 247 false alarms. The rule "promised after need" alone: precision 89%, recall 61% |
| Honest caveat | The model leans almost entirely on buffer days; other features add little in this synthetic data |
| Early-warning back-test | On 30 Sep 2026, High-band lines went on to miss 88.9% of the time vs 21.9% for Low-band; recall on that small slice was 50% |

Walk-through with charts: [`notebooks/PO_Delay_Risk_Model.ipynb`](notebooks/PO_Delay_Risk_Model.ipynb).

## Executive decision challenge (pre-computed; also live on the dashboard)

| Scenario | Effect |
|---|---|
| Demand +20% | 18 raw materials at or below ROP (+3); PKR 0.94m more ROP stock |
| Supplier lead time +7 days | 19 at or below ROP (+4); PKR 1.58m more ROP stock |
| Both together | 20 at or below ROP (+5); PKR 2.83m more ROP stock |
| Inventory −10% target | Target cut PKR 0.11m, but only PKR 0.015m sits above ROP: cutting 10% now would breach ROP. Fix readiness first |
| Critical material delay | 11 open high-criticality lines; denim cover only 6.0 days against a 13.5-day lead time |
| Five POs needing attention | PL09652 TR-BUTTON, PL09638 TR-ZIP, PL09642 TR-ZIP, PL09778 TR-SIZE, PL09735 TR-CARE (all past need date) |

## Folder guide

| Path | Contents |
|---|---|
| [`dashboard/Control_Tower.html`](dashboard/Control_Tower.html) | Self-contained interactive control tower |
| [`notebooks/PO_Delay_Risk_Model.ipynb`](notebooks/PO_Delay_Risk_Model.ipynb) | Executed ML notebook |
| [`src/capstone.py`](src/capstone.py) | Integration model, ML, risk register, scenarios, ESG; writes `outputs/` |
| [`src/build_control_tower.py`](src/build_control_tower.py) · [`src/control_tower_template.html`](src/control_tower_template.html) | Builds the dashboard from `outputs/control_tower_data.json` |
| [`outputs/`](outputs/) | Risk registers, model comparison and card, feature importance, lift, inventory actions, supplier ranking, scenarios |
| [`docs/Capstone_Report.md`](docs/Capstone_Report.md) | Company overview, supply chain map, data integrity, KPI definitions, recommendations and value |
| [`docs/Demo_Script.md`](docs/Demo_Script.md) | 20-minute live demo plan and prepared answers for the decision challenge |
| [`docs/AI_Use_Log.md`](docs/AI_Use_Log.md) | AI assistance disclosure and what was checked |

## Reproduce

```bash
pip install -r 05-Capstone/requirements.txt
python 05-Capstone/src/capstone.py            # rebuilds outputs/ and 04-risk-esg/outputs/
python 05-Capstone/src/build_control_tower.py # rebuilds dashboard/Control_Tower.html
```

Run from the repository root (seed 42). The script reads Milestone 2, 3 and 4 files in place, so keep the repository structure intact.

## Limitations

All transactions are synthetic; the ML model learns the generator's logic, not real supplier behaviour. Every open PO line at the as-of date is already past need, so today's expedite list is rule-based and the model's value is shown by back-test. Scenario ROPs use the normal approximation, which is weak for intermittent MRO spares. To validate with real data, Nishat Mills would need ERP PO history with need dates, receipt and QA timestamps, actual stock positions, and line-stoppage logs.
