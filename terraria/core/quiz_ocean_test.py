"""core/quiz_ocean_test.py   The failed quiz of 22 Dec 21:23-21:41 ("find the ocean in 20 minutes", Claude 4, Claude Test 1, night),
six things the system did, each rebuilt offline (stand-in bodies as loop_test.py, sheet_test.py, travel_test.py; the dark guard with
win32's calls replaced by a recorder; the quiz's own pictures in runs/). No game, no key. Each check failed on the code of 22 Dec 22:00.

    quiz_ocean_test.py          all six
    quiz_ocean_test.py N        one of them (1-6)

1 the dark guard refused H (heal) at life 11 (21:37:25)       -> keys are judged by what their game action needs (knowledge/actions.json)
2 preflight refused the whole step "torch, then heal" (21:37:25); judged 'walks past the light' from my death's picture (21:33:09)
                                                              -> in order, from the predicted state; the lines before a refusal are sent
3 the holding state walked me back west into the zombies (21:30:52)   -> the hold asks where the harm is; none away: stand, guard up
4 dead, the loop would not start and parking stopped the respawn timer (21:32-21:35)   -> the loop's respawn wait, in front, no key
5 the first-orders file carried another character's names (21:29)    -> the name above the bar, read off the screen
6 a goal checkpoint 'asks a look' refused my next step twice (21:30:21, 21:36:09)   -> step.py --judge, from the step's own look;
                                                              since 23 Dec it asks and refuses nothing (clock_test.py)
"""
import contextlib, io, json, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE)
sys.path[:0] = [p for p in (HERE, os.path.join(UP, "limbs"), UP) if p not in sys.path]
import numpy as np
from PIL import Image
import loop, holds, readers, places, goalrec, preflight, step
from sheet_test import Walker, make_loop, run, ev

OK = [True]
RUNS = os.path.join(HERE, "runs")


def check(good, what):
    OK[0] = OK[0] and bool(good); print(("ok   " if good else "BAD  ") + what)


def pic(name):
    p = os.path.join(RUNS, name + ".png")
    return np.asarray(Image.open(p).convert("RGB")) if os.path.exists(p) else None


# ---------------------------------------------------------------- 1. the dark guard and the heal key
def t1():
    import gamepad, bodies, win32api, win32con
    b = bodies.bindings()
    if not isinstance(b.get("QuickHeal"), int): print("skip 1: QuickHeal has no key in the selected profile"); return
    sent = []; keep = dict(gamepad._orig); look = gamepad.look_now; torch = gamepad.lit_slot_is_torch
    gamepad._orig["kb"] = lambda *a: sent.append(("kb",) + a); gamepad._orig["me"] = lambda *a: sent.append(("me",) + a)
    gamepad.look_now = lambda: {"blind": True, "dark": .96, "lit": 0.0, "water": False}; gamepad.lit_slot_is_torch = lambda: False
    gl, go = gamepad.GUARD_LOG, gamepad.OVERRIDES; tmp = tempfile.mkdtemp(); gamepad.GUARD_LOG = os.path.join(tmp, "g.log"); gamepad.OVERRIDES = os.path.join(tmp, "o.log")
    def fresh(): gamepad._refused.clear(); gamepad._tried.update(t=-1e9, what=""); gamepad._override["until"] = 0; gamepad._torch["t"] = -1e9; gamepad._downs.clear(); sent.clear()
    def passes(vk):
        fresh()
        try: gamepad._kb(vk, 0, 0, 0); gamepad._kb(vk, 0, win32con.KEYEVENTF_KEYUP, 0); return True
        except gamepad.Dark: return False
    try:
        H, E = b["QuickHeal"], b.get("Right", 0x44)
        check(passes(H), f"1 dark 96 %, light on me 0 %: the heal key (QuickHeal, 0x{H:02X}) passes: drinking needs no sight (21:37:25 it was refused)")
        check(not passes(E), "1 the walk key (Right) is still refused in the dark: walking into the unseen needs sight")
        fresh()
        try: gamepad._me(win32con.MOUSEEVENTF_LEFTDOWN); click = True
        except gamepad.Dark: click = False
        check(not click, "1 a use click without a torch is still refused (it aims at the pointer)")
        d = gamepad.action_sight(); free = gamepad.sightless(b, d)
        need = [a for a in b if not a.startswith("_") and isinstance(b[a], int) and (a not in d or d[a][0])]
        check(d and all(d[a][1] for a in d) and not any(set(free.get(b[a], [])) & {a} for a in need),
              f"1 every declared action carries its reason; no key of an action that needs sight (or is not declared) is free ({len(free)} free keys: "
              + ", ".join(f"{'/'.join(v)}" for v in free.values()) + ")")
        S = preflight.state(dict(dark=.96, lit=0.0, night=1, told_names=1, told_blind=1, missed="", lock=0, alarm=""))
        F = preflight.check("heal", {}, S)
        check(not [x for x in F if x["lock"] == "dark guard"], f"1 preflight predicts the same: heal in the dark is not refused by the dark guard ({F[0]['verdict']})")
    finally:
        gamepad._orig.update(keep); gamepad.look_now = look; gamepad.lit_slot_is_torch = torch; gamepad.GUARD_LOG, gamepad.OVERRIDES = gl, go; fresh()


