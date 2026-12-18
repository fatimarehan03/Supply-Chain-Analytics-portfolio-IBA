# Nishat Mills Limited · Inventory Management Analytics

**Fatima Rehan · ERP 29142 · IBA Karachi**  
MGT-353 Supply Chain Analytics | Portfolio Milestone 2  
Selected SKU: men’s 100% cotton indigo denim jeans, NML-MJ-IND-ST-W32L32  
**GitHub repository URL:** Add the public repository URL here and in the management recommendation before the LMS hand-in.

Illustrative model built from public information and synthetic data. Not company internal data.

| Folder | What to open |
|---|---|
| `00_BOM` | BOM v1.0 review PDF, approval dialogue, engineering CSVs, process and MRO links, 1,000-pair and monthly material examples |
| `01_Data` | Linked normalized transaction, snapshot, procurement and policy CSVs |
| `02_Analysis` | Excel workbook, Python generators, Power Query M, comparison outputs, sensitivity and validation |
| `03_Dashboards` | Offline interactive dashboard with Inventory Manager, COO and CEO views, plus static decision exports |
| `04_Documentation` | Decision memo, evidence and validation methods, dictionary, KPI catalogue, ERD, AI corrections and Power Query setup |

## Open and reproduce

1. Extract the full folder. Open `02_Analysis/Inventory_Analytics.xlsx` for the Excel/Python comparison and `03_Dashboards/Inventory_Dashboard.html` in a browser. The dashboard uses embedded data and runs offline.
2. Rebuild the approved BOM using `python 00_BOM/build_bom.py --output 00_BOM`. Keep `00_BOM/m1_forecast_input.csv` and `01_Data/m1_weekly_input.csv` in place.
3. From this directory run `python 02_Analysis/generate_inventory.py` and `python 02_Analysis/build_dashboard.py`. Both scripts use Python 3.10+ and the standard library. For desktop Power Query, follow the guide. The Excel workbook contains audited extracts and formulas.
4. If publishing on GitHub, use a public copy that omits student identifiers and retain the named copy for the LMS before copying its URL into the LMS. The course brief requests the same repository URL in the README and management recommendation. Data and workbook are small enough to include.

## Data model controls

Across 730 days, the 26 item-location streams produce 18,980 demand rows and 18,980 inventory rows. Demand and stock facts share a one-to-one composite key. Use only the finished SKU when measuring external fill. The model uses approved BOM version 1.0 and a fixed seed of 42. Relevant-cost and capital figures describe an illustrative decision, with no real supplier, production line or contract data.
