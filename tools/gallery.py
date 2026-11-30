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
import pygame
from game.app import Game
from game.maze import COLS, ROWS

g = Game(headless=True)
out = os.path.join(BASE, "assets", "screenshots")
os.makedirs(out, exist_ok=True)
for i in range(3):
    g.load_level(i)
    key = g.world.theme["key"]
    # find a cell with an open east and west corridor for a long view
    pick = None
    for r in range(ROWS):
        for c in range(COLS):
            dirs = g.world.maze.open_dirs((c, r))
            if "E" in dirs and "W" in dirs:
                pick = (c, r); break
        if pick: break
    g.teleport(pick, yaw=math.pi/2)
    g.camera.set_mode(0); g.camera.pitch = math.radians(-4)
    g.camera.update(g.world.player, g.world, 1/60)
    g.draw()
    pygame.image.save(g.screen, os.path.join(out, f"level_{key}_first.png"))
    g.camera.set_mode(2); g.camera.pitch = math.radians(-56)
    g.camera.update(g.world.player, g.world, 1/60)
    g.draw()
    pygame.image.save(g.screen, os.path.join(out, f"level_{key}_god.png"))
    print(key, "cell", pick, "faces", g.renderer.stats)
