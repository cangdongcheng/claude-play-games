"""The ground reader: which tiles around me are solid, platform, liquid or empty, from one picture of the game.

    eye = Ground(); grid, sure = eye.read(live(picture))      picture: the whole game screen (RGB). grid[y, x] holds EMPTY SOLID PLATFORM WATER DARK
    eye.at = (fx, fy): tile x, y of the grid covers the screen from (x + fx) to (x + fx + 1) tiles of 1/120 of its width

It looks at each tile (8x8 points) and, coarser, at the 7x7 tiles around it; a small neural network (ground.npz) decides. Trained and tested
on my own films (ground_lab/). DARK means: too dark to tell. Ask my memory of the place (or light a torch), never guess.
"""
import os
import numpy as np
from PIL import Image

EMPTY, SOLID, PLATFORM, WATER, DARK = range(5); NAMES = ["empty", "solid", "platform", "water", "dark"]
HERE = os.path.dirname(os.path.abspath(__file__)); N, R = 8, 3         # points per tile, tiles of surroundings on each side
ACROSS = 120.0                                                        # tiles across the whole screen (1920 points of 16)
DIM = 7.0                                                             # mean light (0..255) under which a tile counts as dark


def cut(im, fx, fy):
    """The picture cut into whole tiles. fx, fy: where the first tile border lies, in tiles (0..1). Returns [rows, columns, 8, 8, 3]"""
    w, h = im.size; s = w / ACROSS; nx, ny = int(ACROSS - fx), int(h / s - fy)
    a = np.asarray(im.resize((nx * N, ny * N), Image.BOX, box=(fx * s, fy * s, (fx + nx) * s, (fy + ny) * s)))
    return a.reshape(ny, N, nx, N, 3).transpose(0, 2, 1, 3, 4)


BLACK = 8                                                             # the live picture is this much lighter in the shadows than my films


def live(picture):
    """A picture straight from the screen, made to look like the films I learned from. Without it dim earth was read as air (93.7 % instead of 98.8 %)."""
    a = picture.astype(np.float32) - BLACK; return np.clip(a * (255 / (255 - BLACK)), 0, 255).astype(np.uint8)


def light(t):
    return t.mean((2, 3, 4))


def features(t, rows, cols):
    """One line of numbers for each wanted tile."""
    q = np.log2(t.astype(np.float32) + 6) - 4.5; g = q.mean(4); ny, nx = t.shape[:2]
    c = np.concatenate([q.mean((2, 3)), g.std((2, 3))[..., None], np.abs(np.diff(g, axis=3)).mean((2, 3))[..., None], np.abs(np.diff(g, axis=2)).mean((2, 3))[..., None]], 2)
    c = np.pad(c, ((R, R), (R, R), (0, 0)), mode="edge"); out = [q[rows, cols].reshape(len(rows), -1)]
    for j in range(2 * R + 1):
        for i in range(2 * R + 1):
            out.append(c[rows + j, cols + i])
    return np.concatenate(out, 1)


M, Q = 12, 20                                                         # the grid finder: points per tile, width of its little patches


