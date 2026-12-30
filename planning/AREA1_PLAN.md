# EP RACERS — Area 1 planning package

Street racing game in three.js. Setting: East Providence, Rumford, Riverside and a
little Barrington, Rhode Island. Target feel: Need for Speed Underground 2
(night street racing, neon, import tuners, drift, traffic).

This package is for planning **Area 1** (the first playable map). All numbers,
coordinates and screenshots below come from the files in this folder.

---

## 1. What is in this folder

| File | What it is |
| --- | --- |
| `map_area1_overview.png` | Full Area 1 map with the **proposed boundary**, both hero routes, 16 numbered landmarks and bridge cuts. |
| `map_area1_overview_preview.jpg` | Smaller copy of the overview for quick viewing. |
| `map_wampanoag_trail.png` | Zoom map of Hero Path A (Wampanoag Trail) with Street View camera positions. |
| `map_townpizza_to_epl.png` | 3-panel zoom map of Hero Path B (Riverside → EP Center → Rumford). |
| `area1_boundary.json` | Machine-readable boundary polygon, routes and landmarks (used by the maps and ready for the game build). |
| `streetview/*.png` | 36 raw Google Street View screenshots (1400x800), numbered to match the maps. |
| `streetview/log.txt` | Each shot: pano id, snapped lat/lon, heading. |
| `sheets/sheet_A_wampanoag_trail.jpg` | Contact sheet: Path A reference shots. |
| `sheets/sheet_B_townpizza_to_epl_1.jpg`, `_2.jpg` | Contact sheet: Path B reference shots. |
| `sheets/sheet_C_landmarks.jpg` | Other landmarks and bridge/water boundary points. |
| `area1_osm_z14.png`, `south_riverside_osm_z16.png`, `epcenter_osm_z16.png`, `rumford_osm_z16.png` | Raw OSM tile maps used to check the boundary. |
| `shots*.json` | Shot lists (lat/lon/heading) for re-taking Street View screenshots. |

Tools used to make all of this are in `../tools/` (Python 3, PIL, shapely,
Firefox + geckodriver). Raw OSM pulls are in `../data/`.

Data sources: OpenStreetMap (Overpass API, ODbL) and Google Street View
embeds (screenshots for visual reference only — not shipped in the game).

---

## 2. Area 1 boundary (proposal v1)

Rule set, as understood from your description:

- **WEST — the water.** The border is the Seekonk River / Providence River.
  The EP-side water is inside the map; the far bank (Providence) is out of bounds.
  - **Washington Bridge (I-195)** — EP half is drivable, then a hard wall at
    mid-river (41.8189, -71.3858).
  - **Henderson Bridge** — same, wall at mid-river (41.8293, -71.3770).
  - Both bridges are cut at mid-river (confirmed).
  - The Providence half + everything across the water = "DLC / Area 2".
- **NORTH — Rumford.** Stops at lat **41.8585**, just north of **EP Lanes**
  (41.8556, -71.3520). This also keeps **Chelo's Rumford** (41.8581, -71.3546)
  inside, right at the top edge.
- **EAST — trail then Seekonk line.**
  - From the trail exit at County Rd (41.7559, -71.3265) north to the trail's
    north end at Pawtucket Ave (41.7981, -71.3634): the **Wampanoag Trail**
    itself is the border (kept a ~70 m shoulder so the Dunkin'/Mobil plaza at
    Mink Rd stays reachable). Everything east of the trail = off limits.
  - North of 41.7981: the **East Providence / Seekonk (MA) town line** is the
    border (Runnins River / Ten Mile River corridor). Side roads heading east
    into Seekonk end at the state line.
- **SOUTH — Riverside + a little Barrington.** Bottom at lat **41.7485**, plus
  the **Barrington slice along Federal Road** from the trail exit to
  **Federal Rd × Massasoit Ave** (41.7491, -71.3190). Final:
  loop from the trail exit → County Rd / Middle Hwy → Middle Hwy →
  Federal Rd → Federal Rd × Massasoit Ave → back to the trail exit, with the
  trail corridor south of lat 41.7715 and the County Rd link to Willett Ave
  inside the map.

