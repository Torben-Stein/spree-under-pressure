import geopandas as gpd
import pytest
from shapely.geometry import Point

from spree.fetch import osm
from spree.fetch.pegelportal import parse_metadata
from spree.pipeline import ROOT


def test_metadata() -> None:
    t = (
        "<p>Pegelname: Cottbus Betreiber: LfU Gewässer: Spree Lage am Gewässer: 231,60 km oberhalb "
        "der Mündung Einzugsgebietsfläche: 2.351,28 km&sup2; Rechtswert, Hochwert (EPSG:25833): "
        "454568, 5734829 Pegel</p>"
    )
    m = parse_metadata(t)
    assert (m["river_km"], m["catchment_km2"], m["x"]) == (231.6, 2351.28, 454568)
    assert m["fault_notice"] is False


def test_missing_osm_object_is_an_error() -> None:
    with pytest.raises(LookupError):
        osm.build([])


def test_map_file() -> None:
    g = gpd.read_file(ROOT / "data/reference/map.geojson")
    assert len(g) == len(osm.OBJECTS) and g.is_valid.all()
    u = g.to_crs("EPSG:25833")
    river = u[u.kind == "river"].iloc[0].geometry
    assert 350_000 < river.length < 420_000
    cottbus = Point(454568, 5734829)
    assert river.distance(cottbus) < 300
