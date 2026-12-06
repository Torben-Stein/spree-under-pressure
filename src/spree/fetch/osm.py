"""River, pit-lake and mine outlines from OpenStreetMap (ODbL), by fixed object id.

``python -m spree.fetch.osm`` writes data/reference/map.geojson.
"""

import json
from pathlib import Path

import geopandas as gpd
from shapely.geometry import LineString, MultiLineString, Polygon
from shapely.ops import linemerge, polygonize, unary_union

from spree.fetch.http import Fetcher

ROOT = Path(__file__).resolve().parents[3]
API = "https://overpass-api.de/api/interpreter"
# kind, OSM type, id, label. Outlines change in OSM; the fetched date is in the raw manifest.
OBJECTS = [
    ("river", "relation", 390274, "Spree"),
    ("reservoir", "relation", 2341354, "Talsperre Spremberg"),
    ("pit_lake", "relation", 17175028, "Cottbuser Ostsee"),
    ("pit_lake", "way", 155704994, "Bärwalder See"),
    ("pit_lake", "way", 157308236, "Scheibesee"),
    ("pit_lake", "way", 151251037, "Spreetaler See"),
    ("pit_lake", "way", 177944149, "Partwitzer See"),
    ("pit_lake", "way", 272100628, "Geierswalder See"),
    ("pit_lake", "relation", 17067032, "Sedlitzer See"),
    ("pit_lake", "relation", 1575817, "Gräbendorfer See"),
    ("pit_lake", "relation", 10922380, "Speicherbecken Lohsa II"),
    ("mine", "way", 24948774, "Tagebau Reichwalde"),
    ("mine", "way", 155197798, "Tagebau Welzow-Süd"),
    ("mine", "relation", 3548144, "Tagebau Nochten"),
]


def _line(geometry: list[dict]) -> LineString:
    return LineString([(p["lon"], p["lat"]) for p in geometry])


def build(elements: list[dict]) -> gpd.GeoDataFrame:
    by_id = {(e["type"], e["id"]): e for e in elements}
    rows = []
    for kind, typ, oid, label in OBJECTS:
        e = by_id.get((typ, oid))
        if e is None:
            raise LookupError(f"OSM {typ} {oid} ({label}) not found")
        if kind == "river":
            # Side arms and branches carry a role; the main course has none or main_stream.
            parts = [
                _line(m["geometry"])
                for m in e["members"]
                if m["type"] == "way"
                and "geometry" in m
                and m.get("role", "") in ("", "main_stream")
            ]
            geom = linemerge(MultiLineString(parts))
        elif typ == "way":
            geom = Polygon(_line(e["geometry"]))
        else:
            ring = {"outer": [], "inner": []}
            for m in e["members"]:
                if m["type"] == "way" and "geometry" in m:
                    ring["inner" if m.get("role") == "inner" else "outer"].append(
                        _line(m["geometry"])
                    )
            geom = unary_union(list(polygonize(unary_union(ring["outer"]))))
            if ring["inner"]:
                geom = geom.difference(unary_union(list(polygonize(unary_union(ring["inner"])))))
        if geom.is_empty:
            raise ValueError(f"empty geometry for {label}")
        rows.append({"kind": kind, "name": label, "osm": f"{typ}/{oid}", "geometry": geom})
    g = gpd.GeoDataFrame(rows, crs="EPSG:4326")
    # 30 m is far below what the map can show and keeps the file small.
    g["geometry"] = g.to_crs("EPSG:25833").simplify(30).to_crs("EPSG:4326")
    return g


def fetch(f: Fetcher) -> gpd.GeoDataFrame:
    ids = {t: ",".join(str(o[2]) for o in OBJECTS if o[1] == t) for t in ("way", "relation")}
    query = (
        f"[out:json][timeout:150];(way(id:{ids['way']});relation(id:{ids['relation']}););out geom;"
    )
    import urllib.parse

    body = f.get("osm/map.json", API + "?data=" + urllib.parse.quote(query))
    return build(json.loads(body)["elements"])


if __name__ == "__main__":
    out = ROOT / "data/reference/map.geojson"
    g = fetch(Fetcher(ROOT / "data/raw"))
    out.write_text(g.to_json(indent=None, drop_id=True, ensure_ascii=False))
    print(
        g.to_crs("EPSG:25833")
        .assign(km=lambda d: d.length / 1000, km2=lambda d: d.area / 1e6)[
            ["kind", "name", "km", "km2"]
        ]
        .round(1)
        .to_string(),
        out.stat().st_size,
    )
