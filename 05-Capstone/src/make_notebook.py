"""Builds and executes notebooks/PO_Delay_Risk_Model.ipynb from capstone.py (run from the repo root)."""
import nbformat as nbf
from nbclient import NotebookClient
from pathlib import Path
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
md("""> Illustrative model built from public information and synthetic data. Not company internal data.

# Predicting which purchase orders will miss production

**MGT-353 Supply Chain Analytics · Final Capstone · Fatima Rehan · IBA Karachi**
Nishat Mills Limited (PSX: NML) · SKU NML-MJ-IND-ST-W32L32, men's 100% cotton indigo denim jeans

**Managerial question.** On the day a purchase-order line is released, can Procurement tell which lines will *not* be accepted and available by the date production needs them, so they can expedite the right ones?

**Data.** The 10,000 PO lines of Milestone 4 (`03- Network-Sourcing/M4-Procurement-Sourcing/01_Data/p2p_po_line_fact.csv`), linked to PR, RFQ, GRN, quality, invoice and payment events. All functions live in `05-Capstone/src/capstone.py`, so the dashboard and this notebook use the same code."""),
code("""import sys, json
from pathlib import Path
import numpy as np, pandas as pd, matplotlib.pyplot as plt
ROOT = Path.cwd().resolve()
while not (ROOT / "05-Capstone").exists(): ROOT = ROOT.parent
sys.path.insert(0, str(ROOT / "05-Capstone" / "src"))
import capstone as cs
pd.set_option("display.width", 140); pd.set_option("display.max_columns", 20)
f = cs.load_fact()
print(f"{len(f):,} PO lines, issued {f.issue_date.min():%d %b %Y} to {f.issue_date.max():%d %b %Y}; as-of {cs.AS_OF:%d %b %Y}")"""),
md("""## 1 · Define the target and guard against leakage

**Target (`target_miss_need`) = 1** when the line was due for production and was **not** fully accepted by its `required_by` date. This is what stops a cutting or sewing line; lateness against the supplier's own promise (OTIF) turned out to be close to random in this dataset (ROC-AUC about 0.52 in a first test), so it is not a useful planning target.

**Candidate signals** are restricted to what is known when the PO is issued, in six groups:
* **Date cushion:** buffer days (need date − promised date), promised lead time, need lead time.
* **Supplier history:** the supplier's miss rate, mean days late versus promise, and QA-rejection rate on lines received *before* this issue date.
* **Material history:** the material's miss rate and QA-rejection rate, same no-look-ahead rule.
* **Order size:** log quantity and whether the line is big enough to arrive in two lots.
* **Sourcing path:** PR-to-PO days, RFQ-to-award days, bid count, competitive flag, contract use, sourcing method, origin.
* **Context:** issue month, category, criticality, supplier ID.

**Excluded** because they are only known later: the line's own receipt dates and quantities, QA results, lead-time variance, delay driver, OTIF flags, NCRs, invoices and payments."""),
code("""d = cs.build_features(f)
print("Positive rate:", round(d.target_miss_need.mean()*100, 1), "%")
print(len(cs.NUM + cs.CAT), "candidate signals:", cs.NUM + cs.CAT)
d[["po_line_id","supplier_id","material_id","buffer_days","supplier_hist_late_days","material_hist_miss_rate","target_miss_need"]].head()"""),
code("""fig, ax = plt.subplots(figsize=(8,3.2))
g = d[d.open_line==0].groupby("buffer_days").target_miss_need.agg(["mean","size"])
g = g[g["size"]>=30]
ax.plot(g.index, g["mean"]*100, color="#257de0", lw=2)
ax.axvline(0, color="#666", ls="--", lw=1); ax.set_xlabel("Buffer days (need date − promised date)"); ax.set_ylabel("Missed need date, %")
ax.set_title("Lines promised after need almost always miss; even 0–2 days of buffer is risky")
ax.spines[["top","right"]].set_visible(False); plt.tight_layout(); plt.show()"""),
md("""## 2 · Design: rule first, model where the rule is blind

A first version used one classifier for every line. It scored well (ROC-AUC ≈ 0.86) but mostly re-discovered a business rule: *a line promised after its need date will miss.* That rule needs no model. So the design is now two stages:

1. **Stage 1, rule.** `buffer_days < 0` → flag outright. Each lateness bucket is scored with its training miss rate.
2. **Stage 2, model.** Lines with `buffer_days >= 0` are ones the rule calls safe, yet about 3 in 10 still miss. A classifier trained **only on those lines** ranks them. This is the part the rule cannot do, and the part the model is evaluated on.

**Split.** No shuffling. Lines issued before **1 May 2026** train; lines issued from **1 May 2026** test. The last three training months (Feb–Apr 2026) choose the stage-2 model and its threshold (rule + model ≈ 80% recall), which are then frozen. Three stage-2 candidates compete: logistic regression on buffer days only, logistic regression on all signals, and gradient boosting on all signals. A parsimony rule keeps the simplest candidate within 0.01 validation PR-AUC of the best."""),
code("""d, res, card, importance, lift, ablation, open_, scorer = cs.ml_module(f)
print(json.dumps({k: card[k] for k in ["train_period","test_period","train_rows","test_rows","segment_share_test",
      "segment_positive_rate_test","validation_pr_auc","algorithm","threshold","rule_rates"]}, indent=1))
res.drop(columns=["brier"]).round(3)"""),
md("""**Reading the comparison.** The rule alone is precise (89%) but catches about 61% of misses, and it scores 0.500 on lines it calls safe because it flags none of them. Rule + model catches about 82% of misses at 77% precision. The extra catches come from ranking safe-looking lines by how thin their buffer is. The single all-lines models reach similar overall numbers, but their headline AUC is mostly credit for the rule. Accuracy is not reported because, with a ~50% base rate, it hides the trade-off between missed late orders and wasted expediting."""),
md("""## 3 · What each signal adds where the rule is blind

The honest test of "does the model use more than one signal?" is an ablation on the lines the rule calls safe: give the model one group of signals at a time and measure ROC-AUC on the test months."""),
code("""ablation[["feature_set","roc_auc","pr_auc"]].round(3)"""),
code("""fig, ax = plt.subplots(figsize=(8,3.4))
a = ablation.iloc[::-1]
ax.barh(a.feature_set, a.roc_auc, color=["#f47230" if s.startswith("All features except") else "#257de0" for s in a.feature_set])
ax.axvline(0.5, color="#666", ls="--", lw=1); ax.text(0.505, -0.6, "coin flip", fontsize=8, color="#666")
ax.set_xlim(0.4, 0.8); ax.set_xlabel("ROC-AUC, test months, lines with buffer >= 0")
ax.set_title("Only the date cushion carries signal in this data")
ax.spines[["top","right"]].set_visible(False); plt.tight_layout(); plt.show()"""),
md("""**Finding.** Without the date cushion, the other 18 signals score about 0.52, close to a coin flip, and adding them to buffer days does not beat buffer days alone. This is a property of the data, not a modelling shortcut: the Milestone 4 generator (`03- Network-Sourcing/M4-Procurement-Sourcing/model.py`, `fulfill()`) draws delivery noise with the same spread for every supplier (supplier A is only about 0.6 days later on average) and gives every inspected lot the same 10% chance of QA rejection. No issue-day field can predict a random draw. Making supplier or material history matter would require real ERP history, or rewriting the synthetic generator to plant those effects, which would change Milestone 4's submitted results and make the model look good by construction. Neither is done here.

Permutation importance from the all-signals model tells the same story:"""),
code("""importance.head(8).round(4)"""),
code("""from sklearn.metrics import roc_curve, precision_recall_curve, confusion_matrix
known = d[d.open_line==0]; test = known[known.issue_date >= cs.SPLIT_DATE]
p = scorer.risk(test); y = test.target_miss_need
fig, axs = plt.subplots(1, 3, figsize=(13,3.6))
fpr, tpr, _ = roc_curve(y, p); axs[0].plot(fpr, tpr, color="#257de0", lw=2); axs[0].plot([0,1],[0,1], color="#c2c2c2", ls="--")
axs[0].set(title=f"ROC, all test lines (AUC {res.loc[res.model==card['algorithm'],'roc_auc'].iloc[0]:.3f})", xlabel="False positive rate", ylabel="True positive rate")
pr, rc, _ = precision_recall_curve(y, p); axs[1].plot(rc, pr, color="#f47230", lw=2); axs[1].axhline(y.mean(), color="#c2c2c2", ls="--")
axs[1].set(title="Precision vs recall", xlabel="Recall", ylabel="Precision")
axs[2].bar(range(1,11), lift.miss_rate.values[::-1]*100, color="#257de0"); axs[2].axhline(card["segment_positive_rate_test"], color="#666", ls="--", lw=1)
axs[2].set(title="Lines the rule calls safe: miss rate by risk decile", xlabel="Risk decile (10 = riskiest)", ylabel="%")
for a in axs: a.spines[["top","right"]].set_visible(False)
plt.tight_layout(); plt.show()
cm = confusion_matrix(y, scorer.flag(test))
print("Caught by rule:", card["caught_by_rule"], "· extra caught by model:", card["caught_by_model"])
pd.DataFrame(cm, index=["Actual: ready","Actual: missed"], columns=["Pred: ready","Pred: missed"])"""),
md("""**Errors that matter.** A false negative is a late line that was not expedited: production may stop for a line-stopping material. A false positive costs an unnecessary supplier call. Because a stopped line costs far more than a phone call, the threshold targets high recall (≈80%), accepting more false alarms. Because the chosen model has one input, it works as a cutoff. The table compares that cutoff with a wider check."""),
code("""cs.release_gate(d, scorer).round(3)"""),
md("""**Practical rule from stage 2:** *hold any line with 2 buffer days or less until the supplier confirms the date.* The 82% recall belongs to this cutoff. Widening it to under 5 days catches about 90% of late lines, but holds about two thirds of all orders."""),
md("""## 4 · Early-warning back-test at 30 September 2026

What would the register have shown on 30 Sep 2026 for lines due in the next 31 days? The model never saw these lines."""),
code("""inv, _ = cs.inventory_module(636)
ew, ew_sum = cs.early_warning(d, scorer, inv)
print(ew_sum)
ew.head(12)[["po_line_id","material_id","supplier_id","criticality","buffer_days","risk","trigger","band","actual_outcome"]].round(2)"""),
md("""The rule and the model each caught about half of the misses that were flagged on this slice, so the model earns its place. Recall on this small slice was only about 52%, so Low-band lines for critical materials still need a routine ASN check five days before need."""),
md("""## 5 · Today's register (as of 31 October 2026)"""),
code("""reg = cs.risk_register(open_, inv, scorer.threshold)
print(reg.band.value_counts().to_dict())
reg[["priority","po_line_id","material_id","supplier_id","criticality","required_by","days_to_need","open_qty","band","action"]].head(12)"""),
md("""All 26 open lines are already past their need date, so they are certain misses and go straight to expedite by rule; the model is not needed to rank them. The model's value is at PO release, before a line becomes overdue.

## 6 · Limitations
* Synthetic delays: the model learns the generator's logic, not Nishat Mills' real suppliers. In this data only the date cushion predicts misses.
* One SKU and 27 suppliers; supplier and material effects are tested but not present in this data.
* Threshold, buckets and bands are business choices; they should be revisited with real expediting costs.
* Retrain monthly and monitor recall on lines that actually miss."""),
]
nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
out = Path(__file__).resolve().parents[1] / "notebooks" / "PO_Delay_Risk_Model.ipynb"
NotebookClient(nb, timeout=600, resources={"metadata": {"path": str(out.parent)}}).execute()
nbf.write(nb, out); print("ok", out)
