from pathlib import Path
import csv, json
p=Path(__file__).resolve().parents[1]
d=json.loads((p/"02_Analysis/dashboard_data.json").read_text())
trend={r["sku"]:[] for r in d["items"]}
site={(r["date"],r["site"]):r["value_PKR"] for r in d["sites"]}
with (p/"01_Data/inventory_daily.csv").open(encoding="utf-8-sig",newline="") as f:
    dates=sorted({r["date"] for r in d["sites"]})[::7]
    for r in csv.DictReader(f):
        if r["date"] in dates or r["date"]==d["validation"]["through"]:
            trend[r["sku"]].append({"date":r["date"],"balance":float(r["inventory_position"])})
with (p/"02_Analysis/holdout_site_values.csv").open(encoding="utf-8-sig",newline="") as stream:
    holdout={(r["policy"],r["date"],r["site"]):float(r["value_PKR"]) for r in csv.DictReader(stream)}
for label,key in [("Baseline","baseline_daily"),("Improved","improved_daily")]:
    for r in d[key]:
        r["garment_value"]=holdout[(label,r["date"],"NML-GAR-01")]
        r["export_value"]=holdout[(label,r["date"],"NML-EXP-01")]
d["item_trends"]=trend
d.pop("sites",None)
d.pop("exceptions",None)
raw=(p/"02_Analysis/dashboard_template.html").read_text()
bundle=json.dumps(d,ensure_ascii=False,separators=(",",":")).replace("</","<\\/")
(p/"03_Dashboards/Inventory_Dashboard.html").write_text(raw.replace("__EXTRA_DATA__",bundle),encoding="utf-8")
