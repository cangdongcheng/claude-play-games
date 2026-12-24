"""core/groundline.py   The ground's line to the edge of the screen, for a body that runs (23 Dec 2026).

    r = read(a)                 a: full RGB picture (1920x1080 live, 1280x720 film) -> dict or None (no map, no picture)
        r["h"]    {dx: height}  tiles from my feet's row (+ up): the top of the ground a walker meets, dx = tile column (-1, 0 = my body)
        r["code"] {dx: code}    int | "pit" | "water" | "wall" | None      (what events() and the speed rule take)
        r["src"]  {dx: "map" | "near"}                                     which witness gave the column
    events(r, way)              what is ahead, nearest first: dict(kind= rise | wall | drop | pit | water | unknown, d=, size=, sure=, say=)
    Line().update(r, x)         the line remembered along x while I run: columns my own map icon hides were read when they were far ahead
    speed_limit(known, cadence) tiles/s that still stops inside `known` tiles of read ground
    groundline.py score tune|held   groundline.py chasm   groundline.py time      (truth: ../knowledge/groundline_truth.json)

Two witnesses (marks on ../knowledge/groundline_truth.json, 44 pictures by eye; tune 24, held-out 20, scored once 23 Dec):
  MAP   the minimap is drawn from tile data: no parallax, 1.05 px a tile at 1080 (.70 at 720). Sky -> first tile = the top of the ground.
        Its colour is the tile's map colour x the light there: a block under the open sky is bright (over BLOCK), a wall behind open
        air is darker (a HOLE), and down the hole the floor is where the colour steps up and the light dies. Reaches the picture's edge.
        Blind: under my head icon, unexplored, no sky above (caves), ground first seen at night (height without a floor check).
  NEAR  the main view's black edge: by day the ground is lit for a few tiles and black below; no backdrop is black. The edge's height
        plus an offset learned on THIS picture from the map's columns fills the columns hidden by my icon. Weak over tunnels.
Height within 1 tile at 1920x1080: tune 815 of 881 columns said, held-out 1090 of 1252. 1280x720 film: 667 of 849 and 154 of 273 (its map
is under a pixel a tile). NEAR alone: 88 of 100 and 87 of 129. Holes are told less surely than heights (see score). NOT VALIDATED LIVE.
Caves: says nothing (None). The scale holds for the map's default zoom only: its + and - buttons change it, unread here.
"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
import minimap as M

POINTS = 1456 / 120              # reference points a tile (units.TILE): the view's x is in points, as the body's (23 Dec: 16 here made known ground shrink by a quarter of every tile walked)
MAP_PX = 1.05                    # map pixels a tile at 1080 lines (fitted on the tuning looks, 604 columns: best 1.05-1.07; 1.0 is 3 tiles off at the edge)
SPAN = 59                        # columns each way: half of 1920 / 16 px, less one
OX, OY = 0.5, 0.0                # px at 1080: the map's centre against my body's (same fit)
FEET = 3                         # map rows from the map's centre to the top of the ground I stand on (measured: looks 192411, 183219, 205209)
FEET_Y = 563 / 1080.0            # the same line in the main view (the ground I stand on, 23 px under the picture's centre)
DIM = 120                        # r+g+b: no tile within 6 columns lit better than this: too dark to tell a wall from a block
DARK = 24                        # r+g+b: black on the map (minimap.classify)
DEAD = .42                       # light left 4 tiles on: under it I look into blocks (.55^4 = .09), over it into open air (.92^4 = .72)
BLOCK = 230                      # r+g+b of a block's map colour in full light: grass 306, dirt 333, stone 384, sand 400; a dirt wall 176
STILL = .9                       # light kept from one row to the next: more than this, the row above was a thing (rubble, a grave), not a block
JUMP_UP = 1.3                    # a block is this much brighter than the wall over it (dirt 333 / dirt wall 176 = 1.9)
FLOOR_LIT = .22                  # a floor is believed when its light is at least this share of the picture's usual surface light
BY_DAY = 60                      # mean brightness of the backdrop over my head: under it no black edge is believed
THIN = 3                         # columns: something this narrow standing over both sides is a thing (trunk, torch, post), not the ground
JUMP, FALL = 6.12, 25.0          # knowledge/travel.json jump_height, fall_free (terraria.wiki.gg/wiki/Fall_damage)
OFF = 33                         # tiles from my feet's row to the picture's top
STEP, DROP, PIT_W = 3, 3, 2      # tiles: a rise / drop this reader can tell (a height is +-1: a step of 2 stays with view.py's near look); a hole narrower
                                 # than my body (2 wide) is run over


def _map(a):
    """The minimap as rows x columns of (r+g+b) and classes: columns -SPAN..SPAN, rows from 60 above to 50 below my feet's row."""
    r = M.locate(a)
    if r is None: return None
    x0, y0, x1, y1 = r; k = a.shape[0] / 1080.0; mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    M.ICON_MARGIN, M.ICON_MIN = max(1, int(round(2 * k))), max(4, int(round(8 * k)))
    sub = a[y0:y1, x0:x1]; g = M.classify(sub); ic = M._icons(sub)
    by0, by1 = int(my - M.ME_BOX[1] * k) - y0, int(np.ceil(my + M.ME_BOX[2] * k)) - y0
    bx0, bx1 = int(mx - M.ME_BOX[0] * k) - x0, int(np.ceil(mx + M.ME_BOX[0] * k)) - x0
    ic[by0:by1, bx0:bx1] = M._me_shape(sub[by0:by1, bx0:bx1], k); g[ic] = M.OTHER
    g[-int(round(M.BUTTONS[1] * k)):, -int(round(M.BUTTONS[0] * k)):] = M.OTHER
    cols = np.arange(-SPAN, SPAN + 1); kt = k * MAP_PX; nu = min(60, int((my - y0) / kt)); nd = min(50, int((y1 - my) / kt))
    xs = np.floor(mx - x0 + (cols + .5) * kt + OX * k).astype(int); ys = np.floor(my - y0 + (np.arange(-nu, nd) + .5) * kt + OY * k).astype(int)
    ok = (xs >= 0) & (xs < x1 - x0); xs = xs.clip(0, x1 - x0 - 1); ys = ys.clip(0, y1 - y0 - 1)
    if k < 1:                                                      # a film's colour is stored at half its size: the sky's edge from the
        Y = sub.astype(np.float32) @ np.array([.3, .59, .11], np.float32)      # brightness (sky about 155, grass 132, dirt 100)
        s = g == M.SKY; band = s.copy()
        for q in (1, 2): band[q:] |= s[:-q]; band[:-q] |= s[q:]
        g = np.where(band & (g != M.OTHER), np.where(Y >= 146, M.SKY, np.where(s, M.GROUND, g)), g)
    G = g[ys[:, None], xs[None]]; L = sub[ys[:, None], xs[None]].astype(np.int32).sum(2); G[:, ~ok] = M.OTHER
    return cols, nu, G, L, k


