"""core/mover.py   The fast reading "mover": something MOVES near me, on which side, how far, is it coming. Not its kind.

    small = mover.prep(frame, tile)                    a picture made small (about 3 pixels a tile, grey): the loop keeps these
    t = mover.Tracker(); t.update(small, now, tile_small, pointer=None, swing=False) -> the reading now
    reading: {"W": side, "E": side}, side = {"tiles", "up", "closing", "sure"} | "none" (lit and nothing moving) | "unknown" (dark)
    mover.line(reading)                                one short line for the traces
    mover.py selftest

General means only (no creature's picture, colour or name):
- The land slides when I move: its shift between two pictures is found by matching the whole view (enemy.land_shift). What still
  differs after the land's shift, the screen's own (sky, moon, clouds) and part of it (far backdrops) moved by itself.
- Lighting is taken out: each pixel is compared as its contrast against its neighbourhood (about 3 tiles), so the light of my torch
  sliding over the walls does not count. A cell (one tile) counts only where it is lit in all three pictures: what was black has no
  "before", and a dark side is UNKNOWN, never "nothing there".
- A mover is a group of changed cells of at least SPECK tiles, changed in both picture pairs (0-1 and 1-2), not in my body's box,
  not round the pointer, not in the bar band, the minimap, nor (while use is held) within my swing.
- Closing: the nearest mover's distance over the last ticks (a straight line through them), tiles a second toward me.
"""
import numpy as np
import enemy

STEP_TILE = 3.2            # small pixels a tile (about)
TOP = .12                  # the bar band (hotbar, hearts, buffs): share of the height
MAP = (.80, .34)           # the minimap corner: right of this share of the width, above this share of the height
BOTTOM = .04               # the bottom strip (status text, the speed timer)
BODY = (1.5, 2.5, 3.0)     # my body and what moves with it (held item, tiles I dig, breath, pick-up text): half width, below, above
SWING = 2.6                # tiles round me the swing can reach (left out while use is held)
POINTER = (1.2, 2.8, 3.0, 1.2)   # tiles round the pointer left out: left, right, below, above its tip
GK = .3                    # share of the largest step to a neighbour forgiven (a part-pixel slide of the land moves edges)
TOUCH_OUT = 5             # ... unless at least this many of its cells lie outside my box (something in touch with me)
SELF_TOUCH = True          # a moving group that reaches into my box is me (dust of my digging, my swing, text over my head)
PEAKS = 3                  # view motions tried: the highest peaks of the phase correlation
PEAK_SHARE = .25           # ... a later peak at least this share of the highest
TEXT = (5.0, 1.2, 7.5)     # the lane over my head (pick-up text, the breath meter): half width, from, to (tiles up)
JIT = 0                    # small pixels of slide tried round each view motion (part-pixel slides of the land)
LITMIN = 14.0              # a cell is seen (not black) when its brightest small pixel in the three pictures is at least this
LITPIX = 10.0              # a pixel's change counts only when it is at least this bright in one of the two pictures
THR = .35                   # a pixel changed: |b - a| > THR * (the brighter local mean + EPS) (light taken out)
RATIO = 0.0                # ... and the two local means are alike (darker >= RATIO * brighter): not light coming or going
FLOOR = 0.0                # ... and both local means at least this (a place that was black has no "before": light coming)
BLUR = 1.5                 # tiles: the local mean's half width
EPS = 8.0
FILL = .15                 # share of a cell's pixels changed for the cell to count
SPECK = 2                  # cells (tiles) a mover covers at least
BIG = 12                   # cells: a larger changed group is light, not a thing
REACH = 20.0               # tiles: farther movers are not reported
PAIR = .27                 # s between the three pictures compared
NEAR = 8.0
DARKSIDE = .6              # a side is unknown when at least this share of its cells within NEAR tiles is not lit


def prep(frame, tile):
    """Grey, about STEP_TILE pixels a tile. frame: H x W x 3 uint8 (any size); tile: pixels a tile across."""
    step = max(1, int(round(tile / STEP_TILE)))
    a = frame[::step, ::step]
    return (a.mean(2) if a.ndim == 3 else a).astype(np.uint8)


def _blur(a, r):
    """Box mean over (2r+1)^2 by cumulative sums (edges: the part inside)."""
    p = np.pad(a, r, mode="edge").cumsum(0).cumsum(1)
    p = np.pad(p, ((1, 0), (1, 0)))
    n = 2 * r + 1
    return (p[n:, n:] - p[:-n, n:] - p[n:, :-n] + p[:-n, :-n]) / (n * n)


