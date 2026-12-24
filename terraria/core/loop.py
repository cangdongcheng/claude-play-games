"""core/loop.py   The fast layer as ONE running loop: several things at once, standing orders, events up.

Why (20 Dec, the player's guidance): exposed at night they hold the sword on autoswing, tap Shift for a look now and then,
run to a place with few enemies, and keep their goal. My system did one blocking call at a time and its only answer to a hit
was "freeze". Their labels: after an unseen hit the hands do "light, sword, keep moving, jump, move away"; light is checked
"almost constantly while moving", life "only when something changes".

    Stance   held while other things run (guard, a light pulse). Its prediction is an INVARIANT ("holds"); it is counted on the
             scoreboard per window of time held, and a break is fed back at once. A pulse is a stance active `lasts` s every `every` s.
    Task     runs to an end (done | no outcome), one at a time: the spine's contract (expect, budget, seen), but it never blocks.
    Channel  legs, hand, pointer. Every tick each active stance and the task say what they WANT per channel; the highest
             priority wins the channel, the others yield for that tick. A task that never got a channel says so ("starved").
    Orders   what the loop does by itself on hit | low | dead | stop: DATA set in advance by the layer that looks, e.g.
             {"hit": {"stances": [["light_pulse", {}], ["guard", {}]], "task": ["retreat", {"to": "quiet"}]}}.
             With no order for an event the loop freezes the game. Dead drops the task at once and waits for the respawn in front
             (no key; since 23 Dec, DEAD_MAX), then "respawned" goes to the sheet's line, else the holding state.

    down (from the layer that looks):  set_stance, drop_stance, set_task, set_orders, found(why), stop
    up (events, each with owner and a picture when the body has one):
        task set | done | no outcome | refused | stance broken | hit | low | dead | order applied | frozen

Kept from the spine: unknown is not clear (a task whose needs are unknown: "needs a look") and a miss wants its cause (found(why)) before
the next try: both are SAID, one event `remark`, and the command goes (23 Dec evening: they judge my thinking, not the body; until then
they refused it); every outcome is counted (live | film | practice apart) and has an owner:
    a task's miss                     -> the task (or, when starved, whoever set a task against a held stance: the caller)
    a hit while a guarding stance held -> that stance (its invariant failed)
    a hit with no guard held           -> "the orders" (the layer that looks left me exposed)
Scores are reported with every event and weighed by the layer that looks. A part a stance or task names (`parts`) that does not hold
live is a remark too (deaths 73, 74: a guard whose part, selecting an item, stood at 7 of 10). A stance that breaks twice the same way is not held a third time: it is dropped, "stance failed" goes
up and its order applies (default freeze); found(why) first. While frozen no order is applied.
Nothing here knows any item, creature or key: channel commands are plain data that the body turns into input."""
import json, os, time
from spine import DONE, NO_OUTCOME, REFUSED, CALLER, LOSS, Board

CHANNELS = ("legs", "hand", "pointer")
ORDERS = "the orders"
IDLE = 1.0                                   # seconds with no task before the body says it has nothing to do
SLOW = .5                                    # a repeating task under this share of its own expected rate is "slow"
HITS = (3, 15.0)                             # this many hits within this many seconds is "hits": more than one order of "carry on" covers
FREEZE = {"freeze": True}
NEVER_HELD = ("dead", "stop", "senses lost", "too slow")   # rule 12's exceptions: these freeze at once, sheet or not (death, the stop, a body that cannot feel or is not fast)
# 23 Dec (quiz 22 Dec 21:32-21:35): dead, the loop froze (the game parked: Pause When Unfocused stopped the respawn timer) and a new loop
# would not start while slain: three minutes of wall time. Dead is now a state of the loop: the task is dropped at once, every key let
# go, the game stays IN FRONT and nothing is sent until the life reader reads me alive ("respawned"), then the sheet's line for
# "respawned", else the orders, else under a goal whose clock runs its last task (_carry_on), else the holding state (no sheet: freeze). Longer than DEAD_MAX with no life read: freeze.
# 23 Dec (the sea quiz): a sheet had a line for "hit", the loop raised "hits", nobody had said that no line answered it. The events that
# ask for an answer (they go through _apply, or a guard's own ending), what raises each, and what happens with no line (default_for):
# the sheet's intake prints those a sheet leaves open (goalrec.unanswered). clock_test.py checks this list against the code.
EVENTS = {"hit": "life fell", "hits": f"{HITS[0]} hits within {HITS[1]:g} s", "low": "life at or under the orders' low_at",
          "idle": f"no task for {IDLE:g} s", "slow": f"a task under {SLOW:.0%} of its expected rate", "stance failed": "a stance broke twice the same way",
          "respawned": "alive again after a death", "outmatched": "the guard's own ending: the weapon does not hold it off",
          "harm unknown": "the guard's own ending: hit, and no reading places it", "no torch": "the guard's own ending: light is needed and none is on the bar"}
TOLD_ONLY = ("slow", "outmatched", "harm unknown", "no torch")          # with no line and no order these are said, nothing is applied (_slow, holds.Guard._tell)


def default_for(event, hold, orders=None, timed=True):
    """What the loop does on `event` when the sheet has no line for it (the order of _apply)."""
    o = (orders or {}).get(event); held = f"the holding state '{hold}'"
    if event == "low" and (orders or {}).get("low_at") is None: return "never raised: orders.json sets no low_at"
    if event == "idle": return (f"orders.json {json.dumps(o)}, but when my reads say NOT safe: " if o else "after a task ended, or when my reads say NOT safe: ") + held
    if o: return f"orders.json {json.dumps(o)}"
    if event in TOLD_ONLY: return "only told: the task goes on"
    if event == "respawned" and timed: return f"the goal's last task goes on from the new place (none known: {held})"
    return held


REFIRE, REFIRE_S = 3, 45.0   # a line for a task's ending may fire this often in this many seconds; more = its answer does not work
DONE_S = 1.0                  # s: a task that ends done this soon after its start gained nothing
DEAD_MAX = 60.0   # s: the respawn wait with no life read; then freeze


def re_ok(c):
    import re; return bool(re.match(r"^\s*([A-Za-z_][\w.]*)", str(c)))


class Stance:
    name, channels, priority, holds, needs, parts = "?", (), 1, "", (), ()
    guards = False                       # True: a hit while this is held is this stance's miss
    every = lasts = None                 # a pulse: active `lasts` seconds every `every` seconds (first at once)
    def want(self, L, now, **p): return {}            # channel -> command
    def broken(self, L, now, **p): return None        # what I saw that broke the invariant (or (what, the part that owns it)), or None


class Task:
    name, channels, priority, expect, budget, needs, parts = "?", (), 0, "", 5.0, (), ()
    def before(self, L, **target): return None
    def want(self, L, now, before, **target): return {}
    def seen(self, L, before, **target): return False, ""


def doing_now(body):
    """The body's record of what I am doing (bodies.LoopBody.doing -> core/doing.Doing), or None: a body without one, or it failed."""
    f = getattr(body, "doing", None)
    try: return f() if callable(f) else None
    except Exception: return None


def needs_said(unknown):
    """The 'needs a look' remark with its cure in plain words (22 Dec evening, rehearsal fault 1: blind underground at night every
    tunnel was refused and the refusal never said that light comes first). A remark since 23 Dec evening (remarks); a need with no key bound still refuses."""
    names = [str(u[0] if isinstance(u, (tuple, list)) else u) for u in unknown]
    cure = "look, then tell what it shows in the same call"
    if "sight" in names: cure = "make light first (place item=torch at=beside), then look; tell blind false from that lit look in the same call"
    return "needs a look: " + ", ".join(map(str, unknown)) + ". Clears: " + cure


