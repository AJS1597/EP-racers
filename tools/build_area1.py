#!/usr/bin/env python3
"""Build game data for EP Racers Area 1 from the OSM pulls.

Reads:
  planning/area1_boundary.json  (polygon, routes, landmarks)
  data/osm_base.json            (roads, water, green, POIs)
  data/osm_buildings.json       (building footprints)

Writes to game-data/:
  meta.json       origin, projection, boundary, landmarks, spawn
  roads.json      [{n, c, l, o, w, p:[[x,z],...]}]
  buildings.json  [{t, h, p:[[x,z],...]}]
  water.json      [{n, p:[[x,z],...]}]
  green.json      [{k, p:[[x,z],...]}]
  traffic.json    [{c, p:[[x,z],...]}]

Projection: local metres, x = east, z = south (north is -z).
  x = (lon - lon0) * 111320 * cos(lat0)
  z = -(lat - lat0) * 111320
"""
import json
import math
import os

from shapely.geometry import LineString, MultiLineString, Point, Polygon, box
from shapely.ops import linemerge, unary_union
from shapely.prepared import prep

LAT0, LON0 = 41.803, -71.355
MLAT = 111320.0
MLON = 111320.0 * math.cos(math.radians(LAT0))
OUT = "game-data"

ROAD_SKIP = {
    "footway", "path", "steps", "cycleway", "pedestrian", "bridleway", "track",
    "construction", "proposed", "bus_guideway", "raceway", "corridor", "elevator",
    "platform", "services", "rest_area", "escape",
}
ROAD_CLASS = {
    "motorway": 0, "trunk": 0, "motorway_link": 0, "trunk_link": 0,
    "primary": 1, "primary_link": 1,
    "secondary": 2, "secondary_link": 2,
    "tertiary": 3, "tertiary_link": 3,
    "residential": 4, "unclassified": 4, "living_street": 4,
    "service": 5,
}
CLASS_WIDTH = {0: 16.0, 1: 14.0, 2: 12.0, 3: 10.0, 4: 8.5, 5: 6.0}
CLASS_DEFAULT_LANES = {0: 4, 1: 4, 2: 2, 3: 2, 4: 2, 5: 1}
TRAFFIC_CLASSES = {0, 1, 2, 3, 4}


def proj(lat, lon):
    return (round((lon - LON0) * MLON, 1), round(-(lat - LAT0) * MLAT, 1))


def proj_ring(coords):
    return [proj(lat, lon) for lon, lat in coords]


def load_polygon():
    d = json.load(open("planning/area1_boundary.json"))
    ring = [(lon, lat) for lat, lon in d["polygon"]]
    if ring[0] != ring[-1]:
        ring.append(ring[0])
    return Polygon(ring), d


def way_line(g):
    return LineString([(p["lon"], p["lat"]) for p in g])


def clean_ring(geom, poly):
    """Clip polygon to boundary, keep the biggest outer ring."""
    if geom.is_empty:
        return None
    if not geom.is_valid:
        geom = geom.buffer(0)
    if geom.geom_type == "Polygon":
        polys = [geom]
    elif geom.geom_type == "MultiPolygon":
        polys = list(geom.geoms)
    else:
        return None
    polys = [p for p in polys if p.area > 1.5e-9]
    if not polys:
        return None
    polys.sort(key=lambda p: p.area, reverse=True)
    return polys[0].exterior


