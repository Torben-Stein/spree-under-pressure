import gzip
import io
import zipfile

import httpx
import openpyxl
import pandas as pd
import pytest

from spree.clean.aggregate import annotate, gaps, monthly
from spree.clean.schema import hydrological_year, tidy
from spree.fetch import dwd, kohle, pegelportal, wasserportal
from spree.fetch.http import Fetcher

DAY = 86_400_000


def _pt(ms: int, v: str, s: str) -> str:
    return f"dataTaW.push({{x: {ms}, y: {v}, primStatus: '{s}'}});"


def test_pegelportal_takes_second_array_and_midnight_only() -> None:
    a = "var dataTaW = new Array();"
    page = a + _pt(DAY, "99", "Geprüft") + a
    page += _pt(DAY, "5.5", "Geprüft") + _pt(DAY + 3_600_000, "7", "Geprüft")
    page += _pt(2 * DAY, "6", "Ungeprüft") + _pt(3 * DAY, "null", "x")
    df = pegelportal.parse(page)
    assert df["value"].tolist()[:2] == [5.5, 6.0]
    assert df["value"].isna().sum() == 1
    assert df["quality"].tolist()[:2] == ["checked", "raw"]
    assert df["date"][0] == pd.Timestamp("1970-01-02")


def test_pegelportal_rejects_changed_layout() -> None:
    with pytest.raises(ValueError):
        pegelportal.parse("<html></html>")


def test_wasserportal_daily_decimal_comma_and_missing() -> None:
    b = 'Datum;Tagesmittelwert;"°C"\n01.01.1990;3,99\n02.01.1990;-777\n03.01.1990;\n'
    df = wasserportal.parse_daily(b.encode("latin-1"))
    assert df["value"].dropna().tolist() == [3.99]


def test_wasserportal_samples() -> None:
    b = 'S;160;"05.10.2026 12:18:00";Sulfat;,50;DIN;<;187,0000;mg/l;1,0000\nx;;\n'
    df = wasserportal.parse_samples(b.encode("latin-1"))
    assert df.iloc[0][["parameter", "value", "sign"]].tolist() == ["sulfate", 187.0, "<"]


def test_dwd_missing_dropped_and_historical_wins() -> None:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("produkt_x.txt", "MESS_DATUM; TMK\n20200101; -999\n20200102; -12.5\n")
    hist = dwd.parse_kl(buf.getvalue())
    recent = hist.assign(TMK=1.0)
    assert dwd._merge([hist, recent], "TMK")["value"].tolist() == [-12.5, 1.0]
    soil = dwd.parse_soil(gzip.compress(b"Datum;VPGFAO;eor \n20200101; 0.6;eor \n"))
    assert soil["VPGFAO"].tolist() == [0.6]


def test_kohle() -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "ab 1950"
    for r in [(" - 1 000 t -", None), ("Jahr", "Lausitz"), (1990, 168000), (None, None)]:
        ws.append(r)
    buf = io.BytesIO()
    wb.save(buf)
    assert kohle.parse(buf.getvalue()).values.tolist() == [[1990, 168.0]]


def test_hydrological_year() -> None:
    d = pd.Series(pd.to_datetime(["2019-10-31", "2019-11-01"]))
    assert hydrological_year(d).tolist() == [2019, 2020]


def _series(parameter: str, dates) -> pd.DataFrame:
    return tidy(
        pd.DataFrame({"date": dates, "value": 1.0}),
        source="s", station_id="1", station="n", parameter=parameter, unit="u",
    )  # fmt: skip


def test_gaps_and_monthly_completeness() -> None:
    dates = pd.date_range("2020-01-01", "2020-01-31").delete(9)
    q, p = _series("discharge", dates), _series("precipitation", dates)
    assert gaps(q)[["start", "days"]].values.tolist() == [[pd.Timestamp("2020-01-10"), 1]]
    assert monthly(q)["complete"].tolist() == [True]
    assert monthly(p)["complete"].tolist() == [False]


def test_fetcher_keeps_last_good_copy(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("time.sleep", lambda _: None)
    status = {"code": 200}
    tr = httpx.MockTransport(lambda r: httpx.Response(status["code"], content=b"ok"))
    f = Fetcher(tmp_path, refresh=True, client=httpx.Client(transport=tr))
    assert f.get("a/x", "https://example.org") == b"ok"
    status["code"] = 503
    assert f.get("a/x", "https://example.org") == b"ok"
    assert f.stale == ["a/x"] and "sha256" in f.manifest["a/x"]
    with pytest.raises(httpx.HTTPError):
        f.get("b", "https://example.org")


def test_faults_are_flagged_and_left_out_of_monthly() -> None:
    dates = pd.date_range("2020-01-01", "2020-01-31")
    df = _series("water_temperature", dates).assign(value=[float(i) for i in range(31)])
    df.loc[0, "value"] = -5
    out = annotate(df)
    assert out.flag[0] == "implausible" and (out.flag[1:] == "").all()
    assert monthly(out)["days"].tolist() == [30]
