"""Convenience launcher for the castle maze.

Run with the bundled Python (or any Python 3.10+ with pygame installed):

    python main.py

Pygame is vendored in ./vendor as a fallback for the bundled runtime.  The
installed pygame is preferred: the vendored copy is built for Python 3.12,
so putting it first would shadow a working 3.11/3.13 install.
"""

import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))  #取得项目根目录 get the project root
if BASE not in sys.path:
    sys.path.insert(0, BASE)

try:
    import pygame  # noqa: F401  (prefer the interpreter's own pygame)
except ImportError:
    VENDOR = os.path.join(BASE, "vendor")
    if VENDOR not in sys.path:
        sys.path.insert(0, VENDOR)

from game.app import main  #导入游戏入口函数 import the game entry point

if __name__ == "__main__":
    main()
