"""Fetch, clean and store everything: ``make data`` or ``python -m spree.pipeline``."""

import argparse
import logging
import sys
from collections.abc import Callable
from pathlib import Path

import pandas as pd
import yaml

from spree.clean.aggregate import annotate, gaps, monthly, water_balance
from spree.fetch import dwd, kohle, pegelportal, wasserportal
from spree.fetch.http import Fetcher

ROOT = Path(__file__).resolve().parents[2]
log = logging.getLogger("spree")


def run(refresh: bool = False) -> int:
    """Build the Parquet files. Returns 1 if any source failed outright."""
    st = yaml.safe_load((ROOT / "config/stations.yaml").read_text())
    out = ROOT / "data/processed"
    f = Fetcher(ROOT / "data/raw", refresh=refresh)
    failed: list[str] = []

    def attempt(name: str, fn: Callable[[], pd.DataFrame]) -> pd.DataFrame | None:
        try:
            return fn()
        except Exception:
            log.exception("source failed: %s", name)
            failed.append(name)
            return None

    parts = [
        attempt("dwd", lambda: dwd.fetch(f, st["dwd"])),
        attempt("pegelportal", lambda: pegelportal.fetch(f, st["pegelportal_brandenburg"])),
        attempt(
            "wasserportal_daily",
            lambda: wasserportal.fetch_daily(
                f, st["wasserportal_discharge"], st["wasserportal_daily"]
            ),
        ),
    ]
    samples = attempt(
        "wasserportal_samples",
        lambda: wasserportal.fetch_samples(f, st["wasserportal_samples"]),
    )
    coal = attempt("kohle", lambda: kohle.fetch(f))
    tables: dict[str, pd.DataFrame] = {}
    # A failed source must not silently shrink the daily tables: keep the previous files instead.
    if all(p is not None for p in parts):
        daily = pd.concat(parts, ignore_index=True)
        daily = pd.concat([daily, water_balance(daily)], ignore_index=True)
        # DWD archives go back to the 19th century. Today's mean is still incomplete.
        today = pd.Timestamp.today().normalize()
        daily = annotate(
            daily[(daily.date >= "1961") & (daily.date < today)].reset_index(drop=True)
        )
        tables |= {"daily": daily, "monthly": monthly(daily), "gaps": gaps(daily)}
    if samples is not None:
        tables["samples"] = samples
    if coal is not None:
        tables["lignite"] = coal
    for name, df in tables.items():
        df.to_parquet(out / f"{name}.parquet", index=False)
        log.info("%s: %d rows", name, len(df))
    if f.stale:
        log.warning("stale copies used: %s", f.stale)
    if failed:
        log.error("failed sources: %s", failed)
    return int(bool(failed))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true", help="download again, ignoring the cache")
    sys.exit(run(ap.parse_args().refresh))
