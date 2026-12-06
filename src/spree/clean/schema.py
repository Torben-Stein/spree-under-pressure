"""The shared long format for every observation."""

import pandas as pd

COLUMNS = ["source", "station_id", "station", "parameter", "unit", "date", "value", "quality"]


def tidy(
    df: pd.DataFrame, *, source: str, station_id: str, station: str, parameter: str, unit: str
) -> pd.DataFrame:
    """Label ``date``/``value`` (and optional ``quality``) rows; drop missing, sort by date."""
    out = df.assign(
        source=source, station_id=station_id, station=station, parameter=parameter, unit=unit
    )
    if "quality" not in out:
        out["quality"] = "not_stated"
    out["date"] = pd.to_datetime(out["date"]).astype("datetime64[ns]")
    out["value"] = pd.to_numeric(out["value"], errors="coerce")
    extra = [c for c in out.columns if c not in COLUMNS]
    return (
        out.dropna(subset=["date", "value"])
        .sort_values("date")[COLUMNS + extra]
        .reset_index(drop=True)
    )


def hydrological_year(dates: pd.Series) -> pd.Series:
    """German hydrological year: 1 Nov to 31 Oct, named after the year in which it ends."""
    return dates.dt.year + (dates.dt.month >= 11).astype(int)