def read(a, near=True):
    m = _map(a) if a is not None else None
    if m is None: return None
    cols, nu, G, L, k = m; n, W = G.shape; feet = nu + FEET
    air = (G == M.SKY)
    top = np.full(W, -1); hid = np.zeros(W, bool)
    for c in range(W):                                             # from the lowest sky down: the skyline
        s = np.nonzero(air[:, c])[0]
        if s.size == 0: continue
        t = s[-1] + 1
        # sky far below a roof (a pit's mouth seen from the side) still counts: the lowest sky is what stands over the ground
        while t < n and G[t, c] == M.OTHER: hid[c] = True; t += 1
        if t < n: top[c] = t
        if (G[:t, c] == M.OTHER).any() and t < feet: hid[c] = True      # my icon stands in this column over the ground's place
    seen = top >= 0
    # things: narrower than THIN + 1 and higher than both sides
    t2 = top.copy()
    for w in range(1, THIN + 1):
        for c in range(1, W - w):
            l, r = t2[c - 1], t2[c + w] if c + w < W else -1
            if l >= 0 and r >= 0 and (t2[c:c + w] >= 0).all() and (t2[c:c + w] < min(l, r)).all(): t2[c:c + w] = max(l, r)
    top = t2
    li = lambda c, i: int(L[i, c]) if 0 <= i < n else 0
    first = [li(c, top[c]) for c in range(W) if seen[c] and not hid[c] and G[min(n - 1, top[c]), c] != M.WATER and li(c, top[c]) >= DARK]
    base = float(np.median(first)) if first else 0.0               # what a first block under the open sky looks like here, in this light
    block = min(BLOCK, .75 * base)
    code, h, src, depth = {}, {}, {}, {}
    for c in range(W):
        d = int(cols[c]); code[d] = None
        if not seen[c] or hid[c]: continue                         # hid: ground somewhere under an icon, height unseen
        t = int(top[c]); hh = feet - t
        if hh > OFF: continue                                      # ground above the top of the picture: nothing I can walk to
        src[d] = "map"
        if G[t, c] == M.WATER: code[d], h[d] = "water", hh; continue
        if li(c, t) < DIM and max(li(q, top[q]) for q in range(max(0, c - 6), min(W, c + 7)) if seen[q]) < DIM:
            # first seen at night, all round here: the height is there, whether it is ground or a hole's wall is not
            h[d], depth[d] = hh, "dark"; code[d] = hh; continue
        if li(c, t) >= block and (k >= 1 or L[t + 5:t + 9, c].max(initial=0) < DEAD * li(c, t + 2)):    # a block's own colour under the open sky: ground
            i = t
            while i < t + 3 and li(c, i + 1) >= STILL * li(c, i) and G[i + 1, c] != M.WATER: i += 1     # rubble, plants, a grave do not dim the light
            code[d] = h[d] = feet - i; continue                    # over the ground; the first block does
        i, floor = t, None                                         # darker than a block in full light: a wall behind open air. Down it to a floor
        while i < n - 8 and li(c, i) >= DARK:
            if G[i, c] == M.WATER: floor = "water"; break
            x = li(c, i); nx = li(c, i + 1)
            if nx >= JUMP_UP * x and i > t and L[i + 4:i + 8, c].max() < DEAD * nx: floor = i + 1; break      # the colour steps up to a block's and dies
            if i > t and L[i + 4:i + 8, c].max() < .5 * DEAD * x and x >= FLOOR_LIT * base: floor = i; break    # or the light dies as in blocks
            i += 1
        if floor == "water": code[d], h[d] = "water", feet - i
        elif floor is not None and li(c, floor) >= FLOOR_LIT * base: code[d] = h[d] = feet - floor
        else: code[d], h[d] = "pit", feet - i
    if not _by_day(a):               # 23 Dec (live, dawn): ground first seen at night beside ground seen by day read as "a hole 6 wide, no
        for d, c in list(code.items()):                            # floor seen" on a plain slope. A hole is told by light, and at night
            if c == "pit": code[d], depth[d] = h[d], "dark"        # there is none: the height stays, hole or ground is unknown
    r = dict(cols=cols, h=h, code=code, src=src, depth=depth, base=base, scale=k)
    if near: _near(a, r)
    return r