Result (final): **36.9 km²**, lat 41.7482–41.8585, lon -71.3949 to -71.3189.
Map data inside the polygon: **510.8 km** of road (3,564 ways), **2,009 OSM
building footprints** (OSM only for now, no extra houses until the gaps are
reviewed).

### Landmarks (number = pin on the maps)

| # | Landmark | Lat, Lon | Note |
| --- | --- | --- | --- |
| 1 | Town Pizza | 41.75989, -71.34748 | 949 Willett Ave, Riverside |
| 2 | Shaw's (Riverside) | 41.76028, -71.34374 | 1050 Willett Ave (next to Town Pizza) |
| 3 | (removed) | — | Miller's Famous Sandwiches was removed; Millers = 2345 Pawtucket Ave |
| 4 | Miller's (2345 Pawtucket Ave) | 41.80584, -71.36065 | 2345 Pawtucket Ave (pin approx.) |
| 5 | Chelo's (East Providence) | 41.80773, -71.34707 | 911 Warren Ave |
| 6 | East Providence Lanes | 41.85559, -71.35205 | Taylor Dr, Rumford |
| 7 | Chelo's (Rumford) | 41.85809, -71.35459 | 45 Newport Ave |
| 8 | Dunkin' (Wampanoag Trail) | 41.78950, -71.33272 | with Mobil, at Mink Rd |
| 9 | Wampanoag Trail north end | 41.79810, -71.36335 | meets Pawtucket Ave |
| 10 | Trail exit at County Rd | 41.75590, -71.32650 | Barrington line |
| 11 | Federal Rd × Massasoit Ave | 41.74907, -71.31897 | Barrington edge (Miller Field) |
| 12 | Washington Bridge cut | 41.81890, -71.38580 | EP half only |
| 13 | Henderson Bridge cut | 41.82930, -71.37700 | EP half only |
| 14 | Massasoit Ave × N Broadway | 41.82980, -71.36280 | East Providence |
| 15 | Pawtucket Ave × Willett Ave | 41.77690, -71.36190 | Riverside |
| 16 | Pawtucket Ave × Newport Ave | 41.84790, -71.35450 | Rumford |

---

## 3. Hero Path A — Wampanoag Trail (RI 114)

Length ≈ **7.0 km**, north end (41.7981, -71.3634) → County Rd (41.7559, -71.3265).
See `map_wampanoag_trail.png` + `sheets/sheet_A_wampanoag_trail.jpg`.

Reference notes from the Street View shots:

- **Start (shots 24, 01):** signalized junction with Pawtucket Ave, Save-A-Lot
  plaza on the east side. 4–5 lanes with a wide painted center turn lane, "KEEP
  RIGHT" arrows and "WAMPANOAG TRL" pavement text. Low houses + a car wash /
  Transmission shop on the right, strip retail on the left.
- **First km (shot 02):** past the East Shore Expressway ramps the trail turns
  into a **divided 4-lane highway** (2+2): grass median with big trees and
  rock outcrops, metal guardrails, wide shoulders, NO sidewalks, NO houses.
- **Mid section, Mink Rd (shots 03, 04, 25):** the only mid-route stop — a
  Mobil station with canopy + Dunkin' on the east side, plus Express Gas on the
  west side further south (shot 05). Here the median opens for left turns.
- **Long curves (shots 05, 06, 07):** gentle sweeping S-curves, dense tree
  walls, rock cuts, a few utility poles crossing overhead. Barrington end
  narrows to 2 lanes with a painted center island and guardrail (shot 07).
- **Exit to County Rd (shots 08, 35):** signalized T at County Rd. County Rd
  NW (shot 36) is 4 lanes with a wide median, then splits at Shaw's/Town Pizza
  on Willett Ave — this is the loop that ties the trail back to Town Pizza.

Game read: **the high-speed highway section** — top speed, drafting with
traffic, drift through the S-curves, a pit stop at the Dunkin' plaza.
(No cops and no race events in v1.)

## 4. Hero Path B — Town Pizza → Miller's → EP Lanes

