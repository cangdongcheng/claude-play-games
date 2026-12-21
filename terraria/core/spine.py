"""core/spine.py   The one shape of everything I do: predict, act, observe by a deadline, compare; on a miss feed back and reflect.

The user's principle (20 Dec): "if you dont get outcome for your prediction, be it big or small, feedback and reflect."
Every unit (a key, an act, a behaviour, later a plan) is a Unit with the same contract, and units are made of smaller units:

    needs      readings that must be KNOWN before it starts (core/readers.py: proven by count, or told by a look)
    made_of    the lower units it may use; each must HOLD on the scoreboard before this one may run
    expect     what I will observe when it worked, in words; budget: by when
    act()      do it (through run.do for lower units, through the one input path for keys)
    seen()     did the outcome come: (True/False, what I saw in words)

    run = Run(units, mode="live")          mode: live | film | practice, counted apart; only live counts as proven
    r = run.do("dig", way="down")          -> Result: done | no outcome | danger | refused, with its parts
    owner(r)                               who owns the fix: the LOWEST unit whose own prediction failed
    run.found("the pointer was on my own body")    after reflecting; until then the same unit with the same target is refused

Four rules live here, so no unit and no pilot can skip them:
  - unknown is not clear: a unit whose needs are unknown is refused ("needs a look"), the caller must look first;
  - no outcome is never retried: the same call again is refused until run.found(why);
  - a unit may only use units that hold: so what can be practised is always the lowest row that does not hold yet;
  - every call leaves a trace with expected, seen, seconds, parts and owner: attribution is read from the trace, not guessed;
  - my own state is watched round every call (20 Dec, first live practice: ten key taps were all "done" while my life fell from
    100 to 26 and I died, and nothing noticed): life lost or a death during a unit sets the ALARM, the game is frozen
    (on_danger), and every further call is refused until run.found(why). The unit's own result stays what it was: the key
    did light its slot; the fault is the caller's, who acted while exposed.
Nothing here knows about any item, creature or key: game content lives in readers and in the units' own act/seen."""
import json, os, time
HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(HERE, "scoreboard.json")
DONE, NO_OUTCOME, DANGER, REFUSED = "done", "no outcome", "danger", "refused"
HOLD, MIN_N = .9, 10                       # a unit holds at 9 of 10 or better, on at least 10 attempts (docs/task_spectrum.md)
CALLER = "the caller"
LOSS = 5.0                                 # life points lost during one unit that set the alarm (a hit is 10+)


class Danger(Exception):
    """Raised inside act() when going on would be harmful (life falling, something on me): the unit ends 'danger'."""


class Unit:
    name = ""; level = 0; needs = (); made_of = (); expect = ""; budget = 3.0; settle = 1.0

    def before(self, run, **target): return None                 # what I note before acting, for seen() to compare with
    def act(self, run, **target): pass
    def seen(self, run, before, **target): return True, ""


class Result:
    def __init__(self, unit, target, expected):
        self.unit, self.target, self.expected = unit, target, expected
        self.got, self.seen, self.why, self.blame, self.seconds, self.picture, self.parts = None, "", "", None, 0.0, None, []

    @property
    def ok(self): return self.got == DONE

    def as_dict(self):
        return dict(unit=self.unit, target=self.target, got=self.got, expected=self.expected, seen=self.seen, why=self.why,
                    seconds=round(self.seconds, 2), picture=self.picture, parts=[p.as_dict() for p in self.parts])


def owner(r):
    """Who owns the fix for this result (None when it is done). The level that notices is rarely the level that owns:
    a part that missed its own prediction owns it; if every part did what it predicted, the unit itself; if the unit was refused
    because what it needs was not known, or it was called again without reflecting, the caller; if a part does not hold yet, that part."""
    if r.got == DONE: return None
    if r.got == REFUSED: return r.blame or CALLER
    for p in r.parts:
        if p.got != DONE: return owner(p)
    return r.unit