def patches(im, ox, oy, n, rng):
    """Little grey patches, one per tile cell, from a raster that begins at ox, oy (in tiles). The most structured ones first."""
    s = im.size[0] / ACROSS; high = im.size[1] / s; nx, ny = 117, int(high) - 3       # 67.5 or 75 tiles high
    a = np.asarray(im.resize((nx * M, ny * M), Image.BOX if s >= M else Image.BILINEAR, box=(ox * s, oy * s, (ox + nx) * s, (oy + ny) * s))).astype(np.float32)
    l = np.log2(a.sum(2) + 12); r, c = np.mgrid[3:ny - 3, 2:nx - 3]; r, c = r.ravel(), c.ravel(); x, y = c + ox, r + oy
    ok = ~((y < 6) & (x < 34)) & ~((y < 24) & (x > 98)) & ~((abs(y - high / 2 + .75) < 4) & (abs(x - 59) < 3)); r, c = r[ok], c[ok]       # not the bag, the map, me
    v = np.lib.stride_tricks.sliding_window_view(l, (Q, Q))[r * M, c * M]; m = v.mean((1, 2)); sd = v.std((1, 2)); w = sd * (m > 5)
    p = np.argsort(-(np.minimum(w, .8) + rng.random(len(w)) * .5) * (w > .08))[:n]; p = p[w[p] > .08]
    f = ((v[p] - m[p, None, None]) / (sd[p, None, None] + .1)).reshape(len(p), -1); colour = np.log2(a[r[p] * M + Q // 2, c[p] * M + Q // 2] + 6)
    return np.concatenate([f, colour - 6, m[p, None] - 7, sd[p, None]], 1).astype(np.float32)


def outside(ny, nx, fx, fy, high=67.5):
    """Tiles covered by the quick slots, the minimap, the edge of the picture or my own body."""
    x, y = np.arange(nx) + fx + .5, np.arange(ny) + fy + .5; m = np.zeros((ny, nx), bool)
    m[np.ix_(y < 5.5, x < 33)] = m[np.ix_(y < 23, x > 100)] = m[np.ix_((y > high / 2 - 3) & (y < high / 2 + 1.2), abs(x - 60) < 2.2)] = True      # (the floor under my feet stays visible)
    m[(y < 2) | (y > high - 1.5)] = True; m[:, (x < 1) | (x > 119)] = True; return m


class Ground:
    def __init__(self, path=os.path.join(HERE, "ground.npz")):
        z = np.load(path); self.net = {k[2:]: z[k] for k in z.files if k.startswith("g_")}; self.at = None; self.W = [z[f"w{i}"] for i in range(3)]; self.b = [z[f"b{i}"] for i in range(3)]; self.m, self.s = z["mean"], z["scale"]

    def judge(self, x):
        x = (x - self.m) / self.s
        for i in range(3):
            x = x @ self.W[i] + self.b[i]
            if i < 2:
                np.maximum(x, 0, out=x)
        x = np.exp(x - x.max(1, keepdims=True)); return x / x.sum(1, keepdims=True)

    def phase(self, im):
        """Where the borders of the tiles lie (fx, fy, in tiles): 400 little patches are asked, and vote. None: too dark to tell."""
        f = patches(im, 0, 0, 400, np.random.default_rng(0)); z = self.net; out = []
        if len(f) < 8:
            return None
        for axis in "xy":
            x = (f - z["mean"]) / z["scale"]
            for i in range(3):
                x = x @ z[f"{axis}w{i}"] + z[f"{axis}b{i}"]
                if i < 2:
                    np.maximum(x, 0, out=x)
            x -= x.max(1, keepdims=True); x -= np.log(np.exp(x).sum(1, keepdims=True)); v = np.maximum(x, -5).sum(0)
            v = np.convolve(np.r_[v[-1], v, v[0]], [.25, .5, .25], "valid"); n = len(v); i = int(v.argmax()); a, b = v[i - 1], v[(i + 1) % n]
            out.append(-(i + .5 + np.clip((a - b) / (2 * (a + b - 2 * v[i]) + 1e-9), -.5, .5)) / n % 1)
        return out

    def read(self, picture, at=None, near=None):
        """near = (left, top, right, bottom) in tiles: read only this part, the rest stays DARK"""
        im = picture if isinstance(picture, Image.Image) else Image.fromarray(picture)
        self.at = at or self.phase(im) or self.at or (0, 0); fx, fy = self.at; t = cut(im, fx, fy)
        seen = (light(t) > DIM) & ~outside(*t.shape[:2], fx, fy, im.size[1] / im.size[0] * ACROSS)
        if near:
            y, x = np.arange(seen.shape[0]) + fy, np.arange(seen.shape[1]) + fx; seen &= ((y >= near[1]) & (y < near[3]))[:, None] & ((x >= near[0]) & (x < near[2]))
        r, c = np.nonzero(seen)
        grid = np.full(seen.shape, DARK, np.uint8); sure = np.zeros(seen.shape, np.float32)
        if len(r):
            p = self.judge(features(t, r, c)); grid[r, c] = p.argmax(1); sure[r, c] = p.max(1)
        self.doubt = self.doubtful(grid, t); return grid, sure

    @staticmethod
    def doubtful(grid, t, void=6):
        """"Solid" tiles, one thick, over a deep void, that look just like the back wall below them: maybe there is no floor at all.
        An open shaft under the sky was read as solid in 62 of 62 bright pictures. As a general rule this would be wrong seven times
        out of eight (thin earth looks like that), so it only warns: land.py puts a fence there, nothing else believes it."""
        out = np.zeros(grid.shape, bool); h = len(grid); e = grid == EMPTY; below = np.zeros_like(out); below[:h - void] = np.logical_and.reduce([e[1 + k:h - void + 1 + k] for k in range(void)])
        for r, c in zip(*np.nonzero((grid == SOLID) & below)):
            a, b = t[r, c, N // 2:].astype(np.float32).mean((0, 1)), t[r + 1:r + 3, c].astype(np.float32).mean((0, 1, 2)); light_ = b.mean()
            out[r, c] = light_ > 12 and np.abs(a - b).sum() / (light_ * 3 + 6) < .9
        return out