Dijkstra route on the OSM road graph: **Willett Ave → Pawtucket Ave →
Newport Ave → Taylor Dr**, ≈ **12.0 km**. See `map_townpizza_to_epl.png` +
`sheets/sheet_B_townpizza_to_epl_1.jpg` / `_2.jpg`.

Leg 1 — Riverside (shots 09, 10, 34, 20, 29, 11, 12, 32):

- **Town Pizza** is one unit in a low beige/brick strip plaza shared with
  **Shaw's** (1050 Willett Ave): red fascia band, parking in front, small
  pylon sign. Willett Ave here is 2 lanes + center turn lane, utility poles,
  sidewalks.
- Willett Ave west: residential houses, trees, then meets **Pawtucket Ave**
  at a signalized corner (shot 11 is on a side street, use the map).
- **Pawtucket Ave north**: 2→4 lanes with a center turn lane. Residential
  first (shot 12), then commercial strip (car lots, diners, fast food,
  McDonald's / KFC / Burger King, Stop & Shop / Marshalls mall at Taunton Ave).
- **Miller's Roast Beef / 2345 Pawtucket Ave** ~ (41.8058, -71.3606). Just
  north at **Warren Ave** are **Miller's Famous Sandwiches** (628 Warren Ave,
  small tan plaza, shot 33) and **Chelo's East Providence** (911 Warren Ave,
  shot 19 — green sign, big parking lot).

Leg 2 — East Providence Center (shots 13, 14, 15, 28):

- Pawtucket Ave crosses **Taunton Ave / Waterman Ave** in EP Center
  (drive the "Six Corners" / Townie's Pizza / Dunkin' district, 2–3 lanes,
  dense old houses, churches, school).
- North of I-195: houses + churches (shot 15), narrows to 2 lanes, sidewalk
  trees, brick school buildings, small plazas.

Leg 3 — Rumford finish (shots 16, 17, 26, 18):

- Pawtucket Ave → **Newport Ave** at (41.8479, -71.3545). Newport Ave is wide
  (5 lanes incl. center turn lane), commercial strip: Aldi, Persy's Place,
  McDonald's, Burger King, KFC, Town Fair Tire.
- **EP Lanes** is on **Taylor Dr** behind the Newport Ave strip (big grey
  bowling alley, shots 17, 26). **Chelo's Rumford** (45 Newport Ave, shot 18)
  is ~300 m north of EP Lanes, right at the top border.

