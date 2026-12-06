"""Charts used in the notebooks. Titles state the finding and are passed in."""

import altair as alt
import pandas as pd

from spree.viz.theme import COOL, INK, MUTED, NEUTRAL, WARM


def _head(title: str, subtitle: list[str]) -> alt.TitleParams:
    return alt.TitleParams(title, subtitle=subtitle)


def stripes(df: pd.DataFrame, title: str, subtitle: list[str]) -> alt.Chart:
    """One coloured stripe per year; colour alone carries the value, so hover gives numbers."""
    top = float(df["anomaly"].abs().max())
    return (
        alt.Chart(df, title=_head(title, subtitle))
        .mark_rect()
        .encode(
            x=alt.X(
                "year:O",
                title=None,
                scale=alt.Scale(padding=0),
                axis=alt.Axis(values=list(range(1960, 2031, 10)), labelAngle=0),
            ),
            color=alt.Color(
                "anomaly:Q",
                title="°C vs 1991–2020",
                scale=alt.Scale(domain=[-top, 0, top], range=[COOL, NEUTRAL, WARM]),
                legend=alt.Legend(orient="bottom", gradientLength=200, titleAnchor="start"),
            ),
            tooltip=[
                alt.Tooltip("year:O", title="Year"),
                alt.Tooltip("value:Q", title="Mean (°C)", format=".1f"),
                alt.Tooltip("anomaly:Q", title="vs 1991–2020", format="+.1f"),
            ],
        )
        .properties(height=140)
    )


def anomaly_bars(
    df: pd.DataFrame,
    title: str,
    subtitle: list[str],
    *,
    unit: str,
    fmt: str,
    positive: str,
    negative: str,
    label_years: list[int],
) -> alt.LayerChart:
    """Bars above and below the 1991–2020 normal, with a few years labelled."""
    base = alt.Chart(df, title=_head(title, subtitle)).encode(
        x=alt.X(
            "year:O",
            title=None,
            axis=alt.Axis(values=list(range(1960, 2031, 10)), labelAngle=0, offset=14),
        )
    )
    bars = base.mark_bar(cornerRadiusEnd=2).encode(
        y=alt.Y("anomaly:Q", title=f"Difference from 1991–2020 ({unit})"),
        color=alt.condition("datum.anomaly >= 0", alt.value(positive), alt.value(negative)),
        tooltip=[
            alt.Tooltip("year:O", title="Year"),
            alt.Tooltip("anomaly:Q", title=f"vs 1991–2020 ({unit})", format=fmt),
            alt.Tooltip("value:Q", title=f"Value ({unit})", format=fmt.lstrip("+")),
            alt.Tooltip("stations:Q", title="Stations used"),
        ],
    )
    zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color=MUTED).encode(y="y:Q")
    lab = base.transform_filter(alt.FieldOneOfPredicate("year", label_years))
    text = [
        lab.transform_filter(f"datum.anomaly {op} 0")
        .mark_text(dy=dy, color=INK, fontSize=11)
        .encode(y="anomaly:Q", text="year:O")
        for op, dy in ((">=", -7), ("<", 9))
    ]
    return alt.layer(bars, zero, *text)
