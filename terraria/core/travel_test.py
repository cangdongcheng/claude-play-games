"""core/travel_test.py   Stand-in tests for the four faults the quiz rehearsal of 22 Dec (docs/rehearsal_2026-12-22.md) found in my own
system, offline: no game, no key.

    travel_test.py      A  in water exactly one way out exists, passes preflight and works: `go way=<the bank I came from> swim=out`
                           (no TypeError; not refused by "walks past the light" while wet; every refusal while wet names it; the
                           holding state `back` works when it starts wet)
                        B  explore that gained nothing is not done: no outcome, "NO GAIN" with the reason; the identical
                           call goes with the remark 'missed before' until found(why); go west after a missed go east too
                        C  a hit lengthens go's own deadline; the step's wait follows it, so the step always reads an end event
                        D  the 'needs a look' remark at night names the cure: light first (place a torch), then look
                        I  (the ocean quiz, 22 Dec night) a hit whose side is not known to be ahead: the walk runs on with a hop
                        J  a drop with its floor in the picture is walked; no floor = the stop; a gap with its far lip in view: jumped at a run
                        K  cross= walks a pond whose far bank is in view; without it the stop before wet feet; the breath guard turns back
                        R  ladder: up on platforms laid through my own body; the bridge on platforms
                        M  bridge: a row of blocks over water too wide to walk; every ending; the store; the sheet's two water lines
Bodies: sheet_test.Walker (keys on paper, .4 tiles a tick) and rehearse.py's simulated world (world.py's guesses)."""
import contextlib, io, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(os.path.dirname(HERE), "limbs"), os.path.dirname(HERE)) if p not in sys.path]
os.environ["REHEARSE_DIR"] = os.path.join(tempfile.mkdtemp(), "travel_test")
import holds, loop, preflight
from sheet_test import Walker, make_loop, run, ev

OK = [True]


def check(good, what):
    OK[0] = OK[0] and bool(good); print(("ok   " if good else "BAD  ") + what)


def pre_state(**kw):
    """A preflight state on paper: lit by day, nothing missed, names and blind told just now."""
    S = preflight.state(dict(dark=.2, lit=.5, night=0, now=0, told_blind=1, told_names=1, missed="", lock=0, wet=0))
    S["alarm"] = None; S["told_blind_value"] = False; S.update(kw)
    if "wet" in kw and "wet_deep" not in kw: S["wet_deep"] = kw["wet"]
    return S


def sim(seed=1, lake=None, slimes=None, at=None, night=False):
    """A rehearsal on a flat surface world: an optional lake (x, w, d), slimes at xs, me placed at x=at (in the lake if it is there)."""
    import rehearse
    W = rehearse.surface_world(seed, "night" if night else "day", flat=True)
    if lake: rehearse.add_lake(W, *lake)
    if slimes: rehearse.add_enemies(W, slimes, False)
    if at is not None:
        W.mx = float(at); W.my = W.floor(W.mx, 45.0) if not lake else float(W.prof[lake[0]] - lake[2] + .01); W.y0 = W.top_y = W.my
    with contextlib.redirect_stdout(io.StringIO()):
        S = rehearse.new(seed, "travel test", 30, W.start, say=lambda *_: None, W=W, goal_on=False)
    return rehearse, S


def first(S):
    W = S["W"]; return [{"cmd": "tell", "name": "names", "value": dict(W.bar())}, {"cmd": "tell", "name": "blind", "value": False}]


def step(R, S, tasks, budget=20.0, extra=None):
    out = []; S = R.step(tasks, first=first(S) + (extra or []), budget=budget, say=out.append, S=S, think=0.0)
    return S, out


def test_a():
    # A1: the crash. Go.before took no swim= (want and seen did): TypeError before a key.
    B = Walker(); B.wet = True; L = make_loop(B)
    try: e = L.set_task("go", way="west", tiles=3, swim="out"); crashed = None
    except TypeError as x: e, crashed = None, str(x)
    check(crashed is None and e and e["event"] == "task set", f"A1 go way=west tiles=3 swim=out starts in water, no TypeError ({crashed or e['event']})")
    held = []
    run(L, B, 60, lambda i, B, L: (setattr(B, "wet", i < 12), held.append(sorted(k for k in B.held if isinstance(k, int)))))
    d = [x for x in ev(L, "done") if x["unit"] == "go"]
    swam = any(0x41 in h and 0x20 in h for h in held[:10])
    check(swam and d and B.xx / holds.TILE <= -3.0 + .5, f"A1 it swims out on the existing code (west + jump held while wet) and ends done at the bank ({d and d[0]['seen'][:70]})")
    # A2: preflight while wet. Water is not floor (0 lit): the swim to the bank is exempt from "walks past the light" only while wet.
    S = pre_state(wet=True, lit_ahead=0.0, src=dict(wet="fact"))
    F = preflight.check("go", dict(way="west", tiles=6, swim="out"), S)
    check(F[0]["verdict"] in ("go", "WARN"), f"A2 wet: go way=west tiles=6 swim=out passes preflight ({F[0]['verdict']} {F[0]['lock'] or ''})")
    S2 = pre_state(wet=True, lit_ahead=0.0, dark=.95, lit=0.0, src=dict(wet="fact"))
    F = preflight.check("go", dict(way="west", tiles=6, swim="out"), S2)
    check(F[0]["verdict"] in ("go", "WARN"), f"A2 wet and dark: the way out passes too (the dark guard's 5 s hatch opens for it) ({F[0]['verdict']} {F[0]['lock'] or ''})")
    for unit, t in (("go", dict(way="west", tiles=6)), ("explore", dict(way="east", tiles=60)), ("go", dict(way="east", tiles=40, dark="lake")), ("ride", dict(way="east"))):
        F = preflight.check(unit, t, S); r = [x for x in F if x["verdict"] != "go"]
        check(F[0]["verdict"] == "REFUSED" and any(x["lock"] == "in water" for x in r) and all(holds.WAY_OUT in str(x["clears"]) for x in r),
              f"A2 wet: {unit} {t}: REFUSED 'in water', and every finding names the way out ({r and r[0]['lock']}: {r and str(r[0]['clears'])[:80]})")
    D = pre_state(wet=False, lit_ahead=0.0, src=dict(wet="fact"))
    F = preflight.check("go", dict(way="west", tiles=6, swim="out"), D)
    check(F[0]["lock"] == "walks past the light", f"A2 dry: swim=out is an ordinary walk, the light rule holds ({F[0]['lock']})")
    # the loop's own refusal while wet names it too
    B = Walker(); B.wet = True; L = make_loop(B); L.set_task("explore", way="east", tiles=60); run(L, B, 5)
    no = [x for x in ev(L, "no outcome") if x["unit"] == "explore"]
    check(no and holds.WAY_OUT in no[0]["seen"], f"A2 the loop: explore in water is not started and says the way out ({no and no[0]['seen'][:90]})")
    # A3: the holding state back, started wet (the sheet's `wet -> hold`)
    B = Walker(); B.wet = False
    L = make_loop(B, dict(hold="back", safe="start", lines=[dict(when="wet", do="hold", why="water is not ground")]))
    L.T["go"].lights = False                                              # 23 Dec: a walk that lights its way leaves marks of its own nearer; here only the start is one
    L.set_task("go", way="east", tiles=8); run(L, B, 25)                  # 8 tiles out, the walk just done (before idle sends me back)
    xs = []; run(L, B, 80, lambda i, B, L: (setattr(B, "wet", i < 15), xs.append(B.xx / holds.TILE)))
    h = ev(L, "held")
    check(xs[0] - xs[14] >= 2.0, f"A3 while wet the hold already moves me toward the mark ({xs[0]:+.1f} -> {xs[14]:+.1f} tiles in the wet ticks)")
    check(h and abs(B.xx / holds.TILE) <= holds.Hold.AT and not L.frozen, f"A3 hold back started wet: swam and walked to the start, held ({h and h[0]['seen'][:80]})")
    # A3b (night session of 22 Dec, 19:14:28): a loop that STARTS in water does not mark that place safe
    B = Walker(); B.wet = True
    L = make_loop(B, dict(hold="back", safe="start", lines=[dict(when="wet", do="hold", why="water is not ground")])); run(L, B, 6)
    check(ev(L, "safe refused") and not ev(L, "safe place"), f"A3b a start in water is not a safe mark ({[e['event'] for e in L.events if 'safe' in e['event']]})")
    # A4: the rehearsal's own world (seed 9 of T1 in miniature): in a lake, the bank 4 tiles west
    R, S = sim(lake=(6, 12, 5), at=9.5)
    W = S["W"]; wet0 = bool(W.waist_wet() or W.head_under())
    g0 = S["W"].t; S, out = step(R, S, ["go way=west tiles=6"])
    e = S["last_res"][-1][1]; txt = str(e.get("seen") or e.get("why")) + " ".join(out)
    check(wet0 and e.get("event") == "NOT SENT" and holds.WAY_OUT in txt and S["W"].t == g0, f"A4 sim, in a lake: `go way=west tiles=6` NOT SENT (no game time in the water), the refusal names the way out")
    S, out = step(R, S, ["go way=west tiles=6 swim=out"], budget=25)
    e = S["last_res"][-1][1]; W = S["W"]
    check(e.get("event") == "done" and not (W.waist_wet() or W.head_under()), f"A4 sim: `go way=west tiles=6 swim=out` sent, done, dry ({e.get('event')}: {str(e.get('seen') or e.get('why'))[:90]})")


