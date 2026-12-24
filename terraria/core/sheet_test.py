"""core/sheet_test.py   The run's sheet and its holding state (design 10.2, rules 11 and 12), offline: no game, no key.

    sheet_test.py            S1-S5 on the stand-in body of loop_test.py (bodies.LoopBody, keys on paper, 10 ticks a second)
    sheet_test.py replay     S6: the four lake walks of 22 Dec 11:51-12:18 (film claude_65): when the sheet's `wet` line would have
                             fired, against when each walk really ended. A replay, not a validation.

What is tuned and what is not: Hold.BUDGET (5 s), Hold.AT (1.5 tiles), Hold.READS (2) are guesses written before these tests and not
changed by them; the stand-in walks .4 tiles a tick (4 a second, Go's expected rate), the real body about 12."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(os.path.dirname(HERE), "limbs"), os.path.dirname(HERE)) if p not in sys.path]
import loop, holds, spine, goalrec, readers, places
from loop_test import Stand

R, L_, J = 0x44, 0x41, 0x20


class Walker(Stand):
    """The stand-in body: runs .4 tiles a tick on the way key; a wall at tile `wall` (east side) stops it whatever it does; the
    reading "wet" ({"wet": ...}) and "count" are told by the test."""
    def __init__(self, **kw):
        super().__init__(**kw); self.xx = 0.0; self.wet = None; self.wall = None; self.picture = lambda tag="": None; self.view = lambda: None
    def x(self): return self.xx
    def y(self): return 0.0
    def reading(self, name):
        if name == "wet":
            if self.wet == "unknown": return readers.Reading(name, None, False, "stand-in", 0.0, None)
            return readers.Reading(name, {"wet": self.wet, "depth": "waist" if self.wet else None}, True, "stand-in", 0.0, None)
        if name == "water": return readers.Reading(name, {"under": False, "bubbles": 0}, True, "stand-in", 0.0, None)
        return super().reading(name)
    def step(self):
        t = self.xx / holds.TILE
        if R in self.held: t += .4
        if L_ in self.held: t -= .4
        if self.wall is not None:
            lo, hi = self.wall
            if self.xx / holds.TILE <= lo < t: t = lo                     # cannot pass going east
            if self.xx / holds.TILE >= hi > t: t = hi                     # cannot pass going west
        self.xx = t * holds.TILE


def day(B):
    """By day, lit. 23 Dec: a body with no task whose own reads say NOT safe (night, dark, wet, hit) goes to the holding state
    (loop._idle_unsafe); a test about a sheet's lines on a standing body stands in the light, or holds a guard (set up to stand)."""
    B.night, B.bright = False, .3; return B


def make_loop(B, sheet=None, orders=None, rows=None):
    S, T = holds.make()
    L = loop.Loop(B, S, T, mode="practice", clock=B.now, board=spine.Board(os.path.join(tempfile.mkdtemp(), "b.json")), orders=orders or {},
                  trace=(rows.append if rows is not None else None))
    L.sheet = goalrec.parse_sheet(sheet) if sheet is not None else None
    return L


def run(L, B, n, each=None):
    for i in range(n):
        if each: each(i, B, L)
        B.look(); L.tick(); B.e.advance(.1); B.step()


def ev(L, name): return [e for e in L.events if e["event"] == name]


