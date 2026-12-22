"""core/shaft_test.py   Stand-in tests for getting into and out of my own shaft (22 Dec night validation, docs/flight_2026-12-22_night.md):

    shaft_test.py        1  THE STAIR OUT: one `tunnel aim=up_west` call from the bottom of a 12-deep, 2-wide shaft climbs riser after
                            riser and ends "out" standing on open ground; with trunks standing on the blocks over the way (blocks that
                            give nothing when dug) it notices that by its own outcome (nothing changed where it dug) and turns its aim
                         2  A DIGGER IS NOT STOPPED BY "FLOOR ENDS AHEAD": a remembered drop and a view that shows '-9' beside me do not
                            stop a tunnel (they still stop a walk); and scene.read on the live picture of 19:25:18 reads no pit beside me
                         3  DESCEND ON A LEDGE: the hole below keeps changing while I do not sink (one foot on a ledge, live 19:23-19:24
                            in sand): the task sees the two disagree, steps over the hole and sinks
Bodies: world.World (world_calib.json) with two stand-in smart cursors, each an ASSUMPTION, not read from the game:
    StairWorld   pointing up_east / up_west / up, the box goes to the first solid tile in the space my body sweeps climbing k = 1..3
                 steps that way (live 19:29-19:30 the stair rose about 1 tile per tile across, film claude_66); a tile with a trunk on it
                 (world.tree: its column, the top tile) never breaks (knowledge/blocks.md)
    LedgeWorld   pointing down, the box goes only to two columns fixed at the first dig (my west foot's and the one west of it:
                 sand refilling them), so my east foot stays on its ledge (claude_66 at 694.5 s: me about 4 down, one foot on a ledge, the hole 16 deep beside me)"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
import numpy as np
import holds, world
from loop import Loop
from spine import Board

OK = [True]


def check(good, what):
    OK[0] = OK[0] and bool(good); print(("ok   " if good else "BAD  ") + what)


class StairWorld(world.World):
    DIRS = {"up_west": (-1, 1), "up_east": (1, 1), "up": (0, 1)}

    def undiggable(self, c, r): return c in self.tree and self.s(c, r) and not self.s(c, r + 1)

    def target(self, way):
        """My body's box (2 wide, 3 high) lifted k and moved over k (k = 1..SHIFTS) along the pointer's way: the first solid tile in
        the space that climb sweeps, nearest my middle first (a tunnel my size toward the pointer). A tile with a trunk on it is passed over (it never breaks)."""
        if way not in self.DIRS: return world.World.target(self, way)
        dx, dy = self.DIRS[way]; a, b = self.feet(self.mx); ft = int(round(self.my)); cx, cy = self.mx, self.my + 1.5
        for k in range(1, self.SHIFTS + 1):
            cells = [(c + dx * j, r + dy * k) for j in (k - 1, k) for c in (a, b) for r in range(ft, ft + 3)]   # lifted, then moved over
            for c, r in sorted(cells, key=lambda t: math.hypot(t[0] + .5 - cx, t[1] + .5 - cy)):
                if self.s(c, r) and not self.undiggable(c, r): return (c, r)
        return None
    SHIFTS = 3                       # assumption: the pick's reach, about 4 tiles

    def out(self):
        """Standing on the surface: no solid over my head in my columns, and my feet at or above the surface there."""
        a, b = self.feet(self.mx)
        return (not self.air and self.my >= min(self.surface[a], self.surface[b]) - .01
                and all(not self.s(c, r) for c in (a, b) for r in range(int(self.my), world.Y1)))


class LedgeWorld(world.World):
    def target(self, way):
        if way != "down": return world.World.target(self, way)
        if getattr(self, "hole", None) is None: a, b = self.feet(self.mx); self.hole = (a - 1, a)    # fixed in the world from the first dig
        ft = int(round(self.my))
        for r in range(ft - 1, ft - 40, -1):                     # sand refilling: the hole's columns go on giving
            for c in self.hole:
                if self.s(c, r): return (c, r)
        return None

    def patch(self, way, half=40):
        """down: what I see below me changes with every block broken there (live, the sand pouring in kept changing it)."""
        if way != "down": return world.World.patch(self, way, half)
        return np.array([[255.0 * (len(self.broken) % 2)]])


class Places:
    """places.Tracker as Go reads it: a drop remembered to the west (live 19:25: "drop expected 0-17 tiles west (felt)")."""
    def __init__(self, way): self.active = {"drop": dict(looks="drop", way=way)}; self.saws = []
    def expected(self, L, kind, way, d): return dict(say=f"{kind} expected 0-17 tiles {way} (felt)") if kind == "drop" and way == "west" else None
    def saw(self, L, *a, **k): self.saws.append(a)
    def report(self, way): return ""
    def tick(self, L, now): pass
    def on_event(self, L, e): pass
    def reading(self, L, now): return None
    def mark_safe(self, L, why): pass


def run(W, task, params, seconds=60.0, places=None, view=None):
    """world.run with a place memory and a view put in (the same stepping)."""
    st, ts = holds.make(); L = Loop(W, st, ts, mode="practice", board=Board(None), clock=lambda: W.t, orders={})
    if places: L.places = places
    if view is not None: W.view = lambda: dict(view, t=W.t, x=W.x(), y=W.y())
    L.set_task(task, **params); t0 = W.t; out = None
    while W.t - t0 < seconds and W.life > 0 and not L.frozen:
        n = getattr(W, "applied", 0); L.tick()
        if getattr(W, "applied", 0) == n and not L.frozen: W.apply(W.last_cmd or {})
        ev = [e for e in L.events if e["event"] in ("done", "no outcome", "refused") and e.get("unit") == task]
        if ev: out = ev[-1]; break
    if out is None: return dict(outcome="cut", seconds=round(W.t - t0, 2), seen=None, loop=L)
    return dict(outcome=out["event"], seconds=out.get("seconds", round(W.t - t0, 2)), seen=out.get("seen"), loop=L)


def shaft(trees=()):
    return StairWorld(dict(profile=[0] * 60, air=[(-1, -12, 0), (0, -12, 0)], trees=list(trees)), item="pick")


TILES = 20                           # at most this far west (live: 14); the stair is 12 deep, so it must come out before


def stair(trees=(), calls=8, say=True):
    """Tunnel calls from the bottom of the shaft until one says done or `calls` are spent: (calls, seconds, out, last outcome)."""
    W = shaft(trees); n = t = 0; r = None
    while n < calls:
        r = run(W, "tunnel", dict(way="west", tiles=TILES, aim="up_west")); n += 1; t += r["seconds"]
        if say: print(f"     call {n}: {r['outcome']} {r['seconds']:.1f} s at x {W.mx:.1f} y {W.my:.1f}: {(r['seen'] or '')[:150]}")
        if r["outcome"] == "done": break
    return n, round(t, 1), W.out(), r


def test_stair():
    print("1. the stair out of a 12-deep shaft (stand-in smart cursor: a tunnel my size toward the pointer)")
    n, t, out, r = stair()
    check(n == 1 and out and r["outcome"] == "done" and "OUT" in r["seen"], f"one call climbs out and says so: {n} call(s), {t} s simulated, out {out}")
    print("   ... trunks on the surface blocks over the way (they give nothing when dug)")
    n, t, out, r = stair(trees=(-12, -13, -14, -15))
    good = (n == 1 and ((r["outcome"] == "done" and out) or (r["outcome"] == "no outcome" and "nothing changed" in (r["seen"] or ""))))
    check(good and "turned" in (r["seen"] or ""), f"under the trunks: one call, turned its aim by its own outcome and ended true: {n} call(s), {t} s, out {out}")


def test_drop():
    print("2. a remembered drop and a '-9' beside me stop a walk, not a dig")
    v = dict(W=[1, 1, -9, 0, 0, "dark", "dark", "dark", "dark"], E=[1, 0, 0, 0, 0, 0, 0, 0, "dark"], wet=[], mm=None, things=[])
    W = world.World(dict(profile=[0] * 60), item="sword"); r = run(W, "go", dict(way="west", tiles=8), places=Places("west"), view=v)
    check(r["outcome"] == "no outcome" and "DROP" in (r["seen"] or ""), f"a walk stops before it: {(r['seen'] or '')[:90]}")
    W = shaft(); r = run(W, "tunnel", dict(way="west", tiles=8, aim="up_west"), places=Places("west"), view=v)
    check("DROP" not in (r["seen"] or "") and r["seconds"] > 5, f"the tunnel digs on ({r['outcome']}, {r['seconds']} s): {(r['seen'] or '')[:110]}")
    p = os.path.join(HERE, "runs", "20261222_192518_loop.png")
    if os.path.exists(p):
        import scene
        from PIL import Image
        g = scene.read(np.asarray(Image.open(p).convert("RGB")))["ground"]
        check(all(g.get(d) != -9 for d in range(-5, 6)), f"scene.read at 19:25:18 (my sand shaft): no pit within 5 tiles ({[g.get(d) for d in range(-5, 6)]})")
    else: print("skip the picture of 19:25:18 (not here)")


def test_ledge():
    print("3. descend with one foot on a ledge (the hole changes, I do not sink)")
    W = LedgeWorld(dict(profile=[0] * 60), item="pick"); W.mx = 0.0
    r = run(W, "descend", dict(tiles=8))
    check(r["outcome"] == "done", f"descend gets off the ledge and sinks 8: {r['outcome']} in {r['seconds']} s: {(r['seen'] or '')[:160]}")


if __name__ == "__main__":
    test_stair(); test_drop(); test_ledge()
    print("shaft_test:", "ALL OK" if OK[0] else "FAILED"); sys.exit(0 if OK[0] else 1)
