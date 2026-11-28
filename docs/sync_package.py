"""Copy the package next to the web page so that GitHub Pages can serve it to
Pyodide. Run after any change in src/quietest_paths:

    python docs/sync_package.py
"""

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "quietest_paths"
DST = ROOT / "docs" / "py" / "quietest_paths"

if DST.exists():
    shutil.rmtree(DST)
DST.mkdir(parents=True)
files = sorted(p.name for p in SRC.glob("*.py"))
for name in files:
    shutil.copy(SRC / name, DST / name)
(DST.parent / "files.json").write_text('["' + '", "'.join(files) + '"]\n')
print(f"copied {len(files)} files to {DST.relative_to(ROOT)}")
