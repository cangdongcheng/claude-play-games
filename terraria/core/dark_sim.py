"""core/dark_sim.py   The dark guard, descend's own light and water, in the L0/L1 world (world.py) with the REAL loop and holds.
21 Dec night, after the quiz (death 85, the lake; five descend stalls under the last torch). Offline: nothing reaches Windows
(the real gamepad.check runs with win32api's calls replaced by nothing, world.World._real_guard).

    dark_sim.py shafts [N]     N seeded shafts of 80 tiles at night, in calls of 30 tiles (as in the quiz): stalls (descend calls that
                               ended without their tiles), torches per 10 tiles
    dark_sim.py pools [N]      N shafts ending in a pool: did the stop come before my head went under?
    dark_sim.py pools_blind [N]  the same with water below never seen (the breath meter alone)
    dark_sim.py control [N]    the shafts with descend's own light off (what the quiz had): the guard should stall it
    dark_sim.py lakes [N]      N lake cases (in water, dark, a bank 3 up to the side): out before the breath ends? old guard vs new
    dark_sim.py all

Every light and water number in world.py is a GUESS (marked there): these counts say the code paths work together, not that the
game behaves so. Only a live run validates.
"""
import math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), "limbs")]; sys.path.insert(0, HERE)   # core first: limbs has its own world.py
import world
from world import World, run


def shaft_world(seed, depth=80, pool=None, guard="new"):
    """A flat surface at row 0, night, light on; small air pockets on the way down (seeded); a pool (top row, rows of water, roof
    rows) under the shaft if asked."""
    rng = random.Random(seed)
    air = []
    for _ in range(rng.randint(0, 3)):                                  # pockets that the shaft may cut: a short fall each
        r = -rng.randint(8, depth - 8); c = rng.randint(-3, 1); air.append((c, r - rng.randint(1, 3), r)) ; air.append((c + 1, r - 2, r))
    water = []
    if pool:
        top, deep, roof = pool                                         # water rows [top - deep, top), roof rows above it
        for c in range(-8, 9): water.append((c, top - deep, top))
        air = [a for a in air if a[2] < top - deep - 1 or a[1] > top + roof]
    t = dict(profile=[0] * 400, air=air, water=water, light=True, night=True, guard=guard, torch_r=rng.uniform(9.0, 13.0))
    return World(t), rng


CHUNK = 30                               # tiles a call, as I called descend in the quiz (26, 30, 30): each call presses use anew


def shafts(n=20, depth=80):
    stalls, used, got, refused, calls_all = 0, 0, 0.0, 0, 0
    for seed in range(n):
        W, rng = shaft_world(seed, depth); W.item = "pick"; y0 = W.my; calls = 0
        while y0 - W.my < depth and calls < 12 and W.life > 0:
            left = depth - (y0 - W.my); r = run(W, "descend", dict(tiles=min(CHUNK, math.ceil(left))), seconds=400.0); calls += 1
            if r["outcome"] != "done": stalls += 1; print(f"  seed {seed}: STALL at {y0 - W.my:.1f} tiles: {r['outcome']}: {(r['seen'] or '')[:160]}")
        got += y0 - W.my; used += W.torches_used; refused += len(W.refusals); calls_all += calls
        print(f"  seed {seed}: {y0 - W.my:.0f} tiles in {calls} call(s), {W.torches_used} torches (radius {W.torch_r:.1f}), {len(W.refusals)} guard refusals, life {W.life:.0f}")
    print(f"SHAFTS {n} x {depth} tiles at night: stalls {stalls}; {got:.0f} tiles dug; torches {used} = {10 * used / max(1, got):.2f} per 10 tiles; guard refusals {refused}; descend calls {calls_all}")
    return stalls


