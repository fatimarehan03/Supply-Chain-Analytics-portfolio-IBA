"""Embed outputs/control_tower_data.json into the offline Control Tower dashboard.

The portfolio fonts (assets/fonts, SIL OFL) and favicon are embedded as data URIs so the single
HTML file still works offline, opened from a local copy, with no other files beside it.
"""
import base64
from pathlib import Path

CAP = Path(__file__).resolve().parents[1]
ASSETS = CAP.parent / "assets"


def data_uri(path: Path, mime: str) -> str:
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()


FONTS = [("Inter", "Inter-latin.woff2", "400 700"), ("Plus Jakarta Sans", "PlusJakartaSans-latin.woff2", "500 800")]
font_css = "".join(
    f"@font-face{{font-family:\"{name}\";font-style:normal;font-weight:{weight};font-display:swap;"
    f"src:url({data_uri(ASSETS / 'fonts' / file, 'font/woff2')}) format(\"woff2\")}}\n"
    for name, file, weight in FONTS)

data = (CAP / "outputs" / "control_tower_data.json").read_text()
html = (CAP / "src" / "control_tower_template.html").read_text()
html = (html.replace("/*__FONTS__*/", font_css)
            .replace("__FAVICON__", data_uri(ASSETS / "img" / "favicon.svg", "image/svg+xml"))
            .replace("__DATA__", data.replace("</", "<\\/")))
out = CAP / "dashboard" / "Control_Tower.html"
out.parent.mkdir(exist_ok=True)
out.write_text(html)
print("wrote", out.relative_to(CAP.parent), f"{len(html) / 1024:.0f} KB")
