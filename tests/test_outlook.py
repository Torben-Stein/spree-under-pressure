import numpy as np
import pandas as pd
import pytest

from spree.analysis.outlook import backtest, extrapolate
from spree.pipeline import ROOT


def test_line_is_continued_and_flow_stays_positive() -> None:
    y = np.arange(1990, 2020)
    f = extrapolate(y, 1.0 + (y - 1990) * 0.1, 2025, draws=50).set_index("year")
    assert f.loc[2025, "mid"] == pytest.approx(4.5)
    rng = np.random.default_rng(0)
    q = extrapolate(y, np.exp(rng.normal(0, 1, len(y))), 2038, log=True, draws=100)
    assert (q["low"] > 0).all() and (q["low"] <= q["high"]).all()


def test_same_seed_same_result() -> None:
    y = np.arange(1990, 2020)
    v = np.sin(y)
    assert extrapolate(y, v, 2030, draws=50).equals(extrapolate(y, v, 2030, draws=50))


def test_backtest_counts() -> None:
    y = np.arange(1990, 2020)
    inside, total = backtest(pd.Series(y), pd.Series(np.cos(y)), 2010)
    assert total == 9 and 0 <= inside <= total


def test_uba_table_matches_printed_differences() -> None:
    u = pd.read_csv(ROOT / "data/reference/uba_scenarios.csv")
    assert u.page.notna().all()
    b = u[u.station == "Bräsinchen"].set_index(["phase", "condition"])["value"]
    # Table 25, p. 123: phase 6 minus phase 5
    assert b["Phase 6", "mean"] - b["Phase 5", "mean"] == pytest.approx(-4.7, abs=0.06)
    assert b["Phase 6", "dry_10y"] - b["Phase 5", "dry_10y"] == pytest.approx(-2.8, abs=0.06)
