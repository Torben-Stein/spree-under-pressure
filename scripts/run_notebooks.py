"""Run every notebook without saving it, which refreshes the images in figures/."""

import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
for path in sorted((ROOT / "notebooks").glob("*.ipynb")):
    print("running", path.name, file=sys.stderr)
    NotebookClient(nbformat.read(path, 4), timeout=900).execute(cwd=str(ROOT / "notebooks"))
