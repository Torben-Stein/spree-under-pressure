"""Annual discharge statistics by hydrological year (1 Nov to 31 Oct)."""

import pandas as pd
from scipy.stats import spearmanr

from spree.analysis.climate import trend

# Upstream to downstream. Spreewitz is left out until its licence is confirmed.
STATIONS = [
    "Spremberg",
    "Bräsinchen",
    "Cottbus",
    "Lübben",
    "Leibsch UP",
    "Beeskow UP",
    "Hohenbinde",
]


def select(daily: pd.DataFrame) -> pd.DataFrame:
    """Daily discharge of the publishable Brandenburg gauges."""
    d = daily[(daily.parameter == "discharge") & (daily.source == "LfU Pegelportal")]
    return d[d.station.isin(STATIONS)]


def annual(q: pd.DataFrame, max_missing: int = 5) -> pd.DataFrame:
    """Per station and hydrological year: MQ, NQ (lowest day), NM7Q, summer mean, raw share.

    Years missing more than ``max_missing`` days are left out. NM7Q is the lowest 7-day mean,
    which is less sensitive to a single odd day than NQ.
    """
    out = []
    for (st, hy), g in q.groupby(["station", "hydro_year"]):
        n = (pd.Timestamp(hy, 10, 31) - pd.Timestamp(hy - 1, 11, 1)).days + 1
        if len(g) < n - max_missing:
            continue
        s = g.set_index("date")["value"].asfreq("D")
        summer = s[s.index.month.isin([6, 7, 8])]
        out.append(
            {
                "station": st,
                "year": hy,
                "mq": s.mean(),
                "nq": s.min(),
                "nm7q": s.rolling(7).mean().min(),
                "summer": summer.mean(),
                "raw_share": (g["quality"] == "raw").mean(),
            }
        )
    return pd.DataFrame(out)


def days_below(q: pd.DataFrame, reference: pd.DataFrame) -> pd.DataFrame:
    """Days per hydrological year below each station's threshold (``station`` -> ``limit``)."""
    d = q.merge(reference, on="station")
    d["below"] = d["value"] < d["limit"]
    return d.groupby(["station", "hydro_year"])["below"].sum().rename("days").reset_index()


def trends(annual_stats: pd.DataFrame, starts: tuple[int, ...], measure: str) -> pd.DataFrame:
    """Sen's slope per station and start year, as % of the station mean per decade."""
    out = []
    for start in starts:
        for st in STATIONS:
            x = annual_stats[(annual_stats.station == st) & (annual_stats.year >= start)]
            t = trend(x.year, x[measure])
            f = 100 / x[measure].mean()
            out.append((start, st, t.per_decade * f, t.low * f, t.high * f, t.p))
    return pd.DataFrame(out, columns=["start", "station", "slope", "low", "high", "p"])


def step_down(annual_stats: pd.DataFrame, early: tuple[int, int] = (1991, 1995)) -> pd.Series:
    """Per station, how many % lower mean flow (MQ) was after ``early`` than within it.

    Only stations with every year of ``early`` count, so a gap cannot pick the wet years.
    """
    a, b = early
    e = annual_stats[annual_stats.year.between(a, b)].groupby("station")["mq"].agg(["mean", "size"])
    later = annual_stats[annual_stats.year > b].groupby("station")["mq"].mean()
    full = e.index[e["size"] == b - a + 1]
    return (100 * (1 - later[full] / e.loc[full, "mean"])).reindex(
        [s for s in STATIONS if s in full]
    )


def weather_link(
    annual_stats: pd.DataFrame, weather: dict[str, pd.Series], measure: str = "summer"
) -> pd.DataFrame:
    """Rank correlation (Spearman) per station between yearly weather and ``measure``.

    ``weather`` maps a label to a series indexed by (hydrological) year. Ranks, so that a few very
    wet years cannot dominate. Columns: station, weather, rho, p, n.
    """
    out = []
    for label, w in weather.items():
        for st in STATIONS:
            x = annual_stats[annual_stats.station == st].set_index("year")[measure]
            x = pd.concat([x.rename("q"), w.rename("w")], axis=1, join="inner").dropna()
            r = spearmanr(x["w"], x["q"])
            out.append((st, label, float(r.statistic), float(r.pvalue), len(x)))
    return pd.DataFrame(out, columns=["station", "weather", "rho", "p", "n"])


def in_dry_years(
    annual_stats: pd.DataFrame, wet: pd.Series, below: float = -100
) -> tuple[pd.Series, list[int]]:
    """Median of ``pct`` (summer flow, % of the station's normal) per station in dry years.

    Dry years are those where ``wet`` (e.g. rain minus evaporation, anomaly in mm) is under
    ``below``. Returns the medians, upstream to downstream, and the dry years.
    """
    dry = sorted(int(y) for y in wet.index[wet < below])
    d = annual_stats[annual_stats.year.isin(dry)]
    return d.groupby("station")["pct"].median().reindex(STATIONS), dry