def test_a_shallow():
    # A5: feet deep (the look says "in it (head out)", the minimap's depth "feet"): the way out passes preflight too
    R, S = sim(lake=(6, 12, 1), at=9.5)
    W = S["W"]; feet = bool(W.in_water()) and not W.waist_wet()
    S, out = step(R, S, ["go way=west tiles=6 swim=out"], budget=25)
    e = S["last_res"][-1][1]
    Sp = pre_state(wet=True, wet_deep=False, lit_ahead=20.0, src=dict(wet="fact"))
    check(preflight.check("go", dict(way="east", tiles=6), Sp)[0]["verdict"] == "go", "A5 feet deep: a plain walk is not refused 'in water' (the loop's gate lets it start too)")
    check(feet and e.get("event") != "NOT SENT", f"A5 sim, feet deep: the way out is sent ({e.get('event')}: {str(e.get('seen') or e.get('why'))[:90]})")


def pond(west=0, lid=False, wall=0):
    """The pond of death 91 on paper: columns 10-25, 7 deep, walls up to `west` tiles over the water; me on its floor at x=11."""
    import world
    R, S = sim(lake=(10, 16, 7), at=11.5); W = S["W"]; f = W.prof[10] - 7
    for c in range(0, 10): W.solid[c - world.X0, :W.prof[10] + west - world.Y0] = True
    if lid: W.solid[10 - world.X0:13 - world.X0, f + 4 - world.Y0] = True                       # a lip over my head beside the west wall
    for i in range(30): W._step(1 / 60, 0, False, None)
    return R, S, W


def swim(R, S, W, way, budget=30.0):
    t0 = W.t; S, _ = step(R, S, [f"go way={way} tiles=30 swim=out"], budget=budget)
    e = S["last_res"][-1][1]; return str(e.get("seen") or e.get("why")), S["W"].t - t0, S


def test_a_pond():
    import world
    world.FILM_WATER = True
    try: _pond_checks()
    finally: world.FILM_WATER = False


def _pond_checks():
    # A6: the sim's water against the film (claude_87 709.5-711.3 s, 682.3-684.1 s): one jump a press, no rise while held on
    for press, want in ((9, 8.1), (.3, 6.1)):
        R, S, W = pond(); y0 = W.my; h = []
        for i in range(300): W._step(1 / 60, 0, i / 60 < press, None); h.append(W.my - y0)
        check(abs(max(h) - want) <= .6 and max(h[140:]) < .1, f"A6 water: a press of {press:g} s rises {max(h):.1f} tiles (film {want}), then nothing more")
    # A7: a wall no jump clears: said by name in good time, with breath left and fresh presses, not 40 s of a held key
    R, S, W = pond(west=9); txt, secs, S = swim(R, S, W, "west"); W = S["W"]
    check("NO WAY OUT west" in txt and "IN WATER" in txt and secs <= 11 and W.breath >= 11.5, f"A7 a wall 9 over the water: {txt[:230]} ({secs:.1f} s, breath {W.breath:.0f} of 23 s)")
    # A8: the other bank, level with the water: out
    txt, secs, S = swim(R, S, W, "east"); W = S["W"]
    check(not (W.in_water() or W.head_under()) and W.mx > 25 and W.life > 90, f"A8 then the other bank: out and dry at {W.mx:.1f} ({secs:.1f} s; {txt[:90]})")
    # A9: a lip over my head at a bank I can clear: steps back from under it, then out
    R, S, W = pond(lid=True); txt, secs, S = swim(R, S, W, "west"); W = S["W"]
    check(not (W.in_water() or W.head_under()) and W.mx < 10, f"A9 a lip over my head: a step back, then out at {W.mx:.1f} ({secs:.1f} s; {txt[:90]})")


