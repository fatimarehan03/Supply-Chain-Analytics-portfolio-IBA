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
| DERIVED | Base demand uses 636.1065 pairs/week × 52, rounded to 33,078 pairs annually. Each year was allocated using normalized seasonality and zone shares. | Milestone 2 carry-forward forecast reference, `upstream/forecast_reference.csv` |
| DERIVED | The M2 experiment values finished goods at PKR 2,311.76 and models 98% service, a two-day replenishment lead, 80.423 safety-stock pairs and a 261-pair normal ROP. | `upstream/fg_policy_reference.csv`, EXP-FG row |
| SYNTHETIC | Buyer release lines, batch allocation, promised and delivery dates, delay and damage processes use seed 42. Network allocations are solver outputs on assumed inputs. | `model.py`, `data/` and `outputs/` |

Public facts describe Nishat's capability and aggregate scale. No public source establishes this exact model SKU, reserved production hours, actual DC footprint, customer geography, shipping rates or finished-goods policies. The annual report capacity is used only as an order-of-magnitude check. The annual 49,617 m implicit in 33,078 pairs is about 0.34% of reported denim capacity, with no claim about real company allocation.

## Product and BOM linkage

- The model uses the same approved BOM as Milestones 2 and 4: **NML-BOM-MJ-001 v1.0** for SKU **NML-MJ-IND-ST-W32L32** (men's 100% cotton indigo denim jeans, straight fit, W32 × L32). One pair per individual pack and 20 pairs per export carton come from its product master. Gross shell-denim usage is 1.465 m per finished pair from the BOM's 1,000-pair requirements explosion. See `upstream/bom_lines.csv`, `product_master.csv` and `requirements_1000.csv`, copied unchanged from `02-Inventory/M2-Inventory-Management/00_BOM/`.
- Forecast scale (Milestone 1 SES forecast, `upstream/forecast_reference.csv`) and the EXP-FG finished-goods safety stock, reorder point and holding rate (`upstream/fg_policy_reference.csv`) are carried from Milestone 2 for the same SKU.
- Volume uses packed pairs. Twenty pairs are one carton and 120 pairs are six cartons in one reserved pooled carrier slot. The original BOM does not state shipping mass. This model assumes 0.85 kg gross per packed pair, including allocated packaging, or 17 kg/carton and 0.00085 tonnes/pair.
- The BOM cost roll-up gives PKR 1,763.48/pair for direct materials and packaging. The M2 finished-goods standard value of PKR 2,311.76 is the P1 production cost and inventory valuation; the PKR 548.28 difference is an illustrative conversion residual (cutting, sewing, washing labour and overhead). P2 adds PKR 29/pair. Validate both rates before relying on absolute cost.
- Finished goods are the only shipped SKU. Yarn, fabric input, trims, dye, spares and machinery are upstream. The fabric-input limit uses the BOM v1.0 gross metres per pair. Import and upstream fabric pins appear on the map for context.
