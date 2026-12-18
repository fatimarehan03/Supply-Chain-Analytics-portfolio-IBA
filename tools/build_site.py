"""Writes the data the landing page (index.html) and the capstone deck draw their charts from.

Both snapshots come from 05-Capstone/outputs/control_tower_data.json, the same file that feeds the
Control Tower, so the site, the deck and the dashboard always show the same numbers. The figures on
the two decks (the capstone deck and "How it was built") are typed into their slides, so this script
also recomputes each one from the data and stops with an error if any slide no longer matches.
Run from the repository root after 05-Capstone/src/capstone.py:  python tools/build_site.py
"""
import csv
import html
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "05-Capstone" / "outputs" / "control_tower_data.json"
PAGE = ROOT / "index.html"
DECK = ROOT / "05-Capstone" / "presentation" / "Capstone_Presentation.html"
BUILD = ROOT / "05-Capstone" / "presentation" / "How_It_Was_Built.html"
M3_SCENARIOS = ROOT / "03- Network-Sourcing" / "M3-Distribution-Network" / "outputs" / "scenario_results.csv"


def snapshot(d: dict) -> dict:
    fc = d["forecast"]
    hold = {h["week"]: h["forecast"] for h in fc["holdout"]}
    fwd = {f["week"]: f["forecast"] for f in fc["forward"]}
    weeks = [s["week"] for s in fc["series"]] + [f["week"] for f in fc["forward"]]
    card, rule = d["ml"]["card"], d["ml"]["comparison"][0]
    best = next(c for c in d["ml"]["comparison"] if c["model"] == card["algorithm"])
    monthly = d["procurement"]["monthly"]
    return {
        "as_of": d["as_of"],
        "demand": {
            "weeks": weeks,
            "actual": [s["actual"] for s in fc["series"]] + [None] * len(fc["forward"]),
            "forecast": [hold.get(w, fwd.get(w)) for w in weeks],
            "holdout_start": fc["holdout"][0]["week"],
        },
        "monthly": {"month": [m["month"] for m in monthly], "ready": [m["ready"] for m in monthly],
                    "otif": [m["otif"] for m in monthly]},
        "catch": {"rule": card["caught_by_rule"], "model": card["caught_by_model"], "missed": card["confusion"]["fn"],
                  "recall": round(best["recall"] * 100, 1), "precision": round(best["precision"] * 100, 1),
                  "rule_recall": round(rule["recall"] * 100, 1)},
    }


def deck_data(d: dict) -> dict:
    card = d["ml"]["card"]
    return {
        "catch": {"rule": card["caught_by_rule"], "model": card["caught_by_model"], "missed": card["confusion"]["fn"]},
        "lift": [{"decile": r["decile"], "lines": r["lines"], "miss": r["miss"]} for r in d["ml"]["lift"]],
        "base_rate": card["segment_positive_rate_test"],
        "ablation": [{"set": r["set"], "auc": r["auc"]} for r in d["ml"]["ablation"]],
    }


def deck_facts(d: dict) -> list[str]:
    """Strings the deck must contain, written from the data."""
    card, e, c = d["ml"]["card"], d["exec"], d["ml"]["card"]["confusion"]
    best = next(x for x in d["ml"]["comparison"] if x["model"] == card["algorithm"])
    scn = {s["scenario"]: s for s in d["scenarios"]}
    late = c["tp"] + c["fn"]
    facts = [
        f"{best['recall'] * 100:.1f}%", f"{best['precision'] * 100:.1f}%",
        f"{c['tp']:,} of {late:,} late lines", f"{c['fp']} false alarms", f"{c['fn']} late lines",
        f"{card['caught_by_rule']} caught", f"{card['caught_by_model']} more",
        f"{card['rule_hit_rate_train']}% of such training lines",
        f"{card['train_rows']:,} earlier lines", f"{card['test_rows']:,} lines issued",
        f"{e['forecast_accuracy']}%", f"{e['otif']}%", f"{e['ready_by_need']}%",
        f"{e['reorder_items']} of {len(d['inventory'])}", f"{e['open_lines']} lines",
        f"PKR {e['invoiced_m']:,.0f}m", f"PKR {e['committed_m']:,.0f}m committed",
    ]
    base = scn["Five POs needing attention"]["materials_below_rop"]
    facts.append(f"Base: {base} of 25 raw materials")
    for name in ("Demand +20%", "Supplier lead time +7 days", "Demand +20% and lead time +7 days"):
        s = scn[name]
        facts.append(f"{s['materials_below_rop']} of 25 (+{s['change_vs_base']}")
        facts.append(f"PKR {s['extra_rop_value_PKR'] / 1e6:.2f}m more")
    return facts


