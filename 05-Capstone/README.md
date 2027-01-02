# 05 · Final Capstone: Supply Chain Control Tower

**Fatima Rehan · IBA Karachi · MGT-353 Supply Chain Analytics · Faisal Jalal · Demonstration: 31 December 2026**
**Nishat Mills Limited (PSX: NML)** · men's 100% cotton indigo denim jeans (SKU NML-MJ-IND-ST-W32L32, BOM v1.0)

> Illustrative model built from public information and synthetic data. Not company internal data.

<table>
<tr>
<td width="50%" valign="top"><a href="https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/05-Capstone/dashboard/Control_Tower.html"><img src="../assets/thumbs/ct-exec.jpg" alt="Control Tower CEO overview"></a><br><b>Control Tower</b> · <a href="https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/05-Capstone/dashboard/Control_Tower.html">open live</a> · <a href="dashboard/Control_Tower.html">offline file</a></td>
<td width="50%" valign="top"><a href="https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/05-Capstone/presentation/Capstone_Presentation.html"><img src="../assets/thumbs/deck.jpg" alt="Title slide of the capstone presentation"></a><br><b>Presentation</b> · <a href="https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/05-Capstone/presentation/Capstone_Presentation.html">open live</a> · <a href="presentation/Capstone_Presentation.pdf">PDF backup</a></td>
</tr>
</table>

[← Portfolio site](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/)

## Open the control tower

**[▶ Live Control Tower](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/05-Capstone/dashboard/Control_Tower.html)** · offline copy: [`dashboard/Control_Tower.html`](dashboard/Control_Tower.html) (download and double-click; no internet or software needed)

Seven views: **CEO overview**, **Procurement & suppliers**, **Inventory & demand**, **Predictive risk**, **Decision challenge** (live sliders), **Risk & ESG**, and **Method & data**. Keyboard: Tab to the view bar, then ← → to switch views. Every chart has a "Show data table" option and a dark mode.

## Business problem and answer

**Problem.** The jeans SKU loses service because materials arrive after production needs them, even though forecasts are reasonable and prices hold to contract.

| Layer | Question | Answer from the data |
|---|---|---|
| Descriptive | What is happening? | PKR 1,517m committed spend; supplier OTIF 51.2%; only **48.5%** of PO lines ready by the need date; 19 of 26 item-locations at or below the Milestone 2 ROP (16 at the forecast rate); PKR 60.3m payables overdue |
| Diagnostic | Why? | The buffer between promised date and need date drives misses: lines promised after need almost always miss, and lines with 0–2 days of buffer are still risky. Prices are not the issue (PPV −PKR 0.74m, leakage PKR 1.21m) |
| Predictive | What is likely next? | Rule + model triage at PO release catches 82% of misses at 77% precision on unseen months; the model adds 254 catches among lines the rule calls safe |
| Prescriptive | What should management do? | (1) Expedite the 26 open lines already past need date, 11 of them line-stopping; (2) release 15 replenishment lots worth PKR 1.14m, hold 3 that clear their reorder point at the forecast rate, and move to the daily position trigger (fill 66.9% → 98.7% in Milestone 2); (3) hold any PO with 2 buffer days or less until the supplier confirms the date, and qualify a local backup source (Milestone 4) |

Recommendations are documented business rules fed by model outputs; they are not mathematical optimisation (optimisation was done in Milestones 3 and 4).

## How the modules connect

```
Milestone 1 forecast ──► BOM v1.0 ──► Milestone 2 inventory ──► Milestone 4 procurement ──► PO risk model ──► Control Tower actions
636 pairs/week          1.465 m       ROP, safety stock,         10,000 PO lines,           miss-need risk     expedite / replenish /
(SES α 0.60)            denim/pair    position vs ROP            OTIF, readiness, AP        per PO line        review sourcing
```

Milestone 4 uses an 18× plant-throughput teaching scale over Milestone 2's single-line demand, so the control tower compares rates and percentages across modules rather than raw quantities. Milestone 3 network flows feed the transport-emission and network-risk indicators.

### Does the forecast change the reorder decision?

