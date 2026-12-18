"""Create and verify the hand-in archive from the completed deliverables."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parent
target = root.parent / "MGT353_M3_Fatima_Rehan_29142_NishatMills.zip"
exclude = {"__pycache__", ".git"}
with ZipFile(target, "w", compression=ZIP_DEFLATED, compresslevel=7) as archive:
    for file in sorted(root.rglob("*")):
        rel = file.relative_to(root)
        if file.is_file() and not exclude.intersection(rel.parts) and not file.name.endswith(".inspect.ndjson"):
            archive.write(file, Path("Milestone_3_Nishat_Mills") / rel)
with ZipFile(target) as archive:
    assert archive.testzip() is None
    names = archive.namelist()
    required = ["Nishat_Mills_Milestone_3.xlsx", "README.md", "model.py", "data/shipments.csv",
                "docs/Management_Recommendation.pdf", "dashboards/Dashboard_Exports.pdf",
                "outputs/validation.json", "dashboards/Distribution.html", "dashboards/COO.html",
                "dashboards/CEO.html", "docs/Power_Query.m"]
    assert all(f"Milestone_3_Nishat_Mills/{name}" in names for name in required)
    print(f"{target}: {len(names)} files, ZIP CRC verified")
