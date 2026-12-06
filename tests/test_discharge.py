import pandas as pd
import pytest

from spree.analysis.discharge import annual, days_below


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
