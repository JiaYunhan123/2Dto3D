import os
from docx import Document
from docx.shared import Pt, Cm, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, "assets", "screenshots")
OUT = os.path.join(BASE, "report.docx")

# Monochrome report: all text is pure black, screenshots stay in colour.
BLACK = RGBColor(0x00, 0x00, 0x00)
ROSE = BLACK
INK = BLACK
GREY = BLACK

doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21.0); sec.page_height = Cm(29.7)
sec.left_margin = Cm(2.2); sec.right_margin = Cm(2.2)
sec.top_margin = Cm(2.0); sec.bottom_margin = Cm(1.9)

normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(10.5)
normal.font.color.rgb = INK
normal.paragraph_format.space_after = Pt(4)
normal.paragraph_format.line_spacing = 1.12
normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")

for name, size in (("Title", 30), ("Heading 1", 16), ("Heading 2", 12.5)):
    st = doc.styles[name]
    st.font.name = "Calibri"
    st.font.size = Pt(size)
    st.font.color.rgb = BLACK
    st.font.bold = True
    st.paragraph_format.space_before = Pt(10 if name != "Title" else 0)
    st.paragraph_format.space_after = Pt(5)
    st._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")

def p(text, style=None, size=None, bold=False, italic=False, color=None,
      align=None, after=4, before=0):
    par = doc.add_paragraph(style=style)
    run = par.add_run(text)
    if size: run.font.size = Pt(size)
    run.bold = bold; run.italic = italic
    if color: run.font.color.rgb = color
    if align is not None: par.alignment = align
    par.paragraph_format.space_after = Pt(after)
    par.paragraph_format.space_before = Pt(before)
    return par

def bullets(items):
    for it in items:
        par = doc.add_paragraph(style="List Bullet")
        par.paragraph_format.space_after = Pt(2)
        r = par.add_run(it); r.font.size = Pt(10.2)

def caption(text):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_after = Pt(7)
    r = par.add_run(text)
    r.italic = True; r.font.size = Pt(8.5); r.font.color.rgb = GREY

def figure(name, width, cap):
    path = os.path.join(SHOTS, name)
    par = doc.add_paragraph(); par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_after = Pt(2)
    par.paragraph_format.keep_with_next = True
    par.add_run().add_picture(path, width=Inches(width))
    caption(cap)

def figure_pair(left, right, cap):
    t = doc.add_table(rows=1, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    tbl = t._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:val"), "nil")
        borders.append(el)
    tblPr.append(borders)
    for cell, name in zip(t.rows[0].cells, (left, right)):
        cell.width = Inches(3.05)
        par = cell.paragraphs[0]
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.space_after = Pt(0)
        par.add_run().add_picture(os.path.join(SHOTS, name), width=Inches(2.95))
    caption(cap)

def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hexcolor)
    tcPr.append(shd)

def table(headers, rows, widths, font=9, header_fill="D9D9D9"):
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = "Table Grid"
    # Explicit black rules keep the table monochrome in Word and in print.
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:val"), "single"); el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0"); el.set(qn("w:color"), "000000")
        borders.append(el)
    t._tbl.tblPr.append(borders)
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        par = hdr[i].paragraphs[0]
        r = par.add_run(h); r.bold = True; r.font.size = Pt(font)
        r.font.color.rgb = BLACK
        shade(hdr[i], header_fill)
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            par = cells[i].paragraphs[0]
            r = par.add_run(str(val)); r.font.size = Pt(font)
    for row in t.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t

# ---------------------------------------------------------------- cover
p("GEIAL31L-B2a  ·  2D to 3D Graphics Project", size=9, color=GREY,
  align=WD_ALIGN_PARAGRAPH.CENTER, before=20, after=8)
