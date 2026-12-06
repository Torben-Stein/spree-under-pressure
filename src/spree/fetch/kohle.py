"""Annual Lausitz lignite output. No licence found yet: do not commit or publish these data."""

import io
import re

import openpyxl
import pandas as pd

from spree.fetch.http import Fetcher

PAGE = "https://kohlenstatistik.de/braunkohle/"


def parse(body: bytes) -> pd.DataFrame:
    ws = openpyxl.load_workbook(io.BytesIO(body), data_only=True)["ab 1950"]
    rows = list(ws.iter_rows(values_only=True))
    if not any("1 000 t" in str(r[0]) for r in rows[:6]):
        raise ValueError("unit '1 000 t' not found")
    head = next(r for r in rows if r[0] == "Jahr")
    col = [str(h).strip() for h in head].index("Lausitz")
    data = [(r[0], r[col] / 1000) for r in rows if isinstance(r[0], int) and r[col] is not None]
    return pd.DataFrame(data, columns=["year", "lausitz_mt"])


def fetch(f: Fetcher) -> pd.DataFrame:
    page = f.get("kohle/page.html", PAGE).decode("utf-8", "replace")
    m = re.search(r'href="([^"]*/Braunkohlenfoerderung\.xlsx)"', page)
    if not m:
        raise LookupError("lignite workbook link not found")
    return parse(f.get("kohle/foerderung.xlsx", m[1]))