# ---------------------------------------------------------------- 2. preflight in order; a death is a move
def t2():
    dark = dict(now=time.time(), dark=.96, lit=0.0, night=1, missed="", lock=0, alarm="", told_names=1, told_blind=1)
    real_state, real = preflight.state, (goalrec.load, goalrec.remark, goalrec.line)
    def fixed(facts=None):
        S = real_state(dict(dark, **{k: v for k, v in (facts or {}).items() if k.startswith("told_")})); S["floor"] = {"E": 6.0, "W": 6.0}; return S
    preflight.state = fixed; goalrec.load = lambda *a, **k: None; goalrec.remark = lambda *a, **k: None; goalrec.line = lambda *a, **k: "goal: (test)"
    try:
        out = []; v = step.before(["place item=torch at=beside", "heal"], say=out.append)
        txt = "\n".join(out)
        check(bool(v) and "assumed for 'heal'" in txt and "torch" in txt.split("assumed for 'heal'")[1][:200],
              f"2 'place torch, then heal' in the dark: heal judged AFTER the torch, as the torch leaves it: predicted to go, the assumption said ({v.n} of 2)")
        out = []; v = step.before(["place item=torch at=beside", "heal", "go way=east tiles=40"], say=out.append)
        check(bool(v) and v.n == 3 and any("REFUSED by 'walks past the light'" in l for l in out), f"2 a later line predicted refused: the forecast is said and withholds nothing ({v.n} of 3)")
        out = []; step.run(["place item=torch at=beside", "heal", "go way=east tiles=40"], dry=True, say=out.append); txt = "\n".join(out)
        sent = [l for l in out if "send set_task" in l]
        check("PARTIAL" not in txt and len(sent) == 3 and any("tiles=40" in l for l in sent), f"2 the step sends all three lines ({len(sent)} task lines in the dry commands)")
        out = []; step.run(["go way=east tiles=4", "use dx=1 dy=1"], dry=True, say=out.append); txt = "\n".join(out)
        check("PARTIAL" in txt and "aim older than my move" in txt and not any("do use" in l for l in out), "2 a line in the wrong order (an aim older than my move) is still held back; the line before it is sent")
    finally:
        preflight.state = real_state; goalrec.load, goalrec.remark, goalrec.line = real
    # 21:33:09: the newest picture before the call was my death's (20261222_213226_look: every heart dark)
    if pic("20261222_213226_look") is None: print("skip 2b: the quiz's pictures are not here"); return
    t = time.mktime(time.strptime("20261222 21:33:09", "%Y%m%d %H:%M:%S"))
    with contextlib.redirect_stdout(io.StringIO()): S = preflight.state(dict(now=t, missed="", lock=0, alarm=""))
    check(S["dark"] is None and S.get("moved") and "dead" in S["moved"],
          f"2 the call of 21:33:09 after my death: the light and the floor of the death picture are not facts about where I respawn ({S.get('moved')})")
    F = preflight.check("go", dict(way="east", tiles=59), S)
    check(not [x for x in F if x["lock"] == "walks past the light"], "2 so 'walks past the light' is not judged from it (a look first is said instead)")


