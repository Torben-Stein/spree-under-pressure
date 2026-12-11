"""Leaflet map for the site and a static map for print."""

import folium
import geopandas as gpd
import pandas as pd
from branca.element import Element, MacroElement
from folium.elements import JSCSSMixin
from folium.template import Template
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
# Light, quiet background, so the river and mines stand out. Vector tiles, free and without a key.
BASEMAP = "https://tiles.openfreemap.org/styles/positron"
# Basemap labels kept: capitals, states, countries. Town names would collide with our labels.
KEEP_LABELS = "^label_(city_capital|state|country)"
# Label offsets in points (x right, y up) and alignment; shared by both maps so they read alike.
PLACE = {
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
DEFAULT_PLACE = (9, 2, "left")


class VectorBasemap(JSCSSMixin, MacroElement):
    """A MapLibre style drawn under the Leaflet layers (the plugin puts it in the tile pane).

    Label layers whose id does not match ``keep`` are hidden. MapLibre 6 ships only as an ES
    module; the Leaflet plugin needs the global build of version 5. The style's own sources supply
    the attribution once it has loaded.
    """

    _template = Template(
        """
        {% macro script(this, kwargs) %}
            {% set m = this._parent.get_name() %}
            var base = L.maplibreGL({style: {{ this.style|tojson }} }).addTo({{ m }});
            var gl = base.getMaplibreMap();
            gl.on("style.load", function () {
                var keep = new RegExp({{ this.keep|tojson }});
                gl.getStyle().layers.forEach(function (l) {
                    if (l.type === "symbol" && !keep.test(l.id)) {
                        gl.setLayoutProperty(l.id, "visibility", "none");
                    }
                });
            });
            {{ m }}.attributionControl.addAttribution({{ this.extra|tojson }});
        {% endmacro %}
        """
    )
    default_js = [
        ("maplibre-gl", "https://unpkg.com/maplibre-gl@5.24.1/dist/maplibre-gl.js"),
        (
            "maplibre-gl-leaflet",
            "https://unpkg.com/@maplibre/maplibre-gl-leaflet@0.1.4/leaflet-maplibre-gl.js",
        ),
    ]
    default_css = [("maplibre-gl-css", "https://unpkg.com/maplibre-gl@5.24.1/dist/maplibre-gl.css")]

    def __init__(self, style: str, extra: str, keep: str = ".") -> None:
        super().__init__()
        self._name = "VectorBasemap"
        self.style, self.extra, self.keep = style, extra, keep


def _swatch(kind: str) -> str:
    """Legend symbol in front of a layer name, so the layer list doubles as the legend."""
    if kind == "river":
        css = f"width:16px;height:0;border-top:3px solid {COOL};vertical-align:3px"
    elif kind == "gauge":
        css = f"width:10px;height:10px;border-radius:50%;background:{INK}"
    elif kind == "climate":
        css = f"width:10px;height:10px;background:{CLIMATE}"
    else:
        fill, edge, _ = STYLE[kind]
        css = f"width:14px;height:11px;background:{fill};border:1px solid {edge}"
    return f'<span style="display:inline-block;margin-right:6px;{css}"></span>'


def _label(name: str, text: str) -> folium.DivIcon:
    """Fixed text next to a point, placed like the print map's labels."""
    dx, dy, ha = PLACE.get(name, DEFAULT_PLACE)
    w, h = 190, 16
    ax = -dx if ha == "left" else w - dx
    return folium.DivIcon(
        html=f'<div class="spree-label" style="text-align:{ha}">{text}</div>',
        icon_size=(w, h),
        icon_anchor=(ax, h // 2 + dy),
    )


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
    """Interactive map on a light background, labelled like the print map."""
    # Taller than the default 60 % frame: the river runs north-south.
    fig = folium.Figure(ratio="80%")
    m = folium.Map(location=[51.95, 14.1], zoom_start=8, tiles=None).add_to(fig)
    VectorBasemap(BASEMAP, "Gauges: LfU Brandenburg; climate stations: DWD", KEEP_LABELS).add_to(m)
    halo = ",".join(["0 0 3px #fff"] * 3)  # keeps labels readable over lines
    css = f"font:12px/16px Arial,sans-serif;color:{INK};white-space:nowrap;text-shadow:{halo}"
    legend = ".leaflet-control-layers{font:13px/1.4 Arial,sans-serif}"
    m.get_root().header.add_child(Element(f"<style>.spree-label{{{css}}}{legend}</style>"))
    for kind in ("mine", "pit_lake", "reservoir", "river"):
        fill, edge, label = STYLE[kind]
        folium.GeoJson(
            areas[areas.kind == kind],
            name=_swatch(kind) + label,
            style_function=lambda _, f=fill, e=edge, k=kind: {
                "color": e,
                "weight": 3 if k == "river" else 1.5,
                "fillColor": f,
                "fillOpacity": 0.7,
            },
            tooltip=folium.GeoJsonTooltip(["name"], labels=False),
        ).add_to(m)
    g = folium.FeatureGroup(_swatch("gauge") + "Discharge gauge")
    for _, r in gauges.iterrows():
        folium.CircleMarker(
            [r.geometry.y, r.geometry.x],
            radius=7,
            color="white",
            weight=2,
            fill_color=INK,
            fill_opacity=1,
            tooltip=r.station,
            popup=folium.Popup(popup(r, summers[r.station]), max_width=240),
        ).add_to(g)
        folium.Marker([r.geometry.y, r.geometry.x], icon=_label(r.station, r.station)).add_to(g)
    g.add_to(m)
    c = folium.FeatureGroup(_swatch("climate") + "Climate station (DWD)")
    for _, r in climate.iterrows():
        folium.RegularPolygonMarker(
            [r.geometry.y, r.geometry.x],
            number_of_sides=4,
            rotation=45,  # a square, as in the legend
            radius=7,
            color="white",
            weight=2,
            fill_color=CLIMATE,
            fill_opacity=1,
            tooltip=f"{r.station} (climate station)",
        ).add_to(c)
        name = f"{r.station} (DWD)"
        folium.Marker([r.geometry.y, r.geometry.x], icon=_label(name, name)).add_to(c)
    c.add_to(m)
    # Open, as the legend. In the tall frame the top right (Poland) is clear of the river.
    folium.LayerControl(collapsed=False).add_to(m)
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
    for _, r in pd.concat([g, c.assign(station=c.station + " (DWD)")]).iterrows():
        dx, dy, ha = PLACE.get(r.station, DEFAULT_PLACE)
        ax.annotate(
            r.station,
            (r.geometry.x, r.geometry.y),
            xytext=(dx, dy),
            ha=ha,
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
