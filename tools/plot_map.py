#!/usr/bin/env python3
"""Draw a planning map from data/osm_area1.json with PIL.

Usage: python3 tools/plot_map.py [out.png]
"""
import json
import math
import sys
from PIL import Image, ImageDraw, ImageFont

LAT0, LON0 = 41.838, -71.370
M_LAT = 111320.0
M_LON = 111320.0 * math.cos(math.radians(LAT0))

# view window
MINLAT, MAXLAT = 41.8150, 41.8630
MINLON, MAXLON = -71.4000, -71.3330
W = 2400


def x_of(lon):
    return (lon - MINLON) * M_LON


def y_of(lat):
    return -(lat - MINLAT) * M_LAT


H = int((MAXLAT - MINLAT) * M_LAT / ((MAXLON - MINLON) * M_LON) * W)
S = W / ((MAXLON - MINLON) * M_LON)


def px(lon, lat):
    return (x_of(lon) * S, y_of(lat) * S + H)


def load_font(size):
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "planning/osm_overview.png"
    d = json.load(open("data/osm_area1.json"))
    img = Image.new("RGB", (W, H), (238, 236, 228))
    dr = ImageDraw.Draw(img, "RGBA")

    # water first
    for e in d["elements"]:
        if e["type"] != "way":
            continue
        t = e.get("tags", {})
        if t.get("natural") == "water" or t.get("waterway"):
            g = e.get("geometry") or []
            if len(g) > 1:
                pts = [px(p["lon"], p["lat"]) for p in g]
                col = (160, 200, 235) if t.get("natural") == "water" else (130, 180, 230)
                if t.get("natural") == "water":
                    dr.polygon(pts, fill=col)
                else:
                    dr.line(pts, fill=col, width=4)

    # landuse / parks
    for e in d["elements"]:
        if e["type"] != "way":
            continue
        t = e.get("tags", {})
        g = e.get("geometry") or []
        if not g:
            continue
        if t.get("leisure") in ("park", "garden", "pitch") or t.get("landuse") in ("grass", "forest", "recreation_ground", "cemetery"):
            pts = [px(p["lon"], p["lat"]) for p in g]
            dr.polygon(pts, fill=(200, 228, 190))

    # buildings
    for e in d["elements"]:
        if e["type"] != "way":
            continue
        t = e.get("tags", {})
        g = e.get("geometry") or []
        if "building" in t and len(g) > 2:
            pts = [px(p["lon"], p["lat"]) for p in g]
            col = (180, 176, 168)
            if t.get("amenity") in ("fast_food", "restaurant", "shop") or t.get("shop"):
                col = (236, 196, 150)
            dr.polygon(pts, fill=col, outline=(150, 145, 138))

    # roads by class
    order = {"service": 0, "footway": 0, "path": 0, "steps": 0, "cycleway": 0,
             "residential": 1, "unclassified": 1, "tertiary": 2, "secondary": 3,
             "primary": 4, "trunk": 5, "motorway": 6}
    widths = {0: 1, 1: 3, 2: 5, 3: 7, 4: 10, 5: 14, 6: 16}
    colors = {0: (205, 200, 192), 1: (255, 255, 255), 2: (255, 250, 235),
              3: (255, 240, 200), 4: (255, 225, 160), 5: (250, 200, 120), 6: (245, 180, 90)}
    roads = []
    for e in d["elements"]:
        if e["type"] != "way":
            continue
        t = e.get("tags", {})
        hw = t.get("highway")
        if not hw or hw not in order:
            continue
        g = e.get("geometry") or []
        if len(g) > 1:
            roads.append((order[hw], e, t, g))
    roads.sort(key=lambda r: r[0])
    for k, e, t, g in roads:
        pts = [px(p["lon"], p["lat"]) for p in g]
        dr.line(pts, fill=colors[k], width=widths[k], joint="curve")
        if k >= 3:
            dr.line(pts, fill=(120, 110, 95), width=1)

    # railway
    for e in d["elements"]:
        if e["type"] == "way" and e.get("tags", {}).get("railway"):
            g = e.get("geometry") or []
            if len(g) > 1:
                pts = [px(p["lon"], p["lat"]) for p in g]
                dr.line(pts, fill=(90, 90, 90), width=2)

    # road labels
    f_small = load_font(14)
    f_med = load_font(18)
    f_big = load_font(22)
    for k, e, t, g in roads:
        name = t.get("name")
        if k >= 3 and name:
            mid = g[len(g) // 2]
            x, y = px(mid["lon"], mid["lat"])
            if 20 < x < W - 160 and 20 < y < H - 20:
                dr.text((x + 3, y - 8), name, fill=(70, 60, 40), font=f_small)

    # POI labels
    pois = []
    for e in d["elements"]:
        t = e.get("tags", {})
        if e["type"] == "node":
            name = t.get("name")
            lat, lon = e.get("lat"), e.get("lon")
        elif e["type"] == "way" and (t.get("amenity") or t.get("shop") or t.get("leisure") == "bowling_alley"):
            name = t.get("name")
            if not name:
                continue
            g = e.get("geometry") or []
            if not g:
                continue
            lat = sum(p["lat"] for p in g) / len(g)
            lon = sum(p["lon"] for p in g) / len(g)
        else:
            continue
        if name and (t.get("amenity") or t.get("shop") or t.get("leisure")):
            pois.append((lat, lon, name))
    seen = set()
    for lat, lon, name in pois:
        if not (MINLAT < lat < MAXLAT and MINLON < lon < MAXLON):
            continue
        key = (name, round(lat, 3), round(lon, 3))
        if key in seen:
            continue
        seen.add(key)
        x, y = px(lon, lat)
        dr.ellipse((x - 4, y - 4, x + 4, y + 4), fill=(200, 30, 30))
        dr.text((x + 6, y - 9), name, fill=(120, 0, 0), font=f_med)

    # grid lines every 0.005 deg
    f_grid = load_font(12)
    lat = 41.82
    while lat < MAXLAT:
        x, y = px(MINLON, lat)
        dr.line((0, y, W, y), fill=(0, 0, 0, 40), width=1)
        dr.text((4, y + 2), f"{lat:.3f}", fill=(0, 0, 0), font=f_grid)
        lat += 0.005
    lon = -71.395
    while lon < MAXLON:
        x, y = px(lon, MINLAT)
        dr.line((x, 0, x, H), fill=(0, 0, 0, 40), width=1)
        dr.text((x + 3, H - 18), f"{lon:.3f}", fill=(0, 0, 0), font=f_grid)
        lon += 0.005

    img.save(out)
    print("saved", out, img.size)


if __name__ == "__main__":
    main()
