"""What the ground around me means for the fight: is a wall in the way of my arrow, and where does the floor end?

The ground reader (ground.py) runs here in a thread of its own, on the tiles around me; player.py asks:
    land.blocked(x, y)        a wall between me and this place? (reference pixels from me)
    land.fences()             (left, right): land x where a deep hole begins, or -1e9 / 1e9
What is dark is unknown, and unknown changes nothing: then the fighter does what it did before.
"""
import threading, time
import numpy as np
import ground as G

TILE, ME = 12.14, (60.0, 33.4)                         # I stand in the middle of the picture (in tiles)
FEET = 1.35                                            # from my middle down to the floor
DEEP, REACH = 12, 14                                   # a fall of 12 tiles is a hole; as far as I look ahead
WIDE, UP, DOWN = 31, 17, 33                            # tiles around me that are read


def cells(grid, at, doubt=None):
    """(a doubtful floor over a void counts as none) grid with my own body taken out of the way, as a fast look-up: outside the picture is DARK"""
    h, w = grid.shape; g = (grid if doubt is None else np.where(doubt, G.EMPTY, grid)).tolist(); bx, by = ME[0] - at[0], ME[1] + FEET - at[1]
    def look(r, c):
        if not (0 <= r < h and 0 <= c < w):
            return G.DARK
        v = g[r][c]
        return G.EMPTY if v == G.DARK and abs(c + .5 - bx) < 2.4 and by - 5 < r + .5 < by + .3 else v
    return look


def drop(look, x, y, side, speed):
    """I run off an edge at x with my feet at y: how deep do I fall, and where do I land? (tiles; the game's own gravity) None: unknown or water"""
    v = 0; y0 = y; vx = side * speed; hard = (G.SOLID, G.PLATFORM)
    for _ in range(150):
        v = min(v + 90 * .02, 37); nx = x + vx * .02; front = int(np.floor(nx + side * .6)); feet = int(np.floor(y - .05))
        if any(look(feet - k, front) == G.SOLID for k in (0, 1, 2)):
            vx = 0
        else:
            x = nx
        y += v * .02; under = [look(int(np.floor(y)), int(np.floor(x + e))) for e in (-.6, .6)]
        if any(u in hard for u in under):
            return int(np.floor(y)) - y0, x
        if G.WATER in under:
            return None
        if G.DARK in under:
            return (DEEP, x) if y - y0 >= 7 else None       # seven tiles down and then darkness: I do not jump into that
    return y - y0, x


def walk(grid, at, side, doubt=None):
    """Walk over the picture in my mind. (tiles from me to the edge of the first deep hole on this side, or None; how far the floor is surely good)"""
    look = cells(grid, at, doubt); hard = (G.SOLID, G.PLATFORM); x = ME[0] - at[0]; c0 = int(np.floor(x)); start = int(round(ME[1] + FEET - at[1]))
    floor = next((start + k for k in (0, 1, -1, 2) if any(look(start + k, int(np.floor(x + e))) in hard for e in (-.6, 0, .6))), None)
    if floor is None:
        return None, 0
    c = c0; safe = lambda: max(0, abs(c - c0) - 1.5)
    while True:
        c += side
        if abs(c - c0) > REACH:
            return None, safe()
        top = floor
        while look(top - 1, c) == G.SOLID:                  # a step or a wall: over it, if I can jump that high
            top -= 1
            if floor - top > 6:
                return None, safe()
        if top < floor:
            floor = top; continue
        y = floor
        while y < floor + 3 and look(y, c) == G.EMPTY:
            y += 1
        if look(y, c) in hard:
            floor = y; continue
        if look(y, c) != G.EMPTY:
            return None, safe()
        edge = c + (0 if side > 0 else 1); lands = [drop(look, edge + side * .6, floor, side, v) for v in (11.2, 5)]
        if any(q is not None and q[0] >= DEEP for q in lands):
            return max(0, (edge + at[0] - ME[0]) * side), safe()
        if None in lands:
            return None, safe()
        c = int(np.floor(lands[0][1])); floor += int(lands[0][0])


def wall(grid, at, dx, dy):
    """How many solid tiles the straight line from me to dx, dy (in tiles) crosses; not counted: the last one before the target."""
    far = np.hypot(dx, dy); n = int(far * 3)
    if far < 2.5:
        return 0
    s = np.linspace(1.2 / far, 1 - 1.3 / far, max(n, 2)); c = np.floor(ME[0] + dx * s - at[0]).astype(int); r = np.floor(ME[1] + dy * s - at[1]).astype(int)
    ok = (r >= 0) & (r < grid.shape[0]) & (c >= 0) & (c < grid.shape[1]); r, c = r[ok], c[ok]
    return len({(a, b) for a, b in zip(r, c) if grid[a, b] == G.SOLID})