_HANN = {}


def land_shift(a, b, top, maxs=40, k=None):
    """The view's own motions between two pictures: [(dx, dy), ...] small pixels that move a onto b, the land's slide first. By
    phase correlation of the view below the bar band: its highest peaks (the land, and by day the backdrop layers that slide at part
    of the land's speed), each refined to the nearest pixel by the mean difference. No motion is always tried by the caller."""
    k = PEAKS if k is None else k
    A, B = a[top:], b[top:]
    key = A.shape
    if key not in _HANN: _HANN[key] = np.outer(np.hanning(key[0]), np.hanning(key[1])).astype(np.float32)
    wdw = _HANN[key]
    FA = np.fft.rfft2((A - A.mean()) * wdw); FB = np.fft.rfft2((B - B.mean()) * wdw)
    R = FB * np.conj(FA); R /= np.abs(R) + 1e-6
    c = np.fft.irfft2(R, s=key)
    m = maxs // 2 + 2
    def err(sx, sy):
        if abs(sx) >= A.shape[1] // 2 - m or abs(sy) >= A.shape[0] // 2 - m: return 1e9
        y0, y1, x0, x1 = m + abs(sy), A.shape[0] - m - abs(sy), m + abs(sx), A.shape[1] - m - abs(sx)
        return float(np.abs(B[y0:y1, x0:x1] - A[y0 - sy:y1 - sy, x0 - sx:x1 - sx]).mean())
    out = []; top_v = None; main = None
    for _ in range(k):
        iy, ix = np.unravel_index(int(np.argmax(c)), c.shape); v = c[iy, ix]
        if top_v is None: top_v = v
        elif v < PEAK_SHARE * top_v: break
        c[max(0, iy - 2):iy + 3, max(0, ix - 2):ix + 3] = -1e9
        dy = iy if iy <= key[0] // 2 else iy - key[0]; dx = ix if ix <= key[1] // 2 else ix - key[1]
        if abs(dx) > maxs or abs(dy) > maxs: continue
        best = min(((err(dx + i, dy + j), dx + i, dy + j) for i in (-1, 0, 1) for j in (-1, 0, 1)), key=lambda q: q[0])
        sh = (best[1], best[2])
        if main is None:                              # the highest peak: the land
            main = sh
            if sh != (0, 0): out.append(sh)
            continue
        mx, my = main; n2 = mx * mx + my * my          # a later peak counts only as a backdrop layer: part of the land's slide, same way
        if n2 == 0 or sh in out or sh == (0, 0): continue
        f = (sh[0] * mx + sh[1] * my) / n2; perp = abs(sh[0] * my - sh[1] * mx) / n2 ** .5
        if 0 < f < 1 and perp <= 2: out.append(sh)
    return out or [(0, 0)]


def _grad(g):
    """The largest step to a neighbour (4 ways): how much a part-pixel slide of the land can change this pixel."""
    d = np.zeros_like(g); x = np.abs(np.diff(g, axis=1)); y = np.abs(np.diff(g, axis=0))
    d[:, 1:] = np.maximum(d[:, 1:], x); d[:, :-1] = np.maximum(d[:, :-1], x)
    d[1:] = np.maximum(d[1:], y); d[:-1] = np.maximum(d[:-1], y); return d


def _contrast(g, r):
    mu = _blur(g, r); return (g - mu) / (mu + EPS), mu


def _cells(m, ch, cw):
    h, w = m.shape; H, W = h // ch, w // cw
    return m[:H * ch, :W * cw].reshape(H, ch, W, cw).mean(axis=(1, 3))


