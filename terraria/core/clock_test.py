"""core/clock_test.py   My own interlocks under a running clock (the sea quiz of 23 Dec 09:50-10:10, deaths 89 and 90), offline.

    clock_test.py            all;  clock_test.py N ...  only those
    clock_test.py stub ...   (used by 1) live.py's real main on a paper body: no game, no key, no window touched

The four situations, each on the REAL code: step.run -> live.main loop -> live.run_loop -> loop.Loop with core/holds.py; only the body, the
window calls and the picture are paper. No game, no key.
1 step.py: the loop does not start (a FAIL in its checklist; a locked first task; nothing to do)   -> the reason is printed, at once
2 the goal's pace check, by look and by its own measure, at the start and in the run                -> 0 s frozen, no refusal; behind + change goes on
3 a run with nothing to do while my reads say not safe; the respawn under the clock                 -> never standing; the last task goes on
4 the sheet's intake                                                                               -> every event with no line, with its default
5 the time from the raise to the first task's first key (23 Dec: 3 s standing at every start)        -> at most RAISE_TO_KEY s
Not covered: the real window (raising, parking), the real checklist, the time a real start takes."""
import json, os, re, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE)
sys.path[:0] = [p for p in (HERE, os.path.join(UP, "limbs"), UP) if p not in sys.path]
OK = [True]


def check(good, what):
    OK[0] = OK[0] and bool(good); print(("ok   " if good else "BAD  ") + what)


# ---------------------------------------------------------------- live.py's main on paper (a program of its own, started by step.run)
def stub(argv):
    d = os.environ["CLOCK_DIR"]; case = json.load(open(os.path.join(d, "case.json"), encoding="utf-8"))
    import live, bodies, game, windows, win32gui, gamepad, sheet_test, readers, goalrec, holds
    import spine; _Board = spine.Board; spine.Board = lambda path=None, **k: _Board(os.path.join(d, "board.json"), **k)   # never the real scoreboard
    live.RUNS = d; live.STATE, live.GOAL, live.INBOX, live.ORDERS = (os.path.join(d, n) for n in ("state.json", "goal.json", "inbox.jsonl", "orders.json"))
    live.LAST_LIFE, live.CAUSES = os.path.join(d, "last_life.json"), os.path.join(d, "causes.jsonl"); readers.TOLD = os.path.join(d, "told.json")
    goalrec.GOAL, goalrec.STATUS = live.GOAL, os.path.join(d, "status.txt")
    live.goal_tracker = lambda safety=None, path=None: goalrec.Tracker(live.GOAL, status=goalrec.STATUS, safety=safety)
    live.goal_gate = lambda what, safety=None, send=True, **k: goalrec.gate(what, safety, live.GOAL, goalrec.STATUS, send=send, emit=live.event_writer())
    live.lock_take, live.lock_release, live.lock_beat = (lambda *a, **k: (True, "")), (lambda *a, **k: None), (lambda *a, **k: True)
    live.places_attach = lambda: None; live.load_orders.__defaults__ = (live.ORDERS,)
    if argv[0] == "look": print("life     100 (paper)"); return
    if argv[0] == "found": live.found.__defaults__ = (live.STATE, None, None); live.found(" ".join(argv[1:])); return
    class Paper(sheet_test.Walker):
        """The walking stand-in in real time."""
        def __init__(self):
            super().__init__(); self.wet = False; self.night, self.bright = case.get("night", False), case.get("bright", .3); self.last = time.time()
            self.e.film = False; self.e.now = time.time; self.now = time.time
        def look(self):
            while time.time() - self.last >= .1: self.last += .1; self.step()
            return super().look()
        def need(self, names): return [("sight", "night: look and tell blind (true/false)")] if case.get("no_sight") and "sight" in names else super().need(names)
        def freeze(self, why=""): self.let_go()
    class G:
        def __init__(self, **k): pass
        def close(self): pass
    def pf(g, front=True, **k):
        for l in case.get("preflight", []): print("  " + l)
        return not case.get("preflight")
    def up(h):
        with open(os.path.join(d, "raised"), "a") as f: f.write("x")
    live.preflight, game.Game, bodies.loop_body = pf, G, (lambda **k: Paper())
    windows.bring_to_front, windows.park, win32gui.FindWindow, gamepad.playing, gamepad.hwnd = up, (lambda *a: True), (lambda *a: 0), (lambda: True), (lambda: 0)
    sys.argv = ["live.py"] + argv; live.main()


