"""core/night_test.py   The failed quiz of 23 Dec 09:50-10:10 ("find the sea in 20 minutes", Claude 4, Claude Test 1, NIGHT on the surface;
deaths 89 and 90), what stopped me and what did not, rebuilt offline. No game, no key: gamepad's senders are replaced by a recorder.

    night_test.py            all            night_test.py N [SEEDS]     one part (1-6); 6 with this many seeds (default 12)

1 defence in the dark: the guard's swing, turn and step out of contact pass the dark guard; walking on into the unseen does not
2 preflight: `stance guard` with a zombie on me at dark 66 %, light 8 % (09:59) is not refused; dark= clears every task and stance
3 the place by two witnesses: the pictures of 10:05:18 and :19 (9.7 tiles apart; the walk ended "blocked" at full run)
4 the near view on the black slope (10:06:05): unknown, not level ground
5 memory: the pit at spawn as the ledger stood that morning (widened to +-266 by five "not found", then moved to +279 by a fall there)
6 the whole task: that start in the rehearsal's world with the real loop and holds: night, life 60, an open 2-wide shaft 10 deep half a
  tile east of spawn that memory knows, zombies and a Demon Eye coming, and from 60 tiles on a slope as black as the live one

Where part 6 is unlike the game: the spawn's light and the slope's are set by hand from two live pictures (light on me 50 % and 0 %);
no enemy reading (live: unknown as well); zombie arrivals and the eye's flight are placeholders (scenario.py, rehearse.EYE); the
simulator's place is exact, so the odometer's failure (3) cannot happen in it; jumping legs are world.py's; the torch in hand draws no
one; the walk's hits are therefore a comparison between two codes in one world, not a forecast of a night."""
import contextlib, io, json, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE)
sys.path[:0] = [p for p in (HERE, os.path.join(UP, "limbs"), UP) if p not in sys.path]
os.environ["REHEARSE_DIR"] = tempfile.mkdtemp()
import numpy as np
import gamepad, bodies, holds, loop, places, preflight, readers, spine

OK = [True]
RUNS = os.path.join(HERE, "runs")


def check(good, what):
    OK[0] = OK[0] and bool(good); print(("ok   " if good else "BAD  ") + what)


def pic(name):
    from PIL import Image
    p = os.path.join(RUNS, name + ".png")
    return np.asarray(Image.open(p).convert("RGB")) if os.path.exists(p) else None


class Eyes:
    """Pictures at given times, as a film's (film = False: the live rules)."""
    film = False
    def __init__(self, pics): self.pics, self.t, self.i = pics, 1000.0, 0
    def now(self): return self.t
    def frame(self): return self.pics[min(self.i, len(self.pics) - 1)]
    def advance(self, dt): self.t += dt; self.i += 1


class Hands(bodies.PaperHands):
    """The real dark guard (gamepad._kb / _me) in front of a recorder."""
    def down(self, k, on):
        import win32con
        if k == "L": gamepad._me(win32con.MOUSEEVENTF_LEFTDOWN if on else win32con.MOUSEEVENTF_LEFTUP)
        else: gamepad._kb(k, 0, 0 if on else win32con.KEYEVENTF_KEYUP, 0)
        self.log.append(("down" if on else "up", k))
    def allow(self, why, seconds): gamepad.allow_dark(why, seconds)
    def allow_look(self, why): gamepad.allow_dark(why, .15)


KEYS = dict(Left=0x41, Right=0x44, Jump=0x20, SmartSelect=0xA0, MouseLeft="L", QuickHeal=0x48, Hotbar1=0x31)


@contextlib.contextmanager
def blind_world():
    """The guard blind, nothing sent to Windows, its logs in a scratch folder."""
    tmp = tempfile.mkdtemp(); keep = (dict(gamepad._orig), gamepad.look_now, gamepad.lit_slot_is_torch, gamepad.GUARD_LOG, gamepad.OVERRIDES)
    gamepad._orig["kb"] = lambda *a: None; gamepad._orig["me"] = lambda *a: None
    gamepad.look_now = lambda: dict(blind=True, dark=.66, lit=.08, water=False); gamepad.lit_slot_is_torch = lambda: False
    gamepad.GUARD_LOG, gamepad.OVERRIDES = os.path.join(tmp, "g.log"), os.path.join(tmp, "o.log")
    gamepad._refused.clear(); gamepad._tried.update(t=-1e9, what=""); gamepad._override["until"] = 0; gamepad._downs.clear(); gamepad._defence.update(why=None, said=-1e9)
    try: yield tmp
    finally:
        gamepad._orig.update(keep[0]); gamepad.look_now, gamepad.lit_slot_is_torch, gamepad.GUARD_LOG, gamepad.OVERRIDES = keep[1:]
        gamepad._refused.clear(); gamepad._override["until"] = 0; gamepad._downs.clear()


