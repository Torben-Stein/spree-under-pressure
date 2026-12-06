"""Phase 0: download audited series and measure real coverage (valid days or samples per year).

Writes docs/coverage.csv and docs/figures/coverage.{html,svg,png}. Raw responses are cached in
data/raw/audit/ (gitignored); delete that folder to force a fresh download.
"""

import csv
import datetime as dt
import io
import re
import time
import zipfile
from pathlib import Path

import altair as alt
import httpx
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/audit"
FIG = ROOT / "docs/figures"
END = dt.date.today().strftime("%d.%m.%Y")
client = httpx.Client(
    timeout=180, follow_redirects=True, headers={"User-Agent": "river-data-client/1.0"}
)

PEGEL = {  # Brandenburg Pegelportal gauges with a discharge page, upstream to downstream
    "5828200": "Spreewitz",
    "5820900": "Spremberg",
    "5828000": "Bräsinchen",
    "5821000": "Cottbus",
    "5823800": "Lübben",
    "5824700": "Leibsch UP",
    "5825500": "Beeskow UP",
    "5827000": "Hohenbinde",
}
BERLIN_Q = {
    "5827101": "Fähre Rahnsdorf",
    "5827700": "Sophienwerder",
}
BERLIN_SONDE = {"111": "Rahnsdorf", "161": "Sophienwerder"}
BERLIN_CHEM = {
    "110": "Rahnsdorf",
    "130": "Baumschulenweg",
    "140": "Jannowitzbrücke",
    "160": "Sophienwerder",
}
DWD = {
    "00880": "Cottbus",
    "03015": "Lindenberg",
    "00433": "Berlin-Tempelhof",
    "01684": "Görlitz",
    "01001": "Doberlug-Kirchhain",
    "03083": "Lübben-Blumenfelde",
    "00314": "Kubschütz (Bautzen)",
    "07393": "Hoyerswerda",
}
rows: list[dict] = []
failures: list[str] = []


def get(name: str, url: str, post: bool = False) -> bytes:
    path = RAW / name
    if not path.exists():
        for attempt in range(3):
            try:
                r = client.post(url) if post else client.get(url)
                r.raise_for_status()
                break
            except httpx.HTTPError:
                if attempt == 2:
                    raise
                time.sleep(5 * (attempt + 1))
        path.write_bytes(r.content)
        time.sleep(1.5)
    return path.read_bytes()


def add(source: str, station: str, param: str, dates, values, checked=None) -> None:
    s = pd.DataFrame({"d": pd.to_datetime(dates, errors="coerce"), "v": list(values)})
    s["ok"] = list(checked) if checked is not None else pd.NA
    s = s[pd.to_numeric(s.v, errors="coerce").notna() & s.d.notna()]
    for year, g in s.groupby(s.d.dt.year):
        if year >= 1990:
            rows.append(
                dict(
                    source=source,
                    station=station,
                    parameter=param,
                    year=int(year),
                    n=g.d.dt.date.nunique(),
                    checked_share=None if checked is None else round(float(g.ok.mean()), 3),
                )
            )


def pegel(pkz: str, name: str) -> None:
    t = get(
        f"pegel_{pkz}.html",
        f"https://pegelportal.brandenburg.de/messstelle.php?fgid=6&pkz={pkz}&thema=q_graph",
    ).decode("latin-1")
    # The page declares the same array name once per tab (level, then discharge).
    parts = re.split(r"var dataTaW ?= ?new Array", t)[1:]
    pat = re.compile(r"dataTaW\.push\(\{x: (-?\d+), y: ([^,}]+), primStatus: '([^']*)'")
    for i, part in enumerate(parts):
        # Some pages repeat values at other hours (Spreewitz, Beeskow); daily means sit at 00:00.
        pts = [p for p in pat.findall(part) if int(p[0]) % 86_400_000 == 0]
        if not pts:
            continue
        dates = [dt.datetime.fromtimestamp(int(p[0]) / 1000, dt.UTC).date() for p in pts]
        ok = [p[2].startswith("Gepr") for p in pts]
        param = "level" if i == 0 and len(parts) > 1 else "discharge"
        add("LfU Pegelportal", name, param, dates, [p[1] for p in pts], ok)


def berlin_daily(sid: str, name: str, theme: str, param: str) -> None:
    b = get(
        f"wp_{sid}_{theme}.csv",
        "https://wasserportal.berlin.de/station.php?anzeige=d"
        f"&station={sid}&thema={theme}&sreihe=tw&smode=c&sdatum=01.01.1990",
        post=True,
    )
    r = list(csv.reader(io.StringIO(b.decode("latin-1")), delimiter=";"))
    col = next(i for i, h in enumerate(r[0]) if h == "Tagesmittelwert")
    r = [x for x in r[1:] if len(x) > col]
    v = [x[col].replace(",", ".") for x in r]
    v = [None if (q.startswith("-777") or not q) else q for q in v]
    d = pd.to_datetime([x[0] for x in r], format="%d.%m.%Y", errors="coerce")
    add("Wasserportal Berlin", name, param, d, v)