# ---------------------------------------------------------------- 3. the holding state and where the harm is
class Seen(Walker):
    """Walker whose enemy reading the test tells (Stand.enemy: [{"side": ...}] known, None unknown)."""


def hold_case(enemy, mark_east=None):
    B = Seen(); B.wet = False; B.bright = .3
    L = make_loop(B, dict(hold="back", safe="start", lines=[dict(when="hit", do="stance guard item=sword side=auto", why="sword toward what hit me")]))
    L.set_task("go", way="east", tiles=200); run(L, B, 40)          # walking east from the start (the marks behind me, west), still walking
    L.marks.marks = [m for m in L.marks.marks if m["by"] != "body" or m["bx"] < B.xx - 3 * holds.TILE]
    if mark_east: L.marks.add(B.xx + mark_east * holds.TILE, "a look called it safe (test)", by="look")
    B.enemy = enemy; x0 = [B.xx]
    def blows(i, B, L):                                                  # 3 blows in .6 s: 'hits'; the hold starts on the 3rd
        if i in (0, 3, 6): B.life -= 12
        if i == 6: x0[0] = B.xx
    run(L, B, 60, blows)
    return B, L, (B.xx - x0[0]) / holds.TILE


def t3():
    B, L, moved = hold_case([{"side": "west"}])
    d = [e for e in ev(L, "done") if e["unit"] == "hold"]
    check(ev(L, "hits") and d and "HERE" in d[0]["seen"] and moved > -1.0 and L.held.get("guard", {}).get("p", {}).get("side") == "west",
          f"3 'hits', the enemy seen west, the nearest mark west: no walk into it ({moved:+.1f} tiles); the guard up toward west; said: {d and d[0]['seen'][:110]}")
    B, L, moved = hold_case([{"side": "west"}], mark_east=8)
    d = [e for e in ev(L, "done") if e["unit"] == "hold"]
    check(d and "away from the harm" in d[0]["seen"] and moved > 3.0, f"3 a mark away from the harm (8 tiles east of where the walk was hit): back goes THERE ({moved:+.1f} tiles)")
    B, L, moved = hold_case(None)
    h = ev(L, "holding")
    check(h and moved < -3.0, f"3 no reading places the harm: as before, the nearest mark behind me ({moved:+.1f} tiles; the swarm numbers rest on it)")


# ---------------------------------------------------------------- 4. dead: the respawn wait
class Mortal(Walker):
    def reading(self, name):
        if name == "slain": return readers.Reading(name, self.life <= 0, True, "stand-in", 0.0, None)
        if name == "life": return readers.Reading(name, max(0.0, self.life), True, "stand-in", 0.0, None)
        return super().reading(name)


def t4():
    for line in (True, False):
        B = Mortal(); B.wet = False; B.bright = .3
        lines = [dict(when="hit", do="stance guard item=sword side=auto", why="sword up")] + ([dict(when="respawned", do="stance guard item=sword side=auto", why="spawn at night: sword up first")] if line else [])
        L = make_loop(B, dict(hold="freeze", lines=lines)); L.set_task("go", way="east", tiles=30)
        def each(i, B, L):
            if i == 10: B.life = 0.0
            if i == 60: B.life = 80.0
        run(L, B, 80, each)
        parks = [x for x in B.hands.log if x[1] == "park"]
        dead_keys = [x for x in B.hands.log if x[1] == "down" and 1.1 <= x[0] < 6.0]
        dr = [e for e in ev(L, "task dropped")]; rs = ev(L, "respawned")
        if line:
            check(ev(L, "dead") and dr and ev(L, "respawn wait") and not parks[:1] and not dead_keys,
                  f"4 dead at once: the go dropped, every key let go, the game NOT parked, no key for the 5 s of death ({len(dead_keys)} keys, {len(parks)} parks)")
            sl = [e for e in ev(L, "sheet line") if e["unit"] == "respawned"]
            check(rs and sl and "guard" in L.held and not L.frozen, f"4 alive again: 'respawned', the sheet's line for it ran ({sl and sl[0]['do']})")
        else:
            fz = ev(L, "frozen")
            check(rs and ev(L, "holding") and fz and "respawned" in fz[-1]["why"], f"4 no line for 'respawned': the holding state (the sheet's: freeze) after the respawn, not before ({fz and fz[-1]['why'][:70]})")
    import live, bodies
    a, b = pic("20261222_213226_look"), pic("20261222_213206_look")
    if a is None: print("skip 4b: the quiz's pictures are not here"); return
    check(live.dead_now(bodies.Frame(a).crop) and not live.dead_now(bodies.Frame(b).crop),
          "4 live.py's checklist reads my death from the hearts (21:32:26: dead; 21:32:06 at life 15: alive): the loop starts into its respawn wait")


