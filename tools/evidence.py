"""Render the screenshots used by the README and the report.

Runs headless with SDL's dummy video driver.  Every image is a real frame from
the game (same renderer, same HUD), not a hand-made mock-up.
"""
import math
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE not in sys.path:
    sys.path.insert(0, BASE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
try:
    import pygame  # noqa: F401
except ImportError:
    _VENDOR = os.path.join(BASE, "vendor")
    if _VENDOR not in sys.path:
        sys.path.insert(0, _VENDOR)
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import numpy as np  # noqa: E402
import pygame  # noqa: E402

from game.app import Game, DEFAULT_QUALITY  # noqa: E402
from game.maze import START_CELL, FINISH_CELL  # noqa: E402

OUT = os.path.join(BASE, "assets", "screenshots")


def shot(g, name):
    g.draw()
    path = os.path.join(OUT, name)
    pygame.image.save(g.screen, path)
    return path


def pose(g, pos, yaw, mode=0, pitch=-0.06):
    p = g.world.player
    px, pz = (pos[0], pos[2]) if len(pos) == 3 else (pos[0], pos[1])
    p.pos = np.array([px, 0.0, pz], dtype=np.float32)
    p.y = 0.0
    p.vy = 0.0
    p.yaw = float(yaw)
    g.camera.set_mode(mode)
    g.camera.yaw = float(yaw)
    g.camera.pitch = float(pitch)
    g.camera.update(p, g.world, 0.016)


def corridor_cell(world, min_col=2):
    """Pick a straight east-west corridor near the start row for the views."""
    best = None
    for r in range(world.maze.rows):
        for c in range(min_col, world.maze.cols - 1):
            if world.maze.is_open(c, r, "E") and world.maze.is_open(c, r, "W"):
                score = abs(r - START_CELL[1]) * 2 + abs(c - START_CELL[0] - 2)
                if best is None or score < best[0]:
                    best = (score, c, r)
    if best is None:
        return (2, START_CELL[1])
    return (best[1], best[2])


def walkable_near(world, pos, dist=0.78):
    """Find a standable point next to a prop (eight compass directions)."""
    for i in range(8):
        a = i * math.tau / 8.0
        cand = np.array([pos[0] + math.cos(a) * dist, 0.0,
                         pos[2] + math.sin(a) * dist], dtype=np.float32)
        if world.walkable(float(cand[0]), float(cand[2])):
            return cand, math.atan2(pos[0] - cand[0], pos[2] - cand[2])
    return None, 0.0


def main():
    os.makedirs(OUT, exist_ok=True)
    g = Game(window=(1120, 700), quality=DEFAULT_QUALITY, headless=True)
    # The game opens directly in the maze.  Warm the frame-time meter first so
    # Figure 1 shows steady-state performance, not the very first cold frame.
    for _ in range(30):
        g.step(1 / 60)
    shot(g, "ev_start.png")

    g.new_game()
    cc = corridor_cell(g.world)
    cpos = (cc[0] + 0.5, cc[1] + 0.5)
    # ---- start gate (view from the neighbouring cell back toward the arch)
    for _ in range(4):
        g.step(1 / 60)
    sx, sz = g.world.start[0], g.world.start[2]
    cam = (sx + 0.25, sz + 1.00)
    yaw = math.atan2(0.22 - cam[0], sz - cam[1])
    pose(g, cam, yaw, 0, 0.10)
    for _ in range(3):
        g.step(1 / 60)
    shot(g, "ev_start_gate.png")

    # ---- first / third / god on a straight corridor with a vista
    pose(g, cpos, math.pi / 2, 0, -0.06)
    for _ in range(6):
        g.step(1 / 60)
    shot(g, "ev_first.png")
    pose(g, cpos, math.pi / 2, 1, -0.10)
    for _ in range(6):
        g.step(1 / 60)
    shot(g, "ev_third.png")
    pose(g, cpos, math.pi / 2, 2, -0.92)
    for _ in range(6):
        g.step(1 / 60)
    shot(g, "ev_god.png")

    # ---- finish gate (stand back up the north approach)
    fx, fz = g.world.finish[0], g.world.finish[2]
    bz = fz - 0.55
    for k in range(1, 16):
        cand = fz - 0.15 * k
        if g.world.walkable(fx, cand):
            bz = cand
        else:
            break
    pose(g, (fx, bz), 0.0, 0, 0.035)
    for _ in range(3):
        g.step(1 / 60)
    shot(g, "ev_finish_gate.png")

    # ---- apple close-up (nearest apple)
    a = g.world.apples[0]
    pos, yaw = walkable_near(g.world, a.pos, 0.80)
    if pos is not None:
        pose(g, pos, yaw, 0, -0.16)
        for _ in range(3):
            g.step(1 / 60)
        shot(g, "ev_apple.png")

    # ---- puddle close-up
    p = g.world.puddles[0]
    pos, yaw = walkable_near(g.world, p.pos, 0.72)
    if pos is not None:
        pose(g, pos, yaw, 0, -0.30)
        for _ in range(3):
            g.step(1 / 60)
        shot(g, "ev_puddle.png")
        # Part B evidence: the animated-ripple shader on the same puddle, frozen
        # (F6 off) and running (F6 on).  The camera and time are identical.
        g.time = 1.35
        g.water_anim = False
        shot(g, "ev_water_off.png")
        g.water_anim = True
        shot(g, "ev_water_on.png")

    # ---- bird close-up
    b = g.world.birds[0]
    pos, yaw = walkable_near(g.world, b.pos, 0.72)
    if pos is not None:
        pose(g, pos, yaw, 0, -0.20)
        for _ in range(3):
            g.step(1 / 60)
        shot(g, "ev_bird.png")

    # ---- rose firework (left click / F), captured mid-burst
    pose(g, cpos, math.pi / 2, 0, -0.10)
    g.fire_cd = 0.0
    g.fire()
    g.particles.update(0.10)
    shot(g, "ev_particles.png")

    # ---- visibility evidence: wireframe, depth buffer and orthographic god view
    pose(g, cpos, math.pi / 2, 2, -0.95)
    for _ in range(4):
        g.step(1 / 60)
    g.wireframe = True
    shot(g, "ev_wireframe.png")
    g.wireframe = False
    g.depth_view = True
    g.renderer.depth_view = True
    shot(g, "ev_depth.png")
    g.depth_view = False
    g.renderer.depth_view = False
    g.camera.ortho = True
    g.camera.pitch = -1.34
    g.camera.update(g.world.player, g.world, 0.016)
    shot(g, "ev_ortho.png")
    g.camera.ortho = False

    # ---- letterbox / aspect-ratio check at a non-native window size
    g.screen = pygame.display.set_mode((960, 600), pygame.RESIZABLE)
    pose(g, cpos, math.pi / 2, 0, -0.06)
    shot(g, "ev_resize_960x600.png")

    # ---- second and third garden styles (first-person corridor, so the tile
    # floor, pale masonry and lighting are judged as the player sees them)
    for idx, key in ((1, "star"), (2, "candy")):
        g.load_level(idx)
        cc = corridor_cell(g.world, 2)
        pose(g, (cc[0] + 0.5, cc[1] + 0.5), math.pi / 2, 0, -0.06)
        for _ in range(20):
            g.step(1 / 60)
        shot(g, f"ev_level_{key}.png")

    print("evidence images written to", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