Yes. Milestone 2 set its published reorder points from past planned output, about 123 pairs a day. That figure counts pairs again when the line failed to make them, so it sits above both orders (about 90 a day) and the Milestone 1 forecast (about 91 a day). `src/capstone.py` runs the same formula at forecast × BOM:

| | Milestone 2 rate | Forecast rate |
|---|---|---|
| Items at or below ROP | 19 of 26 | 16 of 26 |
| Denim ROP | 3,743 m | 2,761 m |
| Raw materials at or below ROP, demand +20% | 19 of 25 (denim tips) | 17 of 25 (rivets and size labels tip; denim does not) |

So 15 lots are released now, and 3 (TR-RIVET, TR-SIZE, PK-TAPE) are held. Nine of the 15 materials already have an open PO to check first. Milestone 2's submitted values are unchanged.

## Machine learning: which POs will miss production?

| Item | Detail |
|---|---|
| Target | PO line not accepted and available by its production need date (`required_by`). Lateness to supplier promise was tested first and was close to random (ROC-AUC ≈ 0.52), so it was rejected as a target |
| Design | Two stages. **Rule:** a line promised after its need date is flagged outright (87.5% of such training lines missed). **Model:** lines with buffer ≥ 0, which the rule calls safe although 31.5% still miss, are ranked by a classifier trained only on those lines. The first version used one classifier for all lines; its AUC was mostly credit for the rule, so it was replaced |
| Signals tested | 21 facts known at PO issue, in six groups: date cushion (buffer days, promised and need lead times), supplier history (miss rate, mean days late, QA-rejection rate on earlier receipts), material history, order size, sourcing path, context (month, category, criticality, supplier) |
| Leakage guard | Receipt dates and quantities, QA, lead-time variance, delay driver, OTIF flags, NCR, invoice and payment fields are excluded |
| Split and selection | Time-based: train on 7,647 lines issued 15 Oct 2024–30 Apr 2026, test on 2,327 lines issued 1 May–25 Oct 2026. Feb–Apr 2026 picks the stage-2 model (three candidates; simplest within 0.01 validation PR-AUC wins) and the threshold for ~80% combined recall, then both are frozen |
| Result (test) | Rule + model: recall 82.0%, precision 77.0%, ROC-AUC 0.859; 736 misses caught by the rule and 254 more by the model; 218 misses not flagged, 296 false alarms. Rule alone: precision 89%, recall 61%. On lines the rule calls safe the model scores ROC-AUC 0.729, where the rule scores 0.500 |
| What each signal adds | On lines the rule calls safe: buffer days alone 0.729; all 21 signals 0.715; all signals except the date cushion 0.520 (coin flip). Only the date cushion predicts misses here, because the Milestone 4 generator draws QA rejections and delivery noise at random. Supplier-specific drivers need real ERP history to test. See `outputs/ml_signal_ablation.csv` |
| Release check | With one input the model works as a cutoff: it flags lines with 2 buffer days or less. Widening the check to under 5 days catches 89.9% of late lines, but precision falls to 68.4% and 68.2% of all lines are held. See `outputs/release_gate.csv` |
| Early-warning back-test | On 30 Sep 2026 the rule flagged 12 lines (11 missed) and the model 20 more (11 missed). High-band lines missed 84.2% of the time vs 21.7% for Low-band; recall on that small slice was 52% |

Walk-through with charts: [`notebooks/PO_Delay_Risk_Model.ipynb`](notebooks/PO_Delay_Risk_Model.ipynb).

## Executive decision challenge (pre-computed; also live on the dashboard)

| Scenario | Effect |
|---|---|
| Demand +20% | 19 of 25 raw materials at or below ROP (+1 on a base of 18: denim tips); PKR 0.94m more ROP stock. At the forecast rate, 17 of 25 and denim does not tip |
| Supplier lead time +7 days | 20 at or below ROP (+2: denim and thread); PKR 1.58m more ROP stock |
| Both together | 21 at or below ROP (+3); PKR 2.83m more ROP stock |
| Inventory −10% target | Target cut PKR 0.11m, but only PKR 0.015m sits above ROP: cutting 10% now would breach ROP. Fix readiness first |
| Critical material delay | 11 open high-criticality lines; denim cover only 6.0 days against a 13.5-day lead time |
| Five POs needing attention | PL09652 TR-BUTTON, PL09638 TR-ZIP, PL09642 TR-ZIP, PL09778 TR-SIZE, PL09735 TR-CARE (all past need date) |