# ---------------------------------------------------------------- 5. the names from the screen
class Eye:
    """A body that sees one of the quiz's pictures: crop, a, reading('lit')."""
    def __init__(self, a, lit): import bodies; self.a, self.lit_n, self.crop, self.bar = a, lit, bodies.Frame(a).crop, {}
    def look(self): return {}
    def reading(self, name): return readers.Reading(name, self.lit_n if name == "lit" else None, name == "lit", "stand-in", 0.0, None)


def t5():
    import live
    a3, a1, a7 = pic("20261222_212934_look"), pic("20261222_213056_look"), pic("20261222_213012_look")
    if a3 is None: print("skip 5: the quiz's pictures are not here"); return
    n, how = live.title_name(a3, ())
    check(n == "Copper Axe" and "prefix" in how, f"5 slot 3 lit (21:29:34): the line above the bar names it '{n}' ({how})")
    check(live.title_name(a1, ())[0] == "Wooden Sword" and live.title_name(a7, ())[0] == "Torch", "5 and 'Hurtful Wooden Sword' / 'Torch' on the other two pictures")
    told = {"1": "Wooden Sword", "2": "Candy Cane Pickaxe", "3": "Copper Pickaxe", "7": "Torch"}       # the slot I guessed wrong
    bar, e = live.check_told_names(a3, 3, told, deep=False)
    check(e["event"] in ("names refused", "names corrected") and bar.get("3") != "Copper Pickaxe",
          f"5 a told 'Copper Pickaxe' for slot 3 while the screen writes the axe: {e['event']} ({e.get('seen', '')[:120]})")
    bar, e = live.check_told_names(a3, 3, told, cands=["Copper Axe"])
    check(e["event"] == "names corrected" and bar["3"] == "Copper Axe", f"5 with the axe among the candidates: corrected to '{bar.get('3')}'")
    bar, e = live.check_told_names(a3, 3, dict(told, **{"3": "Copper Axe"}))
    check(e["event"] == "names checked", f"5 the right name passes (a prefix allowed): {e.get('seen', '')[:90]}")
    # the dispatch: `tell names` from a --first file is checked against the screen, with an event
    E = []; keep_told = readers.TOLD; readers.TOLD = os.path.join(tempfile.mkdtemp(), "told.json")     # never the real told store
    class Lx: body = Eye(a3, 3); goal = None
    Lx._emit = lambda e, **k: E.append(dict(event=e, **k))
    try: live.dispatch(Lx, {"cmd": "tell", "name": "names", "value": told})
    finally: readers.TOLD = keep_told; readers.forget("names")
    check(any(x["event"] in ("names refused", "names corrected") for x in E) and Lx.body.bar.get("3") != "Copper Pickaxe",
          f"5 `tell names` with another character's slot 3: the told bar is not taken as it is ({[x['event'] for x in E]})")
    # the names unit: every slot by its own key, the name read; the start slot back; cached by the slot's picture
    pics = {3: a3, 1: a1, 7: a7}
    class Sweeper(Eye):
        def __init__(s):
            super().__init__(a7, 7); s.keys = {f"Hotbar{n}": 0x30 + n for n in (1, 3, 7)}; s.log = []
            me = s
            class H:
                def down(h, k, on):
                    me.log.append((k, on))
                    if on: me.lit_n = k - 0x30
            s.hands = H()
        def look(s):
            import bodies; s.a = pics.get(s.lit_n, a7); s.crop = bodies.Frame(s.a).crop; return {}
    path = os.path.join(tempfile.mkdtemp(), "names_seen.json"); S1 = Sweeper(); out = []
    got = live.names_sweep(S1, say=out.append, settle=0, sleep=lambda s: None, path=path)
    check(got == {"1": "Wooden Sword", "3": "Copper Axe", "7": "Torch"} and S1.lit_n == 7, f"5 `live.py names`: {got}, back on slot 7")
    out = []; got2 = live.names_sweep(Sweeper(), say=out.append, settle=0, sleep=lambda s: None, path=path)
    check(got2 == got and sum("cached" in l for l in out) == 3, "5 a second sweep with the same pictures reads nothing again (cached by the slot's picture)")


