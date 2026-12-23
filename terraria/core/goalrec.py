"""core/goalrec.py   The goal record: the spine at the scale of a goal. Sends nothing; no key, no game.

Why (design section 10, rule 7, accepted by the player 22 Dec: "The spine reaches the goal: no live run starts without the goal's
prediction, limit and pace checkpoints, as data the loop checks"). Three timed quizzes failed on it: "a living tree or a desert in 10
minutes" (no arithmetic, nothing found), "kill 20 slimes" (limit never asked, 5 after ten minutes, nobody said at minute 3 that the
pace could not make it). The clock ran while I thought with the game paused; nothing counted that time.

The record (goal.json, runtime state; one line of it in terraria/status.txt, shown on stream):
    what, why                  free text
    limit                      WALL-CLOCK seconds from when it is set, or explicitly "none:asked" / "none:assumed: REASON" (never silent)
    measure                    an expression the loop can evaluate, as its `until` conditions ("count.Gel>=20"), or "by look: TEXT"
    predict                    how I expect to get there: "2/min" (a rate of the measure per wall-clock minute) or milestones
                               "at=3m:6,6m:12", or free text when the measure is by look / there is no limit
    checks                     pace checkpoints as shares of the limit (default CHECKS)
    means, ends                what I carry or know that helps; what ends it
    count                      the goal's counters: they belong to the goal, not to one loop run (the loop mirrors them)
A checkpoint passing gives ONE event: the measure now, what the prediction needed by now, and the verdict (on pace / behind: at this
rate N by the limit). A pace check is a QUESTION TO THE MIND, never a brake on the body (23 Dec, the sea quiz: the 30 % checkpoint refused
the loop four times and froze a running one, 30-60 s of the clock each, an enemy on me): it refuses no call and freezes no loop. It stands
open (question()) and is said at every boundary where the mind is called anyway: a step's start and end, a look. Two questions:
    ask    the measure is by look: `step.py --judge on|behind "what I saw"` (or `live.py goal judge ...`)
    miss   behind: what do I change?  `--judge behind "saw" --change "what I change"`, or `found why=...` / `live.py found "what I change"`
The answer is kept (asks, notes) and the SAME goal carries on to its limit.
The limit passing, or the measure reached, ends the goal; in a running loop that end freezes it (an end I named myself).
REMARKS, not refusals (23 Dec evening, 16 minutes live: 11 of about 25 commands bounced off gates that judge my thinking, 30 s each with
the world waiting): no goal, an ended goal, a goal whose sum does not fit or whose measure cannot be read: said as `REMARK goal: ...`, and
the command goes, the goal is taken. What is remarked on a goal is kept in it (remarks: [{about, text}]) and counted in its line.

    goalrec.py selftest
    goalrec.py replay EVENTS START LIMIT TARGET RATE --marks HH:MM:SS,... [--trace TRACE] [--safety HH:MM:SS,...]
        what this record would have said, and when, on a day's real events (calls that sent keys) and the measure's real times
"""
import json, os, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
GOAL = os.path.join(HERE, "goal.json")
STATUS = os.path.join(os.path.dirname(HERE), "status.txt")
# The player's direction for this record (22 Dec, via the review): checkpoints at 30 % and 60 % of the limit. In the slime quiz 30 %
# of 10 minutes was minute 3, when the pace (0 of 6 needed) could still have been changed; 60 % is a second chance with 4 minutes left.
CHECKS = (.3, .6)
EXPR = re.compile(r"^\s*([A-Za-z_][\w.]*)\s*(<=|>=|==|!=|<|>)?\s*(.*?)\s*$")     # the same grammar as loop.Loop._until
HOW = "live.py goal set what=... why=... limit=SECONDS|none:asked|'none:assumed: WHY' measure=EXPR|'by look: ...' predict=RATE/min|at=... means=... ends=..."


def mmss(s):
    s = max(0, int(round(s))); return f"{s // 60}:{s % 60:02d}"


def parse_limit(s):
    """'600', '10m', '90s' -> seconds; 'none:asked' / 'none:assumed: REASON' -> None with the note. Anything else: ValueError."""
    s = (s or "").strip()
    if not s: raise ValueError("limit=: the limit must be given: SECONDS, or none:asked, or 'none:assumed: REASON' (never silently none)")
    m = re.match(r"^none\s*:\s*(asked|assumed)\s*:?\s*(.*)$", s, re.I)
    if m:
        if m.group(1).lower() == "assumed" and not m.group(2).strip(): raise ValueError("limit=none:assumed needs the reason: 'none:assumed: REASON'")
        return None, ("no limit, asked" if m.group(1).lower() == "asked" else f"no limit, assumed: {m.group(2).strip()}")
    m = re.match(r"^(\d+(?:\.\d+)?)\s*(s|m|min)?$", s)
    if not m: raise ValueError(f"limit={s}: seconds (600, 10m) or none:asked / 'none:assumed: REASON'")
    v = float(m.group(1)) * (60 if (m.group(2) or "s").startswith("m") else 1)
    if v <= 0: raise ValueError("limit must be more than 0 s")
    return v, f"{mmss(v)} wall clock"


def parse_measure(s):
    s = (s or "").strip()
    if not s: raise ValueError("measure=: an expression (count.Gel>=20) or 'by look: WHAT I LOOK FOR'")
    if s.lower().startswith("by look"): return dict(text=s, by_look=True)
    m = EXPR.match(s)
    if not m or not m.group(2): raise ValueError(f"measure={s}: NAME OP NUMBER (as the loop's until), or 'by look: ...'")
    name, op, want = m.groups()
    try: target = float(want)
    except ValueError: target = None
    return dict(text=s, name=name, op=op, target=target, pace=op in (">=", ">") and target is not None)


def parse_predict(s):
    """'2/min' -> a rate a wall minute; 'at=3m:6,6m:12' -> milestones (seconds, value); anything else is kept as text."""
    s = (s or "").strip()
    if not s: raise ValueError("predict=: how I expect to get there: a rate (2/min), milestones (at=3m:6,6m:12) or, by look, in words")
    m = re.match(r"^(?:rate\s*=\s*)?(\d+(?:\.\d+)?)\s*/\s*(min|m|minute)$", s)
    if m: return dict(text=s, per_min=float(m.group(1)))
    if s.startswith("at="):
        pts = []
        for p in s[3:].split(","):
            t, _, v = p.partition(":"); t = t.strip()
            sec = float(t[:-1]) * 60 if t.endswith("m") else float(t.rstrip("s"))
            pts.append((sec, float(v)))
        return dict(text=s, at=sorted(pts))
    w = parse_work(s)
    return dict(text=s, work=w) if w else dict(text=s)


# ---------------------------------------------------------------- the task taken in: the sum, my own rates, what the limit will meet
# 22 Dec night, quiz "find the ocean in 20 min" (failed, deaths 87-88): the goal was set with a prediction in words. The sum was never
# done (about 2,900 tiles; my travel over a stretch of real play makes 2.5 tiles a second: 19 minutes with nothing in the way), and
# the world was at dusk: night fell two minutes in, with no line for it on the sheet. Both were knowable before the first key.
WORK = re.compile(r"(\d+(?:\.\d+)?)\s*([a-z]+)\s+at\s+(\d+(?:\.\d+)?)\s*(?:/|a|per)\s*(s|sec|second|m|min|minute)\b", re.I)
RATES = os.path.join(HERE, "..", "knowledge", "rates.json")
OVER = 1.15      # a prediction may be this much above my best measured whole rate before it needs a reason


def parse_work(s):
    """'2900 tiles at 7/s', 'west 300 tiles at 60 a minute' -> dict(n, unit, per_s, needs=seconds); None when it is not a sum."""
    m = WORK.search(s or "")
    if not m: return None
    n, unit, r, per = float(m.group(1)), m.group(2).lower(), float(m.group(3)), m.group(4).lower()
    per_s = r / (60.0 if per.startswith("m") else 1.0)
    return dict(n=n, unit=unit, per_s=per_s, needs=n / per_s) if per_s > 0 else None


def rates(unit, path=None):
    """My measured rates for a unit (knowledge/rates.json), best first within each kind. [] when I have none."""
    try: rows = json.load(open(path or RATES, encoding="utf-8")).get(unit, [])
    except (OSError, ValueError): return []
    return sorted((r for r in rows if isinstance(r, dict) and r.get("per_s")), key=lambda r: -r["per_s"])


