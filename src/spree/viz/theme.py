"""The project's Altair look: calm, left-aligned, water blue against warm rust."""

import os

import altair as alt

INK, MUTED, GRID, NEUTRAL = "#1f2a30", "#5f6b72", "#e6eaec", "#efefef"
COOL, WARM = "#1f6fb2", "#c8502d"  # water and wet/cool; warm and dry
FONT = "Arial"  # one name: the PNG/SVG exporter does not resolve fallback lists


@alt.theme.register("spree", enable=True)
def spree_theme() -> alt.theme.ThemeConfig:
    return {
        "background": "#ffffff",
        "width": 640,
        "height": 260,
        "config": {
            "font": FONT,
            "view": {"stroke": None},
            "title": {
                "anchor": "start", "frame": "group", "fontSize": 17, "fontWeight": 600,
                "color": INK, "subtitleColor": MUTED, "subtitleFontSize": 12, "offset": 14,
            },
            "axis": {
                "labelColor": MUTED, "titleColor": MUTED, "labelFontSize": 11,
                "gridColor": GRID, "domain": False, "ticks": False, "titleFontWeight": "normal",
            },
            "axisX": {"grid": False},
        },
    }  # fmt: skip


def _notebook_renderer(spec: dict, **_: object) -> dict:
    """Vega-Lite 5 data plus a PNG, so editors need no internet scripts to show a chart."""
    import base64

    import vl_convert as vlc

    png = vlc.vegalite_to_png(spec, vl_version="5.20", scale=2)
    # A plain dict is a MIME bundle: the viewer picks the richest format it supports.
    return {
        "application/vnd.vegalite.v5+json": spec,
        "image/png": base64.b64encode(png).decode(),
        "text/plain": "<chart>",
    }


if not any(k.startswith("QUARTO_") for k in os.environ):  # Quarto needs the HTML renderer
    alt.renderers.register("spree", _notebook_renderer)
    alt.renderers.enable("spree")


def save_figure(chart: alt.TopLevelMixin, name: str) -> None:
    """Export ``chart`` to figures/ as SVG and PNG for the report."""
    from pathlib import Path

    out = Path(__file__).resolve().parents[3] / "figures"
    chart.save(out / f"{name}.svg")
    chart.save(out / f"{name}.png", scale_factor=2)
