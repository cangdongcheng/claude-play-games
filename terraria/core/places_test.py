"""core/places_test.py   The memory of places (core/places.py) offline: no game, no key.

    places_test.py          every check; simulator walks through the real loop.Loop and holds.Go on a line world (Sim below)

The Sim: a surface line; I run 12 tiles/s (+4 a tick while the key is held, a tick late) and coast (-4 a tick); water bodies (under
while inside one), drops (a fall of 20 tiles/s down to their depth). Its view() is the shape of core/view.py: sight's bodies of
water ("wet"), the minimap ("mm", None = no minimap), sight's lit floor reach, codes for dx 2..10. Sight can be told to report a
body only ONCE (a single witness), always (two reads running: the old stop), or never; spurious single reads can be placed."""
import os, sys, json, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
import loop, holds, spine, places, readers

DT = .1
FAILS = []


def check(good, what):
    print(("PASS " if good else "FAIL ") + what)
    if not good: FAILS.append(what)


class Sim:
    def __init__(self, water=(), drops=(), sight="always", spurious=(), lit=20, dark=False, x=0.0):
        self.t, self.px, self.dep, self.v, self.dir = 0.0, float(x), 0.0, 0.0, 0
        self.water, self.drops, self.sight, self.spurious, self.lit, self.dark = list(water), list(drops), sight, list(spurious), lit, dark
        self.told = set(); self.cmds = []; self.held_last = None; self.falling = None; self.fell = 0.0; self.frozen = False
        self.life = 100.0
    def now(self): return self.t
    def apply(self, c):
        self.cmds.append(json.dumps(c, sort_keys=True))
        legs = c.get("legs") or {}; mv = legs.get("move")
        lag, self.held_last = self.held_last, (mv, bool(legs.get("jump")))
        mv, jump = lag if lag else (None, False)                   # the key acts a tick late
        wet = self.wet()
        if self.falling is not None:
            self.dep = min(self.falling, self.dep + 20 * DT); self.fell = self.dep
            if self.dep >= self.falling: self.falling = None
        elif mv in ("east", "west"):
            d = 1 if mv == "east" else -1
            if self.dir not in (0, d): self.v = 0.0
            self.dir = d; self.v = min(4.0 if wet else 12.0, self.v + 4.0)
        else: self.v = max(0.0, self.v - 4.0)
        if self.falling is None and self.dep == 0:
            nx = self.px + self.dir * self.v * DT
            for dx_, depth in self.drops:
                if min(self.px, nx) < dx_ <= max(self.px, nx) or (self.px < dx_ <= nx):
                    nx = dx_; self.falling = depth; self.v = 0.0; break
            self.px = nx
        self.t += DT
    def wet(self): return self.dep == 0 and any(a <= self.px <= b for a, b in self.water)
    def vitals(self): return dict(life=self.life, slain=self.life <= 0)
    def need(self, names): return []
    def freeze(self, why=""): self.frozen = True
    def x(self): return self.px * holds.TILE
    def y(self): return self.dep
    def knock(self, t): return None
    def reading(self, name):
        if name == "water": return readers.Reading(name, {"under": self.wet(), "bubbles": 6}, True, "sim", 0.0, None)
        return readers.Reading(name, None, False, "sim", 0.0, None)
    def view(self):                                                 # one view a tick, the same for every reader (as LoopBody.view)
        if getattr(self, "_vt", None) == self.t: return self._v
        self._vt, self._v = self.t, self._view(); return self._v
    def _view(self):
        wet = []
        for i, (a, b) in enumerate(self.water):
            d = a - self.px if a > self.px else None
            if d is None or self.dark or not (2 < d <= 16): continue
            if self.sight == "never" or (self.sight == "once" and ("w", i) in self.told): continue
            self.told.add(("w", i)); wet.append((d, 1, b - a))
        for i, a in enumerate(self.spurious):
            d = a - self.px
            if 2 < d <= 16 and ("s", i) not in self.told: self.told.add(("s", i)); wet.append((d, 1, 5))
        E = []
        for dx in range(2, 11):
            if self.dark: E.append("dark"); continue
            E.append("deep" if any(int(round(x0 - self.px)) == dx and self.dep == 0 for x0, _ in self.drops) else 0)
        return dict(t=self.t, x=self.px * holds.TILE, y=self.dep, E=E, W=["dark"] * 9, wet=wet, mm=None, floor={"E": 0 if self.dark else self.lit, "W": 0}, things=[])


