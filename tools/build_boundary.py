#!/usr/bin/env python3
"""Build the Area 1 boundary polygon, hero routes and landmark list.

Outputs:
  planning/area1_boundary.json  (polygon, barrington slice, routes, landmarks)
"""
import heapq
import json
import math

from shapely.geometry import LineString, MultiLineString, Point, Polygon, box
from shapely.ops import polygonize, unary_union

LAT_MIN, LAT_MAX = 41.7485, 41.8585
LON_MIN, LON_MAX = -71.4100, -71.3000

# Landmarks (lat, lon) sourced from OSM / Google Maps in Dec 2026.
LANDMARKS = [
    dict(id="town_pizza", n=1, name="Town Pizza", note="949 Willett Ave, Riverside", lat=41.75989, lon=-71.34748),
    dict(id="shaws_riverside", n=2, name="Shaw's (Riverside)", note="1050 Willett Ave", lat=41.76028, lon=-71.34374),
    dict(id="millers", n=3, name="Miller's", note="2345 Pawtucket Ave", lat=41.80584, lon=-71.36065),
    dict(id="chelos_ep", n=5, name="Chelo's (East Providence)", note="911 Warren Ave", lat=41.80773, lon=-71.34707),
    dict(id="ep_lanes", n=6, name="East Providence Lanes", note="Taylor Dr, Rumford", lat=41.85559, lon=-71.35205),
    dict(id="chelos_rumford", n=7, name="Chelo's (Rumford)", note="45 Newport Ave", lat=41.85809, lon=-71.35459),
    dict(id="dunkin_trail", n=8, name="Dunkin' (Wampanoag Trail)", note="at Mink Rd", lat=41.78950, lon=-71.33272),
    dict(id="wtrail_north", n=9, name="Wampanoag Trail north end", note="meets Pawtucket Ave", lat=41.79810, lon=-71.36335),
    dict(id="county_trail", n=10, name="Trail exit at County Rd", note="Barrington line", lat=41.75590, lon=-71.32650),
    dict(id="federal_massasoit", n=11, name="Federal Rd x Massasoit Ave", note="Barrington", lat=41.74907, lon=-71.31897),
    dict(id="washington_bridge", n=12, name="Washington Bridge (I-195)", note="EP half only - cut at mid-river", lat=41.81890, lon=-71.38580),
    dict(id="henderson_bridge", n=13, name="Henderson Bridge", note="EP half only - cut at mid-river", lat=41.82930, lon=-71.37700),
    dict(id="massasoit_nb", n=14, name="Massasoit Ave x N Broadway", note="East Providence", lat=41.82980, lon=-71.36280),
    dict(id="pawtucket_willett", n=15, name="Pawtucket Ave x Willett Ave", note="Riverside", lat=41.77690, lon=-71.36190),
    dict(id="pawtucket_newport", n=16, name="Pawtucket Ave x Newport Ave", note="Rumford", lat=41.84790, lon=-71.35450),
]


def load_base():
    d = json.load(open("data/osm_base.json"))
    return d["elements"]


def ep_polygon():
    d = json.load(open("data/ep_boundary_raw.json"))
    ep = [e for e in d["elements"] if e.get("id") == 191211][0]
    lines = []
    for m in ep["members"]:
        g = [(p["lon"], p["lat"]) for p in (m.get("geometry") or []) if p]
        if len(g) > 1:
            lines.append(LineString(g))
    polys = list(polygonize(unary_union(lines)))
    # keep the biggest polygon (East Providence mainland)
    polys.sort(key=lambda p: p.area, reverse=True)
    return polys[0]


