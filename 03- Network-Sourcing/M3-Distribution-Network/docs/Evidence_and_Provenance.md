# Public evidence and provenance

Illustrative model built from public information and synthetic data. Not company internal data.

| Tag | Claim or modelling use | Source and location |
| --- | --- | --- |
| REAL | Nishat Mills Limited is PSX-listed under NML. Business includes textile manufacture. | [Pakistan Stock Exchange company profile](https://dps.psx.com.pk/company/NML), Business Description |
| REAL | Nishat Mills operates N-Denim at Bhikki, Sheikhupura. The public range includes authentic 100% cotton denim and deep indigo options. The company describes rope dyeing and names loom, dyeing and finishing equipment suppliers. | [Nishat Mills Denim](https://nishatmillsltd.com/denim/), Blu & Beyond and Product Range |
| REAL | FY2026 separate statements disclose 14.4 million metres of annual denim capacity, based on the stated shifts. The 2025 comparison is 9.6 million metres on a different shift basis. | [Nishat Annual Report 2026](https://nishatmillsltd.com/wp-content/uploads/2026/10/Annual-Report-2026.pdf#page=114), printed p. 113, Note 48 |
| REAL | The report states that apparel capacity is indeterminable in the financial report because of product mix, process and order lengths. Annual revenue is reported by region at company level and cannot establish SKU demand. | [Nishat Annual Report 2026](https://nishatmillsltd.com/wp-content/uploads/2026/10/Annual-Report-2026.pdf#page=115), Note 48 continuation and Note 47.2 |
| REAL | The company has a garment division. Its capabilities support the feasibility of making a jeans SKU within a textile/apparel model. | [Nishat Mills Garments](https://nishatmillsltd.com/garments/), division overview |
| ASSUMED | Exact jeans SKU, packed-pair technical BOM, textile-input allocation, conversion and all operations rates and sites are planning constructs. Bhikki's public context supports upstream supply. Lahore Apparel is the modelling production area. Faisalabad tolling and every forwarder handoff are simulated. | Assignment 1 source CSVs and `assumptions_register.csv` |
| DERIVED | Base demand uses 636.1065 pairs/week × 52, rounded to 33,078 pairs annually. We allocated each year using normalized seasonality and zone shares. | Milestone 2 carry-forward forecast reference, `upstream/forecast_reference.csv` |
| DERIVED | The M2 experiment values finished goods at PKR 2,311.76 and models 98% service, a two-day replenishment lead, 80.423 safety-stock pairs and a 261-pair normal ROP. | `upstream/fg_policy_reference.csv`, EXP-FG row |
| SYNTHETIC | Buyer release lines, batch allocation, promised and delivery dates, delay and damage processes use seed 42. Network allocations are solver outputs on assumed inputs. | `model.py`, `data/` and `outputs/` |

Public facts describe Nishat's capability and aggregate scale. No public source establishes this exact model SKU, reserved production hours, actual DC footprint, customer geography, shipping rates or finished-goods policies. The annual report capacity is used only as an order-of-magnitude check. The annual 49,617 m implicit in 33,078 pairs is about 0.34% of reported denim capacity, with no claim about real company allocation.

## Product and inventory crosswalk

- The separately uploaded Assignment 1 BOM is student-approved version 1.0, effective 2027-01-01. It defines SKU **NML-JEAN-IND-3232**, a regular-fit five-pocket model, and uses one piece per individual bag, 20 per carton. BOM-PANELS uses 1.20 m at 80% yield, or 1.50 gross m per finished pair, before yarn-level yield calculations. See `upstream/bom_lines.csv` and `bom_header.csv`.
- The Milestone 2 archive labels its similar illustrative product **NML-MJ-IND-ST-W32L32**, a straight-fit variant with its own BOM and cost structure. We carried the comparable packed pair forecast and EXP-FG inventory policy through a disclosed modelling crosswalk. The standalone Assignment 1 product structure and consumption rates remain the upstream authority. The supplied Milestone 1 AI log confirms the same broad jeans product family.
- Volume uses packed pairs. Twenty pairs are one carton and 120 pairs are six cartons in one reserved pooled carrier slot. The original BOM does not state shipping mass. This model assumes 0.85 kg gross per packed pair, including allocated packaging, or 17 kg/carton and 0.00085 tonnes/pair.
- The source BOM estimates PKR 840.26/pair for materials and packaging. For distribution comparisons, retain the M2 calibrated finished value of PKR 2,311.76 as the P1 cost and inventory valuation. The PKR 1,471.50 difference is an illustrative conversion/calibration residual. P2 adds PKR 29/pair. Validate both rates before relying on absolute cost.
- Finished goods are the only shipped SKU. Yarn, fabric input, trims, dye, spares and machinery are upstream. A fabric-input limit uses the A1 gross metres per pair. Import and upstream fabric pins appear on the map for context.