GO = "go way=east tiles=3"


def goal(d, now=None, **kw):
    import goalrec
    G = goalrec.make("find the sea", "quiz", str(kw.pop("limit", 600)), kw.pop("measure", "by look: the sea"), kw.pop("predict", "at=5m:0,9m:1"), now=now or time.time())
    G.update(kw); goalrec.save(G, os.path.join(d, "goal.json"), None); return G


def step_on_paper(tasks, case=None, missed=(), goal_age=0.0, pre=None, **kw):
    """step.run, whole, with live.py's main on paper. -> (what it printed, its results, seconds, the directory, the day's events)."""
    import step, preflight, goalrec, live, readers
    d = kw.pop("d", None) or tempfile.mkdtemp(); os.environ["CLOCK_DIR"] = d
    json.dump(case or {}, open(os.path.join(d, "case.json"), "w")); json.dump({"missed": [list(m) for m in missed], "notes": []}, open(os.path.join(d, "state.json"), "w"))
    json.dump({"idle": {"drop": []}, "hit": {"drop": []}}, open(os.path.join(d, "orders.json"), "w")); open(os.path.join(d, "inbox.jsonl"), "a").close()
    if not os.path.exists(os.path.join(d, "goal.json")) and not os.path.exists(os.path.join(d, "no_goal")): goal(d, now=time.time() - goal_age)
    keep = (step.LIVE, step.RUNS, step.LOOP_OUT, live.RUNS, live.INBOX, live.ORDERS, goalrec.GOAL, goalrec.STATUS, preflight.state)
    step.LIVE = [sys.executable, "-X", "utf8", os.path.abspath(__file__), "stub"]
    step.RUNS = live.RUNS = d; step.LOOP_OUT = os.path.join(d, "step_loop.out"); live.INBOX, live.ORDERS = os.path.join(d, "inbox.jsonl"), os.path.join(d, "orders.json")
    goalrec.GOAL, goalrec.STATUS = os.path.join(d, "goal.json"), os.path.join(d, "status.txt")
    real = keep[-1]; preflight.state = lambda facts=None: real({**dict(dark=.1, lit=.6, night=0, missed="", lock=0, alarm="", told_names=1, told_blind=1), **(pre or {})})
    out = []; t0 = time.time()
    try: res = step.run(tasks, budget=8.0, say=out.append, **kw)
    finally:
        (step.LIVE, step.RUNS, step.LOOP_OUT, live.RUNS, live.INBOX, live.ORDERS, goalrec.GOAL, goalrec.STATUS, preflight.state) = keep
    evs = [json.loads(l) for f in os.listdir(d) if f.endswith(".events.jsonl") for l in open(os.path.join(d, f), encoding="utf-8")]
    return "\n".join(out), res, time.time() - t0, d, evs


def secs(txt, part): m = re.search(part + r" ([\d.]+) s", txt); return float(m.group(1)) if m else 99.0


