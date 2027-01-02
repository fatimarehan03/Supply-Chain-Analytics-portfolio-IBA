"""Capstone integration model for the Nishat Mills denim jeans portfolio.

Reads the outputs of Milestones 1-4 that already sit in this repository and builds:

* the forecast -> BOM -> inventory -> procurement chain,
* a purchase-order "miss the production need date" risk model (scikit-learn),
* a prioritised risk register for open purchase-order lines,
* executive decision-challenge scenarios,
* the risk register and ESG indicators for 04-risk-esg,
* one JSON file that feeds the offline Control Tower dashboard.

Illustrative model built from public information and synthetic data. Not company internal data.
Run from the repository root or from 05-Capstone:  python 05-Capstone/src/capstone.py
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, brier_score_loss, confusion_matrix,
                             precision_score, recall_score, roc_auc_score, roc_curve,
                             precision_recall_curve)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

SEED = 42
DISCLOSURE = "Illustrative model built from public information and synthetic data. Not company internal data."
ROOT = Path(__file__).resolve().parents[2]
CAP = ROOT / "05-Capstone"
OUT = CAP / "outputs"
RISK_OUT = ROOT / "04-risk-esg" / "outputs"
M2 = ROOT / "02-Inventory" / "M2-Inventory-Management"
M3 = ROOT / "03- Network-Sourcing" / "M3-Distribution-Network"
M4 = ROOT / "03- Network-Sourcing" / "M4-Procurement-Sourcing"
AS_OF = pd.Timestamp("2026-10-31")
SPLIT_DATE = pd.Timestamp("2026-05-01")      # train: PO lines issued before; test: issued on/after
VALID_FROM = pd.Timestamp("2026-02-01")      # last 3 train months used to pick the threshold
TARGET_RECALL = 0.80


def read(path: Path, **kw) -> pd.DataFrame:
    return pd.read_csv(path, encoding="utf-8-sig", **kw)


def r(x, n=1):
    """Round for JSON: no more decimals than management needs."""
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return None
    return round(float(x), n)


# --------------------------------------------------------------------------- 1. Forecast
def forecast_module():
    weekly = read(M2 / "01_Data" / "m1_weekly_input.csv", skiprows=1, parse_dates=["Week_Start_Date"])
    fwd = read(M2 / "00_BOM" / "m1_forecast_input.csv", parse_dates=["week_start"])
    y = weekly["Actual_Demand"].astype(float).to_numpy()
    n_test = 12
    train, test = y[:-n_test], y[-n_test:]

    # Simple exponential smoothing fitted on the training weeks only; flat multi-step forecast.
    alpha = 0.6
    level = train[0]
    for v in train[1:]:
        level = alpha * v + (1 - alpha) * level
    fc = np.full(n_test, level)
    err = test - fc                               # Error = Actual - Forecast
    mad = np.mean(np.abs(err))
    wape = np.abs(err).sum() / test.sum()
    metrics = dict(method="SES alpha 0.6 (fitted on first 92 weeks)", holdout_weeks=n_test,
                   MAD=r(mad), MAPE_pct=r(np.mean(np.abs(err) / test) * 100),
                   WAPE_pct=r(wape * 100), RMSE=r(np.sqrt(np.mean(err ** 2))),
                   bias=r(err.mean()), tracking_signal=r(err.sum() / mad, 2),
                   accuracy_pct=r((1 - wape) * 100))
    hist_err = weekly["Actual_Demand"] - weekly["Historical_Forecast"]
    metrics["historical_forecast_WAPE_pct"] = r(hist_err.abs().sum() / weekly["Actual_Demand"].sum() * 100)

    series = [dict(week=d.strftime("%Y-%m-%d"), actual=int(a), prior_forecast=int(f),
                   promo=int(p), event=int(e), stockout=int(s), note=(x if isinstance(x, str) else ""))
              for d, a, f, p, e, s, x in zip(weekly.Week_Start_Date, weekly.Actual_Demand,
                                             weekly.Historical_Forecast, weekly.Promo_Flag,
                                             weekly.Event_Flag, weekly.Stockout_Flag,
                                             weekly.Exceptional_Event)]
    holdout = [dict(week=d.strftime("%Y-%m-%d"), actual=int(a), forecast=r(f, 0))
               for d, a, f in zip(weekly.Week_Start_Date.iloc[-n_test:], test, fc)]
    forward = [dict(week=d.strftime("%Y-%m-%d"), forecast=r(f, 0)) for d, f in zip(fwd.week_start, fwd.forecast_pairs)]
    return dict(series=series, holdout=holdout, forward=forward, metrics=metrics,
                train_end=weekly.Week_Start_Date.iloc[-n_test - 1].strftime("%Y-%m-%d"),
                weekly_forecast_pairs=r(fwd.forecast_pairs.mean(), 0),
                horizon_weeks=len(fwd))


# --------------------------------------------------------------------------- 2. BOM + inventory
def normal_rop(df: pd.DataFrame, dmul=1.0, add_lt=0.0):
    """Milestone 2's formula: d*L + z*sqrt(L*sd^2 + d^2*sL^2), with demand scaled by dmul and add_lt extra days."""
    d, sd, lt = df.mean_daily * dmul, df.sd_daily * dmul, df.lead_days + add_lt
    return d * lt + df.z * np.sqrt(lt * sd ** 2 + d ** 2 * df.lead_sd ** 2)


def inventory_module(weekly_fc_pairs: float):
    pol = read(M2 / "02_Analysis" / "policy_calculations.csv")
    pos = read(M2 / "02_Analysis" / "sku_position.csv")
    req = read(M2 / "00_BOM" / "requirements_1000.csv")
    inv = pos.merge(pol[["sku", "location", "mean_daily", "sd_daily", "lead_days", "lead_sd", "z",
                         "target_service", "unit_cost", "basis"]], on=["sku", "location"])
    inv = inv.merge(req[["material_id", "gross_per_pair"]].rename(columns={"material_id": "sku"}), on="sku", how="left")

    def status(row):
        if row["position"] <= row["rop"]:
            return "Reorder now"
        if row["slow_mover"] == 1 or row["days_supply"] > 120:
            return "Excess / slow"
        if row["position"] <= row["rop"] * 1.15:
            return "Approaching ROP"
        return "Healthy"

    inv["status"] = inv.apply(status, axis=1)
    inv = inv.rename(columns={"class": "cls"})
    lot = inv["lot"].where(inv["lot"] > 0, inv["eoq"].round())
    gap = (inv["rop"] - inv["position"]).clip(lower=0)
    # Order whole lots until inventory position clears the reorder point.
    inv["recommended_order"] = np.where(inv["status"] == "Reorder now",
                                        np.ceil((gap + 1) / lot.replace(0, 1)) * lot, 0)
    inv["recommended_order_value"] = inv["recommended_order"] * inv["unit_cost"]
    inv["inventory_value"] = inv["on_hand"] * inv["unit_cost"]
    inv["fc_weekly_requirement"] = inv["gross_per_pair"] * weekly_fc_pairs
    # Forecast check. Milestone 2's published ROPs use the average planned output of its training period
    # (about 123 pairs a day, because pairs the line failed to make are planned again the next day).
    # Here the same formula runs at the Milestone 1 forecast rate (forecast x BOM). Maintenance spares
    # and the finished-goods line have no BOM rate, so they keep Milestone 2's reorder point.
    normal = inv["basis"].eq("Normal policy") & inv["gross_per_pair"].notna()
    inv["fc_ratio"] = (inv["fc_weekly_requirement"] / 7 / inv["mean_daily"]).where(normal, 1.0)
    inv["rop_forecast"] = np.ceil(normal_rop(inv, inv["fc_ratio"]) - 1e-9).where(normal, inv["rop"])
    inv["below_rop_forecast"] = (inv["position"] <= inv["rop_forecast"]).astype(int)
    site = read(M2 / "02_Analysis" / "site_daily.csv", parse_dates=["date"])
    trend = site.groupby("date").value_PKR.sum().resample("W").last()
    return inv, trend


