"""core/enemy.py   The fast reader for the reading "enemy": where the things that can hurt me are, from the last three pictures.

    enemy.read(frames, tile=(16, 16)) -> [{"side", "tiles", "up", "moving", "east"}, ...] nearest first, within REACH tiles, or []
    frames: the last 3 pictures (oldest first, about .1 s apart), H x W x 3 uint8, the game's client view; tile: one tile in pixels
            (live 1920 x 1080: 16 x 16; my films 1280 x 720: 10.67 x 10.67; the player's squeezed films: 10.67 x 9.6).

General means only (no creature's picture, colour or name):
- The land slides when I move: its shift between two pictures is found by matching the whole view (outside the bar band).
- A thing is what changed against the land AND against the screen (stars, moon, clouds and the far backdrop travel with the
  screen; nearer backdrop layers slide at part of the land's speed: those shifts are tried too), in both picture pairs, so a
  flicker or a raindrop seen once is not a thing.
- Excluded: me and my swing (a box round the screen centre), the bar band at the top, anything beyond REACH tiles, specks smaller
  than SPECK cells (rain, leaves, sparks, the pointer when it barely moves).
Weak (the reading's score says how much): a townsperson walking looks like a creature; a damage number floats and counts as a thing
(it is evidence of contact anyway); a creature that keeps exact pace with me on the screen and does not animate is not seen; a frozen
game shows nothing moving (true: nothing moves); my own torch flicker beside the excluded box can count.

Score (enemy_test.py, 20 Dec night, 75 moments of claude_14..18 and player_08/09, truth by eye first; tuned on the even half):
  tuning half   (a) within 6 tiles 23 of 38, (b) side of the nearest within 10: 5 of 16, (c) false alarms 6 of 20
  held-out half (a) 27 of 37, (b) 5 of 11, (c) 4 of 22                -> it does NOT hold: the reading stays unknown (hint only)
What fools it, seen on the films: the ground my torch lights travels with me (a "thing" 3 tiles east, 3 below, again and again);
tree crowns swaying; townspeople and the player's pet (3 of 4 town moments); damage numbers. What it misses: enemies in contact
(inside the box kept for me and my swing), Demon Eyes against the night sky (they change the picture by 8-11 of 255 in .1 s, near
the film's own noise). Time: about 10 ms a tick on 1280 x 720, 12 ms on the live 1920 x 1080 (loop_test timing)."""
import numpy as np

REACH = 25.0          # tiles
ME = (3.0, 2.5, 3.0)  # excluded box round the centre: half width, tiles below, tiles above (my body and my swing)
TOP = .14             # the bar, hearts and buffs band (share of the height) is never a thing
CELL = 1.0            # tiles per cell of the motion grid
SPECK = 5             # a thing covers at least this many cells
FAST_PAIR = .5        # pictures more than this many seconds apart are not a pair (not used offline)


def _gray(f, step):
    g = (f[::step, ::step, 1] if f.ndim == 3 else f[::step, ::step]).astype(np.float32)     # green: the brightest channel at night
    return np.sqrt(g) * 15.97                                        # sqrt(255) * 15.97 = 255               # lift the dark: night pictures have their detail near black


def _shift(a, dx, dy):
    """a moved by (dx, dy) small pixels; the uncovered edge keeps a's own pixels (no change is read there)."""
    if dx == 0 and dy == 0: return a
    out = a.copy(); h, w = a.shape
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    out[yd, xd] = a[ys, xs]; return out