def chain_ways(name, elements):
    """Chain all ways with this name into one ordered list of (lat, lon)."""
    segs = []
    for e in elements:
        t = e.get("tags", {})
        if e["type"] == "way" and t.get("highway") and t.get("name") == name:
            g = [(round(p["lat"], 6), round(p["lon"], 6)) for p in e.get("geometry", [])]
            if len(g) > 1:
                segs.append(g)
    # greedy chain from the northernmost endpoint
    segs = [list(s) for s in segs]
    ends = []
    for i, s in enumerate(segs):
        ends.append((i, s[0]))
        ends.append((i, s[-1]))
    start_i = min(ends, key=lambda t: (-t[1][0], t[1][1]))[0]
    cur = segs.pop(start_i)
    if cur[0][1] > cur[-1][1] and abs(cur[0][1] - cur[-1][1]) > 0.001:
        pass
    lines = [cur]
    while segs:
        head, tail = lines[0][0], lines[-1][-1]
        best = None
        for i, s in enumerate(segs):
            for rev in (False, True):
                a, b = (s[-1], s[0]) if rev else (s[0], s[-1])
                d1 = math.hypot(head[0] - a[0], head[1] - a[1])
                d2 = math.hypot(tail[0] - a[0], tail[1] - a[1])
                for d, where in ((d1, "head"), (d2, "tail")):
                    if best is None or d < best[0]:
                        best = (d, i, rev, where, b)
        if best is None or best[0] > 0.0002:
            break
        d, i, rev, where, b = best
        s = segs.pop(i)
        seq = list(reversed(s)) if rev else list(s)
        if where == "head":
            lines.insert(0, seq)
        else:
            lines.append(seq)
    # orient north -> south
    first, last = lines[0][0], lines[-1][-1]
    pts = [p for ln in lines for p in ln]
    # remove consecutive duplicates
    out = []
    for p in pts:
        if not out or out[-1] != p:
            out.append(p)
    if out[0][0] < out[-1][0]:
        out.reverse()
    return out


def build_route_graph(elements):
    """Road graph from OSM ways: node key = rounded lat/lon."""
    adj = {}
    nodes = {}

    def nid(p):
        return (round(p[0], 6), round(p[1], 6))

    SPEED = {
        "motorway": 1.0, "trunk": 1.0, "primary": 1.0, "secondary": 1.05,
        "tertiary": 1.15, "residential": 1.35, "unclassified": 1.35,
        "service": 1.9, "living_street": 2.0, "trunk_link": 1.1,
        "primary_link": 1.1, "secondary_link": 1.2, "motorway_link": 1.2,
        "tertiary_link": 1.25,
    }
    SKIP = {"footway", "path", "steps", "cycleway", "pedestrian", "bridleway", "track", "construction", "proposed"}
    for e in elements:
        t = e.get("tags", {})
        hw = t.get("highway")
        g = e.get("geometry") or []
        if not hw or hw in SKIP or len(g) < 2:
            continue
        if t.get("access") in ("private", "no"):
            continue
        w = SPEED.get(hw, 1.6)
        for i in range(len(g) - 1):
            a, b = nid((g[i]["lat"], g[i]["lon"])), nid((g[i + 1]["lat"], g[i + 1]["lon"]))
            if a == b:
                continue
            dist = math.hypot((a[0] - b[0]) * 111320, (a[1] - b[1]) * 84000) * w
            adj.setdefault(a, []).append((b, dist, hw, t.get("name", "")))
            adj.setdefault(b, []).append((a, dist, hw, t.get("name", "")))
            nodes[a] = a
            nodes[b] = b
    return adj, nodes


def nearest_node(nodes, lat, lon):
    best = None
    for n in nodes:
        d = math.hypot((n[0] - lat) * 111320, (n[1] - lon) * 84000)
        if best is None or d < best[0]:
            best = (d, n)
    return best[1]


def route(adj, nodes, lat1, lon1, lat2, lon2, avoid_names=()):
    s = nearest_node(nodes, lat1, lon1)
    t = nearest_node(nodes, lat2, lon2)
    dist = {s: 0.0}
    prev = {}
    pq = [(0.0, s)]
    while pq:
        d, u = heapq.heappop(pq)
        if u == t:
            break
        if d > dist.get(u, 1e18):
            continue
        for v, w, hw, name in adj.get(u, []):
            nd = d + w
            if nd < dist.get(v, 1e18):
                dist[v] = nd
                prev[v] = (u, name)
                heapq.heappush(pq, (nd, v))
    if t not in prev and t != s:
        return []
    path = [t]
    while path[-1] != s:
        path.append(prev[path[-1]][0])
    path.reverse()
    return [{"lat": p[0], "lon": p[1]} for p in path]