def stock_date() -> pd.Timestamp:
    """Last day of Milestone 2's stock records (earlier than the PO as-of date)."""
    return read(M2 / "02_Analysis" / "site_daily.csv", parse_dates=["date"]).date.max()


# --------------------------------------------------------------------------- 3. Procurement
def load_fact():
    f = read(M4 / "01_Data" / "p2p_po_line_fact.csv",
             parse_dates=["issue_date", "required_by", "promised_date", "last_receipt_date"])
    return f


def procurement_module(f: pd.DataFrame):
    sc = read(M4 / "02_Analysis" / "supplier_scorecard.csv")
    sup = read(M4 / "01_Data" / "supplier_master.csv")
    name_col = next((c for c in sup.columns if "label" in c.lower() or "name" in c.lower()), None)
    names = dict(zip(sup["supplier_id"], sup[name_col])) if name_col else {}
    ext = f[f.origin != "Interunit"]
    kpi = dict(
        committed_PKR=ext.external_commitment_PKR.sum(),
        # Net of GST, discounts and posted credit notes: the same basis as Milestone 4's
        # "net invoices" figure (external_actual_net_PKR), so the two reports agree.
        invoiced_net_PKR=f.external_actual_net_PKR.sum(),
        paid_PKR=f.paid_PKR.sum(),
        ap_open_PKR=f.ap_balance_PKR.sum(),
        overdue_PKR=f.overdue_PKR.sum(),
        otif_pct=f.otif_pass.sum() / f.promise_due.sum() * 100,
        ready_by_need_pct=f.ready_by_need.sum() / f.required_due.sum() * 100,
        pr_to_po_days=f.pr_to_po_days.mean(),
        rfq_to_award_days=f.rfq_to_award_days.mean(),
        ppv_PKR=f.price_variance_PKR.sum(),
        realized_savings_PKR=f.realized_savings_PKR.sum(),
        negotiated_savings_PKR=f.negotiated_savings_PKR.sum(),
        leakage_PKR=f.leakage_PKR.sum(),
        missed_discount_PKR=(f.agreed_invoice_discount_PKR - f.realized_invoice_discount_PKR).sum(),
        open_lines=int(f.open_line.sum()),
        open_ncr=int(f.open_ncr_count.sum()),
        invoice_mismatches_open=int(f.open_mismatch_count.sum()),
        competitive_share_pct=f.competitive_flag.mean() * 100,
        lines=len(f),
    )
    # Herfindahl-Hirschman index of external spend by supplier (0-10,000)
    share = ext.groupby("supplier_id").external_commitment_PKR.sum()
    share = share / share.sum()
    kpi["hhi"] = float((share.mul(100) ** 2).sum())
    kpi["top3_share_pct"] = float(share.sort_values(ascending=False).head(3).sum() * 100)

    monthly = f.groupby("issue_month").agg(
        committed=("external_commitment_PKR", "sum"), invoiced=("external_actual_net_PKR", "sum"),
        otif_num=("otif_pass", "sum"), otif_den=("promise_due", "sum"),
        ready=("ready_by_need", "sum"), due=("required_due", "sum"),
        pr_to_po=("pr_to_po_days", "mean"), lines=("po_line_id", "count")).reset_index()
    monthly["otif_pct"] = monthly.otif_num / monthly.otif_den * 100
    monthly["ready_pct"] = monthly.ready / monthly.due * 100

    by_cat = ext.groupby("category").external_commitment_PKR.sum().sort_values(ascending=False)
    sc = sc.copy()
    sc["name"] = sc.supplier_id.map(names).fillna(sc.supplier_id)
    return kpi, monthly, by_cat, sc


# --------------------------------------------------------------------------- 4. ML model
# Design: a two-stage "hybrid" triage.
#   Stage 1 (rule): a line promised AFTER its production need date (buffer_days < 0) is flagged
#            outright. In the training months 88% of such lines missed, so no model is needed.
#   Stage 2 (model): every other line (buffer_days >= 0) is scored by a classifier trained only on
#            those lines. The rule calls all of them "safe", yet about 3 in 10 still miss, so this
#            is where a model can add value over the rule.
# Every feature is known on the day the PO line is issued. Supplier and material history only use
# lines whose final receipt was dated before that issue date.
CUSHION = ["buffer_days", "promised_lead_days", "need_lead_days"]
SUPPLIER_HIST = ["supplier_hist_miss_rate", "supplier_hist_late_days", "supplier_hist_reject_rate"]
MATERIAL_HIST = ["material_hist_miss_rate", "material_hist_reject_rate"]
SIZE = ["log_qty", "split_eligible"]
SOURCING_NUM = ["pr_to_po_days", "rfq_to_award_days", "bid_count", "competitive_flag", "contract_applied"]
SEASON = ["issue_month_num"]
NUM = CUSHION + SUPPLIER_HIST + MATERIAL_HIST + SIZE + SOURCING_NUM + SEASON
CAT = ["category", "origin", "criticality", "sourcing_method", "supplier_id"]
FEATURE_SETS = [   # (label, numeric, categorical) for the "what each signal adds" ablation
    ("Buffer days only", ["buffer_days"], []),
    ("Buffer + supplier history", ["buffer_days"] + SUPPLIER_HIST, ["supplier_id"]),
    ("Buffer + material history", ["buffer_days"] + MATERIAL_HIST, ["category"]),
    ("Buffer + order size / split risk", ["buffer_days"] + SIZE, []),
    ("Buffer + sourcing path", ["buffer_days"] + SOURCING_NUM, ["sourcing_method", "origin"]),
    ("All features", NUM, CAT),
    ("All features except the date cushion", [c for c in NUM if c not in CUSHION], CAT),
]


def _history(d: pd.DataFrame, key: str, col: str, min_n: int = 5) -> pd.Series:
    """Running mean of `col` over lines of the same `key` whose last receipt happened before
    each line's issue date (no look-ahead). NaN until `min_n` lines are known."""
    closed = d[d.open_line == 0][[key, "last_receipt_date", col]].dropna()
    out = pd.Series(np.nan, index=d.index)
    for k, grp in d.groupby(key):
        c = closed[closed[key] == k].sort_values("last_receipt_date")
        t = c.last_receipt_date.to_numpy()
        cum = np.concatenate([[0], np.cumsum(c[col].to_numpy(dtype=float))])
        idx = np.searchsorted(t, grp.issue_date.to_numpy(), side="left")
        out.loc[grp.index] = np.where(idx >= min_n, cum[idx] / np.maximum(idx, 1), np.nan)
    return out


