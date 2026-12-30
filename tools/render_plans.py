#!/usr/bin/env python3
"""Render annotated planning maps for Area 1.

Usage: python3 tools/render_plans.py
Outputs:
  planning/map_area1_overview.png
  planning/map_wampanoag_trail.png
  planning/map_townpizza_to_epl.png
"""
import json
import math
import os
import time
import urllib.request
import io

from PIL import Image, ImageDraw, ImageFont

UA = "EP-racers-planning/1.0 (local planning map)"
TILES = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
CACHE = "planning/tiles"

COL_BOUND_FILL = (0, 200, 120, 38)
COL_BOUND = (255, 215, 0, 255)
COL_TRAIL = (255, 120, 0, 255)
COL_ROUTE2 = (0, 200, 255, 255)
COL_PIN = (220, 20, 60, 255)
COL_VIEW = (90, 40, 160, 255)
COL_CUT = (255, 0, 0, 255)


def ensure_font(size, bold=True):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


F_CACHE = {}


def font(size, bold=True):
    k = (size, bold)
    if k not in F_CACHE:
        F_CACHE[k] = ensure_font(size, bold)
    return F_CACHE[k]


def tile_xy(lat, lon, z):
    n = 2 ** z
    x = (lon + 180.0) / 360.0 * n
    y = (1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n
    return x, y


def fetch_tile(z, x, y):
    os.makedirs(CACHE, exist_ok=True)
    fn = os.path.join(CACHE, f"{z}_{x}_{y}.png")
    if not os.path.exists(fn):
        req = urllib.request.Request(TILES.format(z=z, x=x, y=y), headers={"User-Agent": UA})
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=25) as r:
                    data = r.read()
                with open(fn, "wb") as f:
                    f.write(data)
                break
            except Exception as e:
                if attempt == 2:
                    raise
                time.sleep(1.5)
        time.sleep(0.04)
    return Image.open(fn).convert("RGB")


class BaseMap:
    """Stitched OSM tiles for bbox (minlat, minlon, maxlat, maxlon) at zoom z."""

    def __init__(self, z, minlat, minlon, maxlat, maxlon):
        self.z = z
        self.minlat, self.minlon, self.maxlat, self.maxlon = minlat, minlon, maxlat, maxlon
        x0, y1 = tile_xy(minlat, minlon, z)
        x1, y0 = tile_xy(maxlat, maxlon, z)
        self.wx0, self.wy0 = x0 * 256, y0 * 256
        self.wx1, self.wy1 = x1 * 256, y1 * 256
        tx0, tx1, ty0, ty1 = int(x0), int(x1), int(y0), int(y1)
        canvas = Image.new("RGB", ((tx1 - tx0 + 1) * 256, (ty1 - ty0 + 1) * 256), (221, 221, 221))
        for tx in range(tx0, tx1 + 1):
            for ty in range(ty0, ty1 + 1):
                tile = fetch_tile(z, tx, ty)
                canvas.paste(tile, ((tx - tx0) * 256, (ty - ty0) * 256))
        left = int(round((x0 - tx0) * 256))
        top = int(round((y0 - ty0) * 256))
        right = int(round((x1 - tx0) * 256))
        bottom = int(round((y1 - ty0) * 256))
        self.img = canvas.crop((left, top, right, bottom)).convert("RGBA")
        self.width, self.height = self.img.size

    def px(self, lat, lon):
        x, y = tile_xy(lat, lon, self.z)
        return ((x * 256 - self.wx0), (y * 256 - self.wy0))

    def scale(self):
        # meters per pixel at this zoom & latitude
        lat = (self.minlat + self.maxlat) / 2
        return 156543.03392 * math.cos(math.radians(lat)) / (2 ** self.z)


def draw_dashed_line(dr, pts, fill, width=3, dash=10, gap=7):
    for i in range(len(pts) - 1):
        x1, y1 = pts[i]
        x2, y2 = pts[i + 1]
        seg = math.hypot(x2 - x1, y2 - y1)
        if seg == 0:
            continue
        ux, uy = (x2 - x1) / seg, (y2 - y1) / seg
        d = 0.0
        while d < seg:
            a = d
            b = min(d + dash, seg)
            dr.line((x1 + ux * a, y1 + uy * a, x1 + ux * b, y1 + uy * b), fill=fill, width=width)
            d += dash + gap


def text_halo(dr, xy, text, fill, fnt, anchor="la", halo=(255, 255, 255, 235), sw=3):
    if "\n" not in text:
        dr.text(xy, text, font=fnt, fill=fill, anchor=anchor, stroke_width=sw, stroke_fill=halo)
        return
    lines = text.split("\n")
    asc, desc = fnt.getmetrics()
    lh = asc + desc + 2
    ha, va = anchor[0], anchor[1]
    x, y = xy
    total = lh * len(lines)
    if va == "m":
        top = y - total / 2
    elif va in ("a", "t"):
        top = y
    else:  # b / d / s
        top = y - total
    for i, ln in enumerate(lines):
        dr.text((x, top + i * lh), ln, font=fnt, fill=fill, anchor=ha + "a",
                stroke_width=sw, stroke_fill=halo)


