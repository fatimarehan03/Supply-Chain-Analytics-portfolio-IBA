# AI use and corrections

**Student request recorded:** “complete this portfolio milestone 4” for Nishat Mills and men's indigo jeans. The request supplied both earlier archives, the brief and the GitHub URL. It asked that the exact SKU wording come from the archives.

**Design instructions used:** The brief's master prompt provided the data design and audit requirements. The working input was Nishat Mills Limited (NML), SKU NML-MJ-IND-ST-W32L32, Men's 100% cotton indigo denim jeans, approved BOM NML-BOM-MJ-001 v1.0, assumed garment site NML-GAR-01 and upstream N-Denim Bhikki context, cutting/sewing/washing/drying/packing equipment, exactly 10,000 PO lines, 24 planned demand months and seed 42. The assistant used the prior student-approved BOM record rather than creating a new approval or dialogue. See the original BOM log for the actual checkpoint.

| Issue found | Correction performed |
|---|---|
| The archives use different fits and SKU codes. | Used the exact wording and stable material IDs from approved Milestone 2 v1.0. Documented the Milestone 3 difference. |
| The first generator run failed quantity and AP tests. Mixed pandas numeric columns were reassigned in positional order. | Reassigned the same ordered field selection after filling missing event totals. Re-ran primary/foreign key, lifecycle, quantity and SQL reconciliation tests. |
| Early outage cash comparisons looked favorable where buys went unfilled. | Added an explicit service penalty, compared service separately and reported both cash and risk-adjusted cost. |
| Supplier acceptance initially pooled unlike units. | Replaced it with the mean of per-line acceptance on inspected lines for mixed-material supplier scorecards. |
| Running Chromium for layout export failed because its binary was unavailable. | Generated the static PDF dashboard views directly from validated outputs. Tested filter logic separately with a JavaScript DOM harness. |

AI assisted with source review, Python, validation, Excel, dashboards and writing. Executed generator and independent SQLite checks are included. The original Milestone 2 approval is recorded in its log. No new student review, approval or independent calculation is attributed to the student for Milestone 4.