def land_shift(a, b, top, r=5):
    """(dx, dy) in small pixels that moves picture a onto b best (the land's slide), searched coarse then fine."""
    half = lambda z: (z[top:-1:2, :-1:2] + z[top + 1::2, :-1:2] + z[top:-1:2, 1::2] + z[top + 1::2, 1::2]) / 4
    a2, b2 = half(a), half(b); best = (1e9, 0, 0); m = r // 2 + 2
    for dy in range(-(r // 2) - 1, r // 2 + 2):
        for dx in range(-(r // 2) - 1, r // 2 + 2):
            e = np.abs(b2[m:-m, m:-m] - a2[m - dy:a2.shape[0] - m - dy, m - dx:a2.shape[1] - m - dx]).mean()
            if e < best[0]: best = (e, dx, dy)
    _, cx, cy = best; best = (1e9, 0, 0); a3, b3 = a[top:], b[top:]; m = 2 * r
    for dy in range(2 * cy - 1, 2 * cy + 2):
        for dx in range(2 * cx - 1, 2 * cx + 2):
            e = np.abs(b3[m:-m, m:-m] - a3[m - dy:a3.shape[0] - m - dy, m - dx:a3.shape[1] - m - dx]).mean()
            if e < best[0]: best = (e, dx, dy)
    return best[1], best[2]


def _moved(a, b, top):
    """Per small pixel: how much b differs from a under every motion the view itself can have (the land's, the screen's, part of
    the land's for the backdrop). What is left changed by itself."""
    dx, dy = land_shift(a, b, top)
    cands = {(dx, dy), (0, 0), (int(round(dx / 2)), int(round(dy / 2))), (int(round(dx / 4)), int(round(dy / 4)))}
    r = None
    for sx, sy in cands:
        d = np.abs(b - _shift(a, sx, sy))
        r = d if r is None else np.minimum(r, d)
    return r, (dx, dy)


def _cells(mask, ch, cw):
    h, w = mask.shape; H, W = h // ch, w // cw
    return mask[:H * ch, :W * cw].reshape(H, ch, W, cw).sum(axis=(1, 3))


def _blobs(act):
    """Connected groups of active cells (8-neighbours): list of lists of (row, col)."""
    seen = np.zeros_like(act, bool); out = []
    for r0, c0 in zip(*np.nonzero(act)):
        if seen[r0, c0]: continue
        stack = [(r0, c0)]; seen[r0, c0] = True; g = []
        while stack:
            r, c = stack.pop(); g.append((r, c))
            for rr in (r - 1, r, r + 1):
                for cc in (c - 1, c, c + 1):
                    if 0 <= rr < act.shape[0] and 0 <= cc < act.shape[1] and act[rr, cc] and not seen[rr, cc]:
                        seen[rr, cc] = True; stack.append((rr, cc))
        out.append(g)
    return out


THR = 12.0            # a small pixel changed by itself when it differs by this much (of 255, after lifting the dark)
FILL = .5             # share of a cell's small pixels that must have changed
MODE = "and"          # "and": changed in both pairs (0-1 and 1-2); "span": changed over 0-2 only; "and2": over 0-2 and 1-2


def maps(frames, tile=(16, 16), span=None):
    """The changes left after the view's own motions, for the pairs 0-1, 1-2 and 0-2, on the newest picture's grid."""
    f0, f1, f2 = frames[-3:]
    step = max(1, int(round(tile[0] / 3.2)))                       # about 3 small pixels a tile (16 px live: 1 in 5)
    g0, g1, g2 = (_gray(f, step) for f in (f0, f1, f2))
    h, w = g2.shape; top = int(TOP * h)
    r12, s12 = _moved(g1, g2, top); r01, _ = _moved(g0, g1, top)
    r02 = _moved(g0, g2, top)[0] if (MODE != "and" if span is None else span) else None
    return dict(r12=r12, r01=_shift(r01, *s12), r02=r02, top=top, h=h, w=w, tx=tile[0] / step, ty=tile[1] / step, s=s12)


def things(frames, tile=(16, 16), M=None, thr=None, fill=None, speck=None, me=None, mode=None):
    """The moving things, as (tiles from me, east, up, cells), nearest first, and the land's slide."""
    M = M or maps(frames, tile); thr = THR if thr is None else thr; fill = FILL if fill is None else fill
    speck = SPECK if speck is None else speck; me = ME if me is None else me; mode = mode or MODE
    m12 = M["r12"] > thr
    near = np.zeros_like(m12)                                       # allow a thing to move a little between the pairs
    for dy in (-2, 0, 2):
        for dx in (-2, 0, 2): near |= _shift((M["r01"] > thr).astype(np.uint8), dx, dy) > 0
    m = m12 & near if mode == "and" else (M["r02"] > thr) if mode == "span" else m12 & (M["r02"] > thr)
    m[:M["top"]] = False; h, w, tx, ty = M["h"], M["w"], M["tx"], M["ty"]
    ch, cw = max(1, int(round(ty * CELL))), max(1, int(round(tx * CELL)))
    act = _cells(m, ch, cw) >= fill * ch * cw
    cy, cx = h / 2.0, w / 2.0; out = []
    for g in _blobs(act):
        if len(g) < speck: continue
        pts = [((c + .5) * cw - cx) / tx for r, c in g], [(cy - (r + .5) * ch) / ty for r, c in g]
        # the cell nearest to me stands for the thing (a long blob is a group or a thing with its number)
        d = [((x * x + y * y) ** .5, x, y) for x, y in zip(*pts) if not (abs(x) <= me[0] and -me[1] <= y <= me[2])]
        if not d: continue
        dist, x, y = min(d)
        if dist > REACH: continue
        mx, my = float(np.mean(pts[0])), float(np.mean(pts[1]))     # the middle of the thing, for its motion
        out.append((dist, x, y, len(g), (mx * mx + my * my) ** .5, mx, my))
    out.sort(); return out, M["s"]


_last = [None, None]  # (ids of the three pictures, what was found on them): the loop's previous tick is the "pair before"


def read(frames, tile=(16, 16)):
    """The reading's value: nearest first. moving: toward/away/still from the same thing found on the three pictures before the
    newest (needs four; with three it is "still"). The loop gives four each tick: the older three come from the last tick's cache."""
    key = tuple(id(f) for f in frames[-3:])
    found, s = things(frames, tile); before = []
    if len(frames) >= 4:
        old = tuple(id(f) for f in frames[-4:-1])
        try: before = _last[1] if _last[0] == old else things(frames[-4:-1], tile)[0]
        except Exception: before = []
    _last[:] = [key, found]
    out = []
    for dist, x, y, n, cd, mx, my in found:
        mv = "still"
        if before:
            pd = min(before, key=lambda b: (b[5] - mx) ** 2 + (b[6] - my) ** 2)
            if ((pd[5] - mx) ** 2 + (pd[6] - my) ** 2) ** .5 < 4:
                mv = "toward" if cd < pd[4] - .3 else "away" if cd > pd[4] + .3 else "still"
        out.append({"side": "east" if x >= 0 else "west", "tiles": round(float(dist), 1), "up": round(float(y), 1), "east": round(float(x), 1), "moving": mv})
    return out


def line(v):
    """One line for the layer that looks: nearest side, tiles, how many within 10."""
    if v is None: return "enemy: unknown"
    if not v: return "enemy: none within 25 tiles"
    n = v[0]; k = sum(1 for e in v if e["tiles"] <= 10)
    return f"enemy: nearest {n['side']} {n['tiles']:.0f} tiles ({n['up']:+.0f} up, {n['moving']}), {k} within 10, {len(v)} within 25"


def selftest():
    rng = np.random.default_rng(1)
    land = np.kron(rng.random((95, 165, 3)) * 120, np.ones((8, 8, 1))).astype(np.uint8)   # blocks, like tiles
    def pic(k, cx):                                  # the land slides 3 px a picture; a bright 2 x 3 tile thing at cx walks
        f = land[20:740, 20 + 3 * k:1300 + 3 * k].copy()
        f[330:362, cx:cx + 21] = 250; return f
    t = 1280 / 120
    v = read([pic(0, 912), pic(1, 896), pic(2, 880), pic(3, 864)], (t, t))
    assert v and v[0]["side"] == "east" and 18 < v[0]["tiles"] < 24, v      # "moving" is not scored (see enemy_test)
    v = read([land[20:740, 20 + 3 * k:1300 + 3 * k].copy() for k in range(4)], (t, t))
    assert v == [], v                                # only the land slid: nothing
    print("enemy selftest: ALL OK")


if __name__ == "__main__":
    selftest()