# ---------------------------------------------------------------- 1. every refusal is printed where the mind looks, at once
def t1():
    txt, res, s, d, evs = step_on_paper([GO], dict(preflight=["FAIL  hearts readable: 5 heart cells, red 4 of full 680, life 4 of 100"]))
    check("DID NOT START" in txt and "FAIL  hearts readable" in txt and "NOT READY" in txt and "Clears:" in txt and secs(txt, "clock: loop started") < 12 and not os.path.exists(os.path.join(d, "raised")),
          f"1 the checklist fails: its FAIL line and what clears it are in the step's own output; the wait ended with the process ({secs(txt, 'clock: loop started')} s, not 25); the game not raised")
    txt, res, s, d, evs = step_on_paper([GO], missed=[("go", '{"tiles": 9, "way": "east"}')])
    rem = [e for e in evs if e["event"] == "remark"]
    check("DID NOT START" not in txt and res and res[-1][1]["event"] == "done" and len(rem) == 1 and rem[0]["unit"] == "go" and txt.count("REMARK go: ") == 1 and "missed before" in txt and "live.py found" in txt,
          f"1 the first task missed before (10:06:59, 14:20:01): the loop starts and walks; one remark, printed with how to answer it ({res and res[-1][1]['event']}, {len(rem)})")
    # 23 Dec: preflight held its own copies of the loop's rules (here: missed, blind told 60 s ago) and said NOT SENT, with no event
    txt, res, s, d, evs = step_on_paper(["tunnel way=east tiles=3 override=paper"], dict(no_sight=True), pre=dict(night=1, told_blind=60, missed="tunnel"))
    no = [e for e in evs if e["event"] == "remark" and "needs a look" in e["why"]]
    check("NOT SENT" not in txt and "DID NOT START" not in txt and [e for e in evs if e["event"] == "task set" and e["unit"] == "tunnel"] and not [e for e in evs if e["event"] == "refused"]
          and len(no) == 1 and "REMARK tunnel: " + no[0]["why"][:200] in txt, f"1 a tunnel at night, blind not told: set, one remark in the loop's words ({no and no[0]['why'][:90]})")
    txt, res, s, d, evs = step_on_paper(["found why=the_ridge_was_a_wall", GO], missed=[("go", '{"tiles": 9, "way": "east"}')])
    first = [e["event"] for e in evs if e["event"] in ("loop started", "found", "task set", "idle")]
    a, b = (next(e["t"] for e in evs if e["event"] == k) for k in ("loop started", "task set"))
    check(res and res[-1][1]["event"] == "done" and first[:3] == ["loop started", "found", "task set"] and b - a < .5 and "DID NOT START" not in txt,
          f"1 with the found line before it: it starts and walks; the task is there {b - a:.2f} s after the start (2.4 s on 21 Dec) ({res and res[-1][1]['event']})")
    txt, res, s, d, evs = step_on_paper(["wait seconds=3"])
    check("DID NOT START" in txt and "nothing to do" in txt and "Clears:" in txt and not os.path.exists(os.path.join(d, "raised")), "1 a step with no task and no stance: does not start, says what to give it")
    txt, res, s, d, evs = step_on_paper([GO, "go way=west tiles=2"])
    ts = [e["t"] for e in evs if e["event"] in ("done", "task set") and e.get("unit") == "go"]
    check([r[1]["event"] for r in res] == ["done", "done"] and len(ts) == 4 and ts[2] - ts[1] < 1.0 and not [e for e in evs if e["event"] in ("idle", "holding")],
          f"1 two tasks: the second follows {ts[2] - ts[1] if len(ts) == 4 else '?'} s after the first ended, no idle between")
    txt, res, s, d, evs = step_on_paper([GO], goal_age=700)
    rem = [e for e in evs if e["event"] == "remark"]
    check(res and res[-1][1]["event"] == "done" and "NOT SENT" not in txt and txt.count("REMARK goal: the last goal") == 2 and txt.rstrip().count("QUESTION") == 0 and len(rem) == 1 and rem[0]["unit"] == "goal" and "goal set" in rem[0]["why"],
          f"1 past the goal's limit: the step goes and walks; the remark at its start and its end, one event ({res and res[-1][1]['event']}, {len(rem)})")
    os.remove(os.path.join(d, "goal.json")); open(os.path.join(d, "no_goal"), "w").close()
    for f in os.listdir(d):
        if f.endswith(".events.jsonl"): os.remove(os.path.join(d, f))
    txt, res, s, d, evs = step_on_paper([GO], d=d)
    rem = [e for e in evs if e["event"] == "remark"]
    check(res and res[-1][1]["event"] == "done" and [e for e in evs if e["event"] == "loop started"] and txt.count("REMARK goal: there is no goal") == 2 and len(rem) == 1 and not os.path.exists(os.path.join(d, "goal.json")),
          f"1 no goal at all: live.py's loop starts and walks, with the remark ({res and res[-1][1]['event']}, {len(rem)})")
    # 23 Dec evening: preflight's forecast is a line, not a gate (a walk past the lit floor was withheld in daylight)
    txt, res, s, d, evs = step_on_paper(["go way=east tiles=5"], pre=dict(lit_ahead=0))
    check("REFUSED by 'walks past the light'" in txt and "NOT SENT" not in txt and res and res[-1][1]["event"] == "done", f"1 a predicted refusal is printed and the step is sent; the loop walks ({res and res[-1][1]['event']})")
    import live, loop_test, spine
    B = loop_test.Stand(); B.picture = lambda tag="": None; e = []; up = []
    L = live.run_loop(B, mode="practice", inbox=os.path.join(d, "none"), orders={}, emit=e.append, board=spine.Board(os.path.join(d, "b.json")), check_start=True, raise_game=lambda: (up.append(1), (time.time(), None))[1],
                      first=[dict(cmd="set_stance", name="guard", p={}), dict(cmd="set_task", name="nosuch", p={})])
    check(L.not_started and "no task called 'nosuch'" in L.not_started and not up and [x["event"] for x in e] == ["refused"], "1 a task that does not exist, with a guard before it: not started, not raised, named")
    B = loop_test.Stand(); B.picture = lambda tag="": None; B.need = lambda names: [("sight", "night")] if "sight" in names else []
    e = []; L = live.run_loop(B, mode="practice", seconds=.3, inbox=os.path.join(d, "none"), orders={}, emit=e.append, board=spine.Board(os.path.join(d, "b.json")), check_start=True, first=[dict(cmd="set_task", name="tunnel", p=dict(way="east", tiles=3))])
    rem = [x for x in e if x["event"] == "remark"]
    check(not L.not_started and len(rem) == 1 and "make light first" in rem[0]["why"] and [x for x in e if x["event"] == "task set"], "1 a first task whose need is unknown (tunnel, sight at night): started, one remark with the cure")


