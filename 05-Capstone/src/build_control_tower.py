"""Embed outputs/control_tower_data.json into the offline Control Tower dashboard."""
from pathlib import Path

CAP = Path(__file__).resolve().parents[1]
data = (CAP / "outputs" / "control_tower_data.json").read_text()
html = (CAP / "src" / "control_tower_template.html").read_text().replace("__DATA__", data.replace("</", "<\\/"))
out = CAP / "dashboard" / "Control_Tower.html"
out.parent.mkdir(exist_ok=True)
out.write_text(html)
print("wrote", out.relative_to(CAP.parent), f"{len(html) / 1024:.0f} KB")
