"""DWD daily climate (CC BY 4.0): temperature, precipitation and FAO grass evapotranspiration."""

import gzip
import io
import re
import zipfile

import pandas as pd

from spree.clean.schema import tidy
from spree.fetch.http import Fetcher

CDC = "https://opendata.dwd.de/climate_environment/CDC/"
KL = CDC + "observations_germany/climate/daily/kl/"
SOIL = CDC + "derived_germany/soil/daily/"


def parse_kl(body: bytes) -> pd.DataFrame:
    z = zipfile.ZipFile(io.BytesIO(body))
    name = next(n for n in z.namelist() if n.startswith("produkt"))
    df = pd.read_csv(z.open(name), sep=";", skipinitialspace=True)
    df.columns = df.columns.str.strip()
    df["date"] = pd.to_datetime(df["MESS_DATUM"].astype(str), format="%Y%m%d")
    return df


def parse_soil(body: bytes) -> pd.DataFrame:
    df = pd.read_csv(
        io.StringIO(gzip.decompress(body).decode("latin-1")), sep=";", skipinitialspace=True
    )
    df.columns = df.columns.str.strip()
    df["date"] = pd.to_datetime(df["Datum"].astype(str), format="%Y%m%d")
    return df


def _merge(frames: list[pd.DataFrame], col: str) -> pd.DataFrame:
    """Join historical and recent files; historical (quality-controlled) wins on overlap."""
    df = pd.concat(
        [f[["date", col]].rename(columns={col: "value"}) for f in frames], ignore_index=True
    )
    # Missing is -999; some derived files use -9999. No real value here is below -100.
    return df[df["value"] > -100].drop_duplicates("date", keep="first")


def fetch(f: Fetcher, stations: dict[str, str]) -> pd.DataFrame:
    listing = f.get("dwd/kl_list.html", KL + "historical/").decode()
    out = []
    for sid, name in stations.items():
        label = {"source": "DWD CDC", "station_id": sid, "station": name}
        frames = []
        if m := re.search(rf"tageswerte_KL_{sid}_\d+_\d+_hist\.zip", listing):
            frames.append(parse_kl(f.get(f"dwd/kl_{sid}_hist.zip", KL + "historical/" + m[0])))
        else:
            raise LookupError(f"no historical DWD file for {sid}")
        frames.append(
            parse_kl(f.get(f"dwd/kl_{sid}_akt.zip", f"{KL}recent/tageswerte_KL_{sid}_akt.zip"))
        )
        for col, par, unit in [("TMK", "air_temperature", "°C"), ("RSK", "precipitation", "mm")]:
            out.append(tidy(_merge(frames, col), parameter=par, unit=unit, **label))
        n = int(sid)
        soil = []
        for kind in ("historical", "recent"):
            file = f"derived_germany_soil_daily_{kind}_v2_{n}.txt.gz"
            listing_soil = f.get(f"dwd/soil_{kind}_list.html", f"{SOIL}{kind}/").decode()
            if file in listing_soil:
                soil.append(parse_soil(f.get(f"dwd/soil_{sid}_{kind}.gz", f"{SOIL}{kind}/{file}")))
        if soil:
            out.append(
                tidy(_merge(soil, "VPGFAO"), parameter="evapotranspiration", unit="mm", **label)
            )
    return pd.concat(out, ignore_index=True)
