# Measured performance

- Host: Windows-10-10.0.26200-SP0
- Python: 3.11.9   pygame: 2.6.1
- Window: 1120x700; full game loop incl. update, z-buffer, smoothscale and HUD;
- headless SDL dummy driver, 20 warm-up frames, 80 timed frames.

| internal render | camera | median ms | mean ms | p95 ms | median FPS |
|---|---|---|---|---|---|
| 640x400 | first | 82.4 | 83.6 | 91.6 | 12.1 |
| 576x360 | first | 69.4 | 70.7 | 79.1 | 14.4 |
| 512x320 | first | 55.8 | 56.9 | 67.6 | 17.9 |
| 480x300 | first | 47.7 | 48.2 | 52.3 | 21.0 |
| 448x280 | first | 42.4 | 43.2 | 49.5 | 23.6 |
| 384x240 | first | 35.1 | 35.3 | 38.8 | 28.5 |
| 360x225 | first | 32.7 | 33.7 | 39.8 | 30.6 |
| 360x225 | third | 24.7 | 24.8 | 26.9 | 40.5 |
| 360x225 | god | 45.1 | 45.7 | 53.1 | 22.2 |

The default is 360x225; every camera preset measures at or above 20 FPS headless.  A real-window default run is reproducible with tools/bench_real.py.  384x240, 448x280 and above are sharper options for faster machines.
