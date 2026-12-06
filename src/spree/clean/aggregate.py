"""Gap flags, data flags, and monthly aggregates."""

import pandas as pd

from spree.clean.schema import hydrological_year

KEY = ["source", "station_id", "station", "parameter", "unit"]
SUMS = {"precipitation", "evapotranspiration", "climatic_water_balance"}

# Daily means outside these limits are sensor faults for a lowland river, not extremes.
PLAUSIBLE = {
    "water_temperature": (-0.5, 35),
    "conductivity": (100, 2500),
    "oxygen": (0, 30),
    "ph": (5, 11),
}
UNUSABLE = {"implausible"}


def water_balance(daily: pd.DataFrame) -> pd.DataFrame:
    """Precipitation minus FAO grass evapotranspiration, where both exist for the day."""
    key = ["source", "station_id", "station", "unit", "date"]
    p = daily[daily.parameter == "precipitation"]
    e = daily[daily.parameter == "evapotranspiration"]
    m = p.merge(e, on=key, suffixes=("", "_e"))
    m = m.assign(
        value=m["value"] - m["value_e"], parameter="climatic_water_balance", quality="derived"
    )
    return m[daily.columns.tolist()]


def annotate(daily: pd.DataFrame) -> pd.DataFrame:
    """Add hydrological year and a note for known weaknesses."""
    d = daily.copy()
    d["hydro_year"] = hydrological_year(d["date"])
    d["flag"] = ""
    early = (d.station == "Sophienwerder") & (d.parameter == "discharge") & (d.date < "1998")
    d.loc[early, "flag"] = "possible_method_break"
    for par, (lo, hi) in PLAUSIBLE.items():
        sel = d.parameter == par
        d.loc[sel & ~d["value"].between(lo, hi), "flag"] = "implausible"
    return d


def gaps(daily: pd.DataFrame) -> pd.DataFrame:
    """One row per run of missing days inside each series."""
    out = []
    for k, g in daily.groupby(KEY, sort=False):
        full = pd.date_range(g.date.min(), g.date.max())
        miss = full.difference(pd.DatetimeIndex(g.date)).to_series()
        for _, run in miss.groupby((miss.diff() != pd.Timedelta(days=1)).cumsum()):
            out.append((*k, run.iloc[0], run.iloc[-1], len(run)))
    return pd.DataFrame(out, columns=[*KEY, "start", "end", "days"])


def monthly(daily: pd.DataFrame, min_share: float = 0.9) -> pd.DataFrame:
    """Monthly sums (rain, evaporation, balance) or means; ``complete`` needs 90 % of days.

    Sums need every day. Values flagged as sensor faults are left out.
    """
    if "flag" in daily:
        daily = daily[~daily["flag"].isin(UNUSABLE)]
    d = daily.assign(month=daily.date.dt.to_period("M").dt.to_timestamp())
    g = d.groupby([*KEY, "month"], sort=False)
    m = g.agg(
        mean=("value", "mean"),
        total=("value", "sum"),
        days=("value", "size"),
        unchecked_share=("quality", lambda q: (q == "raw").mean()),
    ).reset_index()
    m["value"] = m["total"].where(m.parameter.isin(SUMS), m["mean"])
    # A sum over missing days is too low, so sums need every day.
    share = m.days / m.month.dt.days_in_month
    m["complete"] = (share >= 1).where(m.parameter.isin(SUMS), share >= min_share)
    m["hydro_year"] = hydrological_year(m["month"])
    return m.drop(columns=["mean", "total"])