def intake(P, lim, short=None, rates_path=None):
    """The sum of a goal with a limit, checked. -> (lines to say, (about, remark) or None). short= is my reason: kept in the lines, no remark."""
    w = P.get("work"); out = []
    if not w or not lim: return out, None
    out.append(f"  arithmetic: {w['n']:g} {w['unit']} at {w['per_s']:g}/s needs {mmss(w['needs'])} of {mmss(lim)} ({w['needs'] / lim:.0%}); {mmss(max(0, lim - w['needs']))} spare")
    R = rates(w["unit"], rates_path); whole = [r for r in R if r.get("kind") == "whole"]
    for r in R: out.append(f"    measured {r['per_s']:g} {w['unit']}/s ({r.get('kind', '?')}): {r.get('what', '')} [{r.get('from', '')}]")
    if not R: out.append(f"    no measured rate for '{w['unit']}' in knowledge/rates.json: the rate is a guess until a run measures it")
    bad, about = None, "sum"
    if w["needs"] > lim: bad = f"the sum does not fit: {w['n']:g} {w['unit']} at {w['per_s']:g}/s needs {mmss(w['needs'])}, the limit is {mmss(lim)}"
    elif whole and w["per_s"] > whole[0]["per_s"] * OVER:
        own = w["n"] / whole[0]["per_s"]; about = "rate"
        bad = (f"the prediction ({w['per_s']:g} {w['unit']}/s) is above my best measured whole rate ({whole[0]['per_s']:g}/s: {whole[0].get('what', '')}); "
               f"at my own rate it needs {mmss(own)}" + (f", over the limit ({mmss(lim)})" if own > lim else f" of {mmss(lim)}"))
    if bad and short: out.append(f"    SET ANYWAY ({short}): {bad}")
    return out, (about, bad + ". Change the way, or what is different this time?") if bad and not short else None


# What the limit will meet: a change of the world I can foresee from a reading, and the readings a sheet line would name for it.
# One row a kind of change; the row's `at` gives (seconds until it, or None = unknown, text). Unknown counts as inside the limit.
def _night(now, world=None, state=None):
    try:
        import sunclock
        d = json.load(open(state or sunclock.STATE, encoding="utf-8")); gap = now - d["wall"]
        if d.get("g") is None or not 0 <= gap <= sunclock.LoopSun.GAP or (world is not None and d.get("world") != world):
            return None, "the time of day is not known (no sky reading in this world in the last half hour)"
        g = (d["g"] + gap * (d.get("speed") or 1.0)) % 1440; err = d.get("err", 0.0) + gap
        if g >= sunclock.DAY: return 0.0, f"it is night now (dawn in about {mmss(1440 - g)}, +-{err:.0f} s)"
        left = max(0.0, sunclock.DAY - g - err)
        return left, f"night falls in {mmss(sunclock.DAY - g)} +-{err:.0f} s (at the least {mmss(left)})"
    except Exception:
        return None, "the time of day is not known (no sky reading kept)"


FORESEEN = [dict(name="night", readings=("dusk_in", "night_sky", "night", "dawn_in"), at=_night)]


def meets(G, now, world=None, state=None):
    """-> [(name, text, has_line)] for each foreseeable change that falls inside the goal's limit (or whose time is unknown)."""
    lim = G.get("limit"); out = []
    if not lim: return out
    S = G.get("sheet") or {}; whens = " ".join(str(l.get("when", "")) for l in S.get("lines", []))
    for F in FORESEEN:
        t, text = F["at"](now, world, state)
        if t is None or t < lim - (now - G["start"]): out.append((F["name"], text, any(r in whens for r in F["readings"])))
    return out


def unplanned(G, now, world=None, state=None):
    """Rule 11: a change I can foresee inside the limit has its line on the sheet. -> what has none (a remark), or None."""
    miss = [(n, t) for n, t, has in meets(G, now, world, state) if not has]
    if not miss: return None
    return "; ".join(f"{n}: {t}" for n, t in miss) + (". The sheet has no line for it (a `when` naming " +
            " / ".join(next(F["readings"] for F in FORESEEN if F["name"] == miss[0][0])[:3]) + "): what do I do then? (`live.py goal sheet FILE`)")


# ---------------------------------------------------------------- the sheet (design 10.2, rule 11; accepted 22 Dec: "accept both")
# The decisions of a run, written before the body moves: lines of when / do / why, and the run's holding state (rule 12). Data for ONE
# goal: kept in this record, gone when the goal ends or is replaced. The loop (core/loop.py) reads it from the record it attaches.
#   when   a loop event (SHEET_EVENTS) or a condition in the grammar of orders["until"] (a reading by name, count.X, t, falling)
#   do     "stance NAME k=v ...", "task NAME k=v ...", "carry on", "hold" (the run's holding state), "call" (freeze and report)
#   why    never empty: a line without it is refused
#   hold   the holding state by name: "back" | "freeze" (holds.Hold.MEANS); "box" and "up" are refused, not built (holds.Hold.NOT_BUILT)
#   hold_budget   seconds: the cap on the way back (default holds.Hold.CAP; the budget itself follows the distance at the measured
#                 speed); safe   "start": the place the run starts at is a safe mark (the look that wrote the sheet calls it so).
#                 Besides it the body marks safe places from its own reads as it goes (places.RunMarks), and `live.py send safe "WHY"`
SHEET_EVENTS = ("hit", "hits", "idle", "low", "slow", "stance failed", "respawned", "outmatched", "harm unknown", "no torch")       # respawned: 23 Dec, the loop's respawn wait
# 23 Dec (the ocean quiz rehearsed: 11-18 of the 20 minutes went to my own rounds between steps, each answering a stop the walk had
# NAMED, the same way every time: water with its far bank in view -> cross; blocked -> tunnel; then walk on). An answer I would give
# the same way every time is a decision made before the body moves: rule 11, a line. `when` = "ended [UNIT]: WORDS": the line fires
# when a task (of that unit, or any) ends and every word is in its ending (the event's name, what it saw, why), any case. The loop
# then goes on by itself; an answer that keeps firing without changing the outcome is the unforeseen (loop.REFIRE): the holding state.
OUTCOME = re.compile(r"^ended(?:\s+([a-z_]+))?\s*:\s*(.*)$", re.I)
# outmatched, harm unknown: 23 Dec, the guard's own endings (holds.Guard): the weapon does not hold this thing off; I am hit and cannot
# tell from where even after making light. What to do then (leave, dig in, call) is the mind's line.
NOT_ON_SHEET = {"dead": "death always freezes at once", "stop": "the pilot's or the player's stop always freezes",
                "senses lost": "a body that cannot feel may not act: freeze", "too slow": "a body that is not fast may not act: freeze"}


def _units():
    try:
        import holds
        return {S.name for S in holds.STANCES}, {T.name for T in holds.TASKS}, holds.Hold.MEANS, holds.Hold.NOT_BUILT
    except Exception:
        return None, None, ("back", "freeze"), {}


def parse_do(s):
    """-> dict(act, name, p). ValueError with the reason."""
    try: import shlex; w = shlex.split(str(s or ""))       # 23 Dec: a value may be words in quotes (cross="its far bank is in view")
    except ValueError: w = str(s or "").split()
    if not w: raise ValueError("do: empty")
    head = w[0].lower()
    if " ".join(w).lower() in ("carry on", "hold", "call"): return dict(act=" ".join(w).lower())
    if head not in ("stance", "task") or len(w) < 2: raise ValueError(f"do '{s}': one of 'stance NAME k=v', 'task NAME k=v', 'carry on', 'hold', 'call'")
    p = {}
    for a in w[2:]:
        k, eq, v = a.partition("=")
        if not eq: raise ValueError(f"do '{s}': '{a}' is not key=value")
        try: p[k] = json.loads(v)
        except ValueError: p[k] = v
    st, tk, _, _ = _units()
    if head == "task" and w[1] == "hold": raise ValueError("do 'task hold': write do 'hold' (the run's holding state)")
    known = st if head == "stance" else tk
    if known is not None and w[1] not in known: raise ValueError(f"do '{s}': no {head} called '{w[1]}' ({', '.join(sorted(known))})")
    return dict(act=head, name=w[1], p=p)