# ---------------------------------------------------------------- 2. a pace check is a question: 0 s frozen, no refusal
def frozen_s(evs, t_end): return sum(t_end - e["t"] for e in evs if e["event"] == "frozen" and "goal" in str(e.get("why")))


def t2():
    import goalrec
    # 30 % passed while I thought: the start is not refused; judged behind + change in the next call; the same goal goes on
    txt, res, s, d, evs = step_on_paper([GO], goal_age=200)
    G = goalrec.load(os.path.join(d, "goal.json")); gid = G["id"]
    check(res and res[-1][1]["event"] == "done" and txt.count("QUESTION:") == 2 and G["ask"] and not [e for e in evs if e["event"] == "refused"],
          f"2 the 30 % checkpoint passed before the step: asked at its start and at its end, the walk ran ({res and res[-1][1]['event']}); nothing refused")
    from PIL import Image
    pic = os.path.join(d, time.strftime("%Y%m%d_%H%M%S", time.localtime(time.time() + 1)) + "_look.png"); Image.new("RGB", (64, 36)).save(pic); os.utime(pic)
    import preflight; keep = preflight.inputs_since; preflight.inputs_since = lambda *a, **k: []
    try: txt, res, s, d, evs = step_on_paper([GO], d=d, judge=("behind", "a hill, no sea"), change="along the ridge, no tunnels")
    finally: preflight.inputs_since = keep
    G = goalrec.load(os.path.join(d, "goal.json"))
    check(G["id"] == gid and not G["ended"] and not goalrec.question(G) and "QUESTION" not in txt and G["notes"][-1].get("change", "").startswith("along") and "along" in G["asks"][-1]["answer"] and res[-1][1]["event"] == "done",
          "2 --judge behind + --change in the next step's call: recorded with the ask, the same goal goes on, the step ran, nothing left open")
    # the checkpoint falls while the body runs (a real loop, a wall clock I move), by look and by the goal's own measure
    from sheet_test import Walker, make_loop, run, ev, day
    for measure, predict, want in (("by look: the sea", "at=5m:0,9m:1", "ask"), ("count.Gel>=20", "2/min", "miss")):
        d = tempfile.mkdtemp(); T = [1000.0]; goal(d, now=T[0], measure=measure, predict=predict)
        B = day(Walker()); B.wet = False; L = make_loop(B); L.goal = goalrec.Tracker(os.path.join(d, "goal.json"), wall=lambda: T[0], status=None)
        L.set_task("go", way="east", tiles=30); xs = []
        def each(i, B, L):
            if i == 20: T[0] += 200                           # 30 % of 600 s passes
            if i == 40: T[0] += 200                           # 60 %
            xs.append(B.xx)
        run(L, B, 60, each); G = goalrec.load(os.path.join(d, "goal.json"))
        check(len(ev(L, "goal pace")) == 2 and G[want] and not L.frozen and frozen_s(L.events, B.now()) == 0 and L.task and all(b > a for a, b in zip(xs[21:], xs[22:])),
              f"2 in the run ({measure}): two checkpoints fall, 0 s frozen, a tile gained in every tick after them")
        check(len(G["asks"]) == 2 and all(a["answer"] is None for a in G["asks"]), "2 both asks are in the record, unanswered so far")
        r = L.set_task("go", way="east", tiles=5); check(r["event"] == "task set" and not goalrec.remark(L.goal.G), "2 the pilot's next task is taken with the question open")
        L.found("take the ridge"); G = goalrec.load(os.path.join(d, "goal.json")); check(not G["miss"] and not G["ended"], "2 found answers `behind`; the same goal goes on")
        T[0] += 300; run(L, B, 2); check(L.frozen and L.alarm == "goal ended", "2 the limit itself still ends it")


