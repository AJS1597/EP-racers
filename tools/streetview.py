#!/usr/bin/env python3
"""Capture Google Street View screenshots via the embed iframe (no API key).

Usage:
  python3 tools/streetview.py SHOTS.json [OUTDIR]

SHOTS.json: [{"name": "...", "lat": 41.82, "lon": -71.36, "heading": 250, "pitch": 0}, ...]
The script opens the Maps pano URL to resolve the pano id near the point, then loads
the embed iframe with that pano id and heading, waits, and saves OUTDIR/NAME.jpg.
"""
import json
import os
import re
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from snap import Firefox  # noqa: E402

WRAP = "/tmp/sv_wrap.html"


def resolve_pano(ff, lat, lon):
    url = (
        "https://www.google.com/maps/@?api=1&map_action=pano&viewpoint="
        f"{lat},{lon}&heading=0&pitch=0"
    )
    ff.goto(url, timeout=45)
    pano = None
    plat = lat
    plon = lon
    for _ in range(40):
        time.sleep(0.4)
        href = ff.js("return location.href") or ""
        m = re.search(r"@(-?\d+\.\d+),(-?\d+\.\d+),[^/]+/data=.*?!1s([^!&]+)", href)
        if m:
            plat, plon = float(m.group(1)), float(m.group(2))
            pano = urllib.parse.unquote(m.group(3))
            break
    return pano, plat, plon


def shot(ff, name, lat, lon, heading, pitch=0, outdir="planning/streetview", wait=9.0):
    pano, plat, plon = resolve_pano(ff, lat, lon)
    if not pano:
        print("NO PANO for", name, lat, lon)
        return False
    pb = (
        f"!4v1700000000000!6m8!1m7!1s{pano}"
        f"!2m2!1d{plat:.7f}!2d{plon:.7f}!3f{heading}!4f{pitch}!5f0.7820865974627469"
    )
    src = "https://www.google.com/maps/embed?pb=" + pb
    html = (
        '<!doctype html><html><body style="margin:0;background:#000">'
        f'<iframe style="width:1400px;height:800px;border:0" src="{src}" allowfullscreen></iframe>'
        "</body></html>"
    )
    with open(WRAP, "w") as f:
        f.write(html)
    ff.goto("file://" + WRAP, timeout=45)
    time.sleep(wait)
    png = os.path.join(outdir, name + ".png")
    ff.shot(png)
    print(f"ok {name} pano={pano} at {plat:.5f},{plon:.5f} h={heading}")
    return True


def main():
    shots = json.load(open(sys.argv[1]))
    outdir = sys.argv[2] if len(sys.argv) > 2 else "planning/streetview"
    os.makedirs(outdir, exist_ok=True)
    ff = Firefox(1400, 800)
    try:
        for s in shots:
            try:
                shot(ff, s["name"], s["lat"], s["lon"], s.get("heading", 0), s.get("pitch", 0), outdir, s.get("wait", 9.0))
            except Exception as e:
                print("FAIL", s["name"], repr(e))
    finally:
        ff.close()


if __name__ == "__main__":
    main()