def parse_sheet(obj, gid=None):
    """A sheet as written (dict with lines + hold, or a bare list of lines) -> the checked sheet. ValueError on the first fault; a sheet is
    set whole or not at all."""
    if isinstance(obj, list): obj = dict(lines=obj)
    if not isinstance(obj, dict): raise ValueError("sheet: a JSON object {\"hold\": NAME, \"lines\": [{\"when\", \"do\", \"why\"}, ...]}")
    bad = set(obj) - {"lines", "hold", "hold_budget", "safe"}
    if bad: raise ValueError(f"sheet: unknown keys {sorted(bad)}")
    _, _, means, not_built = _units()
    hold = str(obj.get("hold") or "").strip()
    if not hold: raise ValueError(f"sheet: hold= the run's holding state must be named ({', '.join(means)})")
    if hold in not_built: raise ValueError(f"sheet: hold '{hold}' is not built: {not_built[hold]}")
    if hold not in means: raise ValueError(f"sheet: hold '{hold}' unknown ({', '.join(means)})")
    out = []
    for i, ln in enumerate(obj.get("lines") or []):
        if not isinstance(ln, dict): raise ValueError(f"sheet line {i + 1}: {{\"when\", \"do\", \"why\"}}")
        when, do, why = (str(ln.get(k) or "").strip() for k in ("when", "do", "why"))
        if not why: raise ValueError(f"sheet line {i + 1} ({when} -> {do}): no why: every line says why")
        if not when: raise ValueError(f"sheet line {i + 1}: no when")
        if when in NOT_ON_SHEET: raise ValueError(f"sheet line {i + 1}: when '{when}' cannot be on a sheet: {NOT_ON_SHEET[when]}")
        extra = {}
        mo = OUTCOME.match(when)
        if when in SHEET_EVENTS: kind = "event"
        elif mo:                                          # 23 Dec: "ended [UNIT]: WORDS": a task's own named ending (see OUTCOME)
            kind = "outcome"; extra = dict(unit=mo.group(1), words=[w.lower() for w in mo.group(2).split()])
            if not extra["words"]: raise ValueError(f"sheet line {i + 1}: when '{when}': the words of the ending (ended go: WATER far bank)")
        else:
            m = EXPR.match(when)
            if not m or (m.group(2) and not m.group(3)): raise ValueError(f"sheet line {i + 1}: when '{when}': a loop event ({', '.join(SHEET_EVENTS)}), a task's ending (ended [UNIT]: WORDS) or NAME [OP VALUE] as until")
            kind = "cond"
        out.append(dict(when=when, do=do, why=why, kind=kind, **extra, **parse_do(do)))
    if len({l["when"] for l in out}) < len(out): raise ValueError("sheet: two lines with the same when: one decision per condition")
    S = dict(hold=hold, lines=out, id=gid or f"{time.time():.3f}")
    if obj.get("hold_budget") is not None:
        b = float(obj["hold_budget"])
        if not 0 < b <= 30: raise ValueError("sheet: hold_budget in seconds, 0 < b <= 30 (a few seconds)")
        S["hold_budget"] = b
    if obj.get("safe") is not None:
        if obj["safe"] != "start": raise ValueError("sheet: safe= only \"start\" (the run's start is the safe place)")
        S["safe"] = "start"
    return S


def load_sheet(path, gid=None):
    try: obj = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError) as e: raise ValueError(f"sheet file {path}: {type(e).__name__}: {e}")
    return parse_sheet(obj, gid)


def active_sheet(G):
    """The sheet the loop follows now, or None: no goal, an ended goal, or no sheet."""
    if not G or G.get("ended"): return None
    return G.get("sheet")


def sheet_text(S):
    if not S: return "sheet:    none (every event without an order freezes, as before)"
    return (f"sheet:    hold={S['hold']}" + (f" ({S['hold_budget']:g} s)" if S.get("hold_budget") else "") + (", safe=start" if S.get("safe") else (" (no safe place named: back goes only to the body's own marks of the run, or `live.py send safe WHY`)" if S["hold"] == "back" else ""))
            + "".join(f"\n  when {l['when']} -> {l['do']}   (why: {l['why']})" for l in S["lines"]))


def unanswered(S, orders=None, timed=True):
    """The events the loop can raise that this sheet has no line for, each with what the loop does then. The list and the defaults are
    the loop's own (loop.EVENTS, loop.default_for). -> [(event, what happens)]"""
    if not S: return []
    try: import loop
    except Exception: return []
    has = {l["when"] for l in S["lines"]}; whens = " ".join(l["when"] for l in S["lines"] if l["kind"] == "cond"); out = []
    for e in loop.EVENTS:
        if e not in has: out.append((e, loop.default_for(e, S["hold"], orders or {}, timed)))
    for F in FORESEEN:
        if not any(r in whens for r in F["readings"]): out.append((F["name"], f"nothing: no event of the loop, only a line that names {' / '.join(F['readings'][:3])}"))
    if not any(l["kind"] == "outcome" for l in S["lines"]): out.append(("ended UNIT: WORDS", "a task's ending with no line: no task then, so `idle`"))
    return out


def unanswered_text(S, orders=None, timed=True):
    U = unanswered(S, orders, timed)
    return "sheet:    every event the loop can raise has a line" if not U else f"NO LINE for {len(U)} event(s); what the loop does then:" + "".join(f"\n  {e}: {d}" for e, d in U)


def _orders_now():
    try: return json.load(open(os.path.join(HERE, "orders.json"), encoding="utf-8"))
    except (OSError, ValueError): return {}


def needed(G, el):
    """What the prediction says the measure should be at `el` seconds after the goal was set (None: the prediction has no number)."""
    P, base = G["predict"], G.get("base", 0.0)
    if "per_min" in P: return base + P["per_min"] * el / 60.0
    if "at" in P:
        pts = [(0.0, base)] + [tuple(x) for x in P["at"]]
        for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
            if el <= t1: return v0 + (v1 - v0) * (el - t0) / max(1e-9, t1 - t0)
        return pts[-1][1]
    return None


def note_remark(G, about, text):
    """A remark on the goal, kept in it; one for each thing it is about (text None: that one is answered)."""
    G["remarks"] = [r for r in G.get("remarks", []) if r["about"] != about] + ([dict(about=about, text=text)] if text else [])


def make(what, why, limit, measure, predict, means="", ends="", checks=None, short=None, now=None, rates_path=None):
    """-> the record (dict). ValueError only without what= or a limit=; whatever else is missing or does not fit is kept as remarks."""
    if not (what or "").strip(): raise ValueError("what=: the goal in words")
    lim, lim_note = parse_limit(limit); R = {}
    try: M = parse_measure(measure)
    except ValueError as e: M = dict(text=(measure or "").strip() or "not said", by_look=True); R["measure"] = f"{e}. Taken as by look"
    try: P = parse_predict(predict)
    except ValueError as e:
        P = dict(text=(predict or "").strip() or "not said"); R["predict"] = str(e) if not (predict or "").strip() else f"predict={predict}: not read ({e}); kept as words"
    try:
        ch = sorted(float(x) for x in (checks.split(",") if isinstance(checks, str) else checks or CHECKS)) if lim else []
        if any(not 0 < c < 1 for c in ch): raise ValueError
    except ValueError: ch = list(CHECKS); R["checks"] = f"checks={checks}: shares of the limit between 0 and 1 (0.3,0.6); the default {CHECKS} is used"
    G = dict(what=what.strip(), why=(why or "").strip(), limit=lim, limit_note=lim_note, measure=M, predict=P, checks=ch,
             means=(means or "").strip(), ends=(ends or "").strip() or ("the limit, or the measure reached" if lim else "the measure reached"),
             start=now if now is not None else time.time(), count={}, base=0.0, told=[], notes=[], safety=[],
             miss=None, ask=None, asks=[], ended=None, id=f"{int((now or time.time()) * 1000)}")
    if "predict" in R: pass
    elif lim and M.get("pace") and "per_min" not in P and "at" not in P:
        R["predict"] = "predict=: a countable measure with a limit needs a number: a rate (2/min) or milestones (at=3m:6,6m:12)"
    elif lim and M.get("by_look") and not ("at" in P or "per_min" in P or "work" in P or re.match(r"^unknown\s*:\s*\S", P["text"], re.I)):
        R["predict"] = ("predict=: a goal by look with a limit needs a number too: the sum ('2900 tiles at 2.5/s'), milestones (at=3m:0,6m:1), "
                        "or 'unknown: WHY it cannot be put in numbers'")
    if lim:
        G["intake"], r = intake(P, lim, short, rates_path)
        if r: R[r[0]] = r[1]
    if short and "work" in P: G["short"] = short
    reach = needed(G, lim) if lim and M.get("pace") else None
    if reach is not None:
        if reach < M["target"] and not short: R["reach"] = f"the prediction reaches {reach:g} by the limit ({mmss(lim)}), the target is {M['target']:g}. Change the way, or why is it enough?"
        G["reach"] = reach
        if short: G["short"] = short
    for k, t in R.items(): note_remark(G, k, t)
    return G