def pin(dr, x, y, n, r=13, fill=COL_PIN, fsize=None):
    dr.ellipse((x - r - 2, y - r - 2, x + r + 2, y + r + 2), fill=(255, 255, 255, 245))
    dr.ellipse((x - r, y - r, x + r, y + r), fill=fill)
    f = font(fsize or int(r * 1.15))
    dr.text((x, y + 1), str(n), font=f, fill=(255, 255, 255, 255), anchor="mm")


def camera_marker(dr, x, y, num):
    dr.ellipse((x - 7, y - 7, x + 7, y + 7), fill=COL_VIEW, outline=(255, 255, 255, 255), width=2)
    dr.text((x + 9, y - 8), str(num), font=font(12), fill=(60, 10, 110, 255),
            stroke_width=2, stroke_fill=(255, 255, 255, 230))


def load_plan():
    return json.load(open("planning/area1_boundary.json"))


def load_shots():
    shots = []
    try:
        s_a = json.load(open("planning/shots_a.json"))
        first = [x for x in s_a if x["name"].startswith(("01_", "02_"))]
        shots += first
    except Exception:
        pass
    shots += json.load(open("planning/shots.json"))
    out = []
    for s in shots:
        num = int(s["name"].split("_")[0])
        out.append(dict(s, num=num))
    return out


def draw_overlay(img, bm, plan, shots, show_routes=True, show_pins=True, pin_scale=1.0,
                 show_views=False, annotations=True):
    W, H = img.size
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)

    poly = [bm.px(lat, lon) for lat, lon in plan["polygon"]]
    dr.polygon(poly, fill=COL_BOUND_FILL)

    if show_routes:
        for key, col in (("wampanoag_trail", COL_TRAIL), ("town_pizza_to_ep_lanes", COL_ROUTE2)):
            pts = [bm.px(p["lat"], p["lon"]) for p in plan["routes"][key]]
            if len(pts) > 1:
                dr.line(pts, fill=(20, 20, 20, 170), width=11, joint="curve")
                dr.line(pts, fill=col, width=6, joint="curve")

    draw_dashed_line(dr, poly + [poly[0]], COL_BOUND, width=4, dash=16, gap=9)

    if annotations:
        # bridge cuts
        for lat, lon, ang, label in (
            (41.8189, -71.3858, 90, "CUT @ mid-river\n(Providence = DLC)"),
            (41.8293, -71.3770, 90, "CUT @ mid-river"),
        ):
            cx, cy = bm.px(lat, lon)
            # draw a short barrier across the bridge (east-west bridge -> barrier N-S)
            dr.line((cx, cy - 16, cx, cy + 16), fill=(255, 255, 255, 245), width=9)
            dr.line((cx, cy - 16, cx, cy + 16), fill=COL_CUT, width=5)
            text_halo(dr, (cx - 8, cy - 22), label, (180, 0, 0, 255), font(12), anchor="rb")
        # area notes
        x, y = bm.px(41.835, -71.386)
        text_halo(dr, (x, y), "PROVIDENCE\nout of bounds\n(water)", (120, 0, 0, 235), font(15), anchor="mm")
        x, y = bm.px(41.812, -71.328)
        text_halo(dr, (x, y), "SEEKONK, MA\nout of bounds\n(no right turns)", (120, 0, 0, 235), font(14), anchor="mm")
        x, y = bm.px(41.7515, -71.334)
        text_halo(dr, (x, y), "a little Barrington\n(Federal Rd -> Massasoit Ave)", (90, 40, 0, 240), font(13), anchor="mm")

    if show_pins:
        r = int(13 * pin_scale)
        fs = int(r * 1.15)
        for lm in plan["landmarks"]:
            x, y = bm.px(lm["lat"], lm["lon"])
            if -50 < x < W + 50 and -50 < y < H + 50:
                pin(dr, x, y, lm["n"], r=r, fsize=fs)
                if pin_scale >= 1.0:
                    text_halo(dr, (x + r + 6, y - r - 4), lm["name"], (110, 0, 20, 255), font(17))
                    text_halo(dr, (x + r + 6, y + 15), lm["note"], (60, 60, 60, 255), font(14, False))

    if show_views:
        for s in shots:
            x, y = bm.px(s["lat"], s["lon"])
            if 0 < x < W and 0 < y < H:
                camera_marker(dr, x, y, s["num"])
    return Image.alpha_composite(img, ov)


