"""core/scene.py   A short memory of what the last lit look showed (the player: tap Shift, see, remember, act for a few seconds).

    s = scene.read(picture)                      -> {"ground": {dx: h|None}, "lit": [lo, hi]|None, "things": [{dx, dy, w, h}]}
    m = scene.Memory(); m.take(picture, t, x)    keep it with the time and my place (body.x(), reference points)
    m.now(t, x)                                  -> the same, shifted by how far I moved; None after KEEP s (everything unknown)
    scene.save_lit(picture)                      runs/last_lit.jpg for the layer that looks (skipped when a write took > 20 ms)
    scene.py score [held|tune]                   against scene_truth.json (by eye, written before this reader ran)
    scene.py dayscore [tuned|held] [-v]          against scene_day_truth.npz (54 day/surface/under-water moments by eye, 22 Dec)
    scene.py learn                               refit scene_solid.json (solid/air odds per tile) from the tuned cases only

General means: brightness steps in each column of tiles round me (dark above, lit below = a top surface) and cells that stand
out from their column's backdrop above the ground. Where the air is lit (day, sunlit water) the edge reading is checked against
learned odds that a cell is solid (scene_solid.json: colour ratios, texture, brightness; data, not rules) and against where the
light stops (a wall face). No creature, tile or name is known here.
Tiles: dx east +, h up + (whole tiles from the line under my feet); "things" are dx, dy of a centre (dy up +), w, h in tiles.
Weak: a lit backdrop wall above a dark gap reads as a surface; text or a damage number in the air reads as a thing; my vertical place
is not tracked, so a remembered scene is wrong after a fall or a jump (only the sideways slide is applied)."""
import json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
JUMP = 5                         # tiles my jump clears (no wings or boots: weak, not measured here)
KEEP = 4.0                       # s a scene stays known (the contract)
SPAN = 9                         # columns each way that are read
TOP, BOTTOM = 8, 9               # rows above / below the line under my feet that are read
FEET = 425.0 / 819               # the line under my feet as a share of the picture's height (units.FEET)
REF_TILE = 1456 / 120            # one tile in reference points (units.TILE): body.x() is in these
LITV = 22.0                      # a cell this bright (mean of RGB, 0-255) is seen
STEP = 14.0                      # a rise of the column's brightness this much over one tile, downward = the top of something solid
STAND = 18.0                    # a cell this much brighter or more coloured than its column's backdrop stands out
OUT = os.path.join(HERE, "runs", "last_lit.jpg")
WRITE_MAX = .020


def geometry(a, tile=None):
    """(tw, th, cx, fy) in pixels: tile width and height, my column's centre, the line under my feet. tile=(tw, th) overrides
    (the player's films are squeezed from 1920 x 1200: a tile is W/120 wide and H/75 high)."""
    H, W = a.shape[:2]; tw = W / 120.0
    th = tile[1] if tile else tw * (H / W) * (1456 / 819)
    if tile: tw = tile[0]
    return tw, th, W / 2.0, FEET * H


def _window(a, tile=None, keep=False):
    """One pass over the tiles round me: (lum, col, F). lum, col: mean brightness and colour spread per cell [row, col], row 0 = TOP
    tiles above my feet (a cell's top is at height TOP - row), col = dx + SPAN. F: the appearance of each cell (FEATURES), for the
    learned solid / air odds."""
    tw, th, cx, fy = geometry(a, tile)
    H, W = a.shape[:2]
    xs = [min(max(0, int(round(cx + (i - .5) * tw))), W) for i in range(-SPAN, SPAN + 2)]
    ys = [min(max(0, int(round(fy + k * th))), H) for k in range(-TOP, BOTTOM + 1)]
    sub = a[ys[0]:ys[-1], xs[0]:xs[-1], :3]
    R, C = len(ys) - 1, len(xs) - 1
    if sub.shape[0] == 0 or sub.shape[1] == 0: z = np.zeros((R, C), np.float32); return z, z.copy(), np.zeros((R, C, len(FEATURES)), np.float32)
    r_, g_, b_ = (sub[..., i].astype(np.float32) for i in range(3))
    L = (r_ + g_ + b_) * (1 / 3.0); gx = np.zeros_like(L); gx[:, 1:] = np.abs(L[:, 1:] - L[:, :-1]); gy = np.zeros_like(L); gy[1:] = np.abs(L[1:] - L[:-1])
    sp = np.maximum(np.maximum(r_, g_), b_) - np.minimum(np.minimum(r_, g_), b_)
    ry = np.minimum(np.array(ys[:-1]) - ys[0], sub.shape[0] - 1); rx = np.minimum(np.array(xs[:-1]) - xs[0], sub.shape[1] - 1)
    n = np.outer(np.maximum(1, np.diff(ys)), np.maximum(1, np.diff(xs)))
    m = np.stack([np.add.reduceat(np.add.reduceat(x, ry, axis=0), rx, axis=1) for x in (r_, g_, b_, L * L, gx, gy, sp)], -1) / n[..., None]
    rgb = m[..., :3]; lum = rgb.mean(2); col = rgb.max(2) - rgb.min(2)
    s1 = lum + 1; sd = np.sqrt(np.maximum(0, m[..., 3] - lum * lum)); ref = np.percentile(lum, 90) + 1
    up = np.vstack([lum[:1], lum[:-1]]) + 1; dn = np.vstack([lum[1:], lum[-1:]]) + 1
    F = np.stack([rgb[..., 0] / s1, rgb[..., 1] / s1, rgb[..., 2] / s1, np.log1p(sd), np.log1p(m[..., 4]), np.log1p(m[..., 5]),
                  m[..., 6] / s1, np.log(s1), np.log(s1 / ref), np.log(up / s1), np.log(dn / s1)], -1)
    return (lum, col, F, (L, ys[0], xs[0])) if keep else (lum, col, F)