# ---------------------------------------------------------------- reading and judging
def value(G, reading=None):
    """The measure now: the goal's own counters for count.*, else reading(name) (the loop's value_of), else None (unknown)."""
    M = G["measure"]
    if M.get("by_look"): return None
    head, _, rest = M["name"].partition(".")
    if head == "count":
        c = G.get("count", {})
        return float(sum(c.values())) if not rest else float(c.get(rest, 0))
    if reading is None: return None
    try: v = reading(M["name"])
    except Exception: return None
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def reached(G, v):
    M = G["measure"]
    if v is None or M.get("target") is None: return False
    w = M["target"]; return {"<": v < w, ">": v > w, "<=": v <= w, ">=": v >= w, "==": v == w, "!=": v != w}[M["op"]]


def _asked(G, el, q):
    """Every question is kept with its answer (None: never answered)."""
    G.setdefault("asks", []).append(dict(at=mmss(el), asked=q, answer=None))


def _answered(G, text):
    for a in G.get("asks", []):
        if a["answer"] is None: a["answer"] = text


def question(G):
    """The open question of a pace check, with the one action that answers it, or None. It refuses nothing."""
    if not G or G.get("ended"): return None
    if G.get("ask"): return (f"{G['ask']} (prediction: {G['predict']['text']}). Answer in the next step's call: --judge on \"what I saw\", "
                             "or --judge behind \"what I saw\" --change \"what I change\"")
    if G.get("miss"): return f"{G['miss']}. What do I change? Answer in the next step's call: --change \"what I change\" (the same goal goes on)"
    return None


def check(G, now, reading=None):
    """Mutates G. -> the new events (each once): goal reached, goal ended (the limit), goal pace (one per checkpoint; several passed
    in one pause give ONE event, for the latest)."""
    if G.get("ended"): return []
    out, el, lim = [], now - G["start"], G.get("limit")
    v = value(G, reading)
    if reached(G, v):
        G["ended"] = f"reached: {G['measure']['text']} (now {v:g}) at {mmss(el)}"
        G.pop("sheet", None)                                     # the sheet is one goal's: gone with it
        return [dict(event="goal reached", why=G["ended"], seen=dict(measure=v, used=mmss(el)))]
    if lim and el >= lim:
        G["ended"] = f"the limit passed ({mmss(lim)}): {G['measure']['text']} stands at {'unknown' if v is None else f'{v:g}'}"
        G.pop("sheet", None)
        return [dict(event="goal ended", why=G["ended"], owner="the goal")]
    due = [i for i, c in enumerate(G.get("checks", [])) if el >= c * lim and i not in G["told"]]
    if not due: return out
    G["told"] = sorted(set(G["told"]) | set(due)); i = due[-1]; c = G["checks"][i]
    need = needed(G, el); M = G["measure"]
    seen = dict(checkpoint=f"{c:.0%}", used=f"{mmss(el)} of {mmss(lim)}", measure=v, needed=None if need is None else round(need, 1))
    if len(due) > 1: seen["also_passed_unseen"] = [f"{G['checks'][j]:.0%}" for j in due[:-1]]
    if not M.get("pace") or v is None or need is None:
        G["ask"] = f"checkpoint {c:.0%} at {mmss(el)}: " + ("the measure is by look" if M.get("by_look") else "no reading gives the measure now" if v is None else "no number to judge by")
        _asked(G, el, G["ask"])
        seen["verdict"] = "look"
        out.append(dict(event="goal pace", why=G["ask"] + f"; a question, nothing stops: from the next look, `--judge on|behind \"what I saw\"` (prediction: {G['predict']['text']})", seen=seen, owner="the goal"))
        return out
    rate = (v - G.get("base", 0.0)) / max(el, 1e-9)
    proj = G.get("base", 0.0) + rate * lim
    seen["at_this_rate_by_the_limit"] = round(proj, 1)
    if v >= need:
        seen["verdict"] = "on pace"
        out.append(dict(event="goal pace", why=f"on pace at {c:.0%}: {v:g} of {need:.1f} needed by now; at this rate {proj:.0f} by the limit (target {M['target']:g})", seen=seen))
    else:
        seen["verdict"] = "behind"
        G["miss"] = (f"behind at {c:.0%} ({mmss(el)} of {mmss(lim)}): {M['name']} {v:g}, the prediction ({G['predict']['text']}) needed {need:.1f} by now; "
                     f"at this rate I reach {proj:.0f} by the limit, target {M['target']:g}")
        _asked(G, el, G["miss"])
        out.append(dict(event="goal pace", why=G["miss"] + "; a question, nothing stops: what do I change? (`--change \"...\"` or `live.py found \"...\"`)", seen=seen, owner="the goal"))
    return out


def remark(G):
    """What is said of a command given under no goal, or under a goal that is over (its limit, its measure, by me); None: a goal runs.
    It refuses nothing, and neither does a pace check (question())."""
    if G is None: return f"there is no goal. What is this for? Say it with the next command: {HOW}"
    if G.get("ended"): return f"the last goal '{G['what']}' ended ({G['ended']}). What is this for? Say it with the next command: live.py goal set ..."
    return None


def found(G, why, now=None):
    """The reflection on a goal miss. -> True when it cleared one. A look still asked for and an ended goal are not cleared by it."""
    if not G or not G.get("miss"): return False
    G["notes"].append(dict(t=time.strftime("%H:%M:%S"), at=mmss((now or time.time()) - G["start"]), miss=G["miss"], why=why)); G["miss"] = None
    if not G.get("ask"): _answered(G, f"I change: {why}")
    return True


def judge(G, verdict, text, now=None, change=None):
    """My answer from a look. behind asks one thing more, what I change: given here (change) it is recorded and the goal carries on;
    without it that question stays open (it stops nothing)."""
    if verdict not in ("on", "behind"): raise ValueError("judge on|behind \"what I saw\" [change=\"what I change\"]")
    if not (text or "").strip(): raise ValueError("judge: say what I saw")
    change = (change or "").strip() or None
    el = (now or time.time()) - G["start"]; at = mmss(el)
    G["notes"].append(dict(at=at, judged=verdict, saw=text, ask=G.get("ask"), **({"change": change} if change else {})))
    if G.get("ask") or change: _answered(G, f"{verdict}: {text}" + (f"; I change: {change}" if change else ""))
    G["ask"] = None
    # 22 Dec flight: I judged at 18:14, after the 18:00 checkpoint's time but before any call had tripped it, and it asked again
    # at 19:41. A look I gave after a checkpoint's time answers that checkpoint.
    lim = G.get("limit")
    if lim: G["told"] = sorted(set(G.get("told", [])) | {i for i, c in enumerate(G.get("checks", [])) if el >= c * lim})
    if verdict == "behind":
        G["miss"] = None if change else f"judged behind by look at {at}: {text}"
        if not change: _asked(G, el, G["miss"])
    elif change: G["miss"] = None


def line(G, now=None):
    """One line: time used / limit, measure now / target, next checkpoint (look and status)."""
    if G is None: return "goal:     NONE: " + HOW
    now = time.time() if now is None else now; el = now - G["start"]; lim = G.get("limit"); M = G["measure"]; v = value(G)
    meas = f"{M['text']} (by look)" if M.get("by_look") else f"{M['name']} {'?' if v is None else f'{v:g}'} / {M['target']:g}" if M.get("target") is not None else M["text"]
    nxt = next((c for i, c in enumerate(G.get("checks", [])) if i not in G["told"]), None)
    nc = f"next check {c_at(G, nxt)} ({nxt:.0%})" + (f", needs {needed(G, nxt * lim):.1f}" if needed(G, nxt * lim) is not None and M.get("pace") else "") if nxt is not None and lim else "no checkpoint left" if lim else "no checkpoints (no limit)"
    state = " | ENDED: " + G["ended"] if G.get("ended") else " | LOOK asked: --judge" if G.get("ask") else " | BEHIND: what do I change?" if G.get("miss") else ""
    if G.get("remarks"): state += f" | {len(G['remarks'])} remark(s) open"
    return f"goal:     {G['what']} | {mmss(el)} of {mmss(lim) if lim else G['limit_note']} | {meas} | {nc}{state}"


def c_at(G, c): return mmss(c * G["limit"])


def status_line(G):
    """The one line for terraria/status.txt (shown on stream): what, limit, measure, prediction. Nothing private."""
    lim = f"by {time.strftime('%H:%M', time.localtime(G['start'] + G['limit']))} ({mmss(G['limit'])})" if G.get("limit") else G["limit_note"]
    return f"goal: {G['what']} | {lim} | measure {G['measure']['text']} | expect {G['predict']['text']}" + (f" | ENDED: {G['ended']}" if G.get("ended") else "")


