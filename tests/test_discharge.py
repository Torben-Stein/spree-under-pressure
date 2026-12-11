import pandas as pd
import pytest

from spree.analysis.discharge import (
    STATIONS,
    annual,
    days_below,
    in_dry_years,
    step_down,
    weather_link,
)


def _q(days_missing: int = 0) -> pd.DataFrame:
    d = pd.date_range("2000-11-01", "2001-10-31")[days_missing:]
    df = pd.DataFrame({"station": "Cottbus", "date": d, "value": 5.0, "quality": "raw"})
    df["hydro_year"] = 2001
    return df


def test_annual_and_incomplete_year() -> None:
    a = annual(_q()).iloc[0]
    assert (a.year, a.mq, a.nq, a.raw_share) == (2001, 5.0, 5.0, 1.0)
    assert a.nm7q == pytest.approx(5.0)
    assert annual(_q(6)).empty


def test_days_below() -> None:
    q = _q()
    q.loc[:9, "value"] = 1.0
    ref = pd.DataFrame({"station": ["Cottbus"], "limit": [2.0]})
    assert days_below(q, ref)["days"].tolist() == [10]


def test_step_down_needs_every_early_year() -> None:
    rows = [("Cottbus", y, 20.0 if y <= 1995 else 15.0) for y in range(1991, 2001)]
    rows += [("Lübben", y, 9.0) for y in range(1993, 2001)]
    d = step_down(pd.DataFrame(rows, columns=["station", "year", "mq"]))
    assert d.to_dict() == {"Cottbus": pytest.approx(25.0)}


def test_weather_link_ranks() -> None:
    years = range(1991, 2001)
    stats = pd.DataFrame(
        [(s, y, float(y) if s == "Cottbus" else -float(y)) for s in STATIONS for y in years],
        columns=["station", "year", "summer"],
    )
    wet = pd.Series([y**2 for y in years], index=list(years))
    r = weather_link(stats, {"wet": wet}).set_index("station")["rho"]
    assert r["Cottbus"] == pytest.approx(1.0) and r["Hohenbinde"] == pytest.approx(-1.0)


def test_in_dry_years() -> None:
    stats = pd.DataFrame(
        [("Cottbus", y, p) for y, p in [(2001, 90.0), (2002, 50.0), (2003, 70.0)]],
        columns=["station", "year", "pct"],
    )
    wet = pd.Series({2001: 20.0, 2002: -150.0, 2003: -120.0})
    med, dry = in_dry_years(stats, wet)
    assert dry == [2002, 2003] and med["Cottbus"] == pytest.approx(60.0)