p("ROSE RIBBON", style="Title", size=34, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
p("Worm's Garden Adventure 3D", size=17, italic=True, color=ROSE,
  align=WD_ALIGN_PARAGRAPH.CENTER, after=12)
p("A hand-written per-pixel software renderer in NumPy and Pygame",
  size=10.5, color=GREY, align=WD_ALIGN_PARAGRAPH.CENTER, after=26)

figure("ev_start.png", 6.0,
       "Figure 1. Direct launch into Level I. There is no title or instruction screen: the live maze, HUD and start arbour are on screen immediately.")

p("Student: Jia Yunhan          Neptun code: V0NRZX", size=10.5,
  align=WD_ALIGN_PARAGRAPH.CENTER, before=10, after=2)
p("Submission: source code, README, report, screenshots and measured performance",
  size=9.5, color=GREY, align=WD_ALIGN_PARAGRAPH.CENTER)

doc.add_page_break()

# ---------------------------------------------------------------- intro
p("1. Overview", style="Heading 1")
p("This project converts the supplied 2D maze game Worm's Garden Adventure into a "
  "fully playable 3D game. The 2D grid, entities and scoring are preserved: a worm "
  "collects four apples, avoids water hazards and patrolling birds, and reaches a "
  "far gate that is always visible but sealed until every apple is taken. The "
  "presentation is rebuilt as a maiden-castle storybook in three "
  "acts: a rose-marble cloister, a starlit clocktower and a sugared mirror lake.")
p("No 3D engine is used. The world is transformed, clipped, projected, "
  "rasterised, depth-tested, textured, lit and fogged by code written for this "
  "assignment. The default renderer is the per-pixel z-buffer; there is no "
  "painter's-algorithm fallback hidden behind a key. F1 and F3 exist only to "
  "show the wireframe and the depth buffer as evidence.")
p("The art brief asked for a maiden-castle mood, no grass, only maze inside the "
  "view, and no large empty ground outside. Four seven-metre curtain walls, a "
  "ceiling and distance fog enclose every camera, including the god view. All "
  "textures and sprites are generated procedurally with Pillow; there are no "
  "downloaded image assets.")

p("1.1 What was converted from 2D", style="Heading 2")
table(["2D source", "3D implementation"],
      [["17 x 11 cell grid", "17 x 11 maze merged into capped 3D wall runs on a metre grid"],
       ["ball / worm token", "five animated billboard body segments plus a head, hidden in first person"],
       ["apples", "four bobbing 3D sprites per level; gold apple has an additive halo"],
       ["water holes", "nine shallow puddles whose texture UVs ripple in the rasteriser"],
       ["birds", "corridor patrols with a three-frame wing animation and contact reset"],
       ["start / finish", "a low pink rose arbour wreathed in blooms, and a tall gold star gate with towers, crown spikes, crest and beacon"],
       ["score, timer, reset", "persistent score, count-up timer, R restart, per-level bonus"],
       ["maze walls", "solid collision boxes with circle-vs-AABB sliding response"]],
      [5.2, 11.2])

p("Table 1. Mapping between the source 2D game and the 3D build.")

p("2. Technical implementation", style="Heading 1")
p("2.1 World and geometry", style="Heading 2")
p("Each level is generated by an iterative depth-first search on a 17 x 11 grid "
  "(187 cells), with a low rate of extra wall openings so the garden stays compact "
  "and has fewer forks than the earlier 21 x 13 build. The maze is merged into "
  "wall runs: north and west edges of every cell plus the east and south boundary. "
  "Each run is two long side quads with a gold top, and every exposed run end gets "
  "a cap quad, so a corner or doorway shows stone rather than the thin interior of "
  "a wall. Start and finish are fixed at the horizontal middle of the west and east "
  "edges, matching the source layout.")
p("One world unit is one maze cell. A face stores its centre, normal, half-width, "
  "half-height, atlas tile, flags, UV repeat and tint. Walls, floor, ceiling, "
  "windows, sconces, gates, puddles, creatures and particles all become the same "
  "kind of face and therefore obey the same transform and depth test. There is no "
  "2D overlay that could paint a creature through a wall.")
p("2.2 Transforms, projection and clipping", style="Heading 2")
p("game/math3d.py implements column-vector 4x4 translation, rotation about each "
  "axis and scaling, along with point and direction transforms. The camera matrix "
  "is built from an orthonormal basis and eye position; every face is taken to "
  "camera space, clipped against the near plane, projected, then split into "
  "triangles. Perspective projection uses a focal length derived from the vertical "
  "field of view; orthographic projection uses a fixed world-to-pixel scale. The "
  "near-plane clipper interpolates UVs and depth for partially visible polygons, "
  "so walking into a wall does not pop the whole wall out of existence.")
p("2.3 Cameras", style="Heading 2")
p("Three rigs share the same yaw and pitch. First person sits 0.52 m above the "
  "worm with a subtle head bob. Third person is a high chase rig: a 2D raycast "
  "shortens a 1.35 m boom before the camera can enter a wall, and the rig rises as "
  "the boom shortens. A one-cell corridor therefore becomes a behind-and-above "
  "view instead of a camera inside the stone. God view ignores the boom, rises "
  "5.4 m along the view direction, clamps inside the maze footprint and hides the "
  "ceiling. P toggles perspective and orthographic at any time.")

# ---------------------------------------------------------------- rendering
p("2.4 Visibility and the z-buffer", style="Heading 2")
p("game/raster.py is the core of the project. For each triangle it computes "
  "screen-space edge functions over the bounding box, perspective-correct inverse "
  "depth, a coverage mask and a per-pixel depth test against a float32 z-buffer. "
  "Only pixels that survive both coverage and depth are shaded; texture fetch, "
  "lambert lighting and fog are evaluated on that surviving set. This matters in "
  "Python: a naive full-bounding-box shade would multiply the cost by the "
  "overdraw factor.")
p("Faces are back-face culled in screen space, except for billboards and double-"
  "sided sprites. The floor and ceiling are single large quads with repeated UVs, "
  "and the walls are submitted before them so the depth test rejects most floor "
  "and ceiling pixels early. Wall-run ends are explicitly capped; this closes the "
  "last see-through gap at free-standing corners and doorway jambs. Animated water adds a two-dimensional sine "
  "displacement to the texture coordinates before sampling. Alpha sprites and "
  "additive glows are drawn after opaque geometry without writing depth, which "
  "keeps the z-buffer clean for the next opaque pass.")
figure("ev_wireframe.png", 5.7,
       "Figure 2. F1 wireframe. Every visible wall, the floor grid and the props are the same triangulated geometry that the textured pass consumes.")
figure("ev_depth.png", 5.7,
       "Figure 3. F3 depth buffer, auto-ranged and posterised. Near surfaces are dark, far surfaces light; occlusion is resolved per pixel, not by draw order.")

p("2.5 Lighting and procedural textures", style="Heading 2")
p("Each face receives ambient plus a Lambert diffuse term from the level's light "
  "direction. The clocktower uses a slightly cooler ambient so its brass trim and "
  "blue glass stay distinct against pale blue and ivory marble. Distance fog is quadratic in depth and "
  "tinted with the level's fog colour; it hides the draw-distance cut and supports "
  "the enclosed, hazy castle mood. Billboard sprites receive a fixed brightness so "
  "the worm and birds stay readable in dim corridors.")
p("game/art.py builds a 1024 x 1024 RGBA atlas as an 8 x 8 grid of 128 px tiles "
  "using Pillow primitives only: marble veins, rose and star bosses, a plain "
  "pink/ivory square-tile checker for Level I, four-tone pastel tile floors for "
  "Levels II and III, vault lines, stained-glass windows, gold trim, "
  "water, banners, the crowned bird frames, petals and glows. The atlas is cached "
  "per theme under assets/, so the first launch pays the generation cost and later "
  "launches load a PNG.")
p("2.6 Gameplay, animation and rules", style="Heading 2")
p("Mouse movement rotates yaw through a full 360 degrees and pitch within 88 "
  "degrees; the camera is the only view controller. W A S D is camera-relative: "
  "W/S move along the current flat view direction, A/D strafe to the view's "
  "left/right. The worm turns to face travel, but its own yaw never feeds back "
  "into the basis, so a turn of the worm cannot bend the path; only turning the "
  "view changes the direction. There is no "
  "grass plane: the floor is a tiled interior, and the horizon is closed by walls, "
  "ceiling and fog. Movement runs at 1.32 m/s with a stamina-limited sprint. "
  "Collision treats the player as a 0.18 m circle and pushes it out of every wall "
  "box twice per step, which produces sliding along walls without tunnelling. Jump "
  "uses real vertical velocity and gravity, peaking around 0.24-0.26 m: high enough "
  "to clear the water reset threshold, far too low to clear a 1.09 m wall.")
p("Apples are collected within 0.24 m when the player is near the ground. A puddle "
  "resets the run only when the player is on the ground (y < 0.11), so a jump over "
  "it is safe. Puddles are deliberately small (0.15-0.19 m radius) and can also be "
  "skirted at the edge of a corridor. Birds move cell-to-cell along open corridors and reset the player on "
  "contact. The finish portal is always visible, but it reports locked until all "
  "four apples are taken; only then does it fire the level-clear state and the 250 "
  "point bonus. The apples are three silver (50 each) and one gold (100).")
p("The worm is a lavender ribbon worm: five billboard segments with a travelling "
  "sine wave plus a small round head, deliberately coloured so it reads against "
  "rose, powder-blue and mint walls. The birds cycle three wing frames; apples bob and the gold apple carries an "
  "additive halo. The required 3D particle effect is a burst of 30 textured "
  "particles (12 additive glows, 18 petals) with gravity, damping and a floor "
  "bounce. Left click or F fires it; F7 switches between a reticle ray and a fixed "
  "front point.")
p("2.7 Three levels", style="Heading 2")
table(["Level", "Palette and mood", "Content"],
      [["I Rose Cloister", "pale rose marble, gold veins, rose bosses, pink and ivory square tiles", "2 birds, 9 puddles, 4 apples"],
       ["II Starlit Clocktower", "powder-blue and ivory marble, brass trim, constellation bosses, pastel tile", "3 birds, 9 puddles, 4 apples"],
       ["III Sugared Mirror Lake", "mint and lilac, pearl light, four-tone pastel tile", "4 birds, 9 puddles, 4 apples"]],
      [4.0, 8.0, 4.6])
p("Table 2. The three themed levels. Each has its own procedural maze, palette, "
  "floor pattern, ceiling, glass and fog colour.")

# ---------------------------------------------------------------- extensions
doc.add_page_break()
p("3. Part B: original extensions", style="Heading 1")
p("The brief requires two original features beyond Part A, at least one of them "
  "graphics or image processing, plus before/after evidence. Both extensions below "
  "are integrated into normal play, not hidden demos.")

p("3.1 Extension 1 (graphics): animated water ripples in the rasteriser", style="Heading 2")
p("The base project could have used a static puddle sprite. Instead, water is a "
  "flag on a textured face. Inside the per-pixel rasteriser, before the atlas is "
  "sampled, the interpolated UVs of water pixels are displaced by two crossed sine "
  "waves:")
p("s' = s + 0.018 · sin(10 t + 2.2 · time)        t' = t + 0.018 · sin(13 s − 1.7 · time)",
  size=9.5, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER)
p("This is a per-pixel image-space distortion of the water texture, not a scrolling "
  "sprite: the ripple bends the painted concentric rings and highlights in the "
  "atlas, so the highlight pattern changes shape rather than merely sliding. The "
  "displacement is applied only to pixels that already passed the z-test, so it "
  "costs two sine evaluations on the small screen area covered by puddles and does "
  "not change the visibility solution. F6 freezes the time term for an honest A/B "
  "comparison; the two frames below use the same camera and the same scene time.")
figure_pair("ev_water_off.png", "ev_water_on.png","Figure 4. Left: F6 off, static water UVs. Right: F6 on, the same puddle with the ripple displacement. The white ring highlights bend and the inner pattern shifts; geometry and camera are identical.")

p("3.2 Extension 2 (interaction): reticle-ray particle placement", style="Heading 2")
p("Part A already requires one 3D particle effect, so the extension is not the "
  "existence of particles. It is the aiming and response system around them. With "
  "F7 set to RAY (the default), a left click casts a 2D DDA ray from the camera "
  "through the reticle, finds the first wall cell or the floor intersection within "
  "8 m, pulls the hit point slightly off the wall, and spawns the petal burst "
  "there. The burst is real 3D geometry: each particle has a world position, "
  "velocity, gravity, damping and a floor bounce, so petals fall and settle on the "
  "floor instead of playing a screen-space animation. If the hit lands in a puddle, "
  "an additional flat ring of sparks is emitted at water level.")
p("This makes the particle effect a spatial tool: the player can decorate a wall, "
  "drop petals on the far side of a puddle, or aim down a corridor. Switching F7 to "
  "FRONT restores a simple forward burst for comparison. The feature is entirely "
  "original code in game/app.py (fire, _aim_point) and game/particles.py.")
figure("ev_particles.png", 5.4,
       "Figure 5. A reticle-ray firework in a corridor. The burst is depth-tested against the walls like any other 3D object.")

p("4. Evidence and evaluation", style="Heading 1")
p("4.1 Camera presets and perspective/orthographic", style="Heading 2")
p("The three required camera presets are shown below from the same corridor. The "
  "first-person view is the play view; the third-person view exposes the worm; the "
  "god view hides the ceiling and shows the maze plan. P switches projection at "
  "any time, and the orthographic view is used as a plan-like debugging aid.")
figure_pair("ev_first.png", "ev_third.png","Figure 6. First person (left) and third person (right) at the same position. The third-person boom pulls in near walls instead of clipping through them.")
figure("ev_god.png", 5.5,
       "Figure 7. God view. The ceiling is removed for this mode only; curtain walls still enclose the maze so no empty exterior ground is visible.")

p("4.2 Three level styles", style="Heading 2")
figure_pair("ev_level_star.png", "ev_level_candy.png","Figure 8. Starlit Clocktower (left) and Sugared Mirror Lake (right). Each level changes walls, floor, ceiling, glass, fog and light, not just a tint.")
p("The two ends of every level are deliberately different silhouettes rather than "
  "the same gate with a different label. The start is a low pink rose arbour: "
  "garlanded gold lintel, climbing blooms and fallen petals. The finish is a tall "
  "gold star gate with tiered towers, a crown of spikes, twin lanterns and a beacon "
  "that rises above the 1.09 m walls, so it can be recognised from a neighbouring "
  "corridor before the player reaches it.")
figure_pair("ev_start_gate.png", "ev_finish_gate.png",
       "Figure 9. Start (left) and finish (right). Low, pink and floral versus tall, gold and star-crowned: the two landmarks read differently at a glance.")

p("4.3 Performance", style="Heading 2")
p("Performance was measured on the full game loop, not the rasteriser alone: input, "
  "physics, world update, z-buffer, Pygame surface creation, smoothscale, HUD and "
  "flip. The window is 1120 x 700; the internal framebuffer is rendered at a fixed "
  "1.6 aspect and upscaled with letterboxing. Measurements use SDL's dummy video "
  "driver for repeatability, with 20 warm-up and 80 timed frames.")
table(["Internal render", "Camera", "Median ms", "p95 ms", "Median FPS"],
      [["640 x 400", "first", "82.4", "91.6", "12.1"],
       ["576 x 360", "first", "69.4", "79.1", "14.4"],
       ["512 x 320", "first", "55.8", "67.6", "17.9"],
       ["480 x 300", "first", "47.7", "52.3", "21.0"],
       ["448 x 280", "first", "42.4", "49.5", "23.6"],
       ["384 x 240", "first", "35.1", "38.8", "28.5"],
       ["360 x 225 (default)", "first", "32.7", "39.8", "30.6"],
       ["360 x 225", "third", "24.7", "26.9", "40.5"],
       ["360 x 225", "god", "45.1", "53.1", "22.2"]],
      [5.0, 3.0, 3.0, 2.8, 3.0])
p("Table 3. Full-loop performance. A separate real-window run at the default "
  "resolution measured 26.8 FPS median (37.3 ms). First person, third person and the "
  "god overview are all at or above 20 FPS at 360 x 225; F5 selects 384 x 240, "
  "higher-quality modes for sharper images on faster hardware.")
p("The honest cost is resolution. A pure-Python per-pixel loop cannot shade a "
  "1120 x 700 framebuffer at 20 FPS on this CPU, so the game renders 81,000 "
  "internal pixels (360 x 225) and upscales. The stylised flat-colour art hides "
  "this better than a photographic texture would, but edges are visibly softer "
  "than native. The report does not claim native-resolution rendering. The next "
  "step up, 384 x 240, measured 20.7 FPS in the god view, only 3 percent over the "
  "line; 360 x 225 was chosen to keep real headroom in every camera. This is the "
  "main trade-off of the project.")

p("4.4 Resize and orthographic projection", style="Heading 2")
figure_pair("ev_resize_960x600.png", "ev_ortho.png",
       "Figure 10. Left: the window resized to 960x600; the 1.6 render is letterboxed, so the aspect never stretches. Right: P toggles orthographic projection, shown from the god camera as a plan-like view.")

p("5. Testing", style="Heading 1")
p("tools/test_mechanics.py is a headless test suite that drives the real Game and "
  "World objects. The current build passes all checks:")
bullets([
  "Eight-direction wall march: 0 penetrations; diagonal contact slides 0.62 m along the free axis instead of sticking.",
  "W A S D is camera-relative: at an East+South junction W went east with an east view and south after a 90-degree view turn, D strafed south, and A strafed east, with the worm's yaw set opposite the view to prove it is ignored.",
  "Jump peaks at 0.24 m, lands grounded, and does not lift the player over a wall.",
  "Puddle contact on the ground resets to the start; jumping over the same puddle does not.",
  "Bird contact resets; apple pickup awards 50 (silver) or 100 (gold).",
  "The finish portal is always visible but locked before all apples; touching it early does not complete the level, and all four apples then clear it.",
  "R restores state, level, score, timer and particles; each level has 4 apples, 9 puddles and 2/3/4 birds.",
  "All three cameras produce valid eyes; orthographic draw succeeds; one firework creates 30 particles.",
])
p("The reported numbers in this report come from these tests, assets/performance.md "
  "and the captured frames, not from visual estimates.")

p("6. Limitations and future work", style="Heading 1")
p("The largest limitation is CPU rasterisation cost, which forces the internal "
  "resolution down. A tiled or scanline rasteriser with a compiled inner loop, or "
  "caching the static scene into a pre-projected display list, could raise the "
  "resolution. The three levels are layout-plus-skin variants rather than three "
  "different games. Water is a visual and hazard system, not a fluid simulation. "
  "Finally, the project has no audio; the brief did not require it, and adding it "
  "would not improve the graphics mark.")
p("Future work would prioritise, in order: (1) a faster rasteriser or optional "
  "native extension to reach 640 x 400 at 20+ FPS; (2) more maze-specific props "
  "such as arches and balconies; (3) a short in-game tutorial card; (4) sound.")

p("7. Deliverables and file map", style="Heading 1")
table(["Path", "Contents"],
      [["main.py", "entry point; prefers the installed pygame, with vendor/ as a fallback"],
       ["game/math3d.py", "4x4 transforms, camera basis, projection, near clipping"],
       ["game/maze.py", "procedural 17 x 11 maze and wall runs"],
       ["game/raster.py", "textured per-pixel z-buffer, water UV ripples, depth view"],
       ["game/art.py", "Pillow atlas: three themes, creatures, props, particles"],
       ["game/world.py", "level build, collision, apples, puddles, birds, gates"],
       ["game/camera.py", "first, third and god rigs"],
       ["game/particles.py", "30-particle petal/glow system with gravity and bounce"],
       ["game/app.py", "window, input, HUD, states, aiming ray, benchmark"],
       ["tools/", "mechanics tests, benchmark, evidence renderer, gallery"],
       ["assets/screenshots/", "all figures in this report"],
       ["assets/performance.md", "measured performance table"]],
      [5.2, 11.2])
p("Table 4. Source layout. All art is generated by game/art.py; there are no "
  "third-party image assets.")
p("Run with:  python main.py        (pygame 2.6.1; Python 3.12 recommended)")
p("Tests:     python tools/test_mechanics.py")
p("Evidence:  python tools/evidence.py        (headless, rewrites assets/screenshots)")
p("Benchmark: python tools/bench.py            (rewrites assets/performance.md)")

# ---------------------------------------------------------------- Chinese reading notes
CN_NOTES = [
    ("This project converts the supplied",
     "本项目把原 2D 迷宫改造成可玩的 3D 游戏：保留 17×11 网格、四苹果、水坑、鸟、计时和终点规则，并做成三幕少女城堡场景。"),
    ("No 3D engine is used",
     "整个 3D 管线均为手写：矩阵变换、近平面裁剪、透视/正交投影、逐像素光栅化、深度测试、纹理、光照和雾；默认渲染器就是 z-buffer。"),
    ("The art brief asked",
     "美术约束是少女城堡、无草地、视野内只有迷宫；七米高围墙、天花板和距离雾封住外部空地，所有贴图由 Pillow 程序生成。"),
    ("Each level is generated",
     "关卡由 17×11 的 DFS 迷宫生成，墙体合并为带端盖的墙段，避免从端头看到墙内部；起点和终点固定在西/东两侧中间。"),
    ("One world unit is one maze cell",
     "一个世界单位等于一格；墙、地板、天花板、窗、水坑、角色和粒子共用同一种面结构，因此走同一套变换和深度测试，不会穿墙。"),
    ("game/math3d.py implements",
     "math3d 实现列向量 4×4 平移/旋转/缩放与相机矩阵；每个面先转到相机空间，做近平面裁剪，再投影并拆成三角形。"),
    ("Three rigs share the same yaw",
     "三种相机共用 yaw/pitch：第一人称有轻微头部起伏，第三人称在窄走廊自动升高，上帝视角抬高 5.4 米并隐藏天花板；P 切换投影。"),
    ("game/raster.py is the core",
     "raster.py 对每个三角形计算边函数、透视校正倒数深度和覆盖掩码，只对通过深度测试的像素做纹理、光照和雾，避免全包围盒着色。"),
    ("Faces are back-face culled",
     "实体面做背面剔除，公告板和精灵双面；墙先于地板/天花板绘制以减少 overdraw，墙段端头封口；水面 UV 加正弦扰动，透明和发光最后画且不写深度。"),
    ("Each face receives ambient",
     "每面使用环境光加 Lambert 漫反射；钟楼用偏冷环境光；距离雾按深度平方衰减并染成关卡雾色；公告板固定亮度，保证虫子和鸟在暗走廊可读。"),
    ("game/art.py builds a 1024",
     "art.py 用 Pillow 生成 1024×1024、64 个 128px 图块的图集：大理石、玫瑰/星纹、纯色地砖、彩窗、金边、水、旗帜、鸟、花瓣和光晕，并按主题缓存。"),
    ("Mouse movement rotates yaw",
     "鼠标控制 360° yaw 和 ±88° pitch；WASD 相对当前视角，虫子朝向不参与移动基；玩家是 0.18m 圆，每步两次推出墙盒，可贴墙滑动不穿墙。"),
    ("Apples are collected within",
     "跳跃峰值约 0.24m，能越过水坑但过不了 1.09m 墙；苹果在近地面 0.24m 内拾取；水坑只在地面 y<0.11 时重置；终点四苹果集齐才解锁。"),
    ("The worm is a lavender",
     "虫子是淡紫色缎带虫：五个公告板身体段加圆头，用行波摆动；鸟三帧扇翅；左键/F 发射 30 个带重力、阻尼和地面反弹的 3D 粒子。"),
    ("Table 1. Mapping",
     "这张表把原 2D 的网格、球、苹果、水坑、鸟、起终点、分数和墙体逐项对应到 3D 实现。"),
    ("Table 2. The three themed",
     "三关分别是玫瑰回廊、星辉钟楼、糖霜镜湖，各有独立迷宫、浅色配色、地砖、天花板、彩窗和雾色。"),
    ("The brief requires two original",
     "Part B 要求两个原创扩展，至少一个属于图形/图像处理，并给出 before/after 证据；两个扩展都集成在正常游玩里，不是隐藏演示。"),
    ("The base project could have",
     "第一个扩展把水做成带标记的纹理面，在逐像素采样前用两组交叉正弦扰动 UV，属于图像空间扭曲，而不是滚动精灵。"),
    ("s' = s + 0.018",
     "公式含义：用两组正弦分别沿 s 和 t 方向扰动水面纹理坐标，形成交叉波纹。"),
    ("This is a per-pixel image-space",
     "扰动只作用于已通过 z-test 的水面像素，开销仅限水坑覆盖的小区域；F6 冻结时间项，可在同机位做静态/动态 A/B 对比。"),
    ("Part A already requires",
     "第二个扩展是把粒子变成空间工具：左键从相机经准星发 DDA 射线，8m 内命中墙或地板，在命中点稍前生成 3D 花瓣爆发。"),
    ("This makes the particle effect",
     "每个粒子都有世界坐标、速度、重力、阻尼和地面反弹；命中水坑时额外生成水面火花；F7 切回 FRONT 可做前向爆发对比。"),
    ("The three required camera",
     "三种相机在同一走廊对比：第一人称用于游玩，第三人称展示虫子，上帝视角隐藏天花板看迷宫平面；P 随时切换正交/透视。"),
    ("The two ends of every level",
     "每关起点和终点轮廓不同：起点是低矮粉色玫瑰拱门，终点是高大金色星门，带层塔、尖冠、双灯和高于 1.09m 墙的信标。"),
    ("Performance was measured",
     "性能测的是完整循环：输入、物理、世界更新、z-buffer、Pygame 表面、缩放、HUD 和 flip；窗口 1120×700，内部固定 1.6 比例。"),
    ("Table 3. Full-loop",
     "默认 360×225 下第一/第三/上帝视角约 30.6/40.5/22.2 FPS；真实窗口默认约 26.8 FPS，三种视角都在 20 FPS 以上。"),
    ("The honest cost is resolution",
     "最大代价是分辨率：纯 Python 逐像素无法在 1120×700 下达到 20 FPS，所以内部只渲染 81,000 像素再放大；384×240 上帝视角仅 20.7 FPS，故默认 360×225。"),
    ("tools/test_mechanics.py is a headless",
     "test_mechanics.py 是无头测试，直接驱动真实 Game/World；当前构建全部通过。"),
    ("All three cameras produce valid",
     "测试覆盖：八方向贴墙 0 穿墙、斜向滑动 0.62m、WASD 相对视角、跳跃 0.24m、水坑仅地面重置、鸟/苹果/终点/重置、三相机/正交/30 粒子。"),
    ("The reported numbers in this report",
     "报告中的数字来自这些测试、assets/performance.md 和实际截图，不是目测估计。"),
    ("The largest limitation is CPU",
     "主要限制是 CPU 光栅化成本，迫使内部分辨率降低；三关是布局+皮肤变体，水不是流体模拟，项目没有音频。"),
    ("Future work would prioritise",
     "未来按优先级：更快的软件光栅化或原生扩展上 640×400、更多迷宫道具、游戏内教程、音效。"),
    ("Table 4. Source layout",
     "文件表说明入口、变换、迷宫、光栅、美术、世界、相机、粒子、UI、测试工具、截图和性能表的位置。"),
    ("Run with:  python main.py",
     "运行 python main.py；测试 tools/test_mechanics.py；重写截图 tools/evidence.py；重写性能表 tools/bench.py。"),
    ("Figure 1. Direct launch",
     "图 1：启动后直接进入第一关，没有标题页；画面里同时有迷宫、HUD 和起点玫瑰拱门。"),
    ("Figure 2. F1 wireframe",
     "图 2：F1 线框；可见的墙、地板网格和道具都是纹理通道使用的同一批三角形。"),
    ("Figure 3. F3 depth buffer",
     "图 3：F3 深度缓冲，近处暗、远处亮；遮挡由逐像素深度决定，不依赖绘制顺序。"),
    ("Figure 4. Left: F6 off",
     "图 4：左为 F6 关闭的静态水面，右为开启后的波纹；同一机位、同一场景时间，高光与内部图案发生形变。"),
    ("Figure 5. A reticle-ray",
     "图 5：走廊里用准星射线放置的粒子爆发，粒子和墙一样参与深度测试。"),
    ("Figure 6. First person",
     "图 6：同一位置的第一人称与第三人称；第三人称在近墙处自动收短，不会穿墙。"),
    ("Figure 7. God view",
     "图 7：上帝视角；只在该模式隐藏天花板，四周幕墙仍把迷宫围住，看不到外部空地。"),
    ("Figure 8. Starlit Clocktower",
     "图 8：星辉钟楼与糖霜镜湖；每关的墙、地板、天花板、彩窗、雾和光都不同，不只是换色。"),
    ("Figure 9. Start (left)",
     "图 9：起点与终点；低矮粉色花门对比高大金色星门，隔着走廊也能一眼区分。"),
    ("Figure 10. Left: the window",
     "图 10：窗口改为 960×600 时按 1.6 比例加黑边，不拉伸；右侧是 P 切换的正交平面视图。"),
]


def add_cn_after(par, text):
    new = doc.add_paragraph()
    new.paragraph_format.space_before = Pt(1)
    new.paragraph_format.space_after = Pt(3)
    new.paragraph_format.line_spacing = 1.0
    new.paragraph_format.left_indent = Cm(0.28)
    r1 = new.add_run("中文简述：")
    r1.bold = True; r1.font.size = Pt(8.8); r1.font.color.rgb = BLACK
    r2 = new.add_run(text)
    r2.font.size = Pt(8.8); r2.font.color.rgb = BLACK
    for run in (r1, r2):
        run.font.name = "Microsoft YaHei"
        run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    par._p.addnext(new._p)


def insert_cn_notes():
    for par in list(doc.paragraphs):
        txt = par.text.strip()
        if not txt:
            continue
        for prefix, note in CN_NOTES:
            if txt.startswith(prefix):
                add_cn_after(par, note)
                break


def force_black_text():
    for par in doc.paragraphs:
        for run in par.runs:
            run.font.color.rgb = BLACK
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for par in cell.paragraphs:
                    for run in par.runs:
                        run.font.color.rgb = BLACK


insert_cn_notes()
force_black_text()

doc.core_properties.title = "Rose Ribbon — Worm's Garden Adventure 3D"
doc.core_properties.author = "Jia Yunhan"
doc.core_properties.subject = "GEIAL31L-B2a 2D to 3D graphics project"
doc.save(OUT)
print("wrote", OUT, os.path.getsize(OUT))