def add_panel(img, plan, title, subtitle, lines, width=430):
    W, H = img.size
    panel = Image.new("RGBA", (W + width, H), (15, 18, 22, 255))
    panel.paste(img, (0, 0))
    dr = ImageDraw.Draw(panel)
    x = W + 24
    y = 28
    dr.text((x, y), title, font=font(23), fill=(255, 215, 0, 255))
    y += 36
    for ln in subtitle.split("\n"):
        dr.text((x, y), ln, font=font(14, False), fill=(220, 220, 220, 255))
        y += 20
    y += 14
    dr.line((x, y, W + width - 24, y), fill=(70, 70, 70, 255), width=2)
    y += 14
    for kind, text in lines:
        if kind == "h":
            y += 8
            dr.text((x, y), text, font=font(15), fill=(255, 215, 0, 255))
            y += 24
            continue
        if kind == "sw":
            dr.rectangle((x, y + 3, x + 34, y + 17), fill=text)
            dr.text((x + 46, y), text_name(text), font=font(14, False), fill=(230, 230, 230, 255))
            y += 26
            continue
        if kind == "pin":
            n, name, note = text
            pin(dr, x + 12, y + 11, n, r=11, fsize=12)
            dr.text((x + 34, y), name, font=font(14), fill=(255, 255, 255, 255))
            dr.text((x + 34, y + 17), note, font=font(12, False), fill=(170, 170, 170, 255))
            y += 40
            continue
        if kind == "gap":
            y += int(text)
            continue
        dr.text((x, y), text, font=font(13, False), fill=(200, 200, 200, 255))
        y += 19
    return panel


def text_name(col):
    m = {
        (255, 215, 0, 255): "Proposed Area 1 boundary",
        (255, 120, 0, 255): "Hero path A: Wampanoag Trail",
        (0, 200, 255, 255): "Hero path B: Town Pizza -> Miller's -> EP Lanes",
        (255, 0, 0, 255): "Bridge cut at mid-river (DLC wall)",
        (0, 0, 0, 0): "",
    }
    return m.get(col, "")


def render_overview():
    plan = load_plan()
    shots = load_shots()
    bm = BaseMap(15, 41.7440, -71.4005, 41.8630, -71.3200)
    img = draw_overlay(bm.img.copy(), bm, plan, shots, pin_scale=0.85, annotations=True)
    # title strip on top
    dr = ImageDraw.Draw(img)
    dr.rectangle((0, 0, bm.width, 64), fill=(15, 18, 22, 225))
    dr.text((18, 10), "EP RACERS — AREA 1 PROPOSED MAP", font=font(26), fill=(255, 215, 0, 255))
    dr.text((18, 42), "East Providence · Rumford · Riverside · a little Barrington   |   OSM data © OpenStreetMap contributors",
            font=font(14, False), fill=(225, 225, 225, 255))
    lines = [
        ("h", "BOUNDARY RULES"),
        ("sw", (255, 215, 0, 255)),
        ("sw", (255, 120, 0, 255)),
        ("sw", (0, 200, 255, 255)),
        ("sw", (255, 0, 0, 255)),
        ("gap", "8"),
        ("note", "WEST: river / water edge."),
        ("note", "Bridges: EP half only; cut at mid-river."),
        ("note", "NORTH: stops at EP Lanes / Chelo's Rumford."),
        ("note", "EAST: Wampanoag Trail, then EP-Seekonk line."),
        ("note", "SOUTH: Riverside + Barrington slice along Federal Rd to Massasoit Ave."),
        ("gap", "18"),
        ("h", "LANDMARKS"),
    ]
    for lm in plan["landmarks"]:
        lines.append(("pin", (lm["n"], lm["name"], lm["note"])))
    lines += [
        ("gap", "14"),
        ("h", "AREA"),
        ("note", f"{plan['area_km2']} km² (proposed)"),
        ("note", f"~{len(plan['routes']['town_pizza_to_ep_lanes'])} route nodes on Path B"),
    ]
    img = add_panel(img, plan, "AREA 1 — PLAN v1", "Proposed playable polygon\nfor the first game patch", lines)
    img.save("planning/map_area1_overview.png")
    # small jpg preview
    img.convert("RGB").resize((1500, int(img.height * 1500 / img.width))).save(
        "planning/map_area1_overview_preview.jpg", quality=86)
    print("saved planning/map_area1_overview.png", img.size)