# ---------------------------------------------------------------- 3. never standing with nothing to do where my reads say not safe
def t3():
    import goalrec, loop, holds
    from sheet_test import Walker, make_loop, run, ev, day
    EMPTY = {"idle": {"drop": []}, "hit": {"drop": []}, "low_at": 10}         # orders.json of the quiz
    def lone(B, **kw):
        L = make_loop(B, dict(hold="back", safe="start", lines=kw.pop("lines", [dict(when="wet", do="carry on", why="x")])), orders=EMPTY); return L
    def standing(L, B, n):
        """ticks with no task, no holding state, not frozen, after the first second"""
        k = [0]
        def each(i, B, L): k[0] += bool(i > 11 and L.task is None and L.holding is None and not L.frozen and not L.held)
        run(L, B, n, each); return k[0]
    for what, setup in (("night, no roof read", lambda B: setattr(B, "night", True)), ("dark round me", lambda B: setattr(B, "bright", .02)),
                        ("an enemy", lambda B: setattr(B, "enemy", [{"side": "west"}])), ("in water", lambda B: setattr(B, "wet", True))):
        B = day(Walker()); B.wet = False; setup(B); L = lone(B); r = L.set_task("nosuch"); n = standing(L, B, 60)
        h = ev(L, "holding")
        check(r["event"] == "refused" and h and h[0]["t"] <= 1.3 and what in h[0]["why"] and n == 0,
              f"3 the task refused (no such task), the idle order empty, my reads say '{what}': the holding state at {h and h[0]['t']} s, {n} ticks standing (10:07 stood 20 s)")
    B = day(Walker()); B.wet = False; L = lone(B); standing(L, B, 60)
    check(not ev(L, "holding") and not L.frozen, "3 by day, lit, dry, nothing near: the idle order stands as it was")
    run(L, B, 30, lambda i, B, L: setattr(B, "life", 85.0) if i == 0 else None)
    check(ev(L, "holding") and "hit" in ev(L, "holding")[0]["why"], "3 and a hit while idle there: the holding state at once")
    B = Walker(); B.wet = False; B.last_view = {"sky": {"state": "under"}}; B.bright = .3; L = lone(B); standing(L, B, 40)
    check(not ev(L, "holding"), "3 at night under a roof, lit: not called unsafe")
    B = Walker(); B.wet = False; L = lone(B, lines=[dict(when="idle", do="carry on", why="boxed in until dawn")]); standing(L, B, 40)
    check(not ev(L, "holding"), "3 the sheet's own `idle` line is my decision for this run: it stands")
    B = Walker(); B.wet = False; L = lone(B); L.set_stance("guard"); standing(L, B, 40)
    check(not ev(L, "holding") and "guard" in L.held, "3 a run set up to stand with the guard: stands")
    # the respawn under the clock
    from quiz_ocean_test import Mortal
    def life(timed, lines=(), orders=None):
        d = tempfile.mkdtemp(); goal(d, limit=600 if timed else "none:asked", predict="at=5m:0,9m:1" if timed else "unknown: x")
        G = goalrec.load(os.path.join(d, "goal.json")); G["sheet"] = goalrec.parse_sheet(dict(hold="freeze", lines=list(lines))); goalrec.save(G, os.path.join(d, "goal.json"), None)
        B = day(Mortal()); B.wet = False; L = make_loop(B, orders=orders); L.goal = goalrec.Tracker(os.path.join(d, "goal.json"), status=None)
        L.set_task("go", way="east", tiles=200, dark="open surface"); at = [0]
        def each(i, B, L):
            if i == 10: B.life = 0.0
            if i == 60: B.life = 100.0; B.xx = -60 * holds.TILE; at[0] = B.xx          # spawn: 60 tiles west
        run(L, B, 100, each); return L, B, (B.xx - at[0]) / holds.TILE, d
    L, B, moved, d = life(True)
    c = ev(L, "carried on")
    check(c and c[0]["unit"] == "go" and not L.frozen and not ev(L, "holding") and moved > 8, f"3 respawned under the clock, no line for it: the last walk goes on from spawn ({moved:+.0f} tiles in 4 s), no hold back to an old mark")
    check(goalrec.load(os.path.join(d, "goal.json"))["last_task"]["p"]["dark"] == "open surface", "3 the goal keeps its last task, for a loop that starts dead")
    B2 = day(Mortal()); B2.wet = False; B2.life = 0.0; L2 = make_loop(B2); L2.goal = goalrec.Tracker(os.path.join(d, "goal.json"), status=None)
    run(L2, B2, 60, lambda i, B, L: setattr(B, "life", 100.0) if i == 20 else None)
    check(ev(L2, "carried on") and not L2.frozen and B2.xx > 0, "3 a new loop that starts dead carries on with it too")
    L, B, moved, d = life(False); check(not ev(L, "carried on") and L.frozen, "3 no clock: the holding state, as before")
    L, B, moved, d = life(True, [dict(when="respawned", do="stance guard", why="sword first")]); check(not ev(L, "carried on") and "guard" in L.held, "3 the sheet's own line for `respawned` wins")
    import live
    class Dead(Mortal): pass
    B3 = Dead(); B3.life = 0.0; check(live.start_check(make_loop(B3), [], B3) is None, "3 dead at the start with nothing to do: the loop may start (the respawn wait)")


