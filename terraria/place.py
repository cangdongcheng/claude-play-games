"""Where am I, counted in tiles from my bed? Answered from one picture, by the minimap and my own memory of it.

    place = Place(); q = place.where(picture)       picture: the whole game screen (RGB, 16:9); q = (x, y, sure) or None
    place.learn(picture, x, y); place.save()        what I see there goes into the memory, place.npz

The minimap draws a tile 1.05 screen points wide (at 1920 x 1080; measured, not 1.00), and what I once saw stays on it. So all minimaps
I ever saw are pieces of one big picture. I stitch them (learn), and later look where a new piece fits (where). x grows to the right,
y grows downwards, and 0, 0 is where I stand when I wake up in my bed. place.npz is made by ground_lab/place_exam.py.

Only pictures of the screen go in, never the world file: that would show caves I have not found.
When not sure the answer is None: a wrong place is worse than none, because fences and holes hang on it.
"""
import os
import numpy as np
from PIL import Image

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "place.npz")
SCALE, MID, ME = 1.05, (1748, 210), (106, 105)          # screen points per tile; the middle of the minimap at 1920 x 1080; tiles I use around me
BOX = tuple(MID[i % 2] + d * (ME[i % 2] + .5) * SCALE for i, d in enumerate((-1, -1, 1, 1)))
WEST, UP, SIZE = 1400, 420, (1300, 2800)                # the memory: tiles left of and above the bed, (high, wide)
SAME, EDGE = 1.6, (100, 90)                             # what a fitting point is worth; so far (tiles) a new piece may hang over the memory
DIM = 60                                                # darker points (r + g + b) are unknown
LEAD, SHARE, FITS = 150, .02, .3                        # an answer must beat every other place by 150 points and 2 % of all that were compared, and so much of it must fit
COLOURS = np.array([(.25, .31, .44), (.10, .62, .28), (.46, .32, .22), (.36, .34, .30), (.07, .22, .71), (.62, .30, .08), (.50, .42, .08)])   # sky, grass, earth, stone, water, sand, torch


def cut(picture):
    """The minimap, one point per tile, or None when there is none: the full map, a menu, another shape of screen."""
    h, w = picture.shape[:2]; k = w / 1920
    if abs(h - 1080 * k) > 2:
        return None
    rim = picture[int(130 * k):int(290 * k), int(1625 * k):int(np.ceil(1631 * k))].astype(int).max(1)
    if np.mean((rim[:, 0] > 90) & (rim[:, 0] > rim[:, 2] * 1.4)) < .7:             # the golden frame
        return None
    x0, y0, x1, y1 = (int(v * k) + d for v, d in zip(BOX, (-3, -3, 3, 3))); im = Image.fromarray(np.ascontiguousarray(picture[y0:y1, x0:x1]))
    return np.asarray(im.resize((2 * ME[0] + 1, 2 * ME[1] + 1), Image.NEAREST if k == 1 else Image.BILINEAR, tuple(v * k - d for v, d in zip(BOX, (x0, y0, x0, y0)))))


def hidden():
    """Points of the minimap that never show land: my own head, the three buttons, the corner."""
    m = np.zeros((2 * ME[1] + 1, 2 * ME[0] + 1), bool); m[ME[1] - 13:ME[1] + 14, ME[0] - 14:ME[0] + 15] = True; m[-13:, 124:] = True; m[:8, -12:] = True; return m


HIDDEN = hidden()


def kinds(rgb, known):
    """Which of the colours, as shares that sum to 1 (brightness does not count: a cave gets lighter when I come back with a torch)"""
    v = rgb[known].astype(np.float32); v /= v.sum(1, keepdims=True); d = ((v[:, None] - COLOURS.astype(np.float32)) ** 2).sum(2); u = np.exp(-d / .006) + 1e-9
    out = np.zeros((len(COLOURS),) + known.shape, np.float32); out[:, known] = (u / np.sqrt((u ** 2).sum(1, keepdims=True))).T; return out