class Loop:
    """body: apply({channel: command}) (a channel not named is released), vitals() -> dict(life, slain), need(names) -> unknown
    readings, freeze(), and optionally picture() -> path."""

    def __init__(self, body, stances=(), tasks=(), mode="live", board=None, clock=time.time, emit=None, orders=None, window=10.0,
                 trace=None, max_dt=None):
        self.trace, self.max_dt, self.last_tick, self.slow, self.blind = trace, max_dt, None, 0, 0     # see tick(): my own senses and speed are watched
        self.body, self.mode, self.board, self.clock, self.emit, self.window = body, mode, board or Board(), clock, emit, window
        self.S, self.T = {s.name: s for s in stances}, {t.name: t for t in tasks}
        self.orders = dict(orders or {})
        self.held, self.task, self.missed, self.notes, self.events = {}, None, set(), [], []
        self.frozen, self.alarm, self.life, self.low = False, None, None, False
        self.low_checked = False
        self.idle_at, self.idle_said = None, False
        self.hit_times = []; self.task_ended = False
        self.remarked = set()                                     # (which remark, unit): said once a run (remarks)
        self.failed = {}                                          # stance -> how it broke twice the same way (cleared by found)
        # 22 Dec (three quizzes failed on pace: I gave the body one small order per 40 s step and counted by pictures afterwards). The
        # body can be left to run until something I NAMED turns true: orders["until"] = ["night", "life<40", "t>=600", "count.Gel>=20"],
        # any reading by its name (a dict's key after a dot), the loop's own clock t (s since its first tick), its counters (note()),
        # and "falling". True -> frozen with that reason; a reading that is unknown is said once and never counts as true.
        self.count, self.t_start, self.until_said = {}, None, set()
        self.vy, self.fall_s, self._y = 0.0, 0.0, None            # tiles/s down from the body's own y(); seconds it has been > FALL
        # 22 Dec (the player: "knowledge cache ... helps you to navigate, not deterministically"): core/places.py, the memory of where
        # things are, when the runner attaches one (live.py loop). None: nothing here changes. It moves my pose each tick, writes what
        # the senses felt, and is the reading "known" (orders["until"]: "known.ahead"); never a rule of its own.
        self.places = None
        # 22 Dec (rule 7 of the skeleton: the spine reaches the goal): core/goalrec.py, the goal record, when the runner attaches one
        # (live.py loop). Its counters are the goal's (seeded here, written through by note()), its pace is judged on the wall clock.
        # None: nothing here changes.
        self.goal = None
        # 22 Dec afternoon (design 10.2, rules 11 and 12, accepted by the player: "accept both"): the run's SHEET, the decisions written
        # before the body moves (core/goalrec.py parse_sheet: lines {when, do, why, kind, act, name, p}, hold, hold_budget, safe). Read
        # from the goal record each tick when one is attached (gone with the goal); a test may set it directly. None: as before.
        # A condition line fires once per rising edge (sheet_on: its last known truth; unknown keeps it); an event line on each event.
        # What has no line and no order goes to the holding state (sheet["hold"]); `holding` is that state while it runs or holds.
        self.sheet, self.sheet_id, self.sheet_on, self.holding, self.safe, self._row = None, None, {}, None, None, None
        # 22 Dec afternoon (the swarm: `back` refused when the run's start was the only safe place, 86-190 tiles behind): the body marks
        # safe places from its own readings while a task moves it (places.RunMarks); data of the run, new with each sheet.
        import places; self.marks = places.RunMarks(); self.last_hit_t = None; self.last_way = None
        # 22 Dec night (spec 9.4 step 2, design 10.1 rule 10): layer B, the pointer ask inside the loop (core/ask.Asker). A proposal (a place
        # near me, who proposed it, why) borrows the pointer for a tick or two when the hand does not need it; the game's line answers;
        # the readings "named" and "enemy" carry the answer. None: nothing here changes.
        self.ask = None

    # ---- down ----
    def set_orders(self, orders): self.orders = dict(orders); return self._emit("orders set", seen=sorted(self.orders))

    def _gate(self, u, override=None):
        """In live mode: the first part this unit names that does not hold live -> (what to say, the part), or None. A remark, not a
        refusal (remarks). A call with override=WHY has given its reason: that is its own event (_overridden)."""
        for p in (u.parts if self.mode == "live" else ()):
            if not self.board.holds(p, "live") and not override:
                g, n = self.board.score(p, "live"); return f"its part '{p}' does not hold live ({g} of {n}): validate that first, alone", p

    def _overridden(self, u, override):
        for p in (u.parts if self.mode == "live" and override else ()):
            if not self.board.holds(p, "live"):
                g, n = self.board.score(p, "live"); self._emit("gate overridden", unit=u.name, why=f"part '{p}' has {g} of {n} live; reason: {override}", owner=CALLER)

    def why_not(self, cmd, name, _order=False, **target):
        """Why this set_stance / set_task would be refused now -> (why, owner), or None. Changes nothing, says nothing: the start of a
        run asks it while the game still stands (live.start_check); set_stance and set_task refuse by it, so the two cannot differ.
        What judges my thinking (did I look, did I write a cause) is not here: remarks()."""
        units = self.S if cmd == "set_stance" else self.T
        if name not in units: return f"no {cmd[4:]} called '{name}' ({', '.join(sorted(units))})", CALLER
        u = units[name]
        if self.frozen: return f"frozen after '{self.alarm}': look, find out, then found(why)", CALLER
        if self.dead_since is not None: return "dead: the respawn wait sends nothing until I read alive", CALLER
        if cmd == "set_stance" and name in self.failed: return f"it broke twice the same way ({self.failed[name]}): found(why) first", CALLER
        nokey = [n for n in u.needs if n.startswith("key:")]      # no key bound: the act does not exist, no look gives it one
        nokey = self.body.need(nokey) if nokey else []
        return (needs_said(nokey), CALLER) if nokey else None

    def remarks(self, cmd, name, _order=False, **target):
        """What my own discipline has to say to this command, which goes all the same -> [(which, why, owner)]. 23 Dec (live, 14:13-14:24):
        as refusals these three bounced the sheet's own tunnel (then the hold, then the freeze) and my walk back out of my tunnel."""
        u = (self.S if cmd == "set_stance" else self.T)[name]; out = []
        if cmd == "set_task" and not self._way_out(name, target, _order):
            # 21 Dec: after a tunnel missed I called it again with 5 tiles, then 8, and no cause was ever recorded: said for ANY target
            # until found(why). Standing orders are no retry.
            key = name + " " + json.dumps({k: v for k, v in target.items()}, sort_keys=True, default=str)
            was = key if key in self.missed else next((k for k in sorted(self.missed) if k.split(" ", 1)[0] == name), None)
            if was: out.append(("missed before", ("this missed before with the same target" if was == key else f"'{name}' missed before ({was}); another target is the same unit")
                                + ": found(why) first. Answer: live.py found \"why\"", CALLER))
        g = self._gate(u, target.get("override"))
        if g: out.append(("parts hold live", *g))
        needs = [n for n in u.needs if not n.startswith("key:")]
        try: unknown = self.body.need(needs) if needs else []
        except Exception as e: unknown = [(", ".join(needs), f"could not be asked: {type(e).__name__}: {str(e)[:80]}")]
        if unknown: out.append(("needs a look", needs_said(unknown), CALLER))
        return out

    def _remark(self, cmd, name, _order=False, **target):
        """The remarks as events, each once per unit per run."""
        for which, why, who in self.remarks(cmd, name, _order=_order, **target):
            if (which, name) in self.remarked: continue
            self.remarked.add((which, name)); self._emit("remark", unit=name, why=why, seen=f"{cmd} {name}: goes", owner=who)

    def set_stance(self, name, **p):
        r = self.why_not("set_stance", name, **p)
        if r: return self._emit(REFUSED, unit=name, why=r[0], owner=r[1])
        self._remark("set_stance", name, **p)
        self._overridden(self.S[name], p.pop("override", None))
        now = self.clock(); self.held[name] = dict(p=p, since=now, win=now)
        return self._emit("stance set", unit=name, score=self.board.score(name, self.mode))

    def drop_stance(self, name):
        h = self.held.pop(name, None)
        if h and self.clock() - h["win"] >= self.window: self.board.count(name, self.mode, True)

    def _way_out(self, name, target, _order):
        """The way out of water is not a retry: `go swim=out` while I stand in water gets no 'missed before' remark, as a standing order gets none."""
        return _order or (name == "go" and str(target.get("swim", "")).lower() == "out" and self._in_water())

    def set_task(self, name, _order=False, **target):
        """_order: set by a standing order. A hit is new information, so the order's task is no retry of a call that missed before."""
        _order = self._way_out(name, target, _order)
        r = self.why_not("set_task", name, _order=_order, **target)
        if r: return self._emit(REFUSED, unit=name, why=r[0], owner=r[1])
        self._remark("set_task", name, _order=_order, **target)
        t = self.T[name]; key = name + " " + json.dumps(target, sort_keys=True, default=str)
        self._overridden(t, target.pop("override", None))
        if not _order: self.holding = None                       # the pilot's own task: the holding state is over
        self.task = dict(name=name, target=target, key=key, t0=self.clock(), before=t.before(self, **target), got=set(), lost={})
        self.task["b"] = float(t.budget)
        if not _order and "legs" in t.channels:                  # what moves me toward the goal: a respawn carries on with it (_carry_on)
            self.last_task = dict(name=name, p=dict(target))
            if self.goal is not None:
                try: self.goal.keep_task(name, target)
                except Exception as e: self._emit("goal not kept", why=f"{type(e).__name__}: {str(e)[:80]}")
        return self._emit("task set", unit=name, expected=t.expect, score=self.board.score(name, self.mode), budget=round(float(t.budget), 2))

    last_task = None

    def _carry_on(self):
        """23 Dec (10:04:17, the clock running): respawned at spawn, no line for it: the hold walked `back` to a mark of before the death,
        160 tiles away, failed and froze. A respawn is a new place, not a new goal: under a goal whose clock runs its last task goes on
        from here. -> True when it runs."""
        g = self.goal; k = self.last_task or (g.last_task() if g is not None else None)
        if g is None or not g.timed() or not k: return False
        self.task = self.holding = None; r = self.set_task(k["name"], _order=True, **dict(k["p"]))
        ok = bool(r) and r["event"] != REFUSED
        if ok: self._emit("carried on", unit=k["name"], why="respawned, the goal's clock runs: its last task goes on from the new place")
        return ok

    def unsafe(self, now):
        """What my own reads say AGAINST standing here, as places.RunMarks judges a place (wet, dark, hit), with what stands near: a list of
        reasons. Unknown is not a reason (it says nothing); [] = nothing says so."""
        out = []
        if self.last_hit_t is not None and now - self.last_hit_t <= HITS[1]: out.append(f"hit {now - self.last_hit_t:.0f} s ago")
        try: import holds; e = holds.enemy_side(self); out += [f"an enemy {e}"] if e else []
        except Exception: pass
        if self._in_water(): out.append("in water")
        try:
            import places; d, l = self.body.light()
            if d >= places.RunMarks.DARK and l < places.RunMarks.LIT: out.append("dark round me")
        except Exception: pass
        if (self.vit or {}).get("night"):                         # night over an open sky; under a roof the hour is no harm
            sky = (getattr(self.body, "last_view", None) or {}).get("sky") or {}
            if sky.get("state") != "under": out.append("night, no roof read over me")
        return out

    def _idle_unsafe(self, now):
        """23 Dec (death 90): the standing order for `idle` was "nothing", the loop had no task, and I stood on the surface at night for 20 s
        until the zombies came. No task, and my reads say NOT safe: the sheet's holding state, at IDLE, whatever the empty order says. What the
        mind did decide stands: the sheet's own `idle` line; a guard held in a run that was set up to stand (no task has ended)."""
        if not self.sheet or self.task is not None or self.holding is not None or self.frozen: return
        if self.idle_at is None or now - self.idle_at < IDLE or self._line_for("idle"): return
        if not self.task_ended and any(self.S[n].guards for n in self.held): return
        why = self.unsafe(now)
        if why: self._hold("idle: not safe here (" + ", ".join(why) + ")")

    FALL = 8.0                       # tiles/s down that no walk or jump of mine makes for FALL_S s (a jump peaks near 5; terminal speed is 37)
    FALL_S = .25

    def note(self, kind, n=1):
        """Something counted (a sense that reads the game's own text calls this: note("Gel", 2)); orders["until"] may name it."""
        self.count[kind] = self.count.get(kind, 0) + n
        if self.goal:
            try: self.goal.counted(kind, n); self.count = dict(self.goal.G.get("count", self.count)) if self.goal.G else self.count
            except Exception as e: self._emit("goal not kept", why=f"{type(e).__name__}: {str(e)[:80]}")
        return self.count[kind]

    def value_of(self, name, now):
        head, _, rest = name.partition(".")
        if head == "t": v = now - (self.t_start if self.t_start is not None else now)
        elif head == "count": v = self.count if rest else sum(self.count.values())
        elif head == "falling": v = self.fall_s >= self.FALL_S
        elif head == "life": v = self.life
        elif head == "known": v = self.places.reading(self, now) if self.places else None
        elif head in ("dusk_in", "dawn_in", "night_sky"):         # core/sunclock.py: the LEAST time left (reading minus its error)
            sn = getattr(self, "sun", None) or {}
            v = sn.get({"dusk_in": "least_dusk", "dawn_in": "least_dawn", "night_sky": "night"}[head])
            if v is None: return None
        elif head in ("named", "enemy") and self.ask is not None:
            v = self.ask.reading(head, self, now)
            if not rest and isinstance(v, dict): v = v.get(head)
            if v is None: return None
        else:
            r = self.body.reading(head)
            if not getattr(r, "known", False): return None
            v = r.value
            # 22 Dec: a reading told as a dict that carries its own name ("wet": {"wet": True, "depth": ...}) is that value; the whole
            # dict was always true by bool() ("until wet" would have fired dry). Its None (cannot tell) is unknown.
            if not rest and isinstance(v, dict) and head in v: v = v[head]
        for k in (rest.split(".") if rest else ()):
            v = v.get(k, 0 if head == "count" else None) if isinstance(v, dict) else None
        return v

    def _eval(self, c, now):
        """A condition in the until grammar -> (True | False | None, the value): None = no known reading by that name now."""
        import re
        m = re.match(r"^\s*([A-Za-z_][\w.]*)\s*(<=|>=|==|!=|<|>)?\s*(.*?)\s*$", str(c))
        if not m: return None, None
        name, op, want = m.groups()
        try: v = self.value_of(name, now)
        except Exception: v = None
        if v is None: return None, None
        if op:
            try: w = float(want)
            except ValueError: w = {"true": True, "false": False}.get(want.lower(), want)
            try: ok = {"<": v < w, ">": v > w, "<=": v <= w, ">=": v >= w, "==": v == w, "!=": v != w}[op]
            except TypeError: ok = False
        else: ok = bool(v)
        return ok, v

    def _until(self, now):
        for c in self.orders.get("until", ()):
            if not re_ok(c): continue
            ok, v = self._eval(c, now)
            if ok is None:
                if c not in self.until_said: self.until_said.add(c); self._emit("until unknown", seen=f"'{c}': no known reading by that name now (not watched until it is known)")
                continue
            if self.sheet:                                        # rule 12: under a sheet an until is an event (once per rising edge)
                key = ("until", c); was = self.sheet_on.get(key); self.sheet_on[key] = ok
                if not ok or was or any(l["kind"] == "cond" and l["when"] == c for l in self.sheet["lines"]): continue   # a line of that when fires itself
                self._emit("until true", seen=f"{c} (now {v if not isinstance(v, float) else round(v, 1)})")
                self._hold(f"until {c}")
                if self.frozen: return
                continue
            if ok:
                self.frozen, self.alarm, self.task = True, f"until {c}", None
                try: self.body.freeze()
                except Exception: pass
                return self._emit("frozen", why=f"until {c} (now {v if not isinstance(v, float) else round(v, 1)})")

    # ---- the sheet (rules 11 and 12) ----
    def _sheet_now(self):
        if self.goal is not None:
            try:
                import goalrec; self.sheet = goalrec.active_sheet(self.goal.G)
            except Exception as e:
                if "sheet" not in self.until_said: self.until_said.add("sheet"); self._emit("sheet error", why=f"{type(e).__name__}: {str(e)[:80]}")
        sid = self.sheet and self.sheet.get("id")
        if sid != self.sheet_id:
            self.sheet_id, self.sheet_on = sid, {}
            import places; self.marks = places.RunMarks()                 # the marks are the run's (the sheet's, the goal's): gone with it
            if self.safe: self.marks.add(self.safe.get("bx"), self.safe.get("why", ""), by="look")     # a look's mark made before the sheet was read
            self._emit("sheet", seen=(f"hold={self.sheet['hold']}, {len(self.sheet['lines'])} line(s): " + "; ".join(f"{l['when']} -> {l['do']}" for l in self.sheet["lines"])) if self.sheet else "none: events without an order freeze, as before")
            # 22 Dec night session: a step is a loop, so every step marked ITS start "safe" (28 marks in 24 minutes, in the ledger too,
            # some in water or at the bottom of a shaft) and lost the marks the body had made in the step before. The start is the
            # RUN's: marked once, by the first loop under this sheet; the run's marks are kept with the sheet and carried to the next loop.
            run = (self.sheet or {}).get("run") or {}
            # A `call` line asks my mind once per rise of its condition, and the rise is the RUN's: a loop that starts with the
            # condition still true (count.X>=4 after I was called at 4 and stepped on) is the same truth, not news. Night session:
            # the next loop froze at once. Lines that act (hold, stance, task) still fire at a loop's start: the state needs its answer.
            for w in run.get("called") or []: self.sheet_on[("line", w)] = True
            n = self._marks_back(run)
            if n: self._emit("marks kept", seen=f"{n} safe mark(s) of this run carried from its earlier loop(s)")
            if self.sheet and self.sheet.get("safe") == "start" and self.safe is None and not run.get("start_marked"):
                self.mark_safe("the run's start: the look that wrote the sheet called it safe")
                if self.safe is not None and self.goal is not None:
                    try: self.goal.sheet_keep(sid, start_marked=True)
                    except Exception: pass
                    self._marks_keep(now=None)

    def _sheet_conds(self, now):
        for l in self.sheet["lines"]:
            if l["kind"] != "cond": continue
            ok, v = self._eval(l["when"], now)
            key = ("line", l["when"])
            if ok is None:                                        # unknown is no evidence: said once, never true, the last truth kept
                if key not in self.until_said: self.until_said.add(key); self._emit("sheet unknown", seen=f"'{l['when']}': no known reading by that name now (the line waits until it is known)")
                continue
            was = self.sheet_on.get(key); self.sheet_on[key] = ok
            if l["act"] == "call" and bool(ok) != bool(was) and self.goal is not None:      # the run remembers which calls were made and still hold
                try:
                    c = set((self.sheet.get("run") or {}).get("called") or []); c = (c | {l["when"]}) if ok else (c - {l["when"]})
                    self.goal.sheet_keep(self.sheet.get("id"), called=sorted(c))
                except Exception: pass
            # 22 Dec afternoon (swarm fault 2, `lakes 1 --seed0 10`): wet flickered off and on while its own hold swam me out, and the
            # second rising edge was taken for a second surprise: frozen. While a hold runs, its own cause is not news.
            if ok and not was and self.holding is not None and self.holding.get("event") == f"sheet: {l['when']}":
                self._emit("not news", unit=l["when"], seen=f"when {l['when']} again while its own hold '{self.holding['means']}' runs: the same cause, not a new event"); continue
            if ok and not was:
                self._fire(l, f"when {l['when']} (now {v if not isinstance(v, float) else round(v, 1)})")
                if self.frozen: return

    def _line_for(self, event):
        return next((l for l in self.sheet["lines"] if l["kind"] == "event" and l["when"] == event), None) if self.sheet else None

    def _has(self, event): return bool(self.orders.get(event) or self._line_for(event))

    def _line_ended(self, unit, text, way=None):
        """The sheet's line for a task's ending (goalrec.OUTCOME): the first whose unit fits (or names none) and whose words are all in
        the ending's text. None: no such line."""
        if not self.sheet: return None
        # 23 Dec (live): "ended go: in water" answered a walk stopped before a PIT: "in" is inside "ending", and "water" stood in the
        # notes the walk appends about remembered places. Whole words only, and only the ending's own statement.
        import re, holds
        # 23 Dec (live, 13:04): "ended go: blocked" answered a walk that ended done: "0 after being blocked" stood in its notes.
        # The notes are description too: cut where the walk marks them (holds.NOTES).
        low = text.lower().split("; remembered:")[0].split(holds.NOTES)[0]
        # 24 Dec (hunt board): "ended go: no way out east" answered a walk WEST that ended "NO WAY OUT west ... the other bank (east)", and sent
        # me west again: 202 of 204 firings in three stuck runs. A side named in a line is the way the task went, not every side its text names.
        if way in holds.OPP: low = re.sub(r"(?<!\w)" + holds.OPP[way] + r"(?!\w)", "", low)
        has = lambda w: re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", low) is not None
        return next((l for l in self.sheet["lines"] if l["kind"] == "outcome" and l.get("unit") in (None, unit) and all(has(w) for w in l["words"])), None)

    def _fire(self, l, seen):
        e = self._emit("sheet line", unit=l["when"], seen=seen, why=l["why"], do=l["do"])
        if self._row is not None: self._row.setdefault("sheet", []).append(dict(when=l["when"], do=l["do"], why=l["why"]))
        act = l["act"]
        if act == "carry on": return e
        if act == "call":
            self.frozen, self.alarm, self.task = True, f"sheet {l['when']}: call", None
            try: self.body.freeze()
            except Exception: pass
            return self._emit("frozen", why=f"sheet: {l['when']} -> call ({l['why']})")
        if act == "hold": return self._hold(f"sheet: {l['when']}")
        if act == "stance": r = self.set_stance(l["name"], **dict(l.get("p") or {}))
        else: self.task = None; self.holding = None; r = self.set_task(l["name"], _order=True, **dict(l.get("p") or {}))
        if r and r["event"] == REFUSED: return self._hold(f"sheet: {l['when']} -> {l['do']} refused ({r.get('why')})")
        return e

    def _marks_keep(self, now=None):
        """Keep the run's safe marks with its sheet, in the world's tiles (my pose), so the next loop of this run has them.
        At most once a second (now given), always when now is None. Needs the goal record and the world's pose; without them
        the marks are this loop's only."""
        if self.goal is None or self.places is None or not self.sheet: return
        if now is not None and now - getattr(self, "_kept_t", -9.0) < 1.0: return
        try:
            import places as _p
            bx, px = float(self.body.x()), float(self.places.pose.x)
            keep = [dict(x=round(px + (m["bx"] - bx) / _p.TILE, 1), by=m["by"], why=m["why"]) for m in self.marks.marks][-40:]
            self.goal.sheet_keep(self.sheet.get("id"), marks=keep, world=self.places.world); self._kept_t = self.clock() if now is None else now
        except Exception as e:
            if "marks keep" not in self.until_said: self.until_said.add("marks keep"); self._emit("marks error", why=f"keep: {type(e).__name__}: {str(e)[:80]}")

    def _marks_back(self, run):
        """The marks kept by this run's earlier loops, put into this loop's body x by my pose now. -> how many."""
        ms = run.get("marks") or []
        if not ms or self.places is None or run.get("world") != getattr(self.places, "world", None): return 0
        try:
            import places as _p
            bx, px = float(self.body.x()), float(self.places.pose.x)
            for m in ms: self.marks.add(bx + (float(m["x"]) - px) * _p.TILE, m.get("why", ""), by=m.get("by", "body"))
            return len(ms)
        except Exception as e:
            self._emit("marks error", why=f"back: {type(e).__name__}: {str(e)[:80]}"); return 0

    def _in_water(self):
        """True when a reading of mine says water at my body (the minimap's wet) or my head is under (the breath meter)."""
        try:
            import holds
            if holds.wet_now(self)[0]: return True
            u = self.body.reading("water"); v = u.value if getattr(u, "known", False) else None
            return bool(v and (v.get("under") if isinstance(v, dict) else v[0]))
        except Exception: return False

    def mark_safe(self, why):
        """A look called the place I stand safe: kept for this run (the body's x) and in the world's memory when attached."""
        # 22 Dec night session (19:14:28): a loop that started standing in the lake marked that place safe (the sheet's safe=start),
        # the hold `back` had nowhere to go and froze. A place my own readings call water is never a safe mark, whoever calls it so.
        if self._in_water(): return self._emit("safe refused", why=why, seen="my own readings say I stand in water here: not a safe mark")
        try: bx = float(self.body.x())
        except Exception: bx = None
        self.safe = dict(bx=bx, why=why, t=self.clock()); self.marks.add(bx, why, by="look")
        if self.places is not None:
            try: self.places.mark_safe(self, why)
            except Exception as e: self._emit("places error", why=f"{type(e).__name__}: {str(e)[:80]}")
        return self._emit("safe place", why=why, seen="this run's x unknown" if bx is None else None)

    def _freeze(self, alarm, why):
        self.frozen, self.alarm, self.task = True, alarm, None
        try: self.body.freeze()
        except Exception: pass
        return self._emit("frozen", why=why)

    def _hold(self, event):
        """Rule 12: no line, no order: the run's holding state. While one runs or holds, a second unforeseen event means it did not
        hold: freeze (the last resort). freeze as the sheet's hold: freeze now."""
        name = self.sheet["hold"]
        if self.holding is not None:
            if event == "idle" and self.holding.get("state") == "held": return None          # waiting at the safe place is the state
            # swarm fault 2: a CONDITION that caused the hold (a sheet line's `when`, an until) turning true again is not news. Harm is:
            # a hit, hits, low are new events each time (tried 22 Dec afternoon: hits taken as "not news" -> 6 deaths at dusk in 200 runs).
            if event == self.holding.get("event") and event.startswith(("sheet: ", "until ")):
                return self._emit("not news", unit=event, seen=f"{event} again while its own hold '{name}' runs ({self.holding.get('state')}): the same cause, not a new event")
            return self._freeze(f"holding '{name}' did not hold", f"{event} while holding '{name}' ({self.holding.get('event')}): the holding state did not hold; freeze, the last resort")
        self._emit("holding", unit=name, why=f"{event}: no line on the sheet, no order")
        if name == "freeze" or "hold" not in self.T: return self._freeze(event, f"{event}: no line on the sheet; the holding state is freeze" if name == "freeze" else f"{event}: this loop has no hold task: freeze")
        self.holding = dict(event=event, means=name, state="running"); self.task = None
        r = self.set_task("hold", _order=True, means=name, why=event, **({"budget": self.sheet["hold_budget"]} if self.sheet.get("hold_budget") else {}))
        if r and r["event"] == REFUSED: return self._freeze(event, f"{event}: the holding state '{name}' could not start ({r.get('why')}): freeze")
        return r

    def found(self, why):
        self.unlocked = getattr(self, "unlocked", []) + [(sorted({k.split(" ", 1)[0] for k in self.missed}), why)]     # which units this cause was for
        self.notes.append(why); self.missed.clear(); self.failed.clear(); self.frozen, self.alarm = False, None; self.holding = None
        if self.goal:
            try: self.goal.found(why)
            except Exception as e: self._emit("goal not kept", why=f"{type(e).__name__}: {str(e)[:80]}")
        return self._emit("found", why=why)

    def stop(self): self._apply("stop")

    # ---- one tick ----
    def tick(self):
        now = self.clock()
        try: v, verr = self.body.vitals(), ""
        except Exception as e: v, verr = None, f"{type(e).__name__}: {e}"
        self.vit = v
        dt, self.last_tick = (None if self.last_tick is None else now - self.last_tick), now
        self.doing = doing_now(self.body)                         # 22 Dec, rule 9: what I am doing (core/doing.py), for every sense and the trace
        if self.ask is not None and self.doing is not None:       # the pointer ask is mine too: its pointer and its line (rule 9)
            try: self.doing.ask = self.ask.doing_field(now)
            except Exception: pass
        self._row = None
        if self.trace:
            self._row = dict(t=round(now, 2), dt=dt and round(dt, 2), vitals=v, err=verr, held=sorted(self.held), task=self.task and self.task["name"], frozen=self.frozen,
                             **({"doing": self.doing.row()} if self.doing is not None else {}))
            self.trace(self._row)
        if v and self.dead_since is not None:                     # dead: no key until I read alive (the respawn wait)
            if self._dead_tick(v, now): return {}
        elif v: self._watch(v, now)
        if self.dead_since is not None: return {}
        if self.t_start is None: self.t_start = now
        try:                                                      # falling: the body's own y() over the tick (22 Dec: `go` said "standing"
            y = self.body.y()                                     # and I was parked in mid-fall in my shaft; nobody had read it)
            if self._y is not None and dt: self.vy = (y - self._y) / dt; self.fall_s = self.fall_s + dt if self.vy > self.FALL else 0.0
            self._y = y
        except Exception: pass
        if self.task is not None and self.task["name"] != "hold":
            w = getattr(self.T[self.task["name"]], "way", None)
            if w in ("east", "west"): self.last_way = w
        if self.sheet and not self.frozen:                        # the body's own safe marks (places.RunMarks), while a task moves me
            try:
                _n = len(self.marks.marks); self.marks.tick(self, now, self.task is not None and self.task["name"] != "hold")
                if len(self.marks.marks) != _n: self._marks_keep(now)
            except Exception as e:
                if "marks" not in self.until_said: self.until_said.add("marks"); self._emit("marks error", why=f"{type(e).__name__}: {str(e)[:80]}")
        if self.places:
            try: self.places.tick(self, now)
            except Exception as e: self._emit("places error", why=f"{type(e).__name__}: {str(e)[:80]}")
        try:                                                      # what the game wrote this tick: pickups count themselves (any item),
            for e in (self.body.text_events() if hasattr(self.body, "text_events") else ()):      # so `until count.Gel>=20` needs no picture
                if e.get("kind") == "pickup" and e.get("item") and e.get("count"):
                    k = str(e["item"]).replace(" ", "_"); self.note(k, int(e["count"])); self._emit("picked up", item=k, got=int(e["count"]), total=self.count[k])
                elif e.get("kind") == "failed": self._emit("text sense failed", why=e.get("why"))
                elif e.get("kind") in ("damage_dealt", "damage_taken"): self.note(e["kind"], 1); self.note(e["kind"] + "_sum", int(e.get("value") or 0))
        except Exception as e:
            if "text" not in self.until_said: self.until_said.add("text"); self._emit("text sense failed", why=f"{type(e).__name__}: {str(e)[:80]}")
        if hasattr(self.body, "text_events"):                     # kills I caused (core/kills.py): bars + drops + my swing; count.kill = its LOW
            try:
                if getattr(self, "killc", None) is None: import kills; self.killc = kills.LoopKills()
                self.killc.tick(self, now)                        # sets self.kills = {sure, low, high, last, slime, kind}
            except Exception as e:
                if "kills" not in self.until_said: self.until_said.add("kills"); self._emit("kills error", why=f"{type(e).__name__}: {str(e)[:80]}")
        if getattr(self.body, "a", None) is not None:             # the time left before dusk (core/sunclock.py): L.sun, `dusk_in`
            try:
                if getattr(self, "sunc", None) is None:
                    import sunclock, places; live = type(getattr(self.body, "eyes", None)).__name__ == "LiveEyes"      # only the game keeps a clock between loops
                    self.sunc = sunclock.LoopSun(path=sunclock.STATE if live else os.devnull, world=places.current() if live else None)
                self.sunc.tick(self, now)
            except Exception as e:
                if "sun" not in self.until_said: self.until_said.add("sun"); self._emit("sun clock error", why=f"{type(e).__name__}: {str(e)[:80]}")
        if self.goal:                                             # the goal's checkpoints, limit and measure, on the wall clock
            try: self.goal.tick(self, now)
            except Exception as e:
                if "goal" not in self.until_said: self.until_said.add("goal"); self._emit("goal error", why=f"{type(e).__name__}: {str(e)[:80]}")
        if self.goal is not None or self.sheet is not None: self._sheet_now()
        if self.frozen: return {}
        if self.orders.get("until"):
            self._until(now)
            if self.frozen: return {}
        if self.sheet:
            self._sheet_conds(now)
            if self.frozen: return {}
        # 20 Dec, death 77: `go` was done after 60 tiles, no task was left, the body stood 13 s at 5 life and a zombie walked up. A body
        # with nothing to do says so once (with a picture), and the standing order "idle", if the mind left one, starts at once.
        if self.task is None:
            if self.idle_at is None: self.idle_at = now
            elif not self.idle_said and now - self.idle_at >= IDLE:
                self.idle_said = True; self._emit("idle", seen=f"no task for {IDLE:.0f} s; held: {sorted(self.held) or 'nothing'}", owner=ORDERS)
                if self._has("idle"): self._apply("idle")
                # 22 Dec afternoon (swarm fault 3, seeds 31, 34, 63, ...): a guard up made an ended task "only told", and under a sheet the
                # loop stood idle to the cap with the goal not reached. Under a sheet an idle body after a task is rule 12's case:
                # its line, else the holding state (a guard held does not make standing a decision).
                elif self.task_ended and self.sheet: self._apply("idle")
                # 20 Dec, the handoff count: 304 s bare after a task had ended, 19 hits in them. A body whose task is over, with
                # no guard up and no order for "idle", is the mind's turn: freeze (the default of every event without an order),
                # do not stand there. (A run that never had a task, stances only, was set up to stand: it is only told.)
                elif self.task_ended and not any(self.S[n].guards for n in self.held): self._apply("idle")
            self._idle_unsafe(now)
            if self.frozen: return {}
        if self.task is not None: self.idle_at, self.idle_said = None, False
        # 20 Dec, first live run of the loop: I died twice in 60 s and the loop raised neither a hit nor a death, and it ticked about
        # once a second where ten were meant. A fast layer that cannot feel or is not fast may not act: unknown is not clear.
        self.blind = 0 if v and (v.get("life") is not None or v.get("slain")) else self.blind + 1
        self.slow = self.slow + 1 if (self.max_dt and dt is not None and dt > self.max_dt) else 0
        if self.blind >= 5: self._emit("senses lost", why=verr or "my life could not be read for 5 ticks", owner="the body"); self._apply("senses lost"); return {}
        if self.slow >= 5: self._emit("too slow", why=f"a tick takes {dt:.2f} s, at most {self.max_dt:.2f} allowed", owner="the body"); self._apply("too slow"); return {}
        claims = []
        for name, h in list(self.held.items()):
            st = self.S[name]
            if now - h["win"] >= self.window: self.board.count(name, self.mode, True); h["win"] = now
            why = st.broken(self, now, **h["p"])
            if why:
                why, own = why if isinstance(why, tuple) else (why, name)
                self._miss(name, h, now); self._emit("stance broken", unit=name, expected=st.holds, seen=why, owner=own)
                kind = "".join(c for c in why if not c.isdigit())
                if kind in h.setdefault("broke", []):                         # the same break again: not a third time
                    self.failed[name] = why; self.held.pop(name, None)
                    self._emit("stance failed", unit=name, why=f"broke twice the same way: {why}", owner=own); self._apply("stance failed")
                    if self.frozen: return {}
                    continue
                h["broke"].append(kind)
            if not st.every or (now - h["since"]) % st.every < (st.lasts or 0):
                claims.append((st.priority, name, st.want(self, now, **h["p"]) or {}))
        k = self.task
        if k: claims.append((self.T[k["name"]].priority, k["name"], self.T[k["name"]].want(self, now, k["before"], **k["target"]) or {}))
        merged, holder = {}, {}
        for pr, name, want in sorted(claims, key=lambda c: -c[0]):
            for ch, cmd in want.items():
                if ch not in merged: merged[ch], holder[ch] = cmd, name
                if k and name == k["name"]: (k["got"].add(ch) if holder[ch] == name else k["lost"].__setitem__(ch, holder[ch]))
        if self.ask is not None:                                  # layer B: an ask may borrow the pointer (never from a hand that needs it)
            try: merged = self.ask.step(self, now, merged)
            except Exception as e:
                if "ask" not in self.until_said: self.until_said.add("ask"); self._emit("ask error", why=f"{type(e).__name__}: {str(e)[:80]}")
        self.body.apply(merged)
        if k and self.task is k:
            # 22 Dec evening (rehearsal fault 4): a hit lengthens go's budget (back-off + stand), and the step waited a fixed time shorter
            # than that: the step ended with NO END EVENT. The task's own deadline is the one clock; when it grows it is said (left: s
            # from now), so the step (step.py, rehearse.step) waits for the task's end, which this loop always gives (budget, stall).
            b = float(self.T[k["name"]].budget)
            if b > k.get("b", b) + 1e-6:
                k["b"] = b; self._emit("task budget", unit=k["name"], budget=round(b, 2), left=round(k["t0"] + b - now, 2),
                                       why=str(getattr(self.T[k["name"]], "budget_why", "") or "the task lengthened its own budget (a hit: back off and stand)"))
        if k:
            t = self.T[k["name"]]; ok, saw = t.seen(self, k["before"], **k["target"])
            if ok: self._end_task(DONE, saw, now)
            elif self._slow(k, t, now): return merged
            elif self._stalled(k, t, now): self._end_task(NO_OUTCOME, saw, now, why=k["stalled"])
            elif now >= k["t0"] + t.budget:
                never = {ch: who for ch, who in k["lost"].items() if ch not in k["got"]}
                self._end_task(NO_OUTCOME, saw, now, why="; ".join(f"never got the {ch} (held by {who})" for ch, who in never.items()), starved=bool(never))
        return merged

    # ---- inside ----
    def _slow(self, k, t, now):
        """21 Dec, the player on their goblin fight: "just by looking at my kill rate". They read the rate within seconds and changed
        the means; I have dug and fought on for a whole budget. A task that repeats says what its progress is (`progress`, a number
        that grows) and what rate it expects (`rate`: expect a second, over `span` seconds); under SLOW of it over the last span the
        loop says "slow" ONCE for that task, with the numbers. The same check for walking, digging, and later fighting and farming.
        What to do about it is not the task's: the standing order "slow" (another means, another task, or freeze so that I look).
        With no order the task goes on to its own deadline, as before, and the mind has been told. -> True when the loop froze."""
        f, r = getattr(t, "progress", None), getattr(t, "rate", None)
        if not f or not r or k.get("slow"): return False
        try: p = f(self, k["before"], **k["target"])
        except Exception: p = None
        if p is None: k["trail"] = []; return False                           # not in its repeating part now (setting up, backing off)
        tr = k.setdefault("trail", []); tr.append((now, p))
        while len(tr) > 1 and now - tr[1][0] >= r["span"]: tr.pop(0)
        if now - tr[0][0] < r["span"] - 1e-6: return False
        got = (p - tr[0][1]) / (now - tr[0][0])
        if got >= SLOW * r["expect"]: return False
        k["slow"] = True
        self._emit("slow", unit=k["name"], expected=f"about {r['expect']:g} {r['unit']} a second", seen=f"{got:.2f} a second over the last {now - tr[0][0]:.1f} s", owner=k["name"])
        if self._has("slow"): self._apply("slow")
        return self.frozen

    STALL_SPANS = 4                  # a repeating task whose progress has not passed its best by one unit for this many of its own spans
    STALL_PAUSES = 3                 # plus this many of the pauses it declares (`pause`: Go's back-off and stand after a hit) has STOPPED.
    # Chosen 22 Dec afternoon on the swarm's tuning seeds 0-199 with this check off: the longest stretch with no tile gained in a run that
    # still REACHED was 51.8 s (seed 3; the rest <= 33.4 = two stands), the stuck run (seed 134) 83.6 s. 4 x 3 + 3 x 15.6 = 58.8 s:
    # three back-offs and stands that gained nothing. A margin of 7 s over the worst seen: the held-out seeds may cut a slow winner.

    def _stalled(self, k, t, now):
        """22 Dec afternoon (swarm fault 4, seed 134): one `go` ran 118 s through 8 slime hits: each hit's stand (progress unknown, so `slow`
        never measured) also lengthened its budget, and it never ended. Progress is judged over the whole task, pauses included: no gain
        of one unit past the best for STALL_SPANS spans + the task's declared pause -> the task ends with no outcome and says why.
        -> the reason (also k["stalled"]) or None."""
        f, r = getattr(t, "progress", None), getattr(t, "rate", None)
        if not f or not r: return None
        try: p = f(self, k["before"], **k["target"])
        except Exception: p = None
        if "best_t" not in k: k["best"], k["best_t"] = (p if p is not None else 0.0), k["t0"]
        if p is not None and p >= k["best"] + 1.0: k["best"], k["best_t"] = p, now
        pz = float(getattr(t, "pause", 0.0) or 0.0); lim = self.STALL_SPANS * r["span"] + self.STALL_PAUSES * pz
        if now - k["best_t"] < lim: return None
        k["stalled"] = (f"progress stopped: no gain of 1 {r['unit'].rstrip('s') or r['unit']} past its best ({k['best']:+.1f}) for {now - k['best_t']:.1f} s "
                        f"(the limit {lim:.1f} s: {self.STALL_SPANS} spans of {r['span']:g} s + {self.STALL_PAUSES} pauses of {pz:g} s)")
        self._emit("stalled", unit=k["name"], seen=k["stalled"], owner=k["name"])
        return k["stalled"]

    def _end_task(self, got, saw, now, why="", starved=False):
        k, self.task = self.task, None; t = self.T[k["name"]]; self.task_ended = True
        if not starved: self.board.count(k["name"], self.mode, got == DONE)          # a starved task was never really tried
        if got != DONE: self.missed.add(k["key"])
        if got != DONE and not starved:                                              # the unit reflects on its own miss (what it took for granted)
            f = getattr(t, "on_miss", None)
            if f:
                try: f(self)
                except Exception: pass
        # 23 Dec: the sheet's line for this ending, if I wrote one (goalrec.OUTCOME): said IN the end event (`then`), so whoever waits
        # for the task's end (step.py, rehearse.step) knows the loop goes on by itself
        nxt = None if k["name"] == "hold" or self.frozen else self._line_ended(k["name"], f"{got} {'away' if got == DONE and k['target'].get('way') == 'away' else ''} {saw} {why}", k['target'].get('way'))      # a flight that ended done says only east or west
        self._emit(got, unit=k["name"], target=k["target"], expected=t.expect, seen=saw, why=why, seconds=round(now - k["t0"], 2),
                   owner=None if got == DONE else (CALLER if starved else k["name"]), score=self.board.score(k["name"], self.mode),
                   **({"then": nxt["do"]} if nxt else {}))
        if nxt:
            # an answer that keeps firing has not changed the outcome: that is the unforeseen, not a decision (rule 12). 23 Dec night: a
            # task that ended `done` changed it (a patrol's legs froze the hunt at their fourth turn): only the others count, and a
            # done within DONE_S of its start, which gained nothing (450 of them in 45 s, the review of 24 Dec)
            fired = [x for x in self.sheet_on.get(("ended", nxt["when"]), []) if now - x < REFIRE_S] + [now] * (got != DONE or now - k["t0"] <= DONE_S); self.sheet_on[("ended", nxt["when"])] = fired
            if len(fired) > REFIRE:
                self._emit("answer did not work", unit=nxt["when"], seen=f"fired {len(fired)} times in {REFIRE_S:g} s", why=f"the line '{nxt['do']}' keeps meeting the same ending: not an answer")
                self._hold(f"sheet: {nxt['when']} fired {len(fired)} times in {REFIRE_S:g} s")
            else: self._fire(nxt, f"{k['name']} {got}: {str(saw)[:120]}")
            return
        if k["name"] == "hold" and self.holding is not None:      # rule 12: a holding state that did not hold falls through to freeze
            if got == DONE: self.holding["state"] = "held"; self._emit("held", unit=self.holding["means"], seen=saw, why=f"after {self.holding['event']}: safe without me; waiting, the mind is called")
            else: self._freeze(f"holding '{self.holding['means']}' did not hold", f"the holding state '{self.holding['means']}' did not hold ({saw}{'; ' + why if why else ''}): freeze, the last resort")

    def _miss(self, name, h, now): self.board.count(name, self.mode, False); h["win"] = now

    dead_since = vit = None

    def _watch(self, v, now):
        if v.get("slain"):                                        # what I feel always goes up; while frozen it starts nothing (_apply)
            if self.alarm != "dead":
                self._emit("dead", owner=self._hit_owner(now)); self.alarm = "dead"
                if self.frozen: return
                was = self.task and self.task["name"]; self.task = None; self.holding = None; self.dead_since = now
                try: self.body.let_go()
                except Exception: pass
                if was: self._emit("task dropped", unit=was, why="dead: a death ends any task at once")
                self._emit("respawn wait", why=f"dead: the game stays in front (parked, the respawn timer stops), no key until my life reads again (at most {DEAD_MAX:g} s)")
            return
        life, last = v.get("life"), self.life
        if life is None: return
        self.life = life
        if last is not None and last - life >= LOSS:
            # 20 Dec, film claude_23: after a hit in the dark the key guard refused sword and legs 41 times (4 s) until a look had
            # passed; the second hit came in that time. A hit is information: something is on me. The order may act at once.
            allow = getattr(self.body, "allow_dark", None)
            if allow:
                try: allow(5.0, "a hit: something is on me; the standing order acts now")
                except Exception: pass
            self.last_hit_t = now; self.hit_max = max(getattr(self, "hit_max", 0.0), last - life)     # the biggest blow of this run
            self._emit("hit", seen=f"life {last:.0f} -> {life:.0f}", owner=self._hit_owner(now))
            f = self.task and getattr(self.T[self.task["name"]], "on_hit", None)       # the running task reflects too (its own correction)
            if f:
                try: f(self, now)
                except Exception: pass
            self._apply("hit")
            # 20 Dec, death 80: 8 hits in 27 s at the bottom of my shaft on the order "hit: carry on", unattended. One hit may be
            # carried on from; several in a row is a different situation, and "carry on" was never an answer to it. It is its own
            # event with its own order; with none (the default) I freeze and the mind looks. In death 80: frozen at the third hit, life 56.
            n, span = self.orders.get("hits_at", HITS)
            self.hit_times = [t for t in self.hit_times if now - t <= span] + [now]
            if len(self.hit_times) >= n and not self.frozen:
                self._emit("hits", seen=f"{len(self.hit_times)} hits in {now - self.hit_times[0]:.0f} s", owner=ORDERS); self.hit_times = []; self._apply("hits")
        at = self.orders.get("low_at")
        # 22 Dec (rehearsal, life 11 among two zombies): the freeze fired at the first tick of EVERY loop started at or under the mark,
        # so with nothing to heal with no call of mine could move me: a lock that refused everything. The freeze is for the moment life
        # FALLS through the mark while nobody is looking; a loop started under it was started by a pilot who saw the life in the look.
        if at is not None and not self.low_checked:
            self.low_checked = True
            if life <= at: self.low = True; self._emit("low at the start", seen=f"life {life:.0f} <= {at:g}: started knowing it, no freeze for that; hits are still counted", owner=ORDERS)
        if at is not None and life <= at and not self.low: self.low = True; self._emit("low", seen=f"life {life:.0f}"); self._apply("low")
        if at is not None and life > at + LOSS: self.low = False            # not on a reading that wobbles round the mark (20 Dec: 'low' 14 times)

    def _dead_tick(self, v, now):
        """The respawn wait, one tick. -> True while still dead (nothing is sent)."""
        if v.get("slain") or not v.get("life"):
            if now - self.dead_since > DEAD_MAX:
                self.dead_since = None; self._freeze("dead", f"dead: no life read {DEAD_MAX:g} s after the death: freeze")
            return True
        self.dead_since, self.alarm, self.life, self.hit_times = None, None, float(v["life"]), []
        # the run's marks and a look's safe place were in the sliding land of the life before: a respawn moves me (to my spawn)
        if self.sheet:
            import places; self.marks = places.RunMarks()
        self.safe = None; self.task_ended, self.idle_at, self.idle_said = False, None, False; self.last_hit_t = None     # a new life: nothing of the last one's bout
        self._emit("respawned", seen=f"life {v['life']:.0f}", why="my life reads again: the run's marks of before the death are dropped (a respawn moves me)")
        self._apply("respawned")
        return False

    def _hit_owner(self, now):
        g = [n for n in self.held if self.S[n].guards]
        for n in g: self._miss(n, self.held[n], now)
        for n in g:                                               # the guard's own prediction failed: it reflects first (its own correction)
            f = getattr(self.S[n], "on_hit", None)
            if f:
                try: f(self, now)
                except Exception: pass
        return g[0] if g else ORDERS

    def _apply(self, event):
        if self.frozen: return None                               # frozen: no order starts anything
        if event not in NEVER_HELD and self.sheet:                # rules 11, 12: the sheet's line first (it wins over orders.json), else the holding state
            l = self._line_for(event)
            if l:
                if self.orders.get(event): self._emit("sheet over orders", unit=event, why=f"the sheet's line ({l['do']}) wins over orders.json ({json.dumps(self.orders[event])[:80]})")
                return self._fire(l, event)
            if not self.orders.get(event):
                if event == "respawned" and self._carry_on(): return None
                return self._hold(event)
        if event == "respawned" and not self.orders.get(event) and self._carry_on(): return None       # a timed goal with no sheet
        o = FREEZE if event == "dead" else self.orders.get(event) or FREEZE
        if o.get("freeze"):
            self.frozen, self.alarm, self.task = True, event, None
            try: self.body.freeze()
            except Exception: pass
            return self._emit("frozen", why=event)
        got = [self.set_stance(name, **p) for name, p in o.get("stances", ())]
        for name in o.get("drop", ()): self.drop_stance(name)
        if o.get("task"): self.task = None; got.append(self.set_task(o["task"][0], _order=True, **o["task"][1]))
        if any(g and g["event"] == REFUSED for g in got):         # an order I cannot carry out is no order: freeze
            self.frozen, self.alarm, self.task = True, event, None
            try: self.body.freeze()
            except Exception: pass
            return self._emit("frozen", why=f"{event}: the order could not be carried out")
        self._emit("order applied", why=event, seen=dict(stances=sorted(self.held), task=self.task and self.task["name"]))

    def _emit(self, event, **kw):
        e = dict(t=round(self.clock(), 2), event=event, **{k: v for k, v in kw.items() if v not in (None, "")})
        pic = getattr(self.body, "picture", None)
        if pic and event in (NO_OUTCOME, "hit", "hits", "slow", "dead", "stance broken", "low", "idle"):
            try: e["picture"] = pic()
            except Exception: pass
        self.events.append(e)
        if self.emit: self.emit(e)
        if event == "loop ended" and getattr(self, "killc", None) is not None:      # the kill counter's crop ring is written (kills.py)
            try: self.killc.close(wait=True)
            except Exception: pass
        if event in ("frozen", "loop ended") and self.goal is not None:            # counts still in memory go to the goal's file (goalrec.SAVE_S)
            try: self.goal.flush()
            except Exception: pass
        if self.places and event in ("dead", DONE):
            try: self.places.on_event(self, e)
            except Exception: pass
        return e