def cells(a, tile=None):
    """Mean brightness and colour spread per tile cell round me: arrays [row, col], row 0 = the row TOP tiles above my feet, col = dx + SPAN."""
    lum, col, _ = _window(a, tile); return lum, col


def _tops(a, tw, th, cx, fy, dx, win=None):
    """Heights (whole tiles up from my feet) of the top surfaces in column dx, at pixel resolution: rows where the middle half of
    the column turns from dark above to lit below over half a tile, and stays lit for a tile and a half."""
    H, W = a.shape[:2]; x0, x1 = int(cx + (dx - .25) * tw), int(cx + (dx + .25) * tw) + 1
    y0, y1 = max(0, int(fy - TOP * th)), min(H, int(fy + BOTTOM * th))
    if x0 < 0 or x1 > W or y1 - y0 < 4: return []
    if win is not None and y0 >= win[1] and y1 - win[1] <= win[0].shape[0] and x0 >= win[2] and x1 - win[2] <= win[0].shape[1]:
        p = win[0][y0 - win[1]:y1 - win[1], x0 - win[2]:x1 - win[2]].mean(1)      # the window's brightness (same pixels, one pass)
    else: p = a[y0:y1, x0:x1, :3].mean((1, 2), dtype=np.float32)
    hh = max(2, int(th * .5)); n = len(p)
    c = np.concatenate([[0.0], np.cumsum(p)]); out = []
    ys = np.arange(hh, n - hh)
    below = (c[ys + hh] - c[ys]) / hh; above = (c[ys] - c[ys - hh]) / (ys - (ys - hh)); d = below - above
    k = int(1.5 * th); e = np.minimum(n, ys + k); deep = (c[e] - c[ys]) / np.maximum(1, e - ys)
    ok = (d >= STEP) & (deep >= LITV)
    idx = np.flatnonzero(ok)
    if len(idx):
        near = np.lib.stride_tricks.sliding_window_view(np.concatenate([np.full(hh, -np.inf), d, np.full(hh, -np.inf)]), 2 * hh + 1).max(1)
        for i in idx[d[idx] >= near[idx]]: out.append(int(round((fy - (y0 + ys[i])) / th)))   # the strongest rise within half a tile
    return sorted(set(out))


def _tops_all(a, tw, th, cx, fy, win, dxs):
    """_tops for many columns at once (the same rule, one pass): {dx: [heights]}."""
    H, W = a.shape[:2]; y0, y1 = max(0, int(fy - TOP * th)), min(H, int(fy + BOTTOM * th)); L, wy, wx = win
    if y1 - y0 < 4 or y0 < wy or y1 - wy > L.shape[0]: return {dx: _tops(a, tw, th, cx, fy, dx, win) for dx in dxs}
    cols, P = [], []
    for dx in dxs:
        x0, x1 = int(cx + (dx - .25) * tw), int(cx + (dx + .25) * tw) + 1
        if x0 < 0 or x1 > W: continue
        if x0 < wx or x1 - wx > L.shape[1]: P.append(a[y0:y1, x0:x1, :3].mean((1, 2), dtype=np.float32))
        else: P.append(L[y0 - wy:y1 - wy, x0 - wx:x1 - wx].mean(1))
        cols.append(dx)
    out = {dx: [] for dx in dxs}
    if not cols: return out
    p = np.stack(P, 1); hh = max(2, int(th * .5)); n = p.shape[0]
    c = np.vstack([np.zeros((1, p.shape[1])), np.cumsum(p, 0)]); ys = np.arange(hh, n - hh)
    d = (c[ys + hh] - c[ys]) / hh - (c[ys] - c[ys - hh]) / hh
    k = int(1.5 * th); e = np.minimum(n, ys + k); deep = (c[e] - c[ys]) / np.maximum(1, e - ys)[:, None]
    pad = np.full((hh, d.shape[1]), -np.inf); near = np.lib.stride_tricks.sliding_window_view(np.vstack([pad, d, pad]), 2 * hh + 1, axis=0).max(-1)
    hit = (d >= STEP) & (deep >= LITV) & (d >= near)
    for i, j in zip(*np.nonzero(hit)): out[cols[j]].append(int(round((fy - (y0 + ys[i])) / th)))
    return {dx: sorted(set(v)) for dx, v in out.items()}