def half(a):
    h, w = (v // 2 * 2 for v in a.shape[1:]); a = a[:, :h, :w]; return a[:, ::2, ::2] + a[:, 1::2, ::2] + a[:, ::2, 1::2] + a[:, 1::2, 1::2]


class Place:
    def __init__(self, file=FILE):
        self.file = file; self.rgb = np.zeros(SIZE + (3,), np.uint8); self.votes = np.zeros(SIZE, np.uint8); self.ready = None; self.last = None
        if file and os.path.exists(file):
            z = np.load(file); x, y = z["at"]; h, w = z["votes"].shape; self.rgb[y:y + h, x:x + w] = z["rgb"]; self.votes[y:y + h, x:x + w] = z["votes"]

    def box(self):
        y, x = np.nonzero(self.votes.any(1))[0], np.nonzero(self.votes.any(0))[0]; return x[0], y[0], x[-1] + 1, y[-1] + 1

    def save(self, file=None):
        x0, y0, x1, y1 = self.box(); np.savez_compressed(file or self.file, rgb=self.rgb[y0:y1, x0:x1], votes=self.votes[y0:y1, x0:x1], at=(x0, y0))

    def learn(self, picture, x, y):
        """Every point of the memory is a vote: an icon, a dug-out tile or a creature is outvoted later by what stays."""
        m = cut(picture); x, y = WEST + round(x) - ME[0], UP + round(y) - ME[1]
        if m is None or x < EDGE[0] or y < EDGE[1] or y + m.shape[0] + EDGE[1] > SIZE[0] or x + m.shape[1] + EDGE[0] > SIZE[1]:
            return False
        at = slice(y, y + m.shape[0]), slice(x, x + m.shape[1]); old, n = self.rgb[at], self.votes[at].astype(np.int16); a, b = m.astype(np.float32), old.astype(np.float32); la, lb = a.sum(2), b.sum(2)
        new = (la > DIM) & ~HIDDEN; same = new & (n > 0) & (np.abs(a / np.maximum(la, 1)[..., None] - b / np.maximum(lb, 1)[..., None]).sum(2) < .16)
        other = (n > 0) & ~same & ~HIDDEN; n[same] = np.minimum(n[same] + 1, 6); n[other] -= 1      # dark where I remember land: that was an icon, for the map never forgets
        take = new & (n == 0) | same & (la > lb); n[new & (n == 0)] = 1; old[take] = m[take]; old[n == 0] = 0; self.votes[at] = n; self.ready = None; return True

    def prepare(self):
        """Everything about the memory that does not depend on the picture."""
        x0, y0, x1, y1 = self.box(); x0, y0, x1, y1 = x0 - EDGE[0], y0 - EDGE[1], x1 + EDGE[0], y1 + EDGE[1]; known = self.votes[y0:y1, x0:x1] > 0; u = kinds(self.rgb[y0:y1, x0:x1], known)
        all_ = np.concatenate([u * SAME, -known[None].astype(np.float32)]); small = half(all_); shape = tuple(int(np.ceil(v / 16)) * 16 for v in small.shape[1:])
        self.ready = x0, y0, all_.reshape(len(all_), -1).T.copy(), x1 - x0, small.shape[1:], shape, np.fft.rfft2(small, shape)

    def look(self, picture):
        """(x, y, sure, lead over the best other place, share that fits, points compared) without judging it; sure = 1 is just enough for an answer.
        Score, for every place: + a point of the same colour, - another colour, - dark now where I remember land."""
        m = cut(picture)
        if m is None or not self.votes.any():
            return None
        if self.ready is None:
            self.prepare()
        x0, y0, flat, wide, (h, w), shape, F = self.ready; l = m.astype(np.int32).sum(2); see = (l > DIM) & ~HIDDEN; dark = (l < DIM * .7) & ~HIDDEN; H, W = see.shape
        p = np.concatenate([kinds(m, see), (see | dark)[None].astype(np.float32)])
        s = np.fft.irfft2((np.conj(np.fft.rfft2(half(p), shape)) * F).sum(0), shape)[:h - H // 2, :w - W // 2]          # at half size, every place at once
        r, c = np.nonzero(see | dark); p = p[:, r, c].T.copy(); at = r * wide + c; few = p[::7].copy(), at[::7]; found = []
        fit = lambda q, a, b: float(np.vdot(np.take(flat, q[1] + (b * wide + a), axis=0), q[0]))
        for _ in range(4):                                  # the best four places again, to the tile
            j, i = np.unravel_index(int(s.argmax()), s.shape); s[max(0, j - 4):j + 5, max(0, i - 4):i + 5] = -1e9
            tries = [(fit(few, a, b), a, b) for b in range(max(0, 2 * j - 2), 2 * j + 3) for a in range(max(0, 2 * i - 2), 2 * i + 3) if b + H <= len(flat) // wide and a + W <= wide]
            found.append(max((fit((p, at), a, b), a, b) for _, a, b in sorted(tries)[-3:]))          # a seventh of the points chooses, all of them judge
        found.sort(reverse=True); best, a, b = found[0]; n = float((flat[at + b * wide + a, -1] < 0)[see[r, c]].sum()); x, y = a + x0 + ME[0] - WEST, b + y0 + ME[1] - UP
        rest = max((q[0] for q in found[1:] if abs(q[1] - a) > 6 or abs(q[2] - b) > 6), default=0)
        rim = min(a, b, wide - W - a, len(flat) // wide - H - b) < 3          # the best place lies at the end of what I searched: the true one may be beyond (it was, 5 tiles)
        lead = 0 if rim else best - max(0, rest); return int(x), int(y), round(lead / (LEAD + SHARE * n), 2), lead, best / max(1, n), n

    def where(self, picture):
        """(x, y, sure) in tiles from my bed, or None"""
        q = self.last = self.look(picture); return q[:3] if q and q[2] >= 1 and q[4] >= FITS else None
