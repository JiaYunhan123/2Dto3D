"""World construction and gameplay entities for the three castle levels.

The 2D grid from game.maze is converted into real 3D geometry here: every
maze edge becomes a wall strip, the floor/ceiling are large textured quads,
and start/finish gardens, puddles, apples, birds and the ribbon worm are
placed in the same world units (1 unit = one maze cell).

All geometry is submitted to game.raster.Mesh, so it goes through the same
4x4 camera transform, near clipping, perspective/orthographic projection and
per-pixel z-buffer as everything else.
"""

from __future__ import annotations

import math
import random

import numpy as np

from . import math3d as m3
from .art import THEMES, build_atlas
from .maze import COLS, ROWS, START_CELL, FINISH_CELL, Maze
from .raster import (Mesh, BILLBOARD, ALPHA, WATER, GOD_ONLY, CEILING,
                     ADDITIVE, NO_DEPTH_WRITE, HUGE, REPEAT)

WALL_H = 1.09
CEIL_H = 2.20
WALL_T = 0.16
OUTER_H = 7.0
PLAYER_R = 0.18
EYE_H = 0.52


def cell_center(cell):
    return np.array([cell[0] + 0.5, 0.0, cell[1] + 0.5], dtype=np.float32)  #中文 二维格子中心映射成三维世界坐标 English map a 2D cell centre to 3D world space


def _box(mesh, center, size, tex, flags=0, tint=(1.0, 1.0, 1.0), emissive=0.0):
    """Six-sided (well, five-sided) box built from four 3D quads plus a top."""
    cx, cy, cz = center
    sx, sy, sz = size
    # +X / -X
    mesh.add((cx + sx / 2, cy, cz), (1, 0, 0), sz / 2, sy / 2, tex,
             flags=flags, tint=tint, emissive=emissive)
    mesh.add((cx - sx / 2, cy, cz), (-1, 0, 0), sz / 2, sy / 2, tex,
             flags=flags, tint=tint, emissive=emissive)
    # +Z / -Z
    mesh.add((cx, cy, cz + sz / 2), (0, 0, 1), sx / 2, sy / 2, tex,
             flags=flags, tint=tint, emissive=emissive)
    mesh.add((cx, cy, cz - sz / 2), (0, 0, -1), sx / 2, sy / 2, tex,
             flags=flags, tint=tint, emissive=emissive)
    # top
    mesh.add((cx, cy + sy / 2, cz), (0, 1, 0), sx / 2, sz / 2, tex,
             flags=flags, tint=tint, emissive=emissive)


class Apple:
    def __init__(self, cell, gold=False):
        self.cell = cell
        self.gold = gold
        self.pos = cell_center(cell)
        self.taken = False
        self.value = 100 if gold else 50
        self.phase = (cell[0] * 1.7 + cell[1] * 0.9) % math.tau


class Puddle:
    def __init__(self, pos, radius):
        self.pos = pos
        self.radius = radius


class Bird:
    """A castle bird that glides from cell centre to cell centre."""

    def __init__(self, maze, cell, rng):
        self.maze = maze
        self.cell = cell
        self.prev = None
        self.target = cell
        self.pos = cell_center(cell)
        self.t = 0.0
        self.speed = 0.55 + rng.random() * 0.20
        self.phase = rng.random() * math.tau
        self._pick(rng)

    def _pick(self, rng):
        options = self.maze.available_neighbours(self.cell)
        if self.prev in options and len(options) > 1:
            options.remove(self.prev)
        if not options:
            self.target = self.prev or self.cell
        else:
            self.target = rng.choice(options)
        self.t = 0.0

    def update(self, dt, rng):
        self.t += self.speed * dt
        while self.t >= 1.0:
            self.t -= 1.0
            self.prev = self.cell
            self.cell = self.target
            self._pick(rng)
        a = cell_center(self.cell)
        b = cell_center(self.target)
        self.pos = a + (b - a) * self.t