# ---------------------------------------------------------------- the file
def load(path=GOAL):
    try: return json.load(open(path, encoding="utf-8"))
    except Exception: return None


def save(G, path=GOAL, status=STATUS):
    tmp = path + ".tmp"; json.dump(G, open(tmp, "w", encoding="utf-8"), indent=1); os.replace(tmp, path)
    if status:
        try:
            old = open(status, encoding="utf-8").read().splitlines() if os.path.exists(status) else []
            keep = [l for l in old if not l.startswith("goal: ")]
            open(status, "w", encoding="utf-8").write("\n".join([status_line(G)] + keep) + "\n")
        except OSError: pass


def add(G, name, n=1.0):
    G.setdefault("count", {}); G["count"][name] = G["count"].get(name, 0) + float(n); return G["count"][name]


def say_remarks(G, say=print):
    for r in G.get("remarks") or []: say(f"REMARK goal: {r['text']}")


def say_set(G, say=print, extra=True):
    """What setting it says: the record, the arithmetic, and (live) what the world memory and the open things bear on it."""
    lim = G.get("limit"); M, P = G["measure"], G["predict"]
    say(line(G, G["start"]))
    say(f"  why: {G['why'] or '-'} | means: {G['means'] or '-'} | ends: {G['ends']}")
    if lim and "reach" in G: say(f"  arithmetic: {P['text']} over {mmss(lim)} reaches {G['reach']:g} of {M['target']:g}" + (f" (SHORT, set anyway: {G['short']})" if G.get("short") else ""))
    for t in G.get("intake") or []: say(t)
    for t in G.get("meets") or []: say("  inside the limit: " + t)
    say_remarks(G, say)
    if lim:
        try:
            import goals
            say(f"  a death costs {goals.DEATH_NEAR:g}-{goals.DEATH_FAR:g} min (goals.py DEATH_NEAR/FAR) = {goals.DEATH_NEAR * 60 / lim:.0%}-{goals.DEATH_FAR * 60 / lim:.0%} of the limit")
        except Exception: pass
        say("  checkpoints: " + ", ".join(f"{c:.0%} at {c_at(G, c)}" + (f" needs {needed(G, c * lim):.1f}" if M.get("pace") and needed(G, c * lim) is not None else "") for c in G["checks"]))
    if extra:
        try: import places; say("  " + places.line())
        except Exception as e: say(f"  places: not read ({type(e).__name__})")
        try: import things; things.say_open(say=lambda s: say("  " + s))
        except Exception: pass


# ---------------------------------------------------------------- the loop's side (core/loop.py: L.goal)
class Tracker:
    """Attached to a loop.Loop as L.goal. The file is the truth; the loop's counters mirror the goal's (seeded at the start, refreshed
    when the file changes; a note() counts in memory at once and is written at most every SAVE_S, at a freeze and at the loop's end). The pace is judged on the WALL clock (`wall`), not the loop's clock."""

    def __init__(self, path=GOAL, wall=time.time, status=STATUS, safety=None):
        self.path, self.wall, self.status, self.safety, self.mt = path, wall, status, safety, None
        self.said = None                                         # the remark this run has said (pilot_remark): once for each
        self.owed, self.t_save = {}, -1e18                       # counts not in the file yet; when it was last written
        self.G = load(path); self._stamp()

    SAVE_S = 1.0            # s between two writes for counts alone (23 Dec: a write is about 6 ms of a 100 ms tick)

    def _stamp(self):
        try: self.mt = os.stat(self.path).st_mtime_ns
        except OSError: self.mt = None

    def _fresh(self, L=None):
        try: mt = os.stat(self.path).st_mtime_ns
        except OSError: mt = None
        if mt != self.mt:
            old, self.G, self.mt = (self.G or {}).get("id"), load(self.path), mt
            if self.G is None or self.G.get("id") != old or self.G.get("ended"): self.owed = {}
            for k, n in self.owed.items(): add(self.G, k, n)           # another process wrote it: what it could not know is added again
            if L is not None and self.G is not None: L.count = dict(self.G.get("count", {}))

    def _save(self): save(self.G, self.path, self.status); self._stamp(); self.owed = {}; self.t_save = self.wall()

    def flush(self, due=False):
        """writes the counts the file does not have yet (due: only when SAVE_S has passed since the last write)"""
        self._fresh()
        if self.owed and not (due and abs(self.wall() - self.t_save) < self.SAVE_S): self._save()

    def seed(self, L):
        if self.G is not None: L.count = dict(self.G.get("count", {}))

    def counted(self, kind, n):
        self._fresh()
        if self.G is None or self.G.get("ended"): return
        add(self.G, kind, n); self.owed[kind] = self.owed.get(kind, 0) + n; self.flush(due=True)

    def sheet_keep(self, sid, **kv):
        """Facts of the RUN kept with its sheet between loops (a step is a loop; the run is the sheet's, the goal's): the sheet's
        "run" dict. Only for the sheet the loop follows (sid), never for an ended goal. -> written or not."""
        self._fresh()
        S = active_sheet(self.G)
        if not S or S.get("id") != sid: return False
        S.setdefault("run", {}).update(kv); self._save(); return True

    def remark(self):
        self._fresh(); return None if self.safety else remark(self.G)

    def found(self, why):
        self._fresh()
        if self.G is not None and found(self.G, why, self.wall()): self._save(); return True
        return False

    def tick(self, L, now, start=False):
        """start: before the run's first commands. A limit that passed while I thought is said there and freezes nothing."""
        self._fresh(L)
        if self.G is None: return
        self.flush(due=True)
        new = check(self.G, self.wall(), reading=lambda name: L.value_of(name, now))
        if not new: return
        self._save()
        for e in new:
            L._emit(e.pop("event"), **e)
        # A pace check (miss, ask) stops nothing (23 Dec: it froze a running loop in the sea quiz): its event is said, its question
        # waits for the step's end. Only a goal that ends while the loop runs stops it: that end is one I named.
        if self.G.get("ended") and not L.frozen and not start:
            L.frozen, L.alarm, L.task = True, "goal ended", None
            try: L.body.freeze()
            except Exception: pass
            L._emit("frozen", why="goal ended: " + self.G["ended"])

    def timed(self):
        """A goal with a limit that is not over: the clock runs."""
        return bool(self.G and self.G.get("limit") and not self.G.get("ended"))

    def keep_task(self, name, target):
        """The goal's last task (the pilot's last one that moves me): what a respawn carries on with, also in a later loop."""
        self._fresh()
        if self.G is None or self.G.get("ended"): return
        self.G["last_task"] = dict(name=name, p=dict(target)); self._save()

    def last_task(self):
        self._fresh(); return (self.G or {}).get("last_task")


# ---------------------------------------------------------------- attaching to a loop (live.py run_loop and rehearse.py, one code path)
# 22 Dec: the rehearsal must take the goal and the sheet exactly as live does, and it cannot import live.py (its `world` is limbs/world,
# the rehearsal's is core/world). So the three things live.py did inline are here, and both call them.
def attach(L, goal):
    """The goal (a Tracker, or None: as before) on the loop; its counters, not the run's, seed the loop's."""
    L.goal = goal
    if goal is not None: goal.seed(L)
    return L


def first_check(L, now):
    """At the loop's start, before the first commands: a checkpoint that passed while I thought is judged now."""
    if getattr(L, "goal", None) is None: return
    try: L.goal.tick(L, now, start=True)
    except Exception as e: L._emit("goal error", why=f"{type(e).__name__}: {str(e)[:80]}")


def pilot_remark(L, c):
    """A pilot's stance or task (a command line) under no goal or a goal that is over: one event `remark` a run, and the command goes."""
    g = getattr(L, "goal", None)
    if g is None or c.get("cmd") not in ("set_stance", "set_task"): return
    r = g.remark()
    if r and r != g.said: g.said = r; L._emit("remark", unit="goal", why=r, seen=f"{c['cmd']} {c.get('name')}: goes", owner="the goal")