def moving(smalls, ts, pointer=None, swing=False, dbg=None):
    """The moving groups on the newest of three small pictures (oldest first): list of (dist, east, up, cells), and the dark share
    per side. ts: tile in small pixels. pointer: (east, up) tiles of the pointer from my body's middle, or None."""
    g0, g1, g2 = (s.astype(np.float32) for s in smalls[-3:])
    h, w = g2.shape; top = int(TOP * h)
    lift = lambda g: np.sqrt(g) * 15.97
    S12 = land_shift(lift(g1), lift(g2), top); S01 = land_shift(lift(g0), lift(g1), top); s12, s01 = S12[0], S01[0]
    r = max(2, int(round(BLUR * ts)))
    def changed(a, b, S):
        """b against a shifted by the view's own motions: changed pixels, on b's grid."""
        mb = _blur(b, r); out = None; gb = _grad(b) if GK else None
        cands = {(0, 0)} | {tuple(x) for x in S} | {(int(round(x[0] / 2)), int(round(x[1] / 2))) for x in S[:1]}
        cands = {(x + i, y + j) for x, y in cands for i in range(-JIT, JIT + 1) for j in range(-JIT, JIT + 1)}   # part-pixel slides
        for sx, sy in cands:
            a_ = enemy._shift(a, sx, sy); ma = _blur(a_, r); hi = np.maximum(ma, mb)
            tol = THR * (hi + EPS) + (GK * np.maximum(gb, _grad(a_)) if GK and (sx, sy) != (0, 0) else 0)   # standing: no slide to forgive
            c = (np.abs(b - a_) > tol) & ((np.minimum(ma, mb) + EPS) >= RATIO * (hi + EPS)) & (np.minimum(ma, mb) >= FLOOR) & (np.maximum(a_, b) >= LITPIX)
            out = c if out is None else (out & c)
        return out
    ch = cw = max(1, int(round(ts)))
    c12 = changed(g1, g2, S12)
    c01 = enemy._shift(changed(g0, g1, S01).astype(np.uint8), *s12) > 0     # pair 0-1 brought onto the newest picture's grid
    a12 = _cells(c12.astype(np.float32), ch, cw) >= FILL
    a01 = _cells(c01.astype(np.float32), ch, cw) >= FILL
    near01 = a01.copy()
    near01[1:] |= a01[:-1]; near01[:-1] |= a01[1:]; n2 = near01.copy(); n2[:, 1:] |= near01[:, :-1]; n2[:, :-1] |= near01[:, 1:]
    act = a12 & n2
    bright = np.maximum(np.maximum(enemy._shift(enemy._shift(g0, *s01), *s12), enemy._shift(g1, *s12)), g2)
    H, W = act.shape
    litc = bright[:H * ch, :W * cw].reshape(H, ch, W, cw).max(axis=(1, 3)) >= LITMIN
    cy, cx = h / 2.0, w / 2.0
    ys = (cy - (np.arange(H) + .5) * ch) / ts; xs = ((np.arange(W) + .5) * cw - cx) / ts
    X, Y = np.meshgrid(xs, ys)
    R, C = np.meshgrid(np.arange(H) * ch, np.arange(W) * cw, indexing="ij")      # top-left small pixel of each cell
    keep = (R >= top) & ~((R < MAP[1] * h) & (C > MAP[0] * w)) & (R + ch <= (1 - BOTTOM) * h)
    me = (np.abs(X) <= BODY[0]) & (Y >= -BODY[1]) & (Y <= BODY[2])
    keep &= ~((np.abs(X) <= TEXT[0]) & (Y >= TEXT[1]) & (Y <= TEXT[2]))
    if swing: me |= (X ** 2 + (Y - .3) ** 2) <= SWING ** 2
    act_me = act & keep                              # before my box is taken out: a group touching my box is me (or on me)
    if pointer is not None:                          # the pointer's tip; its picture (and the item drawn with it) hangs right and down
        px, py = pointer; keep &= ~((X >= px - POINTER[0]) & (X <= px + POINTER[1]) & (Y >= py - POINTER[2]) & (Y <= py + POINTER[3]))
    act &= keep
    touch = np.zeros_like(act)
    if SELF_TOUCH:
        for grp in enemy._blobs(act_me):
            if any(me[r_, c_] for r_, c_ in grp) and sum(not me[r_, c_] for r_, c_ in grp) < TOUCH_OUT:
                for r_, c_ in grp: touch[r_, c_] = True
    keep &= ~me; act &= ~me & ~touch
    if dbg is not None: dbg.update(act=act, litc=litc, keep=keep, X=X, Y=Y, s12=s12, d12=c12.astype(np.float32))
    out = []
    for grp in enemy._blobs(act):
        if len(grp) < SPECK or len(grp) > BIG: continue          # too big: light coming or going (a torch placed), not a creature
        d = [((X[r_, c_] ** 2 + Y[r_, c_] ** 2) ** .5, X[r_, c_], Y[r_, c_]) for r_, c_ in grp]
        dist, x, y = min(d)
        if dist > REACH: continue
        out.append((float(dist), float(x), float(y), len(grp)))
    out.sort()
    side_dark = {}
    for side, sel in (("W", (X < -BODY[0]) & (X >= -NEAR)), ("E", (X > BODY[0]) & (X <= NEAR))):
        sel = sel & (np.abs(Y) <= 5) & keep
        side_dark[side] = float(1 - litc[sel].mean()) if sel.any() else 1.0
    return out, side_dark


