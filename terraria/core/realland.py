"""core/realland.py   Real terrain as simulator worlds: windows cut from my two test worlds (worldfile.py), played by rehearse.py's units.

    realland.py build          cut the windows -> ../knowledge/gametext/terrain_heart_windows.npz (the game's data: .gitignore covers it)
    realland.py selftest
    W = land(kind, i, seed)    the i-th window ("surface": I stand on the ground by day, a deep cave's mouth within MOUTH tiles;
                               "under": wholly underground, a heart somewhere in it) as a RehearseWorld. It sets world's grid: use inside `with grid():`

BLIND ON PURPOSE: windows have random names and order, half are mirrored, and neither the file nor any print says which world one is from or
where it was cut. Do not add that: I must not learn where hearts are in my own worlds.
A window's end is rock MARGIN tiles thick that no pick breaks, and W.edge names the side as soon as I am NEAR it: a run that meets it has ended
there, by name (the hunt board's edge was an invisible stop).
Not modelled: trees, background walls beyond "is the sky open here", ores, chests, doors, traps, falling sand, creatures underground, heat."""
import contextlib, json, math, os, random, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
import worldfile, world, rehearse as R
FILE = os.path.join(worldfile.OUT, "terrain_heart_windows.npz")
SOLID, WET, LAVA, PLAT, HEART, POT = 1, 2, 4, 8, 16, 32
SIZE = dict(surface=(800, 460), under=(400, 300)); COUNT = dict(surface=60, under=90); UP = 60          # tiles wide, high; windows cut; rows over a surface start
def marks():
    """The heart task's pass marks as written: {id: text} (knowledge/abilities.json)."""
    return {a["id"]: a["pass"] for a in json.load(open(os.path.join(HERE, "..", "knowledge", "abilities.json"), encoding="utf-8"))["heart"]["abilities"]}
MOUTH, DEEP = (int(re.search(p, marks()["get_under"]).group(1)) for p in (r"mouth within (\d+) tiles", r"standing (\d+) tiles deep"))
MARGIN, NEAR = 6, 3
HEART_KIND, POT_KIND = 12, 28              # the game's tile ids (TileID.Heart, read from the game's own list; pots)
LOOSE = (191, 192, 189, 196, 460, 202, 195, 384, 383)      # living trees, clouds: solid, not the ground


# ---------------------------------------------------------------- reading a whole world
def label(M):
    """Connected parts (4 neighbours) of a mask -> int32 labels, 0 = not in it."""
    n = int(M.sum()); idx = np.zeros(M.shape, np.int32); idx[M] = np.arange(1, n + 1); a, b = M[1:] & M[:-1], M[:, 1:] & M[:, :-1]
    u = np.concatenate([idx[1:][a], idx[:, 1:][b]]); v = np.concatenate([idx[:-1][a], idx[:, :-1][b]]); lab = np.arange(n + 1, dtype=np.int32)
    while True:
        p, q = lab[u], lab[v]; k = p != q
        if not k.any(): break
        u, v, p, q = u[k], v[k], p[k], q[k]; np.minimum.at(lab, np.maximum(p, q), np.minimum(p, q))
        while (lab[lab] != lab).any(): lab = lab[lab]
    out = np.zeros(M.shape, np.int32); out[M] = lab[1:]; return out


def fits(S):
    """[c, r]: my body (2 wide, 3 high) fits with its left foot in column c and its feet in row r. Rows go UP."""
    f = np.zeros(S.shape, bool); f[:-1, :-2] = ~(S[:-1, :-2] | S[1:, :-2] | S[:-1, 1:-1] | S[1:, 1:-1] | S[:-1, 2:] | S[1:, 2:]); return f


def _ground(T):
    """-> per column, in the file's rows (down): the ground's line smoothed over 61 columns; the first row that is not open sky (rock or a back wall)."""
    s = T["solid"] & ~np.isin(T["kind"], LOOSE); W, H = s.shape; K = 60
    c = np.concatenate([np.zeros((W, 1), int), np.cumsum((s | T["wall"]).astype(np.int16), 1)], 1); d = np.zeros((W, H)); d[:, :H - K] = (c[:, K:H] - c[:, :H - K]) / K
    ok = s & (d >= .7); g = np.where(ok.any(1), ok.argmax(1), H - 1); p = np.pad(g, 30, mode="edge"); line = np.median(np.lib.stride_tricks.sliding_window_view(p, 61), 1).astype(int)
    shut = (s | T["wall"]) & (np.arange(H)[None, :] >= line[:, None] - 50); return line, np.where(shut.any(1), shut.argmax(1), H - 1)


