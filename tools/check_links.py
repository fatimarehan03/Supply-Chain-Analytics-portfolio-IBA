"""Check that every relative link in the portfolio points at a file that exists.

Run from the repository root:  python tools/check_links.py

It reads every Markdown and HTML file in the repository, collects the targets of
Markdown links, href and src attributes, and checks each relative target on disk.
Links to this repository on github.com (tree/main or blob/main) and to the GitHub
Pages site are mapped back to the local path and checked the same way. Other web
addresses are not fetched. The script exits with an error listing any broken link.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
REPO_URLS = (
    "https://github.com/fatimarehan03/supply-chain-analytics-portfolio-iba/tree/main",
    "https://github.com/fatimarehan03/supply-chain-analytics-portfolio-iba/blob/main",
    "https://fatimarehan03.github.io/supply-chain-analytics-portfolio-iba",
)
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".ipynb_checkpoints"}
MD_LINK = re.compile(r"\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
ATTR = re.compile(r"""\b(?:href|src)\s*=\s*["']([^"']+)["']""", re.I)
TEMPLATE = re.compile(r"\$\{|\{\{|__[A-Z]+__")


def files():
    """Every Markdown and HTML page. Templates are skipped: their links resolve only after a build."""
    for p in sorted(ROOT.rglob("*")):
        if (p.suffix.lower() in {".md", ".html"} and p.is_file() and "template" not in p.name.lower()
                and not (SKIP_DIRS & set(p.relative_to(ROOT).parts))):
            yield p


def targets(path: Path):
    text = path.read_text(encoding="utf-8", errors="ignore")
    text = re.sub(r"<script\b[^>]*>.*?</script>", "", text, flags=re.S | re.I)
    found = ATTR.findall(text)
    if path.suffix.lower() == ".md":
        found += MD_LINK.findall(re.sub(r"```.*?```", "", text, flags=re.S))
    return found


def resolve(src: Path, link: str) -> Path | None:
    """Return the local file a link points at, or None when it is not ours to check."""
    link = link.strip()
    if not link or link.startswith(("#", "mailto:", "tel:", "data:", "javascript:")) or TEMPLATE.search(link):
        return None
    low = link.lower()
    for base in REPO_URLS:
        if low.startswith(base):
            rest = link[len(base):].lstrip("/")
            return ROOT / unquote(urlsplit(rest).path) if rest else ROOT
    if "://" in link or link.startswith("//"):
        return None
    path = unquote(urlsplit(link).path)
    return (ROOT / path.lstrip("/")) if path.startswith("/") else (src.parent / path)


def main() -> None:
    checked, broken = 0, []
    for src in files():
        for link in targets(src):
            dest = resolve(src, link)
            if dest is None:
                continue
            checked += 1
            if not dest.exists():
                broken.append(f"{src.relative_to(ROOT)} -> {link}")
    if broken:
        raise SystemExit(f"{len(broken)} broken link(s) of {checked} checked:\n  " + "\n  ".join(broken))
    print(f"links ok ({checked} checked)")


if __name__ == "__main__":
    sys.exit(main())
