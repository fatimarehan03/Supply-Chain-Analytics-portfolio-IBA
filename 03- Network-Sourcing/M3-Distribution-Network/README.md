# Nishat Mills Limited | Distribution network optimisation

**Fatima Rehan · ERP 29142 · IBA Karachi · MGT-353 · Portfolio Milestone 3**  
**SKU** NML-JEAN-IND-3232, one packed pair of men's W32 × L32 100% cotton indigo jeans  
**Planning horizon** January 2027 to December 2028  
**GitHub repository** [Supply Chain Analytics Portfolio](https://github.com/fatimarehan03/Supply-Chain-Analytics-portfolio-IBA/tree/main)

Illustrative model built from public information and synthetic data. Not company internal data.

## Decision

Pilot a short commitment at Lahore east (D1) with Sheikhupura (D0) retained as a callable fallback. The base location model lowers annualised landed cost from PKR 80.055 million to PKR 79.743 million with all 33,078 annual pairs covered. Savings are PKR 311,690 a year before setup and PKR 201,690 in year one after PKR 110,000 setup, before standby or dual-running charges. Outage coverage of 79.8% is the main continuity risk.

## Submission files

| Open | Contents |
| --- | --- |
| `Nishat_Mills_Milestone_3.xlsx` | Scenario selector, cost reconciliation, three PivotTables, base allocations, attributes and sensitivity |
| `dashboards/Distribution.html`, `COO.html`, `CEO.html` | Offline management dashboards with filters. Open each in a browser. |
| `dashboards/Dashboard_Exports.pdf`, `network_map.png` | Static management views and indicative Pakistan network |
| `docs/Management_Recommendation.pdf` | Two-page decision memo |
| `docs/` | Evidence, assumptions, model and validation, Power Query, ERD, KPI catalogue, dictionary and AI log |
| `upstream/` | Standalone Assignment 1 BOM inputs plus matched historical demand and inventory model references |
| `data/` | Normalised synthetic network, demand, carriers, shipments and controls |
| `outputs/` | Solver output, dashboard shipment fact, checks, position and sensitivity files |

## Reproduce

1. Install Python 3.10 or later and run `python -m pip install -r requirements.txt`.
2. From this folder run `python model.py`, then `python build_views.py` and `python build_reports.py`.
3. The Excel workbook is supplied. Its authoring script `build_workbook.mjs` uses the Codex `@oai/artifact-tool` runtime. Alternatively, refresh or rebuild the import layer in desktop Excel using `docs/Power_Query_Guide.md`. Costs are reconciled in `Cost Audit`.
4. `python package_submission.py` regenerates the archive next to this directory.

The SKU is an academic model of the earlier indigo jeans. The separately uploaded Assignment 1 BOM governs product structure. The Milestone 2 variant supplies forecast scale and finished-goods planning inputs through the documented crosswalk. The handoff boundary stops at forwarders or contracted consolidation depots in Pakistan. International freight and raw-material procurement sit outside the network cost model.

To use the supplied repository for LMS, add this Milestone 3 folder to the repository and submit the same repository URL with the ZIP. Exclude personal identifiers from a public copy where course instructions allow.