# ---------------------------------------------------------------- 4. the sheet's intake names what it leaves open
def t4():
    import loop, goalrec
    src = open(os.path.join(HERE, "loop.py"), encoding="utf-8").read().split("def selftest")[0] + open(os.path.join(HERE, "holds.py"), encoding="utf-8").read()
    raised = set(re.findall(r'_apply\("([a-z ]+)"\)', src)) | set(re.findall(r'_tell\(L, "([a-z ]+)"', src))
    check(raised - set(loop.NEVER_HELD) == set(loop.EVENTS) == set(goalrec.SHEET_EVENTS),
          f"4 the list is the code's: every event loop.py and holds.py raise for an answer is in loop.EVENTS, and a sheet may name it ({len(loop.EVENTS)}; differs: {sorted((raised - set(loop.NEVER_HELD)) ^ set(loop.EVENTS))})")
    d = tempfile.mkdtemp(); sh = os.path.join(d, "s.json"); gp = os.path.join(d, "goal.json"); out = []
    json.dump(dict(hold="back", lines=[dict(when="hit", do="stance guard", why="sword"), dict(when="night", do="carry on", why="clock")]), open(sh, "w"))
    rc = goalrec.cli_goal(["set", "what=x", "limit=600", "measure=by look: x", "predict=unknown: test", f"sheet={sh}"], gp, None, say=out.append, extra=False); txt = "\n".join(out)
    said = txt.split("NO LINE for")[1] if "NO LINE for" in txt else ""
    check(rc == 0 and "\n  hits: the holding state 'back'" in said and "\n  hit:" not in said and "\n  night:" not in said and "\n  respawned: the goal's last task goes on" in said and "\n  slow: only told" in said and "never raised" in said,
          "4 goal set with a line for `hit` only: `hits` (and the rest) named as open, each with what the loop does")
    out.clear(); json.dump(dict(hold="freeze", lines=[dict(when=w, do="hold", why="x") for w in goalrec.SHEET_EVENTS + ("night", "ended go: blocked")]), open(sh, "w"))
    goalrec.cli_goal(["sheet", sh], gp, None, say=out.append, extra=False); check("every event the loop can raise has a line" in out[-1], "4 goal sheet FILE with a line for each: said")
    # the defaults said are the defaults done
    from sheet_test import Walker, make_loop, run, ev, day
    for orders in ({}, {"hits": {"stances": [["guard", {}]]}}):
        B = day(Walker()); B.wet = False; L = make_loop(B, dict(hold="freeze", lines=[dict(when="hit", do="carry on", why="x")]), orders=orders); L.set_task("go", way="east", tiles=50)
        run(L, B, 40, lambda i, B, L: setattr(B, "life", B.life - 10) if i in (5, 10, 15) else None)
        said = loop.default_for("hits", "freeze", orders); check(ev(L, "hits") and (("holding state" in said) == bool(ev(L, "holding"))), f"4 said '{said[:60]}' for `hits`: that is what the loop did")