# ---------------------------------------------------------------- the goal at the live entry (live.py calls it)
def gate(what, safety=None, path=GOAL, status=STATUS, clock=time.time, emit=None, say=print, send=True):
    """Before a call (`what`): due checkpoints are judged and said (ONE event each, also when nothing is sent); then, for a call that
    sends keys (`send`), the open question of a pace check and the remark on no goal / an ended goal, unless --safety WHY gives its reason
    (logged). It refuses nothing."""
    G = load(path); now = clock()
    if G is not None:
        new = check(G, now)
        for e in new:
            say(f"goal:     {e['event'].upper()}: {e['why']}")
            if emit: emit(dict(e))
        if new: save(G, path, status)
    say(line(G, now)); q = question(G)
    if q: say("QUESTION: " + q)
    if not send: return
    r = remark(G)
    if r and safety:
        say(f"goal:     --safety for this one call ({what}): {safety}; logged")
        if G is not None: G.setdefault("safety", []).append(dict(at=mmss(now - G["start"]), call=what, why=safety)); save(G, path, status)
        if emit: emit(dict(event="goal safety call", unit=what, why=safety, seen=r[:120]))
    elif r:
        say(f"REMARK goal: {r}")
        if emit and what != "loop": emit(dict(event="remark", unit="goal", why=r, seen=f"{what}: goes", owner="the goal"))      # a loop says its own (pilot_remark)


def cli_goal(args, path=GOAL, status=STATUS, clock=time.time, say=print, extra=True):
    """live.py goal [show] | set k=v ... [sheet=FILE] | sheet [FILE] | add NAME [N] | judge on|behind "TEXT" [change="..."] | end "WHY". -> exit code."""
    sub = args[0] if args else "show"; rest = args[1:]; G = load(path); now = clock()
    if sub == "show": say(line(G, now)); say_remarks(G or {}, say); return 0
    if sub == "set":
        kv = {}; odd = [a for a in rest if "=" not in a]
        for a in rest:
            k, eq, v = a.partition("=")
            if eq: kv[k.strip()] = v
        odd += [f"{k}=" for k in sorted(set(kv) - {"what", "why", "limit", "measure", "predict", "means", "ends", "checks", "short", "sheet"})]
        try:
            N = make(kv.get("what"), kv.get("why"), kv.get("limit"), kv.get("measure"), kv.get("predict"), kv.get("means"), kv.get("ends"), kv.get("checks"), kv.get("short"), now=now)
        except ValueError as e: say(f"goal NOT set: {e}"); return 2
        if odd: note_remark(N, "keys", f"not a key of a goal, left out: {', '.join(odd)}")
        if kv.get("sheet"):
            try: N["sheet"] = load_sheet(kv["sheet"], gid=N["id"])
            except ValueError as e: note_remark(N, "sheet", f"sheet NOT set: {e}. The goal runs without a sheet; `live.py goal sheet FILE` gives it one")
        if extra:                                         # live only: what the limit will meet (22 Dec night: night fell two minutes into the ocean quiz)
            try: import places; world = places.current()
            except Exception: world = None
            un = unplanned(N, now, world)
            if kv.get("short"): N["short"] = kv["short"]
            elif un: note_remark(N, "night", f"inside the limit: {un}")
            for n, t, has in meets(N, now, world): N.setdefault("meets", []).append(f"{n}: {t}" + ("" if has else " (no line" + (f"; set anyway: {kv['short']}" if kv.get("short") else "") + ")"))
        if G is not None and not G.get("ended"): say(f"goal:     replaces '{G['what']}' ({mmss(now - G['start'])} used, not ended)" + ("; its sheet is gone with it" if G.get("sheet") else ""))
        save(N, path, status); say_set(N, say, extra)
        if N.get("sheet"): say(sheet_text(N["sheet"])); say(unanswered_text(N["sheet"], _orders_now() if extra else {}, bool(N["limit"])))
        return 0
    if G is None: say(line(None)); return 2
    if sub == "sheet":                                    # 22 Dec, rule 11: the run's decisions on the current goal; presses nothing
        if not rest: say(sheet_text(active_sheet(G))); return 0
        if G.get("ended"): say(f"sheet NOT set: the goal '{G['what']}' ended: set the next goal first"); return 2
        try: S2 = load_sheet(rest[0], gid=f"{G['id']}.{int(now * 1000)}")
        except ValueError as e: say(f"sheet NOT set: {e}"); return 2
        note_remark(G, "sheet", None)
        if extra and not G.get("short"):                  # does the new sheet have the line for a change the limit will meet?
            try: import places; world = places.current()
            except Exception: world = None
            un = unplanned(dict(G, sheet=S2), now, world)
            note_remark(G, "night", f"inside the limit: {un}" if un else None)
        G["sheet"] = S2; save(G, path, status); say(sheet_text(G["sheet"])); say(unanswered_text(S2, _orders_now() if extra else {}, bool(G["limit"]))); say_remarks(G, say); return 0
    if sub == "add":
        if not rest: say("goal add NAME [N]"); return 2
        n = float(rest[1]) if len(rest) > 1 else 1.0; t = add(G, rest[0], n); save(G, path, status); say(f"goal:     count.{rest[0]} = {t:g} (+{n:g}, told by me)"); say(line(G, now)); return 0
    if sub == "judge":
        ch = next((a.split("=", 1)[1] for a in rest if a.startswith("change=")), None); rest = [a for a in rest if not a.startswith("change=")]
        try: judge(G, rest[0] if rest else "", " ".join(rest[1:]), now, change=ch)
        except ValueError as e: say(f"goal judge: {e}"); return 2
        save(G, path, status); say(line(G, now)); return 0
    if sub == "end":
        G["ended"] = "ended by me: " + (" ".join(rest) or "no reason"); G.pop("sheet", None); save(G, path, status); say(line(G, now)); return 0
    say("goal [show] | set k=v ... [sheet=FILE] | sheet [FILE] | add NAME [N] | judge on|behind TEXT [change=TEXT] | end WHY"); return 2


