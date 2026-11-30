# Rose Ribbon — Worm's Garden Adventure 3D

A 2D-to-3D conversion of the supplied *Worm's Garden Adventure* game, built for
**GEIAL31L-B2a**. The whole world is rendered by a hand-written, per-pixel
z-buffered software rasterizer (NumPy) and drawn with Pygame. No OpenGL, no 3D
engine, no image assets: every texture and sprite is generated with Pillow.

The art direction is a "maiden-castle" storybook: rose marble cloisters, a
starlit clocktower and a sugared mirror lake. There is no grass and no open
ground outside the maze — tall curtain walls close every sightline. The game
opens directly into Level I; there is no title screen or menu.

## Quick start (Windows)

```bat
pip install pygame==2.6.1 pillow numpy
python main.py
```

Python 3.11 or 3.12 works. `main.py` uses an installed pygame first; if it is
missing it falls back to the CPython 3.12 copy bundled in `vendor/`. On other
Python versions install pygame with pip before running.
The first run builds and caches the texture atlases in `assets/` (a few
seconds); later runs reuse them.

## Controls

| Key | Action |
|---|---|
| W A S D | camera-relative movement: W/S go into/out of the current view, A/D strafe to the view's left/right; turning the worm never changes the keys |
| Mouse | look / turn (drag right looks right, 360° yaw, 88° pitch) |
| Left mouse button or F | rose-petal firework (the required 3D particle effect) |
| Space | jump (clears a puddle; does not clear a wall) |
| Shift | sprint (limited stamina) |
| 1 / 2 / 3 | first person / third person / god view |
| P | perspective / orthographic projection |
| F1 | wireframe overlay |
| F3 | depth-buffer visualisation |
| F5 | internal render quality (640x400 / 576x360 / 512x320 / 480x300 / 448x280 / 384x240 / 360x225) |
| F6 | animated water ripples on/off (Part B before/after) |
| F7 | firework aim: reticle ray / fixed front point |
| F12 | save a screenshot to `assets/screenshots/` |
| Esc | pause; R restarts the run |

## Rules

- Four apples per level: three silver (50) and one gold (100).
- Collect all four apples to unseal the finish. The portal is always visible from
  the maze, but touching it early only shows how many apples are still missing.
- Nine small puddles per level. Stepping into one on the ground sends you back to
  the start; they can be skirted at the corridor edge or cleared with a jump.
- Castle birds patrol the corridors. Touching one sends you back to the start.
- The timer counts up, score persists across levels, R resets the run.
- Three levels with different procedural mazes and completely different skins:
  **I Rose Cloister**, **II Starlit Clocktower**, **III Sugared Mirror Lake**.
- Start and finish are deliberately opposite in silhouette: a low pink rose
  arbour wreathed in blossoms, and a tall gold star gate with towers, crown
  spikes and a beacon visible above the walls.
- All three gardens use pale castle palettes. Level I has a plain pink/ivory
  square-tile checker; levels II and III use four-tone pastel tile floors with
  no pictorial medallions.

## Technical summary

- 17x11 maze (187 cells), iterative DFS with a low extra-opening rate, so it
  reads as a compact castle garden with fewer forks than the earlier 21x13 build.
- Wall runs are merged into two side quads plus a gold top, with a cap quad on
  every exposed run end, so a corner or doorway never shows the wall interior.
- 4x4 translation/rotation/scale matrices; world -> camera -> near clip ->
  perspective or orthographic projection; per-pixel z-buffer with perspective
  correct UVs; back-face culling; per-face ambient + diffuse lighting; distance
  fog; alpha, additive and billboard passes.
- Three camera rigs: first person (head bob), third person (wall-aware boom with
  an overhead fallback in one-cell corridors), god view (ceiling hidden).
- Worm = five animated billboard segments + head; birds = three-frame wing
  animation; apples bob; puddles have an animated ripple displacement in the
  rasterizer.
- Fixed internal framebuffer (default 360x225, 1.6 aspect) is nearest-rendered
  then smooth-scaled and letterboxed into a resizable 1120x700 window.

## Measured performance

Full game loop, 1120x700 window, headless SDL, 20 warm-up + 80 timed frames:

| internal | camera | median ms | median FPS |
|---|---|---|---|
| 640x400 | first | 82.4 | 12.1 |
| 576x360 | first | 69.4 | 14.4 |
| 512x320 | first | 55.8 | 17.9 |
| 480x300 | first | 47.7 | 21.0 |
| 448x280 | first | 42.4 | 23.6 |
| 384x240 | first | 35.1 | 28.5 |
| **360x225** | **first** | **32.7** | **30.6** |
| 360x225 | third | 24.7 | 40.5 |
| 360x225 | god | 45.1 | 22.2 |

A real-window run at the default (`python tools/bench_real.py`) measured **26.8 FPS**
median (37.3 ms). First, third and god views are all at or above 20 FPS at the
default 360x225; F5 selects 384x240, 448x280 or higher for sharper images on
faster machines. See `assets/performance.md` and `tools/bench.py`.

## Project layout

```
main.py                 entry point (adds vendor/ and workspace to sys.path)
game/math3d.py          4x4 transforms, projection, near clipping
game/maze.py            procedural 17x11 maze and wall runs
game/raster.py          textured per-pixel z-buffer rasterizer
game/art.py             Pillow procedural texture atlas (3 themes)
game/world.py           level construction, collision, hazards, entities
game/camera.py          first / third / god camera rigs
game/particles.py       3D petal/glow particle system
game/app.py             window, input, HUD, state machine, performance
tools/                  evidence, benchmark, mechanics tests, gallery
assets/screenshots/     final evidence frames
assets/performance.md   measured performance table
report.docx             6–10 page project report
```

## Tests and evidence

```bat
python tools/test_mechanics.py   :: collision, jump, hazards, apples, gate, cameras
python tools/bench.py            :: performance table
python tools/evidence.py         :: all evidence screenshots (headless)
```

Last results: **ALL MECHANICS TESTS PASSED**, 0 wall penetrations in an
eight-direction march, jump peak 0.24 m, water reset only when grounded, the
finish stays sealed until all four apples are collected, and 30 particles per firework.

## Notes and limitations

- Everything in the world (walls, floor, ceiling, props, creatures, particles)
  goes through the same z-buffer; there is no 2D-overlay occlusion shortcut.
- The internal resolution is a deliberate CPU-rasterizer trade-off. At
  640x400 the same scene runs at 14.0 FPS on the test machine. Pixel cost is
  documented in the report rather than hidden.
- The three levels are procedural variants of the same game rules; they are
  skins plus layout, not three different games.
- Assets are 100% generated at runtime by `game/art.py`; no third-party art.
