# Evidence and scope

Illustrative model built from public information and synthetic data. Not company internal data.

| Tag | Claim or input | Evidence and model use |
|---|---|---|
| REAL | Nishat Mills Limited is PSX-listed under NML and operates in textile manufacturing and apparel. | PSX NML Company Profile, Business Description, checked 10 Dec 2026. [PSX](https://dps.psx.com.pk/company/NML) |
| REAL | Its N-Denim division describes a Bhikki denim operation and lists authentic 100% cotton denim and deep indigo among its offerings. | Company Denim page, introduction and Product Range, checked 10 Dec 2026. Supports denim and interunit sourcing as a plausible model. [Nishat Denim](https://nishatmillsltd.com/denim/) |
| REAL | The garment division describes sewing, wet processing, Tonello washing machines and Maino dryers. | Company Garments page, capacity and wet process, checked 10 Dec 2026. Supports the equipment classes and washer/dryer spare categories. [Nishat Garments](https://nishatmillsltd.com/garments/) |
| REAL | FY2026 standalone revenue was PKR 181.645 billion. This is company-wide context. | Nishat Mills Annual Report 2026, Directors’ Report p. 9, checked 10 Dec 2026. [Annual Report](https://nishatmillsltd.com/wp-content/uploads/2026/10/Annual-Report-2026.pdf) |
| ASSUMED | NML-GAR-01 is the modeled garment site. The SKU, W32 × L32 fit, 1.50 m usable denim width, wash recipe, buyer pack, approved alternates, capacity scales and supplier playbook are academic model settings. | Milestone 2 approved BOM v1.0, product master and requirements tables. |
| DERIVED | Gross shell requirement is approximately 1.4652 m per good pair. | 1.25 m net shell per cut kit ÷ 87.5% cutting yield ÷ 97.5% good-pair yield. [BOM lines](../00_BOM/bom_lines.csv) |
| SYNTHETIC | Every release, bid, contract, receipt, inspection, invoice, credit and payment was generated for this portfolio. | Seed 42. Identifiers and supplier labels are fictional and represent modeled source categories. |

The earlier sources and engineering comparators remain in the original BOM evidence register. The Milestone 3 archive describes a modeled regular-fit five-pocket zip-fly variant under `NML-JEAN-IND-3232`. Milestone 4 uses the exact wording, variant and material IDs from Milestone 2’s student-approved v1.0 BOM. Milestone 3 distribution quantities do not enter the purchase requirements.

## Product and procurement flow

Interunit denim or approved external roll supply → inspect shade, width and shrinkage → relax and cut with pocketing → sew and attach trims → rinse wash and dry → inspect and pack → freight service for domestic transfer toward export dispatch. See routing operations OP-10 through OP-80 and equipment links in `00_BOM/`. The model adds only a commercial price and a dispatch frequency to the existing SV-FREIGHT process link. It does not alter the physical BOM. Maintenance and utilities are outside the physical BOM. Utilities have no PO transaction in this model.

Planning releases a call-off against a category/month quantity; Budget approves the PR; Procurement runs an RFQ, contract call-off or emergency sourcing; it issues a PO after approval. Delivery and QA create separate GRN and inspection events. Rejections are quarantined and may prompt an NCR through corrective action. AP matches expected price, discount and accepted receipt quantity, posts credits where justified, blocks unresolved mismatches and pays valid invoices according to terms. Internal denim transfer uses a shadow commitment and receiving/QA, without external AP.