def main():
    elements = load_base()
    ep = ep_polygon()
    print("EP polygon area km2: %.2f" % (ep.area * 111.0 * 84.0))

    # 1. clip EP to the north/south box
    frame = box(LON_MIN, LAT_MIN, LON_MAX, LAT_MAX)
    base = ep.intersection(frame)
    if base.geom_type == "MultiPolygon":
        base = max(base.geoms, key=lambda g: g.area)

    # 2. cut everything east of the Wampanoag Trail, south of the trail's north end
    trail = chain_ways("Wampanoag Trail", elements)
    print("trail points:", len(trail), "north", trail[0], "south", trail[-1])
    trail_ll = [(p[1], p[0]) for p in trail]
    tline = LineString(trail_ll)
    tn = trail[0]
    ts = trail[-1]
    east_poly = Polygon(trail_ll + [(LON_MAX + 0.05, ts[1]), (LON_MAX + 0.05, tn[0])])
    if not east_poly.is_valid:
        east_poly = east_poly.buffer(0)
    south_box = box(LON_MIN, LAT_MIN, LON_MAX, tn[0])
    north_box = box(LON_MIN, tn[0], LON_MAX, LAT_MAX)
    part_north = base.intersection(north_box)
    # keep a ~70 m shoulder around the trail (Dunkin'/Mobil plaza sits just east of it)
    east_cut = east_poly.difference(tline.buffer(0.0008))
    part_south = base.intersection(south_box).difference(east_cut.buffer(0.00005))
    main_poly = unary_union([part_north, part_south]).buffer(0.00012).buffer(-0.00012)

    # 3. Barrington slice: block between County Rd (N/E), Middle Highway (W)
    #    and Federal Rd (S) out to Federal Rd x Massasoit Ave.
    adj, nodes = build_route_graph(elements)
    print("graph nodes:", len(adj))
    r_e = route(adj, nodes, 41.7559, -71.3265, 41.7572, -71.3312)   # County Rd, trail exit -> Middle Hwy
    r_w = route(adj, nodes, 41.7572, -71.3312, 41.74832, -71.33069)  # Middle Hwy south
    r_s = route(adj, nodes, 41.74832, -71.33069, 41.74907, -71.31897)  # Federal Rd east to Massasoit
    r_n = route(adj, nodes, 41.74907, -71.31897, 41.7559, -71.3265)  # back up to the trail exit
    r_link = route(adj, nodes, 41.7559, -71.3265, 41.75911, -71.34222)  # County Rd NW to Willett
    print("barrington block pts:", len(r_e), len(r_w), len(r_s), len(r_n), "link pts:", len(r_link))
    loop_ll = [(p["lon"], p["lat"]) for p in r_e + r_w + r_s + r_n]
    loop_poly = Polygon(loop_ll).buffer(0.00012)
    link_poly = LineString([(p["lon"], p["lat"]) for p in r_link]).buffer(0.00065, cap_style=2)
    # trail corridor south of the EP town line down to the trail exit
    south_trail = [(p[1], p[0]) for p in trail if p[0] < 41.7715]
    trail_poly = LineString(south_trail).buffer(0.00085, cap_style=2)
    slice_poly = unary_union([loop_poly, link_poly, trail_poly]).intersection(
        box(LON_MIN, 41.7482, LON_MAX, LAT_MAX)
    )

    area = unary_union([main_poly, slice_poly]).buffer(0.00005).buffer(-0.00005)
    if area.geom_type == "MultiPolygon":
        area = max(area.geoms, key=lambda g: g.area)
    area = area.simplify(0.00008)
    print("Area 1 polygon area km2: %.2f" % (area.area * 111.0 * 84.0))
    print("bounds:", area.bounds)

    # 4. routes
    r_trail = [{"lat": p[0], "lon": p[1]} for p in trail]
    # Town Pizza -> EP Lanes route (Dijkstra)
    r_tp = route(adj, nodes, 41.75989, -71.34748, 41.85559, -71.35205)
    print("Town Pizza -> EP Lanes route points:", len(r_tp))
    # names along the route
    names = []
    for i in range(len(r_tp) - 1):
        a = (round(r_tp[i]["lat"], 6), round(r_tp[i]["lon"], 6))
        for v, w, hw, name in adj.get(a, []):
            if v == (round(r_tp[i + 1]["lat"], 6), round(r_tp[i + 1]["lon"], 6)):
                if name and (not names or names[-1] != name):
                    names.append(name)
                break
    print("route names:", names)

    out = {
        "name": "Area 1 - East Providence / Riverside / Rumford",
        "generated": "2026-12-29",
        "bbox": {"minlat": LAT_MIN, "maxlat": LAT_MAX, "minlon": LON_MIN, "maxlon": LON_MAX},
        "area_km2": round(area.area * 111.0 * 84.0, 1),
        "polygon": [[round(y, 6), round(x, 6)] for x, y in area.exterior.coords],
        "routes": {
            "wampanoag_trail": r_trail,
            "town_pizza_to_ep_lanes": r_tp,
            "town_pizza_route_roads": names,
        },
        "landmarks": LANDMARKS,
    }
    json.dump(out, open("planning/area1_boundary.json", "w"))
    print("saved planning/area1_boundary.json")


if __name__ == "__main__":
    main()
