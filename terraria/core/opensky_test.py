"""core/opensky_test.py   The tests of core/opensky.py and of its rule in a walk (23 Dec 2026). No game, no key, under a minute.
    A  the marks on the truth file (tune) have not got worse     B  Walk: armed by open sky, two readings running, unknown changes nothing
    C  rehearsal: a hill with a cave mouth at foot level: the walk stands before it (ROOF AHEAD); not seen ahead, it ends inside (LEFT THE SURFACE);
       a flat walk, a 45-degree hill of 1-tile steps and a 3-tile overhang end neither way
    D  a roofed way ahead on the film frames of 23 Dec (truth "ahead"), and on no open picture of the truth file     E  Walk.ahead: two readings of one place, or one clear one
    F  my place by the minimap (player.Map) on a map of few details     G  a walk whose land is not read ends by the legs' count"""
import ctypes, os, sys
if os.name == "nt": ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import opensky as O
OK = [True]
def check(good, what): OK[0] = OK[0] and bool(good); print(("ok   " if good else "BAD  ") + what)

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
    import rehearse as R
    seer = O._world_ahead
    for sees, words, far in ((seer, "ROOF AHEAD", 25), (lambda *a: None, "LEFT THE SURFACE", 45)):      # the second: the mouth was not seen (night, a shallow one)
        O._world_ahead = sees; r, s = walk(R, lambda W: hill(W, 25, 30, mouth=45)); m = [x for x in s if words in x]
        check(m and r["x"] < far, f"C a cave mouth at the hill's foot (x 25), {'seen' if sees is seer else 'not seen'} ahead: ended at x {r['x']}: {(m or s or ['-'])[0][:230]}")
    O._world_ahead = seer
    for nm, su in (("flat ground", lambda W: None), ("a 45-degree hill of 1-tile steps, 30 high", lambda W: hill(W, 25, 30)),
                   ("an overhang of 3 tiles", lambda W: hill_roof(W, 30, 30, 3))):
        r, s = walk(R, su); check(not any("LEFT" in x or "ROOF" in x for x in s) and r["end"] == "reached", f"C {nm}: {r['end']} at {r['x']} in {r['t']} s {(s or ['-'])[-1][:110]}")
    import json; T = json.load(open(os.path.join(HERE, "..", "knowledge", "opensky_truth.json"), encoding="utf-8")); bad = []
    for k, side in T["ahead"].items():
        h = O.read(O._pic(k))["ahead"]
        if [w for w in h if h[w]] != ([] if side == "none" else [side]): bad.append((k, side, h))
    check(not bad, f"D {len(T['ahead'])} film frames, a mouth on its side or none: wrong {bad}")
    n = [k for sp in ("tune", "held") for k, l in T[sp].items() if l.startswith("open") and any(O.read(O._pic(k))["ahead"].values())]
    check(not n, f"D the open pictures of the truth file: a roof ahead said on {n}")
    V = lambda i, x, d, n=3: dict(t=i, x=x * P, sky=dict(state="open", over=0, back={}, why="", ahead={"east": d and dict(d=d, n=n), "west": None}))
    w = O.Walk(); a = [bool(w.ahead(V(i, x, d), "east", x)) for i, (x, d) in enumerate(((0, 15), (3, 20), (6, None), (9, 14)))]
    check(a == [False, False, False, True], f"E small readings: told when two name one place, a blink between them allowed ({a})")
    w = O.Walk(); w.ahead(V(0, 0, 15), "east", 0); w.ahead(V(1, 3, None), "east", 3); w.ahead(V(2, 6, None), "east", 6)
    check(w.ahead(V(3, 9, 6), "east", 9) is None and O.Walk().ahead(V(0, 0, 12, O.STRONG), "east", 0)["d"] == 12, "E two empty readings forget it; one clear reading is enough")
    w = O.Walk(); w.ahead(V(0, 0, 15), "east", 0); k = w.weak; w.ahead(V(1, 3, 12), "east", 3); k2 = w.weak; w = O.Walk(); w.ahead(V(0, 0, 15), "east", 0); w.ahead(V(1, 3, None), "east", 3)
    check(k and not k2 and not w.weak, "E one weak reading asks for a slow step; the next reading decides, for or against")
    slide(); legs()
    print("opensky_test: " + ("ALL OK" if OK[0] else "SOMETHING IS WRONG")); sys.exit(0 if OK[0] else 1)


def slide():
    """The minimap of 23 Dec 17:29: a low hill, a flat line, a few trees, black under and over; my icon stands in the middle. The main view reads nothing."""
    import numpy as np, player
    big = np.zeros((221, 700, 3), np.uint8); top = np.full(700, 120); top[300:340] -= np.minimum(np.arange(40), np.arange(40)[::-1]); top[430:445] += 6
    for c, h in ((60, 9), (97, 4), (150, 12), (205, 6), (262, 9), (390, 5), (470, 10), (540, 7), (610, 12)): top[c:c + 2] -= h      # trees
    for c in range(700): big[70:top[c], c] = (110, 150, 255); big[top[c]:top[c] + 2, c] = (30, 160, 60)
    f = player.Feel(); m = player.Map(); got = []
    for i in range(61):
        a = big[:, 300 - 2 * i + 60:524 - 2 * i + 60].copy(); a[96:124, 98:126] = (200, 120, 60)
        class S: crop = staticmethod(lambda h, box, a=a: a)
        m.look(S, f); got.append((round(-2 * i / player.place.SCALE), f.x / player.TILE))
    off = max(abs(g - w) for w, g in got); check(off <= 4, f"F minimap: {got[-1][0]} tiles of slide read as {got[-1][1]:.0f}, never more than {off:.1f} tiles behind (2 a look)")


def legs():
    """The land not read (a body whose place stands still while the key is down): go tiles=20 ends by the legs' count, 20 + 3 at most."""
    from sheet_test import Walker, make_loop, run, ev
    import holds
    for reads, end in ((lambda B: False, "LEGS' COUNT"), (lambda B: True, "tiles east")):
        class D(Walker):
            went = 0.0
            def land_read(self): return reads(self)
            def x(self): return Walker.x(self) if reads(self) else 0.0
        B = D(); L = make_loop(B); L.set_task("go", way="east", tiles=20, jump="never"); down = [0]
        run(L, B, 60, lambda i, B, L: down.__setitem__(0, down[0] + (0x44 in B.held)))
        s = [e["seen"] for e in L.events if e["event"] in ("done", "no outcome") and e.get("unit") == "go"]; far = down[0] * .1 * 11.36 + holds.Go.COAST
        check(s and end in s[0] and (reads(B) or far <= 20 + holds.Go.COAST + .1), f"G go 20, land {'read' if reads(B) else 'NOT read'}: key down {down[0]} ticks = at most {far:.1f} tiles: {(s or ['no end'])[0][:150]}")


def hill_roof(W, x, w, d):
    import world
    f = W.prof[x]; W.solid[x - world.X0:x + w - world.X0, f + 6 - world.Y0:f + 6 + d - world.Y0] = True; W._top = None


if __name__ == "__main__": main()