class Player:
    def __init__(self, start, maze):
        self.maze = maze
        self.start = np.array(start, dtype=np.float32)
        self.pos = self.start.copy()
        self.radius = PLAYER_R
        self.y = 0.0
        self.vy = 0.0
        self.on_ground = True
        self.stamina = 1.0
        self.sprinting = False
        self.walk_phase = 0.0
        self.speed_ratio = 0.0
        self.yaw = math.pi / 2
        self.bob = 0.0
        self.reset(self.start)

    def reset(self, start):
        self.pos = np.asarray(start, dtype=np.float32).copy()
        self.y = 0.0
        self.vy = 0.0
        self.on_ground = True
        self.bob = 0.0
        # face the first open direction from the start cell
        cell = (int(self.pos[0]), int(self.pos[2]))
        names = self.maze.open_dirs(cell)
        if "E" in names:
            self.yaw = math.pi / 2
        elif "W" in names:
            self.yaw = -math.pi / 2
        elif "S" in names:
            self.yaw = 0.0
        else:
            self.yaw = math.pi
        # The worm model starts facing the first open direction.  Movement
        # does not use this facing: it is driven by the camera view yaw.

    def eye(self):
        return np.array([self.pos[0], self.y + EYE_H, self.pos[2]], dtype=np.float32)

    def move(self, dt, forward, strafe, jump, sprint, world, view_yaw):
        """Move relative to the current flat camera yaw.

        W/S travel along the view direction, A/D strafe to camera left/right.
        The worm turns to face travel, but its own yaw never feeds back into
        the movement basis, so its turns cannot bend either key.
        """
        forward = max(-1.0, min(1.0, forward))
        strafe = max(-1.0, min(1.0, strafe))
        mag = math.hypot(forward, strafe)
        if mag > 1.0:
            forward /= mag; strafe /= mag
            mag = 1.0
        want_sprint = sprint and self.stamina > 0.04 and mag > 0.1
        self.sprinting = want_sprint
        if want_sprint:
            self.stamina = max(0.0, self.stamina - dt * 0.72)
        else:
            self.stamina = min(1.0, self.stamina + dt * 0.34)
        speed = 1.32 * (1.72 if want_sprint else 1.0)
        self.speed_ratio = mag * (1.72 if want_sprint else 1.0)
        yaw = float(view_yaw)
        fx, fz = math.sin(yaw), math.cos(yaw)
        # Camera-right for a yaw-aligned forward vector: cross(forward, up).
        # Keeping this in sync with Camera.right is what makes D go right and
        # A go left while the movement basis itself stays world-fixed.
        rx, rz = -math.cos(yaw), math.sin(yaw)  #中文 相机右方向，保证 A 左 D 右 English camera-right, so A goes left and D right
        vx = (fx * forward + rx * strafe) * speed
        vz = (fz * forward + rz * strafe) * speed
        if mag > 0.01:
            # Turn only the model; this never feeds back into the movement basis.
            self.yaw = math.atan2(vx, vz)
            self.walk_phase += dt * (8.5 if not want_sprint else 13.0) * mag
        else:
            self.walk_phase *= max(0.0, 1.0 - dt * 8.0)
        # jump: enough height (about 0.26) to clear a puddle, not a wall
        if jump and self.on_ground:
            self.vy = 1.48  #中文 起跳速度，跳起约 0.26 米 English jump impulse gives about 0.26 m
            self.on_ground = False
        self.vy -= 4.35 * dt
        self.y += self.vy * dt
        if self.y <= 0.0:
            self.y = 0.0
            self.vy = 0.0
            self.on_ground = True
        step = np.array([vx * dt, 0.0, vz * dt], dtype=np.float32)
        if abs(step[0]) + abs(step[2]) > 1e-6:
            cand = self.pos + step
            cand = world.resolve(cand)  #中文 碰撞解算把玩家推出墙体，贴墙可滑动 English collision resolution pushes the player out and allows sliding
            self.pos = cand
        return self.pos