## Folder guide

| Path | Contents |
|---|---|
| [`dashboard/Control_Tower.html`](dashboard/Control_Tower.html) | Self-contained interactive control tower |
| [`notebooks/PO_Delay_Risk_Model.ipynb`](notebooks/PO_Delay_Risk_Model.ipynb) | Executed ML notebook |
| [`src/capstone.py`](src/capstone.py) | Integration model, ML, risk register, scenarios, ESG; writes `outputs/` |
| [`src/build_control_tower.py`](src/build_control_tower.py) · [`src/control_tower_template.html`](src/control_tower_template.html) | Builds the dashboard from `outputs/control_tower_data.json` |
| [`src/make_notebook.py`](src/make_notebook.py) | Rebuilds and executes the ML notebook from the same code |
| [`outputs/`](outputs/) | Risk registers, model comparison and card, signal ablation, feature importance, lift, inventory actions, supplier ranking, scenarios |
| [`docs/Capstone_Report.md`](docs/Capstone_Report.md) | Company overview, supply chain map, data integrity, KPI definitions, recommendations and value |
| [`presentation/Capstone_Presentation.html`](presentation/Capstone_Presentation.html) · [`.pdf`](presentation/Capstone_Presentation.pdf) · [notes PDF](presentation/Capstone_Presentation_Notes.pdf) | Final presentation: 12 slides with word-for-word speaker notes (press N, or print the notes PDF), keyboard controls, links into each Control Tower tab, and a PDF offline backup |
| [`presentation/How_It_Was_Built.html`](presentation/How_It_Was_Built.html) · [`.pdf`](presentation/How_It_Was_Built.pdf) · [notes PDF](presentation/How_It_Was_Built_Notes.pdf) | Companion deck on method: the data spine, the build pipeline and its checks, the errors caught in review, and three numbers to recompute live. 12 slides with speaker notes |
| [`docs/Demo_Script.md`](docs/Demo_Script.md) | 20-minute live demo plan and prepared answers for the decision challenge |

## Reproduce

```bash
pip install -r 05-Capstone/requirements.txt
python 05-Capstone/src/capstone.py            # rebuilds outputs/ and 04-risk-esg/outputs/
python 05-Capstone/src/build_control_tower.py # rebuilds dashboard/Control_Tower.html
python 05-Capstone/src/make_notebook.py       # re-executes notebooks/PO_Delay_Risk_Model.ipynb
python tools/build_site.py                    # redraws site and deck charts; checks slide figures against the data
node tools/export_deck.js                     # optional: PDF backup of the deck (needs Playwright)
```

Run from the repository root (seed 42). The script reads Milestone 2, 3 and 4 files in place, so keep the repository structure intact.

## Limitations

All transactions are synthetic; the ML model learns the generator's logic, not real supplier behaviour. In this data only the date cushion predicts misses, because the Milestone 4 generator draws QA rejections and delivery noise at random; supplier- and material-specific drivers can only be tested on real ERP history. Stock is counted on 4 Oct 2026 and purchase orders on 31 Oct 2026, and Milestone 4's 18× scale means open PO quantities are not netted from the recommended lots. Every open PO line at the as-of date is already past need, so today's expedite list is rule-based and the model's value is shown by back-test. Scenarios move Milestone 2's own reorder points by the change the normal approximation gives, which is weak for intermittent MRO spares. To validate with real data, Nishat Mills would need ERP PO history with need dates, receipt and QA timestamps, actual stock positions, and line-stoppage logs.

## Authorship and AI use

Prepared by Fatima Rehan. AI assistance and the checks applied to it are disclosed in [`docs/AI_Use_Log.md`](docs/AI_Use_Log.md).
