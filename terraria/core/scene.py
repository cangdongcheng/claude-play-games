"""core/scene.py   A short memory of what the last lit look showed (the player: tap Shift, see, remember, act for a few seconds).

    s = scene.read(picture)                      -> {"ground": {dx: h|None}, "lit": [lo, hi]|None, "things": [{dx, dy, w, h}]}
    m = scene.Memory(); m.take(picture, t, x)    keep it with the time and my place (body.x(), reference points)
    m.now(t, x)                                  -> the same, shifted by how far I moved; None after KEEP s (everything unknown)
    scene.save_lit(picture)                      runs/last_lit.jpg for the layer that looks (skipped when a write took > 20 ms)
    scene.py score [held|tune]                   against scene_truth.json (by eye, written before this reader ran)

General means only: brightness steps in each column of tiles round me (dark above, lit below = a top surface) and cells that stand
out from their column's backdrop above the ground. No creature, tile, colour or name is known here.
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


def cells(a, tile=None):
    """Mean brightness and colour spread per tile cell round me: arrays [row, col], row 0 = the row just under my feet (k), col = dx + SPAN."""
    tw, th, cx, fy = geometry(a, tile)
    H, W = a.shape[:2]
    xs = [int(round(cx + (i - .5) * tw)) for i in range(-SPAN, SPAN + 2)]
    ys = [int(round(fy + k * th)) for k in range(-TOP, BOTTOM + 1)]
    xs = [min(max(0, x), W) for x in xs]; ys = [min(max(0, y), H) for y in ys]
    sub = a[ys[0]:ys[-1], xs[0]:xs[-1], :3].astype(np.float32)
    if sub.shape[0] == 0 or sub.shape[1] == 0: z = np.zeros((len(ys) - 1, len(xs) - 1), np.float32); return z, z.copy()
    ry = np.array(ys[:-1]) - ys[0]; rx = np.array(xs[:-1]) - xs[0]
    ry = np.minimum(ry, sub.shape[0] - 1); rx = np.minimum(rx, sub.shape[1] - 1)
    s_ = np.add.reduceat(np.add.reduceat(sub, ry, axis=0), rx, axis=1)
    n = np.outer(np.maximum(1, np.diff(ys)), np.maximum(1, np.diff(xs)))[..., None]
    m = s_ / n; lum = m.mean(2); col = m.max(2) - m.min(2)
    return lum, col


def _tops(a, tw, th, cx, fy, dx):
    """Heights (whole tiles up from my feet) of the top surfaces in column dx, at pixel resolution: rows where the middle half of
    the column turns from dark above to lit below over half a tile, and stays lit for a tile and a half."""
    H, W = a.shape[:2]; x0, x1 = int(cx + (dx - .25) * tw), int(cx + (dx + .25) * tw) + 1
    y0, y1 = max(0, int(fy - TOP * th)), min(H, int(fy + BOTTOM * th))
    if x0 < 0 or x1 > W or y1 - y0 < 4: return []
    p = a[y0:y1, x0:x1, :3].mean((1, 2), dtype=np.float32); hh = max(2, int(th * .5)); n = len(p)
    c = np.concatenate([[0.0], np.cumsum(p)]); out = []
    ys = np.arange(hh, n - hh)
    below = (c[ys + hh] - c[ys]) / hh; above = (c[ys] - c[ys - hh]) / (ys - (ys - hh)); d = below - above
    k = int(1.5 * th); e = np.minimum(n, ys + k); deep = (c[e] - c[ys]) / np.maximum(1, e - ys)
    ok = (d >= STEP) & (deep >= LITV)
    for i in np.flatnonzero(ok):
        lo, hi = max(0, i - hh), min(len(d), i + hh + 1)
        if d[i] >= d[lo:hi].max(): out.append(int(round((fy - (y0 + ys[i])) / th)))
    return sorted(set(out))


def read(a, tile=None, pointer=None):
    """The scene in one lit picture. pointer: (x, y) in pixels of the mouse pointer, left out of things."""
    tw, th, cx, fy = geometry(a, tile)
    lum, col = cells(a, tile); R, C = lum.shape                 # rows: k = r - TOP (k 0 = just under my feet); h of a top at row r = -(r - TOP)
    ground, lit_cols = {}, []
    for c in range(C):
        dx = c - SPAN; p = lum[:, c]
        seen = p[TOP - 4:TOP + 4].max() >= LITV                  # something round my level is lit in this column
        if not seen: ground[dx] = None; continue
        lit_cols.append(dx)
        hs = _tops(a, tw, th, cx, fy, dx)
        low = [h for h in hs if h <= (0 if abs(dx) == 1 else 3)]     # beside me: my body and the item in my hand stand in rows 1-3
        if low: h = min(low, key=lambda v: (abs(v), -v))     # the top nearest my feet (a creature or a lit wall above is not the floor)
        elif hs: h = min(hs)                                     # a wall that rises above my head
        elif p[TOP:].max() < LITV: h = -9                        # lit at my level, nothing lit under it: a pit as deep as I can see
        elif p[:TOP].min() >= LITV: h = 9                        # lit and solid all the way up: a wall beyond the picture
        else: h = None
        if dx == 0: h = 0 if h is None or abs(h) <= 1 else h     # my own body stands in this column
        ground[dx] = h
    lit = [min(lit_cols), max(lit_cols)] if lit_cols else None
    things = []
    if lit:
        mark = np.zeros((R, C), bool)
        for c in range(C):
            dx = c - SPAN; h = ground.get(dx)
            if h is None: continue
            air = [r for r in range(R) if -(r - TOP) > h]            # rows above the ground in this column
            if len(air) < 2: continue
            base = float(np.median(lum[air, c])); bc = float(np.median(col[air, c]))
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
    """OPEN (22 Dec, film claude_65): explore ended twice at once with "a wall above my jump at 1 tiles" on dry sand by day and under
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
    if "daycases" in sys.argv: day_cases()
    if "selftest" in sys.argv: selftest()
    elif "score" in sys.argv: score(sys.argv[-1] if sys.argv[-1] in ("held", "tune") else "tune")