class Tracker:
    """Keeps the last small pictures and the nearest mover per side over time (closing speed, how sure)."""
    KEEP = 1.2         # s: a side's track is kept this long
    def __init__(self): self.pics = []; self.track = {"W": [], "E": []}

    def update(self, small, now, ts, pointer=None, swing=False):
        """One tick: the newest small picture and the game time. The three pictures used are the newest and the ones nearest to
        PAIR and 2 PAIR s before it (a slow walker moves too little in .1 s to be told from the film's own noise)."""
        self.pics = [(t, p) for t, p in self.pics if now - t <= 2 * PAIR + .15] + [(now, small)]
        for s in self.track: self.track[s] = [(t, d, x, y) for t, d, x, y in self.track[s] if now - t <= self.KEEP]
        pick = []
        for k in (2, 1):
            t_, p_ = min(self.pics[:-1], key=lambda q: abs(q[0] - (now - k * PAIR)), default=(None, None))
            if t_ is None or abs(t_ - (now - k * PAIR)) > .6 * PAIR or (pick and t_ <= pick[-1][0]): return None
            pick.append((t_, p_))
        found, dark = moving([p for _, p in pick] + [small], ts, pointer, swing)
        seen = {"W": None, "E": None}
        for dist, x, y, n in found:
            s = "E" if x > 0 else "W"
            if seen[s] is None: seen[s] = (dist, x, y, n)
        out = {}
        for s in ("W", "E"):
            if seen[s] is not None:
                dist, x, y, n = seen[s]; self.track[s].append((now, dist, x, y))
                tr = self.track[s]
                closing = 0.0
                if len(tr) >= 2 and tr[-1][0] - tr[0][0] > .15:
                    t_ = np.array([q[0] for q in tr]); d_ = np.array([q[1] for q in tr])
                    closing = float(-np.polyfit(t_ - t_[0], d_, 1)[0])
                sure = min(1.0, .3 + .15 * n + .2 * (len(tr) - 1))
                out[s] = {"tiles": round(dist, 1), "up": round(y, 1), "east": round(x, 1), "closing": round(closing, 1), "sure": round(sure, 2)}
            else:
                out[s] = "unknown" if dark[s] >= DARKSIDE else "none"
        return out


def line(v):
    if v is None: return "mover: unknown (fewer than 3 pictures)"
    def one(s, x):
        if isinstance(x, str): return f"{s} {x}"
        return f"{s} {x['tiles']:.0f}t ({x['up']:+.0f} up) closing {x['closing']:+.0f}/s sure {x['sure']:.1f}"
    return "mover: " + " | ".join(one(s, v[s]) for s in ("W", "E"))


def selftest():
    rng = np.random.default_rng(1)
    land = np.kron(rng.random((95, 175, 3)) * 120 + 60, np.ones((8, 8, 1))).astype(np.uint8)   # lit blocks, like tiles
    t = 1280 / 120
    def pic(k, cx):
        f = land[20:740, 20 + 3 * k:1300 + 3 * k].copy()
        if cx is not None: f[330:362, cx:cx + 21] = 250
        return f
    tr = Tracker(); v = None
    for k in range(9): v = tr.update(prep(pic(k, 800 - 12 * k), t), k * .1, t / 3)
    assert isinstance(v["E"], dict) and v["W"] == "none" and 1 < v["E"]["tiles"] < 14 and v["E"]["closing"] > 0, v
    tr = Tracker()
    for k in range(9): v = tr.update(prep(pic(k, None), t), k * .1, t / 3)
    assert v == {"W": "none", "E": "none"}, v
    tr = Tracker()
    for k in range(9): v = tr.update(np.zeros((240, 427), np.uint8), k * .1, t / 3)
    assert v == {"W": "unknown", "E": "unknown"}, v
    print("mover selftest: ALL OK")


if __name__ == "__main__":
    selftest()