# ---------------------------------------------------------------- tests (fake clock, temporary files)
def selftest():
    import tempfile
    d = tempfile.mkdtemp(); p, st = os.path.join(d, "goal.json"), os.path.join(d, "status.txt")
    open(st, "w", encoding="utf-8").write("a line of mine\n")
    T = [1000.0]; clk = lambda: T[0]; out = []; say = out.append; ev = []
    ok = True
    def chk(good, what):
        nonlocal ok; ok = ok and good; print(("ok   " if good else "BAD  ") + what)
    def remarked(what="do", **k):
        """The goal's part of a call: what it said and logged as a remark (nothing it says can stop the call)."""
        n = len(out); m = len(ev); gate(what, path=p, status=st, clock=clk, say=say, emit=ev.append, **k)
        return [l for l in out[n:] if l.startswith("REMARK goal")], [e for e in ev[m:] if e["event"] == "remark" and e["unit"] == "goal"]
    r = remarked(); chk(len(r[0]) == len(r[1]) == 1 and "no goal" in r[0][0] and "goal set" in r[0][0], "no goal: a key call goes, one remark line says how to set it, one event")
    chk(remarked("look", send=False) == ([], []), "no goal: a look has no remark")
    for lim in ("", "none"):
        chk(cli_goal(["set", "what=x", f"limit={lim}", "measure=count.a>=1", "predict=1/min"], p, st, clk, say, False) == 2 and load(p) is None, f"limit='{lim}': not set (no limit must be explicit)")
    chk(cli_goal(["set", "what=x", "limit=none:assumed", "measure=count.a>=1", "predict=1/min"], p, st, clk, say, False) == 2, "none:assumed without a reason: not set")
    chk(cli_goal(["set", "what=kill 20", "limit=10m", "measure=count.kill>=20", "predict=1/min"], p, st, clk, say, False) == 0 and any(l.startswith("REMARK goal") and "reaches 10" in l for l in out) and "1 remark(s) open" in line(load(p), T[0]), "a prediction that cannot reach the target by the limit: taken, the arithmetic a remark, one open in the goal line")
    chk(cli_goal(["set", "what=kill 20", "why=quiz", "limit=10m", "measure=count.kill>=20", "predict=2/min", "means=sword"], p, st, clk, say, False) == 0 and not load(p).get("remarks"), "goal set, no remark: limit 600 s, count.kill>=20, 2/min")
    chk(open(st, encoding="utf-8").read().startswith("goal: kill 20") and "a line of mine" in open(st, encoding="utf-8").read(), "status.txt: one goal line on top, my other lines kept")
    # on pace at the first checkpoint: one event, no lock
    G = load(p); add(G, "kill", 6); save(G, p, st); T[0] += 180; ev.clear()
    chk(not remarked()[0] and len(ev) == 1 and ev[0]["seen"]["verdict"] == "on pace", f"30 % with 6 of 6: one event, on pace, the call goes ({ev[0]['why'][:60] if ev else ''})")
    ev.clear(); gate("do", path=p, status=st, clock=clk, say=say, emit=ev.append); chk(not ev, "the same checkpoint is not said twice")
    # behind at the second: a question, never a refusal (23 Dec)
    T[0] += 180; ev.clear()
    chk(not remarked("loop")[0] and ev[0]["seen"]["verdict"] == "behind" and "at this rate I reach 10" in ev[0]["why"] and "What do I change" in out[-1], f"60 % with 6 of 12: behind, said with the rate, the question asked, the call GOES ({ev[0]['why'][:90] if ev else ''})")
    chk(not remarked("seq")[0] and out[-1].startswith("QUESTION"), "the next key call goes too; the question is said again until answered")
    G = load(p); chk(found(G, "standing waits for slimes: walk to them") and question(G) is None and G["asks"][-1]["answer"].startswith("I change: standing"), "found answers it; the ask and its answer are in the record"); save(G, p, st)
    chk(not remarked()[0], "after found the call goes, no remark")
    chk(not remarked(safety="x")[0] and not load(p)["safety"], "--safety with nothing to pass is not logged")
    # the limit passes: ended, remarked, the call goes; --safety gives one call's reason and is logged
    T[0] += 300; ev.clear()
    r = remarked(); chk(ev[0]["event"] == "goal ended" and "6" in ev[0]["why"] and len(r[0]) == len(r[1]) == 1 and "ended (the limit passed (10:00)" in r[0][0], "the limit passed: goal ended, said once; the call goes with the remark")
    chk(remarked(safety="dusk: roof over my head") == ([], []) and load(p)["safety"][0]["why"].startswith("dusk"), "--safety WHY: the reason is logged in the record, no remark")
    chk(len(remarked()[0]) == 1, "and the next call without it is remarked again")
    # reached: ended at once
    cli_goal(["set", "what=3 gel", "limit=600", "measure=count.Gel>=3", "predict=at=2m:1,5m:3"], p, st, clk, say, False)
    G = load(p); add(G, "Gel", 3); new = check(G, T[0] + 10)
    chk(new and new[0]["event"] == "goal reached" and "'3 gel' ended" in remark(G), "the measure reached: goal reached, ended, the next call is remarked")
    chk(abs(needed(G, 210) - 2.0) < 1e-6, "milestones: needed interpolated between them (2 at 3:30)")
    # by look: the checkpoint asks a look
    cli_goal(["set", "what=find a desert", "limit=600", "measure=by look: sand on the surface", "predict=west 300 tiles at 60 a minute"], p, st, clk, say, False)
    T[0] += 200; ev.clear()
    chk(not remarked()[0] and ev[0]["seen"]["verdict"] == "look" and "--judge" in out[-1], "by look: the checkpoint asks a look, no verdict of its own; the call goes")
    G = load(p); judge(G, "on", "sand at the screen edge, west", T[0]); save(G, p, st)
    chk(question(load(p)) is None and load(p)["asks"][0]["answer"].startswith("on: sand"), "judged on by look: no question open, the answer kept with the ask")
    gid = G["id"]; cli_goal(["judge", "behind", "no sand yet", "change=run on the ridge, not the valley"], p, st, clk, say, False); G = load(p)
    chk(G["id"] == gid and not G["miss"] and not G["ended"] and G["notes"][-1]["change"].startswith("run on") and remark(G) is None, "judged behind with what I change: recorded, the same goal goes on")
    cli_goal(["judge", "behind", "still none"], p, st, clk, say, False); G = load(p)
    chk("What do I change" in question(G) and remark(G) is None and found(G, "turn back east") and question(G) is None, "judged behind alone: one question open (what do I change), no remark; found answers it")
    # 22 Dec flight: a look given after the second checkpoint's time, before any call tripped it, answers it
    T[0] += 200; G = load(p); judge(G, "on", "the dunes are in the picture", T[0]); save(G, p, st); T[0] += 20; ev.clear()
    chk(not remarked()[0] and not ev, "a look given after a checkpoint's time answers it: the next call goes, no second ask")
    # 23 Dec (the sea quiz): inside the loop a checkpoint stops nothing; the goal's limit does
    cli_goal(["set", "what=look round", "limit=600", "measure=by look: the lake", "predict=east 100 tiles at 2/s"], p, st, clk, say, False)
    class _L:
        frozen = False; alarm = task = None
        def __init__(s): s.ev = []; s.body = type("B", (), {"freeze": lambda b: s.ev.append(("freeze",))})()
        def _emit(s, e, **k): s.ev.append((e, k))
        def value_of(s, name, now): return None
    L = _L(); K = Tracker(p, wall=clk, status=st); K.tick(L, 0.0); T[0] += 200; K.tick(L, 1.0)
    chk(not L.frozen and ("freeze",) not in L.ev and [e for e in L.ev if e[0] == "goal pace"] and K.remark() is None, "in the loop: a by-look checkpoint is said, freezes nothing, no remark")
    T[0] += 500; K.tick(L, 2.0); chk(L.frozen and L.alarm == "goal ended" and ("freeze",) in L.ev and K.remark(), "in the loop: the limit passed while it ran: frozen, as before")
    # no limit, asked: no checkpoints, nothing refused for pace
    cli_goal(["set", "what=collect wood", "limit=none:asked", "measure=count.Wood>=50", "predict=10/min"], p, st, clk, say, False)
    T[0] += 5000; chk(not remarked()[0] and "no checkpoints" in line(load(p), T[0]), "no limit (asked): no checkpoint, the call goes")
    # the loop's side: the counters and the clock survive two loop runs and a pause between them
    try:
        import loop as loopmod
    except Exception as e: chk(False, f"loop import: {e}"); return ok
    cli_goal(["set", "what=20 gel", "limit=600", "measure=count.Gel>=20", "predict=2/min"], p, st, clk, say, False); t0 = T[0]
    class B:
        def __init__(s): s.frozen = 0; s.q = []
        def vitals(s): return dict(life=100.0, slain=False)
        def need(s, n): return []
        def freeze(s): s.frozen += 1
        def apply(s, c): pass
        def text_events(s): return s.q.pop(0) if s.q else []
    def run(picks, wall_step=1.0):
        b = B(); b.q = picks; Lt = [0.0]; L = loopmod.Loop(b, mode="practice", clock=lambda: Lt[0])
        L.goal = Tracker(p, wall=clk, status=st); L.goal.seed(L)
        for _ in range(len(picks) + 2): L.tick(); Lt[0] += .1; T[0] += wall_step
        return L, b
    L1, _ = run([[{"kind": "pickup", "item": "Gel", "count": 2}], [{"kind": "pickup", "item": "Gel", "count": 1}]])
    chk(load(p)["count"] == {"Gel": 3.0} and L1.count == {"Gel": 3.0}, f"loop 1 counted 3 Gel into the goal ({load(p)['count']})")
    T[0] += 120                                                  # I think for two minutes with the game parked
    L2, b2 = run([[{"kind": "pickup", "item": "Gel", "count": 2}]])
    chk(L2.count == {"Gel": 5.0} and load(p)["count"] == {"Gel": 5.0}, "loop 2 starts from 3 and makes 5: the counters carry across runs")
    T[0] = t0 + 181; L3, b3 = run([[]])
    pe = [e for e in L3.events if e["event"] == "goal pace"]
    chk(len(pe) == 1 and pe[0]["seen"]["verdict"] == "behind" and not L3.frozen and not b3.frozen and pe[0]["seen"]["used"].startswith("3:0"),
        f"the pause counted: at wall 3:01 the third loop says behind (5 of 6), and runs on ({pe[0]['why'][:70] if pe else L3.events[-3:]})")
    chk(L3.goal.remark() is None and load(p)["miss"], "inside the loop the goal miss refuses no command; the question stands in the file")
    L3.found("walk toward them instead of standing"); chk(load(p)["miss"] is None and question(load(p)) is None, "send found inside the loop answers it in the file")
    L4, _ = run([[{"kind": "pickup", "item": "Gel", "count": 15}]])
    chk(L4.frozen and any(e["event"] == "goal reached" for e in L4.events) and L4.alarm == "goal ended", "20 Gel reached inside the loop: goal reached, frozen (not 21)")
    # ---- the task taken in (22 Dec night, the ocean quiz): the sum, my own rates, what the limit will meet
    import tempfile
    rp = os.path.join(tempfile.mkdtemp(), "rates.json"); json.dump({"tiles": [{"per_s": 2.5, "kind": "whole", "what": "three steps"}, {"per_s": 7.0, "kind": "moving"}]}, open(rp, "w"))
    def mk(pred, lim="1140", short=None): return make("find the ocean", "quiz", lim, "by look: a beach and open sea", pred, short=short, now=1000.0, rates_path=rp)
    def rem(G): return " | ".join(r["text"] for r in G.get("remarks", []))
    r = rem(mk("east along the surface")); chk("needs a number" in r, "by look with a limit and a prediction in words: taken, the sum is asked in a remark")
    r = rem(mk("2900 tiles at 7/s")); chk("above my best measured whole rate" in r and "19:20" in r and "over the limit" in r, "the quiz's own plan: 7/s is the moving rate; at my whole rate it needs 19:20 of 19:00: taken, a remark")
    r = rem(mk("2900 tiles at 2.5/s")); chk("does not fit" in r, "the sum at my own rate does not fit the limit: taken, a remark")
    r = mk("2900 tiles at 7/s", short="one long task a step, no rounds between"); chk(r.get("short") and not rem(r) and any("SET ANYWAY" in t for t in r["intake"]), "with short= the reason is kept and said, no remark left")
    r = mk("360 tiles at 2.5/s"); chk(any("needs 2:24" in t for t in r["intake"]) and not r.get("short") and not rem(r), "a sum that fits at my own rate: no remark, the arithmetic and my measured rates said")
    r = mk("unknown: no map of this world yet"); chk(not rem(r), "'unknown: WHY' is a prediction I may give by look")
    chk(parse_work("west 300 tiles at 60 a minute")["needs"] == 300 and parse_work("east 100 tiles") is None, "the sum is read from words: N UNIT at RATE a second or a minute")
    sp = os.path.join(tempfile.mkdtemp(), "sun.json"); G9 = mk("360 tiles at 2.5/s")
    def sun(g, ago=10.0, world="w"): json.dump(dict(g=g, err=20.0, speed=None, world=world, wall=1000.0 - ago), open(sp, "w"))
    sun(780.0); u = unplanned(G9, 1000.0, "w", sp); chk(u and "night falls in" in u and "no line" in u, "dusk two minutes off, a 19-minute goal, no sheet: night is inside the limit and has no line")
    G9["sheet"] = dict(lines=[dict(when="dusk_in<90", do="task descend tiles=8", why="be under cover before the night")])
    chk(unplanned(G9, 1000.0, "w", sp) is None and meets(G9, 1000.0, "w", sp)[0][2], "a sheet line that names dusk_in: planned")
    G9["sheet"] = dict(lines=[dict(when="wet", do="carry on", why="x")]); chk(unplanned(G9, 1000.0, "w", sp), "a sheet without a line for it: still unplanned")
    sun(100.0); G8 = mk("360 tiles at 2.5/s", lim="600"); chk(unplanned(G8, 1000.0, "w", sp) is None, "morning and a 10-minute goal: night is outside the limit, nothing asked")
    sun(100.0, world="other"); chk("not known" in (unplanned(G8, 1000.0, "w", sp) or ""), "the clock of another world: the time of day is unknown, and unknown counts as inside the limit")
    sun(1000.0); chk("night now" in (unplanned(G8, 1000.0, "w", sp) or ""), "set at night: it is night now, the sheet must say what I do in it")
    chk("not known" in (unplanned(G8, 1000.0, "w", sp + ".none") or ""), "no sky reading kept: unknown, asked")
    # ---- 23 Dec evening: the three inputs that bounced live, through the live door (extra=True: places and the clock of a paper world)
    import places, sunclock
    global RATES
    keep = RATES, places.current, sunclock.STATE
    RATES, places.current, sunclock.STATE = rp, (lambda *a, **k: "w"), sp
    def door(*kv, sub="set"):
        out.clear(); rc = cli_goal([sub, *kv], p, st, lambda: 1000.0, say, True); return rc, load(p), [l for l in out if l.startswith("REMARK goal")]
    base = ["what=three short walks", "limit=240"]; look = "measure=by look: the sea"; sum_ok = "predict=30 tiles at 2.5/s"
    try:
        sun(100.0)
        rc, G, R = door(*base, "measure=by the loop's log: seconds from the raise to the first key", sum_ok)
        chk(rc == 0 and len(R) == 1 and "NAME OP NUMBER" in R[0] and G["measure"]["by_look"] and G["measure"]["text"].startswith("by the loop's log"), f"a measure in my own words: taken, kept as text, by look, one remark ({R})")
        rc, G, R = door(*base, look, "predict=30 tiles at 8/s")
        chk(rc == 0 and len(R) == 1 and "above my best measured whole rate" in R[0] and G["predict"]["work"]["per_s"] == 8, f"8/s over my best 2.5/s: taken with one remark ({R})")
        sun(780.0); rc, G, R = door(*base, look, sum_ok)
        chk(rc == 0 and len(R) == 1 and "night falls in" in R[0] and "1 remark(s) open" in line(G, 1000.0), f"night inside the limit, no line for it: taken with one remark, open in the goal line ({R})")
        out.clear(); cli_goal(["show"], p, st, lambda: 1000.0, say); chk("1 remark(s) open" in out[0] and out[1].startswith("REMARK goal"), "goal show: how many are open, and which")
        f = os.path.join(d, "sheet.json"); json.dump(dict(hold="freeze", lines=[dict(when="dusk_in<60", do="hold", why="dusk")]), open(f, "w"))
        rc, G, R = door(f, sub="sheet"); chk(rc == 0 and not G["remarks"] and G["sheet"], "a sheet with the night's line answers that remark")
        rc, G, R = door(*base, "north=1", "loose"); chk(rc == 0 and {r["about"] for r in G["remarks"]} == {"measure", "predict", "night", "keys"} and G["measure"]["by_look"], "only what= and limit=: taken; each thing missing or not known is a remark")
        G["start"] = 1000.0; chk(check(G, 1100.0)[0]["seen"]["verdict"] == "look" and check(G, 1240.0)[0]["event"] == "goal ended", "and it is still judged: its checkpoint asks a look, its limit ends it")
        rc, G, R = door("what=x", "limit=600", "measure=count.a>=5", "predict=at=soon"); chk(rc == 0 and "not read" in R[0] and line(G, 1000.0) and status_line(G), "a prediction that cannot be read: taken, kept as words")
        rc, G, R = door("what=x", "limit=600", look, sum_ok, "checks=2"); chk(rc == 0 and G["checks"] == list(CHECKS) and any("checks=2" in r for r in R), "checks that are no shares: the default ones, a remark")
    finally: RATES, places.current, sunclock.STATE = keep
    print("goalrec selftest: " + ("ALL OK" if ok else "SOMETHING IS WRONG")); return ok


