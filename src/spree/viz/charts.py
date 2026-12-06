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


def flow_heatmap(df: pd.DataFrame, order: list[str], title: str, sub: list[str]) -> alt.Chart:
    """Stations by years; colour is summer flow relative to the station's own median."""
    return (
        alt.Chart(df, title=_head(title, sub))
        .mark_rect(stroke="white", strokeWidth=1)
        .encode(
            x=alt.X(
                "year:O",
                title=None,
                axis=alt.Axis(values=list(range(1995, 2031, 5)), labelAngle=0),
            ),
            y=alt.Y("station:N", sort=order, title=None),
            color=alt.Color(
                "pct:Q",
                title="Summer flow, % of 1991–2020 median",
                scale=alt.Scale(domain=[40, 100, 160], range=[WARM, NEUTRAL, COOL], clamp=True),
                legend=alt.Legend(
                    orient="bottom", gradientLength=220, titleLimit=300, values=[40, 100, 160]
                ),
            ),
            tooltip=[
                "station",
                alt.Tooltip("year:O", title="Hydrological year"),
                alt.Tooltip("summer:Q", title="Jun–Aug mean (m³/s)", format=".1f"),
                alt.Tooltip("pct:Q", title="% of median", format=".0f"),
                alt.Tooltip("raw_share:Q", title="Unchecked data in year", format=".0%"),
            ],
        )
        .properties(height=alt.Step(26))
    )


def trend_ranges(
    df: pd.DataFrame, order: list[str], title: str, sub: list[str]
) -> alt.VConcatChart:
    """Slope with 95 % range per station, one panel per start year."""
    ext = [int(df["low"].min() // 10 * 10), int(-(-df["high"].max() // 10) * 10)]
    panels = []
    for start, g in df.groupby("start"):
        base = alt.Chart(g, title=alt.TitleParams(f"From {start}", fontSize=13))
        y = alt.Y("station:N", sort=order, title=None)
        x = alt.X(
            "low:Q",
            title="Change per decade (% of mean)",
            scale=alt.Scale(domain=ext, nice=False),
            axis=alt.Axis(values=list(range(ext[0], ext[1] + 1, 10))),
        )
        zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=MUTED).encode(x="x:Q")
        rng = base.mark_rule(strokeWidth=2).encode(
            x=x,
            x2="high:Q",
            y=y,
            color=alt.condition("datum.p < 0.05", alt.value(WARM), alt.value("#9aa5ab")),
        )
        dot = base.mark_circle(size=90, opacity=1).encode(
            x="slope:Q",
            y=y,
            color=alt.condition("datum.p < 0.05", alt.value(WARM), alt.value("#9aa5ab")),
            tooltip=[
                "station",
                alt.Tooltip("slope:Q", title="% per decade", format="+.0f"),
                alt.Tooltip("low:Q", title="95 % low", format="+.0f"),
                alt.Tooltip("high:Q", title="95 % high", format="+.0f"),
                alt.Tooltip("p:Q", format=".3f"),
            ],
        )
        panels.append(alt.layer(zero, rng, dot).properties(width=290, height=190))
    return alt.hconcat(*panels).resolve_scale(x="shared").properties(title=_head(title, sub))


def two_lines(df: pd.DataFrame, names: list[str], title: str, sub: list[str]) -> alt.LayerChart:
    """Two stations with end labels and a shared hover."""
    color = alt.Color("station:N", scale=alt.Scale(domain=names, range=[COOL, WARM]), title=None)
    base = alt.Chart(df, title=_head(title, sub)).encode(
        x=alt.X(
            "year:Q",
            title=None,
            scale=alt.Scale(domain=[1990, 2028], nice=False),
            axis=alt.Axis(format="d"),
        ),
        color=color,
    )
    y = alt.Y("summer:Q", title="Jun–Aug mean flow (m³/s)")
    line = base.mark_line(strokeWidth=2, strokeJoin="round").encode(y=y)
    dots = base.mark_circle(size=60, opacity=1).encode(
        y=y,
        tooltip=[
            "station",
            alt.Tooltip("year:Q", format="d"),
            alt.Tooltip("summer:Q", format=".1f"),
        ],
    )
    end = (
        base.transform_filter(f"datum.year == {int(df['year'].max())}")
        .mark_text(align="left", dx=8, color=INK)
        .encode(y=y, text="station:N", color=alt.value(INK))
    )
    return alt.layer(line, dots, end)


def below_bars(df: pd.DataFrame, names: list[str], title: str, sub: list[str]) -> alt.FacetChart:
    """Days below the low-flow threshold, one row per station."""
    bars = (
        alt.Chart(df)
        .mark_bar(color=WARM, cornerRadiusEnd=2)
        .encode(
            x=alt.X(
                "hydro_year:O",
                title=None,
                axis=alt.Axis(values=list(range(1995, 2031, 5)), labelAngle=0),
            ),
            y=alt.Y("days:Q", title="Days per year"),
            tooltip=["station", alt.Tooltip("hydro_year:O", title="Hydrological year"), "days"],
        )
        .properties(height=130)
    )
    head = alt.Header(labelAnchor="start", labelColor=INK, labelFontSize=13, title=None)
    return bars.facet(row=alt.Row("station:N", sort=names, header=head)).properties(
        title=_head(title, sub)
    )
