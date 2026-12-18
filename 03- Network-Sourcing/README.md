# Network and Sourcing Analytics

Distribution network design and procurement analytics for MGT-353. Both milestones model the same Nishat Mills denim jeans family. Milestone 4 uses the approved BOM v1.0 and SKU NML-MJ-IND-ST-W32L32 from Milestone 2. Milestone 3 uses the same BOM v1.0 and SKU, carrying the Milestone 2 forecast, fabric usage, cost roll-up and finished-goods policy directly (see `M3-Distribution-Network/docs/Evidence_and_Provenance.md`).

> Illustrative models built from public information and synthetic data. Not company internal data.

<table>
<tr>
<td width="50%" valign="top"><a href="https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/03-%20Network-Sourcing/M3-Distribution-Network/dashboards/CEO.html"><img src="../assets/thumbs/m3-ceo.jpg" alt="Milestone 3 network CEO dashboard"></a><br><b>Milestone 3 · Distribution network</b><br><a href="https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/03-%20Network-Sourcing/M3-Distribution-Network/dashboards/CEO.html">CEO</a> · <a href="https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/03-%20Network-Sourcing/M3-Distribution-Network/dashboards/COO.html">COO</a> · <a href="https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/03-%20Network-Sourcing/M3-Distribution-Network/dashboards/Distribution.html">Distribution</a> · <a href="M3-Distribution-Network/docs/Management_Recommendation.pdf">Memo (PDF)</a></td>
<td width="50%" valign="top"><a href="https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/03-%20Network-Sourcing/M4-Procurement-Sourcing/03_Dashboards/CEO.html"><img src="../assets/thumbs/m4-ceo.jpg" alt="Milestone 4 procurement CEO dashboard"></a><br><b>Milestone 4 · Procurement and sourcing</b><br><a href="https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/03-%20Network-Sourcing/M4-Procurement-Sourcing/03_Dashboards/CEO.html">CEO</a> · <a href="https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/03-%20Network-Sourcing/M4-Procurement-Sourcing/03_Dashboards/COO.html">COO</a> · <a href="https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/03-%20Network-Sourcing/M4-Procurement-Sourcing/03_Dashboards/Procurement_Manager.html">Procurement manager</a> · <a href="M4-Procurement-Sourcing/04_Documentation/Management_Recommendation.pdf">Memo (PDF)</a></td>
</tr>
<tr>
<td valign="top"><a href="https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/03-%20Network-Sourcing/M3-Distribution-Network/dashboards/Distribution.html"><img src="../assets/thumbs/m3-distribution.jpg" alt="Milestone 3 distribution manager dashboard"></a><br>Distribution manager view</td>
<td valign="top"><a href="https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/03-%20Network-Sourcing/M4-Procurement-Sourcing/03_Dashboards/Procurement_Manager.html"><img src="../assets/thumbs/m4-procurement.jpg" alt="Milestone 4 procurement manager dashboard"></a><br>Procurement manager view</td>
</tr>
</table>

[← Portfolio site](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/)

## Portfolio Milestone 3: Distribution Network Optimisation

**Folder:** [`M3-Distribution-Network/`](M3-Distribution-Network/)
**Horizon:** January 2027 to December 2028

### Key finding

Moving the distribution point is worth doing only as a reversible pilot. Shifting from Sheikhupura (D0) to Lahore east (D1) cuts annualised landed cost from PKR 80.055m to PKR 79.743m with all 33,078 annual pairs still covered. That is a 0.4% saving (PKR 311,690 a year, PKR 201,690 in year one after setup), small enough that standby or dual-running charges, which the model excludes, could erase it. The bigger issue is continuity: outage coverage is only 79.8%, so D0 should stay callable as a fallback.

| Open | What it is |
|---|---|
| [Management recommendation](M3-Distribution-Network/docs/Management_Recommendation.pdf) | Two-page decision memo |
| Live dashboards | [Distribution Manager](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/03-%20Network-Sourcing/M3-Distribution-Network/dashboards/Distribution.html) · [COO](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/03-%20Network-Sourcing/M3-Distribution-Network/dashboards/COO.html) · [CEO](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/03-%20Network-Sourcing/M3-Distribution-Network/dashboards/CEO.html) · [PDF exports](M3-Distribution-Network/dashboards/Dashboard_Exports.pdf) · [network map](M3-Distribution-Network/dashboards/network_map.png) |
| [Excel workbook](M3-Distribution-Network/Nishat_Mills_Milestone_3.xlsx) | Scenario selector, cost reconciliation, PivotTables and sensitivity |
| [Milestone README](M3-Distribution-Network/README.md) | Folder guide and reproduction steps |

## Portfolio Milestone 4: Procurement and Sourcing Management Analytics

**Folder:** [`M4-Procurement-Sourcing/`](M4-Procurement-Sourcing/)
**Horizon:** November 2024 to October 2026, as of 31 October 2026

### Key finding

Price is not where this source-to-pay process loses most. Negotiated savings of PKR 44.21m were largely realised (PKR 42.31m), and residual invoice leakage is only PKR 1.21m. The real gap is timing: suppliers deliver on time and in full 51.2% of the time, and only 48.5% of call-offs are ready for the production need, with PKR 60.29m of AP overdue. The recommendation is a gated pilot of a qualified local backup source (55% primary, 45% backup) for denim, metal trims and critical MRO.

Caveat: in the baseline the backup mix only lifts production readiness from 49.1% to 50.7%. Its case rests mainly on supplier-failure and lead-time stress scenarios and on a modeled readiness penalty, so the pilot should be judged on readiness, not price.

| Open | What it is |
|---|---|
| [Management recommendation](M4-Procurement-Sourcing/04_Documentation/Management_Recommendation.pdf) | The decision and stress-test table |
| Live dashboards | [Procurement Manager](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/03-%20Network-Sourcing/M4-Procurement-Sourcing/03_Dashboards/Procurement_Manager.html) · [COO](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/03-%20Network-Sourcing/M4-Procurement-Sourcing/03_Dashboards/COO.html) · [CEO](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/03-%20Network-Sourcing/M4-Procurement-Sourcing/03_Dashboards/CEO.html) · [PDF exports](M4-Procurement-Sourcing/03_Dashboards/Dashboard_Exports.pdf) |
| [Excel workbook](M4-Procurement-Sourcing/Nishat_Mills_Milestone_4.xlsx) | Procurement workbook with audit formulas |
| [Milestone README](M4-Procurement-Sourcing/README.md) | Folder guide and reproduction steps |