def t1():
    with blind_world() as tmp:
        B = bodies.LoopBody(Eyes([np.zeros((1080, 1920, 3), np.uint8)]), Hands(), keys=KEYS, keymap=None, names={"1": "sword"})
        B.lit_is = lambda w: True; place = [0.0]
        B.x = lambda: place[0] * bodies.TILE; B.y = lambda: 0.0
        class R:                                             # the slot reader: slot 1 lit
            known, value, why = True, 1, ""
        B.reading = lambda n: R if n == "lit" else readers.Reading(n, None, False, "stand-in", 0.0, None)
        def tick(cmd, x=None):
            if x is not None: place[0] = x
            B.known.walked(place[0], 0.0, blind=True, by_me=x is not None and x <= 0 and not B.defended and not B.refusals); n = len(B.refusals); B.apply(cmd); B.eyes.t += .1
            return [r["why"] for r in B.refusals[n:]]
        D = {"for": "defence", "why": "test"}
        for x in (-6, -5, -4, -3, -2, -1, 0): tick({}, x)                     # ground I walked, west of me
        no = tick({"hand": dict(item="sword", use=True, **D), "legs": dict(move="west", jump=False, **D)})
        check(not no and {"L", 0x41} <= B.held, f"1 blind, a zombie on me: the swing and the step back west over ground I walked go down ({no or 'nothing refused'})")
        for x in (-2, -4, -6): no = tick({"legs": dict(move="west", jump=False, **D)}, x)
        check(0x41 in B.held, "1 ... on along the ground I walked")
        no = []
        for x in (-7, -8, -9, -10): no += tick({"legs": dict(move="west", jump=False, **D)}, x)
        check(0x41 not in B.held and no, f"1 ... and not past its end: at -10, 4 tiles beyond what I know, the key is let go and refused ({no and no[0][:60]})")
        tick({}, -10); no = tick({"legs": {"move": "east", "jump": False}})
        check(no and 0x44 not in B.held, "1 a walk (not defence) into the dark is refused as before")
        no = tick({"hand": {"item": "sword", "use": True}})
        check(no, "1 a use click nobody calls defence is refused as before (a dig, a throw)")
        log = open(gamepad.GUARD_LOG, encoding="utf-8").read()
        check("defence passes in the dark" in log, "1 it is recorded: dark_guard.log says 'defence passes in the dark' and why")
        # the real units say so themselves
        G = holds.Guard()
        class LL:
            events, held, S, T, task = [], {}, {}, {}, None
            def clock(self): return 5.0
        L = LL(); L.body = B; B.last_cmd = {}; B.light = lambda: (.66, .08); G.hit_t = 4.9
        w = G.want(L, 5.0, item="sword", side="west")
        check(w["hand"].get("for") == "defence" or w["hand"].get("look"), "1 the guard stance names its swing as defence")
        # dark= : every unit the same
        S, T = holds.make(); said = []
        for u in S + T:
            L2 = LL(); L2.body = B; L2._emit = lambda e, **k: said.append((k.get("unit"), e)); n0 = open(gamepad.OVERRIDES, encoding="utf-8").read().count("allow_dark") if os.path.exists(gamepad.OVERRIDES) else 0
            f = getattr(u, "before", None) or u.want
            try: f(L2, 5.0, dark="a reason") if f is u.want else f(L2, dark="a reason")
            except Exception as e:
                if isinstance(e, TypeError) and "dark" in str(e): check(False, f"1 {u.name} takes dark=: {e}")
        check({n for n, e in said if e == "gate override"} >= {u.name for u in S + T}, f"1 dark=\"reason\" opens the guard and is said in the trace for every task and stance ({len(S + T)} units)")


