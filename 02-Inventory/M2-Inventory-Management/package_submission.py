"""Archive the finished local assignment. Keep the download outside the source tree."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
root = Path(__file__).resolve().parent
out = root.parent / f"{root.name}_NishatMills.zip"
with ZipFile(out, "w", ZIP_DEFLATED, compresslevel=8) as archive:
    for path in sorted(root.rglob("*")):
        if path.is_file() and not any(p.startswith(".") or p=="__pycache__" for p in path.relative_to(root).parts):
            archive.write(path, path.relative_to(root).as_posix())
with ZipFile(out) as archive:
    assert archive.testzip() is None
print(out)
