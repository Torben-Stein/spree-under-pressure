"""Sanity checks on the built data; skipped until ``make data`` has run."""

from pathlib import Path

import pandas as pd
import pytest

from spree.clean.aggregate import PLAUSIBLE, UNUSABLE

P = Path(__file__).resolve().parents[1] / "data/processed"
pytestmark = pytest.mark.skipif(not (P / "daily.parquet").exists(), reason="run make data")
RANGES = {
    "air_temperature": (-35, 40),
    "precipitation": (0, 250),
    "evapotranspiration": (-1, 15),
    "discharge": (-30, 500),
    "water_temperature": (-1, 35),
    "conductivity": (100, 2500),
    "oxygen": (0, 30),
    "ph": (5, 11),
}


@pytest.fixture(scope="module")
def daily() -> pd.DataFrame:
    return pd.read_parquet(P / "daily.parquet")


def test_no_duplicates(daily: pd.DataFrame) -> None:
    assert not daily.duplicated(["source", "station_id", "parameter", "date"]).any()


def test_few_values_are_flagged_as_faults(daily: pd.DataFrame) -> None:
    sensors = daily[daily.parameter.isin(PLAUSIBLE)]
    assert 0 < sensors.flag.isin(UNUSABLE).mean() < 0.005


@pytest.mark.parametrize("parameter", RANGES)
def test_ranges(daily: pd.DataFrame, parameter: str) -> None:
    lo, hi = RANGES[parameter]
    usable = ~daily.flag.isin(UNUSABLE)
    d = daily[(daily.parameter == parameter) & usable]
    bad = d[~d.value.between(lo, hi)]
    assert bad.empty, bad[["station", "date", "value"]].head(10).to_string()


def test_coverage(daily: pd.DataFrame) -> None:
    q = daily[(daily.parameter == "discharge") & (daily.hydro_year.between(1991, 2025))]
    n = q.groupby("station").size()
    assert len(n) == 9
    share = n / len(pd.date_range("1990-11-01", "2025-10-31"))
    assert (share > 0.8).all(), share.to_string()


def test_lignite() -> None:
    c = pd.read_parquet(P / "lignite.parquet").set_index("year").lausitz_mt
    assert c[1989] == pytest.approx(195.1, abs=0.1)
    assert c[1990] == pytest.approx(168.0, abs=0.1)