def _by_day(a):
    """The backdrop over my head is lit: day, on the surface (the same measure _near trusts its black edge by)."""
    H, W = a.shape[:2]; tile = W / 120.0; f = FEET_Y * H
    return bool(a[int(f - 14 * tile):int(f - 8 * tile):9, int(W * .3):int(W * .7):9].max(2).mean() >= BY_DAY)


def _near(a, r):
    """Columns the map hides under my icon, from the main view's black edge, its offset learned on this picture."""
    H, W = a.shape[:2]; tile = W / 120.0; f = FEET_Y * H
    if a[int(f - 14 * tile):int(f - 8 * tile):9, int(W * .3):int(W * .7):9].max(2).mean() < BY_DAY: return      # night: the edge is where the torches end
    miss = [d for d in range(-18, 19) if r["code"].get(d) is None]
    if not miss: return
    st = max(1, int(tile // 5)); y0 = int(f - 10 * tile); y1 = int(min(H, f + 24 * tile)); nrow = int((y1 - y0) / tile)
    c0, c1 = -30, 30; x0 = int(W / 2 + c0 * tile)
    p = a[y0:y1:st, x0:int(W / 2 + c1 * tile):st].max(2)
    ry = np.minimum(((np.arange(p.shape[0]) * st) / tile).astype(int), nrow - 1); cx = np.minimum((np.arange(p.shape[1]) * st / tile).astype(int), c1 - c0 - 1)
    acc = np.zeros((nrow, c1 - c0)); cnt = np.zeros((nrow, c1 - c0))
    np.add.at(acc, (ry[:, None], cx[None]), p); np.add.at(cnt, (ry[:, None], cx[None]), 1); q = acc / np.maximum(1, cnt)
    edge = {}
    for j in range(c1 - c0):
        lit = np.nonzero(q[:, j] >= 9)[0]
        if lit.size and lit[-1] < nrow - 1: edge[c0 + j] = 10 - int(lit[-1] + 1)     # height of the first black row's top
    both = [r["h"][d] - edge[d] for d in edge if isinstance(r["code"].get(d), int) and d not in r["depth"]]
    if len(both) < 8: return
    off = float(np.median(both)); spread = float(np.median(np.abs(np.array(both) - off)))
    if spread > 1.0: return
    seen = np.array([(d, r["h"][d]) for d in range(-24, 25) if isinstance(r["code"].get(d), int)])
    if len(seen) < 6: return
    for d in miss:                                                 # a tunnel under a roof of earth sinks the edge: only what lies within 3 tiles
        # of the line between the seen heights; a hole under my icon is the memory's to know (Line) and view.py's
        if d in edge and abs(edge[d] + off - np.interp(d, seen[:, 0], seen[:, 1])) <= 3: r["h"][d] = r["code"][d] = int(round(edge[d] + off)); r["src"][d] = "near"


def seq(code, way):
    """The codes outward from my body: [code at 1, 2, ... tiles from my edge column]."""
    return [code.get(d if way == "east" else -d - 1) for d in range(1, SPAN)]


def events(r, way, upto=SPAN):
    """What a runner must know that way, nearest first. d = tiles from my column to its first column. A step counts when two columns
    before it and two after it agree (one odd column is a misreading, a stair of ones is walked)."""
    A = seq(r["code"], way)[:upto]; out = []; n = len(A); i = 0
    I = lambda q: [c for c in q if isinstance(c, int)]
    quiet = -1                                                     # the edge just named: its second column is not a second edge
    while i < n:
        c = A[i]; d = i + 1
        if c in ("pit", "water"):
            j = i
            while j + 1 < n and (A[j + 1] == c or j + 2 < n and A[j + 2] == c): j += 1
            w = j - i + 1; far = (I(A[j + 1:j + 4]) or [None])[0]; near = (I(A[max(0, i - 3):i]) or [None])[-1]
            if c == "pit" and w >= PIT_W: out.append(dict(kind="pit", d=d, size=w, far=far, near=near, sure=.9 if w >= 3 else .6, say=f"a hole {w} wide at {d}, no floor seen, far lip {'at %+d' % far if far is not None else 'not seen'}"))
            if c == "water" and w >= 3: out.append(dict(kind="water", d=d, size=w, far=far, near=near, sure=.9, say=f"water {w} wide at {d}, far bank {'in view' if far is not None else 'NOT in view'}"))
            i = j + 1; continue
        if isinstance(c, int) and i > quiet:
            pre = I(A[max(0, i - 2):i])
            for q in (0, 1):
                nxt = I(A[i + q:i + q + 2])
                if len(pre) < 1 or len(nxt) < 1 or q and not isinstance(A[i], int): break
                up, dn = min(nxt) - max(pre), max(nxt) - min(pre)
                if up >= STEP:
                    size = max(nxt) - max(pre); k = "wall" if size > JUMP else "rise"
                    out.append(dict(kind=k, d=d, size=size, sure=.8 if len(pre + nxt) == 4 else .5, say=f"a {k} of {size} at {d}")); quiet = i + 2; break
                if dn <= -DROP:
                    size = min(pre) - min(I(A[i:i + 6])); k = "pit" if size > FALL else "drop"
                    out.append(dict(kind=k, d=d, size=size, sure=.8 if len(pre + nxt) == 4 else .5, say=f"a drop of {size} at {d}, floor seen")); quiet = i + 2; break
        i += 1
    return out


class Line:
    """The line kept while I move: what the map shows 15-59 tiles ahead is still known when it comes under my icon (it hides about 14
    tiles of the side I face). Kept per column of the world along my way; heights joined by the columns both readings share."""
    KEEP_S = 30.0                    # s: older than this and it is forgotten (blocks change, x drifts)

    def __init__(self): self.c = {}

    def update(self, r, x, t=0.0):
        """r: read(a); x: my place in tiles (any origin, east +). -> r with the hidden columns filled from memory (src 'kept')."""
        if r is None: return None
        X = int(round(x)); both = [self.c[X + d][0] - h for d, h in r["h"].items() if isinstance(r["code"].get(d), int) and r["src"].get(d) == "map" and X + d in self.c and isinstance(self.c[X + d][1], int)]
        if len(both) >= 8:
            off = float(np.median(both))
            if np.median(np.abs(np.array(both) - off)) > 1.5: self.c.clear(); off = 0.0        # another place (a jump of the view): start again
        else: self.c.clear(); off = 0.0
        self.c = {k: v for k, v in self.c.items() if t - v[2] <= self.KEEP_S}
        for d, c in r["code"].items():
            if c is not None and r["src"].get(d) == "map": self.c[X + d] = (r["h"][d] + off, c, t)
        for d, c in list(r["code"].items()):
            if r["src"].get(d) == "map" and c is not None: continue
            m = self.c.get(X + d)
            if m: r["h"][d] = int(round(m[0] - off)); r["code"][d] = r["h"][d] if isinstance(m[1], int) else m[1]; r["src"][d] = "kept"
        return r


def known(r, way):
    """Tiles of ground read without a hole in the reading, from my body outward: where a runner's knowledge ends (gaps of 2 bridged)."""
    A = seq(r["code"], way); k = miss = 0
    for i, c in enumerate(A):
        if c is None:
            miss += 1
            if miss > 2: break
        elif r.get("depth", {}).get(i + 1 if way == "east" else -i - 2) == "dark": break      # a height, but wall or ground not told apart
        else: miss = 0; k = i + 1
    return k


COAST, KEEP = .45, 2.0           # holds.Go.STOP: tiles covered after the reading that decides, per tile/s (the .1 s tick is in it); + my margin


def speed_limit(tiles, cadence=.3, keep=KEEP):
    """tiles/s that still stops `keep` tiles inside `tiles` of known ground: v x (COAST + cadence) + keep <= tiles."""
    return max(0.0, (float(tiles) - keep) / (COAST + cadence))


CRAWL = 4.0                      # tiles/s where nothing is read: stops within (COAST + .3) x 4 = 3 tiles, inside view.py's 9 columns


class Walk:
    """What holds.Go asks each tick: how fast may I run, and is there a hole ahead that two readings running agree on."""
    def __init__(self): self.line, self.r, self.t, self.x0, self.cand, self.sure = Line(), None, None, 0.0, [], {}

    def read(self, v, way, x, now, gap=2):
        """v: the view (view.py; v["far"] = read(picture), v["x"] in points, v["t"]); x: my place now, tiles. gap: a hole this narrow (2: none;
        a 3-wide hole 31 deep was fallen into in the rehearsal, jump or not) with its far lip near my height is left to Go._pit. -> dict(limit tiles/s, known, pit (d, why) or None)."""
        s = 1 if way == "east" else -1
        if v and v.get("t") != self.t:
            self.t = v.get("t"); self.x0 = v.get("x", 0.0) / POINTS; f = v.get("far")
            self.r = self.line.update(dict(f, h=dict(f["h"]), code=dict(f["code"]), src=dict(f["src"])), self.x0, now) if f else None
            holes = []
            for e in events(self.r, way) if self.r else []:
                if e["kind"] != "pit" or e["size"] < 3: continue
                far, near = e.get("far"), e.get("near")
                if "far" in e and e["size"] <= gap and far is not None and near is not None and abs(far - near) <= 2: continue
                at = self.x0 + s * e["d"]; holes.append(at)
                if any(abs(at - q) <= 3 for q in self.cand): self.sure[round(at)] = e["say"]
            self.cand = holes
        gone = (x - self.x0) * s; k = known(self.r, way) if self.r else 0
        near = 0
        for c in (v or {}).get("E" if s > 0 else "W") or ():       # the near eyes: columns until the first that is not seen
            if c in ("dark", "drop", "deep"): break
            near += 1
        k = max(k, near) - gone; ahead = sorted((s * (at - x), why) for at, why in self.sure.items() if s * (at - x) > 0)
        return dict(limit=max(CRAWL, speed_limit(k)), known=k, read=self.r is not None, pit=(ahead[0][0], "the ground line, two readings running: " + ahead[0][1]) if ahead else None)


def from_world(solid, wet, a, b, ft, seen=lambda c, r: True, fade=14, up=OFF, x0=-10 ** 9, x1=10 ** 9, top=None):
    """read()'s dict from a simulated world: solid(c, r), wet(c, r) tiles, my feet's columns a..b, ft the row above my floor.
    top(c, r), optional: the highest row <= r that is solid or wet. A hole's light is gone about `fade` rows down (the chasm of film claude78_0141-42: 12-16 rows): deeper reads as "pit", as live."""
    code, h, src = {}, {}, {}
    for d in range(-SPAN, SPAN + 1):
        c = b + d if d >= 0 else a + d + 1; code[d] = None
        if not x0 <= c < x1: continue
        r = ft + up
        if solid(c, r): continue
        if top is not None: r = max(ft - 24, top(c, r))            # the same scan, looked up (a world whose land does not change)
        while top is None and r > ft - 24 and not solid(c, r) and not wet(c, r): r -= 1
        k = r + 1 - ft
        if not seen(c, r + 1) and not (k < -fade and seen(c, ft)): continue        # a floor out of sight under a lit mouth is a hole, not nothing
        h[d], src[d] = k, "map"
        code[d] = "water" if wet(c, r) else k
    for d in list(h):                                              # deeper than the light goes, against the ground beside it
        side = [h[q] for q in range(d - 6, d + 7) if q in h]
        if isinstance(code[d], int) and max(side) - h[d] > fade: code[d] = "pit"
    return dict(cols=None, h=h, code=code, src=src, depth={}, base=1.0, scale=1.0)


# ------------------------------------------------------------------ the marks
def _truth(split):
    T = json.load(open(os.path.join(HERE, "..", "knowledge", "groundline_truth.json"), encoding="utf-8"))[split]; out = {}
    for k, s in T.items():
        c = {}
        for part in s.split():
            rng, v = part.rsplit(":", 1); a, _, b = rng.partition(".."); b = b or a
            for d in range(int(a), int(b) + 1): c[d] = {"P": "pit", "W": "water"}.get(v, v if v in "X?" else None) if v in "PWX?" else int(v)
        out[k] = c
    return out


def _pic(k):
    import glob
    from PIL import Image
    g = glob.glob(os.path.join(HERE, "runs", k + "_look.png")) + glob.glob(os.path.join(HERE, "runs", "groundline", "claude78_" + k + "_*.png"))
    return np.asarray(Image.open(g[0]).convert("RGB"))


def score(split, say=print):
    tot = {}; ev = {k: [0, 0, 0, 0] for k in ("rise", "wall", "drop", "pit", "water")}      # due, found, false, wrong kind
    def add(g, k, n=1): tot.setdefault(g, {}).setdefault(k, 0); tot[g][k] += n
    for k, T in _truth(split).items():
        a = _pic(k); r = read(a); bad = []; g720 = "film720" if a.shape[0] < 1080 else "look1080"; loc = [0, 0, 0]
        if r is None: say(k, "NO MAP"); continue
        for d, t in T.items():
            c = r["code"].get(d); g = [g720, "src " + r["src"].get(d, "none")]
            if t in ("?", "X"): res = "right unknown" if c is None else "claimed in the dark"
            elif c is None: res = "unknown"
            elif isinstance(t, int): res = "ok" if isinstance(c, int) and abs(c - t) <= 1 else "wrong"
            else: res = "ok" if c == t else "wrong"
            for q in g: add(q, res)
            if res in ("wrong", "claimed in the dark"): bad.append(f"{d}:{t}>{c}")
        dump = []
        for way in ("west", "east"):
            tc = {d: (None if v in ("?", "X") else v) for d, v in T.items()}
            E = events(dict(code=tc), way); R = events(r, way); used = set()
            for e in E:
                same = lambda q: q["kind"] == e["kind"] or {q["kind"], e["kind"]} <= {"rise", "wall"} or {q["kind"], e["kind"]} <= {"drop", "pit"}
                m = [i for i, q in enumerate(R) if i not in used and abs(q["d"] - e["d"]) <= 2 and same(q)]
                ev[e["kind"]][0] += 1
                if m: used.add(m[0]); ev[e["kind"]][1] += 1; ev[e["kind"]][3] += R[m[0]]["kind"] != e["kind"]
                else: dump.append(f"MISS {way} {e['say']}")
            for i, q in enumerate(R):
                x = q["d"] if way == "east" else -q["d"] - 1; s = 1 if way == "east" else -1
                if i in used or not any(x + j in tc and tc[x + j] is not None for j in (0, 1, -1)) or not any(x - s * j in tc for j in (1, 2)): continue
                if any(abs(q["d"] - e["d"]) <= 2 for e in E): continue
                ev[q["kind"]][2] += 1; dump.append(f"FALSE {way} {q['say']}")
        say(k, "wrong", len(bad), " ".join(bad[:14]), "|", "; ".join(dump))
    for g, v in tot.items():
        n = v.get("ok", 0) + v.get("wrong", 0); say(f"{g}: height within 1 (or the kind) {v.get('ok', 0)} of {n} said = {v.get('ok', 0) / max(1, n):.1%}; {v}")
    say("events due / found within 2 tiles / false / found but drop-pit or rise-wall confused:", ev)
    return tot, ev


def _slide(p, q, most=16):
    """Tiles gone west between two readings a second apart: the shift at which the two lines agree best."""
    best = (9e9, 0)
    for k in range(-2, most):
        D = [p["h"][d - k] - h for d, h in q["h"].items() if q["src"].get(d) == p["src"].get(d - k) == "map" and isinstance(q["code"][d], int) and isinstance(p["code"].get(d - k), int)]
        if len(D) >= 30: m = float(np.mean(np.abs(np.array(D) - np.median(D)))); best = min(best, (m, k))
    return best[1]


def chasm(say=print, pattern="claude78_014[12]*.png", way="west"):
    """The walk of 23 Dec again, one film frame a second, through Walk as holds.Go would ask it. -> [(frame, limit, pit)]"""
    import glob
    from PIL import Image
    K = Walk(); x = 0; prev = None; out = []
    for t, p in enumerate(sorted(glob.glob(os.path.join(HERE, "runs", "groundline", pattern)))):
        r = read(np.asarray(Image.open(p).convert("RGB"))); k = _slide(prev, r) if prev and r else 0; x -= k; prev = r or prev
        f = K.read(dict(t=t, x=x * POINTS, far=r), way, x, float(t)); raw = [e["say"] for e in (events(r, way) if r else []) if e["kind"] == "pit" and e["size"] >= 3]
        out.append((os.path.basename(p)[9:-4], f["limit"], f["pit"]))
        say(out[-1][0], f"moved {k:2d}, known {f['known']:.0f}, limit {f['limit']:.0f} t/s", "| this frame:", "; ".join(raw) or "-", "| STOP:", f"pit at {f['pit'][0]:.0f}" if f["pit"] else "-")
    return out


if __name__ == "__main__":
    import ctypes; ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    w = sys.argv[1] if len(sys.argv) > 1 else "chasm"
    if w == "score": score(sys.argv[2])
    if w == "chasm": chasm()
    if w == "time":
        import time
        for k in ("20261220_202957", "20261221_195254", "014159"):
            a = _pic(k); read(a); t = time.perf_counter(); [read(a) for _ in range(20)]; m = (time.perf_counter() - t) * 50; read(a, near=False)
            t = time.perf_counter(); [read(a, near=False) for _ in range(20)]; print(k, a.shape, f"{m:.1f} ms; the map alone {(time.perf_counter() - t) * 50:.1f} ms")
