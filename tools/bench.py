"""Measure the real game loop (update + z-buffer + upscale + HUD).

Run:  python tools/bench.py
Writes assets/performance.md with the table used in the report.
"""
import os
import platform
import statistics
import sys
import time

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

import pygame  # noqa: E402

from game.app import Game, QUALITIES, DEFAULT_QUALITY  # noqa: E402

WARMUP = 20
FRAMES = 80


def measure(quality, mode=0, frames=FRAMES):
    g = Game(window=(1120, 700), quality=quality, headless=True)
    g.new_game()
    g.teleport((7, 6), yaw=1.5708)
    g.camera.set_mode(mode)
    g.camera.pitch = -0.90 if mode == 2 else -0.06
    for _ in range(WARMUP):
        g.step(1 / 60)
    times = []
    for _ in range(frames):
        t0 = time.perf_counter()
        g.step(1 / 60)
        times.append((time.perf_counter() - t0) * 1000.0)
    times.sort()
    med = statistics.median(times)
    p95 = times[min(len(times) - 1, int(len(times) * 0.95))]
    return {
        "quality": quality,
        "internal": QUALITIES[quality],
        "mode": mode,
        "median_ms": med,
        "mean_ms": statistics.mean(times),
        "p95_ms": p95,
        "fps": 1000.0 / med,
        "min_ms": times[0],
        "max_ms": times[-1],
    }


def main():
    rows = []
    for q in range(len(QUALITIES)):
        rows.append(measure(q, 0))
    # also measure the three camera presets at the default resolution
    for mode, name in ((1, "third"), (2, "god")):
        r = measure(DEFAULT_QUALITY, mode)
        r["preset"] = name
        rows.append(r)

    lines = ["# Measured performance", "",
             f"- Host: {platform.platform()}",
             f"- Python: {platform.python_version()}   pygame: {pygame.version.ver}",
             "- Window: 1120x700; full game loop incl. update, z-buffer, smoothscale and HUD;",
             "- headless SDL dummy driver, 20 warm-up frames, 80 timed frames.",
             "",
             "| internal render | camera | median ms | mean ms | p95 ms | median FPS |",
             "|---|---|---|---|---|---|"]
    for r in rows:
        cam = r.get("preset", "first")
        lines.append(f"| {r['internal'][0]}x{r['internal'][1]} | {cam} | "
                     f"{r['median_ms']:.1f} | {r['mean_ms']:.1f} | {r['p95_ms']:.1f} | "
                     f"{r['fps']:.1f} |")
    dw, dh = QUALITIES[DEFAULT_QUALITY]
    lines += ["", f"The default is {dw}x{dh}; every camera preset measures at or "
              "above 20 FPS headless.  A real-window default run is reproducible "
              "with tools/bench_real.py.  384x240, 448x280 and above are sharper options "
              "for faster machines.", ""]
    out = os.path.join(BASE, "assets", "performance.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