def build_facts(d: dict) -> list[str]:
    """Strings the "How it was built" deck must show, recomputed here rather than copied.

    These are the deck's recompute checks (recall and precision, the denim reorder point, the Milestone 3
    saving), so a change in any module's data that is not carried onto the slides stops the build.
    """
    e, card, ch = d["exec"], d["ml"]["card"], d["chain"]
    c = card["confusion"]
    late, flagged = c["tp"] + c["fn"], c["tp"] + c["fp"]
    facts = [
        f"{e['forecast_accuracy']}%", f"{e['otif']}%", f"{e['ready_by_need']}%",
        f"About {ch['weekly_forecast_pairs']:,.0f} pairs a week", f"{ch['denim_m_per_pair']:.3f} m of denim a pair",
        f"About {ch['weekly_forecast_pairs'] * ch['denim_m_per_pair']:,.0f} m a week",
        f"Recall = {c['tp']:,} ÷ {late:,} = {c['tp'] / late * 100:.1f}%",
        f"Precision = {c['tp']:,} ÷ {flagged:,} = {c['tp'] / flagged * 100:.1f}%",
        f"Rule alone = {card['caught_by_rule']:,} ÷ {late:,} = {card['caught_by_rule'] / late * 100:.1f}%",
        f"adds {card['caught_by_model']} late lines",
        f"{card['train_rows']:,} lines issued before", f"{card['test_rows']:,} lines issued after",
        f"The {card['threshold']} threshold",
        f"AUC {card['segment_auc_buffer_only']:.3f} with it, {card['segment_auc_without_cushion']:.3f} without",
    ]
    # Milestone 2 reorder point for denim, recomputed from its inputs
    m = next(i for i in d["inventory"] if i["sku"] == "DM-DENIM")
    d_l = m["mean_daily"] * m["lead_days"]
    v_demand, v_lead = m["lead_days"] * m["sd_daily"] ** 2, m["mean_daily"] ** 2 * m["lead_sd"] ** 2
    sigma = math.sqrt(v_demand + v_lead)
    ss = m["z"] * sigma
    facts += [
        f"d = {m['mean_daily']:g} m a day, σd = {m['sd_daily']:g} m, L = {m['lead_days']:g} days, "
        f"σL = {m['lead_sd']:g} days, z = {m['z']:g}",
        f"d × L = {m['mean_daily']:g} × {m['lead_days']:g} = {d_l:,.1f} m",
        f"√({v_demand:,.0f} + {v_lead:,.0f}) = {sigma:,.1f}",
        f"Safety stock = {m['z']:g} × {sigma:,.1f} = {ss:,.0f} m",
        f"ROP = {d_l + ss:,.0f} m", f"Milestone 2 publishes {m['rop']:,.0f} m",
        f"About {v_lead / (v_demand + v_lead) * 100:.0f}% of the variance",
    ]
    # Milestone 3 base-case saving: As-is vs the network MILP, annualised
    with M3_SCENARIOS.open(newline="", encoding="utf-8") as f:
        base = {r["plan"]: r for r in csv.DictReader(f) if r["scenario"] == "Base"}
    asis, milp = float(base["As-is"]["annualized_pkr"]), float(base["Network MILP"]["annualized_pkr"])
    setup = float(base["Network MILP"]["setup_cash_pkr"])
    saving = asis - milp
    facts += [
        f"{saving:,.0f} ÷ {round(asis, -3):,.0f} = {saving / asis * 100:.2f}%",
        f"{saving:,.0f} − {setup:,.0f} = PKR {saving - setup:,.0f}",
        f"{setup:,.0f} ÷ {saving:,.0f} × 12 = {setup / saving * 12:.1f} months",
    ]
    return facts


def slide_text(page: str) -> str:
    """The text on a deck's slides, without its speaker notes, tags or entities."""
    page = re.sub(r'<aside class="notes">.*?</aside>|<script.*?</script>|<style.*?</style>', "", page, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", page)))


def check(name: str, page: str, facts: list[str]) -> None:
    text = slide_text(page)
    missing = [f for f in facts if f not in text]
    if missing:
        raise SystemExit(f"{name} no longer matches the data. Update these figures on the slides: " + "; ".join(missing))
    print(f"{name}: figures match the data ({len(facts)} checked)")


def inject(path: Path, block_id: str, payload: dict) -> str:
    data = json.dumps(payload, separators=(",", ":"))
    html = path.read_text(encoding="utf-8")
    new, n = re.subn(rf'(<script type="application/json" id="{block_id}">).*?(</script>)',
                     lambda m: m.group(1) + data + m.group(2), html, flags=re.S)
    assert n == 1, f"{block_id} block not found in {path.name}"
    path.write_text(new, encoding="utf-8")
    print(f"wrote {block_id} to {path.name} ({len(data) // 1024} KB)")
    return new


def main():
    d = json.loads(DATA.read_text())
    inject(PAGE, "snapshot", snapshot(d))
    deck = inject(DECK, "deck-data", deck_data(d))
    check("Capstone deck", deck, deck_facts(d))
    check("How it was built deck", BUILD.read_text(encoding="utf-8"), build_facts(d))


if __name__ == "__main__":
    main()