def berlin_chem(sid: str, name: str) -> None:
    b = get(
        f"wq_{sid}.csv",
        f"https://wasserportal.berlin.de/station.php?anzeige=d&station={sid}&sreihe=wa&smode=c"
        f"&thema=opq&exportthema=pq&sdatum=01.01.1900&senddatum={END}",
        post=True,
    )
    r = [
        x
        for x in csv.reader(io.StringIO(b.decode("latin-1")), delimiter=";")
        if len(x) > 8 and x[2][6:10].isdigit()
    ]
    for key, param in {
        "Sulfat": "sulfate (samples)",
        "Eisen gesamt": "total iron (samples)",
    }.items():
        q = [x for x in r if x[3] == key]
        d = pd.to_datetime([x[2][:10] for x in q], format="%d.%m.%Y")
        add("Wasserportal Berlin", name, param, d, [x[7].replace(",", ".") for x in q])


def dwd(sid: str, name: str) -> None:
    base = "https://opendata.dwd.de/climate_environment/CDC/observations_germany/climate/daily/kl/"
    listing = get("dwd_list.html", base + "historical/").decode()
    m = re.search(rf"tageswerte_KL_{sid}_\d+_\d+_hist\.zip", listing)
    files = [("recent", f"tageswerte_KL_{sid}_akt.zip")]
    if m:
        files.insert(0, ("historical", m.group(0)))
    frames = []
    for folder, f in files:
        z = zipfile.ZipFile(io.BytesIO(get(f, base + f"{folder}/{f}")))
        n = next(x for x in z.namelist() if x.startswith("produkt"))
        frames.append(pd.read_csv(z.open(n), sep=";", skipinitialspace=True))
    df = pd.concat(frames).drop_duplicates("MESS_DATUM")
    df.columns = df.columns.str.strip()
    d = pd.to_datetime(df.MESS_DATUM.astype(str))
    for col, param in {"TMK": "air temperature", "RSK": "precipitation"}.items():
        add("DWD CDC", name, param, d, df[col].where(df[col] > -999))


def attempt(fn, *a) -> None:
    try:
        fn(*a)
    except Exception as e:  # audit must survive one dead source, but report it
        failures.append(f"{fn.__name__}{a}: {type(e).__name__}: {e}")


def chart(df: pd.DataFrame) -> None:
    df = df.copy()
    df["series"] = df.station + " – " + df.parameter
    daily = ~df.parameter.str.contains("samples")
    days = df.year.map(lambda y: 366 if y % 4 == 0 else 365)
    df["completeness"] = (df.n / days).where(daily, df.n / 12).clip(upper=1)
    order = df.drop_duplicates("series").series.tolist()
    panels = []
    for source in ["DWD CDC", "LfU Pegelportal", "Wasserportal Berlin"]:
        sub = df[df.source == source]
        panels.append(
            alt.Chart(sub, title=alt.TitleParams(source, anchor="start"))
            .mark_rect(stroke="white", strokeWidth=0.5)
            .encode(
                x=alt.X(
                    "year:O",
                    title=None,
                    scale=alt.Scale(domain=list(range(1990, 2027))),
                    axis=alt.Axis(labelAngle=0, values=list(range(1990, 2027, 5))),
                ),
                y=alt.Y("series:N", sort=order, title=None, axis=alt.Axis(labelLimit=320)),
                color=alt.Color(
                    "completeness:Q",
                    title="Share of year covered",
                    scale=alt.Scale(scheme="blues", domain=[0, 1]),
                    legend=alt.Legend(format=".0%"),
                ),
                tooltip=["series", "year", "n", alt.Tooltip("completeness:Q", format=".0%")],
            )
            .properties(width=620, height=alt.Step(15))
        )
    c = (
        alt.vconcat(*panels)
        .resolve_scale(color="shared")
        .properties(
            title=alt.TitleParams(
                "What is actually downloadable, station by station",
                subtitle=[
                    "Daily series: share of days with a value. Samples: sampling days per year "
                    "relative to 12.",
                    "2026 is incomplete. Sources: DWD (CC BY 4.0), LfU Brandenburg "
                    "(dl-de/zero-2.0), Wasserportal Berlin.",
                ],
                anchor="start",
            )
        )
    )
    FIG.mkdir(parents=True, exist_ok=True)
    c.save(FIG / "coverage.html")
    c.save(FIG / "coverage.svg")
    c.save(FIG / "coverage.png", scale_factor=2)


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for k, v in DWD.items():
        attempt(dwd, k, v)
    for k, v in PEGEL.items():
        attempt(pegel, k, v)
    for k, v in BERLIN_Q.items():
        attempt(berlin_daily, k, v, "odf", "discharge")
    for k, v in BERLIN_SONDE.items():
        for th, p in {
            "owt": "water temperature",
            "olf": "conductivity",
            "oog": "oxygen",
            "oph": "pH",
        }.items():
            attempt(berlin_daily, k, v, th, p)
    for k, v in BERLIN_CHEM.items():
        attempt(berlin_chem, k, v)
    df = pd.DataFrame(rows)
    df.to_csv(ROOT / "docs/coverage.csv", index=False)
    chart(df)
    summary = df.groupby(["source", "station", "parameter"], sort=False).agg(
        first=("year", "min"),
        last=("year", "max"),
        n=("n", "sum"),
        checked=("checked_share", "mean"),
    )
    print(summary.to_string())
    print("FAILURES:", *failures, sep="\n  ") if failures else print("no failures")


if __name__ == "__main__":
    main()