def test_b():
    # B1 stand-in: an explore whose named stop came with no tile gained
    B = Walker(); B.wet = False; L = make_loop(B)
    L.set_task("explore", way="east", tiles=60); T = L.T["explore"]
    T.end = (True, T._say_end(L, L.task["before"], "water ahead at 1 tiles")); T.budget = 0.0
    run(L, B, 2)
    no = [x for x in ev(L, "no outcome") if x["unit"] == "explore"]
    check(no and "NO GAIN" in no[0]["seen"] and "water ahead at 1" in no[0]["seen"] and not [x for x in ev(L, "done") if x["unit"] == "explore"],
          f"B1 a named stop at +0 tiles is no outcome, 'NO GAIN' with the reason ({no and no[0]['seen'][:100]})")
    e = L.set_task("explore", way="east", tiles=60)
    rm = ev(L, "remark"); check(e["event"] == "task set" and len(rm) == 1 and "missed before" in rm[0]["why"], f"B1 the identical call goes, with the remark 'missed before' ({rm and rm[0]['why'][:70]})")
    L.found("water ahead: another way"); L.remarked.clear(); e = L.set_task("explore", way="east", tiles=60)
    check(e["event"] == "task set" and len(ev(L, "remark")) == 1, "B1 found(why) answers it: no remark")
    # B1c (23 Dec, 14:20:01): after a missed `go east` I walk back out of my tunnel: `go west` is set, one remark
    B = Walker(); B.wet = False; L = make_loop(B); L.missed.add('go {"tiles": 30, "way": "east"}'); e = L.set_task("go", way="west", tiles=25); L.set_task("go", way="west", tiles=20)
    rm = ev(L, "remark"); check(e["event"] == "task set" and not ev(L, "refused") and len(rm) == 1 and rm[0]["unit"] == "go" and "another target is the same unit" in rm[0]["why"], f"B1c go west after a missed go east: set, one remark ({rm and rm[0]['why'][:80]})")
    # B1b: a stop after a real gain is still done
    B = Walker(); L = make_loop(B); L.set_task("explore", way="east", tiles=60); T = L.T["explore"]; B.xx = 5 * holds.TILE
    T.end = (True, T._say_end(L, L.task["before"], "water ahead at 2 tiles")); T.budget = 0.0; run(L, B, 2)
    check([x for x in ev(L, "done") if x["unit"] == "explore"], "B1 a named stop after +5 tiles stays done")
    # B2 sim: water right ahead of spawn
    R, S = sim(lake=(3, 30, 4))
    S, out = step(R, S, ["explore way=east tiles=60"], budget=40)
    e = S["last_res"][-1][1]
    check(e.get("event") == "no outcome" and "NO GAIN" in str(e.get("seen")), f"B2 sim: lake 2 tiles ahead: explore ends no outcome, no gain ({str(e.get('seen'))[:110]})")
    S, out = step(R, S, ["explore way=east tiles=60"], budget=40)
    ns = [x for x in S["last_res"] if x[1].get("event") in ("NOT SENT", "refused")]; rm = [x for x in S["last_events"] if x["event"] == "remark" and x["unit"] == "explore"]
    check(not ns and len(rm) == 1 and "missed before" in rm[0]["why"], f"B2 sim: the identical call next step goes, with the remark 'missed before' ({rm and rm[0]['why'][:80]})")


def test_c():
    # C1 stand-in: a hit lengthens go's budget, and the loop says so (left = s from now)
    B = Walker(); B.wet = False; L = make_loop(B, orders={"hit": {"stances": [["guard", {}]]}})
    e = L.set_task("go", way="east", tiles=30)
    run(L, B, 20, lambda i, B, L: setattr(B, "life", 85.0) if i == 5 else None)
    tb = ev(L, "task budget")
    check(e.get("budget") and tb and tb[0]["left"] > e["budget"] - .5 - .1 and tb[0]["budget"] >= e["budget"] + holds.Go.BACK + holds.Go.FIGHT - .01,
          f"C1 'task set' says the budget ({e.get('budget')} s); a hit lengthens it and 'task budget' says by how much ({tb and tb[0]['budget']} s, {tb and tb[0]['left']} s left)")
    # C2 sim: a step budget shorter than go's own after a hit still ends with the task's own end event
    got = []
    for seed in range(4):
        R, S = sim(seed=seed, slimes=[4.0, 6.0])
        sl = [{"cmd": "set_orders", "orders": {"hit": {"stances": [["guard", {}]]}}}]
        S, out = step(R, S, ["go way=east tiles=30"], budget=8, extra=sl)
        hits = [x for x in S["last_events"] if x.get("event") == "hit"]
        e = S["last_res"][-1][1]
        got.append((seed, len(hits), e.get("event")))
    hit_runs = [g for g in got if g[1]]
    check(hit_runs and all(g[2] not in ("no end event", None) for g in got), f"C2 sim: go 30 with slimes ahead, step budget 8 s: every step has an end event (seed, hits, end): {got}")
    out = []
    import step as stepmod
    c = stepmod.commands(["go way=east tiles=30"], 20.0)
    fs = float(c[0][1][c[0][1].index("--for-seconds") + 1])
    check(fs >= 20 + 3 * (holds.Go.BACK + holds.Go.FIGHT), f"C3 step.py keeps the loop alive past three back-offs and stands per task (--for-seconds {fs:g})")


def test_d():
    w = loop.needs_said(["sight"])
    check("place item=torch" in w and w.startswith("needs a look: sight"), f"D2 the loop's remark names it too ({w[:100]})")
    R, S = sim(night=True)
    out = []; S = R.step(["tunnel way=east tiles=10"], first=[{"cmd": "tell", "name": "names", "value": dict(S["W"].bar())}], budget=10, say=out.append, S=S, think=0.0)
    ns = [x for x in S["last_res"] if x[1].get("event") in ("NOT SENT", "refused")]
    txt = " ".join(out)
    rm = [x for x in S["last_events"] if x["event"] == "remark" and x["unit"] == "tunnel"]
    check(not ns and [x for x in S["last_events"] if x["event"] == "task set" and x["unit"] == "tunnel"] and len(rm) == 1 and "needs a look" in rm[0]["why"] and "REMARK tunnel" in txt and "place item=torch" in txt,
          f"D3 sim at night, blind not told: the tunnel is set, one remark, printed with the cure; the body's dark guard refused {len(S['W'].refusals)} key(s); end {S['last_res'][-1][1].get('event')}: {str(S['last_res'][-1][1].get('seen'))[:80]}")


def obst_run(lake=None, wall=None, tiles=30, budget=30):
    """A sim walk east on flat ground with a lake (x, w, d) or a wall (x, h) ahead: -> (end event, the world after)."""
    import rehearse
    R, S = sim(lake=lake)
    if wall: rehearse.add_wall(S["W"], wall[0], wall[1], 2)
    S, out = step(R, S, [f"go way=east tiles={tiles} dark=\"a test walk to an obstacle\""], budget=budget)
    return S["last_res"][-1][1], S["W"], S


def test_e():
    # E (flight claude_66, 19:12:54): a walk that sees water ahead walks TO it and stands before it, dry; the outcome names it and
    # how far short; at least 1 tile gained is done (no lock); one rule for water and a wall
    e, W, S = obst_run(lake=(22, 30, 4))
    txt = str(e.get("seen") or e.get("why")); x = W.mx - W.spawn_x
    check(e.get("event") == "done" and "WATER" in txt and "short" in txt and 3 <= x and not (W.in_water() or W.waist_wet()),
          f"E1 sim: lake 21 tiles ahead, go 30: done, walked to it ({x:+.1f}, water at +22), dry, says WATER and how short ({e.get('event')}: {txt[:150]})")
    check(not S.get("missed_units") and not S.get("missed"), f"E1 the unit is not locked after it (missed: {S.get('missed')} {S.get('missed_units')})")
    e, W, S = obst_run(lake=(6, 30, 4))
    txt = str(e.get("seen") or e.get("why")); x = W.mx - W.spawn_x
    check("WATER" in txt and not (W.in_water() or W.waist_wet()) and (e.get("event") == "done") == (x >= holds.Go.GAIN_MIN) and ("NO GAIN" in txt) == (x < holds.Go.GAIN_MIN),
          f"E2 sim: lake 5 tiles ahead (inside KEEP; one witness needs two reads, I move meanwhile): dry, named, done only with >= 1 tile ({x:+.1f}; {e.get('event')}: {txt[:120]})")

    e, W, S = obst_run(lake=(16, 30, 4), tiles=5)
    check(e.get("event") == "done", f"E2b sim: water seen 15 tiles ahead, go 5: N reached before it binds, done ({e.get('event')}: {str(e.get('seen') or e.get('why'))[:110]})")

    # E3/E4 stand-in: the remembered scene shows a wall above my jump (the same rule as water, from the scene reading)
    import readers
    class Wb(Walker):
        at = 20.0
        def reading(self, name):
            if name == "scene":
                me = self.xx / holds.TILE
                return readers.Reading(name, {"ground": {d: (10 if me + d >= self.at else 0) for d in range(1, 9)}}, True, "stand-in", 0.0, None)
            return super().reading(name)
    B = Wb(); B.wet = False; L = make_loop(B); L.set_task("go", way="east", tiles=30); run(L, B, 120)
    end = [x for x in L.events if x["event"] in ("done", "no outcome") and x.get("unit") == "go"]
    check(end and end[0]["event"] == "done" and "WALL" in end[0]["seen"] and "short" in end[0]["seen"] and B.xx / holds.TILE < 20 and not L.missed,
          f"E3 a wall seen ahead at +20, go 30: walked to it, done, short, named, no lock (at {B.xx / holds.TILE:+.1f}; {end and end[0]['seen'][:130]})")
    B = Wb(); B.at = 2.0; B.wet = False; L = make_loop(B); L.set_task("go", way="east", tiles=30); run(L, B, 40)
    end = [x for x in L.events if x["event"] in ("done", "no outcome") and x.get("unit") == "go"]
    check(end and end[0]["event"] == "no outcome" and "NO GAIN" in end[0]["seen"] and "WALL" in end[0]["seen"],
          f"E4 a wall 2 tiles ahead (inside KEEP): no outcome, NO GAIN with the reason, as explore ({end and end[0]['seen'][:130]})")