class Board:
    """Successes of attempts per unit and mode. Only what was counted is known; nothing holds by declaration.

    The player's V&V lens (20 Dec): my failures were validation failures. So the modes are two kinds of evidence, never added up:
        practice, film = VERIFICATION and calibration (the code does what I specified; stand-ins and recordings)
        live           = VALIDATION (the outcome came in the real game)
    and a validation count belongs to the CONDITIONS it was earned in (`cond`: a short string from readings, e.g.
    "night, enemy near"). A unit that holds by day in quiet is unvalidated at night under attack: where() says so."""
    VALIDATION = ("live",)

    def __init__(self, path=BOARD, cond=None):
        self.path, self.cond = path, cond                          # cond: () -> conditions now, or None when not known
        try: self.d = json.load(open(path)) if path else {}
        except Exception: self.d = {}

    def count(self, name, mode, ok, cond=None):
        c = self.d.setdefault(name, {}).setdefault(mode, [0, 0]); c[0] += int(ok); c[1] += 1
        try: cond = cond or (self.cond() if self.cond else None)
        except Exception: cond = None
        w = self.d[name].setdefault("where", {}).setdefault(mode, {}).setdefault(cond or "conditions not known", [0, 0]); w[0] += int(ok); w[1] += 1
        self.d[name]["last"] = time.strftime("%Y-%m-%d")
        if self.path: json.dump(self.d, open(self.path, "w"), indent=1, sort_keys=True)

    def score(self, name, mode): return tuple(self.d.get(name, {}).get(mode, (0, 0)))

    def holds(self, name, mode):
        good, n = self.score(name, mode)
        if n >= MIN_N and good >= HOLD * n: return True
        # 21 Dec live: the board said "key ... night, light unknown, enemy unknown 9 of 10 HOLDS" and this gate refused the roof
        # with "16 of 20": the lump mixes in tries counted before conditions were recorded. Validation is by context of use
        # (the board's own rule), so live it also holds when it holds in the conditions I am in NOW.
        if mode == "live":
            try: return self.validated(name, self.cond()) if self.cond else False
            except Exception: return False
        return False

    def where(self, name, mode="live"):
        """{conditions: (good, n, holds)}: the domain this unit is validated in. Anything else is extrapolation."""
        return {c: (g, n, n >= MIN_N and g >= HOLD * n) for c, (g, n) in self.d.get(name, {}).get("where", {}).get(mode, {}).items()}

    def validated(self, name, cond):
        """Does it hold live in these very conditions? False also means: never tried there."""
        return self.where(name).get(cond, (0, 0, False))[2]


