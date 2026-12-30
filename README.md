# EP Racers

Night street-racing free roam in East Providence, Riverside, Rumford and a
little Barrington, Rhode Island. Built with three.js and OpenStreetMap data.

Live: https://www.kordindustries.com/EP-racers/

## Play

Open `index.html` from a static server (for example `python3 -m http.server`).
Pick a car, then drive.

| Key | Action |
| --- | --- |
| W / A / S / D or arrows | Drive, steer |
| Space | Handbrake (drift) |
| Shift | Nitro |
| C | Camera (chase, far, hood) |
| R | Reset to road |
| T | Time of day (night, dusk, day) |
| M | Mute |
| Esc / P | Pause |

Touch buttons show on small screens.

## Area

Area 1 is 36.9 km²: East Providence clipped at lat 41.8585 in the north
(EP Lanes, Chelo's Rumford), the Seekonk / Providence River on the west
(both bridges cut at mid-river), the Wampanoag Trail and the EP / Seekonk
line on the east, and Riverside plus a Barrington slice along Federal Road
to Federal Rd × Massasoit Ave in the south.

## v1 scope

Free roam, traffic, 3 cars, drift scoring, time of day, procedural audio,
keyboard and touch controls, minimap, speedometer, pause menu.
No cops and no race events. Buildings are OSM footprints only.

## Layout

- `index.html`, `style.css` – page shell and menus
- `js/` – game modules (world, car, traffic, minimap, audio, main)
- `vendor/three/` – three.js r185 (MIT)
- `game-data/` – built world data (`tools/build_area1.py` output)
- `tools/` – boundary and data builders, map renderer, test helper
- `planning/` – boundary JSON, area plan, map sheets
- `data/` – raw OSM pulls

## Rebuild data

```
python3 tools/build_boundary.py
python3 tools/build_area1.py
```

Map data © OpenStreetMap contributors (ODbL).