def build_roads(elements, poly, ppoly):
    roads = []
    for e in elements:
        t = e.get("tags", {})
        hw = t.get("highway")
        if not hw or hw in ROAD_SKIP or e["type"] != "way":
            continue
        g = e.get("geometry") or []
        if len(g) < 2:
            continue
        if t.get("access") in ("private", "no"):
            continue
        if t.get("area") == "yes":
            continue
        line = way_line(g)
        b = line.bounds
        if not ppoly.intersects(box(b[0] - 0.001, b[1] - 0.001, b[2] + 0.001, b[3] + 0.001)):
            continue
        clipped = line.intersection(poly)
        if clipped.is_empty:
            continue
        segs = []
        if clipped.geom_type == "LineString":
            segs = [clipped]
        elif clipped.geom_type == "MultiLineString":
            segs = list(clipped.geoms)
        elif clipped.geom_type == "GeometryCollection":
            segs = [x for x in clipped.geoms if x.geom_type == "LineString"]
        cls = ROAD_CLASS[hw]
        lanes = t.get("lanes")
        try:
            lanes = int(str(lanes).split(";")[0])
        except Exception:
            lanes = None
        if t.get("oneway") in ("yes", "true", "1", "-1"):
            oneway = 1
        else:
            oneway = 0
        bridge = 1 if t.get("bridge") not in (None, "no") else 0
        for s in segs:
            if s.length < 4e-6:
                continue
            pts = list(s.coords)
            # orient bridges/oneway by original way direction where possible
            if t.get("oneway") == "-1":
                pts.reverse()
            p = [proj(lat, lon) for lon, lat in pts]
            # drop consecutive duplicates
            q = []
            for pt in p:
                if not q or (abs(pt[0] - q[-1][0]) + abs(pt[1] - q[-1][1])) > 0.5:
                    q.append(pt)
            if len(q) < 2:
                continue
            if lanes:
                w = max(CLASS_WIDTH[cls] * 0.75, min(20.0, lanes * 3.4 + 1.6))
            else:
                w = CLASS_WIDTH[cls]
            if bridge:
                w = max(w, 9.0)
            roads.append({
                "n": t.get("name", ""),
                "c": cls,
                "k": hw,
                "l": lanes if lanes else CLASS_DEFAULT_LANES[cls],
                "o": oneway,
                "b": bridge,
                "w": round(w, 1),
                "p": q,
                "src": e["id"],
            })
    return roads


def build_buildings(elements, poly, ppoly):
    out = []
    for e in elements:
        g = e.get("geometry") or []
        if len(g) < 4:
            continue
        t = e.get("tags", {})
        coords = [(p["lon"], p["lat"]) for p in g]
        if coords[0] != coords[-1]:
            coords.append(coords[0])
        lons = [c[0] for c in coords]
        lats = [c[1] for c in coords]
        if not ppoly.intersects(box(min(lons), min(lats), max(lons), max(lats))):
            continue
        try:
            pg = Polygon(coords)
            if not pg.is_valid:
                pg = pg.buffer(0)
            if pg.is_empty or pg.geom_type != "Polygon":
                continue
            inter = pg.intersection(poly)
        except Exception:
            continue
        if inter.is_empty:
            continue
        ring = clean_ring(inter, poly)
        if ring is None:
            continue
        # height
        h = None
        b = (t.get("building") or "").lower()
        if t.get("height"):
            try:
                h = float(str(t["height"]).replace("m", "").strip())
            except Exception:
                h = None
        if h is None and t.get("building:levels"):
            try:
                h = float(t["building:levels"]) * 3.3 + 0.5
            except Exception:
                h = None
        if h is None:
            if b in ("house", "detached", "semidetached_house", "residential", "yes", "garage", "garages", "shed", "hut", "bungalow", "terrace"):
                h = 6.5 if b not in ("garage", "garages", "shed", "hut") else 3.5
            elif b in ("apartments", "dormitory", "hotel", "hospital"):
                h = 14.0
            elif b in ("school", "church", "university", "college", "government", "public"):
                h = 11.0
            elif b in ("industrial", "warehouse", "manufacture"):
                h = 9.0
            elif b in ("commercial", "retail", "office", "supermarket", "kiosk"):
                h = 7.5
            else:
                h = 6.5
        h = max(3.2, min(45.0, h))
        out.append({
            "b": b or "yes",
            "nm": t.get("name", ""),
            "h": round(h, 1),
            "p": proj_ring(ring.coords)[:-1],
        })
    return out


