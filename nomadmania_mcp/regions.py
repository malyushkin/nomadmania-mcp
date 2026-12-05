import re

from shapely.geometry import Point
from shapely.ops import nearest_points
from wanderfill.geo.tiles import deg2tile, haversine_km

from .geo import tiles_for_radius

COUNTRY_SEP = re.compile(r" [–-] ")

# Distances are planar lon/lat to the nearest edge: fine for "how far", wrong across the antimeridian (Fiji, Chukotka).
# z6 keeps a 1500 km search to ~50 tiles; region outlines are coarse there, which is fine for "how far away".
REGION_ZOOM = 6
# The deepest zoom the regions layer serves (z11 tiles come back empty), for the finest outlines.
REGION_AT_ZOOM = 10


def near(reader, catalogue: dict[int, dict], visited: set[int], lat: float, lon: float, radius_km: float,
         z: int = REGION_ZOOM) -> dict:
    tiles = tiles_for_radius(lat, lon, radius_km, z)
    pt = Point(lon, lat)
    dist: dict[int, float] = {}
    empty = 0
    for x, y in tiles:
        # Not reader.shapes(): it memoises, and an empty tile from a failed fetch would stick for the process lifetime.
        shapes = list(reader.polygons("regions", z, x, y))
        if not shapes:
            empty += 1
        for props, geom in shapes:
            rid = int(props.get("id", -1))
            row = catalogue.get(rid)
            if row is None or row.get("hidden"):
                continue
            if geom.covers(pt):
                d = 0.0
            else:
                q = nearest_points(geom, pt)[0]
                d = haversine_km(lat, lon, q.y, q.x)
            dist[rid] = min(d, dist.get(rid, d))
    in_range = {rid: d for rid, d in dist.items() if d <= radius_km}
    unvisited = [
        {
            "id": rid,
            "name": catalogue[rid]["name"].strip(),
            "country": COUNTRY_SEP.split(catalogue[rid]["name"], maxsplit=1)[0].strip(),
            "distance_km": round(d, 1),
        }
        for rid, d in sorted(in_range.items(), key=lambda kv: kv[1])
        if rid not in visited
    ]
    return {
        "unvisited": unvisited,
        "visited_nearby": sum(1 for rid in in_range if rid in visited),
        "tiles_total": len(tiles),
        "tiles_empty": empty,
    }


def _country(name: str) -> str:
    return COUNTRY_SEP.split(name, maxsplit=1)[0].strip()


def at(reader, catalogue: dict[int, dict], visited: set[int], points: list[tuple[float, float]],
       z: int = REGION_AT_ZOOM) -> dict:
    n = 2**z
    tiles: dict[tuple[int, int], list] = {}
    found = []
    for lat, lon in points:
        # Tiles stop at ±85°; x wraps so lon 180 lands on column 0.
        x, y = deg2tile(max(min(lat, 85.0), -85.0), lon, z)
        key = (x % n, min(max(y, 0), n - 1))
        if key not in tiles:
            tiles[key] = list(reader.polygons("regions", z, *key))
        pt = Point(lon, lat)
        rid = next(
            (
                rid
                for props, geom in tiles[key]
                if (rid := int(props.get("id", -1))) in catalogue
                and not catalogue[rid].get("hidden")
                and geom.covers(pt)
            ),
            None,
        )
        name = catalogue[rid]["name"].strip() if rid is not None else None
        found.append(
            {
                "lat": lat,
                "lon": lon,
                "region_id": rid,
                "name": name,
                "country": _country(name) if name else None,
                "visited": (rid in visited) if rid is not None else None,
            }
        )
    return {
        "regions": found,
        "tiles_total": len(tiles),
        "tiles_empty": sum(1 for shapes in tiles.values() if not shapes),
    }
