"""Writes the data the landing page (index.html) and the capstone deck draw their charts from.

Both snapshots come from 05-Capstone/outputs/control_tower_data.json, the same file that feeds the
Control Tower, so the site, the deck and the dashboard always show the same numbers. The deck's
headline figures are typed into its slides, so this script also checks that each one still matches
the data and stops with an error if it does not.
Run from the repository root after 05-Capstone/src/capstone.py:  python tools/build_site.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "05-Capstone" / "outputs" / "control_tower_data.json"
PAGE = ROOT / "index.html"
DECK = ROOT / "05-Capstone" / "presentation" / "Capstone_Presentation.html"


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
    ]
    base = scn["Five POs needing attention"]["materials_below_rop"]
    facts.append(f"Base: {base} of 25 raw materials")
    for name in ("Demand +20%", "Supplier lead time +7 days", "Demand +20% and lead time +7 days"):
        s = scn[name]
        facts.append(f"{s['materials_below_rop']} of 25 (+{s['change_vs_base']}")
        facts.append(f"PKR {s['extra_rop_value_PKR'] / 1e6:.2f}m more")
    return facts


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
    text = re.sub(r"<[^>]+>", "", deck)
    missing = [f for f in deck_facts(d) if f not in text]
    if missing:
        raise SystemExit("The deck no longer matches the data. Update these figures on the slides: " + "; ".join(missing))
    print(f"deck figures match the data ({len(deck_facts(d))} checked)")


if __name__ == "__main__":
    main()