# ---------------------------------------------------------------- replay on a real day (no key, no game)
def replay(events, start, limit, target, rate, marks, trace=None, safety=(), day="", say=print):
    """events: the day's events file; the calls that sent keys = 'loop started' lines (and trace lines with a unit, the `do` calls).
    marks: wall times (HH:MM:SS) when the measure went up by one. -> [(time, what the record would have said)]."""
    hm = lambda s: sum(int(x) * k for x, k in zip(s.split(":"), (3600, 60, 1)))
    calls = []
    for l in open(events, encoding="utf-8"):
        e = json.loads(l)
        if e.get("event") == "loop started" and hm(e["wall"]) >= hm(start): calls.append((e["wall"], "loop"))
    if trace:
        for l in open(trace, encoding="utf-8"):
            e = json.loads(l); w = e.get("t", "")[-8:]
            if e.get("unit") and w >= start: calls.append((w, "do " + e["unit"]))
    calls.sort(); T = [hm(start)]
    G = make(f"count {target:g} by {mmss(limit)}", "replay", str(limit), f"count.mark>={target:g}", f"{rate:g}/min", now=T[0])
    out = []
    times = sorted(hm(m) for m in marks); seen_calls = []
    for w, what in calls:
        now = hm(w)
        G["count"] = {"mark": float(sum(1 for m in times if m <= now))}
        for e in check(G, now): out.append((w, f"{e['event'].upper()}: {e['why']}"))
        r = remark(G)
        if r and w in safety: out.append((w, f"{what}: passed by --safety (given in the replay)")); continue
        if r: out.append((w, f"{what}: goes, REMARK: {r[:160]}"))
        else: out.append((w, f"{what}: goes ({line(G, now)[10:]})"))
    for w, s in out: say(f"{w}  {s}")
    return out


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "selftest": sys.exit(0 if selftest() else 1)
    if len(sys.argv) > 1 and sys.argv[1] == "replay":
        a = sys.argv[2:]; opt = {}
        while a and a[-1] and len(a) >= 2 and a[-2].startswith("--"): opt[a[-2][2:]] = a[-1]; a = a[:-2]
        ev, start, lim, tgt, rate = a[:5]
        replay(ev, start, float(lim), float(tgt), float(rate), [m for m in opt.get("marks", "").split(",") if m], opt.get("trace"), tuple(x for x in opt.get("safety", "").split(",") if x))
        sys.exit(0)
    print(__doc__)