def _median(v):
    v = sorted(v); n = len(v); return float(v[n // 2]) if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2.0


def read(a, tile=None, pointer=None):
    """The scene in one lit picture. pointer: (x, y) in pixels of the mouse pointer, left out of things."""
    tw, th, cx, fy = geometry(a, tile)
    lum, col, F, win = _window(a, tile, keep=True); R, C = lum.shape            # rows: k = r - TOP (k 0 = just under my feet); h of a top at row r = -(r - TOP)
    z0 = _odds(F, lum)
    ground, lit_cols = {}, []
    seen_dx = [c - SPAN for c in range(C) if lum[TOP - 4:TOP + 4, c].max() >= LITV]; tops = _tops_all(a, tw, th, cx, fy, win, seen_dx)
    for c in range(C):
        dx = c - SPAN; p = lum[:, c]
        seen = p[TOP - 4:TOP + 4].max() >= LITV                  # something round my level is lit in this column
        if not seen: ground[dx] = None; continue
        lit_cols.append(dx)
        hs = tops[dx]
        low = [h for h in hs if h <= (0 if abs(dx) == 1 else 3)]     # beside me: my body and the item in my hand stand in rows 1-3
        if low: h = min(low, key=lambda v: (abs(v), -v))     # the top nearest my feet (a creature or a lit wall above is not the floor)
        elif hs: h = min(hs)                                     # a wall that rises above my head
        elif p[TOP:].max() < LITV: h = None if _solid_lit(z0, lum, c) else -9   # lit at my level, nothing lit under it: a pit as deep as I can see,
        # unless what is lit at my level LOOKS SOLID (learned odds): then it is a wall whose lower part is in shadow (22 Dec 19:25, my
        # own sand shaft: the walls beside me read '-9' and a tunnel stopped "before a drop"); unknown, never a pit
        elif p[:TOP].min() >= LITV: h = 9                        # lit and solid all the way up: a wall beyond the picture
        else: h = None
        if dx == 0: h = 0 if h is None or abs(h) <= 1 else h     # my own body stands in this column
        ground[dx] = h
    edges = ground; ground = _by_appearance(a, tile, ground, lum, F, tw, th, cx, fy)
    lit = [min(lit_cols), max(lit_cols)] if lit_cols else None
    things = []
    if lit:
        mark = np.zeros((R, C), bool)
        for c in range(C):
            dx = c - SPAN; h = edges.get(dx)     # things as before: above the edge reading
            if h is None: continue
            air = [r for r in range(R) if -(r - TOP) > h]            # rows above the ground in this column
            if len(air) < 2: continue
            base = _median(lum[air, c].tolist()); bc = _median(col[air, c].tolist())
            for r in air:
                if lum[r, c] - base >= STAND or (col[r, c] - bc >= STAND and lum[r, c] >= LITV): mark[r, c] = True
        for r in range(TOP - 3, TOP):                               # me: my column and the one each side, three rows above my feet
            for c in (SPAN - 1, SPAN, SPAN + 1): mark[r, c] = False
        if pointer is not None:
            pc = int(round((pointer[0] - cx) / tw)) + SPAN; pr = int(np.floor((pointer[1] - fy) / th)) + TOP
            mark[max(0, pr - 1):pr + 2, max(0, pc - 1):pc + 2] = False
        seen_ = np.zeros_like(mark)
        for r in range(R):
            for c in range(C):
                if not mark[r, c] or seen_[r, c]: continue
                stack, part = [(r, c)], []; seen_[r, c] = True
                while stack:
                    y, x = stack.pop(); part.append((y, x))
                    for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                        if 0 <= yy < R and 0 <= xx < C and mark[yy, xx] and not seen_[yy, xx]: seen_[yy, xx] = True; stack.append((yy, xx))
                ys_, xs_ = [p[0] for p in part], [p[1] for p in part]
                w, h = max(xs_) - min(xs_) + 1, max(ys_) - min(ys_) + 1
                if w > 4 or h > 5: continue                         # bigger than any creature: the land or a lit wall
                things.append(dict(dx=round((min(xs_) + max(xs_)) / 2 - SPAN, 1), dy=round(TOP - (min(ys_) + max(ys_)) / 2 - .5, 1), w=w, h=h))
    return dict(ground=ground, lit=lit, things=things)


# ---- solid or air by appearance (22 Dec): where the air is lit (sky, backdrop, sunlit water) "dark above, lit below" says nothing
FEATURES = ("R/lum", "G/lum", "B/lum", "log texture sd", "log |dx|", "log |dy|", "spread/lum", "log lum", "log lum / view's 90th pct",
            "log lum above / lum", "log lum below / lum")
SOLID = os.path.join(HERE, "scene_solid.json")   # the learned odds: `scene.py learn` (labelled tiles of the tuned cases only)
DIM = 6.0                        # a cell darker than this shows nothing: its odds are 0 (unknown)
KAIR, KSOL = 5, 3                # a candidate top is judged by the 3 cells under it (solid) and the 5 over it (air)
PRIOR = .05                      # per tile from my feet: the nearer top wins a tie
MARGIN = 4.0                     # a reading from edges is replaced only when appearance is this much surer (sum of log odds)
KEEPNEAR = 1                     # an edge top within this many tiles of my feet is kept (thin platforms read badly by appearance)
ZA = -1.0                        # a lit cell with odds below this looks like air
R1, R2, RIN, SEEN = .8, .9, .8, 15.0    # a wall face: light falls by R1 into it and R2 again behind it, flat (RIN) up to it
_store = None


def _odds(F, lum):
    """log odds solid / air per cell (clipped to +-3), 0 where unknown (too dark) or no store."""
    global _store
    if _store is None:
        try: d = json.load(open(SOLID)); _store = {k: np.array(d[k], np.float32) for k in ("mu", "sd", "w")}; _store["b"] = float(d["b"])
        except Exception: _store = False
    if not _store: return None
    z = np.clip(((F - _store["mu"]) / _store["sd"]) @ _store["w"] + _store["b"], -3, 3); z[lum < DIM] = 0.0
    return z


def _solid_lit(z, lum, c):
    """Do the lit cells of column c at my level (the 4 rows over my feet) look solid by the learned odds (mean > 0)? False when
    there are no odds or no lit cell there (then the old reading stands)."""
    if z is None: return False
    rows = [r for r in range(TOP - 4, TOP) if lum[r, c] >= LITV]
    return bool(rows) and float(np.mean([z[r, c] for r in rows])) > 0.0


HS = np.arange(TOP - 1, -BOTTOM, -1)            # candidate top heights (row TOP - h)


def _surfaces(z):
    """score [len(HS), C] of each candidate top per column: odds of the KSOL cells under it minus those of the KAIR over it."""
    R, C = z.shape; P = np.vstack([np.zeros((1, C)), np.cumsum(z, 0)]); rh = TOP - HS
    s = (P[np.minimum(R, rh + KSOL)] - P[rh]) - (P[rh] - P[np.maximum(0, rh - KAIR)])
    return s - PRIOR * np.abs(HS)[:, None]


def _faces(lum, z):
    """{dx} of wall faces seen in lit air: the light that fills the air stops at a solid (flat up to the face, then falling by R1 per
    tile into it and on), at most heights 1..JUMP+1; only where the air toward me looks like air and is lit up to the top of the view."""
    out = set()
    for s in (-1, 1):
        for d in range(1, 5):
            c = SPAN + s * d; n1, n2, ni = c + s, c + 2 * s, c - s
            if not 0 <= n2 < lum.shape[1]: break
            votes = tot = 0
            for j in range(1, JUMP + 2):
                if d <= 1 and j <= 4: continue
                r = TOP - j; f = lum[r, c] + 1
                if f < SEEN: continue
                tot += 1; inner = d == 1 or f / (lum[r, ni] + 1) >= RIN
                votes += inner and (lum[r, n1] + 1) / f <= R1 and (lum[r, n2] + 1) / (lum[r, n1] + 1) <= R2
            if tot >= 2 and votes >= max(2, .6 * tot):
                inner = [z[TOP - j, SPAN + s * e] for e in range(1, d) for j in range(5, JUMP + 2)] or [z[TOP - j, SPAN] for j in range(5, JUMP + 2)]
                sky = all((lum[:TOP - JUMP - 1, SPAN + s * e] >= LITV).all() for e in range(d))
                if np.mean(inner) < ZA and sky: out.add(s * d)
                break
    return out


def _by_appearance(a, tile, ground, lum, F, tw, th, cx, fy):
    """The edge reading checked against how the cells look (learned, SOLID). Where the air over a reading is dark the edge rule
    stands (caves, night). Where it is lit: a wall needs no cell between my feet and my jump that looks like air; another top
    replaces the edge one only when appearance is MARGIN surer and the edge one is more than KEEPNEAR from my feet; an unknown
    lit column gets the appearance top; a wall face is where the light stops sharply (_faces)."""
    z = _odds(F, lum)
    if z is None: return ground
    z = z.copy(); z[TOP - 4:TOP, SPAN - 1:SPAN + 2] = 0.0         # my body and the item in my hand
    sc = _surfaces(z); R, C = z.shape; H = a.shape[0]
    faces = _faces(lum, z); out = {}
    for c in range(C):
        dx = c - SPAN; o = ground.get(dx)
        ok = HS <= (1 if abs(dx) == 1 else JUMP)
        i = int(np.argmax(np.where(ok, sc[:, c], -1e9))); hn, snew = int(HS[i]), float(sc[i, c])
        if o is not None and o >= TOP:                                # no top in view: is it dark over the window?
            x0 = int(cx + (dx - .25) * tw); y0 = max(0, int(fy - TOP * th))
            dark = y0 > 0 and float(a[max(0, int(y0 - th)):y0, max(0, x0):x0 + max(1, int(tw * .5)), :3].mean()) < LITV
        elif o is not None:
            r = TOP - o; dark = o >= HS[-1] and all(lum[q, c] < LITV for q in (r - 1, r - 2) if 0 <= q < R) and r - 1 >= 0   # a pit (-9) has no top to be over
        h = o
        if o is None:
            r = TOP - hn
            if (lum[TOP - 4:TOP + 4, c] >= LITV).any() and snew > MARGIN and (lum[max(0, r - 3):r, c] >= LITV).all(): h = hn
        elif not dark:
            if o > JUMP:
                rows = [TOP - j for j in range(1, JUMP + 2) if not (abs(dx) <= 1 and j <= 4)]
                if any(lum[r, c] >= LITV and z[r, c] < ZA for r in rows): h = hn if (lum[TOP - 4:TOP + 4, c] >= LITV).any() else None
            elif abs(o) > KEEPNEAR:
                io = int(np.flatnonzero(HS == max(int(HS[-1]), min(int(HS[0]), o)))[0])
                if snew - float(sc[io, c]) > MARGIN: h = hn
        if dx in faces: h = 9
        if dx == 0: h = o
        out[dx] = 9 if (h is not None and h > JUMP and h != o) else h     # an edge wall keeps its height
    return out


def learn(say=print):
    """Fit the solid / air odds (logistic, FEATURES) on labelled tiles of the TUNED cases only: the day truth (scene_day_truth.npz,
    part tuned) and the cave truth (scene_truth.json, part tune; pictures from the films). A column labelled h: the 3 cells under its
    top solid, the ones over it (up to 5) air; 'W': heights 0..5 solid; 'O': -6..5 air. Columns -1..1 left out (my body)."""
    X, y = [], []
    def lab(t):
        if t == "W": return {j: 1 for j in range(0, 6)}
        if t == "O": return {j: 0 for j in range(-6, 6)}
        return {**{j: 1 for j in range(t - 2, t + 1)}, **{j: 0 for j in range(t + 1, min(t + 6, TOP + 1))}}
    def add(a, tile, hs):
        lum, _, F = _window(a, tile)
        for dx, t in hs:
            if t is None or abs(dx) <= 1: continue
            for j, v in lab(t).items():
                r = TOP - j
                if 0 <= r < lum.shape[0] and lum[r, dx + SPAN] >= DIM: X.append(F[r, dx + SPAN]); y.append(v)
    for c, a in day_truth("tuned"): add(a, None, zip(range(-6, 7), c["h"]))
    for e in json.load(open(TRUTH))["moments"]:
        if e["part"] != "tune" or e["dead"]: continue
        add(film_picture(e["film"], e["t"]), (1280 / 120, 720 / 75) if e["film"].startswith("player") else None, [(int(k), v) for k, v in e["h"].items()])
    X = np.array(X, np.float64); y = np.array(y, np.float64); mu, sd = X.mean(0), X.std(0) + 1e-6; A = (X - mu) / sd; w = np.zeros(A.shape[1]); b = 0.0
    for _ in range(6000):
        p = 1 / (1 + np.exp(-(A @ w + b))); g = p - y; w -= .3 * (A.T @ g / len(y) + 1e-3 * w); b -= .3 * g.mean()
    acc = float(((1 / (1 + np.exp(-(A @ w + b))) > .5) == y).mean())
    json.dump(dict(how="scene.py learn: logistic odds solid/air per tile cell, from the tuned parts only (scene_day_truth.npz tuned, "
                   "scene_truth.json tune)", features=FEATURES, cells=len(y), share_solid=float(y.mean()), fit=acc,
                   mu=mu.tolist(), sd=sd.tolist(), w=w.tolist(), b=float(b)), open(SOLID, "w"), indent=1)
    global _store; _store = None
    say(f"learned from {len(y)} cells ({y.mean():.0%} solid), {acc:.1%} right on them -> {SOLID}")


# ---- the day truth: looks and film frames by day on the surface and under water, labelled by eye (22 Dec)
DAY_TRUTH = os.path.join(HERE, "scene_day_truth.npz")


def day_truth(part=None):
    """(case, picture) per labelled moment: the crop round me put back on a black picture of the original size. case: key, src,
    part (tuned: 21 Dec and 22 Dec before 12:10 / held: 22 Dec 08:xx and from 12:10 on, fixed before any tuning), h: 13 labels
    for dx -6..6, an int = top height from my feet, 'W' = solid above my jump, 'O' = open (no floor in view), None = not sure."""
    z = np.load(DAY_TRUTH); meta = json.loads(str(z["meta"]))
    for c in meta["cases"]:
        if part and c["part"] != part: continue
        W, H = c["size"]; x0, y0, x1, y1 = c["box"]; a = np.zeros((H, W, 3), np.uint8); a[y0:y1, x0:x1] = z[c["key"]]; yield c, a


def day_score(part="held", say=print, verbose=False):
    """Marks (22 Dec): a wall (above JUMP) read where there is none; the nearest real wall within 4 tiles each way found (a wall read
    within 1 column of it); ground within 1 tile on columns with a height label (below -7 counts as -7); ms a read."""
    fw = nw = wf = wn = go = gn = 0; ms = []
    for c, a in day_truth(part):
        t0 = time.perf_counter(); g = read(a)["ground"]; ms.append((time.perf_counter() - t0) * 1000)
        L = dict(zip(range(-6, 7), c["h"])); bad = []
        for dx, t in L.items():
            if dx == 0 or t is None: continue
            r = g.get(dx); wall = isinstance(r, int) and r > JUMP
            if t != "W": nw += 1; fw += wall; wall and bad.append(f"wall at {dx}")
            if isinstance(t, int):
                gn += 1; ok = r is not None and abs(max(-7, r) - max(-7, t)) <= 1; go += ok; ok or bad.append(f"{dx}: {t} read {r}")
        for s in (-1, 1):
            ws = [d for d in range(1, 5) if L[s * d] == "W"]
            if not ws: continue
            wn += 1; ok = any(isinstance(g.get(s * e), int) and g[s * e] > JUMP for e in (ws[0] - 1, ws[0], ws[0] + 1) if 1 <= e <= 4)
            wf += ok; ok or bad.append(f"missed wall at {s * ws[0]}")
        if verbose and bad: say(f"   {c['key']:22s} read {[g.get(d) for d in range(-6, 7)]}  {'; '.join(bad)}")
    say(f"day {part}: walls read where none {fw}/{nw}; real walls within 4 found {wf}/{wn}; ground within 1 tile {go}/{gn} ({go / max(1, gn):.0%}); "
        f"{np.mean(ms):.1f} ms a read (median {np.median(ms):.1f}, max {max(ms):.1f})")
    return dict(false=(fw, nw), walls=(wf, wn), ground=(go, gn), ms=float(np.mean(ms)))


def save_lit(a, path=None):
    """The lit picture for the layer that looks, at half size; skipped when the last write took longer than WRITE_MAX."""
    global _last_write
    path = path or OUT
    if _last_write > WRITE_MAX: _last_write = 0.0; return None    # skip once, then try again (a slow disk is not forever)
    t0 = time.perf_counter()
    try:
        from PIL import Image
        os.makedirs(os.path.dirname(path), exist_ok=True)
        Image.fromarray(np.ascontiguousarray(a[::2, ::2, :3])).save(path + ".tmp.jpg", quality=80); os.replace(path + ".tmp.jpg", path)
    except Exception: return None
    finally: _last_write = time.perf_counter() - t0
    return path


_last_write = 0.0


def lit_line(path=None, now=None):
    """One line for `live.py look`: where the last lit picture is and how old."""
    path = path or OUT
    if not os.path.exists(path): return "last lit look: none yet (runs/last_lit.jpg is written by light_pulse in the loop)"
    age = (time.time() if now is None else now) - os.path.getmtime(path)
    return f"last lit look: {path}  ({age:.1f} s old{'; older than ' + str(KEEP) + ' s: the scene is unknown' if age > KEEP else ''})"


class Memory:
    """The last scene with the time and my place when taken. now() shifts it by my sideways slide since; None after KEEP s."""
    def __init__(self): self.s = None; self.t = None; self.x = None; self.ms = None

    def take(self, a, t, x, tile=None, pointer=None):
        t0 = time.perf_counter(); self.s = read(a, tile, pointer); self.t, self.x = t, x; self.ms = (time.perf_counter() - t0) * 1000
        return self.s

    def put(self, s, t, x): self.s, self.t, self.x = s, t, x      # a ready scene (stand-ins)

    def now(self, t, x):
        if self.s is None or t - self.t > KEEP or t < self.t: return None
        moved = int(round(((x or 0.0) - (self.x or 0.0)) / REF_TILE))
        g = {int(dx) - moved: h for dx, h in self.s["ground"].items()}
        lit = [self.s["lit"][0] - moved, self.s["lit"][1] - moved] if self.s["lit"] else None
        th = [dict(e, dx=round(e["dx"] - moved, 1)) for e in self.s["things"]]
        return dict(ground=g, lit=lit, things=th, age=round(t - self.t, 2), moved=moved)


# ---- uses (holds.Go and holds.Guard call these on a known reading)
def step_ahead(s, side, within=3):
    """(kind, n, dx) of what is ahead `side` (+1 east, -1 west) within `within` tiles: ('step', h, dx) for a rise of 1-3,
    ('high', h, dx) for 4 up to my jump, ('wall', h, dx) above my jump, ('pit', h, dx) for a drop deeper than 6, None when level
    or unknown (an unlit column is unknown: the nearest unknown column ends the reading)."""
    for d in range(1, within + 1):
        h = s["ground"].get(d * side)
        if h is None: return None
        if 1 <= h <= 3: return ("step", h, d * side)
        if 3 < h <= JUMP: return ("high", h, d * side)
        if h > JUMP: return ("wall", h, d * side)
        if h < -6: return ("pit", h, d * side)
    return None


def nearest_side(s, within=8):
    best = None
    for e in s["things"]:
        d = abs(e["dx"]) + .5 * abs(e["dy"])
        if abs(e["dx"]) <= within and e["dx"] != 0 and (best is None or d < best[0]): best = (d, "east" if e["dx"] > 0 else "west")
    return best[1] if best else None


# ---- score against the truth by eye
TRUTH = os.path.join(HERE, "scene_truth.json")
FILMS = "E:/Claude Play Games/videos"


def ahead_truth(h, side):
    """The number the score compares: the largest height in the 3 columns ahead (None when none of them was seen)."""
    v = [h.get(str(d * side)) for d in (1, 2, 3)]; v = [x for x in v if x is not None]
    return max(v) if v else None


def film_picture(film, t):
    import av
    c = av.open(os.path.join(FILMS, film + ".mkv")); s = c.streams.video[0]
    c.seek(int(max(0, t - 2) / s.time_base), stream=s, backward=True)
    best = None
    for f in c.decode(s):
        if abs(float(f.time) - t) < .02: best = f.to_ndarray(format="rgb24")[:, :1280]; break
        if float(f.time) > t + .1: break
    c.close(); return best


def score(part="held", say=print, pics=None):
    truth = [e for e in json.load(open(TRUTH))["moments"] if e["part"] == part and not e["dead"]]
    g_ok = g_n = t_ok = t_n = f_bad = f_n = 0; fails = []; ms = []
    for e in truth:
        a = film_picture(e["film"], e["t"]) if pics is None else pics(e)
        tile = (1280 / 120, 720 / 75) if e["film"].startswith("player") else None
        t0 = time.perf_counter(); s = read(a, tile); ms.append((time.perf_counter() - t0) * 1000)
        side = -1 if "left" in e["keys"] else 1
        want = ahead_truth(e["h"], side)
        if want is not None:
            got = ahead_truth({str(k): v for k, v in s["ground"].items()}, side); g_n += 1
            ok = got is not None and abs(max(-7, got) - max(-7, want)) <= 1; g_ok += ok
            if not ok: fails.append((e["id"], "ground", want, got))
        th = [x for x in e["things"] if abs(x["dx"]) <= 8 and x["dx"] != 0]
        want_side = ("east" if min(th, key=lambda x: abs(x["dx"]) + .5 * abs(x["dy"]))["dx"] > 0 else "west") if th else None
        got_side = nearest_side(s); t_n += 1; ok = want_side == got_side; t_ok += ok
        if not ok: fails.append((e["id"], "things", want_side, got_side))
        if not th: f_n += 1; f_bad += bool(s["things"])
    say(f"{part}: ground ahead within 1 tile {g_ok}/{g_n}; side of the nearest thing {t_ok}/{t_n}; false things on empty moments {f_bad}/{f_n}; "
        f"{np.mean(ms):.1f} ms a read (max {max(ms):.1f})")
    for f in fails: say("   miss", *f)
    return dict(ground=(g_ok, g_n), things=(t_ok, t_n), false=(f_bad, f_n), ms=float(np.mean(ms)), fails=fails)


def selftest():
    a = np.zeros((720, 1280, 3), np.uint8); tw, th, cx, fy = geometry(a)
    a[int(fy):, :] = 90                                              # lit ground level with my feet everywhere
    x0 = int(cx + 1.5 * tw); a[int(fy - 2 * th):, x0:x0 + int(3 * tw)] = 90     # a step 2 up at dx 2..4
    a[:int(fy - 9 * th)] = 0
    s = read(a); assert s["ground"][-3] == 0 and s["ground"][3] == 2, s["ground"]
    assert step_ahead(s, 1) == ("step", 2, 2), step_ahead(s, 1)
    b = a.copy(); b[:, int(cx - 4.5 * tw):int(cx - 3.5 * tw)] = 0      # an unlit column is unknown, never flat
    assert read(b)["ground"][-4] is None
    m = Memory(); m.put(s, 10.0, 0.0)
    assert m.now(10.0 + KEEP + .1, 0.0) is None                      # expired: unknown
    assert step_ahead(m.now(11.0, REF_TILE), 1) == ("step", 2, 1)     # one tile on: the step is one tile nearer
    c = a.copy(); c[int(fy - 3 * th):int(fy - th), int(cx - 5.5 * tw):int(cx - 4.5 * tw)] = 200   # something bright standing at dx -5
    assert nearest_side(read(c)) == "west", read(c)["things"]
    print("scene selftest: ALL OK")


DAY_CASES = os.path.join(HERE, "scene_day_cases.npz")


def day_cases(say=print, within=3):
    """FIXED 22 Dec by _by_appearance (was OPEN; film claude_65): explore ended twice at once with "a wall above my jump at 1 tiles" on dry sand by day and under
    water. read() calls a lit column with no top edge "lit and solid all the way up" (h 9); that holds where air is dark (caves,
    night), not where the sky, the backdrop or water are lit. Crops round my body (BOX at 1920 x 1080, put back on a black picture)
    with labels by eye: no wall within `within` tiles that way. -> the number of cases that still read a wall there."""
    import json
    z = np.load(DAY_CASES); meta = json.loads(str(z["meta"])); x0, y0, x1, y1 = meta["box"]; bad = 0
    for c in meta["cases"]:
        a = np.zeros((1080, 1920, 3), np.uint8); a[y0:y1, x0:x1] = z[c["key"]]
        g = read(a)["ground"]; sd = -1 if c["way"] == "west" else 1
        walls = [d for d in range(1, within + 1) if isinstance(g.get(sd * d), int) and g[sd * d] > JUMP]
        wrong = bool(walls) and c["truth"].get("wall_within") is None; bad += wrong
        say(f"{'WRONG' if wrong else 'ok   '} {c['split']:8s} {c['key']}: {c['way']} {[g.get(sd * d) for d in range(1, 7)]}" + (f"  wall read at {walls}" if wrong else ""))
    say(f"scene day cases: {bad} of {len(meta['cases'])} read a wall where there is none (open: see the docstring)")
    return bad


if __name__ == "__main__":
    if "learn" in sys.argv: learn()
    if "dayscore" in sys.argv:
        for part in [x for x in sys.argv if x in ("tuned", "held")] or ["tuned", "held"]: day_score(part, verbose="-v" in sys.argv)
    if "daycases" in sys.argv: day_cases()
    if "selftest" in sys.argv: selftest()
    elif "score" in sys.argv: score(sys.argv[-1] if sys.argv[-1] in ("held", "tune") else "tune")