def render_wampanoag():
    plan = load_plan()
    shots = load_shots()
    bm = BaseMap(16, 41.7510, -71.3760, 41.8030, -71.3160)
    img = draw_overlay(bm.img.copy(), bm, plan, shots, pin_scale=1.0, show_views=True, annotations=False)
    dr = ImageDraw.Draw(img)
    dr.rectangle((0, 0, bm.width, 56), fill=(15, 18, 22, 225))
    dr.text((16, 8), "HERO PATH A — WAMPANOAG TRAIL (RI 114)", font=font(24), fill=(255, 150, 40, 255))
    dr.text((16, 36), "North end at Pawtucket Ave -> Dunkin' @ Mink Rd -> County Rd exit -> Barrington slice",
            font=font(14, False), fill=(230, 230, 230, 255))
    # annotations
    x, y = bm.px(41.7895, -71.3327)
    text_halo(dr, (x + 18, y + 26), "Dunkin' + Mobil plaza\non the trail", (110, 0, 20, 255), font(14), anchor="la")
    x, y = bm.px(41.7560, -71.3262)
    text_halo(dr, (x - 20, y - 30), "Trail exit at County Rd\n(1.6 km to Shaw's / Town Pizza)", (110, 60, 0, 255), font(14), anchor="rb")
    x, y = bm.px(41.7491, -71.3190)
    text_halo(dr, (x + 10, y + 22), "Federal Rd x Massasoit Ave\nend of Barrington slice", (110, 60, 0, 255), font(14), anchor="la")
    x, y = bm.px(41.7978, -71.3630)
    text_halo(dr, (x - 16, y - 20), "Trail starts here\n(Pawtucket Ave)", (110, 0, 20, 255), font(14), anchor="rb")
    lines = [
        ("h", "PATH A NOTES"),
        ("note", "6-lane divided arterial, gentle S-curves."),
        ("note", "Rock cut / tree wall both sides; high speed."),
        ("note", "Dunkin' plaza (with Mobil) is the only mid-stop."),
        ("note", "Exit at County Rd runs west to Shaw's + Town Pizza;"),
        ("note", "Barrington slice follows Federal Rd to Massasoit Ave."),
        ("gap", "10"),
        ("h", "STREET VIEW SHOTS"),
        ("note", "Purple dots = camera positions (numbers = files),"),
        ("note", "see planning/streetview/*.png"),
    ]
    img = add_panel(img, plan, "PATH A", "Wampanoag Trail\n(Roosevelt Ave / Pawtucket Ave end\nto County Rd, Barrington)", lines)
    img.save("planning/map_wampanoag_trail.png")
    img.convert("RGB").resize((1400, int(img.height * 1400 / img.width))).save(
        "planning/map_wampanoag_trail_preview.jpg", quality=86)
    print("saved planning/map_wampanoag_trail.png", img.size)


def render_route_b():
    plan = load_plan()
    shots = load_shots()
    # Route B corridor: split into 3 panels stacked horizontally (south, center, north)
    panels = [
        ("RIVERSIDE", 16, 41.754, -71.372, 41.800, -71.338),
        ("EAST PROVIDENCE CENTER", 16, 41.800, -71.378, 41.842, -71.336),
        ("RUMFORD", 16, 41.836, -71.375, 41.862, -71.336),
    ]
    imgs = []
    for title, z, minlat, minlon, maxlat, maxlon in panels:
        bm = BaseMap(z, minlat, minlon, maxlat, maxlon)
        img = draw_overlay(bm.img.copy(), bm, plan, shots, pin_scale=1.0, show_views=True, annotations=False)
        dr = ImageDraw.Draw(img)
        dr.rectangle((0, 0, bm.width, 52), fill=(15, 18, 22, 225))
        dr.text((14, 8), title, font=font(32), fill=(0, 210, 255, 255))
        imgs.append(img)
    # scale all to common height
    Ht = max(i.height for i in imgs)
    total_w = sum(i.width for i in imgs) + 20 * (len(imgs) - 1)
    sheet = Image.new("RGBA", (total_w, Ht + 130), (15, 18, 22, 255))
    x = 0
    for i in imgs:
        sheet.paste(i, (x, 130))
        x += i.width + 20
    dr = ImageDraw.Draw(sheet)
    dr.text((24, 14), "HERO PATH B — TOWN PIZZA -> MILLER'S -> EP LANES", font=font(58), fill=(0, 210, 255, 255))
    dr.text((24, 84), "Willett Ave -> Pawtucket Ave -> Newport Ave -> Taylor Dr   |   purple dots = Street View shots (planning/streetview)",
            font=font(30, False), fill=(230, 230, 230, 255))
    sheet.save("planning/map_townpizza_to_epl.png")
    sheet.convert("RGB").resize((1600, int(sheet.height * 1600 / sheet.width))).save(
        "planning/map_townpizza_to_epl_preview.jpg", quality=86)
    print("saved planning/map_townpizza_to_epl.png", sheet.size)


if __name__ == "__main__":
    which = os.sys.argv[1] if len(os.sys.argv) > 1 else "all"
    if which in ("all", "overview"):
        render_overview()
    if which in ("all", "wampanoag"):
        render_wampanoag()
    if which in ("all", "routeb"):
        render_route_b()