Game read: **the technical street route** — 90° turns, parking-lot shortcuts
(Shaw's, Stop & Shop, Newport Ave plazas), traffic lights; landmark at EP
Lanes. No race events in v1.

---

## 5. Answers (locked in)

1. **Millers** = **2345 Pawtucket Ave** (41.80584, -71.36065). Miller's Famous
   Sandwiches was removed from the landmarks.
2. **Barrington edge** = **Federal Road** (not County Road): loop from the trail
   exit → County Rd / Middle Hwy → Middle Hwy → Federal Rd → Federal Rd ×
   Massasoit Ave (41.7491, -71.3190) → back to the trail exit.
3. **Top edge:** lat 41.8585 keeps **EP Lanes** and **Chelo's Rumford** inside.
4. **Bridges:** both cut at mid-river (Washington and Henderson).
5. **Buildings:** OSM footprints only for now (**2,009** buildings). No extra
   houses yet — the user wants to see what is missing first.
6. **Repo name:** `EP-racers` → `https://www.kordindustries.com/EP-racers/`.
7. **v1 scope (trimmed):** free roam + traffic + 3 tuner cars + drift scoring +
   night/dusk/day with neon + procedural audio + keyboard/touch controls +
   minimap + speedometer + pause menu. **No cops. No race events.**

---

## 6. Implementation plan (three.js + OSM + GitHub Pages)

### Data pipeline (offline, Python, already started)
1. `data/` holds the OSM pulls (roads, buildings, water, landuse, POIs, EP
   boundary) for the full bbox plus a margin.
2. Build step `tools/build_area1.py` (to write):
   - clip roads/buildings/water/parks to `area1_boundary.json` polygon,
   - convert lat/lon → local metres (equirectangular around 41.803, -71.355),
   - simplify road centerlines (≈1 m tolerance), join ways into named
     polylines, keep `lanes`, `maxspeed`, `highway`, `oneway`, `bridge`,
     `tunnel`, `name`,
   - emit compact binary/JSON chunks: `game/data/roads.bin`, `buildings.bin`,
     `water.bin`, `parks.bin`, `pois.json`, `traffic.json` (traffic signals,
     stop signs from OSM nodes).
3. Optional: clip Microsoft building footprints for the polygon and merge
   with OSM footprints; classify heights (house ≈ 6–8 m, retail ≈ 5–7 m,
   school/industrial from OSM `building` tag).

### Runtime (static site, no bundler needed)
- `index.html` + ES modules, `three` vendored under `game/vendor/three/`
  (r16x, OrbitControls not needed). No external CDN = works offline on Pages.
- **World**: one big triangle-mesh ground tile from OSM (grass/asphalt/water
  colors by landuse), road ribbons extruded from centerlines with lane
  markings and sidewalks, building extrusions from footprints (extruded
  `Shape` → merged BufferGeometry), water plane + river polygon, trees
  instanced along parks/roads, streetlights + neon signboards at POIs
  (Town Pizza, Shaw's, Dunkin', EP Lanes, Chelo's…), night sky + fog + bloom
  (UnrealBloomPass) for the NFSU2 look.
- **Collision/world limits**: the drivable area = road ribbons + parking lots;
  off-road = cheap collision with water/map border; use the Area 1 polygon +
  building footprints as OBB-ish blockers. Bridge walls = 2 line barriers at
  the cut points.
- **Driving**: arcade-sim hybrid: bicycle model with grip/slip (handbrake
  drift), gearbox + engine curve, nitro, suspension tilt/camera lag, bumps
  from road class. NFS U2 feel = slow heavy steering at low speed, quick
  snap at speed, drift points, strong neon + bloom at night.
- **Traffic/AI**: spline followers on road graph lanes, simple IDM braking;
  police cars with heat level; race rivals follow the route spline with
  rubber-banding.
- **Game flow**: title → map/garage → event select → race → results.
  Events use waypoints from `area1_boundary.json` routes (Path A sprint,
  Path B circuit, etc.).
- **UI**: minimap (canvas 2D with road graph + player arrow), speedo/tach,
  nitro bar, position, timer, gear, event notifications; HUD in NFS-ish
  italic sans + neon.
- **Controls**: WASD/arrows + Space handbrake + Shift nitro, R reset, C camera;
  touch buttons on small screens.

### Integration with `/home/ash/Github_Page_User`
- Same pattern as the other games: a **separate repo** whose root is the
  game site (static files, `.nojekyll`, relative URLs), published from
  `main` → `https://www.kordindustries.com/<repo>/` (custom domain via the
  user site CNAME).
- Add to the directory page:
  1. `app.js` → `CURATED['<repo>'] = { title, description, language: 'JavaScript' }`
     (the live GitHub API sync will pick the repo up automatically once it
     has Pages enabled; curated entry gives a stable title/description).
  2. `repos.js` → fallback snapshot entry.
  3. `index.html` → static fallback `<li><a class="unit" href="/<repo>/" …>` row.
- Local preview: `python3 -m http.server` in the game folder.

### Build order for Area 1
1. ~~Confirm boundary + answers to §5.~~ Done (final boundary 36.9 km²).
2. ~~Build the OSM→game data pipeline; render the first "greybox" world
   (roads + buildings + water) in three.js.~~ Done — `game-data/*.json`
   (3,564 roads, 2,009 buildings, 76 water polys, 293 green polys, 420
   traffic paths, 172 POIs). West river strip added inside the boundary.
3. ~~Driving physics + camera + world limits (water, bridges, Seekonk line).~~
   Done — river and polygon boundary block, both bridges pass through water
   and stop at the mid-river cut.
4. Dress landmarks from the Street View sheets (signs, street lamps, trees,
   water, POIs). Done for v1.
5. ~~Traffic, police, 3 events, HUD, minimap, audio, menus.~~ v1 shipped
   with traffic, HUD, minimap, audio, menus; **no cops, no events**.
6. Deploy repo + wire into `Github_Page_User` (pending push).