def polygon_from_relation(e):
    outers, inners = [], []
    for m in e.get("members", []):
        g = [(p["lon"], p["lat"]) for p in (m.get("geometry") or []) if p]
        if len(g) < 3:
            continue
        (outers if m.get("role") == "outer" else inners).append(g)
    outer = None
    if outers:
        try:
            merged = linemerge([LineString(g) for g in outers]) if len(outers) > 1 else LineString(outers[0])
            polys = list(unary_union([LineString(g) for g in outers]).buffer(0).geoms) if False else None
        except Exception:
            polys = None
        try:
            from shapely.ops import polygonize
            polys = list(polygonize(unary_union([LineString(g) for g in outers])))
            if polys:
                polys.sort(key=lambda p: p.area, reverse=True)
                outer = polys[0]
        except Exception:
            outer = None
    return outer


def build_water(elements, poly, ppoly, bounds):
    out = []
    bx = box(*bounds)

    def add_geom(geom, name=""):
        try:
            clipped = geom.intersection(poly)
        except Exception:
            return
        if clipped.is_empty:
            return
        geoms = [clipped] if clipped.geom_type == "Polygon" else (
            list(clipped.geoms) if clipped.geom_type == "MultiPolygon" else [])
        for g in geoms:
            if g.area < 1.2e-8:
                continue
            out.append({"n": name, "p": proj_ring(g.exterior.coords)[:-1]})

    for e in elements:
        t = e.get("tags", {})
        if e["type"] == "way":
            if t.get("natural") == "water" or t.get("waterway") == "riverbank":
                g = e.get("geometry") or []
                if len(g) < 4:
                    continue
                coords = [(p["lon"], p["lat"]) for p in g]
                if coords[0] != coords[-1]:
                    coords.append(coords[0])
                try:
                    pg = Polygon(coords)
                    if not pg.is_valid:
                        pg = pg.buffer(0)
                    if pg.geom_type == "Polygon":
                        add_geom(pg, t.get("name", ""))
                except Exception:
                    pass
        elif e["type"] == "relation" and t.get("natural") == "water":
            pg = polygon_from_relation(e)
            if pg is not None:
                add_geom(pg, t.get("name", ""))
    return out


def build_green(elements, poly, ppoly):
    out = []
    for e in elements:
        t = e.get("tags", {})
        if e["type"] != "way":
            continue
        g = e.get("geometry") or []
        if len(g) < 4:
            continue
        kind = None
        if t.get("leisure") in ("park", "garden", "nature_reserve", "pitch", "playground", "golf_course", "recreation_ground"):
            kind = "park"
        elif t.get("landuse") in ("grass", "forest", "recreation_ground", "cemetery", "meadow", "village_green"):
            kind = "grass"
        elif t.get("natural") in ("wood", "scrub", "wetland", "grassland"):
            kind = "wood"
        if not kind:
            continue
        coords = [(p["lon"], p["lat"]) for p in g]
        if coords[0] != coords[-1]:
            coords.append(coords[0])
        try:
            pg = Polygon(coords)
            if not pg.is_valid:
                pg = pg.buffer(0)
            if pg.is_empty or pg.geom_type != "Polygon":
                continue
            inter = pg.intersection(poly)
        except Exception:
            continue
        if inter.is_empty:
            continue
        rings = [inter] if inter.geom_type == "Polygon" else (
            list(inter.geoms) if inter.geom_type == "MultiPolygon" else [])
        for r in rings:
            if r.area < 2e-8:
                continue
            out.append({"k": kind, "p": proj_ring(r.exterior.coords)[:-1]})
    return out


def build_pois(elements, poly):
    out = []
    seen = set()
    for e in elements:
        t = e.get("tags", {})
        n = t.get("name")
        if not n:
            continue
        k = t.get("amenity") or t.get("shop") or t.get("tourism")
        if not k:
            continue
        if e["type"] == "node":
            lat, lon = e.get("lat"), e.get("lon")
        else:
            g = e.get("geometry") or []
            if not g:
                continue
            lat = sum(p["lat"] for p in g) / len(g)
            lon = sum(p["lon"] for p in g) / len(g)
        if lat is None or lon is None:
            continue
        if not poly.contains(Point(lon, lat)):
            continue
        key = (n, k)
        if key in seen:
            continue
        seen.add(key)
        x, z = proj(lat, lon)
        out.append({"n": n, "k": k, "x": x, "z": z})
    return out


