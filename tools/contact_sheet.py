#!/usr/bin/env python3
"""Build contact sheets from planning/streetview/*.png with captions."""
import glob
import os
from PIL import Image, ImageDraw, ImageFont

SV = "planning/streetview"
OUT = "planning/sheets"
os.makedirs(OUT, exist_ok=True)


def font(size, bold=True):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


CAPTIONS = {
    1: "Wampanoag Trail - north end at Pawtucket Ave",
    2: "Wampanoag Trail - near East Shore Expwy",
    3: "Wampanoag Trail - Dunkin'/Mobil, Mink Rd (southbound)",
    4: "Wampanoag Trail - Dunkin'/Mobil, Mink Rd (northbound)",
    5: "Wampanoag Trail - mid section (southbound)",
    6: "Wampanoag Trail - mid section (northbound)",
    7: "Wampanoag Trail - Barrington end (northbound)",
    8: "County Road, Barrington - at the trail exit",
    9: "Town Pizza - Willett Ave, Riverside (east)",
    10: "Town Pizza - Willett Ave, Riverside (west)",
    11: "Willett Ave x Pawtucket Ave, Riverside",
    12: "Pawtucket Ave, Riverside - northbound",
    13: "Pawtucket Ave at Warren Ave / Chelo's EP",
    14: "Pawtucket Ave, East Providence Center - northbound",
    15: "Pawtucket Ave at Miller Ave, Rumford",
    16: "Pawtucket Ave, Rumford - northbound",
    17: "Newport Ave at EP Lanes (Taylor Dr), Rumford",
    18: "Chelo's Rumford - 45 Newport Ave",
    19: "Chelo's East Providence - Warren Ave",
    20: "Shaw's Riverside - 1050 Willett Ave",
    21: "Massasoit Ave x N Broadway, East Providence",
    22: "Washington Bridge (I-195) - EP half",
    23: "Henderson Bridge - EP side",
    24: "Wampanoag Trail - start, looking south",
    25: "Wampanoag Trail - Mink Rd looking north",
    26: "EP Lanes - Taylor Dr",
    27: "Pawtucket Ave, Riverside - southbound",
    28: "Waterman Ave, East Providence Center",
    29: "Willett Ave x Bullocks Point Ave, Riverside",
    31: "Henderson Bridge - mid-river view",
    32: "Pawtucket Ave near Miller's Roast Beef (2345)",
    33: "Miller's Famous Sandwiches - 628 Warren Ave",
    34: "Town Pizza / Shaw's plaza - Willett Ave",
    35: "County Rd at Wampanoag Trail exit",
    36: "County Rd heading to Willett Ave",
    37: "County Rd x Massasoit Ave, Barrington",
}


def find(num):
    hits = sorted(glob.glob(os.path.join(SV, f"{num:02d}_*.png")))
    return hits[0] if hits else None


def sheet(name, nums, title, subtitle, cols=3, cw=680, ch=389):
    rows = (len(nums) + cols - 1) // cols
    cap_h = 44
    margin = 16
    head_h = 92
    W = margin + cols * (cw + margin)
    H = head_h + rows * (ch + cap_h + margin) + margin
    img = Image.new("RGB", (W, H), (14, 16, 20))
    dr = ImageDraw.Draw(img)
    dr.text((margin, 12), title, font=font(28), fill=(255, 200, 60))
    dr.text((margin, 52), subtitle, font=font(15, False), fill=(215, 215, 215))
    f_cap = font(15)
    f_num = font(16)
    for i, num in enumerate(nums):
        fx = find(num)
        cx = margin + (i % cols) * (cw + margin)
        cy = head_h + (i // cols) * (ch + cap_h + margin)
        if not fx:
            dr.rectangle((cx, cy, cx + cw, cy + ch), fill=(50, 20, 20))
            dr.text((cx + 20, cy + 20), f"missing shot {num}", font=f_cap, fill=(255, 120, 120))
        else:
            im = Image.open(fx).convert("RGB").crop((0, 0, 1400, 800)).resize((cw, ch), Image.LANCZOS)
            img.paste(im, (cx, cy))
        dr.rectangle((cx, cy + ch, cx + cw, cy + ch + cap_h), fill=(26, 30, 36))
        num_c = str(num) if num != 1 else "01"
        dr.text((cx + 10, cy + ch + 10), f"{num:02d}", font=f_num, fill=(255, 200, 60))
        dr.text((cx + 44, cy + ch + 11), CAPTIONS.get(num, f"shot {num}"), font=f_cap, fill=(235, 235, 235))
    img.save(os.path.join(OUT, name), quality=86)
    print("saved", os.path.join(OUT, name), img.size)


if __name__ == "__main__":
    sheet("sheet_A_wampanoag_trail.jpg",
          [24, 1, 2, 25, 4, 3, 6, 5, 7, 8, 35, 36, 37],
          "PATH A — WAMPANOAG TRAIL (RI 114)",
          "Street View reference shots, north end (Pawtucket Ave) -> Mink Rd/Dunkin' -> County Rd exit -> Barrington slice")
    sheet("sheet_B_townpizza_to_epl_1.jpg",
          [9, 10, 34, 20, 29, 11, 27, 12, 32, 13, 33, 19, 14, 15, 16],
          "PATH B — TOWN PIZZA -> MILLER'S -> EP LANES (1/2)",
          "Willett Ave (Town Pizza, Shaw's) -> Pawtucket Ave north -> Miller's -> Warren Ave / Chelo's -> Rumford")
    sheet("sheet_B_townpizza_to_epl_2.jpg",
          [15, 16, 17, 26, 18],
          "PATH B — TOWN PIZZA -> MILLER'S -> EP LANES (2/2)",
          "Rumford finish: Pawtucket Ave -> Newport Ave -> Taylor Dr (EP Lanes) and Chelo's Rumford")
    sheet("sheet_C_landmarks.jpg",
          [21, 22, 23, 31, 28],
          "OTHER LANDMARKS & BOUNDARY POINTS",
          "Massasoit Ave x N Broadway · Washington Bridge (EP half) · Henderson Bridge · Waterman Ave")
