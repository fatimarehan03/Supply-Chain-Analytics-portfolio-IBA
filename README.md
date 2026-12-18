# Supply Chain Analytics Portfolio · Nishat Mills denim jeans

**Fatima Rehan** · BBA, IBA Karachi · **MGT-353 Supply Chain Analytics** (Faculty: Faisal Jalal) · Fall 2026

**Company:** Nishat Mills Limited (PSX: NML) · **Product:** men's 100% cotton indigo denim jeans, straight fit, W32 × L32 (SKU NML-MJ-IND-ST-W32L32, BOM v1.0)

> Illustrative models built from public information and synthetic data. Not company internal data. Synthetic records are labelled in every file; company context comes from public sources cited in each milestone.

### [▶ Open the portfolio site](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/) · [▶ Capstone Control Tower](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/05-Capstone/dashboard/Control_Tower.html)

## The story in one line

Demand is forecastable (82.6% accuracy), and prices hold to contract, but **only 48.5% of purchase-order lines arrive before production needs them**. Each milestone diagnoses one link of that chain, and the capstone control tower ties them into one decision system with a PO-delay prediction model.

## Milestones

| # | Module | Decision answered | Key finding | Open |
|---|---|---|---|---|
| 1 | [Demand forecasting](01-forecasting/) | How many pairs to commit for the next 12 weeks? | Commit 6,250 pairs and keep 1,900 flexible slots; SES α 0.60 forecasts 7,633 pairs at 17.4% holdout WAPE | [Dashboard](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/01-forecasting/M1-Forecasting-Nishat-Mills/MGT353_Forecasting_M1_FatimaRehan_NishatMills_Dashboard.html) · [Memo](01-forecasting/M1-Forecasting-Nishat-Mills/MGT353_Forecasting_M1_FatimaRehan_NishatMills_Executive_Decision_Memo.pdf) |
| 2 | [Inventory management](02-Inventory/) | Which reorder trigger and lot size? | A daily inventory-position trigger for critical materials lifts modelled fill from 66.9% to 98.7% at PKR 3.56m lower relevant cost | [Dashboard](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/02-Inventory/M2-Inventory-Management/03_Dashboards/Inventory_Dashboard.html) · [Memo](02-Inventory/M2-Inventory-Management/04_Documentation/Management_Recommendation.pdf) |
| 3 | [Distribution network](03-%20Network-Sourcing/) | Which DC footprint and lanes? | Lahore east saves only 0.4% of landed cost, so pilot it with Sheikhupura as fallback | [CEO dashboard](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/03-%20Network-Sourcing/M3-Distribution-Network/dashboards/CEO.html) · [Memo](03-%20Network-Sourcing/M3-Distribution-Network/docs/Management_Recommendation.pdf) |
| 4 | [Procurement & sourcing](03-%20Network-Sourcing/) | Where does source-to-pay lose money and time? | Losses come from late supply (51.2% OTIF), not price; pilot a qualified local backup source | [CEO dashboard](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/03-%20Network-Sourcing/M4-Procurement-Sourcing/03_Dashboards/CEO.html) · [Memo](03-%20Network-Sourcing/M4-Procurement-Sourcing/04_Documentation/Management_Recommendation.pdf) |
| — | [Risk & ESG](04-risk-esg/) | Which risks matter most? | Supply timing scores 25/25; outbound transport is only ~55 g CO2e per pair | [Risk register](04-risk-esg/outputs/risk_register.csv) |
| ★ | [Capstone: Control Tower](05-Capstone/) | Which POs will miss production, and what do we do this week? | PO model ranks lines at release (ROC-AUC 0.856, ~80% recall); expedite 26 overdue lines, release 19 lots, gate PO release on risk | [Control Tower](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/05-Capstone/dashboard/Control_Tower.html) · [ML notebook](05-Capstone/notebooks/PO_Delay_Risk_Model.ipynb) |

## How the modules connect

```
M1 forecast ─► BOM v1.0 ─► M2 inventory (ROP, safety stock) ─► M4 procurement (POs, suppliers) ─► PO risk model ─► Control Tower actions
                                     M3 network flows ─► transport cost, service and emissions ─┘
```

## Repository structure

```
├── index.html                      Portfolio landing page (GitHub Pages)
├── 00-Initial working/             Course exercise: Chenab Motors procurement spend analysis
├── 01-forecasting/                 Milestone 1 + Chenab spend forecasting exercise
├── 02-Inventory/                   Milestone 2: inventory management analytics (BOM v1.0 lives here)
├── 03- Network-Sourcing/           Milestone 3: distribution network · Milestone 4: procurement & sourcing
├── 04-risk-esg/                    Risk register and ESG indicators
├── 05-Capstone/                    Control Tower, PO-delay ML model, report, demo script
└── data/                           Shared practice dataset (synthetic) and data notes
```

Each folder has its own README with the key finding, what to open first, and how to reproduce.

## Methods and tools

Excel and Power Query (imports, joins, PivotTables, Solver), Python (pandas, NumPy, SciPy, PuLP, scikit-learn, matplotlib), Jupyter/Colab, self-contained HTML dashboards (no external libraries, work offline), and GitHub Pages. Every generator uses fixed seed 42.

## Access and reproduce

* **Browse:** use the [portfolio site](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/); every dashboard opens in the browser.
* **Offline:** download the repository (Code → Download ZIP) and double-click any `.html` dashboard.
* **Rebuild:** each milestone README lists its commands. For the capstone: `pip install -r 05-Capstone/requirements.txt && python 05-Capstone/src/capstone.py && python 05-Capstone/src/build_control_tower.py`.

## Data sources and integrity

Public context (annual report, company website, PSX listing) is cited in each milestone's evidence file. All transactions are synthetic and tagged REAL / DERIVED / ASSUMED / SYNTHETIC. No personal, confidential or proprietary data is published; the student ERP number has been removed from this public copy.

## Limitations

The models show that the decision logic works on calibrated synthetic data, not that it would work at the mill. Milestone 4 uses an 18× plant-throughput teaching scale, and Milestone 3 used a crosswalked SKU ID for the same jeans family. Validating any recommendation would need Nishat Mills ERP history (orders, receipts, stock, need dates) and line-stoppage logs.

## Contributions and AI use

Individual portfolio by Fatima Rehan. AI tools were used as accelerators for data synthesis, code and dashboard drafting, as the course requires; each milestone includes an AI-use and corrections log stating what was generated and what was checked by hand.