def t2():
    S = preflight.state(dict(dark=.66, lit=.08, night=1, now=time.time(), told_blind=1, told_names=1, missed="", lock=0, wet=0, life=4)); S["alarm"] = None; S["told_blind_value"] = False
    F = preflight.check("guard", dict(item="Hurtful Wooden Sword", side="auto"), S); lk = [x["lock"] for x in F if x["verdict"] == "REFUSED"]
    check("dark guard" not in lk, f"2 the call of 09:59, `stance guard` at dark 66 %, light on me 8 %: not refused by the dark guard ({F[0]['verdict']} {F[0]['lock'] or ''})")
    check("dark guard" not in [x["lock"] for x in preflight.check("heal", {}, S)], "2 nor heal")
    for u, t in (("tunnel", dict(way="east", tiles=5)), ("dig", {}), ("strike", {}), ("select", {}), ("guard", dict(item="sword")), ("go", dict(way="east", tiles=5))):
        check("dark guard" not in [x["lock"] for x in preflight.check(u, dict(t, dark="the mind's reason"), S)], f"2 dark=\"reason\" clears it for {u}")
    check(preflight.check("tunnel", dict(way="east", tiles=5), S)[0]["lock"] == "dark guard" and "dark guard" in [x["lock"] for x in preflight.check("go", dict(way="east", tiles=5), S)], "2 a walk or a tunnel into the dark with no reason: refused as before")


def t3():
    a, b = pic("20261223_100518_loop"), pic("20261223_100519_loop")
    if a is None or b is None: print("skip 3: the live pictures are not here"); return
    import player
    class S0: pass
    F = player.Feel()
    for t, p in ((1.0, a), (1.4, b), (1.5, b), (1.6, b)): s = S0(); s.crop = bodies.Frame(p).crop; s.time = t; F.look(s)
    alone = F.x / bodies.TILE
    B = bodies.LoopBody(Eyes([a, b, b, b]), bodies.PaperHands(), keys=KEYS, keymap=None, names={"1": "sword"})
    for dt in (.4, .1, .1, .1): B.look(); B.eyes.advance(dt)
    got = B.x() / bodies.TILE
    check(abs(alone) < .5 and got > 8.0, f"3 10:05:18 -> :19, the land moved 9.7 tiles: the sliding view alone reads {alone:+.1f} (sky and backdrop stand still), with the minimap's slide {got:+.1f}")
    # a day pair the sliding view reads right: the minimap leaves it alone
    c = pic("20261223_100735_loop")
    if c is not None:
        B = bodies.LoopBody(Eyes([c, c, c]), bodies.PaperHands(), keys=KEYS, keymap=None, names={"1": "sword"})
        for dt in (.4, .1, .1): B.look(); B.eyes.advance(dt)
        check(abs(B.x()) < 1.0, "3 standing still reads as standing still")


def t4():
    import view
    a, b = pic("20261223_100605_look"), pic("20261223_095143_look")
    if a is None or b is None: print("skip 4: the live pictures are not here"); return
    v = view.from_picture(a, 0.0, 0.0); w = view.from_picture(b, 0.0, 0.0)
    check(set(v["E"]) == {"dark"} and v["floor"]["E"] <= 1, f"4 the black slope: every column unknown (it read nine columns of level ground, floor 59): {v['E']}")
    check(all(isinstance(c, int) for c in w["E"][:8]), f"4 at spawn, among torches, the ground is still read: {w['E']} (the pit at my feet is under the first column: the view cannot show it)")


LEDGER = [   # knowledge/worlds/Claude Test 1.jsonl as it stood on 23 Dec 09:55, the lines of one place
    dict(t="2026-12-22 09:52:18", id="pit at spawn +2,0", kind="pit at spawn", x0=1.0, x1=4.0, y=0.0, what="10 tiles deep, open; spawn stands on its west lip; go leap=0.45 clears it going east", how="told by me from notes", u=3.0, looks="drop", state="there"),
    *[dict(t="2026-12-22 21:25:27", id="pit at spawn +2,0", state="not found where expected", u=u, how="told by me from notes") for u in (10.1, 25.2, 57.0, 124.1, 266.4)],
    dict(t="2026-12-22 21:27:11", id="pit at spawn +2,0", x0=276.7, x1=281.3, u=23.3, state="there", what="10 tiles deep, open; fall 6 tiles", how="felt (the loop's fall reading)")]


def ledger():
    root = tempfile.mkdtemp(); open(os.path.join(root, "T.jsonl"), "w", encoding="utf-8").write("".join(json.dumps(r) + "\n" for r in LEDGER))
    places.save_pose("T", places.Pose(0, 0, 3, 3, "a rejoin"), root); return root


