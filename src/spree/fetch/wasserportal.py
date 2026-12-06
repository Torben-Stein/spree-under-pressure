"""Wasserportal Berlin. No licence found yet: do not commit or publish these data."""

import csv
import io

import pandas as pd

from spree.clean.schema import tidy
from spree.fetch.http import Fetcher

BASE = "https://wasserportal.berlin.de/station.php?anzeige=d&station={}"
DAILY = {
    "owt": ("water_temperature", "°C"),
    "olf": ("conductivity", "µS/cm"),
    "oog": ("oxygen", "mg/l"),
    "oph": ("ph", "1"),
}
SAMPLES = {"Sulfat": "sulfate", "Eisen gesamt": "total_iron"}
SOURCE = "Wasserportal Berlin"


def _rows(body: bytes) -> list[list[str]]:
    return list(csv.reader(io.StringIO(body.decode("latin-1")), delimiter=";"))


def _num(s: str) -> float | None:
    return float(s.replace(",", ".")) if s.strip() else None


def parse_daily(body: bytes) -> pd.DataFrame:
    rows = _rows(body)
    col = rows[0].index("Tagesmittelwert")
    df = pd.DataFrame(
        [(r[0], _num(r[col])) for r in rows[1:] if len(r) > col], columns=["date", "value"]
    )
    df["date"] = pd.to_datetime(df["date"], format="%d.%m.%Y")
    df.attrs["header"] = ";".join(rows[0])
    return df[df["value"] != -777]


def parse_samples(body: bytes) -> pd.DataFrame:
    """Grab samples for the wanted parameters, keeping method, sign and detection limit."""
    keep = []
    for r in _rows(body):
        if len(r) < 9 or r[3] not in SAMPLES:
            continue
        limit = _num(r[9]) if len(r) > 9 else None
        keep.append((r[2], SAMPLES[r[3]], _num(r[7]), r[8], r[6], r[5], limit))
    cols = ["date", "parameter", "value", "unit", "sign", "method", "detection_limit"]
    df = pd.DataFrame(keep, columns=cols)
    df["date"] = pd.to_datetime(df["date"], format="%d.%m.%Y %H:%M:%S")
    return df


def fetch_daily(f: Fetcher, discharge: dict[str, str], sondes: dict[str, str]) -> pd.DataFrame:
    jobs = [(s, n, "odf", "discharge", "m³/s") for s, n in discharge.items()]
    jobs += [(s, n, t, p, u) for s, n in sondes.items() for t, (p, u) in DAILY.items()]
    out = []
    for sid, name, theme, par, unit in jobs:
        url = BASE.format(sid) + f"&thema={theme}&sreihe=tw&smode=c&sdatum=01.01.1990"
        df = parse_daily(f.get(f"wasserportal/{sid}_{theme}.csv", url, post=True))
        if unit != "1" and unit not in df.attrs["header"]:
            raise ValueError(f"{sid}/{theme}: unit {unit} not in header {df.attrs['header']}")
        out.append(tidy(df, source=SOURCE, station_id=sid, station=name, parameter=par, unit=unit))
    return pd.concat(out, ignore_index=True)


def fetch_samples(f: Fetcher, stations: dict[str, str]) -> pd.DataFrame:
    today = pd.Timestamp.today().strftime("%d.%m.%Y")
    out = []
    for sid, name in stations.items():
        url = BASE.format(sid) + (
            f"&sreihe=wa&smode=c&thema=opq&exportthema=pq&sdatum=01.01.1900&senddatum={today}"
        )
        df = parse_samples(f.get(f"wasserportal/{sid}_samples.csv", url, post=True))
        if not (df["unit"] == "mg/l").all():
            raise ValueError(f"{sid}: mixed sample units {set(df['unit'])}")
        for par, g in df.drop(columns="unit").groupby("parameter"):
            out.append(
                tidy(
                    g.drop(columns="parameter"),
                    source=SOURCE,
                    station_id=sid,
                    station=name,
                    parameter=str(par),
                    unit="mg/l",
                )
            )
    return pd.concat(out, ignore_index=True)
