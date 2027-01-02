# 04 · Supply Chain Risk and Sustainability (ESG)

> Illustrative model built from public information and synthetic data. Not company internal data.

<a href="https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/05-Capstone/dashboard/Control_Tower.html#risk"><img src="../assets/thumbs/ct-risk.jpg" alt="Risk and ESG tab of the Control Tower: likelihood by impact heat map and ESG indicators" width="100%"></a>

**[▶ Open the live heat map](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/05-Capstone/dashboard/Control_Tower.html#risk)** (Control Tower, Risk &amp; ESG tab) · [← Portfolio site](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/)

The course has no separate milestone brief for this module; the capstone guidelines ask for "relevant risks and sustainability indicators". This folder holds both, computed from the Milestone 1–4 data by [`05-Capstone/src/capstone.py`](../05-Capstone/src/capstone.py) and shown live on the [Control Tower · Risk & ESG tab](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/05-Capstone/dashboard/Control_Tower.html#risk).

## Key finding

Supply timing is the dominant risk, not price or sustainability. Only 48.5% of PO lines are ready by the production need date (score 25/25, Critical), and 19 of 26 item-locations sit at or below their Milestone 2 reorder point, or 16 at the forecast rate (score 16/25, High). Outbound transport emissions are small, about 62 g CO2e per pair (roughly 4 t over 24 months), so the network decision in Milestone 3 should be made on cost and continuity rather than carbon.

## Files

| File | What it is |
|---|---|
| [`outputs/risk_register.csv`](outputs/risk_register.csv) | 10 risks with likelihood and impact (1–5), score, rating, evidence from the data, mitigation, review trigger and owner |
| [`outputs/esg_indicators.csv`](outputs/esg_indicators.csv) | Environmental, social and governance indicators with value, unit, basis and provenance tag |

## Risk scoring

Score = likelihood × impact, each 1–5. Ratings: 1–6 Low, 7–12 Medium, 13–19 High, 20–25 Critical. Likelihood is set from observed rates where the data has them (for example R1 uses the 48.5% ready-by-need rate) and from judgement otherwise; the evidence column says which.

| ID | Risk | Score | Rating |
|---|---|---|---|
| R1 | Late supplier deliveries starve production | 25 | Critical |
| R2 | Critical materials below reorder point | 16 | High |
| R5 | Payables backlog damages supplier relationships | 12 | Medium |
| R9 | Machine spare stockout stops a line | 12 | Medium |
| R3 | Denim single-site dependency (N-Denim interunit) | 10 | Medium |
| R4 | Forecast bias in buyer-driven export demand | 9 | Medium |
| R6 | FX and imported material cost shock | 9 | Medium |
| R7 | Quality escapes from suppliers | 6 | Low |
| R10 | Outbound transport emissions and fuel cost | 6 | Low |
| R8 | Distribution DC switch disrupts service | 4 | Low |

## ESG indicators

| Pillar | Indicator | Value | Basis |
|---|---|---|---|
| E | Outbound road CO2e, Milestone 3 plans | 3.9–4.2 t over 24 months (60–64 g/pair) | pairs × road km × **0.85 kg/pair (assumed, same as Milestone 3; range 0.6–0.9)** × **0.10 kg CO2e/t-km (assumed, 0.06–0.15)** |
| E | Local share of external spend | 96.3% | Milestone 4 origin field |
| E | Received material rejected at QA | 0.5% | Milestone 4 rejected ÷ received |
| S | Supplier invoices overdue | 38.9% of open AP | Late payment hurts small local suppliers |
| G | Competitively sourced PO lines | 35.0% | Milestone 4 competitive flag |
| G | Supplier concentration (HHI) | 1,771 (moderate; top 3 = 61.8%) | External spend shares |
| E | Water and energy per pair | not modelled | Needs metered dyeing and wash-line data; left as a data gap rather than invented |

## Limitations

Emission factors and pair weight are assumptions, so treat CO2e as an order of magnitude. Denim dyeing and finishing are the largest environmental impacts of jeans, and this dataset does not contain them. Real validation would need utility meter readings, freight invoices with weights, and supplier audit results.