# ---------------------------------------------------------------- 6. the checkpoint's look, given in the same call
def t6():
    tmp = tempfile.mkdtemp(); gp = os.path.join(tmp, "goal.json"); st = os.path.join(tmp, "status.txt")
    now = time.time()
    G = goalrec.make("find the ocean", "quiz", "1200", "by look: the ocean on screen", "at=10m:0,19m:1", now=now - 400)
    goalrec.check(G, now); goalrec.save(G, gp, st)                       # the loop's gate passed the 30 % checkpoint: the look is asked
    real_load, real_goal = goalrec.load, goalrec.GOAL
    goalrec.load = lambda path=gp: real_load(gp)
    look = os.path.join(RUNS, time.strftime("%Y%m%d_%H%M%S", time.localtime(time.time() - 2)) + "_look.png")
    made = not os.path.exists(look)
    real_state = preflight.state
    preflight.state = lambda facts=None: real_state(dict(dark=.1, lit=.6, night=0, missed="", lock=0, alarm="", told_names=1, **(facts or {})))
    try:
        if made: Image.new("RGB", (8, 8)).save(look)
        out = []; v0 = step.before(["go way=east tiles=3"], say=out.append)
        check(bool(v0) and any(l.startswith("QUESTION") and "--judge" in l for l in out), "6 a by-look checkpoint (30 % passed): asked at the step's start with how to answer; the step is not refused (21:30:21 it was)")
        out = []; v1 = step.before(["go way=east tiles=3"], say=out.append, judge=("on", "the sea is not in view yet; 120 tiles east of spawn, walking on"))
        check(bool(v1) and any("answered in this call" in l for l in out), "6 with --judge on \"what I saw\": the step's own closing look answers it, the step goes")
        G2 = real_load(gp); check(G2.get("ask"), "6 before() only predicts: the record still asks; run() judges it when it sends")
        import step as sm
        sm_inputs = preflight.inputs_since
        preflight.inputs_since = lambda t0, now, runs=None: [(now, "task set go at --:--:--")]
        try:
            out = []; v2 = step.before(["go way=east tiles=3"], say=out.append, judge=("on", "x"))
            check(bool(v2) and any("--judge is not taken" in l for l in out), "6 when an input moved me after that look, --judge is not taken, said; the question stays open, the step goes")
        finally: preflight.inputs_since = sm_inputs
    finally:
        goalrec.load = real_load; preflight.state = real_state
        if made and os.path.exists(look): os.remove(look)


TESTS = {1: t1, 2: t2, 3: t3, 4: t4, 5: t5, 6: t6}

if __name__ == "__main__":
    which = [int(a) for a in sys.argv[1:]] or list(TESTS)
    for k in which:
        try: TESTS[k]()
        except Exception as x:
            import traceback; traceback.print_exc(); check(False, f"{k}: {type(x).__name__}: {x}")
    print("quiz_ocean_test: " + ("ALL OK" if OK[0] else "FAILED"))
    sys.exit(0 if OK[0] else 1)
