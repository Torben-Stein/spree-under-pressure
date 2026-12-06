"""Annual discharge statistics by hydrological year (1 Nov to 31 Oct)."""

import pandas as pd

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
