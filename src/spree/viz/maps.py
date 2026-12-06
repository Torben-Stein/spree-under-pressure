"""Leaflet map for the site and a static map for print."""

import folium
import geopandas as gpd
import pandas as pd
from matplotlib import pyplot as plt

from spree.viz.theme import COOL, INK, MUTED

STYLE = {  # fill, edge, legend text
    "river": (COOL, COOL, "Spree"),
    "reservoir": ("#1f6fb2", "#0f4c80", "Reservoir"),
    "pit_lake": ("#7fb3dc", "#1f6fb2", "Pit lake (former mine)"),
    "mine": ("#c8873a", "#8a5414", "Opencast mine outline (OpenStreetMap)"),
}
CLIMATE = "#4d4d4d"
ATTRIBUTION = "© OpenStreetMap contributors (ODbL); gauges: LfU Brandenburg; climate: DWD"


def sparkline(values: list[float], width: int = 180, height: int = 46) -> str:
    """Inline SVG line; gaps (NaN) are skipped."""
    pts = [(i, v) for i, v in enumerate(values) if pd.notna(v)]
    top = max(v for _, v in pts)
    xy = " ".join(
        f"{4 + i * (width - 8) / (len(values) - 1):.1f},{height - 4 - v / top * (height - 8):.1f}"
        for i, v in pts
    )
    return (
        f'<svg width="{width}" height="{height}" role="img" aria-label="Summer flow over time">'
        f'<line x1="0" x2="{width}" y1="{height - 4}" y2="{height - 4}" stroke="#ccc"/>'
        f'<polyline points="{xy}" fill="none" stroke="{COOL}" stroke-width="2"/></svg>'
    )


def popup(row: pd.Series, summers: pd.Series) -> str:
    fault = "<br><em>Fault notice on the LfU page when fetched.</em>" if row.fault_notice else ""
    return (
        f"<b>{row.station}</b><br>{row.water}, km {row.river_km:.0f} above the mouth<br>"
        f"Mean flow {row.mq:.1f} m³/s<br>{sparkline(summers.tolist())}<br>"
        f"June–August flow, {summers.index.min()}–{summers.index.max()}; "
        f"highest {summers.max():.0f}, lowest {summers.min():.1f} m³/s{fault}"
    )


def leaflet(
    areas: gpd.GeoDataFrame, gauges: gpd.GeoDataFrame, climate: gpd.GeoDataFrame, summers: dict
) -> folium.Map:
    # OpenStreetMap tiles; zoomed out enough for the whole course.
    m = folium.Map(location=[51.95, 14.1], zoom_start=8, tiles="OpenStreetMap")
    for kind, (fill, edge, label) in STYLE.items():
        sub = areas[areas.kind == kind]
        folium.GeoJson(
            sub,
            name=label,
            style_function=lambda _, f=fill, e=edge: {
                "color": e,
                "weight": 2,
                "fillColor": f,
                "fillOpacity": 0.6,
            },
            tooltip=folium.GeoJsonTooltip(["name"], labels=False),
        ).add_to(m)
    g = folium.FeatureGroup("Discharge gauges")
    for _, r in gauges.iterrows():
        folium.CircleMarker(
            [r.geometry.y, r.geometry.x],
            radius=8,
            color="white",
            weight=2,
            fill_color=INK,
            fill_opacity=1,
            tooltip=r.station,
            popup=folium.Popup(popup(r, summers[r.station]), max_width=240),
        ).add_to(g)
    g.add_to(m)
    c = folium.FeatureGroup("Climate stations (DWD)")
    for _, r in climate.iterrows():
        folium.RegularPolygonMarker(
            [r.geometry.y, r.geometry.x],
            number_of_sides=4,
            radius=8,
            color="white",
            weight=2,
            fill_color=CLIMATE,
            fill_opacity=1,
            tooltip=f"{r.station} (climate station)",
        ).add_to(c)
    c.add_to(m)
    folium.LayerControl(collapsed=True).add_to(m)
    m.fit_bounds([[51.1, 13.2], [52.6, 15.0]])
    return m


def static(areas: gpd.GeoDataFrame, gauges: gpd.GeoDataFrame, climate: gpd.GeoDataFrame, title):
    """Print map in UTM 33N, north up, with scale bar."""
    utm = "EPSG:25833"
    a, g, c = areas.to_crs(utm), gauges.to_crs(utm), climate.to_crs(utm)
    plt.rcParams["font.family"] = "Arial"
    plt.rcParams["svg.hashsalt"] = "spree"  # same input, same file
    fig, ax = plt.subplots(figsize=(8.2, 8.6), dpi=200)
    for kind in ("mine", "pit_lake", "reservoir", "river"):
        fill, edge, label = STYLE[kind]
        sub = a[a.kind == kind]
        if kind == "river":
            sub.plot(ax=ax, color=edge, linewidth=1.4, label=label)
        else:
            sub.plot(ax=ax, facecolor=fill, edgecolor=edge, linewidth=0.8, label=label)
    g.plot(ax=ax, color=INK, edgecolor="white", markersize=48, zorder=5, label="Discharge gauge")
    c.plot(ax=ax, color=CLIMATE, edgecolor="white", marker="s", markersize=42, zorder=5)
    place = {  # offsets in points that keep labels off the river
        "Bräsinchen": (-9, -2, "right"),
        "Cottbus": (9, -10, "left"),
        "Cottbus (DWD)": (-9, 0, "right"),
        "Leibsch UP": (-9, 0, "right"),
        "Lindenberg (DWD)": (-9, 0, "right"),
        "Beeskow UP": (9, -6, "left"),
        "Berlin-Tempelhof (DWD)": (-9, -10, "right"),
        "Hohenbinde": (4, 9, "left"),
        "Spremberg": (9, -2, "left"),
    }
    for _, r in pd.concat([g, c.assign(station=c.station + " (DWD)")]).iterrows():
        ax.annotate(
            r.station,
            (r.geometry.x, r.geometry.y),
            xytext=place.get(r.station, (9, 2, "left"))[:2],
            ha=place.get(r.station, (9, 2, "left"))[2],
            textcoords="offset points",
            fontsize=9,
            color=INK,
            zorder=6,
        )
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    items = [Line2D([], [], color=COOL, lw=1.6, label="Spree")]
    items += [
        Patch(facecolor=STYLE[k][0], edgecolor=STYLE[k][1], label=STYLE[k][2])
        for k in ("mine", "pit_lake", "reservoir")
    ]
    items += [
        Line2D([], [], marker="o", ls="", color=INK, label="Discharge gauge"),
        Line2D([], [], marker="s", ls="", color=CLIMATE, label="Climate station (DWD)"),
    ]
    ax.legend(handles=items, loc="lower left", frameon=False, fontsize=9)
    x0, y0 = ax.get_xlim()[1] - 48000, ax.get_ylim()[0] + 6000
    ax.plot([x0, x0 + 20000], [y0, y0], color=INK, lw=2)
    ax.text(x0 + 10000, y0 + 1500, "20 km", ha="center", fontsize=9, color=INK)
    fig.text(0.02, 0.965, title, fontsize=15, fontweight="bold", color=INK)
    ax.set_axis_off()
    fig.text(0.02, 0.01, ATTRIBUTION, fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.02, 1, 0.95))
    return fig
