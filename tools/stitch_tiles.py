#!/usr/bin/env python3
"""Stitch OSM raster tiles for a bounding box.

Usage: python3 tools/stitch_tiles.py OUT.png ZOOM MINLAT MINLON MAXLAT MAXLON [source]
source: osm (default) or carto
"""
import io
import math
import sys
import time
import urllib.request
from PIL import Image

UA = "EP-racers-planning/1.0 (local planning map; contact: local dev)"


def tile_xy(lat, lon, z):
    n = 2 ** z
    x = (lon + 180.0) / 360.0 * n
    y = (1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n
    return x, y


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                return Image.open(io.BytesIO(r.read())).convert("RGB")
        except Exception as e:
            if attempt == 2:
                raise
            time.sleep(1.5)


def main():
    out, z = sys.argv[1], int(sys.argv[2])
    minlat, minlon, maxlat, maxlon = map(float, sys.argv[3:7])
    src = sys.argv[7] if len(sys.argv) > 7 else "osm"
    x0, y1 = tile_xy(minlat, minlon, z)
    x1, y0 = tile_xy(maxlat, maxlon, z)
    tx0, tx1 = int(x0), int(x1)
    ty0, ty1 = int(y0), int(y1)
    w = (tx1 - tx0 + 1) * 256
    h = (ty1 - ty0 + 1) * 256
    canvas = Image.new("RGB", (w, h), (221, 221, 221))
    if src == "carto":
        tpl = "https://a.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}.png"
    else:
        tpl = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
    for tx in range(tx0, tx1 + 1):
        for ty in range(ty0, ty1 + 1):
            url = tpl.format(z=z, x=tx, y=ty)
            try:
                tile = fetch(url)
            except Exception as e:
                print("tile failed", url, e)
                continue
            canvas.paste(tile, ((tx - tx0) * 256, (ty - ty0) * 256))
            time.sleep(0.05)
    # crop to exact bbox
    px0 = (x0 - tx0) * 256
    px1 = (x1 - tx0) * 256
    py0 = (y0 - ty0) * 256
    py1 = (y1 - ty0) * 256
    canvas = canvas.crop((int(px0), int(py0), int(px1), int(py1)))
    canvas.save(out)
    print("saved", out, canvas.size, "tiles", (tx1 - tx0 + 1), "x", (ty1 - ty0 + 1))


if __name__ == "__main__":
    main()
