"""Measure the default quality in a real window (not SDL dummy).

Run:  python tools/bench_real.py
"""
import os
import statistics
import sys
import time

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE not in sys.path:
    sys.path.insert(0, BASE)
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame  # noqa: E402

from game.app import Game, DEFAULT_QUALITY  # noqa: E402


def main():
    g = Game(window=(1120, 700), quality=DEFAULT_QUALITY, headless=False)
    g.new_game()
    g.teleport((7, 6), yaw=1.5708)
    g.camera.pitch = -0.06
    pygame.event.pump()
    for _ in range(20):
        g.step(1 / 60)
    times = []
    for _ in range(80):
        t0 = time.perf_counter()
        g.step(1 / 60)
        times.append((time.perf_counter() - t0) * 1000.0)
    med = statistics.median(times)
    print(f"real-window default: median {med:.1f} ms = {1000.0 / med:.1f} FPS "
          f"(min {min(times):.1f}, max {max(times):.1f} ms)")
    pygame.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