class Run:
    def __init__(self, units, mode="live", board=None, need=None, clock=time.time, sleep=time.sleep, picture=None, trace=None,
                 vitals=None, on_danger=None, alarm=None):
        self.vitals = vitals                                      # () -> dict(life=points or None, slain=bool): readings that hold
        self.on_danger = on_danger                                # what to do at once when the alarm goes (live: freeze the game)
        self.alarm = alarm                                        # why every call is refused now (kept between programs by the caller)
        self.units = {u.name: u for u in units}; self.mode = mode; self.board = board if board is not None else Board()
        self.need = need or (lambda names: [])                    # readers.need: [(name, why)] of the unknown ones
        self.clock, self.sleep, self.picture, self.trace = clock, sleep, picture, trace
        self.stack, self.missed, self.results, self.notes = [], set(), [], []

    def found(self, why):
        """I reflected on the last miss and this is the cause. Unlocks the missed calls; the note goes into the trace."""
        self.notes.append(why); self.missed.clear(); self.alarm = None
        if self.trace: self.trace(dict(found=why))

    def _end(self, r, got, seen="", why="", blame=None, t0=None):
        r.got, r.seen, r.why, r.blame = got, seen, why, blame
        if t0 is not None: r.seconds = self.clock() - t0
        if got != DONE and self.picture:
            try: r.picture = self.picture(r.unit)
            except Exception: pass
        if got != REFUSED: self.board.count(r.unit, self.mode, got == DONE)       # a refusal is not an attempt
        if not self.stack:
            self.results.append(r)
            if self.trace: self.trace(dict(r.as_dict(), owner=owner(r), mode=self.mode))
        return r

    def do(self, name, **target):
        u = self.units[name]; r = Result(name, target, u.expect); key = (name, json.dumps(target, sort_keys=True, default=str))
        if self.stack: self.stack[-1].parts.append(r)
        if self.alarm and not self.stack:
            return self._end(r, REFUSED, why=f"ALARM: {self.alarm}. Look, find out, then run.found(why)")
        v0 = self._vitals() if not self.stack else None
        if v0 and v0.get("slain"):
            self.alarm = "I am dead (the death text is on the screen)"
            return self._end(r, REFUSED, why=f"ALARM: {self.alarm}. Wait for the respawn, look, then run.found(why)")
        if key in self.missed:
            return self._end(r, REFUSED, why="it gave no outcome with this target: find out why first (run.found), do not retry")
        was = None if self.stack else next((k for k in sorted(self.missed) if k[0] == name), None)     # a part inside a unit is the unit's own business
        if was:
            return self._end(r, REFUSED, why=f"'{name}' gave no outcome before ({was[1]}); another target is the same unit: find out why first (run.found)")
        for p in u.made_of:
            if not self.board.holds(p, self.mode):
                good, n = self.board.score(p, self.mode)
                return self._end(r, REFUSED, why=f"its part '{p}' does not hold yet ({good} of {n}, {self.mode}): practise that first", blame=p)
        unknown = self.need(u.needs) if u.needs else []
        if unknown:
            return self._end(r, REFUSED, why="needs a look: " + "; ".join(f"{n} ({w})" for n, w in unknown))
        t0 = self.clock(); self.stack.append(r)
        try:
            before = u.before(self, **target)
            try:
                u.act(self, **target)
            except Danger as e:
                self.stack.pop(); self.missed.add(key); return self._end(r, DANGER, seen=str(e), t0=t0)
            except Exception as e:                                # a guard or a fault inside the act: no outcome, with what it said
                self.stack.pop(); self.missed.add(key); return self._end(r, NO_OUTCOME, seen=f"{type(e).__name__}: {e}", t0=t0)
            ok, saw = u.seen(self, before, **target); end = t0 + u.budget + u.settle
            while not ok and self.clock() < end:                 # the outcome may come a moment after the act
                self.sleep(.1); ok, saw = u.seen(self, before, **target)
        finally:
            if self.stack and self.stack[-1] is r: self.stack.pop()
        if any(p.got in (NO_OUTCOME, DANGER) for p in r.parts) and not ok:
            saw = saw or "a part missed"
        if not ok: self.missed.add(key)
        r = self._end(r, DONE if ok else NO_OUTCOME, seen=saw, t0=t0)
        if v0 is not None: self._watch(r, v0)
        return r

    def _vitals(self):
        try: return self.vitals() if self.vitals else None
        except Exception: return None

    def _watch(self, r, v0):
        """After a top-level unit: did I die, or lose life, while it ran? Then alarm, freeze, and nothing more until found()."""
        v1 = self._vitals()
        if not v1: return
        a, b = v0.get("life"), v1.get("life")
        if v1.get("slain"): self.alarm = f"I died during '{r.unit}'"
        elif a is not None and b is not None and a - b >= LOSS: self.alarm = f"life fell {a:.0f} -> {b:.0f} during '{r.unit}'"
        if self.alarm:
            r.why = (r.why + "; " if r.why else "") + "ALARM: " + self.alarm
            if self.trace: self.trace(dict(alarm=self.alarm, unit=r.unit, got=r.got))
            if self.on_danger:
                try: self.on_danger(self.alarm)
                except Exception: pass