def test_f():
    # F (flight claude_66, 19:19:49-19:20:14): an `until` with no sheet line turned true, the holding state replaced the go ("task set
    # hold", "done hold" at 19:19:53), no end event of go ever came, and step.py waited its whole 25 s. Replayed from the events log.
    import json, step as stepmod
    p = os.path.join(HERE, "runs", "20261222.events.jsonl")
    if not os.path.exists(p): check(True, "F skipped: no events log of 22 Dec here"); return
    rows = [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
    rows = [r for r in rows if 698 <= r.get("n", 0) <= 732]
    t_send = next(r["t"] for r in rows if r["event"] == "task set" and r.get("unit") == "go")
    st = dict(unit="go", deadline=t_send + 25.0); end = None
    for r in rows:
        if r["t"] < t_send or r["t"] > st["deadline"]: continue
        end = stepmod.follow([r], st, r["t"])
        if end: break
    hold_done = next(r["t"] for r in rows if r["event"] == "done" and r.get("unit") == "hold")
    check(end and end["t"] <= hold_done + .01 and "replaced" in str(end.get("step_end", "")),
          f"F1 the step ends when the task it waits for was replaced and its replacement ended, and says which "
          f"({end and end['event']} {end and end.get('unit')} at +{(end['t'] - t_send) if end else -1:.1f} s; {end and end.get('step_end')})")
    # F2 a plain end and a freeze still end it, saying which
    st = dict(unit="go", deadline=100.0)
    e1 = stepmod.follow([dict(event="task set", unit="go", t=1, budget=5), dict(event="done", unit="go", t=4)], st, 4)
    e2 = stepmod.follow([dict(event="task set", unit="go", t=1, budget=5), dict(event="frozen", why="hits", t=3)], dict(unit="go", deadline=100.0), 3)
    check(e1 and e1.get("step_end", "").startswith("ended") and e2 and e2.get("step_end", "").startswith("frozen"), f"F2 ended / frozen said ({e1 and e1.get('step_end')}; {e2 and e2.get('step_end')})")


def test_g():
    # G (flight claude_66, 19:13:50): preflight said GO for a walk from a dry picture 48 s old; I had moved into the lake since.
    # Stand-in: that dry picture (19:12:58), then a logged move 20 s later; the call 52 s after the picture.
    import json, time as _t
    pic = os.path.join(HERE, "runs", "20261222_191258_look.png")
    if not os.path.exists(pic): check(True, "G skipped: the picture of 22 Dec 19:12:58 is not here"); return
    t0 = preflight.pic_time(pic); tmp = tempfile.mkdtemp(); day = _t.strftime("%Y%m%d", _t.localtime(t0))
    with open(os.path.join(tmp, f"{day}.events.jsonl"), "w", encoding="utf-8") as f:
        f.write(json.dumps(dict(n=1, wall="19:13:18", t=t0 + 20, event="task set", unit="go")) + "\n")
        f.write(json.dumps(dict(n=2, wall="19:13:22", t=t0 + 24, event="done", unit="go")) + "\n")
    np_, isn = preflight.newest_picture, preflight.inputs_since
    preflight.newest_picture = lambda before=None, folder=None: pic
    preflight.inputs_since = lambda a, b, runs=None: isn(a, b, runs=tmp)
    try:
        S = preflight.state(dict(now=t0 + 52, told_blind=1, told_names=1, missed="", lock=0, alarm=""))
        S["alarm"] = None; F = preflight.check("go", dict(way="east", tiles=10), S)
        check(S.get("wet") is None and "moved since" in str(S["src"].get("wet")) and any(x["lock"] == "moved since the picture" and "look" in x["clears"] for x in F),
              f"G1 a logged move after the picture: wet/light/floor unknown, the call WARNs with the cure (wet {S.get('wet')}; {F[0]['verdict']} {F[0]['lock']})")
        S = preflight.state(dict(now=t0 + 15, told_blind=1, told_names=1, missed="", lock=0, alarm=""))
        check(S.get("moved") is None and S.get("wet") is not None, f"G2 no input since the picture: its facts stand (wet {S.get('wet')})")
    finally: preflight.newest_picture, preflight.inputs_since = np_, isn


def test_h():
    # H (flight claude_66, 19:28): a torch and two roof blocks; 'a unit goes last' (step.before) exists so that no walk comes after a
    # unit aimed from the look. Units in a row at the END are consistent with it; a loop task after a unit is not.
    import step as stepmod, contextlib as cl
    def said(tasks):
        out = []
        with cl.redirect_stdout(io.StringIO()): stepmod.before(tasks, say=out.append)
        return " ".join(out)
    a = said(["place item=torch at=beside", "use item=dirt dx=-0.5 dy=-2", "use item=dirt dx=0.5 dy=-2"])
    b = said(["use item=dirt dx=-0.5 dy=-2", "place item=torch at=beside"])
    check("a unit goes last" not in a and "a unit goes last" in b, "H1 place, use, use in one step passes 'a unit goes last'; use then place does not")


# ---- 22 Dec night, the ocean quiz (claude_67, 21:23-21:41): a long travel walk keeps its momentum.
def keys_after(rows, i0, n):
    """The legs' keys held in the n ticks from tick i0: list of sets of key codes."""
    return rows[i0:i0 + n]


def hit_walk(knock=None, enemy=None, n=60, hit_at=10):
    """A Walker going east 40 with the guard; a hit at tick hit_at; body.knock (the side I was THROWN) and the enemy reading told."""
    import readers
    class Wh(Walker):
        def knock(self, t, span=.4): return knock
        def reading(self, name):
            if name == "enemy" and enemy: return readers.Reading(name, [dict(side=enemy)], True, "stand-in", 0.0, None)
            return super().reading(name)
    B = Wh(); B.wet = False; L = make_loop(B, orders={"hit": {"stances": [["guard", {}]]}}); L.set_task("go", way="east", tiles=40); held = []
    def each(i, B, L):
        if i == hit_at: B.life = 86.0
        held.append(set(k for k in B.held if isinstance(k, int)))
    run(L, B, n, each)
    return L, B, held


def test_i():
    # I1 (walk 4, 21:36:24-21:37:00: six hits, about 22 s of 36 standing; 4 of the 6 hits came while I stood or backed off): a hit
    # whose side is not known to be ahead (no knock read, no enemy reading: the dark) does not stop the walk: the way key stays
    # down, no back-off, a hop over what touched me.
    from sheet_test import R, L_, J
    L, B, held = hit_walk(knock=None, n=140)
    after = held[11:31]
    back = sum(L_ in h for h in after); on = sum(R in h for h in after); hop = any(J in h for h in after[:6])
    check(back == 0 and on >= 18 and hop, f"I1 a hit from an unknown side while walking: no back-off ({back} ticks west), the way key held {on} of 20 ticks after it, a hop ({hop})")
    end = [x for x in L.events if x["event"] in ("done", "no outcome") and x.get("unit") == "go"]
    check(end and "ran on" in end[0]["seen"], f"I1 the outcome says the walk ran on after the hit ({end and end[0]['seen'][:120]})")
    # I2 from behind (thrown forward, east): the same, as before
    L, B, held = hit_walk(knock="east")
    check(sum(L_ in h for h in held[11:31]) == 0 and sum(R in h for h in held[11:31]) >= 18, "I2 a hit from behind (thrown forward): ran on (before: no back-off, but the 15 s stand)")
    # I3 the harm AHEAD (thrown back west = the blow came from the east, my way): unchanged, the old back-off and stand (fights: the sheet)
    L, B, held = hit_walk(knock="west")
    check(sum(L_ in h for h in held[11:20]) >= 3 and sum(R in h for h in held[20:40]) == 0, f"I3 the harm ahead (thrown back): backs off and stands as before ({sum(L_ in h for h in held[11:20])} ticks west)")
    L, B, held = hit_walk(knock=None, enemy="east")
    check(sum(L_ in h for h in held[11:20]) >= 3, "I3 the harm ahead by the enemy reading: backs off as before")


def scene_walker(ground, tiles=30, n=120, per_tick=.4):
    """A Walker going east with a remembered scene that shows `ground` (dx -> height) ahead of me wherever I stand."""
    import readers
    class Ws(Walker):
        def step(self):                                                 # per_tick tiles a tick on the way key (Walker: .4 = 4 tiles/s)
            if R in self.held: self.xx += (per_tick - .4) * holds.TILE
            super().step()
        def reading(self, name):
            if name == "scene":
                gr = ground(round(self.xx / holds.TILE)) if callable(ground) else dict(ground)       # callable: the ground where I stand now
                return readers.Reading(name, {"ground": gr, "things": []}, True, "stand-in", 0.0, None)
            return super().reading(name)
    from sheet_test import J, R
    B = Ws(); B.wet = False; L = make_loop(B); L.set_task("go", way="east", tiles=tiles); jumps = []
    run(L, B, n, lambda i, B, L: jumps.append(J in B.held))
    end = [x for x in L.events if x["event"] in ("done", "no outcome") and x.get("unit") == "go"]
    return L, B, end, jumps


def test_j():
    # J1 (walk 2, 21:26:31: ended "a DROP ... the view shows '-6'" on a walkable slope): a drop whose floor is in the picture is
    # harmless when it is shallower than the game's free fall (25 tiles, wiki Fall_damage): not a stop.
    g = {d: (0 if d < 3 else -7) for d in range(-9, 10)}
    L, B, end, _ = scene_walker(g)
    check(end and end[0]["event"] == "done" and "PIT" not in end[0]["seen"] and B.xx / holds.TILE >= 30,
          f"J1 a drop of 7 with its floor in the picture: walked on, done at 30 ({end and end[0]['seen'][:110]})")
    # J2 no floor in the picture ('-9'), no far lip in view: the stop stays (the player's rule: no drop unless the floor is seen)
    g = {d: (0 if d < 3 else -9) for d in range(-9, 10)}
    L, B, end, _ = scene_walker(g)
    check(end and "PIT" in end[0]["seen"] and B.xx / holds.TILE < 3, f"J2 no floor in the picture, no far lip: stops before it, as before ({end and end[0]['seen'][:110]})")
    # J3 a gap of 3 with no floor and the far lip in view, at a run: jumped (the player: jump over it at a run), not a stop
    g = lambda me: {d: (-9 if 12 <= me + d <= 14 else 0) for d in range(-9, 10)}     # a gap at +12..+14; 10 tiles/s: the jump reaches about 9
    L, B, end, jumps = scene_walker(g, per_tick=1.0)
    check(end and "PIT" not in end[0]["seen"] and any(jumps[8:]) and "gap" in end[0]["seen"],
          f"J3 a 3-wide gap with its far lip in view, at a run: jumped, no stop ({end and end[0]['seen'][:120]})")


def test_k():
    # K (the pond at 21:27:17, about 20 wide and 6 deep, its far bank in view): cross= is the caller's choice, logged; the crossing
    # walks the bottom with the breath meter as its guard and goes on on the far bank. The wet gate holds for every walk without it.
    import rehearse
    R, S = sim(lake=(20, 15, 4))
    S, out = step(R, S, ['go way=east tiles=60 cross="a test pond, far bank in view" dark="a test walk"'], budget=60)
    e = S["last_res"][-1][1]; W = S["W"]; txt = str(e.get("seen") or e.get("why"))
    check(e.get("event") == "done" and W.mx - W.spawn_x >= 59 and "crossed" in txt and W.life > 0 and not W.waist_wet(),
          f"K1 cross=: a 15-wide pond crossed, the walk went on to 60, dry ({W.mx - W.spawn_x:+.1f}; {e.get('event')}: {txt[:140]})")
    # K2 without cross= the same pond stops the walk before the feet are wet, and the outcome names the far bank and the choice
    R, S = sim(lake=(20, 15, 4))
    S, out = step(R, S, ['go way=east tiles=60 dark="a test walk"'], budget=60)
    e = S["last_res"][-1][1]; W = S["W"]; txt = str(e.get("seen") or e.get("why"))
    check("WATER" in txt and W.mx - W.spawn_x < 20 and not W.waist_wet() and "far bank" in txt and "cross=" in txt,
          f"K2 no cross=: stopped dry before it; the outcome says the far bank is in view and how to choose the crossing ({txt[:160]})")
    # K3 cross= but wider than the breath allows (knowledge/travel.json cross_max_w): not entered, said why
    R, S = sim(lake=(20, 50, 4))
    S, out = step(R, S, ['go way=east tiles=100 cross="a test lake" dark="a test walk"'], budget=60)
    e = S["last_res"][-1][1]; W = S["W"]; txt = str(e.get("seen") or e.get("why"))
    check("WATER" in txt and W.mx - W.spawn_x < 20 and not W.waist_wet() and "not crossed" in txt,
          f"K3 cross= over a 50-wide lake: not entered, says why ({txt[:160]})")
    # K4 the breath guard: under water with the bubbles at half and not out: back by the bank I came from (stand-in)
    import readers
    from sheet_test import R as RK, L_
    class Wu(Walker):
        bub = 10
        def __init__(self, **kw):
            super().__init__(**kw)
            self.view = lambda: dict(t=self.now(), x=self.xx, E=[0] * 9, W=[0] * 9, mm={"E": [("water" if 4 <= self.xx / holds.TILE + i + 1 <= 12 else 0) for i in range(40)], "W": [0] * 40})
        def reading(self, name):
            if name == "water": return readers.Reading(name, {"under": self.xx / holds.TILE > 3, "bubbles": self.bub}, True, "stand-in", 0.0, None)
            return super().reading(name)
    B = Wu(); B.wet = False; L = make_loop(B); L.set_task("go", way="east", tiles=40, cross="a stand-in pond"); held = []
    def each(i, B, L):
        B.wet = B.xx / holds.TILE > 3
        if B.xx / holds.TILE > 3: B.bub = max(0, 10 - (i - 8) // 3)
        held.append(set(k for k in B.held if isinstance(k, int)))
    run(L, B, 60, each)
    turned = next((i for i, h in enumerate(held) if L_ in h), None)
    check(turned is not None and all(RK not in h for h in held[turned:turned + 5]), f"K4 the bubbles fell to half under water: turned back west (tick {turned})")


class _Spy:
    """The sim body's step, watched: where it was stopped dead on the ground with the key held, and when it passed +110 (picklable)."""
    def __init__(self, W): self.W, self.orig, self.blocks, self.t110 = W, W._step, [], []
    def __call__(self, dt, way, jump, dig):
        W = self.W; v0, a0 = abs(W.vx), W.air; self.orig(dt, way, jump, dig)
        if W.mx - W.spawn_x >= 110 and not self.t110: self.t110.append(W.t)
        if v0 > 3 and W.vx == 0 and not a0: self.blocks.append(round(W.mx - W.spawn_x, 1))


def rise_walk(rises, tiles=120, off=False):
    """A sim walk east on flat ground over rises [(tiles from the start, height)], each 200 long: -> (outcome text, tiles where the
    body was stopped dead with the key held, s to +110 tiles, the world). off=True: the eyes do not see rises (Go._rise -> None)."""
    import rehearse
    R, S = sim(); W = S["W"]; W.scene_on = True
    for x, h in rises: rehearse.add_ledge(W, int(W.spawn_x) + x, h, 200)
    spy = W._step = _Spy(W); blocks, t110 = spy.blocks, spy.t110
    keep = holds.Go._rise
    if off: holds.Go._rise = lambda *a: None
    try: S, out = step(R, S, [f'go way=east tiles={tiles} dark="a test walk over rises"'], budget=40)
    finally: holds.Go._rise = keep
    e = S["last_res"][-1][1]
    return str(e.get("seen") or e.get("why")), blocks, (t110 or [99.0])[0], W


def test_l():
    # L (the quiz's walk 2, claude_67 160.3 s and 167.3 s: stopped dead against a rise with the key held, ~1 s to speed again): a rise
    # of 2-4 seen ahead is jumped before the body meets it, timed from my speed; the outcome counts jumps before and after a block.
    _, _, t_flat, _ = rise_walk([])
    txt, blocks, t, W = rise_walk([(30, 2), (60, 3), (90, 4)])
    check(not blocks and t <= t_flat + .15 and "3 jump(s) before the rise, 0 after being blocked" in txt,
          f"L1 rises of 2, 3 and 4 at a run: never stopped dead ({blocks}), +110 in {t:.2f} s against {t_flat:.2f} flat ({txt[-90:]})")
    txt, blocks, t, W = rise_walk([(30, 1)])
    check(not blocks and t <= t_flat + .05 and "jump(s) before the rise" not in txt and " 0 jumps" in txt,
          f"L2 a step of 1: the game walks it, no jump, no speed lost ({t:.2f} s; {txt[-60:]})")
    txt, blocks, t, W = rise_walk([(30, 3)], off=True)
    check(len(blocks) == 1 and "0 jump(s) before the rise, 1 after being blocked" in txt and t > t_flat + .5,
          f"L3 the eyes miss it: blocked, the fallback jump, counted as such, the cost shown ({t - t_flat:+.2f} s; {txt[-60:]})")
    # L4 what the eyes may jump at (Go._rise on the view's codes, no scene): dark before it, a stair of ones, above my jump = no jump
    class B_:
        def __init__(self, E): self.E = E
        def view(self): return dict(t=0.0, x=0.0, E=self.E, W=[0] * 9)
    class L_:
        def __init__(self, E): self.body = B_(E)
    g = holds.Go(); g.way = "east"
    got = {k: g._rise(L_(E), None, 1, 0.0) for k, E in
           (("lit 3", [0, 0, 3, 3, 3]), ("dark first", [0, "dark", 3, 3]), ("stair", [0, 1, 2, 3, 4]), ("over the jump", [0, 0, 7, 7]),
            ("drop first", [0, "drop", 3]), ("from a dip", [0, -2, 0, 0]))}
    check(got["lit 3"] == (2.5, 3) and all(got[k] is None for k in ("dark first", "stair", "over the jump", "drop first")) and got["from a dip"] == (2.5, 2),
          f"L4 a lit rise of 3 is seen 2.5 tiles ahead; none past the dark or a drop, none for a stair or above my jump ({got})")


def _never(W, cell): return cell[0] >= 32                       # nothing takes from column 32 on (picklable, as _Spy)
def _some(W, cell):                                             # every 9th click is not taken
    W.n_try = getattr(W, "n_try", 0) + 1; return W.n_try % 9 == 0


def bridge_run(cmd="bridge way=east", lake=(20, 45, 10), at=13, blocks=300, reach=(5, 3.5), fail=None, orders=None):
    """`cmd` from x=at beside a lake (x, w, d) wider than the view, `blocks` carried: -> (event, text, the world)."""
    R, S = sim(lake=lake); W = S["W"]; W.mx = float(at); W.my = W.floor(W.mx, 45.0); W.y0 = W.top_y = W.my
    W.carry["dirt"], W.block_reach, W.fail_place = blocks, reach, fail
    S, out = step(R, S, [cmd], budget=250)
    e = S["last_res"][-1][1]; return e.get("event"), str(e.get("seen") or e.get("why")), S["W"]


def test_m():
    # M (23 Dec, the desert lake 42 wide that stopped the long walk): a floor over water, laid by outcome (holds.Bridge)
    ev_, txt, W = bridge_run()
    check(ev_ == "done" and "far bank reached" in txt and W.mx > 65 and not W.waist_wet() and W.breath_min >= 23 and 300 - W.carry["dirt"] <= 47,
          f"M1 a lake 45 wide, reach 5: over it dry, the row one tile high ({300 - W.carry['dirt']} blocks; {txt[:170]})")
    ev_, txt, W = bridge_run(reach=(18.5, 16.5))
    check(ev_ == "done" and "reach 18.5" in txt and " 6 stand(s)" in txt, f"M2 the Journey reach is found by outcome: fewer stands ({txt[:170]})")
    ev_, txt, W = bridge_run("bridge way=west", lake=(-60, 45, 10), at=-9)
    check(ev_ == "done" and W.mx < -60 and not W.waist_wet(), f"M3 the same to the west ({txt[:120]})")
    ev_, txt, W = bridge_run(fail=_some)
    check(ev_ == "done" and " 0 miss" not in txt, f"M4 clicks not taken now and then: laid again, counted, over ({txt[:150]})")
    ev_, txt, W = bridge_run(fail=_never)
    check(ev_ == "no outcome" and txt.startswith("NOT PLACED") and "changes 0" in txt and not W.waist_wet() and W.mx < 32,
          f"M5 nothing takes any more: NOT PLACED after two, with what the picture showed, standing dry on the row ({txt[:200]})")
    ev_, txt, W = bridge_run("bridge way=east have=20", blocks=20)
    check(ev_ == "no outcome" and txt.startswith("OUT OF BLOCKS") and W.carry["dirt"] == 0 and "still open" in txt and not W.waist_wet(), f"M6 OUT OF BLOCKS, how much is still open ({txt[:230]})")
    ev_, txt, W = bridge_run("bridge way=east have=20", lake=(20, 30, 10), blocks=20)
    check(ev_ == "no outcome" and txt.startswith("NOT ENOUGH BLOCKS") and W.carry["dirt"] == 20 and abs(W.mx - 13) < .1, f"M7 far bank in view, too few told: refused before a key ({txt[:160]})")
    # M7b (23 Dec, film claude_87): a ledge at the waterline: the minimap's "waist" with my height unchanged is no fall; lower, it is
    B = Walker(); B.wet = True; L = make_loop(B); b = holds.Bridge(); b.front, b._wq, b.wet_run, b.y0 = None, None, 5, B.y(); same = b._fell(L, 1.0)
    b.y0 -= 3.0; b._wq = None
    check(same is False and b._fell(L, 1.1) is True, "M7b wet by the minimap at the height I began: not fallen in; 3 tiles lower: fallen in")
    ev_, txt, W = bridge_run(blocks=0)
    check(ev_ == "no outcome" and txt.startswith("NO BLOCKS") and abs(W.mx - 13) < .1, f"M8 nothing placeable on the bar: no key ({txt[:110]})")
    # M9 the store decides what is laid: no name in the code
    got = {n: holds.placeable(n)[0] for n in ("Dirt Block", "Wood Platform", "Sand Block", "Iron Ore", "Torch", "Palm Wood Sword", "Dirt Wall", "Thing")}
    check(got == {"Dirt Block": "place", "Wood Platform": "place", "Sand Block": None, "Iron Ore": "keep", "Torch": None, "Palm Wood Sword": None, "Dirt Wall": None, "Thing": None},
          f"M9 knowledge/placeables.json: blocks and platforms are laid, sand falls, ores are kept, a tool is no floor ({got})")
    # M10 a go's two waters end by different words, and the ocean sheet answers each with its own line (events 114-127: 4 refusals in .4 s)
    import json, goalrec
    sh = goalrec.parse_sheet(json.load(open(os.path.join(HERE, "plans", "quiz_ocean_sheet.json"), encoding="utf-8"))["sheet"]); L = loop.Loop.__new__(loop.Loop); L.sheet = sh
    said = {}
    for w in (15, 38, 50):
        R, S = sim(lake=(14, w, 4))
        S, out = step(R, S, ['go way=east tiles=100 dark="a test walk"' + (' cross="a test"' if w > 15 else "")], budget=60)
        e = S["last_res"][-1][1]; t = str(e.get("seen")); l = L._line_ended("go", f"{e.get('event')} {t}"); said[w] = l and l["when"]
    check(said[15] == "ended go: water far bank" and said[50] == "ended go: water bridge-it", f"M10 walkable water -> the crossing line, too wide or no far bank -> the bridge line ({said})")


def test_r():
    """R (23 Dec, the user: platforms, not solid blocks): the ladder beside me (a platform does not take in my own tile: live 23 Dec), and the row over water, on platforms."""
    def ladder(cmd, platforms=40, fail=None, roof=None):
        import world
        R, S = sim(); W = S["W"]; W.carry["platform"], W.block_reach, W.fail_place = platforms, (5, 3.5), fail; y = W.my
        if roof: W.solid[:, int(y) + roof - world.Y0] = True
        S, out = step(R, S, [cmd], budget=60); e = S["last_res"][-1][1]; return e.get("event"), str(e.get("seen") or e.get("why")), W.my - y, W
    e, t, up, W = ladder('ladder up=12 item="Wood Platform"')
    check(e == "done" and t.startswith("LADDER: standing 15 tiles up") and up == 15 and W.carry["platform"] <= 10, f"R1 12 asked: three whole rounds beside me, 15 up ({up}, {t}, {W.carry['platform']} left)")
    e, t, up, W = ladder('ladder up=12 item=platform', fail=_high)
    check(e == "no outcome" and 0 <= up <= 7 and "of 12" in t and "seen" in t, f"R2 the ones over 7 did not take (a short column: the leaning jump can come down beside it): ended, the rise asked and seen ({up}, {t})")
    e, t, up, W = ladder('ladder up=10 item=platform', roof=6)
    check(e == "no outcome" and 2 <= up <= 3 and "seen" in t, f"R3 a roof 6 over the floor: ended under it ({up}, {t})")
    e, t, up, W = ladder('ladder up=5 item=dirt'); e2, t2, up2, W2 = ladder('ladder up=5 item="Wood Platform"', platforms=0)
    check(e != "done" and e2 != "done" and up == up2 == 0 and not W.plat, f"R4 no platform named, none on the bar: no key ({t} | {t2})")
    R, S = sim(lake=(20, 45, 10)); W = S["W"]; W.mx = 13.0; W.my = W.floor(W.mx, 45.0); W.y0 = W.top_y = W.my; W.carry.update(dirt=9, platform=300); W.block_reach = (5, 3.5)
    S, out = step(R, S, ['bridge way=east item="Wood Platform"'], budget=250); W = S["W"]; e = S["last_res"][-1][1]
    check(e["event"] == "done" and W.mx > 65 and W.carry["dirt"] == 9 and len(W.plat) >= 45 and not W.waist_wet(), f"R5 bridge item=\"Wood Platform\": over the lake dry on {len(W.plat)} platforms ({str(e.get('seen'))[:120]})")
    class B: grab = staticmethod(lambda b: pic[int(b[1]):int(b[3]), int(b[0]):int(b[2])])
    import numpy as np, types, units
    pic = np.zeros((1080, 1920, 3), np.uint8); a = holds.tile_patch(types.SimpleNamespace(body=B), (2, -1)); top = int(round(units.FEET)); pic[top:top + 5] = 90
    check(units.change(a, holds.tile_patch(types.SimpleNamespace(body=B), (2, -1))) > holds.CHANGED, "R6 a platform, only the top 5 px of its tile, reads as laid")


def _high(W, cell): return cell[1] >= W.y0 + 7


def land_run(build, at, tasks, budget=200):
    """tasks (one or more lines) from x=at on flat ground changed by build(rehearse, W), 300 blocks, the usual reach: -> (event, text, world)."""
    import rehearse
    R, S = sim(); W = S["W"]; build(rehearse, W); W.mx = float(at); W.my = W.floor(W.mx, 45.0); W.y0 = W.top_y = W.my
    W.scene_on = True; W.carry["dirt"], W.block_reach = 300, (5, 3.5)
    S, out = step(R, S, tasks if isinstance(tasks, list) else [tasks], budget=budget)
    e = S["last_res"][-1][1]; return e.get("event"), str(e.get("seen") or e.get("why")), S["W"]


def _cave_under_lip(R, W):                                      # a lip 9 high from +30, a cave mouth 4 high under it
    import world
    R.add_wall(W, 30, 9, 60)
    for c in range(30, 60): W.solid[c - world.X0, -world.Y0:4 - world.Y0] = False
    W._top = None


def _low(w, d=6, wet=0, x=20):
    """The ground d lower from x on for w columns, the lowest `wet` rows of it under water: a hill's edge with a far side below me."""
    def build(R, W):
        import world
        f = W.prof[x]; R.add_pit(W, x, d, w); W.wet[x - world.X0:x + w - world.X0, f - d - world.Y0:f - d + wet - world.Y0] = True
        for c in range(x, x + w): W.prof[c] = W.surface[c] = f - d
        W._top = None
    return build


def test_p():
    # P (23 Dec, film claude_88 16:54-16:58: three bridges, none finished): the floor's end is found by the bridge, the row is never walked off
    keep = holds.far_bank; lie = lambda v, way, moved=0.0: (lambda f: f and (f[0], 4, True))(keep(v, way, moved))
    for name, fb in (("read right", keep), ("read 4 wide", lie)):
        holds.far_bank = fb
        try: ev_, txt, W = land_run(_low(80, 6, 3), 18, "bridge way=east tiles=16")
        finally: holds.far_bank = keep
        check(ev_ == "done" and txt.startswith("WALKWAY LAID") and W.my == 0 and 33 < W.mx <= 36.5 and W.carry["dirt"] == 284, f"P1 a lake 3 under a hill's edge, its far bank out of reach below ({name}): 16 level blocks, standing at their end, x {W.mx:.1f} ({txt[:150]})")
    for at in (4, 8, 12, 15):
        ev_, txt, W = land_run(_low(80), at, "bridge way=east tiles=10")
        want = at >= 12                                         # farther than the near eyes' 9 columns and the ground line's hole: nothing to bridge from there
        check((ev_ == "done" and "WALKWAY LAID" in txt and W.my == 0 and 27 < W.mx <= 30.5) or (not want and "nothing to bridge" in txt), f"P2 {20 - at} tiles before the floor's end, a floor 6 lower: walks to it, lays 10 ({ev_}: {txt[:130]})")
    def old(R, W):
        import world
        _low(80, 6, 3)(R, W); W.solid[20 - world.X0:25 - world.X0, -1 - world.Y0] = True; W._top = None
    ev_, txt, W = land_run(old, 17, "bridge way=east tiles=10")
    check(ev_ == "done" and "WALKWAY LAID" in txt and W.my == 0 and 32 < W.mx <= 35.5, f"P3 five blocks of an older row are there: goes on from their end, x {W.mx:.1f} ({txt[:150]})")
    ev_, txt, W = land_run(_low(12, 6), 16, "bridge way=east tiles=40")
    check(ev_ == "done" and "far side reached" in txt and W.my == 0 and W.mx > 32 and 300 - W.carry["dirt"] <= 13, f"P4 a level far side 12 on: over it, then no more blocks ({300 - W.carry['dirt']} laid; {txt[:110]})")
    ev_, txt, W = land_run(lambda R, W: None, 0, "bridge way=east tiles=10")
    check(ev_ == "no outcome" and "nothing to bridge" in txt and W.carry["dirt"] == 300, f"P5 level ground: nothing laid ({txt[:80]})")
    # P6 the film's own frames: the floor's end as the eyes read it, and no far side past the five blocks over the lake
    import numpy as np, view; from PIL import Image; got = {}
    for k in ("16543146", "16553846", "16581640"):
        v = view.from_picture(np.asarray(Image.open(os.path.join(HERE, "runs", f"claude88_{k}_look.png")).convert("RGB").resize((1920, 1080))), 0.0, 0.0)
        B = Walker(); B.view = lambda v=v: v; L = make_loop(B); b = holds.Bridge(); b.way, b.sd, b.line, b.front = "west", -1, None, 6.0; b._profile(L, 0.0); got[k] = (b._edge(L), b._lands(L), b._lands(L, 2))
    check(7 <= (got["16543146"][0] or 0) <= 10 and got["16553846"] == (7, False, False) and (got["16581640"][0] or 99) >= 10, f"P6 (floor's end, far side past 6 tiles) on three frames: by eye 7-8, 6-7, 11-12 ({got})")


def test_n():
    # N (23 Dec, two live blockers): a floor over a hole with no floor in view, a stair up a lip higher than my jump
    for w in (9, 30):
        ev_, txt, W = land_run(lambda R, W, w=w: R.add_pit(W, 20, 31, w), 13, "bridge way=east")
        check(ev_ == "done" and "far side reached" in txt and W.mx > 20 + w and W.my == 0 and W.life == 100, f"Q1 a chasm {w} wide, 31 deep: bridged, no fall ({txt[:130]})")
    ev_, txt, W = land_run(lambda R, W: R.add_pit(W, 20, 31, 9), 5, 'go way=east tiles=60 dark="a test"')
    check("PIT" in txt and "bridge-it" in txt and W.my == 0, f"Q2 a walk stops at it and says bridge-it ({txt[60:260]})")
    for at in (18, 20, 20.3, 22.7, 25, 27.5, 29):
        ev_, txt, W = land_run(lambda R, W: R.add_wall(W, 30, 9, 60), at, "bridge way=east rise=1")
        check(ev_ == "done" and "top reached" in txt and W.my == 9 and W.mx > 30 and W.life == 100, f"Q3 a lip 9 high, {30 - at} tiles ahead: a stair, on top ({txt[:170]})")
    ev_, txt, W = land_run(_cave_under_lip, 10, ['go way=east tiles=60 dark="a test"', 'bridge way=east rise=1 dark="back out"'])
    check(ev_ == "done" and "top reached" in txt and W.my == 9, f"Q4 a walk that went in under the lip: back to the open sky, the stair, on top ({txt[:170]})")
    ev_, txt, W = land_run(lambda R, W: None, 0, "bridge way=east rise=1")
    check(ev_ == "no outcome" and "NO LIP" in txt and W.carry["dirt"] == 300, f"Q5 no lip: says so, nothing laid ({txt[:80]})")
    import json, goalrec
    sh = goalrec.parse_sheet(json.load(open(os.path.join(HERE, "plans", "quiz_ocean_sheet.json"), encoding="utf-8"))["sheet"]); L = loop.Loop.__new__(loop.Loop); L.sheet = sh
    T = {"done; ended: a PIT deeper than 6 about 0 tiles ahead (9 or more wide: bridge-it (task bridge))": "ended go: pit bridge-it", "done; ended: a PIT about 0 tiles ahead (3 wide)": "ended go: pit",
         "done; ended: LEFT THE SURFACE: under a roof, open sky 10 tiles back west": "ended go: left the surface",
         "done; ended: ROOF AHEAD about 9 tiles ahead (a cave mouth or a deep overhang: 5 columns of open way with rock over them, two readings; my way is over it): stopped 8 tiles before it. Not ground: the caller decides (bridge, go round, another way)": "ended go: roof ahead"}
    got = {k: (L._line_ended("go", k) or {}).get("when") for k in T}; check(got == T, f"N6 each ending meets its own line ({list(got.values())})")


if __name__ == "__main__":
    for t in (test_a, test_a_shallow, test_a_pond, test_b, test_c, test_d, test_e, test_f, test_g, test_h, test_i, test_j, test_k, test_l, test_m, test_n, test_p, test_r):
        try: t()
        except Exception as x:
            import traceback; traceback.print_exc(); check(False, f"{t.__name__} raised {type(x).__name__}: {x}")
    print("travel_test: " + ("ALL OK" if OK[0] else "SOMETHING IS WRONG")); sys.exit(0 if OK[0] else 1)