class World:
    def __init__(self, level_index):
        self.level_index = int(level_index)
        self.theme = THEMES[self.level_index % len(THEMES)]
        self.radius = PLAYER_R
        self.atlas = build_atlas(self.theme)
        self.rng = random.Random(self.theme["seed"] + self.level_index * 37)
        self.maze = Maze()
        self.maze.generate(self.rng, carve=0.28)
        # make the last cell the finish and keep a guaranteed route
        self.start_cell = START_CELL
        self.finish_cell = FINISH_CELL
        self.start = cell_center(self.start_cell)
        self.finish = cell_center(self.finish_cell)
        self.wall_boxes = self.maze.wall_boxes(wall_h=WALL_H, thickness=WALL_T)  #中文 把二维墙标记变成三维墙盒 English turn 2D wall flags into 3D wall boxes
        self.wall_arr = np.array([(x - sx / 2, x + sx / 2, z - sz / 2, z + sz / 2)
                                  for (x, _y, z, (sx, _sy, sz)) in self.wall_boxes],
                                 dtype=np.float32)
        self.player = Player(self.start, self.maze)
        self.apples = []
        self.puddles = []
        self.birds = []
        self._place_gameplay()
        self.static = self._build_static()
        self.flash = 0.0
        self.message = ""
        self.message_t = 0.0

    # ------------------------------------------------------------------
    def _place_gameplay(self):
        dist = self.maze.distances(self.start_cell)
        cells = [c for c in dist if c not in (self.start_cell, self.finish_cell)]
        far = [c for c in cells if dist[c] >= 5]
        rng = self.rng
        # four apples: three silver + one gold, spread through the maze
        picks = []
        pool = far[:]
        rng.shuffle(pool)
        for c in pool:
            if all(abs(c[0] - p[0]) + abs(c[1] - p[1]) >= 4 for p in picks):
                picks.append(c)
            if len(picks) == 4:
                break
        while len(picks) < 4:
            c = rng.choice(pool)
            if c not in picks:
                picks.append(c)
        for i, c in enumerate(picks):
            self.apples.append(Apple(c, gold=(i == 3)))
        # nine puddles, as in the supplied 2D game
        taken = set(picks) | {self.start_cell, self.finish_cell}
        # keep the last straight approach to the royal gate dry and readable
        fc, fr = self.finish_cell
        for back in (1, 2):
            if fr - back >= 0:
                taken.add((fc, fr - back))
        water_pool = [c for c in cells if dist[c] >= 3 and c not in taken]
        rng.shuffle(water_pool)
        for i, c in enumerate(water_pool[:9]):
            base = cell_center(c)
            off = np.array([rng.uniform(-0.08, 0.08), 0.0, rng.uniform(-0.08, 0.08)],
                           dtype=np.float32)
            # Smaller than the corridor half-width, so a careful player can
            # skirt the puddle or jump over it instead of being forced in.
            self.puddles.append(Puddle(base + off, 0.15 + 0.02 * (i % 3)))
        # birds: 2 + level, capped at 8
        count = min(2 + self.level_index, 8)
        bird_pool = [c for c in cells if dist[c] >= 7]
        rng.shuffle(bird_pool)
        for c in bird_pool[:count]:
            self.birds.append(Bird(self.maze, c, rng))

    # ------------------------------------------------------------------
    def _wall_runs(self):
        runs = []
        for r in range(ROWS + 1):
            c = 0
            while c < COLS:
                if not self._hwall(r, c):
                    c += 1
                    continue
                s = c
                while c < COLS and self._hwall(r, c):
                    c += 1
                runs.append(("h", r, s, c))
        for c in range(COLS + 1):
            r = 0
            while r < ROWS:
                if not self._vwall(c, r):
                    r += 1
                    continue
                s = r
                while r < ROWS and self._vwall(c, r):
                    r += 1
                runs.append(("v", c, s, r))
        return runs

    def _hwall(self, r, c):
        if r < ROWS:
            return bool(self.maze.walls[r][c] & 1)      # N
        return bool(self.maze.walls[ROWS - 1][c] & 4)   # S boundary

    def _vwall(self, c, r):
        if c < COLS:
            return bool(self.maze.walls[r][c] & 8)      # W
        return bool(self.maze.walls[r][COLS - 1] & 2)   # E boundary

    def _build_static(self):
        mesh = Mesh()
        # A tall curtain wall encloses the whole garden.  It is invisible from
        # inside the corridors (the maze walls occlude it) but stops the god and
        # title cameras from looking out onto an empty void.
        for (cx, cz, nx, nz, hw, hh, rep) in (
                (COLS / 2, -0.24, 0, 1, COLS / 2, OUTER_H / 2, (COLS / 2, OUTER_H / WALL_H)),
                (COLS / 2, ROWS + 0.24, 0, -1, COLS / 2, OUTER_H / 2, (COLS / 2, OUTER_H / WALL_H)),
                (-0.24, ROWS / 2, 1, 0, ROWS / 2, OUTER_H / 2, (ROWS / 2, OUTER_H / WALL_H)),
                (COLS + 0.24, ROWS / 2, -1, 0, ROWS / 2, OUTER_H / 2, (ROWS / 2, OUTER_H / WALL_H))):
            mesh.add((cx, OUTER_H / 2, cz), (nx, 0, nz), hw, hh, "wall2",
                     flags=REPEAT, repeat=rep, emissive=0.02)
            mesh.add((cx, OUTER_H + 0.02, cz), (0, 1, 0), hw + 0.24, 0.24, "gold",
                     flags=REPEAT, repeat=(max(2.0, hw * 2 / 2.0), 1), emissive=0.10)
        faces = []
        runs = self._wall_runs()
        for kind, fixed, s, e in runs:
            length = e - s
            mid = (s + e) / 2.0
            boundary = (fixed == 0 or fixed == COLS or fixed == ROWS)
            if kind == "h":
                # south-facing side (into the cell below the line)
                if fixed < ROWS:
                    mesh.add((mid, WALL_H / 2, fixed + WALL_T / 2), (0, 0, 1),
                             length / 2, WALL_H / 2, "wall", flags=REPEAT if length > 1 else 0,
                             repeat=(length, 1))
                    faces.append((mid, fixed + WALL_T / 2, 0.0, 1.0, length, boundary))
                # north-facing side
                if fixed > 0:
                    mesh.add((mid, WALL_H / 2, fixed - WALL_T / 2), (0, 0, -1),
                             length / 2, WALL_H / 2, "wall2", flags=REPEAT if length > 1 else 0,
                             repeat=(length, 1))
                    faces.append((mid, fixed - WALL_T / 2, 0.0, -1.0, length, boundary))
                mesh.add((mid, WALL_H, fixed), (0, 1, 0), length / 2, WALL_T / 2,
                         "gold", emissive=0.10)
            else:
                if fixed < COLS:
                    mesh.add((fixed + WALL_T / 2, WALL_H / 2, mid), (-1, 0, 0),
                             length / 2, WALL_H / 2, "wall", flags=REPEAT if length > 1 else 0,
                             repeat=(length, 1))
                    faces.append((fixed + WALL_T / 2, mid, -1.0, 0.0, length, boundary))
                if fixed > 0:
                    mesh.add((fixed - WALL_T / 2, WALL_H / 2, mid), (1, 0, 0),
                             length / 2, WALL_H / 2, "wall2", flags=REPEAT if length > 1 else 0,
                             repeat=(length, 1))
                    faces.append((fixed - WALL_T / 2, mid, 1.0, 0.0, length, boundary))
                mesh.add((fixed, WALL_H, mid), (0, 1, 0), WALL_T / 2, length / 2,
                         "gold", emissive=0.10)
        # Close exposed run ends.  The two long side faces of a run are
        # separate quads; without an end cap a free-standing wall end shows a
        # thin open slot (the "inside" of the wall) when viewed along it.
        for kind, fixed, s, e in runs:
            if kind == "h":
                for x, nx in ((s, -1.0), (e, 1.0)):
                    near = False
                    for rr in (fixed - 1, fixed):
                        if 0 <= rr < ROWS and self._vwall(x, rr):
                            near = True
                    if not near:
                        mesh.add((x, WALL_H / 2, fixed), (nx, 0, 0),
                                 WALL_T / 2, WALL_H / 2, "wall2", emissive=0.02)
            else:
                for z, nz in ((s, -1.0), (e, 1.0)):
                    near = False
                    for cc in (fixed - 1, fixed):
                        if 0 <= cc < COLS and self._hwall(z, cc):
                            near = True
                    if not near:
                        mesh.add((fixed, WALL_H / 2, z), (0, 0, nz),
                                 WALL_T / 2, WALL_H / 2, "wall2", emissive=0.02)
        # Draw the floor and ceiling AFTER the opaque walls.  Every wall pixel
        # is then already in the depth buffer, so the huge floor/ceiling quads
        # fail the depth test there instead of shading and being overwritten.
        mesh.add((COLS / 2, 0.0, ROWS / 2), (0, 1, 0), COLS / 2, ROWS / 2,  #中文 整块地面用一个大四边形加重复纹理 English the floor is one big quad with tiled texture
                 "floor", flags=HUGE | REPEAT, repeat=(COLS, ROWS))
        mesh.add((COLS / 2, CEIL_H, ROWS / 2), (0, -1, 0), COLS / 2, ROWS / 2,
                 "ceiling", flags=HUGE | REPEAT | CEILING, repeat=(COLS, ROWS))
        # windows on the outer wall, sconces on selected interior walls
        rng = random.Random(self.theme["seed"] + 99)
        boundary_faces = [f for f in faces if f[5]]
        inner_faces = [f for f in faces if not f[5]]
        rng.shuffle(boundary_faces)
        for cx, cz, nx, nz, length, _b in boundary_faces[:max(3, len(boundary_faces) // 4)]:
            if length < 1.0:
                continue
            mesh.add((cx + nx * 0.012, 0.59, cz + nz * 0.012), (nx, 0, nz),
                     0.19, 0.16, "glass", emissive=0.55)
        rng.shuffle(inner_faces)
        for cx, cz, nx, nz, length, _b in inner_faces[:12]:
            px, pz = cx + nx * 0.07, cz + nz * 0.07
            mesh.add((px, 0.46, pz), (0, 0, 1), 0.05, 0.085, "sconce",
                     flags=ALPHA | BILLBOARD | NO_DEPTH_WRITE, emissive=0.5)
            mesh.add((px, 0.485, pz), (0, 0, 1), 0.0425, 0.05, "glow",
                     flags=ADDITIVE | BILLBOARD | NO_DEPTH_WRITE,
                     tint=(0.52, 0.34, 0.18), emissive=0.0)
        # puddles (animated UV ripples are a Part B extension)
        for p in self.puddles:
            x, z = float(p.pos[0]), float(p.pos[2])
            # one soft-edged sprite: a square tint layer would read as blue tile
            mesh.add((x, 0.012, z), (0, 1, 0), p.radius * 1.20, p.radius * 1.00,
                     "water", flags=WATER | ALPHA | NO_DEPTH_WRITE,
                     tint=(0.90, 1.0, 1.02))
        # start / finish gardens
        self._gate(mesh, self.start, 0.22, +1, "start_banner", "sigil_start")
        self._finish_portal(mesh, self.finish)
        # extra ceiling stars / pearls so the three themes read differently
        if self.theme["key"] == "star":
            for i in range(16):
                x = rng.uniform(0.4, COLS - 0.4); z = rng.uniform(0.4, ROWS - 0.4)
                mesh.add((x, CEIL_H - 0.06, z), (0, 1, 0), 0.06, 0.06, "star_white",
                         flags=ADDITIVE | NO_DEPTH_WRITE, tint=(0.9, 0.9, 1.0))
        elif self.theme["key"] == "candy":
            for i in range(12):
                x = rng.uniform(0.4, COLS - 0.4); z = rng.uniform(0.4, ROWS - 0.4)
                mesh.add((x, 0.30, z), (0, 0, 1), 0.05, 0.05, "star",
                         flags=ADDITIVE | BILLBOARD | NO_DEPTH_WRITE,
                         tint=(1.0, 0.85, 0.95))
        ambient = 0.58 if self.theme["key"] == "star" else 0.63
        mesh.freeze(self.atlas, self.theme["light"], ambient=ambient, diffuse=0.40)
        return mesh

    def _gate(self, mesh, center, gx, facing, banner, sigil):
        """The low rose arbour that marks home: soft, pink and rounded.

        Its silhouette is deliberately the opposite of the finish: a squat
        flowering arch rather than a tall gold spired gate.  Climbing roses
        sit on both posts and over the round head, with warm pink lanterns.
        """
        cz = float(center[2])
        mesh.add((center[0], 0.006, cz), (0, 1, 0), 0.38, 0.38, "carpet",
                 flags=NO_DEPTH_WRITE)
        mesh.add((center[0], 0.009, cz), (0, 1, 0), 0.31, 0.31, sigil,
                 flags=ALPHA | NO_DEPTH_WRITE)
        for z in (cz - 0.31, cz + 0.31):
            _box(mesh, (gx, 0.43, z), (0.09, 0.86, 0.09), "column", emissive=0.06)
            _box(mesh, (gx, 0.06, z), (0.13, 0.12, 0.13), "gold", emissive=0.12)
            # climbing roses on each post, flat against the arbour plane so
            # they never float in mid-air when seen from the side
            for k, y in enumerate((0.22, 0.44, 0.66, 0.84)):
                side = 0.055 if k % 2 == 0 else -0.045
                mesh.add((gx + 0.047, y, z + side), (1, 0, 0), 0.048, 0.048,
                         "rose_bloom", flags=ALPHA | NO_DEPTH_WRITE,
                         emissive=0.06)
            # a little pink lantern on the outer face of the post
            out = -0.075 if z < cz else 0.075
            mesh.add((gx + 0.050, 0.55, z + out), (1, 0, 0), 0.024, 0.040,
                     "sconce", flags=ALPHA | NO_DEPTH_WRITE,
                     emissive=0.60)
            mesh.add((gx + 0.052, 0.572, z + out), (1, 0, 0), 0.016, 0.020,
                     "glow", flags=ADDITIVE | NO_DEPTH_WRITE,
                     tint=(1.0, 0.48, 0.66), emissive=0.0)
        # a straight gold lintel with a short garland of roses on top
        _box(mesh, (gx, 0.895, cz), (0.10, 0.055, 0.70), "gold", emissive=0.10)
        for dz in (-0.20, 0.0, 0.20):
            mesh.add((gx + 0.047, 0.940, cz + dz), (1, 0, 0), 0.046, 0.046,
                     "rose_bloom", flags=ALPHA | NO_DEPTH_WRITE, emissive=0.06)
        mesh.add((gx + facing * 0.03, 0.775, cz), (facing, 0, 0), 0.105, 0.100,
                 banner, flags=ALPHA | BILLBOARD | NO_DEPTH_WRITE, emissive=0.40)
        # a few fallen petals make the threshold feel like a garden
        for k in range(8):
            a = k * math.tau / 8 + 0.22
            mesh.add((center[0] + 0.30 * math.cos(a), 0.011, cz + 0.30 * math.sin(a)),
                     (0, 1, 0), 0.038, 0.030, "petal", flags=ALPHA | NO_DEPTH_WRITE,
                     tint=(1.0, 0.86, 0.92))

    def _finish_portal(self, mesh, center):
        """The royal star gate: tall gold towers, spires and a lit star.

        It stands across the north approach so the player sees the goal while
        walking the last corridor.  Everything about it is the opposite of the
        start arbour: straight, gold, high and crowned with stars.
        """
        cx, cz = float(center[0]), float(center[2])
        gz = cz - 0.34
        mesh.add((cx, 0.006, cz), (0, 1, 0), 0.54, 0.54, "carpet",
                 flags=NO_DEPTH_WRITE)
        mesh.add((cx, 0.009, cz), (0, 1, 0), 0.46, 0.46, "sigil_finish",
                 flags=ALPHA | NO_DEPTH_WRITE)
        for dx in (-0.46, 0.46):
            for dz in (-0.46, 0.46):
                _box(mesh, (cx + dx, 0.012, cz + dz), (0.045, 0.016, 0.045),
                     "gold", emissive=0.18)
        for dx in (-0.36, 0.36):
            x = cx + dx
            # shaft, base, capital, then two narrowing tiers and a spire
            _box(mesh, (x, 0.64, gz), (0.14, 1.28, 0.14), "gold", emissive=0.16)
            _box(mesh, (x, 0.06, gz), (0.19, 0.12, 0.19), "gold", emissive=0.20)
            _box(mesh, (x, 1.30, gz), (0.17, 0.07, 0.17), "gold", emissive=0.22)
            _box(mesh, (x, 1.43, gz), (0.10, 0.20, 0.10), "gold", emissive=0.22)
            _box(mesh, (x, 1.60, gz), (0.065, 0.16, 0.065), "gold", emissive=0.24)
            _box(mesh, (x, 1.74, gz), (0.035, 0.12, 0.035), "gold", emissive=0.24)
            mesh.add((x, 1.90, gz), (0, 0, 1), 0.075, 0.075, "star_white",
                     flags=ADDITIVE | BILLBOARD | NO_DEPTH_WRITE,
                     tint=(1.0, 0.88, 0.56), emissive=0.0)
            mesh.add((x, 0.78, gz - 0.080), (0, 0, -1), 0.036, 0.060,
                     "sconce", flags=ALPHA | BILLBOARD | NO_DEPTH_WRITE,
                     emissive=0.65)
            mesh.add((x, 0.805, gz - 0.080), (0, 0, -1), 0.036, 0.042,
                     "glow", flags=ADDITIVE | BILLBOARD | NO_DEPTH_WRITE,
                     tint=(1.0, 0.80, 0.46), emissive=0.0)
        _box(mesh, (cx, 1.24, gz), (0.86, 0.10, 0.12), "gold", emissive=0.22)
        mesh.add((cx, 1.06, gz - 0.02), (0, 0, -1), 0.18, 0.16,
                 "finish_banner", flags=ALPHA | BILLBOARD | NO_DEPTH_WRITE,
                 emissive=0.65)
        # a small gold crown above the lintel, then the tall central star
        for dx, h, y in ((0.0, 0.36, 1.465), (-0.17, 0.24, 1.405),
                         (0.17, 0.24, 1.405), (-0.30, 0.14, 1.355),
                         (0.30, 0.14, 1.355)):
            _box(mesh, (cx + dx, y, gz), (0.045, h, 0.055), "gold", emissive=0.24)
        mesh.add((cx, 1.78, gz), (0, 0, 1), 0.105, 0.105, "star_white",
                 flags=ADDITIVE | BILLBOARD | NO_DEPTH_WRITE,
                 tint=(1.0, 0.86, 0.50), emissive=0.0)

    # ------------------------------------------------------------------
    def resolve(self, pos, radius=None):
        """Push a circle out of every wall box (sliding, no wall clipping)."""
        r = self.radius if radius is None else radius
        p = np.asarray(pos, dtype=np.float32).copy()
        x, z = float(p[0]), float(p[2])
        for _ in range(2):
            bx0 = self.wall_arr[:, 0]; bx1 = self.wall_arr[:, 1]
            bz0 = self.wall_arr[:, 2]; bz1 = self.wall_arr[:, 3]
            cx = np.clip(x, bx0, bx1)
            cz = np.clip(z, bz0, bz1)
            dx = x - cx; dz = z - cz
            d2 = dx * dx + dz * dz
            hit = np.nonzero(d2 < r * r)[0]
            if hit.size == 0:
                break
            for i in hit:
                d = math.sqrt(max(d2[i], 1e-12))
                if d > 1e-5:
                    push = (r - d) + 1e-4
                    x += dx[i] / d * push
                    z += dz[i] / d * push
                else:
                    # centre exactly on the box: push toward the nearest face
                    left = abs(x - bx0[i]); right = abs(bx1[i] - x)
                    near = abs(z - bz0[i]); far = abs(bz1[i] - z)
                    m = min(left, right, near, far)
                    if m == left:
                        x = bx0[i] - r - 1e-4
                    elif m == right:
                        x = bx1[i] + r + 1e-4
                    elif m == near:
                        z = bz0[i] - r - 1e-4
                    else:
                        z = bz1[i] + r + 1e-4
        p[0], p[2] = x, z
        return p

    def walkable(self, x, z):
        if not (0.02 < x < COLS - 0.02 and 0.02 < z < ROWS - 0.02):
            return False
        bx0 = self.wall_arr[:, 0]; bx1 = self.wall_arr[:, 1]
        bz0 = self.wall_arr[:, 2]; bz1 = self.wall_arr[:, 3]
        return not np.any((x > bx0 - self.radius) & (x < bx1 + self.radius) &
                          (z > bz0 - self.radius) & (z < bz1 + self.radius))

    # ------------------------------------------------------------------
    def raycast_xz(self, ox, oz, dx, dz, max_dist=8.0):
        """2D DDA against maze walls. Returns distance to the first wall."""
        cell = [int(math.floor(ox)), int(math.floor(oz))]
        if not (0 <= cell[0] < COLS and 0 <= cell[1] < ROWS):
            return 0.0
        stepx = 1 if dx > 0 else -1
        stepz = 1 if dz > 0 else -1
        inf = 1e30
        tdx = abs(1.0 / dx) if abs(dx) > 1e-9 else inf
        tdz = abs(1.0 / dz) if abs(dz) > 1e-9 else inf
        if dx > 0:
            tmx = (cell[0] + 1 - ox) * tdx
        else:
            tmx = (ox - cell[0]) * tdx
        if dz > 0:
            tmz = (cell[1] + 1 - oz) * tdz
        else:
            tmz = (oz - cell[1]) * tdz
        t = 0.0
        for _ in range(128):
            if tmx < tmz:
                c = cell[0] + (1 if dx > 0 else -1)
                if c < 0 or c >= COLS:
                    return min(tmx, max_dist)
                if self.maze.walls[cell[1]][cell[0]] & (2 if dx > 0 else 8):
                    return min(tmx, max_dist)
                t = tmx; cell[0] = c; tmx += tdx
            else:
                r = cell[1] + (1 if dz > 0 else -1)
                if r < 0 or r >= ROWS:
                    return min(tmz, max_dist)
                if self.maze.walls[cell[1]][cell[0]] & (4 if dz > 0 else 1):
                    return min(tmz, max_dist)
                t = tmz; cell[1] = r; tmz += tdz
            if t > max_dist:
                return max_dist
        return max_dist

    # ------------------------------------------------------------------
    def update(self, dt, player, water_anim=True):
        events = {"score": 0, "reset": None, "finish": False, "apple": None,
                  "locked": False}
        for b in self.birds:
            b.update(dt, self.rng)
        for a in self.apples:
            if a.taken:
                continue
            d = a.pos - np.array([player.pos[0], 0.0, player.pos[2]])
            if float(np.dot(d, d)) < 0.24 * 0.24 and player.y < 0.35:
                a.taken = True
                events["score"] += a.value
                events["apple"] = "gold" if a.gold else "silver"
        for p in self.puddles:
            dx = player.pos[0] - p.pos[0]; dz = player.pos[2] - p.pos[2]
            if dx * dx + dz * dz < p.radius * p.radius and player.y < 0.11:
                events["reset"] = "water"
                break
        for b in self.birds:
            dx = player.pos[0] - b.pos[0]; dz = player.pos[2] - b.pos[2]
            dy = (player.y + 0.20) - 0.34
            if dx * dx + dz * dz < 0.22 * 0.22 and abs(dy) < 0.30:
                events["reset"] = "bird"
                break
        fd = np.array([player.pos[0] - self.finish[0], player.pos[2] - self.finish[2]])
        if float(np.dot(fd, fd)) < 0.34 * 0.34:
            # The portal is always built and visible, but the level only ends
            # after all four apples have been collected.
            if all(a.taken for a in self.apples):  #中文 四颗苹果都收集后终点才开启 English the finish opens only after all four apples
                events["finish"] = True
            else:
                events["locked"] = True
        return events

    # ------------------------------------------------------------------
    def build_dynamic(self, player, time, camera_mode, particles):
        mesh = Mesh()
        # worm shadow and body (hidden in first person to keep the view clean)
        if camera_mode != 0:
            sx, sz = float(player.pos[0]), float(player.pos[2])
            mesh.add((sx, 0.006, sz), (0, 1, 0), 0.16, 0.10, "shadow",
                     flags=ALPHA | NO_DEPTH_WRITE)
            heading = player.yaw
            fx, fz = math.sin(heading), math.cos(heading)
            rx, rz = math.cos(heading), -math.sin(heading)
            for i in range(5, 0, -1):
                d = i * 0.075
                wig = math.sin(time * 8.0 - i * 0.8) * 0.035 * min(1.0, i / 3.0)
                x = sx - fx * d + rx * wig
                z = sz - fz * d + rz * wig
                y = 0.14 + 0.025 * math.sin(time * 6.0 - i * 0.7) + player.y
                size = 0.105 * (1.0 - i * 0.075)
                mesh.add((x, y, z), (0, 0, 1), size, size * 1.15, "worm_body",
                         flags=ALPHA | BILLBOARD | NO_DEPTH_WRITE)
            head_y = 0.225 + player.y
            mesh.add((sx + fx * 0.02, head_y, sz + fz * 0.02), (0, 0, 1),  #中文 虫头也是面向相机的 3D 广告牌 English the worm head is a camera-facing 3D billboard
                     0.105, 0.105, "worm_head",
                     flags=ALPHA | BILLBOARD | NO_DEPTH_WRITE)
        # apples
        for a in self.apples:
            if a.taken:
                continue
            y = 0.15 + math.sin(time * 2.2 + a.phase) * 0.025
            tex = "gold_apple" if a.gold else "apple"
            size = 0.135 if a.gold else 0.105
            mesh.add((a.pos[0], 0.005, a.pos[2]), (0, 1, 0), 0.075, 0.048, "shadow",  #中文 苹果阴影让果实看起来落在地上 English an apple shadow grounds the floating fruit
                     flags=ALPHA | NO_DEPTH_WRITE)
            mesh.add((a.pos[0], y, a.pos[2]), (0, 0, 1), size, size, tex,
                     flags=ALPHA | BILLBOARD | NO_DEPTH_WRITE)
            if a.gold:
                mesh.add((a.pos[0], y, a.pos[2]), (0, 0, 1), 0.24, 0.24, "glow",
                         flags=ADDITIVE | BILLBOARD | NO_DEPTH_WRITE,
                         tint=(1.0, 0.86, 0.42))
        # birds
        for b in self.birds:
            frame = int(time * 7.0 + b.phase * 2.0) % 3  #中文 三帧翅膀动画 English three-frame wing animation
            y = 0.38 + 0.03 * math.sin(time * 2.5 + b.phase)
            mesh.add((b.pos[0], 0.006, b.pos[2]), (0, 1, 0), 0.10, 0.07, "shadow",
                     flags=ALPHA | NO_DEPTH_WRITE)
            mesh.add((b.pos[0], y, b.pos[2]), (0, 0, 1), 0.16, 0.16, f"bird{frame}",
                     flags=ALPHA | BILLBOARD | NO_DEPTH_WRITE)
        # 3D particles (fireworks / petals)
        for p in particles:
            if p.life <= 0:
                continue
            frac = max(0.0, p.life / p.max_life)
            size = p.size * (0.55 + 0.45 * frac)
            if p.additive:
                mesh.add((p.pos[0], p.pos[1], p.pos[2]), (0, 0, 1), size, size,
                         p.tex, flags=ADDITIVE | BILLBOARD | NO_DEPTH_WRITE,
                         tint=p.tint)
            else:
                mesh.add((p.pos[0], p.pos[1], p.pos[2]), (0, 0, 1), size, size,
                         p.tex, flags=ALPHA | BILLBOARD | NO_DEPTH_WRITE,
                         tint=p.tint)
        if len(mesh.rows):
            mesh.freeze(self.atlas, self.theme["light"],
                        ambient=0.62, diffuse=0.38)
        return mesh
