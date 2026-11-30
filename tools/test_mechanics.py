import os, sys, math
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE not in sys.path: sys.path.insert(0, BASE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
try:
    import pygame  # noqa: F401
except ImportError:
    _VENDOR = os.path.join(BASE, "vendor")
    if _VENDOR not in sys.path: sys.path.insert(0, _VENDOR)
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import numpy as np
import pygame
from game.app import Game
from game.maze import COLS, ROWS

def inside_wall(world, x, z, r=0.17):
    bx0 = world.wall_arr[:,0]; bx1 = world.wall_arr[:,1]
    bz0 = world.wall_arr[:,2]; bz1 = world.wall_arr[:,3]
    return bool(np.any((x > bx0 - r) & (x < bx1 + r) & (z > bz0 - r) & (z < bz1 + r)))

g = Game(headless=True)
assert g.state == "playing", "the game must open directly in the maze"
g.new_game()
world = g.world
p = world.player
print("theme", world.theme["key"], "start", p.pos, "apples", len(world.apples), "puddles", len(world.puddles), "birds", len(world.birds))

# 1. start is free
assert not inside_wall(world, p.pos[0], p.pos[2]), "start is inside a wall"

# 2. wall collision: march into the nearest wall in 8 directions
penetrations = 0
for k in range(8):
    p.reset(world.start)
    ang = k * math.pi / 4
    p.yaw = ang
    for _ in range(90):
        p.move(1/60, 1.0, 0.0, False, False, world, ang)
    if inside_wall(world, p.pos[0], p.pos[2]):
        penetrations += 1
    assert -0.01 <= p.pos[0] <= COLS + 0.01 and -0.01 <= p.pos[2] <= ROWS + 0.01, ("escaped", k, p.pos)
print("wall collision penetrations", penetrations, "end", p.pos)

# 3. sliding: diagonal into a wall should still move along the free axis
p.reset(world.start)
x0, z0 = float(p.pos[0]), float(p.pos[2])
for _ in range(40):
    p.move(1/60, 1.0, 1.0, False, False, world, 0.0)
print("slide delta", round(float(p.pos[0])-x0,3), round(float(p.pos[2])-z0,3))

# 3a. camera-relative keys at an East+South junction.  W follows the current
# view yaw in two perpendicular directions; A/D strafe to screen left/right.
# The worm's own yaw is set opposite the view yaw to prove it is irrelevant.
junction = None
for cx in range(COLS):
    for cz in range(ROWS):
        names = world.maze.open_dirs((cx, cz))
        if "E" in names and "S" in names:
            junction = (cx, cz)
            break
    if junction:
        break
assert junction is not None, "no East+South junction to test movement"
jp = np.array([junction[0] + 0.5, 0.0, junction[1] + 0.5], dtype=np.float32)

p.reset(jp)
p.yaw = math.pi
x0, z0 = float(p.pos[0]), float(p.pos[2])
for _ in range(20):
    p.move(1/60, 1.0, 0.0, False, False, world, math.pi / 2)
dx, dz = float(p.pos[0]) - x0, float(p.pos[2]) - z0
print("W view-east delta", round(dx, 3), round(dz, 3), "junction", junction)
assert dx > 0.10 and abs(dz) < 0.02, "W did not go east for an east view"

p.reset(jp)
p.yaw = -math.pi / 2
x0, z0 = float(p.pos[0]), float(p.pos[2])
for _ in range(20):
    p.move(1/60, 1.0, 0.0, False, False, world, 0.0)
dx, dz = float(p.pos[0]) - x0, float(p.pos[2]) - z0
print("W view-south delta", round(dx, 3), round(dz, 3))
assert dz > 0.10 and abs(dx) < 0.02, "W did not turn with a 90 degree view turn"

p.reset(jp)
p.yaw = 0.0
x0, z0 = float(p.pos[0]), float(p.pos[2])
for _ in range(20):
    p.move(1/60, 0.0, 1.0, False, False, world, math.pi / 2)
dx, dz = float(p.pos[0]) - x0, float(p.pos[2]) - z0
print("D strafe delta", round(dx, 3), round(dz, 3))
assert dz > 0.10 and abs(dx) < 0.02, "D did not strafe to screen right"

p.reset(jp)
p.yaw = 0.0
x0, z0 = float(p.pos[0]), float(p.pos[2])
for _ in range(20):
    p.move(1/60, 0.0, -1.0, False, False, world, 0.0)
dx, dz = float(p.pos[0]) - x0, float(p.pos[2]) - z0
print("A strafe delta", round(dx, 3), round(dz, 3))
assert dx > 0.10 and abs(dz) < 0.02, "A did not strafe to screen left"

# 4. jump is real and returns to the ground
p.reset(world.start)
peak = 0.0
for i in range(120):
    p.move(1/60, 0.0, 0.0, (i == 0), False, world, 0.0)
    peak = max(peak, float(p.y))
print("jump peak", round(peak,3), "grounded", p.on_ground, "y", p.y)
assert peak > 0.20 and p.on_ground and abs(p.y) < 1e-6

# 5. puddle resets only when low
p.reset(world.start)
p.pos = np.array([world.puddles[0].pos[0], 0.0, world.puddles[0].pos[2]], dtype=np.float32)
ev = world.update(1/60, p)
print("puddle low event", ev["reset"])
assert ev["reset"] == "water"
p.pos = np.array([world.puddles[0].pos[0], 0.0, world.puddles[0].pos[2]], dtype=np.float32)
p.y = 0.22
ev = world.update(1/60, p)
print("puddle jump event", ev["reset"])
assert ev["reset"] is None

# 6. bird reset
p.reset(world.start)
b = world.birds[0]
p.pos = np.array([b.pos[0], 0.0, b.pos[2]], dtype=np.float32)
ev = world.update(1/60, p)
print("bird event", ev["reset"])
assert ev["reset"] == "bird"

# 7. apple pickup
p.reset(world.start)
a = world.apples[0]
p.pos = np.array([a.pos[0], 0.0, a.pos[2]], dtype=np.float32)
ev = world.update(1/60, p)
print("apple event", ev["apple"], "taken", a.taken, "value", a.value)
assert ev["apple"] == ("gold" if a.gold else "silver") and a.taken

# 8. the finish is visible but locked until all apples are taken
p.reset(world.start)
remaining = [ap for ap in world.apples if not ap.taken]
assert remaining, "test needs at least one uncollected apple"
p.pos = np.array([world.finish[0], 0.0, world.finish[2]], dtype=np.float32)
ev = world.update(1/60, p)
print("finish before all apples", ev["finish"], ev["locked"], "remaining", len(remaining))
assert ev["locked"] and not ev["finish"]
for ap in world.apples:
    ap.taken = True
ev = world.update(1/60, p)
print("finish after all apples", ev["finish"], ev["locked"])
assert ev["finish"] and not ev["locked"]

# 9. app-level reset and score
g.new_game()
g.teleport((int(world.puddles[0].pos[0]), int(world.puddles[0].pos[2])))
g.update(1/60)
print("app resets", g.resets, "at start", g.world.player.pos, "msg", g.message)
assert g.resets == 1 and abs(g.world.player.pos[0]-g.world.start[0]) < 1e-5

g.new_game()
ap = g.world.apples[0]
g.teleport((int(ap.cell[0]), int(ap.cell[1])))
g.update(1/60)
print("app score", g.score, "apple taken", ap.taken)
assert ap.taken and g.score == ap.value

# 10. all four apples then finish advances
g.new_game()
for ap in g.world.apples:
    ap.taken = True
g.teleport((int(g.world.finish_cell[0]), int(g.world.finish_cell[1])))
g.update(1/60)
print("app state", g.state, "score", g.score, "level", g.level)
assert g.state == "levelclear" and g.score == 250

# 11. restart clears score and particles
g._on_key(pygame.K_r)
print("after R", g.state, g.level, g.score, len(g.particles.items))
assert g.state == "playing" and g.level == 0 and g.score == 0 and len(g.particles.items) == 0

# 12. camera modes and projection
for mode in (0, 1, 2):
    g.camera.set_mode(mode)
    g.update(1/60)
    print("camera", mode, g.camera.mode_name(), "eye", [round(float(v),2) for v in g.camera.eye], "y", round(float(g.camera.eye[1]),2))
    g.camera.yaw = 0.0
    # The same camera yaw must drive W in every view.  The worm faces the
    # opposite way, proving its own yaw is not part of the movement basis.
    pp = g.world.player
    pp.reset(jp)
    pp.yaw = math.pi
    x0, z0 = float(pp.pos[0]), float(pp.pos[2])
    for _ in range(12):
        pp.move(1/60, 1.0, 0.0, False, False, g.world, g.camera.yaw)
    dx, dz = float(pp.pos[0]) - x0, float(pp.pos[2]) - z0
    assert dz > 0.05 and abs(dx) < 0.02, ("W ignored camera yaw in mode", mode)
    print("camera", mode, "camera-relative W delta", round(dx, 3), round(dz, 3))
# 12b. mouse look: dragging right must turn towards the screen-right axis,
# dragging left the other way, in every camera mode.
for mode in (0, 1, 2):
    g.new_game()
    g.camera.set_mode(mode)
    g.camera.yaw = 0.0
    g.camera.pitch = 0.0
    g.update(0.0)
    screen_right = g.camera.right.copy()
    g.camera.look(160.0, 0.0)
    turn_right = float(np.dot(g.camera.forward(), screen_right))
    g.camera.yaw = 0.0
    g.camera.look(-160.0, 0.0)
    turn_left = float(np.dot(g.camera.forward(), screen_right))
    assert turn_right > 0.15 and turn_left < -0.15, ("mouse yaw inverted in mode", mode, turn_right, turn_left)
    print("camera", mode, "mouse right/left dot", round(turn_right, 3), round(turn_left, 3))
g.camera.set_mode(0)
g.camera.ortho = True
g.draw()
g.camera.ortho = False
print("ortho draw ok")

# 13. fire particles
g.new_game()
n0 = len(g.particles.items)
g.fire()
print("fire particles", n0, "->", len(g.particles.items))
assert len(g.particles.items) > n0

# 14. all three themes generate
for i in range(3):
    g.load_level(i)
    print("level", i, g.world.theme["key"], g.world.theme["title"], "cells", len(g.world.apples), len(g.world.puddles), len(g.world.birds))
assert len(g.world.apples) == 4 and len(g.world.puddles) == 9

print("ALL MECHANICS TESTS PASSED")
