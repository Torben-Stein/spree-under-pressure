"""Simple, explainable extrapolation: a straight trend with bootstrapped uncertainty."""

import numpy as np
import pandas as pd
from scipy import stats

BLOCK = 5  # neighbouring years resemble each other, so residuals are drawn in runs of five


def _draw(resid: np.ndarray, n: int, rng: np.random.Generator) -> np.ndarray:
    """Circular moving-block bootstrap."""
    starts = rng.integers(0, len(resid), size=n // BLOCK + 1)
    idx = (starts[:, None] + np.arange(BLOCK)).ravel()[:n] % len(resid)
    return resid[idx]


def extrapolate(
    years, values, until: int, *, log: bool = False, draws: int = 2000, seed: int = 1
) -> pd.DataFrame:
    """Trend to ``until`` with a 90 % range for a *single year* (``low``..``high``).

    Sen's slope is refitted on every bootstrap series, so slope uncertainty is included.
    ``log=True`` keeps river flow positive. The result assumes that the past pattern continues.
    """
    x = np.asarray(years, dtype=float)
    y = np.asarray(values, dtype=float)
    y = np.log(y) if log else y
    fit = stats.theilslopes(y, x)
    resid = y - (fit.intercept + fit.slope * x)
    future = np.arange(x.max() + 1, until + 1)
    rng = np.random.default_rng(seed)
    sims = np.empty((draws, len(future)))
    for i in range(draws):
        yb = fit.intercept + fit.slope * x + _draw(resid, len(x), rng)
        b = stats.theilslopes(yb, x)
        sims[i] = b.intercept + b.slope * future + _draw(resid, len(future), rng)
    mid = fit.intercept + fit.slope * future
    low, high = np.percentile(sims, [5, 95], axis=0)
    out = pd.DataFrame({"year": future.astype(int), "mid": mid, "low": low, "high": high})
    if log:
        out[["mid", "low", "high"]] = np.exp(out[["mid", "low", "high"]])
    return out


def backtest(years, values, cut: int, *, log: bool = False) -> tuple[int, int]:
    """Fit up to ``cut`` and count later years inside the 90 % range: (inside, total)."""
    s = pd.Series(np.asarray(values, dtype=float), index=np.asarray(years, dtype=int))
    past, later = s[s.index <= cut], s[s.index > cut]
    f = extrapolate(past.index, past.values, int(later.index.max()), log=log).set_index("year")
    f = f.loc[later.index]
    inside = (later >= f["low"]) & (later <= f["high"])
    return int(inside.sum()), len(later)