def build_traffic(roads):
    """Random directed walks on the clipped road graph (metres). Returns path list."""
    import heapq
    import random

    rng = random.Random(42)
    # node = rounded start/end coord
    def nkey(p):
        return (round(p[0], 1), round(p[1], 1))

    # use lon/lat? roads are already clipped; endpoints may differ slightly.
    adj = {}
    edges = []
    for r in roads:
        if r["c"] not in TRAFFIC_CLASSES or r["k"] in ("service",):
            continue
        p = r["p"]
        if len(p) < 2:
            continue
        a, b = nkey(p[0]), nkey(p[-1])
        length = sum(math.hypot(p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]) for i in range(len(p) - 1))
        if length < 25:
            continue
        edges.append((a, b, r, length))
        adj.setdefault(a, []).append((b, r, length, p))
        if not r["o"]:
            adj.setdefault(b, []).append((a, r, length, list(reversed(p))))
    paths = []
    # walk from each edge once (both ways for two-way)
    starts = []
    for a, b, r, length in edges:
        starts.append((a, r, length, r["p"]))
        if not r["o"]:
            starts.append((b, r, length, list(reversed(r["p"]))))
    rng.shuffle(starts)
    used_src = {}
    for node, r, length, pts in starts:
        if len(paths) >= 420:
            break
        if used_src.get(r["src"], 0) >= (1 if r["c"] <= 2 else 2):
            continue
        path = list(pts)
        total = length
        cur = node
        last_src = r["src"]
        last_name = r["n"]
        for _ in range(60):
            if total > 1400:
                break
            cand = [(v, rr, ll, pp) for (v, rr, ll, pp) in adj.get(cur, []) if rr["src"] != last_src]
            if not cand:
                break
            # prefer same road name (straight through) else random
            same = [c for c in cand if c[1]["n"] == last_name]
            pool = same if same and rng.random() < 0.8 else cand
            rng.shuffle(pool)
            v, rr, ll, pp = pool[0]
            if any(rr["src"] == s for s in used_src) and rr["c"] > 2 and rng.random() < 0.6:
                continue
            path.extend(pp[1:])
            total += ll
            cur = v
            last_src = rr["src"]
            last_name = rr["n"]
            if total > 220:
                break
        if total < 140:
            continue
        paths.append({
            "c": r["c"],
            "n": r["n"],
            "one": r["o"],
            "p": path,
        })
        used_src[r["src"]] = used_src.get(r["src"], 0) + 1
    return paths


