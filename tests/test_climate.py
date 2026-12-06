import pandas as pd
import pytest

from spree.analysis.climate import regional, trend


def _monthly(missing: bool) -> pd.DataFrame:
    rows = []
    for st, level in [("Cottbus", 9.0), ("Görlitz", 5.0)]:
        for m in pd.date_range("1991-01-01", "2021-12-01", freq="MS"):
            ok = not (missing and st == "Cottbus" and m.year == 2021)
            rows.append(("DWD CDC", "air_temperature", st, m, level, ok))
    cols = ["source", "parameter", "station", "month", "value", "complete"]
    return pd.DataFrame(rows, columns=cols)


def test_missing_station_does_not_shift_region() -> None:
    r = regional(_monthly(True), "air_temperature", min_stations=1).set_index("year")
    assert r.stations[2021] == 1
    assert r.value[2021] == pytest.approx(7.0)
    assert 2021 not in set(regional(_monthly(True), "air_temperature").year)


def test_trend_per_decade() -> None:
    y = pd.Series(range(2000, 2020))
    t = trend(y, y * 0.05)
    assert t.per_decade == pytest.approx(0.5)
    assert t.verdict == "clear"
