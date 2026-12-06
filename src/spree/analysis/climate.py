"""Regional annual climate series built from station anomalies."""

from dataclasses import dataclass

import pandas as pd
from scipy import stats

# Four long records along the river from Saxony to Berlin.
CORE = ["Görlitz", "Cottbus", "Lindenberg", "Berlin-Tempelhof"]
REFERENCE = (1991, 2020)
MEANS = {"air_temperature"}


def annual(monthly: pd.DataFrame, parameter: str) -> pd.DataFrame:
    """Calendar-year values per core station; only years with twelve complete months."""
    m = monthly[
        (monthly.source == "DWD CDC")
        & (monthly.parameter == parameter)
        & monthly.station.isin(CORE)
        & monthly.complete
    ]
    g = m.groupby(["station", m.month.dt.year.rename("year")])["value"].agg(["mean", "sum", "size"])
    g = g[g["size"] == 12].reset_index()
    g["value"] = g["mean"] if parameter in MEANS else g["sum"]
    return g[["station", "year", "value"]]


def regional(monthly: pd.DataFrame, parameter: str, min_stations: int = 2) -> pd.DataFrame:
    """Mean of station anomalies from 1991-2020, so missing stations cannot shift the level.

    Columns: year, anomaly, normal (mean of the station normals), stations, value.
    """
    a = annual(monthly, parameter)
    ref = a[a.year.between(*REFERENCE)].groupby("station")["value"].mean()
    a["anomaly"] = a["value"] - a["station"].map(ref)
    out = a.groupby("year").agg(anomaly=("anomaly", "mean"), stations=("station", "size"))
    out = out[out.stations >= min_stations].reset_index()
    out["normal"] = ref.mean()
    out["value"] = out["normal"] + out["anomaly"]
    return out


@dataclass(frozen=True)
class Trend:
    per_decade: float
    low: float
    high: float
    p: float
    n: int

    @property
    def verdict(self) -> str:
        return "clear" if self.p < 0.05 else "not distinguishable from chance"


def trend(years: pd.Series, values: pd.Series) -> Trend:
    """Sen's slope per decade with 95 % interval, and the Mann-Kendall (Kendall tau) p-value."""
    s = stats.theilslopes(values, years, 0.95)
    p = stats.kendalltau(years, values).pvalue
    return Trend(s.slope * 10, s.low_slope * 10, s.high_slope * 10, float(p), len(years))
