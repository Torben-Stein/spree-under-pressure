import pandas as pd
import pytest

from spree.analysis.climate import regional, trend, window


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


def test_window_uses_hydrological_years() -> None:
    rows = []
    for st in ("Cottbus", "Görlitz"):
        for m in pd.date_range("1990-11-01", "2021-10-01", freq="MS"):
            hy = m.year + (m.month >= 11)
            rows.append(("DWD CDC", "precipitation", st, m, 10.0 if hy == 2021 else 5.0, True, hy))
    cols = ["source", "parameter", "station", "month", "value", "complete", "hydro_year"]
    w = window(pd.DataFrame(rows, columns=cols), "precipitation", [11, 12, 1]).set_index("year")
    assert w.value[2021] == pytest.approx(30.0)  # Nov 2020 to Jan 2021, summed
    assert w.anomaly[2021] == pytest.approx(15.0)