def pools(n=20, see_below=True):
    before = 0; rows = []
    for seed in range(n):
        rng = random.Random(1000 + seed); top = -rng.randint(20, 60); deep = rng.randint(4, 8); roof = rng.randint(1, 3)
        W, _ = shaft_world(1000 + seed, depth=80, pool=(top - roof, deep, roof)); W.item = "pick"
        for c in range(-8, 9):                                         # the roof: solid rows over the water (shaft_world keeps them)
            for r in range(top - roof, top): W.solid[c - world.X0, r - world.Y0] = True
        if not see_below: W.water_below = lambda: False                 # the picture shows nothing below: the breath meter alone
        y0 = W.my; r = run(W, "descend", dict(tiles=80), seconds=400.0)
        ok = r["outcome"] != "done" and ("dug into water" in (r["seen"] or "") or "under water" in (r["seen"] or "")) and W.head_under_t == 0.0
        stopped = r["outcome"] != "done" and "water" in (r["seen"] or "")
        before += ok; rows.append((ok, stopped, W.head_under_t, W.breath_min))
        print(f"  seed {seed}: pool top {top - roof} (roof {roof}, water {deep}); {y0 - W.my:.1f} tiles; head under {W.head_under_t:.1f} s; {r['outcome']}: {(r['seen'] or '')[:110]}")
    print(f"POOLS {n}" + ("" if see_below else " (water below NOT seen: breath meter only)") + f": the stop came before my head went under in {before} of {n}; "
          f"stopped at water at all {sum(x[1] for x in rows)}; head under at most {max(x[2] for x in rows):.1f} s; breath never ran out: {all(x[3] > 0 for x in rows)}")
    return before


def lake_world(seed, guard):
    rng = random.Random(2000 + seed); deep = rng.randint(4, 8); dist = rng.randint(3, 10); side = rng.choice(("east", "west"))
    bubbles = rng.randint(4, 10)
    s = 1 if side == "east" else -1; bank0 = dist + 1                    # the bank's first column is dist tiles from my centre
    prof = []
    for c in range(-12, 400 - 12):
        k = c * s
        prof.append(3 if k >= bank0 else (20 if k <= -14 else -deep))  # a bank 3 above the water's surface (row 0), a high wall behind
    water = [(c, -deep, 0) for c in range(-13, 14) if (c * s) < bank0 and (c * s) > -14]
    t = dict(profile=prof, water=water, light=True, night=True, underground=True, guard=guard, breath=bubbles / 10 * world.BREATH_S)
    W = World(t); W.item = "sword"
    return W, side, dist, deep, bubbles


def lakes(n=10):
    res = {}
    for guard in ("old", "new"):
        out = 0
        for seed in range(n):
            W, side, dist, deep, bub = lake_world(seed, guard)
            r1 = run(W, "place", dict(item="torch", at="beside"), seconds=6.0)           # what I did in the quiz: a torch first
            r2 = run(W, "go", dict(way=side, tiles=dist + 3), seconds=20.0)
            for _ in range(30): W.apply({})                                               # 3 s more, nothing held
            ok = W.life > 0 and not W.head_under() and W.my >= 2.5 and W.breath_min > 0
            out += ok
            print(f"  {guard} seed {seed}: water {deep} deep, bank {dist} {side}, {bub} bubbles; place: {r1['outcome']} ({(r1['seen'] or '')[:60]}); "
                  f"go: {r2['outcome']} ({(r2['seen'] or '')[:90]}); refusals {len(W.refusals)}; breath left {max(0, W.breath_min):.1f} s; "
                  f"{'OUT' if ok else 'NOT out'} (life {W.life:.0f})")
        res[guard] = out
        print(f"LAKES {n} with the {guard} guard: out before the breath ended in {out}")
    return res


if __name__ == "__main__":
    a = sys.argv[1:] or ["all"]; n = int(a[1]) if len(a) > 1 else None
    if a[0] in ("shafts", "all"): shafts(n or 20)
    if a[0] in ("control", "all"):                     # the same shafts with descend's own light switched off: the quiz's stalls?
        import holds; holds.Descend.LOW_LIT = -1.0; print("CONTROL (descend's own light off):"); shafts(n or 20); holds.Descend.LOW_LIT = .16
    if a[0] in ("pools", "all"): pools(n or 20)
    if a[0] in ("pools", "all", "pools_blind"): pools(n or 20, see_below=False) if a[0] != "pools" else None
    if a[0] in ("lakes", "all"): lakes(n or 10)