def build_features(f: pd.DataFrame) -> pd.DataFrame:
    """Only fields known on the day the PO line is issued. Receipt, QA, invoice and payment
    fields of the line itself are excluded because they are not available then (leakage)."""
    d = f.sort_values(["issue_date", "po_line_id"]).reset_index(drop=True).copy()
    d["target_miss_need"] = ((d.required_due == 1) & (d.ready_by_need == 0)).astype(int)
    d["log_qty"] = np.log1p(d.ordered_qty)
    d["split_eligible"] = (d.ordered_qty >= 4).astype(int)     # large enough to arrive in two lots
    d["promised_lead_days"] = (d.promised_date - d.issue_date).dt.days
    d["buffer_days"] = (d.required_by - d.promised_date).dt.days
    d["need_lead_days"] = (d.required_by - d.issue_date).dt.days
    d["issue_month_num"] = d.issue_date.dt.month
    # Outcome fields of PAST lines, used only through the no-look-ahead history below.
    d["_late_days"] = (d.last_receipt_date - d.promised_date).dt.days
    d["_rejected"] = (d.rejected_qty > 0).astype(int)
    d["supplier_hist_miss_rate"] = _history(d, "supplier_id", "target_miss_need")
    d["supplier_hist_late_days"] = _history(d, "supplier_id", "_late_days")
    d["supplier_hist_reject_rate"] = _history(d, "supplier_id", "_rejected")
    d["material_hist_miss_rate"] = _history(d, "material_id", "target_miss_need")
    d["material_hist_reject_rate"] = _history(d, "material_id", "_rejected")
    return d.drop(columns=["_late_days", "_rejected"])


class _Imputer:
    """Median imputer that keeps the pipeline dependency-light and picklable."""
    def fit(self, X, y=None):
        self.med_ = pd.DataFrame(X).median(numeric_only=True)
        return self

    def transform(self, X):
        return pd.DataFrame(X).fillna(self.med_).to_numpy()

    def get_params(self, deep=True):
        return {}

    def set_params(self, **p):
        return self


