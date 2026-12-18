# Milestone 4 · Procurement and Sourcing Management Analytics

**Fatima Rehan · ERP 29142 · IBA Karachi · MGT-353 · Faisal Jalal**  
**Nishat Mills Limited (PSX: NML)**  
**SKU NML-MJ-IND-ST-W32L32 · Men's 100% cotton indigo denim jeans**  
Straight fit, W32 × L32, dark indigo. One good packed pair, 20 pairs per export carton. BOM NML-BOM-MJ-001 v1.0.

> Illustrative model built from public information and synthetic data. Not company internal data.

[GitHub portfolio](https://github.com/fatimarehan03/Supply-Chain-Analytics-portfolio-IBA/tree/main)

| Use | Open |
|---|---|
| Read the decision first | [Management recommendation](04_Documentation/Management_Recommendation.pdf) |
| Audit the work in Excel | [Procurement workbook](Nishat_Mills_Milestone_4.xlsx) |
| Review the approval checkpoint | [BOM review](00_BOM/BOM_v1.0_Review.pdf) · [Approval dialogue](00_BOM/BOM_Approval_and_AI_Dialogue.md) · [BOM workbook](00_BOM/Approved_BOM_v1.0.xlsx) |
| Filter the dashboards locally | [Procurement Manager](03_Dashboards/Procurement_Manager.html) · [COO](03_Dashboards/COO.html) · [CEO](03_Dashboards/CEO.html) |
| Print or preview the three dashboards | [Dashboard exports](03_Dashboards/Dashboard_Exports.pdf) |
| Check the sources and assumptions | [Evidence](04_Documentation/Evidence_and_Scope.md) · [Assumptions](04_Documentation/Assumptions_Register.csv) |
| Review logic and import steps | [KPI definitions](04_Documentation/KPI_Catalogue.md) · [Model and limitations](04_Documentation/Model_and_Validation.md) · [Power Query and relationships](04_Documentation/Power_Query_Guide.md) · [ERD](04_Documentation/ERD.md) |
| Verify dataset and checks | [Schema and counts](02_Analysis/table_counts.csv) · [Dictionary](04_Documentation/data_dictionary.csv) · [Validation](02_Analysis/validation.csv) · [Independent checks](02_Analysis/independent_checks.csv) |
| Inspect sourcing and stress tests | [Allocation](02_Analysis/sourcing_allocation.csv) · [Scenario results](02_Analysis/scenario_results.csv) · [Assumption reversal](02_Analysis/recommendation_threshold.csv) |
| Review AI use | [AI-use and correction log](04_Documentation/AI_Use_and_Corrections.md) |

## Reproduce

Python 3.10 or newer. Run from this directory. The generator uses seed 42 and writes the complete synthetic dataset to `01_Data/` and the analyses to `02_Analysis/`. It stops on failed validations. Keep the supplied `00_BOM/` inputs in place.

```bash
python -m pip install -r requirements.txt
python model.py
python describe_data.py
python build_workbook.py
python build_dashboards.py
python build_reports.py
python package_submission.py
```

The workbook includes preloaded analytical tables, filters and audit formulas. The supplied M queries must be imported through Excel to create refreshable connections. Dashboard slicers run in the three offline HTML files. Use a browser to open the extracted HTML files.

The horizon is November 2024–October 2026 by planned production month. The as-of date is 31 October 2026. External commitment and net invoices exclude modeled GST. Paid and open payables include it. Internal denim transfer value appears separately. The 18× scale is a teaching throughput assumption. Readiness is measured per call-off due to production, without simulation of line scheduling or actual lost output.

For GitHub, keep the three dashboards, export, requirements, model, README, BOM and documentation together in a Milestone 4 directory. The full generated CSVs are supplied here. The public repository should use synthetic records only.
