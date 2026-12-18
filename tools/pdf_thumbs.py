"""Renders the first page of each memo and storyboard PDF as a thumbnail in assets/thumbs/.
Run from the repository root:  python tools/pdf_thumbs.py"""
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "thumbs"
PDFS = {
    "m1-memo": "01-forecasting/M1-Forecasting-Nishat-Mills/MGT353_Forecasting_M1_FatimaRehan_NishatMills_Executive_Decision_Memo.pdf",
    "m1-storyboard": "01-forecasting/M1-Forecasting-Nishat-Mills/MGT353_Forecasting_M1_FatimaRehan_NishatMills_Decision_Storyboard.pdf",
    "m2-memo": "02-Inventory/M2-Inventory-Management/04_Documentation/Management_Recommendation.pdf",
    "m3-memo": "03- Network-Sourcing/M3-Distribution-Network/docs/Management_Recommendation.pdf",
    "m4-memo": "03- Network-Sourcing/M4-Procurement-Sourcing/04_Documentation/Management_Recommendation.pdf",
}
OUT.mkdir(parents=True, exist_ok=True)
for name, rel in PDFS.items():
    page = pymupdf.open(ROOT / rel)[0]
    zoom = 900 / page.rect.width                     # 900 px wide, readable at 2x in a 450 px card
    page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom)).save(OUT / f"{name}.jpg", jpg_quality=84)
    print("rendered", name)