def t5():
    root = ledger(); P = places.read("T", root); p = P["pit at spawn +2,0"]
    check((p["x0"], p["x1"], p["u"]) == (1.0, 4.0, 3.0), f"5 the pit at spawn is where I wrote it: {p['x0']:+.0f}..{p['x1']:+.0f} +-{p['u']:g} (the old reading of the same lines: +277..+281)")
    check(len(P) == 2 and any(abs(q["x0"] - 276.7) < .1 for q in P.values()), "5 the fall at +279 is another place")
    T = places.Tracker("T", root); H = T.holes("east")
    check(H and H[0]["id"] == p["id"] and H[0]["near"] == 1.0 and H[0]["u"] <= places.SURE_U, f"5 it is a hole the walk east may use, at my feet: {H and H[0]}")
    T.note(None, "drop", 279, 281, 0, "fall 6 tiles", "felt (the loop's fall reading)", 23.0, "drop")
    check(T.places["pit at spawn +2,0"]["x0"] == 1.0, "5 a new fall far off does not move it")
    # leapt over, the floor never seen there: nothing is concluded
    class B:
        def x(self): return self.px * places.TILE
        def y(self): return 0.0
        def view(self): return dict(t=0, x=self.x(), E=["dark"] * 9, W=["dark"] * 9, floor={"E": 40, "W": 0}, mm=None)
        def reading(self, n): return readers.Reading(n, None, False, "", 0, None)
    class L_: task = dict(name="go"); T = {"go": type("G", (), dict(way="east"))}; fall_s = vy = 0.0
    L = L_(); L.body = B(); ev = []; L._emit = lambda e, **k: ev.append(e)
    for i in range(60): L.body.px = i * 1.0; T.tick(L, i * .1)
    check("expect" in ev and "expect missed" not in ev and T.places["pit at spawn +2,0"]["state"] == "there", f"5 run over in the dark: 'unknown', not 'not found' ({[e for e in ev if e.startswith('expect')]})")


FEAT = dict(shaft=(1, 2, 10), slope=60)