def _starts(T, line):
    """Surface cells to start from (left foot's column, feet's row in the file's rows) with the mouth of a cave DEEP tiles deep within MOUTH columns."""
    f = fits(T["solid"][:, ::-1])[:, ::-1]; W, H = f.shape                                      # f[x, y]: feet in row y
    depth = np.arange(H)[None, :] - line[:, None]; M = f & (depth >= 1); lb = label(M); deepest = np.zeros(lb.max() + 1); np.maximum.at(deepest, lb[M], np.broadcast_to(depth, M.shape)[M])
    out = f & ~M; near = np.zeros_like(M); near[1:] |= out[:-1]; near[:-1] |= out[1:]; near[:, 1:] |= out[:, :-1]
    x = np.nonzero((near & M & (deepest[lb] >= DEEP)).any(1))[0]; hold = T["solid"] | T["plat"]; L = []
    for c in range(60, W - 60):
        y = int(np.argmax(hold[c, line[c] - 40:line[c] + 12] | hold[c + 1, line[c] - 40:line[c] + 12])) + line[c] - 41
        if f[c, y] and (hold[c, y + 1] or hold[c + 1, y + 1]) and depth[c, y] < 5 and not T["solid"][c:c + 2, max(0, y - 60):y - 2].any() and not T["liquid"][c:c + 2, y - 2:y + 1].any() and len(x) and np.abs(x - c).min() <= MOUTH: L.append((c, y))
    return L


