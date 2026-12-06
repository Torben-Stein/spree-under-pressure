"""Daily discharge embedded in LfU Brandenburg Pegelportal pages (not an API: may break)."""

import re

import pandas as pd

from spree.clean.schema import tidy
from spree.fetch.http import Fetcher

URL = "https://pegelportal.brandenburg.de/messstelle.php?fgid=6&pkz={}&thema=q_graph"
DAY_MS = 86_400_000
_POINT = re.compile(r"dataTaW\.push\(\{x: (-?\d+), y: ([^,}]+), primStatus: '([^']*)'")


def parse(text: str) -> pd.DataFrame:
    """Discharge is the second ``dataTaW`` array; the first is level."""
    parts = re.split(r"var dataTaW ?= ?new Array", text)[1:]
    if len(parts) != 2:
        raise ValueError(f"expected level and discharge arrays, found {len(parts)}")
    # Spreewitz and Beeskow repeat values at other hours. True daily means sit at midnight.
    pts = [p for p in _POINT.findall(parts[1]) if int(p[0]) % DAY_MS == 0]
    if not pts:
        raise ValueError("no midnight discharge points")
    df = pd.DataFrame(pts, columns=["ms", "value", "status"])
    df["date"] = pd.to_datetime(df.pop("ms").astype("int64"), unit="ms")
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df["quality"] = df.pop("status").map(lambda s: "checked" if s.startswith("Gepr") else "raw")
    return df


def fetch(f: Fetcher, stations: dict[str, str]) -> pd.DataFrame:
    out = []
    for pkz, name in stations.items():
        text = f.get(f"pegelportal/{pkz}.html", URL.format(pkz)).decode("latin-1")
        out.append(
            tidy(
                parse(text),
                source="LfU Pegelportal",
                station_id=pkz,
                station=name,
                parameter="discharge",
                unit="m³/s",
            )
        )
    return pd.concat(out, ignore_index=True)
