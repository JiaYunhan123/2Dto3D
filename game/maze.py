"""Procedural maze on a 17x11 grid with N/E/S/W wall flags.

Ported from the supplied Start2Dto3D.py (iterative DFS with backtracking) so
the wall topology, the start/finish openings and the neighbour queries stay
identical to the original 2D game.
"""

COLS, ROWS = 17, 11
START_CELL = (0, ROWS // 2)
FINISH_CELL = (COLS - 1, ROWS // 2)

N, E, S, W = 1, 2, 4, 8  #中文 四个方向的墙用四位二进制标记 English the four wall directions are four bit flags
DIRS = {"N": (0, -1, N, S), "E": (1, 0, E, W), "S": (0, 1, S, N), "W": (-1, 0, W, E)}  #中文 方向、步长和相反墙位的映射 English direction, step and opposite wall bit


class Maze:
    def __init__(self, cols=COLS, rows=ROWS):
        self.cols = cols
        self.rows = rows
        self.walls = [[N | E | S | W for _ in range(cols)] for _ in range(rows)]

    # ------------------------------------------------------------------
    def generate(self, rng, carve=0.22):
        """Iterative DFS. ``carve`` breaks extra walls; a lower value keeps
        the smaller garden maze closer to one clear route with fewer forks."""
        cols, rows = self.cols, self.rows
        for r in range(rows):
            for c in range(cols):
                self.walls[r][c] = N | E | S | W
        cell = START_CELL
        visited = {cell}
        stack = [cell]
        while stack:
            c, r = stack[-1]
            options = []
            for name, (dc, dr, bit, opposite) in DIRS.items():
                nc, nr = c + dc, r + dr
                if 0 <= nc < cols and 0 <= nr < rows and (nc, nr) not in visited:
                    options.append((name, nc, nr, bit, opposite))
            if not options:
                stack.pop()
                continue
            name, nc, nr, bit, opposite = rng.choice(options)
            self.walls[r][c] &= ~bit  #中文 打通当前格与邻居之间的墙 English remove the wall between the current cell and its neighbour
            self.walls[nr][nc] &= ~opposite
            visited.add((nc, nr))
            stack.append((nc, nr))
        # extra loops: knock down walls between already connected regions
        extra = int(carve * cols * rows / 2)
        for _ in range(extra):
            c, r = rng.randrange(cols), rng.randrange(rows)
            name = rng.choice(list(DIRS))
            dc, dr, bit, opposite = DIRS[name]
            nc, nr = c + dc, r + dr
            if 0 <= nc < cols and 0 <= nr < rows and self.walls[r][c] & bit:
                self.walls[r][c] &= ~bit
                self.walls[nr][nc] &= ~opposite
        # The royal finish portal faces north, so always keep that approach
        # clear even when the DFS happened to close the finish cell's north side.
        fc, fr = FINISH_CELL
        if fr > 0:
            self.walls[fr][fc] &= ~N
            self.walls[fr - 1][fc] &= ~S  #中文 保证终点北侧入口始终畅通 English keep the finish's north approach open

    # ------------------------------------------------------------------
    def available_neighbours(self, cell):
        c, r = cell
        out = []
        for name, (dc, dr, bit, _opp) in DIRS.items():
            nc, nr = c + dc, r + dr
            if 0 <= nc < self.cols and 0 <= nr < self.rows and not (self.walls[r][c] & bit):
                out.append((nc, nr))
        return out

    def open_dirs(self, cell):
        c, r = cell
        out = []
        for name, (dc, dr, bit, _opp) in DIRS.items():
            nc, nr = c + dc, r + dr
            if 0 <= nc < self.cols and 0 <= nr < self.rows and not (self.walls[r][c] & bit):
                out.append(name)
        return out

    def is_open(self, col, row, direction):
        if not (0 <= col < self.cols and 0 <= row < self.rows):
            return False
        return not (self.walls[row][col] & DIRS[direction][2])

    # ------------------------------------------------------------------
    def wall_boxes(self, wall_h=0.75, thickness=0.16):
        """Return a list of (center, size) axis aligned boxes in world space.

        Follows the original draw_maze() de-duplication rule: emit the north
        wall of every cell, the west wall of every cell, plus the east column
        and the south row.  Openings are simply missing boxes.
        """
        boxes = []
        for r in range(self.rows):
            for c in range(self.cols):
                w = self.walls[r][c]
                if w & N:
                    boxes.append((c + 0.5, wall_h * 0.5, r, (1.0, wall_h, thickness)))
                if w & W:
                    boxes.append((c, wall_h * 0.5, r + 0.5, (thickness, wall_h, 1.0)))
                if c == self.cols - 1 and w & E:
                    boxes.append((c + 1.0, wall_h * 0.5, r + 0.5, (thickness, wall_h, 1.0)))
                if r == self.rows - 1 and w & S:
                    boxes.append((c + 0.5, wall_h * 0.5, r + 1.0, (1.0, wall_h, thickness)))
        return boxes  #中文 每个墙盒都能直接送进渲染器 English each wall box can go straight to the renderer

    # ------------------------------------------------------------------
    def distances(self, start):
        """BFS distance in cells from start (used for placement & minimap)."""
        dist = {start: 0}
        queue = [start]
        for cell in queue:
            d = dist[cell]
            for nb in self.available_neighbours(cell):
                if nb not in dist:
                    dist[nb] = d + 1
                    queue.append(nb)
        return dist  #中文 BFS 距离用于放置苹果和水坑 English BFS distance is used to place apples and puddles
