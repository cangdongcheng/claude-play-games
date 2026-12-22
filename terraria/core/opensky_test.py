"""core/opensky_test.py   The tests of core/opensky.py and of its rule in a walk (23 Dec 2026). No game, no key, under a minute.
    A  the marks on the truth file (tune) have not got worse     B  Walk: armed by open sky, two readings running, unknown changes nothing
    C  rehearsal: a hill with a cave mouth at foot level, holds.Go as patched HERE in memory (patch()): the walk ends by name, a flat walk,
       a 45-degree hill of 1-tile steps and a 3-tile overhang do not."""
import ctypes, os, re, sys
if os.name == "nt": ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import opensky as O
OK = [True]
def check(good, what): OK[0] = OK[0] and bool(good); print(("ok   " if good else "BAD  ") + what)

GO_OLD = "        self._fg = fg\n"
GO_NEW = '''        self._fg = fg
        if to and v and "sky" in v and until is None:      # a surface walk under a roof has left its route (core/opensky.py)
            import opensky
            if getattr(self, "roof", None) is None: self.roof = opensky.Walk()
            self.left = self.roof.read(v, self.way, x / TILE)
            if self.left: self.budget = 0.0; return {}
'''
SEEN_OLD = '''        ob = getattr(self, "obst", None)
        if ob is not None and getattr(self, "wet_t", None) is None and (until'''
SEEN_NEW = '''        lf = getattr(self, "left", None)
        if lf:
            got = (L.body.x() - before["x"]) * (1 if self.way == "east" else -1) / TILE
            return got - lf["back"] >= self.GAIN_MIN, (f"{got:+.1f} tiles {self.way} of {float(tiles):g} asked; ended: LEFT THE SURFACE: under a roof ({lf['say']}), "
                    f"open sky {lf['back']} tiles back {OPP[self.way]}. Not my route: back to the open sky, then over it")
''' + SEEN_OLD
BEF_OLD = "        self.obst = None             # (kind,"
BEF_NEW = "        self.roof = self.left = None # core/opensky.py: has this walk left the surface?\n" + BEF_OLD
SIM_OLD = "        import groundline                           # the far ground line"
SIM_NEW = '''        import opensky                              # am I under the open sky (23 Dec), from the world's tiles
        v["sky"] = opensky.from_world(self.s, self.sky, a, b, ft, x0=world.X0, x1=world.X1)
''' + SIM_OLD


def patch(on=True):
    """holds and rehearse with the report's lines, in memory only (the files are not touched; a no-op once the lines are in them)."""
    import importlib.util
    for name, pairs in (("holds", ((GO_OLD, GO_NEW), (SEEN_OLD, SEEN_NEW), (BEF_OLD, BEF_NEW)) if on else ()), ("rehearse", ((SIM_OLD, SIM_NEW),))):
        p = os.path.join(HERE, name + ".py"); t = open(p, encoding="utf-8").read()
        if "opensky" not in t:
            for a, b in pairs:
                assert t.count(a) == 1, (name, t.count(a), a[:60]); t = t.replace(a, b)
        m = importlib.util.module_from_spec(importlib.util.spec_from_file_location(name, p)); sys.modules[name] = m; exec(compile(t, p, "exec"), m.__dict__)
    return sys.modules["rehearse"]


def hill(W, x, h, mouth=0, deep=40):
    """A hill from x, one tile up a column to h, flat 60, one down a column; mouth: a tunnel 4 high at foot level, `mouth` tiles long."""
    import world
    X0, Y0 = world.X0, world.Y0; base = W.prof[x]
    for c in range(x, x + 2 * h + 60):
        k = min(c - x + 1, h, x + 2 * h + 60 - c); W.solid[c - X0, base - Y0:base + k - Y0] = True; W.prof[c] = W.surface[c] = base + k
    if mouth: W.solid[x - X0:x + mouth - X0, base - Y0:base + 4 - Y0] = False
    W.tree.clear(); W._top = None


def walk(R, setup, tiles=80):
    W = R.surface_world(3, "day", flat=True); W.tree.clear(); W._top = None; W.spawn = dict(day_slimes=False, night_zombies=False); setup(W); seen = []
    r = R.walk_run(3, W, tiles=tiles, cap_s=60.0, cap_wall=12.0)
    for e in r["events"]:
        if e.get("unit") == "go" and e.get("seen"): seen.append(f"{e['event']}: {e['seen']}")
    return r, seen


def main():
    t = O.score("tune", say=lambda *a: None)
    bad = sum(v.get("WRONG", 0) for v in t.values()); check(bad <= 1, f"A tune: {bad} wrong (1 known: a lit roof of 4-5 tiles under my own map icon)")
    P = O.G.POINTS; V = lambda i, x, st, back=None: dict(t=i, x=x * P, sky=dict(state=st, over=9, back={"west": back, "east": None}, why="w"))
    w = O.Walk(); a = [w.read(V(i, 3 * i, s, b), "east", 3 * i) for i, (s, b) in enumerate((("under", 3), ("under", 3), ("open", None), ("under", 5), ("unknown", None), ("under", 8)))]
    check(a[:5] == [None] * 5 and a[5] and a[5]["back"] == 9, f"B started under a roof: never; open, under, unknown, under: said once two agree ({a[5]})")
    w = O.Walk(); w.read(V(0, 0, "open"), "east", 0); w.read(V(1, 3, "under"), "east", 3); check(w.read(V(1, 3, "under"), "east", 4) is None, "B the same picture twice is one reading")
    for on in (False, True):
        R = patch(on); W1 = "with the rule" if on else "without it"
        r, s = walk(R, lambda W: hill(W, 25, 30, mouth=45)); m = [x for x in s if "LEFT THE SURFACE" in x]
        print(f"     cave mouth, {W1}: x {r['x']}, {r['end']} | {(m or s or ['-'])[0][:260]}")
        if on: check(m and r["x"] < 45, "C a cave mouth at the hill's foot: the walk ends by name, before the pocket's end")
        for nm, su in (("flat ground", lambda W: None), ("a 45-degree hill of 1-tile steps, 30 high", lambda W: hill(W, 25, 30)),
                       ("an overhang of 3 tiles", lambda W: hill_roof(W, 30, 30, 3))):
            r, s = walk(R, su); check(not any("LEFT" in x for x in s) and r["end"] == "reached", f"C {nm}, {W1}: {r['end']} at {r['x']} in {r['t']} s {(s or ['-'])[-1][:110]}")
    print("opensky_test: " + ("ALL OK" if OK[0] else "SOMETHING IS WRONG")); sys.exit(0 if OK[0] else 1)


def hill_roof(W, x, w, d):
    import world
    f = W.prof[x]; W.solid[x - world.X0:x + w - world.X0, f + 6 - world.Y0:f + 6 + d - world.Y0] = True; W._top = None


if __name__ == "__main__": main()