def selftest():
    class Key(Unit):
        name, level, expect = "key", 0, "the slot I pressed is lit"
        def act(self, run, **t): world["slot"] = t["slot"] if world["keys_work"] else world["slot"]
        def seen(self, run, before, **t): return world["slot"] == t["slot"], f"slot {world['slot']} lit"
    class Dig(Unit):
        name, level, made_of, needs, expect, settle = "dig", 2, ("key",), ("lit",), "I sink one tile", 0.0
        def before(self, run, **t): return world["y"]
        def act(self, run, **t):
            if not run.do("key", slot=2).ok: return
            world["y"] += 1 if world["aim_far"] else 0
        def seen(self, run, before, **t): return world["y"] > before, f"y {before} -> {world['y']}"
    clock = [0.0]; tick = lambda: clock.__setitem__(0, clock[0] + .05) or clock[0]
    def run_(unknown=(), board=None):
        return Run([Key(), Dig()], mode="practice", board=board or b, need=lambda names: [(n, "not known") for n in names if n in unknown],
                   clock=tick, sleep=lambda s: None)
    world = dict(slot=1, y=0, keys_work=True, aim_far=True); b = Board(path=None)
    r = run_().do("dig", way="down"); assert r.got == REFUSED and owner(r) == "key" and "practise" in r.why, r.as_dict()   # parts must hold first
    for _ in range(10): assert run_().do("key", slot=2).ok                                                  # the lowest row is practised first
    assert b.holds("key", "practice") and not b.holds("key", "live")                                        # practice is not live proof
    r = run_(unknown=("lit",)).do("dig", way="down"); assert r.got == REFUSED and owner(r) == CALLER and "needs a look" in r.why   # unknown is not clear
    r = run_().do("dig", way="down"); assert r.ok and owner(r) is None and world["y"] == 1
    world["aim_far"] = False; R = run_()
    r = R.do("dig", way="down"); assert r.got == NO_OUTCOME and owner(r) == "dig", r.as_dict()               # parts did their job: the unit owns it
    r2 = R.do("dig", way="down"); assert r2.got == REFUSED and "do not retry" in r2.why                      # never retried
    r3 = R.do("dig", way="left"); assert r3.got == REFUSED and "another target is the same unit" in r3.why, r3.as_dict()   # 21 Dec: nor with another target
    assert b.score("dig", "practice") == (1, 2)                                                             # the refusal was not an attempt
    R.found("the pointer was near my own body"); world["aim_far"] = True; assert R.do("dig", way="down").ok   # after reflecting it may run
    world["keys_work"] = False; world["slot"] = 1
    r = run_().do("dig", way="down"); assert r.got == NO_OUTCOME and owner(r) == "key", (r.as_dict(), owner(r))   # a part missed: the part owns it
    world.update(keys_work=True, slot=1); vit = dict(life=100.0, slain=False); froze = []
    class Hurt(Key):
        name = "hurtkey"
        def act(self, run, **t): Key.act(self, run, **t); vit["life"] -= 30
    R = Run([Hurt()], mode="practice", board=b, clock=tick, sleep=lambda s: None, vitals=lambda: dict(vit), on_danger=froze.append)
    r = R.do("hurtkey", slot=3); assert r.ok and "ALARM" in r.why and froze and R.alarm, r.as_dict()          # the key worked, and I was hit
    r = R.do("hurtkey", slot=4); assert r.got == REFUSED and "ALARM" in r.why and vit["life"] == 70          # nothing more until I found out
    R.found("a zombie beside me: I practised in the open at night"); assert R.alarm is None
    vit["slain"] = True; r = R.do("hurtkey", slot=4); assert r.got == REFUSED and "dead" in r.why and vit["life"] == 70   # no keys while dead
    bb = Board(None, cond=lambda: world.get("cond"))                                                         # evidence belongs to its conditions
    world["cond"] = "day, quiet"
    for _ in range(10): bb.count("key", "live", True)
    world["cond"] = "night, enemy near"; bb.count("key", "live", False)
    assert bb.validated("key", "day, quiet") and not bb.validated("key", "night, enemy near") and not bb.validated("key", "under water")
    assert bb.score("key", "live") == (10, 11) and bb.where("key")["night, enemy near"] == (0, 1, False)
    bb.count("key", "practice", True); assert "practice" not in Board.VALIDATION and bb.where("key", "practice") == {"night, enemy near": (1, 1, False)}
    print("spine selftest: ALL OK")


if __name__ == "__main__":
    selftest()
