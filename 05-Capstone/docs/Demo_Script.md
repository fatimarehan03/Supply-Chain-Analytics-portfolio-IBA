# Capstone live demonstration plan (20 minutes)

Open `05-Capstone/dashboard/Control_Tower.html` from a local copy before the session (it works offline), with the live link as backup. Test both before you present.

| Time | Segment | Show | Say |
|---|---|---|---|
| 0:00–2:00 | Company and problem | CEO overview header and the three actions | One SKU, one problem: materials arrive after production needs them. 48.5% ready by need. |
| 2:00–4:00 | Data and framework | Method & data tab, "How the modules connect" strip | M1 forecast → BOM → M2 ROP → M4 POs → ML alert. Synthetic (seed 353 in M1, 42 elsewhere), every number traceable to `outputs/`. |
| 4:00–9:00 | Live dashboard | Procurement (filter Origin = Import), Inventory (filter Status = Reorder now), Risk & ESG heat map | Price is fine, time is not. 19 items at or below ROP, 16 at the forecast rate; release 15 lots. R1 is the only Critical risk. |
| 9:00–12:00 | Machine learning | Predictive risk tab: tiles, lift chart, comparison table, model card | Target, rule then model, time split, what the model adds (254 extra catches, AUC 0.729 where the rule is blind), signal ablation, recall vs precision, back-test. |
| 12:00–15:00 | Scenarios and recommendations | Decision challenge sliders | Run the challenge the panel asks for (below). |
| 15:00–20:00 | Q&A | Any tab | Use the answers below. |

## Prepared answers to the executive decision challenge

* **Demand +20%:** set sliders to +20% / 0 days. 19 of 25 raw materials at or below ROP (+1 on the base of 18; the CEO overview's 19 of 26 also counts the finished-goods line), PKR 0.94m more stock in ROP. The item that tips is denim (DM-DENIM), the line-stopping material. At the forecast rate it does not tip (17 of 25; rivets and size labels do), so check the rate before releasing a denim lot.
* **Supplier lead time +7 days:** 0% / +7. 20 of 25 at or below ROP (+2: denim and thread), PKR 1.58m more ROP stock. Both together: 21 (+3), PKR 2.83m. Lead time hurts more than demand because σDLT grows with L.
* **Five POs need immediate attention:** Predictive risk → open-lines table (sorted by criticality and need date): PL09652 TR-BUTTON, PL09638 TR-ZIP, PL09642 TR-ZIP, PL09778 TR-SIZE, PL09735 TR-CARE. All are past need; call supplier, confirm dispatch, re-sequence production.
* **10% inventory reduction target:** slider 10%. Only about PKR 0.015m sits above ROP, so a 10% cut would breach ROP on most items. Recommend: no blanket cut; cut slow movers (MR-WSEAL, MR-DIE) and revisit after readiness improves.
* **Critical material delay (denim):** denim cover is 6.0 days against a 13.5-day lead time. Expedite the interunit transfer, pull forward the backup source, and protect the A-class SKU.

## Role scenarios

* **Procurement manager:** Predictive risk → early-warning register, filter Band = High, Criticality = High. Pick the top line, show risk %, buffer days, action and actual outcome.
* **Inventory manager:** Inventory tab, filter Status = Reorder now, sort by Order PKR; explain position vs ROP and the lot.
* **CEO:** CEO overview, the three numbered actions. Pocketing (PL09626) had almost no stock on 4 Oct, so check it first.

## Likely questions

* *Why not predict OTIF?* Tested first: ROC-AUC ≈ 0.52 on this data, no better than chance; the need date is what stops production.
* *Isn't the model just the buffer rule?* The rule handles lines promised after need. The model only scores lines the rule calls safe, and there it ranks risk (AUC 0.729 vs 0.500), lifting recall from 61% to 82%. With one input it works as a cutoff at 2 buffer days or less. Supplier, material, size and sourcing signals were tested and add nothing in this synthetic data; the ablation chart shows it.
* *Why is accuracy not shown?* With a ~50% base rate, accuracy hides the false-negative cost; recall and precision are shown instead.
* *Is this optimisation?* No. The prescriptions are documented rules; optimisation was used in Milestones 3 and 4 (the network model and the sourcing model).