def make_model(kind: str, num=None, cat=None):
    num = NUM if num is None else num
    cat = CAT if cat is None else cat
    if kind == "Logistic regression":
        parts = [("num", Pipeline([("imp", _Imputer()), ("sc", StandardScaler())]), num)]
        if cat:
            parts.append(("cat", OneHotEncoder(handle_unknown="ignore"), cat))
        return Pipeline([("pre", ColumnTransformer(parts)), ("m", LogisticRegression(max_iter=4000))])
    parts = [("num", _Imputer(), num)]
    if cat:
        parts.append(("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat))
    return Pipeline([("pre", ColumnTransformer(parts)), ("m", HistGradientBoostingClassifier(
        max_depth=3, learning_rate=0.05, max_iter=250, random_state=SEED))])


KINDS = ["Logistic regression", "Gradient boosting"]
PARSIMONY_TOL = 0.01      # validation PR-AUC gap treated as noise when choosing the stage-2 model


def pick_threshold(y, p, target_recall=TARGET_RECALL):
    """Highest threshold that still reaches the target recall."""
    prec, rec, thr = precision_recall_curve(y, p)
    ok = np.where(rec[:-1] >= target_recall)[0]
    return float(thr[ok[-1]]) if len(ok) else 0.5


RULE_BINS = [-10_000, -7, -4, -2, 0]                    # buffer_days buckets for promised-after-need lines
RULE_LABELS = ["7+ days late", "4-6 days late", "2-3 days late", "1 day late"]


class HybridScorer:
    """Rule for promised-after-need lines, classifier for the rest. `risk()` returns a probability:
    rule lines get the training miss rate of their lateness bucket, other lines get the
    classifier's probability."""
    def __init__(self, model, feats, rule_rates: dict, threshold: float, name: str):
        self.model, self.feats, self.rule_rates = model, feats, rule_rates
        self.threshold, self.name = threshold, name

    def _rule_rate(self, df):
        b = pd.cut(df.buffer_days, RULE_BINS, right=False, labels=RULE_LABELS)
        return b.map(self.rule_rates).astype(float).to_numpy()

    def risk(self, df: pd.DataFrame) -> np.ndarray:
        p = self.model.predict_proba(df[self.feats])[:, 1]
        return np.where(df.buffer_days < 0, self._rule_rate(df), p)

    def flag(self, df: pd.DataFrame) -> np.ndarray:
        return ((df.buffer_days < 0) | (self.risk(df) >= self.threshold)).astype(int)

    def trigger(self, df: pd.DataFrame) -> np.ndarray:
        return np.where(df.buffer_days < 0, "Rule: promised after need",
                        np.where(self.risk(df) >= self.threshold, "Model", "None"))


def _metrics(name, y, flag, score=None, seg_y=None, seg_score=None):
    return dict(model=name,
                roc_auc=roc_auc_score(y, score) if score is not None else None,
                pr_auc=average_precision_score(y, score) if score is not None else None,
                segment_roc_auc=(roc_auc_score(seg_y, seg_score) if seg_score is not None else 0.5),
                precision=precision_score(y, flag), recall=recall_score(y, flag),
                brier=brier_score_loss(y, score) if score is not None else None,
                flagged_share=float(np.mean(flag)))


def ml_module(f: pd.DataFrame):
    d = build_features(f)
    known = d[d.open_line == 0]
    train = known[known.issue_date < SPLIT_DATE]
    test = known[known.issue_date >= SPLIT_DATE]
    fit_part = train[train.issue_date < VALID_FROM]
    valid = train[train.issue_date >= VALID_FROM]
    seg = lambda df: df[df.buffer_days >= 0]
    X = lambda df: df[NUM + CAT]
    y_te = test.target_miss_need.to_numpy()
    te_seg = seg(test)
    rule_rate = float(train.loc[train.buffer_days < 0, "target_miss_need"].mean())
    tr_rule = train[train.buffer_days < 0]
    rule_rates = (tr_rule.groupby(pd.cut(tr_rule.buffer_days, RULE_BINS, right=False, labels=RULE_LABELS),
                                  observed=False).target_miss_need.mean().to_dict())

    rows, hybrids = [], {}
    # 0. Business rule on its own
    rule_flag = (test.buffer_days < 0).astype(int)
    rows.append(_metrics("Rule only: promised after need date", y_te, rule_flag))
    # 1. One classifier for all lines (the previous design), kept for comparison
    for kind in KINDS:
        m = make_model(kind).fit(X(fit_part), fit_part.target_miss_need)
        thr = pick_threshold(valid.target_miss_need, m.predict_proba(X(valid))[:, 1])
        m.fit(X(train), train.target_miss_need)
        p = m.predict_proba(X(test))[:, 1]
        rows.append(dict(_metrics(f"Single model, all lines ({kind.lower()})", y_te, (p >= thr).astype(int), p,
                                  te_seg.target_miss_need, m.predict_proba(X(te_seg))[:, 1]), threshold=thr))
    # 2. Hybrid: rule + classifier trained only on lines the rule calls safe.
    #    Candidates differ in features; the winner is picked on the validation months, not the test.
    val_pos = valid.target_miss_need.sum()
    val_rule_tp = ((valid.buffer_days < 0) & (valid.target_miss_need == 1)).sum()
    v_seg = seg(valid)
    need_seg_recall = min(1.0, max(0.0, (TARGET_RECALL * val_pos - val_rule_tp) / max(v_seg.target_miss_need.sum(), 1)))
    candidates = [("logistic regression, buffer days only", "Logistic regression", ["buffer_days"], []),
                  ("logistic regression, all features", "Logistic regression", NUM, CAT),
                  ("gradient boosting, all features", "Gradient boosting", NUM, CAT)]
    val_scores, kinds = {}, {}
    for label, kind, num, cat in candidates:
        feats = num + cat
        m = make_model(kind, num, cat).fit(seg(fit_part)[feats], seg(fit_part).target_miss_need)
        pv = m.predict_proba(v_seg[feats])[:, 1]
        thr = pick_threshold(v_seg.target_miss_need, pv, need_seg_recall)
        val_scores[label], kinds[label] = average_precision_score(v_seg.target_miss_need, pv), kind
        m.fit(seg(train)[feats], seg(train).target_miss_need)
        h = HybridScorer(m, feats, rule_rates, thr, f"Hybrid: rule + {label}")
        hybrids[label] = h
        rows.append(dict(_metrics(h.name, y_te, h.flag(test), h.risk(test), te_seg.target_miss_need,
                                  m.predict_proba(te_seg[feats])[:, 1]), threshold=thr,
                         validation_pr_auc=val_scores[label]))
    res = pd.DataFrame(rows)
    # Pick on the validation months, never the test. Parsimony rule: take the simplest candidate
    # (candidates are listed simplest first) whose validation PR-AUC is within 0.01 of the best.
    top = max(val_scores.values())
    best_label = next(lbl for lbl, *_ in candidates if val_scores[lbl] >= top - PARSIMONY_TOL)
    best, best_kind = hybrids[best_label], kinds[best_label]
    p_all = best.risk(test)
    tn, fp, fn, tp = confusion_matrix(y_te, best.flag(test)).ravel()
    rule_tp = int(((test.buffer_days < 0) & (test.target_miss_need == 1)).sum())

    # What each signal adds, measured where the rule is blind (buffer >= 0 lines, test months)
    abl = []
    for label, num, cat in FEATURE_SETS:
        m = make_model(best_kind, num, cat).fit(seg(train)[num + cat], seg(train).target_miss_need)
        ps = m.predict_proba(te_seg[num + cat])[:, 1]
        abl.append(dict(feature_set=label, features=", ".join(num + cat),
                        roc_auc=roc_auc_score(te_seg.target_miss_need, ps),
                        pr_auc=average_precision_score(te_seg.target_miss_need, ps)))
    ablation = pd.DataFrame(abl)

    # Importance of every candidate feature, from the all-features model of the same algorithm
    full = hybrids["logistic regression, all features" if best_kind == "Logistic regression"
                   else "gradient boosting, all features"].model
    imp = permutation_importance(full, X(te_seg), te_seg.target_miss_need, scoring="roc_auc",
                                 n_repeats=10, random_state=SEED)
    importance = (pd.DataFrame({"feature": NUM + CAT, "importance": imp.importances_mean})
                  .sort_values("importance", ascending=False))

    # Lift by risk decile among the lines the rule calls safe (test months)
    ps = best.model.predict_proba(te_seg[best.feats])[:, 1]
    dec = pd.DataFrame({"p": ps, "y": te_seg.target_miss_need.to_numpy()})
    dec["decile"] = pd.qcut(dec.p.rank(method="first"), 10, labels=False)
    lift = dec.groupby("decile").agg(lines=("y", "size"), miss_rate=("y", "mean"), mean_p=("p", "mean"))
    lift = lift.sort_index(ascending=False).reset_index()

    fpr, tpr, _ = roc_curve(y_te, p_all)
    keep = np.linspace(0, len(fpr) - 1, 60).astype(int)
    abl_i = ablation.set_index("feature_set")
    card = dict(
        target="PO line not accepted and available by the production need date (required_by)",
        design=("Two stages. Stage 1 rule: a line promised after its need date is flagged outright "
                f"({r(rule_rate * 100)}% of such training lines missed). Stage 2 model: "
                f"{best_label} trained only on lines with buffer >= 0, the lines the rule calls safe. "
                f"Richer feature sets were within {PARSIMONY_TOL} validation PR-AUC, so the simplest was kept."),
        positive_rate_train=r(train.target_miss_need.mean() * 100),
        positive_rate_test=r(test.target_miss_need.mean() * 100),
        segment_positive_rate_test=r(te_seg.target_miss_need.mean() * 100),
        segment_share_test=r(len(te_seg) / len(test) * 100),
        train_rows=len(train), test_rows=len(test), segment_test_rows=len(te_seg),
        train_period=f"{train.issue_date.min():%d %b %Y} - {train.issue_date.max():%d %b %Y}",
        test_period=f"{test.issue_date.min():%d %b %Y} - {test.issue_date.max():%d %b %Y}",
        algorithm=best.name, stage2_algorithm=best_label, stage2_features=best.feats,
        threshold=r(best.threshold, 3), rule_rates={k: r(v * 100) for k, v in rule_rates.items()},
        rule_hit_rate_train=r(rule_rate * 100),
        confusion=dict(tp=int(tp), fp=int(fp), fn=int(fn), tn=int(tn)),
        caught_by_rule=rule_tp, caught_by_model=int(tp) - rule_tp,
        segment_auc_buffer_only=r(abl_i.loc["Buffer days only", "roc_auc"], 3),
        segment_auc_all=r(abl_i.loc["All features", "roc_auc"], 3),
        segment_auc_without_cushion=r(abl_i.loc["All features except the date cushion", "roc_auc"], 3),
        features=NUM + CAT,
        validation_pr_auc={k: r(v, 3) for k, v in val_scores.items()},
        excluded=["the line's own last_receipt_date", "received/accepted/rejected qty", "lead_variance_days",
                  "delay_driver", "ready_by_need", "otif_pass", "NCR, invoice and payment fields"],
        roc=[dict(fpr=r(fpr[i], 3), tpr=r(tpr[i], 3)) for i in keep])

    open_ = d[d.open_line == 1].copy()
    open_["risk"] = best.risk(open_)
    return d, res, card, importance, lift, ablation, open_, best


def risk_register(open_: pd.DataFrame, inv: pd.DataFrame, thr: float):
    cover = inv.set_index("sku")[["days_supply", "status", "position", "rop"]]
    reg = open_.merge(cover, left_on="material_id", right_index=True, how="left")
    reg["past_need"] = reg.required_by <= AS_OF
    high_cut = ML_HIGH_CUT

    def band(row):
        if row.past_need:
            return "Critical"
        if row.buffer_days < 0 or row.risk >= high_cut:
            return "High"
        if row.risk >= thr:
            return "Medium"
        return "Low"

    def action(row):
        crit = row.criticality == "High"
        if row.band == "Critical":
            return "Expedite today: call supplier, confirm dispatch date, re-sequence production"
        if row.band == "High":
            return ("Expedite and confirm production status; check alternate source"
                    if crit else "Confirm production status with supplier this week")
        if row.band == "Medium":
            return "Monitor: request ASN and confirm dispatch 5 days before need"
        return "Routine follow-up"

    reg["band"] = reg.apply(band, axis=1)
    reg["action"] = reg.apply(action, axis=1)
    reg["days_to_need"] = (reg.required_by - AS_OF).dt.days
    reg["consequence"] = np.where(
        reg.criticality == "High",
        "Line-stopping material: a miss can halt cutting/sewing for the jeans SKU",
        np.where(reg.criticality == "Medium", "Slows finishing or packing; workaround possible",
                 "Low production impact"))
    order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
    crit_rank = {"High": 0, "Medium": 1, "Low": 2}
    reg = reg.assign(_b=reg.band.map(order), _c=reg.criticality.map(crit_rank))
    reg = reg.sort_values(["_b", "_c", "required_by", "risk"], ascending=[True, True, True, False])
    cols = ["po_line_id", "po_id", "material_id", "category", "supplier_id", "origin", "criticality",
            "issue_date", "promised_date", "required_by", "days_to_need", "open_qty", "risk", "band",
            "action", "consequence", "days_supply", "status"]
    reg = reg[cols].reset_index(drop=True)
    reg.insert(0, "priority", reg.index + 1)      # every open line is Critical, so rank within the band
    return reg


EW_DATE = pd.Timestamp("2026-09-30")        # back-test decision date for the early-warning register
ML_HIGH_CUT = 0.50                          # model probability treated as High (rule lines are always High)


def early_warning(d: pd.DataFrame, scorer: HybridScorer, inv: pd.DataFrame):
    """What the register would have shown on 30 Sep 2026 for lines due in the next 31 days.
    The model never saw these lines (trained on lines issued before May 2026), and the
    history features only use receipts dated before each issue date."""
    thr = scorer.threshold
    w = d[(d.issue_date <= EW_DATE) & (d.required_by > EW_DATE)
          & (d.required_by <= EW_DATE + pd.Timedelta(days=31))].copy()
    w["risk"] = scorer.risk(w)
    w["trigger"] = scorer.trigger(w)
    high_cut = ML_HIGH_CUT
    w["band"] = np.select([w.buffer_days < 0, w.risk >= high_cut, w.risk >= thr], ["High", "High", "Medium"], "Low")
    crit = w.criticality == "High"
    w["action"] = np.select(
        [(w.band == "High") & crit, w.band == "High", w.band == "Medium"],
        ["Expedite and confirm production status; check alternate source",
         "Confirm production status with supplier this week",
         "Monitor: request ASN 5 days before need"], "Routine follow-up")
    w["days_to_need"] = (w.required_by - EW_DATE).dt.days
    w["actual_outcome"] = np.where(w.target_miss_need == 1, "Missed need date", "Ready by need")
    w = w.merge(inv.set_index("sku")[["days_supply"]], left_on="material_id", right_index=True, how="left")
    w = w.sort_values("risk", ascending=False).reset_index(drop=True)
    y, pred = w.target_miss_need, scorer.flag(w)
    summary = dict(decision_date=EW_DATE.strftime("%d %b %Y"), lines=len(w),
                   by_rule=int((w.trigger == "Rule: promised after need").sum()),
                   by_model=int((w.trigger == "Model").sum()),
                   misses_caught_by_rule=int(((w.trigger == "Rule: promised after need") & (y == 1)).sum()),
                   misses_caught_by_model=int(((w.trigger == "Model") & (y == 1)).sum()),
                   high=int((w.band == "High").sum()), medium=int((w.band == "Medium").sum()),
                   low=int((w.band == "Low").sum()),
                   recall=r(recall_score(y, pred) * 100), precision=r(precision_score(y, pred) * 100),
                   miss_rate_high=r(w.loc[w.band == "High", "target_miss_need"].mean() * 100),
                   miss_rate_low=r(w.loc[w.band == "Low", "target_miss_need"].mean() * 100),
                   missed_by_model=int(((pred == 0) & (y == 1)).sum()))
    cols = ["po_line_id", "po_id", "material_id", "category", "supplier_id", "origin", "criticality",
            "issue_date", "promised_date", "required_by", "days_to_need", "buffer_days", "ordered_qty",
            "risk", "trigger", "band", "action", "days_supply", "actual_outcome"]
    return w[cols], summary


# --------------------------------------------------------------------------- 5. Scenarios
def add_release_advice(inv: pd.DataFrame, f: pd.DataFrame) -> pd.DataFrame:
    """Which recommended lots to release now: at or below the ROP at both demand rates. Lots that clear the
    ROP at the forecast rate wait for review. Materials with an open Milestone 4 PO line are marked so the
    buyer checks it first; M4 runs at 18x scale, so its open quantity is not netted from M2's position."""
    inv = inv.copy()
    inv["open_po_lines"] = inv["sku"].map(f[f.open_line == 1].groupby("material_id").size()).fillna(0).astype(int)
    has_lot = inv["recommended_order"] > 0
    inv["release_advice"] = np.select(
        [has_lot & (inv["below_rop_forecast"] == 1), has_lot, inv["status"] == "Reorder now"],
        ["Release now", "Hold: clears ROP at forecast rate", "Production plan, no purchase lot"], "No order")
    return inv


def release_gate(d: pd.DataFrame, scorer: HybridScorer):
    """Test-month results of holding a PO line for date confirmation at different buffer cutoffs. The chosen
    model uses buffer days only, so it acts as a cutoff; this finds that cutoff and compares it with others."""
    test = d[(d.open_line == 0) & (d.issue_date >= SPLIT_DATE)]
    flag, y = scorer.flag(test), test.target_miss_need
    cut = int(test.buffer_days[flag == 1].max())
    assert ((test.buffer_days <= cut).astype(int) == flag).all(), "the model is no longer a single cutoff"
    rows = []
    for label, limit in [("Promised after need (rule only)", -1), (f"{cut} days or less (rule + model)", cut),
                         ("Under 5 days", 4)]:
        hold = (test.buffer_days <= limit).astype(int)
        rows.append(dict(gate=label, max_buffer_days=limit, recall=recall_score(y, hold),
                         precision=precision_score(y, hold), flagged_share=float(hold.mean()),
                         late_lines_caught=int((hold & y).sum()), false_alarms=int((hold & (1 - y)).sum())))
    return pd.DataFrame(rows)


def policy_backtest():
    """Milestone 2's 182-day back-test: fill, turnover and the lost-pair cost at which the change breaks even."""
    s = read(M2 / "02_Analysis" / "scenario_results.csv")
    s = s[s.scenario == "Base"].set_index("policy")
    b, i = s.loc["Baseline"], s.loc["Improved"]
    days = json.loads((M2 / "02_Analysis" / "validation.json").read_text(encoding="utf-8-sig"))["test_days"]
    turns = lambda x: x.finished_issue_value_PKR * 365 / days / x.avg_inventory_value_PKR
    extra_cost = (i.holding_PKR + i.ordering_PKR) - (b.holding_PKR + b.ordering_PKR)
    fewer_lost = b.lost_pairs - i.lost_pairs
    return dict(days=days, fill_base=b.fill_rate * 100, fill_improved=i.fill_rate * 100, turns_base=turns(b),
                turns_improved=turns(i), saving=b.total_relevant_cost_PKR - i.total_relevant_cost_PKR,
                lost_pair_cost=b.shortage_exposure_PKR / b.lost_pairs, breakeven=extra_cost / fewer_lost)


def scenario_module(inv: pd.DataFrame, reg: pd.DataFrame, kpi: dict):
    """reg = open lines at the as-of date (all past their need date in this dataset)."""
    rows = []
    raw = inv[inv["cls"] != "Finished goods"].copy()

    rop = normal_rop

    # Start from Milestone 2's own reorder points (empirical for intermittent MRO spares) and move
    # them by the change the normal formula gives, so the base case matches the CEO overview.
    formula_base = rop(raw)
    base_rop = raw.rop
    base_below = int((raw.position <= base_rop).sum())
    # The same scenarios with demand at the Milestone 1 forecast rate.
    fc_base = int((raw.position <= raw.rop_forecast).sum())
    fc_below = lambda dmul, add: int((raw.position <= raw.rop_forecast + rop(raw, raw.fc_ratio * dmul, add)
                                      - rop(raw, raw.fc_ratio)).sum())
    for name, dmul, add_lt in [("Demand +20%", 1.2, 0), ("Supplier lead time +7 days", 1.0, 7),
                               ("Demand +20% and lead time +7 days", 1.2, 7)]:
        new_rop = base_rop + (rop(raw, dmul, add_lt) - formula_base)
        below = raw.position <= new_rop
        extra_units = (new_rop - base_rop).clip(lower=0)
        rows.append(dict(scenario=name, materials_below_rop=int(below.sum()),
                         change_vs_base=int(below.sum()) - base_below,
                         below_rop_at_forecast_rate=fc_below(dmul, add_lt),
                         extra_rop_value_PKR=float((extra_units * raw.unit_cost).sum()),
                         note="Milestone 2 reorder point moved by the normal-approximation change; "
                              "intermittent MRO spares are approximate."))
    inv_value = float((raw.on_hand * raw.unit_cost).sum())
    excess = ((raw.on_hand - raw.rop).clip(lower=0) * raw.unit_cost)
    rows.append(dict(scenario="Inventory -10% target", materials_below_rop=base_below, change_vs_base=0,
                     below_rop_at_forecast_rate=fc_base,
                     extra_rop_value_PKR=-0.10 * inv_value,
                     note=f"Target cut PKR {0.10 * inv_value:,.0f}; on-hand above ROP worth "
                          f"PKR {excess.sum():,.0f} can be released without breaching ROP."))
    crit = reg[reg.criticality == "High"]
    rows.append(dict(scenario="Critical material delay", materials_below_rop=base_below, change_vs_base=0,
                     below_rop_at_forecast_rate=fc_base,
                     extra_rop_value_PKR=0.0,
                     note=f"{len(crit)} open high-criticality lines; denim cover "
                          f"{float(inv.loc[inv.sku == 'DM-DENIM', 'days_supply'].iloc[0]):.1f} days."))
    rows.append(dict(scenario="Five POs needing attention", materials_below_rop=base_below, change_vs_base=0,
                     below_rop_at_forecast_rate=fc_base,
                     extra_rop_value_PKR=0.0,
                     note="; ".join(f"{x.po_line_id} {x.material_id} ({x.band})" for x in reg.head(5).itertuples())))
    return pd.DataFrame(rows), base_below


# --------------------------------------------------------------------------- 6. Risk & ESG
def risk_esg_module(kpi, inv, reg, fc, card, f):
    # ---- ESG: transport emissions from the M3 base network plan
    flows = read(M3 / "outputs" / "plan_flows.csv")
    base = flows[flows.scenario == "Base"]
    pair_kg = 0.85          # ASSUMED packed pair incl. bag and carton share; same as Milestone 3 (range 0.6-0.9 kg)
    ef = 0.10               # ASSUMED kg CO2e per tonne-km, road LTL (range 0.06-0.15)
    esg_rows = []
    plans = {}
    for plan, g in base.groupby("plan"):
        tkm = (g.pairs * pair_kg / 1000 * g.road_km).sum()
        plans[plan] = dict(pairs=g.pairs.sum(), tkm=tkm, co2_t=tkm * ef / 1000)
    for plan, v in plans.items():
        esg_rows.append(dict(pillar="Environmental", indicator=f"Outbound road CO2e, {plan} plan (24 months)",
                             value=r(v["co2_t"], 1), unit="t CO2e",
                             per_unit=r(v["co2_t"] * 1e6 / v["pairs"], 1), per_unit_label="g CO2e per pair",
                             basis="M3 plan_flows pairs x road km x 0.85 kg/pair x 0.10 kg CO2e/t-km",
                             provenance="DERIVED from SYNTHETIC flows + ASSUMED factors"))
    ext = f[f.origin != "Interunit"]
    local_share = ext.loc[ext.origin == "Local", "external_commitment_PKR"].sum() / ext.external_commitment_PKR.sum()
    esg_rows.append(dict(pillar="Environmental", indicator="Local share of external spend",
                         value=r(local_share * 100), unit="%", per_unit=None, per_unit_label="",
                         basis="M4 external commitment, origin = Local", provenance="DERIVED from SYNTHETIC"))
    rej = f.rejected_qty.sum() / f.received_qty.sum()
    esg_rows.append(dict(pillar="Environmental", indicator="Received material rejected at QA",
                         value=r(rej * 100, 2), unit="% of received qty", per_unit=None, per_unit_label="",
                         basis="M4 rejected / received quantity", provenance="DERIVED from SYNTHETIC"))
    esg_rows.append(dict(pillar="Social", indicator="Supplier invoices overdue",
                         value=r(kpi["overdue_PKR"] / max(kpi["ap_open_PKR"], 1) * 100), unit="% of open AP",
                         per_unit=None, per_unit_label="",
                         basis="M4 overdue / open payables (late payment burdens small local suppliers)",
                         provenance="DERIVED from SYNTHETIC"))
    esg_rows.append(dict(pillar="Governance", indicator="Competitively sourced PO lines",
                         value=r(kpi["competitive_share_pct"]), unit="% of lines", per_unit=None, per_unit_label="",
                         basis="M4 competitive_flag", provenance="DERIVED from SYNTHETIC"))
    esg_rows.append(dict(pillar="Governance", indicator="Supplier concentration (HHI)",
                         value=r(kpi["hhi"], 0), unit="index 0-10,000", per_unit=None, per_unit_label="",
                         basis="M4 external spend shares; >2,500 = highly concentrated",
                         provenance="DERIVED from SYNTHETIC"))
    esg_rows.append(dict(pillar="Environmental", indicator="Water and energy per pair",
                         value=None, unit="not modelled", per_unit=None, per_unit_label="",
                         basis="Needs metered wash-line and dyeing data; excluded rather than invented",
                         provenance="DATA GAP"))
    esg = pd.DataFrame(esg_rows)

    # ---- Enterprise supply-chain risk register (likelihood x impact, 1-5 each)
    denim = inv[inv.sku == "DM-DENIM"].iloc[0]
    below = int((inv.status == "Reorder now").sum())
    risks = [
        ("R1", "Late supplier deliveries starve production", "Procurement",
         5 if kpi["ready_by_need_pct"] < 60 else 4, 5,
         f"Only {kpi['ready_by_need_pct']:.1f}% of PO lines ready by need date; OTIF {kpi['otif_pct']:.1f}%",
         "Expedite ML-flagged lines; qualify local backup source for denim and metal trims",
         "Ready-by-need below 60% for 2 consecutive months", "Head of Procurement"),
        ("R2", "Critical materials below reorder point", "Inventory", 4 if below > 10 else 3, 4,
         f"{below} of {len(inv)} item-locations at or below proposed ROP; "
         f"{int(inv.below_rop_forecast.sum())} at the Milestone 1 forecast rate",
         "Release lots that are short at both demand rates, after checking open POs; move to daily inventory-position trigger (M2)",
         "Any A-class item below ROP for more than 2 days", "Inventory Planning"),
        ("R3", "Denim single-site dependency (N-Denim interunit)", "Supply continuity", 2, 5,
         f"Denim cover {denim.days_supply:.1f} days vs lead time {denim.lead_days:.1f} days",
         "Hold 1 lot of safety stock at garment site; pre-approve an external mill for emergency buys",
         "Interunit lead time above 17 days", "COO"),
        ("R4", "Forecast bias in buyer-driven export demand", "Demand",
         3 if abs(fc["metrics"]["tracking_signal"] or 0) < 4 else 4, 3,
         f"Holdout WAPE {fc['metrics']['WAPE_pct']}%, tracking signal {fc['metrics']['tracking_signal']}",
         "Reforecast monthly with the latest buyer bookings",
         "Tracking signal outside +/-4 or two weeks off forecast by more than 10%", "Demand Planning"),
        ("R5", "Payables backlog damages supplier relationships", "Finance",
         4 if kpi["overdue_PKR"] > 0.2 * kpi["ap_open_PKR"] else 3, 3,
         f"PKR {kpi['overdue_PKR'] / 1e6:.1f}m overdue of PKR {kpi['ap_open_PKR'] / 1e6:.1f}m open AP",
         "Clear 61+ day invoices on hold; resolve three-way-match exceptions weekly",
         "Overdue share above 25%", "Finance Controller"),
        ("R6", "FX and imported material cost shock", "Commercial", 3, 3,
         "M4 scenarios: FX +15% and material cost +12% raise external cost",
         "Index-linked contracts; local alternates for imported trims", "PKR/USD move above 10% in a quarter",
         "Head of Procurement"),
        ("R7", "Quality escapes from suppliers", "Quality", 2, 3,
         f"{kpi['open_ncr']} open NCRs; {rej * 100:.2f}% of received quantity rejected",
         "Supplier corrective action plans; incoming inspection for repeat offenders",
         "Defect rate doubles (M4 scenario)", "QA Manager"),
        ("R8", "Distribution DC switch disrupts service", "Network", 2, 2,
         "M3: Lahore east DC saves ~0.4% landed cost; keep Sheikhupura as fallback",
         "Pilot before full switch; retain fallback lane contracts", "OTIF of pilot zones below 92%",
         "Distribution Manager"),
        ("R9", "Machine spare stockout stops a line", "MRO", 3, 4,
         "Intermittent MRO spares (loopers, wash seals, belts) at or below floor",
         "Critical-spare floor of 2; monthly spares review", "Any critical spare at zero", "Maintenance"),
        ("R10", "Outbound transport emissions and fuel cost", "ESG", 3, 2,
         f"Base network ~{plans.get('Network MILP', plans.get('As-is'))['co2_t']:.1f} t CO2e over 24 months (assumed factors)",
         "Consolidate loads, prefer the MILP network; track fuel index monthly", "Fuel +15% (M3 scenario)",
         "Distribution Manager"),
    ]
    rr = pd.DataFrame(risks, columns=["id", "risk", "area", "likelihood", "impact", "evidence",
                                      "mitigation", "trigger", "owner"])
    rr["score"] = rr.likelihood * rr.impact
    rr["rating"] = pd.cut(rr.score, [0, 6, 12, 19, 25], labels=["Low", "Medium", "High", "Critical"])
    rr = rr.sort_values("score", ascending=False).reset_index(drop=True)
    return esg, rr, plans


def clean(o):
    """Make the payload strict JSON: NaN/inf -> null, numpy scalars -> Python."""
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, np.generic):
        o = o.item()
    if isinstance(o, float) and (math.isnan(o) or math.isinf(o)):
        return None
    return o


# --------------------------------------------------------------------------- main
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    RISK_OUT.mkdir(parents=True, exist_ok=True)
    fc = forecast_module()
    inv, inv_trend = inventory_module(fc["weekly_forecast_pairs"])
    f = load_fact()
    inv = add_release_advice(inv, f)
    bt, inv_date = policy_backtest(), stock_date()
    kpi, monthly, by_cat, sc = procurement_module(f)
    d, res, card, importance, lift, ablation, open_, scorer = ml_module(f)
    gate = release_gate(d, scorer)
    gate.to_csv(OUT / "release_gate.csv", index=False)
    reg = risk_register(open_, inv, scorer.threshold)
    ew, ew_sum = early_warning(d, scorer, inv)
    ew.to_csv(OUT / "early_warning_register_2026-09-30.csv", index=False)
    scen, base_below = scenario_module(inv, reg, kpi)
    esg, rr, plans = risk_esg_module(kpi, inv, reg, fc, card, f)

    # Supplier risk ranking: blend of observed late share, quality and spend exposure
    test_mask = (d.open_line == 0) & (d.issue_date >= SPLIT_DATE)
    sup_risk = (d[test_mask].assign(p=scorer.risk(d[test_mask]))
                .groupby("supplier_id").p.mean().rename("model_risk"))
    sc = sc.merge(sup_risk, left_on="supplier_id", right_index=True, how="left")
    sc["risk_index"] = (0.5 * (1 - sc.otif) + 0.3 * sc.model_risk.fillna(sc.model_risk.mean())
                        + 0.2 * (1 - sc.quality_acceptance) * 10) * 100
    sc = sc.sort_values("risk_index", ascending=False)

    # ---- files
    res.to_csv(OUT / "model_comparison.csv", index=False)
    importance.to_csv(OUT / "feature_importance.csv", index=False)
    ablation.to_csv(OUT / "ml_signal_ablation.csv", index=False)
    lift.to_csv(OUT / "lift_by_decile.csv", index=False)
    reg.to_csv(OUT / "po_risk_register.csv", index=False)
    scen.to_csv(OUT / "decision_challenge_scenarios.csv", index=False)
    inv.to_csv(OUT / "inventory_actions.csv", index=False)
    sc.to_csv(OUT / "supplier_risk_ranking.csv", index=False)
    (OUT / "model_card.json").write_text(json.dumps(card, indent=2))
    esg.to_csv(RISK_OUT / "esg_indicators.csv", index=False)
    rr.to_csv(RISK_OUT / "risk_register.csv", index=False)

    chain = dict(
        weekly_forecast_pairs=fc["weekly_forecast_pairs"],
        denim_m_per_pair=r(inv.loc[inv.sku == "DM-DENIM", "gross_per_pair"].iloc[0], 3),
        denim_weekly_m=r(inv.loc[inv.sku == "DM-DENIM", "fc_weekly_requirement"].iloc[0], 0),
        m2_denim_daily_m=r(inv.loc[inv.sku == "DM-DENIM", "mean_daily"].iloc[0], 0),
        materials_reorder=int((inv.status == "Reorder now").sum()),
        reorder_value=r(inv.recommended_order_value.sum(), 0),
        open_po_lines=kpi["open_lines"], high_risk=int(reg.band.isin(["Critical", "High"]).sum()),
        ready_by_need_pct=r(kpi["ready_by_need_pct"]))

    release = inv[inv.release_advice == "Release now"]
    hold = inv[inv.release_advice.str.startswith("Hold")]
    fg = inv["cls"].eq("Finished goods")
    empty = inv[~fg & (inv.days_supply < 1) & (inv.open_po_lines > 0)].sku.tolist()
    terms = read(M4 / "01_Data" / "supplier_master.csv").set_index("supplier_id").payment_term_days
    sc["payment_terms"] = sc.supplier_id.map(terms)
    ext_sc = sc[sc.external_commitment_PKR > 0]
    kpi["avg_payment_terms_days"] = float(np.average(ext_sc.payment_terms, weights=ext_sc.external_commitment_PKR))
    chain.update(
        reorder_forecast=int(inv.below_rop_forecast.sum()), lots=int((inv.recommended_order > 0).sum()),
        release_lots=len(release), release_value=r(release.recommended_order_value.sum(), 0),
        release_open_po=int((release.open_po_lines > 0).sum()),
        hold_lots=len(hold), hold_value=r(hold.recommended_order_value.sum(), 0), hold_items=hold.sku.tolist(),
        history_pairs_day=r(inv.loc[inv.sku == "DM-DENIM", "mean_daily"].iloc[0]
                            / inv.loc[inv.sku == "DM-DENIM", "gross_per_pair"].iloc[0]),
        forecast_pairs_day=r(fc["weekly_forecast_pairs"] / 7),
        empty_items=[dict(sku=k, lines=reg[reg.material_id == k].po_line_id.tolist()) for k in empty])

    hl = lambda x: None if pd.isna(x) else x
    data = dict(
        disclosure=DISCLOSURE, as_of=AS_OF.strftime("%d %b %Y"), seed=SEED,
        stock_as_of=f"{inv_date:%d %b %Y}".lstrip("0"),
        company="Nishat Mills Limited (PSX: NML)", sku="NML-MJ-IND-ST-W32L32",
        product="Men's 100% cotton indigo denim jeans, straight fit, W32 x L32",
        forecast=fc, chain=chain,
        exec=dict(
            committed_m=r(kpi["committed_PKR"] / 1e6), invoiced_m=r(kpi["invoiced_net_PKR"] / 1e6),
            paid_m=r(kpi["paid_PKR"] / 1e6), ap_open_m=r(kpi["ap_open_PKR"] / 1e6),
            overdue_m=r(kpi["overdue_PKR"] / 1e6), otif=r(kpi["otif_pct"]),
            ready_by_need=r(kpi["ready_by_need_pct"]),
            inventory_value_m=r(inv.inventory_value.sum() / 1e6, 2),
            raw_value_m=r(inv.loc[~fg, "inventory_value"].sum() / 1e6, 2),
            fg_value_m=r(inv.loc[fg, "inventory_value"].sum() / 1e6, 2),
            inventory_trend=[dict(week=k.strftime("%Y-%m-%d"), value=r(v / 1e6, 2)) for k, v in inv_trend.items()],
            fill_rate_baseline=r(bt["fill_base"]), fill_rate_improved=r(bt["fill_improved"]),
            turns=r(bt["turns_base"]), turns_improved=r(bt["turns_improved"]), policy_saving_m=r(bt["saving"] / 1e6, 2),
            lost_pair_cost=r(bt["lost_pair_cost"], 0), lost_pair_breakeven=r(bt["breakeven"], 0),
            forecast_accuracy=fc["metrics"]["accuracy_pct"],
            reorder_items=chain["materials_reorder"], high_risk_pos=chain["high_risk"],
            open_lines=kpi["open_lines"], missed_discount_m=r(kpi["missed_discount_PKR"] / 1e6, 2),
            leakage_m=r(kpi["leakage_PKR"] / 1e6, 2)),
        procurement=dict(
            kpi={k: (r(v, 2) if isinstance(v, float) else v) for k, v in kpi.items()},
            monthly=[dict(month=m.issue_month, committed_m=r(m.committed / 1e6, 2), invoiced_m=r(m.invoiced / 1e6, 2),
                          otif=r(m.otif_pct), ready=r(m.ready_pct), pr_to_po=r(m.pr_to_po), lines=int(m.lines))
                     for m in monthly.itertuples()],
            by_category=[dict(category=k, value_m=r(v / 1e6, 2)) for k, v in by_cat.items()],
            suppliers=[dict(id=s.supplier_id, name=s.name, origin=s.origin, segment=s.segment, lines=int(s.lines),
                            otif=r(s.otif * 100), quality=r(s.quality_acceptance * 100, 2),
                            spend_share=r(s.spend_share * 100, 2), spend_m=r(s.external_commitment_PKR / 1e6, 2),
                            overdue_m=r(s.overdue_PKR / 1e6, 2), open_ncr=int(s.open_ncr),
                            model_risk=r(hl(s.model_risk) * 100 if not pd.isna(s.model_risk) else None),
                            risk_index=r(s.risk_index), terms=int(s.payment_terms)) for s in sc.itertuples()]),
        inventory=[dict(sku=x.sku, name=x.name, cls=x.cls, uom=x.uom, abc=x.abc, xyz=x.xyz,
                        on_hand=r(x.on_hand, 1), position=r(x.position, 1), rop=r(x.rop, 0),
                        rop_fc=r(x.rop_forecast, 0), fc_ratio=r(x.fc_ratio, 5), turns=r(x.turns, 1),
                        open_po=int(x.open_po_lines), advice=x.release_advice,
                        safety_stock=r(x.safety_stock, 0), lot=r(x.lot, 0), days_supply=r(x.days_supply, 1),
                        mean_daily=r(x.mean_daily, 3), sd_daily=r(x.sd_daily, 3), lead_days=r(x.lead_days, 2),
                        lead_sd=r(x.lead_sd, 2), z=r(x.z, 3), unit_cost=r(x.unit_cost, 2),
                        status=x.status, order=r(x.recommended_order, 0),
                        order_value=r(x.recommended_order_value, 0), value=r(x.inventory_value, 0),
                        per_pair=r(x.gross_per_pair, 4) if not pd.isna(x.gross_per_pair) else None)
                   for x in inv.itertuples(index=False)],
        ml=dict(card=card, gate=[dict(gate=x.gate, recall=r(x.recall * 100), precision=r(x.precision * 100),
                                      flagged=r(x.flagged_share * 100), caught=int(x.late_lines_caught),
                                      false_alarms=int(x.false_alarms)) for x in gate.itertuples(index=False)],
                comparison=[{k: (r(v, 3) if isinstance(v, float) else v) for k, v in row.items()}
                            for row in res.to_dict("records")],
                importance=[dict(feature=a, value=r(b, 4)) for a, b in importance.head(10).itertuples(index=False)],
                ablation=[dict(set=x.feature_set, features=x.features, auc=r(x.roc_auc, 3), pr_auc=r(x.pr_auc, 3))
                          for x in ablation.itertuples(index=False)],
                lift=[dict(decile=int(i) + 1, lines=int(n), miss=r(m * 100), p=r(pp * 100))
                      for i, (dd, n, m, pp) in enumerate(lift.itertuples(index=False))]),
        register=[dict(priority=int(x.priority), line=x.po_line_id, po=x.po_id, material=x.material_id, category=x.category,
                       supplier=x.supplier_id, origin=x.origin, criticality=x.criticality,
                       promised=x.promised_date.strftime("%Y-%m-%d"), need=x.required_by.strftime("%Y-%m-%d"),
                       days_to_need=int(x.days_to_need), open_qty=r(x.open_qty, 0), risk=r(x.risk * 100),
                       band=x.band, action=x.action, consequence=x.consequence,
                       cover=r(x.days_supply, 1) if not pd.isna(x.days_supply) else None)
                  for x in reg.itertuples(index=False)],
        early_warning=dict(summary=ew_sum, rows=[dict(
            line=x.po_line_id, po=x.po_id, material=x.material_id, category=x.category, supplier=x.supplier_id,
            origin=x.origin, criticality=x.criticality, promised=x.promised_date.strftime("%Y-%m-%d"),
            need=x.required_by.strftime("%Y-%m-%d"), days_to_need=int(x.days_to_need), buffer=int(x.buffer_days),
            qty=r(x.ordered_qty, 0), risk=r(x.risk * 100), trigger=x.trigger, band=x.band, action=x.action,
            cover=r(x.days_supply, 1) if not pd.isna(x.days_supply) else None, outcome=x.actual_outcome)
            for x in ew.itertuples(index=False)]),
        scenarios=[{k: (r(v, 0) if isinstance(v, float) else v) for k, v in row.items()}
                   for row in scen.to_dict("records")],
        risk=[{k: (int(v) if isinstance(v, (np.integer,)) else str(v) if k == "rating" else v)
               for k, v in row.items()} for row in rr.to_dict("records")],
        esg=[{k: (None if (isinstance(v, float) and math.isnan(v)) else v) for k, v in row.items()}
             for row in esg.to_dict("records")],
    )
    (OUT / "control_tower_data.json").write_text(json.dumps(clean(data), indent=1, default=str, allow_nan=False))
    print("Forecast holdout:", fc["metrics"])
    print(res.round(3).to_string(index=False))
    print(ablation.round(3).to_string(index=False))
    print(importance.head(8).round(4).to_string(index=False))
    print("Risk register bands:", reg.band.value_counts().to_dict())
    print("Early warning:", ew_sum)
    print(scen[["scenario", "materials_below_rop", "change_vs_base", "extra_rop_value_PKR"]].to_string(index=False))
    print(rr[["id", "risk", "score", "rating"]].to_string(index=False))
    return data


if __name__ == "__main__":
    main()