class Land:
    def __init__(self, screen, feel):
        self.s, self.feel, self.eye = screen, feel, G.Ground(); self.seen = None; self.n = 0; self.spent = 0; self.edge = (None, None, 0); self.view = None; self.born = 0; self.holes = []
        threading.Thread(target=self.work, daemon=True).start()

    def offer(self):
        """After every look: this picture was taken at this place. Both in one go, or the holes would lie a tile beside."""
        self.view = self.s.all, self.s.time, self.feel.x - self.feel.shift[0], self.feel.y - self.feel.shift[1]

    def forget(self):
        """I am somewhere else now (bed, mirror)."""
        self.born = time.time() + .1; self.edge = (None, None, 0); self.view = None; self.holes = []

    def work(self):
        while True:
            if self.view is None or self.seen and self.view[1] == self.seen[4]:
                time.sleep(.03); continue
            all_, when, x, y = self.view
            t = time.time()
            try:
                grid, _ = self.eye.read(G.live(all_), near=(ME[0] - WIDE, ME[1] - UP, ME[0] + WIDE, ME[1] + DOWN))
                self.seen = grid, tuple(self.eye.at), x, y, when, self.eye.doubt; self.n += 1; self.spent = time.time() - t
            except Exception as e:                          # the fight must go on without me
                print("land:", repr(e), flush=True); time.sleep(2)
            time.sleep(max(.05, self.spent * .6))

    def here(self, most=.9):
        """The newest reading, if fresh, and how far I moved since."""
        q = self.seen
        if q is None or self.s.time - q[4] > most or q[4] < self.born:
            return None
        return q[0], q[1], (self.feel.x - self.feel.shift[0] - q[2]) / TILE, (self.feel.y - self.feel.shift[1] - q[3]) / TILE

    def pond(self, side, wide=12):
        """Open water on that side, from my knees to nine tiles below, before the next wall? Piranhas live there (death 23)."""
        q = self.here()
        if q is None:
            return False
        grid, at, mx, my = q; x, y = int(ME[0] - at[0] + mx), int(round(ME[1] + FEET - at[1] + my)); n = 0
        for k in range(1, wide):
            c = x + side * k; column = [grid[r, c] for r in range(max(0, y - 2), min(grid.shape[0], y + 9))] if 0 <= c < grid.shape[1] else []
            if len(column) > 2 and column[0] == column[1] == G.SOLID:
                break
            for v in column:
                if v in (G.SOLID, G.PLATFORM):
                    break                                  # water under the floor does not count
                n += v == G.WATER
        return n > 14

    def blocked(self, dx, dy):
        q = self.here()
        if q is None:
            return False
        grid, at, mx, my = q; return wall(grid, (at[0] - mx, at[1] - my), dx / TILE, dy / TILE) >= 2

    def fences(self, grounded):
        """Holes are remembered. Seen once is enough; only three readings in a row that walk right over the place delete one.
        (17 Dec, live: the eye saw the edge exactly, blinked once, and the legs walked in.)"""
        q = self.here(); f = self.feel; X, Y = f.x - f.shift[0], f.y - f.shift[1]
        if q is not None and grounded and abs(q[3]) < .6 and self.seen[4] != self.edge[2]:
            p = self.seen; self.edge = (None, None, p[4])
            for side in (-1, 1):
                far, safe = walk(p[0], p[1], side, p[5]); x = p[2] + side * far * TILE if far is not None else None
                same = [h for h in self.holes if h[0] == side and abs(h[2] - p[3]) < 5 * TILE]
                if x is not None:
                    old = next((h for h in same if abs(h[1] - x) < 2.5 * TILE), None)
                    if old:
                        old[1], old[2], old[3] = .5 * old[1] + .5 * x, p[3], 0
                    else:
                        self.holes.append([side, x, p[3], 0])
                for h in same:
                    if 0 < (h[1] - p[2]) * side < (safe - 2) * TILE:
                        h[3] += 1
            self.holes = [h for h in self.holes if h[3] < 3][-40:]
        near = lambda side: [h[1] for h in self.holes if h[0] == side and (h[1] - X) * side > -8 and abs(h[1] - X) < 22 * TILE and -4 * TILE < h[2] - Y < 8 * TILE]
        l, r = near(-1), near(1); return max(l) + f.shift[0] if l else -1e9, min(r) + f.shift[0] if r else 1e9

    def draw(self, left, right):
        """Every reported hole leaves a picture, eyes/hole_HHMMSS.jpg: green solid, orange platform, red line = here I stop."""
        import os
        from PIL import Image, ImageDraw
        q = self.here()
        if q is None:
            return
        grid, at, mx, my = q; im = Image.fromarray(self.s.all[::2, ::2].copy()); d = ImageDraw.Draw(im); k = im.size[0] / G.ACROSS
        for r, c in zip(*np.nonzero((grid > 0) & (grid < 4))):
            x, y = (c + at[0] - mx) * k, (r + at[1] - my) * k; d.rectangle((x, y, x + k - 1, y + k - 1), outline={1: (40, 255, 90), 2: (255, 150, 0), 3: (60, 160, 255)}[int(grid[r, c])])
        for e in (left, right):
            if abs(e) < 1e4:
                d.line((ME[0] * k + e / TILE * k, 180, ME[0] * k + e / TILE * k, 420), fill=(255, 0, 0), width=2)
        os.makedirs("eyes", exist_ok=True); im.save(time.strftime("eyes/hole_%H%M%S.jpg"))