def build(seed=20261224):
    """Every window of both worlds, shuffled under random names."""
    rng = random.Random(seed); bag = []
    for name in worldfile.ALLOWED:
        T = worldfile.load(name); line, shut = _ground(T); W, H = T["solid"].shape
        code = (T["solid"] * SOLID + ((T["liquid"] >= 128) & ~T["lava"] & ~T["solid"]) * WET + ((T["liquid"] > 0) & T["lava"]) * LAVA + T["plat"] * PLAT + (T["kind"] == HEART_KIND) * HEART + (T["kind"] == POT_KIND) * POT).astype(np.uint8)
        hx, hy = np.nonzero(T["kind"] == HEART_KIND); k = len(worldfile.ALLOWED)
        S = _starts(T, line); at = [("surface", *rng.choice(S)) for _ in range(COUNT["surface"] // k)]
        for _ in range(COUNT["under"] // k): i = rng.randrange(len(hx)); at.append(("under", int(hx[i]) + rng.randint(-120, 120), int(hy[i]) + rng.randint(-80, 80)))
        for kind, x, y in at:
            w, h = SIZE[kind]; xa = min(max(45, x - w // 2), W - 45 - w); ya = y - UP if kind == "surface" else y - h // 2; ya = min(max(45, ya), H - 45 - h)
            a = code[xa:xa + w, ya:ya + h][:, ::-1]; Y0 = -(h - 1 - (y - ya)); i = x - xa; g = np.array([Y0 + h - (shut[xa:xa + w] - ya), Y0 + h - (line[xa:xa + w] - ya)])
            if rng.random() < .5: a, g, i = a[::-1], g[:, ::-1], w - 2 - i
            bag.append((kind, a.copy(), g.astype(np.int16), -i, Y0))
    rng.shuffle(bag); out = {}
    for kind, a, g, x0, y0 in bag: n = f"{kind}_{rng.getrandbits(32):08x}"; out[n + "|a"], out[n + "|g"], out[n + "|o"] = a, g, np.array([x0, y0], np.int16)
    np.savez_compressed(FILE, **out); print(f"{len(bag)} windows: " + ", ".join(f"{sum(b[0] == k for b in bag)} {k}" for k in SIZE))


_all = None
def names(kind):
    global _all
    if _all is None:
        if not os.path.exists(FILE): build()
        _all = np.load(FILE)
    return sorted({n.split("|")[0] for n in _all.files if n.startswith(kind + "_")})


# ---------------------------------------------------------------- a window as a world
class RealWorld(R.RehearseWorld):
    """edge: the side of the window I have come to, None inside it. Lava kills at a touch (GUESS: the wiki's 80 a touch and the burning after it
    are more than my 100 life in about a second); no unit's sense names it."""
    edge = None; lava = None
    def rooted(self, c, r):                                                # the window's rim: no pick breaks it
        return not (world.X0 + MARGIN <= c < world.X1 - MARGIN and r >= world.Y0 + MARGIN and (self.open_top or r < world.Y1 - MARGIN)) or super().rooted(c, r)
    def target(self, way):                                                 # a stair rises a tile for each tile on, as live (film claude_66; the hunt's worlds use the same)
        if way in self.DIRS: import shaft_test; return shaft_test.StairWorld.target(self, way)
        return super().target(way)
    def depth(self): return float(self.line[int(math.floor(self.mx)) - world.X0]) - self.my      # tiles under the surface's smoothed line
    def apply(self, c):
        super().apply(c); a, b = self.feet(self.mx); r = int(math.floor(self.my + 1e-6)); m = MARGIN + NEAR
        if self.life > 0 and self.lava[a - world.X0:b + 1 - world.X0, max(0, r - world.Y0):r + 3 - world.Y0].any(): self.dmg.append((round(self.t, 2), round(self.life), "lava")); self.life = 0.0; self.cause = "lava"
        self.edge = self.edge or ("west" if a < world.X0 + m else "east" if b >= world.X1 - m else "bottom" if r < world.Y0 + m else "top" if not self.open_top and r + 3 >= world.Y1 - m else None)


@contextlib.contextmanager
def grid():
    keep = world.X0, world.X1, world.Y0, world.Y1
    try: yield
    finally: world.X0, world.X1, world.Y0, world.Y1 = keep


def _corners(m):
    """The lower left tile of each 2 x 2 thing in a mask, in world tiles."""
    q = m.copy(); q[1:] &= ~m[:-1]; q[:, 1:] &= ~m[:, :-1]; return [(int(c) + world.X0, int(r) + world.Y0) for c, r in np.argwhere(q)]


def land(kind, i, seed=0):
    L = names(kind); n = L[i % len(L)]; a, g, (x0, y0) = _all[n + "|a"], _all[n + "|g"].astype(int), _all[n + "|o"].tolist(); w, h = a.shape; rng = random.Random(seed * 977 + 3)
    world.X0, world.X1, world.Y0, world.Y1 = x0, x0 + w, y0, y0 + h
    W = RealWorld(seed, rng.randint(*R.N["torches"])); W.window, W.open_top = n, kind == "surface"; rim = np.ones((w, h), bool); rim[MARGIN:-MARGIN, MARGIN:(None if W.open_top else -MARGIN)] = False
    W.solid = (a & SOLID > 0) | rim; W.wet = (a & WET > 0) & ~W.solid; W.lava = (a & LAVA > 0) & ~W.solid; W.plat = {(int(c) + x0, int(r) + y0) for c, r in np.argwhere(a & PLAT > 0)}
    W.prof = {c: int(g[0][c - x0]) for c in range(x0, x0 + w)}; W.surface = dict(W.prof); W.line = g[1]; W._top = None
    W.cavem = ~W.solid & (np.arange(y0, y0 + h)[None, :] < g[0][:, None] - 3)
    W.crystals = [dict(c=c, r=r, taken=False, near_water=bool(W.wet[c - x0:c + 2 - x0, r - y0:r + 2 - y0].any()), seen=None, named=None) for c, r in _corners((a & HEART > 0) & ~rim)]
    W.pots = [dict(c=c, r=r, loot=rng.choices((("torch", rng.randint(3, 8)), ("rope", rng.randint(10, 20)), ("potion", 1), (None, 0)), (4, 2, 2, 2))[0], broken=False) for c, r in _corners((a & POT > 0) & ~rim)]
    W.corrs, W.openings, W.links, W.waters = [], [], [], []; W.sync_things(); W.start = "day"; W.t_off = rng.uniform(60.0, 300.0); W.spawn = dict(day_slimes=W.open_top, night_zombies=W.open_top)
    stand(W, 0, 0); return W


def stand(W, c, r):
    """My left foot in column c, my feet in row r: the start, and where a death puts me back."""
    W.mx = W.spawn_x = W.x0 = c + 1.0; W.my = W.y0 = W.top_y = float(r); W.vx = W.vy = 0.0; W.air = False; W.last_change = (0.0, W.mx, W.my, 0)


def selftest():
    with grid():
        for kind in SIZE:
            W = land(kind, 0); assert W.edge is None and (W.on_surface() if kind == "surface" else not W.on_surface()), kind
        # a heart in the frame: unseen in unlit rock, named wherever a light stands by it; a pot stands out without a name
        W = land("under", 1); c, r = world.X0 + 200, world.Y0 + 150; W.solid[c - 45 - world.X0:c + 5 - world.X0, r - world.Y0:r + 6 - world.Y0] = False; W._top = None; W.lamps = []
        W.crystals, W.pots = [dict(c=c, r=r, taken=False, near_water=False, seen=None, named=None)], [dict(c=c - 38, r=r, loot=(None, 0), broken=False)]; stand(W, c - 41, r)
        said = lambda: sorted(t[0] for t in R.things_seen(W)); assert said() == [], said()
        W.lamps = [(c + 1.0, r + 1.0)]; assert said() == ["Life Crystal"], said()
        W.lamps += [(c - 37.0, r + 1.0)]; assert said() == ["Life Crystal", "something"], said()
        W.lava[:] = False; W.apply({}); assert W.life > 0; a, _ = W.feet(W.mx); W.lava[a - world.X0, int(W.my) - world.Y0] = True; W.apply({}); assert W.life <= 0 and W.cause == "lava"
        for side in ("west", "east", "bottom", "top"):                    # the rim has a name and does not break
            W = land("under", 2); c = dict(west=world.X0 + MARGIN + 1, east=world.X1 - MARGIN - 3).get(side, world.X0 + 200); r = dict(bottom=world.Y0 + MARGIN + 1, top=world.Y1 - MARGIN - 4).get(side, world.Y0 + 150)
            W.solid[c - world.X0:c + 2 - world.X0, r - world.Y0:r + 3 - world.Y0] = False; W.lava[:] = False; stand(W, c, r); W.apply({}); assert W.edge == side, (side, W.edge)
        assert W.rooted(world.X0 + 2, world.Y0 + 100) and not W.rooted(world.X0 + 50, world.Y0 + 100)
    print("realland selftest: a heart is named where it is lit and only there, a pot is not named, lava kills, every rim has its name: OK")


if __name__ == "__main__":
    if sys.argv[1:] == ["build"]: build()
    elif sys.argv[1:] == ["selftest"]: selftest()
    else: print(__doc__)