def tests():
    ok = True
    def check(good, what):
        nonlocal ok; ok = ok and bool(good); print(("ok   " if good else "BAD  ") + what)

    # ---- S1: a line fires its do within 1 tick of `when` turning true, once per rising edge; the trace has the why
    B = day(Walker()); rows = []
    sh = dict(hold="freeze", lines=[dict(when="wet", do="stance light_pulse", why="water is not ground: light to see the bank"),
                                    dict(when="count.Gel>=2", do="carry on", why="two gel: enough, keep walking")])
    L = make_loop(B, sh, rows=rows); B.wet = False; L.set_stance("guard")
    wet_at = {12, 13, 14, 15, 16, 30, 31}                                 # true for ticks 12-16 and 30-31: two rising edges
    def each(i, B, L):
        B.wet = i in wet_at
        if i in (5, 8): L.note("Gel", 1)
    run(L, B, 40, each)
    f = [e for e in ev(L, "sheet line") if e["unit"] == "wet"]
    tick_of = lambda t: int(round(t * 10))
    check(len(f) == 2 and [tick_of(e["t"]) for e in f] == [12, 30], f"S1 the wet line fires once per rising edge, in the tick it turned true (ticks {[tick_of(e['t']) for e in f]}, true at 12-16 and 30-31)")
    check(all(e["why"] == "water is not ground: light to see the bank" and e["do"] == "stance light_pulse" for e in f) and "light_pulse" in L.held,
          "S1 each firing is an event with the line's why and do; the do ran (light_pulse held)")
    tr = [r for r in rows if r.get("sheet")]
    tw = [r for r in tr if r["sheet"][0]["when"] == "wet"]
    check(len(tr) == 3 and len(tw) == 2 and tw[0]["sheet"][0]["why"].startswith("water is not ground") and [tick_of(r["t"]) for r in tw] == [12, 30],
          f"S1 the tick trace carries each firing with its why, in the row of that tick ({len(tr)} rows: Gel, wet, wet)")
    g = [e for e in ev(L, "sheet line") if e["unit"] == "count.Gel>=2"]
    check(len(g) == 1 and tick_of(g[0]["t"]) == 8 and not L.frozen, f"S1 a counter line (count.Gel>=2): once, in the tick the 2nd Gel was noted (tick {g and tick_of(g[0]['t'])}); carry on: nothing frozen")
    B = day(Walker()); L = make_loop(B, dict(hold="freeze", lines=[dict(when="hit", do="stance light_pulse", why="an enemy reached me: light")]),
                                orders={"hit": {"stances": [["guard", {}]]}})
    L.set_task("go", way="east", tiles=20); run(L, B, 20, lambda i, B, L: setattr(B, "life", 85.0) if i == 6 else None)
    check(len(ev(L, "sheet line")) == 1 and ev(L, "sheet over orders") and "light_pulse" in L.held and "guard" not in L.held and not L.frozen,
          "S1 an event line (hit): fires on the hit, wins over orders.json, says so in an event")

    # ---- S2: unforeseen event, hold=back: the body reaches the safe place within the budget; blocked: freeze, and why
    def s2(wall=None, safe="start", go_tiles=10, hit_at=18, cap=None):
        B = Walker(); B.wall = wall
        L = make_loop(B, dict({"hold": "back", "lines": [dict(when="wet", do="hold", why="water is not ground")]}, **({"safe": safe} if safe else {}),
                              **({"hold_budget": cap} if cap else {})))
        L.set_task("go", way="east", tiles=go_tiles)
        run(L, B, 90, lambda i, B, L: setattr(B, "life", B.life - 15) if i == hit_at else None)
        return B, L
    B, L = s2()
    h, d = ev(L, "holding"), [e for e in ev(L, "done") if e["unit"] == "hold"]
    secs = d and d[0]["seconds"]
    check(h and h[0]["unit"] == "back" and "hit" in h[0]["why"] and d and abs(B.xx / holds.TILE) <= holds.Hold.AT and not L.frozen and ev(L, "held")
          and secs <= holds.Hold.BUDGET and "2 reads" in d[0]["seen"],
          f"S2 a hit with no line, hold=back: walked back to the start (at {B.xx / holds.TILE:+.1f} tiles) in {secs} s of {holds.Hold.BUDGET:g}, outcome checked ({d and d[0]['seen'][:70]})")
    run(L, B, 30)
    check(not L.frozen and L.holding and L.holding["state"] == "held", "S2 then waits there unfrozen (idle is the holding state, not a new event)")
    hx = B.xx; run(L, B, 3, lambda i, B, L: setattr(B, "life", B.life - 15) if i == 0 else None)
    check(L.frozen and "did not hold" in ev(L, "frozen")[-1]["why"], f"S2 a second unforeseen hit while holding: freeze ({ev(L, 'frozen')[-1]['why'][:80]})")
    Bw = Walker(); Lw = make_loop(Bw, dict(hold="back", safe="start", lines=[]))
    Lw.set_task("go", way="east", tiles=8); run(Lw, Bw, 30)               # walked 8 east from the start
    Bw.wall = (Bw.xx / holds.TILE - 3.0, Bw.xx / holds.TILE - 2.0)       # then the way back closes: a wall 2-3 tiles west of me
    run(Lw, Bw, 70, lambda i, B, L: setattr(B, "life", B.life - 15) if i == 0 else None)
    fz = ev(Lw, "frozen"); nd = [e for e in ev(Lw, "no outcome") if e["unit"] == "hold"]
    check(Lw.frozen and nd and fz and "did not hold" in fz[-1]["why"] and fz[-1]["t"] - ev(Lw, "holding")[0]["t"] <= holds.Hold.BUDGET + .2,
          f"S2 the way back blocked: no outcome within the budget, falls through to freeze and says why ({fz and fz[-1]['why'][:120]})")
    B, L = s2(safe=None)
    fz = ev(L, "frozen")
    check(L.frozen and fz and "no safe place known" in fz[-1]["why"], f"S2 no place was called safe: freeze at once, says so ({fz and fz[-1]['why'][:90]})")
    B, L = s2(go_tiles=40, hit_at=70, cap=3)        # wet unknown on this walk: no body mark, only the start, 28 tiles back
    fz = ev(L, "frozen")
    check(L.frozen and fz and "more than the 3 s cap" in fz[-1]["why"], f"S2 the nearest mark needs more than the cap at the speed: freeze at once, says so ({fz and fz[-1]['why'][:150]})")

    # ---- S3: no sheet: an unforeseen event freezes as today
    B = Walker(); L = make_loop(B); L.set_task("go", way="east", tiles=10)
    run(L, B, 30, lambda i, B, L: setattr(B, "life", 85.0) if i == 10 else None)
    check(L.frozen and ev(L, "frozen")[0]["why"] == "hit" and not ev(L, "holding") and not ev(L, "sheet"), "S3 no sheet: a hit freezes at once, as before (no holding, no sheet event)")
    B = Walker(); L = make_loop(B, orders={"until": ["t>=1.0"]})
    run(L, B, 20)
    check(L.frozen and L.alarm == "until t>=1.0", "S3 no sheet: a true until freezes, as before")
    B = Walker(); L = make_loop(B, dict(hold="freeze", lines=[]), orders={"until": ["t>=1.0"]})
    run(L, B, 20)
    check(L.frozen and ev(L, "holding") and "until t>=1.0" in ev(L, "frozen")[-1]["why"], "S3 a sheet with hold=freeze: a true until goes to the holding state, which is freeze")
    L2 = make_loop(Walker(), dict(hold="back", safe="start", lines=[]))
    L2.body.vitals = lambda: dict(life=0.0, slain=True); run(L2, L2.body, 3)
    # 23 Dec (quiz 22 Dec 21:32): dead no longer parks the game (Pause When Unfocused stopped the respawn timer): the task ends at once,
    # no holding state while dead, nothing sent; the respawn wait (loop.py DEAD_MAX) ends in "respawned" (quiz_ocean_test.py 4)
    check(not L2.frozen and ev(L2, "dead") and ev(L2, "respawn wait") and not ev(L2, "holding") and L2.task is None and not L2.body.held,
          "S3 under a sheet with hold=back, death ends the task at once, no holding state, nothing held: the respawn wait in front")
    L3 = make_loop(Walker(), dict(hold="back", safe="start", lines=[])); run(L3, L3.body, 3); L3.stop()
    check(L3.frozen and ev(L3, "frozen")[-1]["why"] == "stop" and not ev(L3, "holding"), "S3 under a sheet, the stop (the pilot, the player's mouse) still freezes at once")

    # ---- S4: the sheet is the goal's: gone when it ends or is replaced; no why / unknown hold refused
    d = tempfile.mkdtemp(); gp, sp = os.path.join(d, "goal.json"), os.path.join(d, "status.txt"); T = [1000.0]; clk = lambda: T[0]; out = []
    f = os.path.join(d, "sheet.json")
    def wsheet(obj): json.dump(obj, open(f, "w", encoding="utf-8"))
    base = ["set", "what=walk east", "why=test", "limit=600", "measure=count.Gel>=20", "predict=2/min"]
    wsheet(dict(hold="back", lines=[dict(when="wet", do="hold", why="water is not ground")]))
    rc = goalrec.cli_goal(base + [f"sheet={f}"], gp, sp, clk, out.append, False)
    check(rc == 0 and goalrec.active_sheet(goalrec.load(gp))["hold"] == "back", "S4 goal set ... sheet=FILE: the sheet is in the record")
    Bg = Walker(); Lg = make_loop(Bg); Lg.goal = goalrec.Tracker(gp, wall=clk, status=sp); Lg.goal.seed(Lg); run(Lg, Bg, 2)
    check(Lg.sheet and Lg.sheet["hold"] == "back" and ev(Lg, "sheet"), "S4 the loop reads the sheet from the goal it attaches")
    T[0] += 1; rc = goalrec.cli_goal(base[:1] + ["what=another"] + base[2:], gp, sp, clk, out.append, False)
    check(rc == 0 and goalrec.active_sheet(goalrec.load(gp)) is None and "sheet is gone" in "".join(out[-12:]), "S4 a goal replaced: its sheet is gone, and that is said")
    run(Lg, Bg, 2); check(Lg.sheet is None, "S4 the running loop drops it at its next tick")
    goalrec.cli_goal(base + [f"sheet={f}"], gp, sp, clk, out.append, False); goalrec.cli_goal(["end", "done by hand"], gp, sp, clk, out.append, False)
    check(goalrec.active_sheet(goalrec.load(gp)) is None and "sheet" not in goalrec.load(gp), "S4 goal end: the sheet is gone")
    goalrec.cli_goal(base + [f"sheet={f}"], gp, sp, clk, out.append, False); G = goalrec.load(gp); G["count"] = {"Gel": 20.0}
    goalrec.check(G, T[0] + 5); check(G.get("ended") and goalrec.active_sheet(G) is None and "sheet" not in G, "S4 the measure reached (goal ended): the sheet is gone")
    goalrec.cli_goal(base, gp, sp, clk, out.append, False)
    rc = goalrec.cli_goal(["sheet", f], gp, sp, clk, out.append, False)
    check(rc == 0 and goalrec.active_sheet(goalrec.load(gp)), "S4 goal sheet FILE: put on the current goal")
    for bad, why in ((dict(hold="back", lines=[dict(when="wet", do="hold", why="")]), "no why"),
                     (dict(hold="back", lines=[dict(when="wet", do="hold")]), "no why"),
                     (dict(hold="up", lines=[]), "not built"), (dict(hold="box", lines=[]), "not built"), (dict(hold="nest", lines=[]), "unknown"),
                     (dict(lines=[]), "must be named"), (dict(hold="back", lines=[dict(when="dead", do="hold", why="x")]), "cannot be on a sheet"),
                     (dict(hold="back", lines=[dict(when="wet", do="stance nosuch", why="x")]), "no stance called"),
                     (dict(hold="back", lines=[dict(when="wet", do="jump", why="x")]), "one of")):
        wsheet(bad); n = len(out); rc1 = goalrec.cli_goal(["sheet", f], gp, sp, clk, out.append, False); said = " ".join(out[n:])
        check(rc1 == 2 and why in said and goalrec.active_sheet(goalrec.load(gp))["hold"] == "back", f"S4 refused ({why}), the old sheet kept: {said[:110]}")
    n = len(out); rc = goalrec.cli_goal(base + [f"sheet={f}"], gp, sp, clk, out.append, False)
    check(rc == 0 and any(l.startswith("REMARK goal: sheet NOT set") for l in out[n:]) and goalrec.load(gp)["what"] == "walk east" and goalrec.active_sheet(goalrec.load(gp)) is None,
          "S4 goal set with a bad sheet: the goal is taken without it, and that is said")

    # ---- S5: a `when` on an unknown reading never fires and is said once
    B = day(Walker()); B.wet = "unknown"
    L = make_loop(B, dict(hold="freeze", lines=[dict(when="wet", do="call", why="water is not ground"), dict(when="no_such_reading>3", do="call", why="x")]))
    run(L, B, 30)
    u = ev(L, "sheet unknown")
    check(not L.frozen and not ev(L, "sheet line") and len(u) == 2, f"S5 unknown readings: never fire, said once each over 30 ticks ({[e['seen'][:30] for e in u]})")
    run(L, B, 3, lambda i, B, L: setattr(B, "wet", True) if i == 1 else None)
    check(L.frozen and len(ev(L, "sheet line")) == 1, "S5 once known and true it fires (call: frozen with the why)")
    B = day(Walker()); B.wet = True; L = make_loop(B, dict(hold="freeze", lines=[dict(when="wet", do="stance light_pulse", why="x")])); L.set_stance("guard")
    run(L, B, 20, lambda i, B, L: setattr(B, "wet", "unknown" if 5 <= i < 10 else True))
    check(len(ev(L, "sheet line")) == 1, "S5 true, unknown, true again: one firing (unknown is no evidence, the last truth is kept)")
    B = Walker(); B.wet = False; L = make_loop(B, orders={"until": ["wet"]}); run(L, B, 10)
    check(not L.frozen, "value_of: a dict reading that carries its own name ('wet': {'wet': False}) is False, not a true dict (until wet stays off dry)")
    # ---- S7: the four faults of the swarm of 200 day walks (22 Dec afternoon), each on the stand-in
    # F1: `back` went only to the run's start, refused beyond 16 tiles. Now the body marks safe places as it goes (places.RunMarks) and
    #     back goes to the nearest one behind me; the budget follows the distance at the speed measured this run.
    B = Walker(); B.wet = False; B.bright = .3
    L = make_loop(B, dict(hold="back", safe="start", lines=[dict(when="wet", do="hold", why="water is not ground")]))
    L.set_task("go", way="east", tiles=40); run(L, B, 110)
    bm = [m for m in L.marks.marks if m["by"] == "body"]; x_hit = B.xx / holds.TILE
    gaps = [abs(b["bx"] - a["bx"]) / holds.TILE for a, b in zip(bm, bm[1:])]
    check(len(bm) >= 5 and min(gaps) >= places.RunMarks.SPACING - 1e-6 and L.marks.speed() and 3.5 <= L.marks.speed() <= 4.5,
          f"S7 F1 the body marked {len(bm)} safe places on a dry, lit walk of {x_hit:.0f} tiles, {places.RunMarks.SPACING:g}+ apart; its speed measured {L.marks.speed()} tiles/s (the stand-in runs 4)")
    run(L, B, 60, lambda i, B, L: setattr(B, "life", B.life - 15) if i == 0 else None)
    d = [e for e in ev(L, "done") if e["unit"] == "hold"]; h = ev(L, "holding")
    check(h and d and not L.frozen and "body mark" in d[0]["seen"] and "measured this run" in d[0]["seen"] and abs(B.xx / holds.TILE - x_hit) < 12
          and d[0]["seconds"] < 6.0, f"S7 F1 a hit {x_hit:.0f} tiles from the start: back to the nearest body mark ({B.xx / holds.TILE - x_hit:+.1f} tiles) in {d and d[0]['seconds']} s, not the start ({d and d[0]['seen'][:150]})")
    L.sheet = goalrec.parse_sheet(dict(hold="back", lines=[]), gid="another goal"); run(L, B, 2)
    check(not [m for m in L.marks.marks if m["by"] == "body"], "S7 F1 the marks are the run's: a new sheet (a new goal) drops them")
    B = Walker(); B.wet = False; B.bright = .3                         # wet from the 4th tick on: no body mark; only the start
    L = make_loop(B, dict(hold="back", safe="start", lines=[])); L.set_task("go", way="east", tiles=10)
    run(L, B, 30, lambda i, B, L: setattr(B, "wet", i >= 3))
    check(not [m for m in L.marks.marks if m["by"] == "body"], "S7 F1 no mark where the reads are not all good (wet from the 4th tick on)")
    # F2: the same `wet` line firing again while its own hold runs was taken for a second surprise: frozen (rehearse.py lakes 1 --seed0 10)
    B = Walker(); B.wet = False; B.bright = .3
    L = make_loop(B, dict(hold="back", safe="start", lines=[dict(when="wet", do="hold", why="water is not ground")]))
    L.set_task("go", way="east", tiles=30)
    run(L, B, 120, lambda i, B, L: setattr(B, "wet", i in (40, 41, 44, 45)))   # wet, dry, wet again: the flicker of a swim-out
    nn = ev(L, "not news")
    check(not L.frozen and len([e for e in ev(L, "sheet line") if e["unit"] == "wet"]) == 1 and nn and ev(L, "held"),
          f"S7 F2 wet again while its own hold runs: 'not news', not a second surprise; held ({nn and nn[0]['seen'][:80]})")
    B = Walker(); B.wet = False; B.bright = .3; L = make_loop(B, dict(hold="back", safe="start", lines=[]))
    L.set_task("go", way="east", tiles=30); run(L, B, 60)
    run(L, B, 30, lambda i, B, L: setattr(B, "life", B.life - 15) if i in (0, 4) else None)
    check(L.frozen and "did not hold" in ev(L, "frozen")[-1]["why"], "S7 F2 a hit again while a hold for a hit runs is still new (harm is never 'not news'): freeze")
    # F3: a guard up made an ended walk "only told": idle to the cap with the goal not reached. Under a sheet idle goes to the hold.
    B = Walker(); B.wet = False; B.bright = .3
    L = make_loop(B, dict(hold="back", safe="start", lines=[dict(when="hit", do="stance guard", why="the sword up")]))
    L.set_stance("guard"); L.set_task("go", way="east", tiles=6); run(L, B, 80)
    hd = ev(L, "holding")
    check("guard" in L.held and hd and hd[0]["why"].startswith("idle") and (ev(L, "held") or L.frozen),
          f"S7 F3 the walk over with a guard up, no line for idle: the holding state, not standing idle ({hd and hd[0]['why'][:60]}; held {bool(ev(L, 'held'))})")
    # F4: one `go` ran 118 s through 8 hits (each hit's stand lengthened its budget; progress unknown while standing): it must end
    B = Walker(); B.wet = False; B.bright = .3
    B.knock = lambda t, span=.4: "west"          # thrown back: the harm ahead, so each hit is a stand (22 Dec night: an unknown side runs on)
    L = make_loop(B, dict(hold="freeze", lines=[dict(when="hit", do="stance guard", why="the sword up")]))
    L.set_task("go", way="east", tiles=200); run(L, B, 1300, lambda i, B, L: setattr(B, "life", B.life - 8) if i % 120 == 30 else None)
    st = ev(L, "stalled"); no = [e for e in ev(L, "no outcome") if e["unit"] == "go"]
    lim = loop.Loop.STALL_SPANS * holds.Go.rate["span"] + loop.Loop.STALL_PAUSES * holds.Go().pause
    check(st and no and "progress stopped" in no[0]["why"] and no[0]["seconds"] <= 3.0 + lim + 1.0,
          f"S7 F4 a go that stopped gaining (a hit every 12 s, a stand each): ends with no outcome after {no and no[0]['seconds']} s, says why ({no and no[0]['why'][:120]})")
    # S8 (night session of 22 Dec): a step is a loop. The run's start is marked once, and the run's marks go on to the next loop.
    import places as places8
    d8 = tempfile.mkdtemp(); gp8, sp8, f8 = os.path.join(d8, "goal.json"), os.path.join(d8, "status.txt"), os.path.join(d8, "sheet.json")
    json.dump(dict(hold="back", safe="start", lines=[dict(when="wet", do="hold", why="water is not ground")]), open(f8, "w", encoding="utf-8"))
    T8 = [1000.0]; clk8 = lambda: T8[0]
    goalrec.cli_goal(["set", "what=walk east", "why=test", "limit=600", "measure=count.Gel>=20", "predict=2/min", f"sheet={f8}"], gp8, sp8, clk8, lambda *_: None, False)
    places8.save_pose("w8", places8.Pose(), d8)
    def loop8(x_tiles):
        B = Walker(); B.wet = False; B.bright = .3; L = make_loop(B); L.goal = goalrec.Tracker(gp8, wall=clk8, status=sp8); L.goal.seed(L)
        L.places = places8.Tracker("w8", d8, places8.Pose(x=x_tiles)); return B, L
    B1, L1 = loop8(0.0); run(L1, B1, 2)
    L1.set_task("go", way="east", tiles=30); run(L1, B1, 120)
    n1 = len(L1.marks.marks); gone = B1.xx / holds.TILE
    check(len(ev(L1, "safe place")) == 1 and n1 >= 3, f"S8 first loop of the run: the start marked once, the body made marks on its walk ({n1} marks, {gone:+.1f} tiles)")
    B2, L2 = loop8(gone); run(L2, B2, 2)
    far = sorted(round((m["bx"] - B2.xx) / holds.TILE + gone, 1) for m in L2.marks.marks)
    check(not ev(L2, "safe place") and ev(L2, "marks kept") and len(L2.marks.marks) == n1 and abs(far[0]) <= 0.2,
          f"S8 second loop: no new start mark, {len(L2.marks.marks)} of {n1} marks carried, the start still at 0 in the world ({far[:3]})")
    sd = holds.safe_dx(L2)
    check(sd and -8.0 <= sd[0] <= 0.5 and len(places8.read("w8", d8)) == 1, f"S8 second loop: the nearest safe mark is one the first loop made, close behind ({sd and round(sd[0], 1)} tiles); one safe place in the ledger, not two")
    # S9 (night session, 19:19): a `call` line is answered once per rise, across the loops of the run
    json.dump(dict(hold="back", lines=[dict(when="count.Gel>=2", do="call", why="look before the next one"), dict(when="count.Gel>=3", do="call", why="and the next")]), open(f8, "w", encoding="utf-8"))
    goalrec.cli_goal(["set", "what=count", "why=test", "limit=600", "measure=count.Gel>=20", "predict=2/min", f"sheet={f8}"], gp8, sp8, clk8, lambda *_: None, False)
    B3, L3 = loop8(0.0); run(L3, B3, 2); L3.note("Gel", 2); run(L3, B3, 2)
    check(L3.frozen and len(ev(L3, "sheet line")) == 1, "S9 the count reaches 2: called once, frozen")
    B4, L4 = loop8(0.0); run(L4, B4, 4)
    check(not L4.frozen and not ev(L4, "sheet line"), f"S9 the next loop starts with the count still 2: the same truth, no second call ({[e['event'] for e in L4.events][-3:]})")
    L4.note("Gel", 1); run(L4, B4, 2)
    check(L4.frozen and [e["unit"] for e in ev(L4, "sheet line")] == ["count.Gel>=3"], "S9 the count reaches 3 in that loop: its own line calls, once")
    # S10 (23 Dec night, the hunt): a patrol's legs that end `done` go on turning; an answer that meets `no outcome` again and again is held
    turn = dict(hold="freeze", lines=[dict(when="ended go: east", do="task go way=west tiles=6", why="turn"), dict(when="ended go: west", do="task go way=east tiles=6", why="turn")])
    B = day(Walker()); L = make_loop(B, turn); L.set_stance("guard"); L.set_task("go", way="east", tiles=6); run(L, B, 450)
    n = len(ev(L, "done")); check(n >= 10 and not L.frozen and not ev(L, "answer did not work"), f"S10 {n} legs ended done in 45 s: still turning")
    B = day(Walker()); L = make_loop(B, dict(hold="freeze", lines=[dict(when="ended go: east", do="task go way=east tiles=6", why="again")]))
    L.set_stance("guard"); L.T["go"].on_miss = None; go0 = L.T["go"].before; B.wall = (0.0, -9.0)
    def short(*a, **k): r = go0(*a, **k); L.T["go"].budget = 4.0; return r
    L.T["go"].before = short; L.set_task("go", way="east", tiles=6); run(L, B, 450); m = ev(L, "no outcome")
    check(len(m) == loop.REFIRE + 1 and L.frozen and ev(L, "answer did not work"), f"S10 {len(m)} endings with no outcome in {m[-1]['t'] if m else 0:.0f} s: the holding state ({ev(L, 'frozen')[-1]['why'][:70] if L.frozen else 'not frozen'})")
    B = Walker(); B.night = True; L = make_loop(B, dict(hold="freeze", lines=[dict(when="ended go: done", do="task go way=east tiles=6 until=night", why="again")]))
    L.set_stance("guard"); L.set_task("go", way="east", tiles=6, until="night"); run(L, B, 450); d = ev(L, "done")
    check(len(d) == loop.REFIRE + 1 and L.frozen and ev(L, "answer did not work"), f"S10 a task that ends done at once, {len(d)} times: the holding state, not a repeat for ever")
    # S11 (24 Dec, the hunt board): a side named in a line is the way the task went, not every side the ending's text names
    bank = dict(hold="freeze", lines=[dict(when="ended go: no way out east", do="task go way=west tiles=40", why="the other bank"), dict(when="ended go: no way out west", do="task go way=east tiles=40", why="the other bank"),
                                      dict(when="ended go: west", do="task go way=east tiles=6", why="turn")])
    L = make_loop(day(Walker()), bank); said = "no outcome NO WAY OUT west: 3 jumps from the floor with no tile gained, the highest 2 tiles: a bank. Not again this way: the other bank (east), or blocks under my feet"
    got = [(L._line_ended("go", said, w) or {}).get("when") for w in ("west", None)]
    check(got == ["ended go: no way out west", "ended go: no way out east"], f"S11 a walk west that found no way out west is answered by the west line (with its way; without it the old wrong match): {got}")
    got = (L._line_ended("go", "no outcome +3.0 tiles west; walked into water (wet 2 s): back out east, the way I came", "west") or {}).get("when")
    check(got != "ended go: no way out east", f"S11 a walk west that backed out east is not sent west again (known: its words still fit the west line by chance, which sends me east; endings should carry their own key words): {got}")
    print("sheet_test: " + ("ALL OK" if ok else "SOMETHING IS WRONG")); return ok


if __name__ == "__main__":
    if sys.argv[1:2] == ["replay"]:
        import sheet_replay; sys.exit(0 if sheet_replay.main(sys.argv[2:]) else 1)
    sys.exit(0 if tests() else 1)
