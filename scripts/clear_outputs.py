"""Remove outputs from notebooks/*.ipynb: they are committed without them, and Quarto adds them."""

import json
from pathlib import Path

for path in sorted((Path(__file__).resolve().parents[1] / "notebooks").glob("*.ipynb")):
    nb = json.loads(path.read_text())
    for cell in nb["cells"]:
        if cell["cell_type"] == "code":
            cell["outputs"], cell["execution_count"] = [], None
        cell["metadata"] = {}
        if isinstance(cell["source"], list):
            cell["source"] = "".join(cell["source"])
    nb["metadata"] = {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}
    }
    path.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n")
