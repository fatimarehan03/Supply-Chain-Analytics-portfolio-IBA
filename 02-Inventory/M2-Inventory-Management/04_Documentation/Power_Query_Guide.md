# Load the inventory model in desktop Excel

Fatima Rehan · ERP 29142 · MGT-353

1. Extract the ZIP and copy the full path of the folder containing `00_BOM` and `01_Data`.
2. In desktop Excel, open `02_Analysis/Inventory_Analytics.xlsx`. Use Data → Get Data → From Other Sources → Blank Query. In Power Query Editor, open Advanced Editor, paste `02_Analysis/Power_Query.m`, set `Root` to the extracted folder, and save the query as `InventoryModel` (connection only).
3. Create each required child query as a blank query. For example, enter `= InventoryModel[DailyFact]` in the formula bar to retrieve the daily fact. Repeat for `Item`, `Location`, `OrderFact`, `Exceptions`, `Costs` and `Suppliers`. Load the fact and dimensions to the workbook's Data Model. The supplied workbook uses audited static extracts for portability. The native queries can be enabled in desktop Excel with these steps.
4. Make unique one-to-many relationships from `Item[sku]` and `Location[location]` to the corresponding columns in `DailyFact` and `OrderFact`. Use a calendar dimension with unique dates if applying date slicers. Do not expand receipt rows into the daily fact. `OrderFact` already sums receipts at one row per PO.
5. A daily stock dashboard can filter site and class, and sum `inventory_value_PKR` for a single date. Plot daily snapshots or average them over time. For fill rate, use the finished-good SKU, then divide total fulfilled pairs by total gross pairs. For an operational PivotTable, use date/week and site by row, with the SKU or class slicers on the fact.
6. Compare the resulting view totals against Overview in the workbook and `02_Analysis/validation.json`. A blank actual receipt date denotes a genuinely open order. Missing lead statistics indicate too few completed orders, so the workbook uses the assumed lead time or zero observed variability.

The Power Query code has been supplied as editable M and was reviewed against the delivered schemas. Native Power Query refresh requires desktop Excel. The workbook's 26 item calculations and 10 holdout KPIs were independently recalculated and checked against Python.