def night_world(seed, dim=True):
    """The quiz's start: night, life 60, the shaft 2 wide and 10 deep whose west lip I stand on (columns 1-2: half a tile east of my front
    foot), 2 zombies and an eye coming, the ground falling away and black from 60 tiles on."""
    import rehearse, world, scenario
    world.X0, world.X1 = -60, 460
    W = rehearse.surface_world(seed, "night", flat=True); X0, Y0 = world.X0, world.Y0
    for c in range(FEAT["slope"], world.X1 - 4):                                 # an open slope: one tile down every 5 columns, 12 in all
        d = min(12, (c - FEAT["slope"]) // 5)
        if d: W.solid[c - X0, W.prof[c] - d - Y0:W.prof[c] - Y0] = False; W.prof[c] -= d; W.surface[c] = W.prof[c]
    x, w, d = FEAT["shaft"]; rehearse.add_pit(W, x, d, w); W._top = None
    W.scene_on = False; W.eyes_on = True; W.eyes = []                            # live the scene reading was not known (its reader does not hold)
    if dim: W.night_dim = [(-60, 30, .5), (31, 45, .12), (46, 10 ** 6, 0.0)]      # light on me: spawn among torches 50 %, the slope 0 % (two live looks)
    W.life = 60.0; W.add_zombie(-14.0, 1.0); W.add_zombie(38.0, 1.0)
    z = scenario.Zombie(-30.0, 12.0, W.next_uid, rehearse.EYE["w"][0], rehearse.EYE["h"][0], 12); z.kind = "demon eye"; W.next_uid += 1; W.eyes.append(z)
    return W


SHEET = dict(hold="back", safe="start", lines=[dict(when="night", do="carry on", why="the clock runs"), dict(when="hits", do="carry on", why="outrun it east"),
             dict(when="hit", do="stance guard item=sword side=auto", why="something reaches me: the sword up, keep the walk"),
             dict(when="ended go: blocked", do="task tunnel way=east tiles=10 item=pick", why="blocked: through it"),
             dict(when="ended go: drop", do='task go way=east tiles=300 leap=0.45 dark="night"', why="leap it")])


def one(seed, guard=True, minutes=1.0):
    import rehearse, scenario
    zs = scenario.V["zombie_speed"]; scenario.V["zombie_speed"] = rehearse.OCEAN_ZOMBIE
    try:
        W = night_world(seed); sp = os.path.join(os.environ["REHEARSE_DIR"], "night_sheet.json"); json.dump(SHEET, open(sp, "w", encoding="utf-8"))
        with contextlib.redirect_stdout(io.StringIO()):
            S = rehearse.new(seed, "find the sea", 20, "night", say=lambda *_: None, W=W, goal='what="the sea" why="the quiz" limit=none:asked measure="by look: the sea" predict="300 tiles"', sheet=sp)
        S["places"] = ("T", ledger())
        first = [{"cmd": "tell", "name": "names", "value": dict(W.bar())}, {"cmd": "tell", "name": "blind", "value": False}]
        tasks = (['stance:guard item=sword side=auto'] if guard else []) + ['go way=east tiles=300 dark="night surface: the quiz clock runs"']
        out = []; t0 = W.t; ref0 = len(W.refusals)
        S = rehearse.step(tasks, first=first, budget=60, say=out.append, S=S, think=0.0)
        E = S["last_events"]; path = [p for p in W.path]
        fell = any(W.prof.get(int(p[1]), 0) - p[2] >= 5 and FEAT["shaft"][0] - 2 <= p[1] <= FEAT["shaft"][0] + FEAT["shaft"][1] + 2 for p in path)
        end = [e for e in E if e["event"] in ("done", "no outcome") and e.get("unit") == "go"]
        return dict(seed=seed, fell=fell, refused=[e for e in E if e["event"] == "refused"], body=W.refusals[ref0:], ends=end, x=max(p[1] for p in path), secs=max(.1, W.t - t0),
                    hits=len(W.dmg), life=W.life, dead=len(S["deaths"]), blocked=[e for e in end if "blocked" in str(e.get("seen"))], events=E, out=out, why=[d[2] for d in W.dmg],
                    lamp=[e for e in E if e["event"] == "light"], over=[e for e in E if e["event"] == "remembered"])
    finally: scenario.V["zombie_speed"] = zs


def t6(n=12):
    for guard in (True, False):
        R = [one(s, guard) for s in range(700, 700 + n)]; name = "with the guard up" if guard else "with no stance"
        bad = lambda k: [r["seed"] for r in R if r[k]]
        check(not bad("fell"), f"6 {name}, {n} seeds: the walk does not fall into the shaft memory knows (fell: {bad('fell') or 'none'}; jumped it: {sum(bool(r['over']) for r in R)})")
        dfn = [(r["seed"], x["why"]) for r in R for x in r["body"] if guard]
        check(not dfn, f"6 {name}: no key of mine refused by the dark guard, defence or walk ({dfn[:3] or 'none'})")
        ref = [(r["seed"], e.get("unit"), str(e.get("why"))[:80]) for r in R for e in r["refused"]]
        check(not ref, f"6 {name}: no task or stance refused ({ref[:3] or 'none'})")
        check(not bad("blocked"), f"6 {name}: never 'blocked' on the open slope ({bad('blocked') or 'none'})")
        check(all(r["lamp"] or r["x"] < 70 for r in R), f"6 {name}: light in hand on the black slope, and seen to help, in every walk that got 25 tiles onto it (a hand in a fight holds the sword) ({(R[0]['lamp'] or [{}])[0].get('seen')})")
        T = sum(r["secs"] for r in R); H = sum(r["hits"] for r in R); X = sum(max(0.0, r["x"]) for r in R)
        by = ", ".join(f"{k} {sum(r['why'].count(k) for r in R)}" for k in sorted({w for r in R for w in r["why"]})) or "none"
        print(f"     {name}: {H} hits in {T:.0f} s = {60 * H / T:.1f} a minute ({by}); "
              f"{X / T:.1f} tiles/s; tiles {sorted(round(r['x']) for r in R)}; deaths {sum(r['dead'] for r in R)} of {n}; life at the end {sorted(round(r['life']) for r in R)}")


if __name__ == "__main__":
    P = {"1": t1, "2": t2, "3": t3, "4": t4, "5": t5, "6": t6}
    if sys.argv[1:]: P[sys.argv[1]](*([int(sys.argv[2])] if sys.argv[1] == "6" and sys.argv[2:] else []))
    else:                                # each part in its own process, one after the other: core/world.py (6) and limbs/world.py (the readers of 1-4) share a name
        import subprocess
        for k in P: OK[0] = subprocess.run([sys.executable, "-X", "utf8", "-W", "ignore", os.path.abspath(__file__), k]).returncode == 0 and OK[0]
    print("night_test:", "ALL OK" if OK[0] else "SOMETHING IS WRONG"); sys.exit(0 if OK[0] else 1)
