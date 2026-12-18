"""Embeds the self-hosted woff2 fonts into assets/css/portfolio.css as data URIs.

Browsers block font files loaded from file:// pages, so data URIs keep the typography when
the site is opened from a downloaded copy (the offline demo backup). The woff2 files and their
SIL OFL licences stay in assets/fonts/. Run from the repository root:  python tools/embed_fonts.py
"""
import base64
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSS = ROOT / "assets" / "css" / "portfolio.css"


def data_uri(name: str) -> str:
    raw = (ROOT / "assets" / "fonts" / name).read_bytes()
    return "data:font/woff2;base64," + base64.b64encode(raw).decode()


def font_face_css() -> str:
    return (
        '@font-face { font-family: "Inter"; font-style: normal; font-weight: 400 700; font-display: swap; '
        f'src: url("{data_uri("Inter-latin.woff2")}") format("woff2"); }}\n'
        '@font-face { font-family: "Plus Jakarta Sans"; font-style: normal; font-weight: 500 800; font-display: swap; '
        f'src: url("{data_uri("PlusJakartaSans-latin.woff2")}") format("woff2"); }}\n'
    )


if __name__ == "__main__":
    css = CSS.read_text(encoding="utf-8")
    css = re.sub(r"@font-face \{[^}]*\}\n", "", css)
    css = css.replace("Fonts are self-hosted (SIL OFL), so the site also works offline. */\n",
                      "Fonts are self-hosted (SIL OFL), so the site also works offline. */\n" + font_face_css(), 1)
    CSS.write_text(css, encoding="utf-8")
    print(f"embedded fonts into {CSS.relative_to(ROOT)} ({CSS.stat().st_size // 1024} KB)")
