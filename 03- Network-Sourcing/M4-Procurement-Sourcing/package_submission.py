"""Build the LMS archive without temporary files or editor state."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
name = 'MGT353_M4_Fatima_Rehan_29142_NishatMills'
destination = root.parent / (name + '.zip')
with ZipFile(destination, 'w', compression=ZIP_DEFLATED, compresslevel=6) as archive:
    for f in sorted(root.rglob('*')):
        relative=f.relative_to(root)
        if f.is_file() and all(not part.startswith('.') and part!='__pycache__' for part in relative.parts):
            archive.write(f, Path('Milestone_4_Nishat_Mills')/relative)
with ZipFile(destination) as archive:
    assert archive.testzip() is None
    print(f'{destination.name}: {len(archive.namelist())} files')