def main():
    os.makedirs(OUT, exist_ok=True)
    poly, plan = load_polygon()
    ppoly = prep(poly)
    base = json.load(open("data/osm_base.json"))["elements"]
    bl = json.load(open("data/osm_buildings.json"))["elements"]

    roads = build_roads(base, poly, ppoly)
    print("roads:", len(roads), "total km:", round(sum(
        sum(math.hypot(r["p"][i + 1][0] - r["p"][i][0], r["p"][i + 1][1] - r["p"][i][1]) for i in range(len(r["p"]) - 1))
        for r in roads) / 1000, 1))
    buildings = build_buildings(bl, poly, ppoly)
    print("buildings:", len(buildings))
    water = build_water(base, poly, ppoly, (poly.bounds[0] - 0.01, poly.bounds[1] - 0.01, poly.bounds[2] + 0.01, poly.bounds[3] + 0.01))
    # west river strip inside the polygon: from the west boundary to the EP shoreline
    # (shoreline approximated from the westernmost roads/buildings)
    ring_ll = [(lon, lat) for lat, lon in plan["polygon"]]
    west = LineString(ring_ll[223:312] + ring_ll[0:39])
    west_proj = [(proj(lat, lon)) for lon, lat in (west.coords)]
    shore_pts = []
    for r in roads:
        if r["k"] == "service" or r["b"]:
            continue
        for x, z in r["p"]:
            shore_pts.append((x, z))
    for bd in buildings:
        for x, z in bd["p"]:
            shore_pts.append((x, z))
    z_step = 40
    zb = min(p[1] for p in shore_pts)
    zt = 3300
    # west boundary x per z
    import bisect
    wline = [p for p in west_proj if p[1] <= zt]
    # build west x(z) from chain segments
    segs = [(wline[i], wline[i + 1]) for i in range(len(wline) - 1)]
    def wx_at(z):
        best = None
        for a, b in segs:
            if (a[1] - z) * (b[1] - z) <= 0 and abs(a[1] - b[1]) > 1e-6:
                t = (z - a[1]) / (b[1] - a[1])
                x = a[0] + (b[0] - a[0]) * t
                if best is None or x < best:
                    best = x
        return best
    # sort shore pts by z for band lookup
    shore_sorted = sorted(shore_pts, key=lambda p: p[1])
    sz = [p[1] for p in shore_sorted]
    band = 45
    west_arc, east_arc = [], []
    z = zb + band
    while z <= zt:
        lo = bisect.bisect_left(sz, z - band)
        hi = bisect.bisect_right(sz, z + band)
        if hi > lo:
            xs = min(p[0] for p in shore_sorted[lo:hi]) - 22
            xb = wx_at(z)
            if xb is not None and xs > xb + 12:
                west_arc.append((xb, z))
                east_arc.append((xs, z))
        z += z_step
    if len(west_arc) > 2:
        river_ll = west_arc + list(reversed(east_arc))
        river = Polygon([(x / MLON + LON0, LAT0 - z / MLAT) for x, z in river_ll]).buffer(0)
        river = poly.intersection(river)
        for g in ([river] if river.geom_type == "Polygon" else list(river.geoms)):
            if g.area > 6e-7:
                water.append({"n": "Seekonk River", "p": proj_ring(g.exterior.coords)[:-1]})
    print("water polys:", len(water))
    green = build_green(base, poly, ppoly)
    print("green polys:", len(green))
    traffic = build_traffic(roads)
    print("traffic paths:", len(traffic))
    pois = build_pois(base, poly)
    print("pois:", len(pois))

    boundary = [[proj(lat, lon) for lat, lon in plan["polygon"]]]
    landmarks = []
    for lm in plan["landmarks"]:
        x, z = proj(lm["lat"], lm["lon"])
        landmarks.append({"n": lm["name"], "note": lm["note"], "id": lm["id"], "x": x, "z": z})

    # spawn: on Willett Ave just north of Town Pizza, heading along Path B route
    route_b = plan["routes"]["town_pizza_to_ep_lanes"]
    i0 = min(8, len(route_b) - 8)
    p0 = route_b[i0]
    p2 = route_b[i0 + 6]
    sx, sz = proj(p0["lat"], p0["lon"])
    ex, ez = proj(p2["lat"], p2["lon"])
    dx, dz = ex - sx, ez - sz
    n = math.hypot(dx, dz) or 1
    spawn = {"x": sx, "z": sz, "dx": round(dx / n, 4), "dz": round(dz / n, 4)}

    meta = {
        "name": "EP Racers",
        "area": "East Providence · Riverside · Rumford · Barrington",
        "map": "OpenStreetMap contributors, ODbL",
        "origin": {"lat": LAT0, "lon": LON0, "mlat": MLAT, "mlon": round(MLON, 2)},
        "boundary": boundary[0],
        "landmarks": landmarks,
        "spawn": spawn,
        "bounds": {
            "minx": min(p[0] for p in boundary[0]),
            "maxx": max(p[0] for p in boundary[0]),
            "minz": min(p[1] for p in boundary[0]),
            "maxz": max(p[1] for p in boundary[0]),
        },
    }
    for name, data in (
        ("meta.json", meta),
        ("roads.json", roads),
        ("buildings.json", buildings),
        ("water.json", water),
        ("green.json", green),
        ("traffic.json", traffic),
        ("pois.json", pois),
    ):
        with open(os.path.join(OUT, name), "w") as f:
            json.dump(data, f, separators=(",", ":"))
        print(" ", name, round(os.path.getsize(os.path.join(OUT, name)) / 1024, 1), "KB")


if __name__ == "__main__":
    main()