def selftest():
    import tempfile
    DT = .1
    class World:
        """A night on a line: I run 3 tiles a second, a zombie walks 1 toward me and hits for 15 when within a tile, unless I
        swung at it in the last .7 s (a swing within 1.5 tiles knocks it back 3)."""
        def __init__(self, z=4.0, sword_works=True):
            self.n, self.x, self.z, self.life, self.swing, self.hit_at, self.cmds, self.frozen, self.sword_works = 0, 0.0, z, 100.0, -9, -9, [], False, sword_works
        t = property(lambda s: s.n * DT)
        def apply(self, c):
            self.cmds.append(c); legs, hand = c.get("legs"), c.get("hand")
            if legs: self.x += 3 * DT * (1 if legs["move"] == "east" else -1)
            if hand and hand.get("item") == "sword" and self.sword_works:
                self.swing = self.t
                if abs(self.x - self.z) < 1.5: self.z = self.x + (3 if self.z >= self.x else -3)
            self.z += DT * (1 if self.x > self.z else -1)
            if abs(self.x - self.z) < 1 and self.t - self.swing > .7 and self.t - self.hit_at > 1: self.life -= 15; self.hit_at = self.t
            self.n += 1
        def vitals(self): return dict(life=self.life, slain=self.life <= 0)
        def need(self, names): return []
        def freeze(self): self.frozen = True
    class Guard(Stance):
        name, channels, guards, holds = "guard", ("hand", "pointer"), True, "nothing reaches me without a swing toward it"
        def want(self, L, now, **p): return {"hand": {"item": "sword", "use": True}, "pointer": {"toward": "east" if L.body.z > L.body.x else "west"}}
    class Pulse(Stance):
        name, channels, priority, every, lasts, holds = "pulse", ("hand",), 2, 3.0, .4, "each pulse shows me something"
        def want(self, L, now, **p): return {"hand": {"item": "torch"}}
    class Go(Task):
        name, channels, expect, budget = "go", ("legs",), "I am at x", 20.0
        def want(self, L, now, before, x=0): return {"legs": {"move": "east" if x > L.body.x else "west"}}
        def seen(self, L, before, x=0): return abs(L.body.x - x) < 1, f"x {L.body.x:.0f}"
    class Dig(Task):
        name, channels, expect, budget = "dig", ("hand",), "a block broke", 2.0
        def want(self, L, now, before, **t): return {"hand": {"item": "pick", "use": True}}
        def seen(self, L, before, **t): return False, "nothing mined"
    def loop(W, **kw):
        return Loop(W, [Guard(), Pulse()], [Go(), Dig()], mode="practice", board=Board(os.path.join(tempfile.mkdtemp(), "b.json")), clock=lambda: W.t, **kw)
    ev = lambda L, name: [e for e in L.events if e["event"] == name]

    W = World(); L = loop(W)                                             # 1. nothing held, no orders: the hit is the orders' and I freeze
    for _ in range(60): L.tick()
    h = ev(L, "hit"); assert len(h) == 1 and h[0]["owner"] == ORDERS and W.frozen and L.frozen and W.life == 85, (h, W.life)
    n = len(W.cmds); L.tick(); assert len(W.cmds) == n                                                      # frozen: nothing more is sent
    assert L.set_task("go", x=30)["event"] == REFUSED; L.found("a zombie walked up while I stood with nothing in hand")
    assert L.set_task("go", x=30)["event"] == "task set"

    W = World(); L = loop(W, orders={"hit": {"stances": [["pulse", {}], ["guard", {}]], "task": ["go", {"x": 30}]}})   # 2. the player's order
    for _ in range(300): L.tick()
    assert len(ev(L, "hit")) == 1 and not L.frozen and W.life == 85, (ev(L, "hit"), W.life)               # one hit, then never again
    d = ev(L, DONE); assert d and d[0]["unit"] == "go" and W.x >= 29, d                                      # ran there while guarding
    items = [c["hand"]["item"] for c in W.cmds if "hand" in c]; assert "sword" in items and "torch" in items   # the pulse borrowed the hand
    assert any("legs" in c and "hand" in c for c in W.cmds)                                                  # two channels in one tick
    ok, n = L.board.score("guard", "practice"); assert n >= 2 and ok == n, (ok, n)                           # guard counted by windows held

    W = World(sword_works=False); L = loop(W); L.set_stance("guard")                                         # 3. guard held and still hit: guard's miss
    for _ in range(60): L.tick()
    h = ev(L, "hit"); assert h and h[0]["owner"] == "guard" and L.board.score("guard", "practice")[0] < L.board.score("guard", "practice")[1], h

    W = World(z=500.0); L = loop(W); L.set_stance("guard"); L.set_task("dig")                                # 4. a task against a held stance
    for _ in range(30): L.tick()
    m = ev(L, NO_OUTCOME); assert m and "hand" in m[0]["why"] and "guard" in m[0]["why"] and m[0]["owner"] == CALLER, m
    assert L.board.score("dig", "practice") == (0, 0)                                                        # starved: not counted as a try
    L.found("guard held the hand: drop guard before digging"); L.drop_stance("guard")
    L.set_task("dig")
    for _ in range(30): L.tick()
    m = ev(L, NO_OUTCOME); assert len(m) == 2 and m[1]["owner"] == "dig" and L.board.score("dig", "practice") == (0, 1), m   # now it is dig's own miss
    W = World(); L = loop(W, orders={"hit": {"stances": [["guard", {}]], "task": ["go", {"x": 30}]}})                  # 5. an old miss is remarked, never refused
    L.missed.add("go " + json.dumps({"x": 30})); assert L.set_task("go", x=12)["event"] == "task set"                  # 23 Dec evening: it goes, with one remark
    m = ev(L, "remark"); assert len(m) == 1 and m[0]["unit"] == "go" and "another target is the same unit" in m[0]["why"] and "live.py found" in m[0]["why"], m
    assert L.set_task("go", x=30)["event"] == "task set" and L.set_task("dig")["event"] == "task set" and len(ev(L, "remark")) == 1; L.task = None   # once per unit per run; no other unit's
    L2 = loop(World()); L2.missed.add("go {}"); L2.set_task("go", _order=True, x=12); assert not ev(L2, "remark")       # an order's task is no retry
    L2.found("test: the cause is recorded"); L2.set_task("go", x=12); assert not ev(L2, "remark")                       # found answers it
    for _ in range(200): L.tick()
    assert ev(L, "hit") and ev(L, DONE) and W.x >= 29, L.events[-3:]                                                   # the hit's order ran it all the same
    W = World(z=500.0); W.vitals = lambda: dict(life=None, slain=False); L = loop(W); L.set_task("go", x=30)             # 6. I cannot feel: I may not act
    for _ in range(10): L.tick()
    assert ev(L, "senses lost") and L.frozen and W.frozen and W.x < 3, (L.events[-2:], W.x)
    W = World(z=500.0); L = loop(W, max_dt=.05, trace=lambda r: None); L.set_task("go", x=30)                            # 7. I am not fast: I may not act
    for _ in range(10): L.tick()
    assert ev(L, "too slow") and L.frozen, L.events[-2:]
    class Gated(Guard): name, parts = "gated", ("select",)                                                               # 8. a part that does not hold live: a remark, live only
    class Flaky(Stance):
        name, holds = "flaky", "always in hand"
        def broken(self, L, now, **p): return ("'sword' not in hand 1.%d s after asking" % (L.body.n % 7), "select") if L.body.n % 5 == 4 else None
    W = World(z=500.0); bd = Board(os.path.join(tempfile.mkdtemp(), "b.json"))
    L = Loop(W, [Gated(), Flaky()], [Go()], mode="live", board=bd, clock=lambda: W.t)
    r = L.set_stance("gated"); m = ev(L, "remark"); assert r["event"] == "stance set" and len(m) == 1 and m[0]["owner"] == "select" and "0 of 0" in m[0]["why"], (r, m)
    for _ in range(10): bd.count("select", "live", True)
    L.remarked.clear(); assert L.set_stance("gated")["event"] == "stance set" and len(ev(L, "remark")) == 1; L.drop_stance("gated")
    bd2 = Board(os.path.join(tempfile.mkdtemp(), "b.json")); L2 = Loop(W, [Gated()], [], mode="live", board=bd2, clock=lambda: W.t)
    assert L2.set_stance("gated", override="a zombie is on me")["event"] == "stance set" and ev(L2, "gate overridden") and not ev(L2, "remark") and "override" not in L2.held["gated"]["p"]
    L.set_stance("flaky")                                                                                                 # 9. the same break twice: dropped, escalated
    for _ in range(30): L.tick()
    b, f = ev(L, "stance broken"), ev(L, "stance failed"); assert len(b) == 2 and b[0]["owner"] == "select" and len(f) == 1 and L.frozen, (len(b), f)
    assert L.set_stance("flaky")["event"] == REFUSED; n = len(L.events)
    W.life -= 30; L.tick(); assert [e for e in L.events[n:] if e["event"] == "hit"] and not [e for e in L.events[n:] if e["event"] in ("order applied", "stance set", "frozen")]  # 10. frozen: a hit starts nothing
    L.found("the slot key was wrong"); assert L.set_stance("flaky")["event"] == "stance set"
    W = World(); L = loop(W, orders={"hit": {"stances": [["nosuch_needs", {}]]}})                                         # 11. an order that cannot be carried out freezes
    class Needy(Stance): name, needs = "nosuch_needs", ("key:Nothing",)                                                   #     (no key bound; an unknown reading is a remark, below)
    L.S["nosuch_needs"] = Needy(); W.need = lambda names: list(names)
    for _ in range(60): L.tick()
    assert ev(L, "hit") and L.frozen and "could not be carried out" in ev(L, "frozen")[-1]["why"], L.events[-3:]
    class Blind(Stance): name, needs = "unsighted", ("sight",)
    W = World(); L = loop(W, orders={"hit": {"stances": [["unsighted", {}]]}}); L.S["unsighted"] = Blind(); W.need = lambda names: list(names)
    while not ev(L, "hit"): L.tick()
    m = ev(L, "remark"); assert ev(L, "order applied") and not L.frozen and len(m) == 1 and m[0]["why"].startswith("needs a look: sight"), L.events[-3:]
    W = World(); L = loop(W, orders={"idle": {"task": ["go", {"x": 3}]}})                                                 # 12. nothing to do: said once, the order starts
    for _ in range(30): L.tick()
    i = ev(L, "idle"); assert len(i) == 1 and i[0]["owner"] == ORDERS and ev(L, "task set"), (i, L.events[-3:])
    W = World(); L = loop(W, orders={})
    for _ in range(40): L.tick()
    assert len(ev(L, "idle")) == 1 and not ev(L, "task set"), [(e["event"], e.get("why")) for e in L.events]                                            #     no order: the mind is told, nothing starts
    class Crawl(Go):                                                                                                     # 17. a rate: slow is said once, with the numbers
        name, budget, rate = "crawl", 30.0, dict(expect=10.0, span=3.0, unit="tiles")
        def progress(self, L, before, x=0): return L.body.x
    class Stroll(Crawl): name, rate = "stroll", dict(expect=5.0, span=3.0, unit="tiles")
    def crawl(W, **kw): return Loop(W, [Guard(), Pulse()], [Go(), Dig(), Crawl(), Stroll()], mode="practice", board=Board(os.path.join(tempfile.mkdtemp(), "b.json")), clock=lambda: W.t, **kw)
    W = World(z=999.0); L = crawl(W); L.set_task("crawl", x=200)                                                         #     3 tiles a second where 10 are expected
    for _ in range(80): L.tick()
    s = ev(L, "slow"); assert len(s) == 1 and s[0]["owner"] == "crawl" and "3.00 a second" in s[0]["seen"] and not L.frozen and L.task, (s, L.frozen)
    assert 2.9 <= s[0]["t"] - ev(L, "task set")[0]["t"] <= 3.3, s[0]["t"]                                                #     after one span, not after the budget
    W = World(z=999.0); L = crawl(W, orders={"slow": {"freeze": True}}); L.set_task("crawl", x=200)                      #     with the order: frozen, I look
    for _ in range(80): L.tick()
    assert len(ev(L, "slow")) == 1 and L.frozen and ev(L, "frozen")[-1]["why"] == "slow", [(e["event"], e.get("why")) for e in L.events[-3:]]
    W = World(z=999.0); L = crawl(W); L.set_task("stroll", x=200)                                                        #     3 where 5 are expected: over half, not slow
    for _ in range(80): L.tick()
    assert not ev(L, "slow"), ev(L, "slow")
    W = World(z=99.0); L = loop(W); L.set_task("go", x=2)                                                               # 15. the task is over, no guard, no order: frozen, not left standing
    for _ in range(60): L.tick()
    assert ev(L, DONE) and len(ev(L, "idle")) == 1 and L.frozen and ev(L, "frozen")[-1]["why"] == "idle", [(e["event"], e.get("why")) for e in L.events[-4:]]
    W = World(z=99.0); L = loop(W); L.set_stance("guard"); L.set_task("go", x=2)                                         #     the same with a guard up: told, not frozen
    for _ in range(60): L.tick()
    assert ev(L, DONE) and len(ev(L, "idle")) == 1 and not L.frozen, [(e["event"], e.get("why")) for e in L.events[-4:]]
    W = World(z=99.0); L = loop(W, orders={"hit": {"drop": []}})                                                         # 16. death 80: "hit: carry on" carries ONE hit; the third in 15 s freezes
    for k in range(40):
        if k in (5, 12, 20): W.life -= 12
        L.tick()
    assert len(ev(L, "hit")) == 3 and len(ev(L, "hits")) == 1 and L.frozen and ev(L, "frozen")[-1]["why"] == "hits" and W.life == 64, ([(e["event"], e.get("why"), e.get("seen")) for e in L.events[-5:]], W.life)
    W = World(z=99.0); L = loop(W, orders={"hit": {"drop": []}, "hits": {"stances": [["guard", {}]]}})                   #     with its own order: that order, no freeze
    for k in range(40):
        if k in (5, 12, 20): W.life -= 12
        L.tick()
    assert len(ev(L, "hits")) == 1 and not L.frozen and "guard" in L.held, [(e["event"], e.get("why")) for e in L.events[-4:]]
    W = World(z=99.0); L = loop(W, orders={"hit": {"drop": []}})                                                         #     hits far apart are single hits
    for k in range(600):
        if k in (5, 200, 400, 590): W.life -= 12
        L.tick()
    assert len(ev(L, "hit")) == 4 and not ev(L, "hits") and not L.frozen, len(ev(L, "hit"))
    W = World(); L = loop(W, orders={"low_at": 30, "low": {"drop": []}}); W.life = 60; L.tick(); W.life = 29
    for d in (1, -1, 1, -1, 1): W.life += d; L.tick()
    assert len(ev(L, "low")) == 1, ev(L, "low")                                                                          # 13. a wobble round the mark is one "low"
    W = World(); L = loop(W, orders={"low_at": 30}); W.life = 11; L.tick(); L.tick()                                     # 13b. started under the mark: no freeze for that
    assert not L.frozen and not ev(L, "low") and len(ev(L, "low at the start")) == 1, (L.frozen, ev(L, "low"))
    W = World(); W.allowed = []; W.allow_dark = lambda sec, why="": W.allowed.append(sec)                               # 14. a hit lets the order act in the dark
    L = loop(W, orders={"hit": {"drop": []}})
    for _ in range(80): L.tick()
    assert ev(L, "hit") and W.allowed and W.allowed[0] == 5.0, (len(ev(L, "hit")), W.allowed)
    # 15. until: any named thing turning true freezes the loop with that reason; an unknown reading is said once and is not "true"
    W = World(); L = loop(W, orders={"until": ["t>=1.0"]})
    for _ in range(30): L.tick()
    assert L.frozen and L.alarm == "until t>=1.0" and 1.0 <= W.t <= 1.3, (L.frozen, L.alarm, W.t)
    W = World(z=99); L = loop(W, orders={"hit": {"drop": []}, "until": ["life<40", "no_such_reading"]}); L.tick(); W.life = 39; L.tick()
    assert L.frozen and L.alarm == "until life<40" and len(ev(L, "until unknown")) == 1, (L.alarm, ev(L, "until unknown"))
    W = World(z=99); L = loop(W, orders={"until": ["count.Gel>=3"]}); L.tick(); L.note("Gel", 2); L.tick(); assert not L.frozen
    L.note("Gel"); L.tick(); assert L.frozen and L.count == {"Gel": 3}, (L.frozen, L.count)
    W = World(z=99); L = loop(W, orders={"until": ["count.Gel>=3"]}); W.q = [[{"kind": "pickup", "item": "Gel", "count": 2}], [], [{"kind": "damage_dealt", "value": 7}],
        [{"kind": "pickup", "item": "Copper Coin", "count": 26}, {"kind": "pickup", "item": "Gel", "count": 1}]]     # 15b. the game's text counts for me
    W.text_events = lambda: W.q.pop(0) if W.q else []
    for _ in range(3): L.tick()
    assert not L.frozen and L.count == {"Gel": 2, "damage_dealt": 1, "damage_dealt_sum": 7}, L.count
    L.tick(); assert L.frozen and L.alarm == "until count.Gel>=3" and L.count["Copper_Coin"] == 26 and len(ev(L, "picked up")) == 3, (L.alarm, L.count)
    W = World(z=99); W.yy = 0.0; W.y = lambda: W.yy; L = loop(W, orders={"until": ["falling"]})          # 16. falling: read from the body's own y()
    for _ in range(5): L.tick()                                                                          #     standing: not falling
    assert not L.frozen and L.fall_s == 0.0
    for _ in range(6): W.yy += 20 * DT; L.tick()                                                         #     20 tiles a second down
    assert L.frozen and L.alarm == "until falling", (L.frozen, L.alarm, L.vy, L.fall_s)
    W = World(z=99); W.yy = 0.0; W.y = lambda: W.yy; L = loop(W, orders={"until": ["falling"]})
    for v in (-5, -3, -1, 1, 3, 5): W.yy += v * DT; L.tick()                                             #     a jump (up, then down at 5): not a fall
    assert not L.frozen, (L.vy, L.fall_s)
    print("loop selftest: ALL OK")


if __name__ == "__main__":
    selftest()