def make_root(ledger=(), pose=None, world="T"):
    root = tempfile.mkdtemp()
    for p in ledger: places.add(world, root=root, **p)
    if pose is not None: places.save_pose(world, pose, root)
    return root


def run(sim, root=None, way="east", tiles=150, attach=True, orders=None, ticks=400, world="T"):
    L = loop.Loop(sim, *holds.make(), mode="practice", clock=sim.now, board=spine.Board(os.path.join(tempfile.mkdtemp(), "b.json")), orders=orders)
    P = places.attach(world, root) if (attach and root) else None
    L.places = P
    L.set_task("go", way=way, tiles=tiles)
    for _ in range(ticks):
        L.tick()
        if L.task is None or L.frozen: break
    if P: P.close(L)
    end = [e for e in L.events if e["event"] in ("done", "no outcome") and e.get("unit") == "go"]
    return L, P, (end[0] if end else None)


def ev(L, name): return [e for e in L.events if e["event"] == name]


def W(**kw): return dict(dict(kind="lake", x0=60, x1=90, y=0, what="35 wide, deeper than me", how="told by me from notes", u=4, looks="water"), **kw)


def main():
    P0 = places.Pose(0, 0, 2, 2, "test")

    # 1. an expectation is raised in time, and ONE witness inside its range stops the walk
    s = Sim(water=[(60, 90)], sight="once"); root = make_root([W()], P0)
    L, P, end = run(s, root)
    ex = ev(L, "expect")
    at = None
    if ex:
        for e in L.events:
            if e is ex[0]: break
        at = ex[0]
    check(bool(ex) and "lake" in ex[0]["seen"], f"expect raised: {ex[0]['seen'][:110] if ex else L.events[-3:]}")
    xs = [e for e in L.events if e["event"] == "expect"]
    check(end and end["event"] == "done" and "WATER" in end["seen"] and "inside what I remember" in end["seen"] and s.px < 60 and not s.wet(),   # 22 Dec night: a walk TO an obstacle with gain is done (holds.Go.KEEP)
          f"one sight read inside the remembered range stops the walk before the water (at {s.px:.1f}, water at 60): {end and end['seen'][:160]}")
    # when was it raised? replay the same walk and note my x at the event
    s1 = Sim(water=[(60, 90)], sight="once"); root1 = make_root([W()], P0); L1 = loop.Loop(s1, *holds.make(), mode="practice", clock=s1.now, board=spine.Board(os.path.join(tempfile.mkdtemp(), "b.json")))
    L1.places = places.attach("T", root1); L1.set_task("go", way="east", tiles=150); x_at = None
    for _ in range(300):
        L1.tick()
        if x_at is None and ev(L1, "expect"): x_at = s1.px
        if L1.task is None: break
    check(x_at is not None and x_at <= 60 - 4 - 2 - places.EYE_REACH, f"raised at x {x_at} (before {60 - 4 - 2 - places.EYE_REACH}: the eyes' reach before the near edge's earliest place)")

    # 2. the same single witness with NO memory: not a stop (walks into the water, backs out the way it came)
    s = Sim(water=[(60, 90)], sight="once"); L, P, end = run(s, None, attach=False)
    check(end and "WATER about" not in end["seen"] and "walked into water" in end["seen"], f"no memory, one sight read: not a stop, as before ({end and end['seen'][:120]})")
    # a single spurious read OUTSIDE the remembered range is not a stop either
    s = Sim(water=[(60, 90)], sight="once", spurious=[30]); root = make_root([W()], P0); L, P, end = run(s, root)
    check(end and "WATER about" in end["seen"] and s.px > 30 and s.px < 60, f"a single read at 30, outside the remembered 54-66: walked on, stopped only at the remembered lake (at {s.px:.1f})")

    # 3. nothing there, the senses see the ground: walk on, the place widened and marked, never deleted
    s = Sim(water=[], lit=20); root = make_root([W()], P0); L, P, end = run(s, root, tiles=150)
    led = places.read("T", root); p = list(led.values())[0]
    check(end and end["event"] == "done" and s.px >= 150, f"no lake where remembered: the walk goes on to 150 ({end and end['seen'][:140]})")
    check(p["state"] == "not found where expected" and p["u"] > 4 and len(led) == 1 and ev(L, "expect missed"), f"the place kept, marked and widened: {p['state']}, ±{p['u']}")
    check("NOT FOUND where expected" in end["seen"], "the walk's outcome says what memory expected and what came of it")
    # 3b. could not see there (dark): unknown, nothing concluded
    s = Sim(water=[], dark=True); root = make_root([W()], P0); L, P, end = run(s, root, tiles=150)
    p = list(places.read("T", root).values())[0]
    check(p["state"] == "there" and p["u"] == 4 and ev(L, "expect unknown") and "UNKNOWN" in end["seen"], f"dark all the way: the place unchanged ({p['state']}, ±{p['u']}), said as unknown")

    # 4. a seen place corrects the ledger and my pose
    s = Sim(water=[(60, 90)], sight="once"); root = make_root([W(x0=70, x1=100, u=10)], P0); L, P, end = run(s, root)
    p = list(places.read("T", root).values())[0]
    pz = places.load_pose("T", root)
    check(end and "WATER" in end["seen"] and abs(p["x0"] - 60) < 5 and p["u"] < 10, f"told 70 ±10, seen at 60 by a pose ±{2 + .1 * 45:.1f}: the ledger moves to {p['x0']:.1f} ±{p['u']} "
          f"(weighed by both uncertainties; my pose moved {pz.x - s.px:+.1f} with it, truth unknown to me)")
    s = Sim(water=[(60, 90)], sight="once"); root = make_root([W(u=1)], places.Pose(10, 0, 20, 2, "a wrong anchor"))
    L, P, end = run(s, root)
    pose = places.load_pose("T", root)
    check(end and "WATER" in end["seen"] and abs(pose.x - s.px) < 1.5 and pose.ux < 3 and "re-anchored" in pose.anchor,
          f"my pose 10 tiles off (±20) re-anchored on a well-known lake (±1): pose {pose.x:.1f} ±{pose.ux:.1f}, truth {s.px:.1f}")

    # 5. a larger pose uncertainty raises the expectation earlier
    def raised(u):
        s = Sim(water=[(60, 90)], sight="once"); root = make_root([W()], places.Pose(0, 0, u, 2, "t"))
        L = loop.Loop(s, *holds.make(), mode="practice", clock=s.now, board=spine.Board(os.path.join(tempfile.mkdtemp(), "b.json"))); L.places = places.attach("T", root)
        L.set_task("go", way="east", tiles=150)
        for _ in range(300):
            L.tick()
            if ev(L, "expect"): return s.px
            if L.task is None: return None
    a, b = raised(2), raised(15)
    check(a is not None and b is not None and b < a, f"expectation raised at {a} with pose ±2, at {b} with ±15: earlier when I know my place worse")

    # 6. a fall writes a place; the next walk stops before it (one view read inside the range); without memory it falls again
    s = Sim(drops=[(40, 20)]); root = make_root([], P0); L, P, end = run(s, root, tiles=80)
    led = places.read("T", root); d = [p for p in led.values() if p.get("looks") == "drop"]
    check(s.dep >= 20 and d and abs((d[0]["x0"] + d[0]["x1"]) / 2 - 40) <= 2 and "fall 20" in d[0]["what"], f"fell 20 at 40: written {d and (d[0]['x0'], d[0]['x1'], d[0]['what'], d[0]['how'])}")
    places.save_pose("T", places.Pose(0, 0, 2, 2, "respawn"), root)
    s = Sim(drops=[(40, 20)]); L, P, end = run(s, root, tiles=80)
    check(s.dep == 0 and s.px < 40 and end and "DROP" in end["seen"], f"the next walk stops before it (at {s.px:.1f}): {end and end['seen'][:140]}")
    s = Sim(drops=[(40, 20)]); L, P, end = run(s, None, tiles=80, attach=False)
    check(s.dep >= 20, "the same walk without memory falls again (the view's 'deep' is not read by go without an expectation)")

    # 7. walking into water writes it; the next walk stops before it on one read
    s = Sim(water=[(50, 80)], sight="once"); root = make_root([], P0); L, P, end = run(s, root)
    w = [p for p in places.read("T", root).values() if p.get("looks") == "water"]
    check(end and "walked into water" in end["seen"] and w and abs(w[0]["x0"] - 50) <= 3 and "breath" in w[0]["how"], f"wet at 50: written {w and (w[0]['x0'], w[0]['how'], w[0]['u'])}")
    places.save_pose("T", places.Pose(0, 0, 2, 2, "respawn"), root)
    s = Sim(water=[(50, 80)], sight="once"); L, P, end = run(s, root)
    check(end and "WATER" in end["seen"] and s.px < 50 and not s.wet(), f"the next walk stops before it (at {s.px:.1f})")

    # 8. no ledger / no pose = exactly as before
    def keys(attach, ledger=()):
        s = Sim(water=[(60, 90)], sight="always"); root = make_root(ledger, P0); L, P, end = run(s, root, attach=attach); return s.cmds, end and end["seen"].split("; remembered")[0]
    a, b = keys(False), keys(True)
    check(a == b and a[1] and "WATER" in a[1], f"an empty ledger: the same {len(a[0])} commands and outcome as no memory at all")
    check(places.attach("T", make_root([W()])) is None and places.attach(None, tempfile.mkdtemp()) is None, "no pose or no world: nothing attached")

    # 9. known.ahead for orders["until"]: on only when the mind names it; unknown without memory
    s = Sim(); root = make_root([dict(kind="shaft", x0=30, x1=32, y=0, u=2, looks="drop", what="fall 79")], P0)
    L, P, end = run(s, root, tiles=80, orders={"until": ["known.ahead"]})
    check(L.frozen and L.alarm == "until known.ahead" and s.px < 30, f"until known.ahead: frozen at {s.px:.1f} before the shaft at 30")
    s = Sim(); L, P, end = run(s, None, tiles=40, attach=False, orders={"until": ["known.ahead"]})
    check(ev(L, "until unknown") and not (L.alarm or "").startswith("until"), "no memory: known.ahead is unknown, never true")
    s = Sim(); root = make_root([dict(kind="shaft", x0=30, x1=32, y=0, u=2, looks="drop")], P0); L, P, end = run(s, root, tiles=80)
    check(not (L.alarm or "").startswith("until") and ev(L, "expect"), "without the until order memory stops nothing by itself (only an expectation is raised)")

    # 10. a death: a place, and the pose anchored at spawn
    s = Sim(x=0); root = make_root([], places.Pose(25, 0, 2, 2, "t"))
    L = loop.Loop(s, *holds.make(), mode="practice", clock=s.now, board=spine.Board(os.path.join(tempfile.mkdtemp(), "b.json"))); L.places = places.attach("T", root)
    L.tick(); s.life = 0; L.tick(); L.places.close(L)
    pose = places.load_pose("T", root); dd = [p for p in places.read("T", root).values() if p["kind"] == "death"]
    check(pose.x == 0 and pose.ux == places.SPAWN_U and dd and abs(dd[0]["x0"] - 25) < 1, f"dead at 25: a death place there, pose {pose.line()}")

    # 11. CLI and queries
    root = tempfile.mkdtemp(); out = []
    places.main(["--root", root, "add", "W1", "lake", "-275", "-240", "0", "35 wide", "--how", "told", "--u", "30", "--looks", "water"], say=out.append)
    places.main(["--root", root, "anchor", "W1", "spawn"], say=out.append)
    places.main(["--root", root, "list", "W1"], say=out.append); places.main(["--root", root, "near", "W1", "-200", "--n", "100"], say=out.append)
    check(any("lake" in o and "-275" in o for o in out) and any(o.startswith("west: lake") for o in out), "cli add / anchor / list / near: " + " | ".join(o[:60] for o in out[-3:]))
    P = places.read("W1", root); q = places.Pose(-200, 0, 5, 2)
    e = places.expect(q, P); lw = places.lean(q, P, "west")[1]
    check(e and e[0]["dx"][0] < -40 + 1 and "west (the goal way): lake" in lw and "east: nothing remembered within" in lw and "unknown, not clear" in lw,
          f"expect gives a region for the eyes ({e and e[0]['dx']}), lean says each way and how sure: {lw[:140]}")

    # 12. the seed for Claude Test 1 reads and summarises
    S = places.read("Claude Test 1"); sp = places.load_pose("Claude Test 1")
    kinds = " ".join(p["kind"] for p in S.values())
    check(len(S) >= 7 and all(k in kinds for k in ("lake", "shaft", "chasm", "pit", "work bench", "shelter")) and sp is not None,
          f"seed: {len(S)} places; {places.summary(sp, S, 'Claude Test 1')[:200]}")
    # the ledger grows by play (22 Dec night: the pit was felt, a shaft seen by the view, a death place written), so a place's
    # `how` is no longer always the telling of the seed: what must hold is that every place says how it is known
    check(all((p.get("how") or "").strip() for p in S.values()), "every remembered place says how it is known (told, seen, felt)")

    print(f"places_test: {'ALL OK' if not FAILS else str(len(FAILS)) + ' FAILED'}")
    return not FAILS


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