# ---------------------------------------------------------------- 5. the game raised -> my first key
# Measured 23 Dec with a start on the pictures of 13:07 (real readers, real reader processes, paper hands): 1.58 s before live.warm_start,
# .15 s with it. Here a stand-in body (no readers of its own) with the real processes. The bound: three ticks at 10 a second.
RAISE_TO_KEY = .3


def t5():
    import live, readers, spine, kills, sheet_test, numpy as np
    d = tempfile.mkdtemp(); keep = (kills.LoopKills.RING_DIR, readers.TOLD); kills.LoopKills.RING_DIR, readers.TOLD = os.path.join(d, "cam"), os.path.join(d, "told.json")
    class Real(sheet_test.Walker):
        """the walking stand-in on the wall clock, with a picture for the text and marks processes"""
        def __init__(self):
            super().__init__(); self.wet = False; self.e.now = time.time; self.e.film = False; self.hands.clock = time.time
            self.a = np.random.default_rng(0).integers(90, 120, (1080, 1920, 3), dtype=np.uint8)
    B = sheet_test.day(Real()); B.picture = lambda tag="": None; up = []; named = []; e = []; real = live.names_against_screen
    live.names_against_screen = lambda body, value: (named.append(bool(up)), (value, dict(event="names checked", seen="paper")))[1]
    try:
        L = live.run_loop(B, mode="practice", inbox=os.path.join(d, "none"), orders={}, emit=e.append, board=spine.Board(os.path.join(d, "b.json")), check_start=True, seconds=6.0,
                          beat=lambda: not up or time.time() - up[0] < 1.5, raise_game=lambda: (up.append(time.time()), (up[0], None))[1],
                          first=[dict(cmd="tell", name="names", value=dict(B.bar)), dict(cmd="set_task", name="go", p=dict(way="east", tiles=30))])
    finally:
        live.names_against_screen = real; kills.LoopKills.RING_DIR, readers.TOLD = keep
        for p in (getattr(B, "text", None), getattr(getattr(locals().get("L"), "killc", None), "M", None)):
            if p is not None: p.close()
    downs = [t for t, what, *_ in B.hands.log if what == "down" and up and t >= round(up[0], 2)]; s = downs[0] - up[0] if downs else 99.0
    check(s <= RAISE_TO_KEY, f"5 from the raise to the first task's first key: {s:.2f} s (at most {RAISE_TO_KEY})")
    check(named == [False] and [x["event"] for x in e].count("names checked") == 1, "5 the told names are checked once, on the parked picture, before the raise; the event is still said after `loop started`")


TESTS = {1: t1, 2: t2, 3: t3, 4: t4, 5: t5}

if __name__ == "__main__":
    if sys.argv[1:2] == ["stub"]: stub(sys.argv[2:]); sys.exit(0)
    for k in [int(a) for a in sys.argv[1:]] or list(TESTS):
        try: TESTS[k]()
        except Exception as x:
            import traceback; traceback.print_exc(); check(False, f"{k}: {type(x).__name__}: {x}")
    print("clock_test: " + ("ALL OK" if OK[0] else "FAILED")); sys.exit(0 if OK[0] else 1)
