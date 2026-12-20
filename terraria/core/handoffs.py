"""core/handoffs.py [DAY]   Coordination measures from the logs I already write (docs/sim_levels_2026-12-20.md, "Coordination").
Reads only: runs/DAY_*.ticks.jsonl (one file a loop run: t, vitals.life, held stances, task) and runs/DAY.events.jsonl.

For every loop run, each tick's time is put in one STATE of the body:
    task+guard   a task runs and the guard is up          task          a task runs, no guard
    guard        no task, the guard is up (standing guard: chosen)      bare   no task and no guard: nobody holds the body
A hit = life fell by 3 or more between two ticks (or between the last run's end and this run's first tick: "before the first tick").
Printed: seconds and hits in each state, hits a minute in each, the bare seconds that came AFTER a task ended inside a run (a
handoff nobody took), and the channel conflicts and refusals from the events. No opinion in it: counts only.

    python -X utf8 handoffs.py             today      python -X utf8 handoffs.py 20261220      python -X utf8 handoffs.py selftest
"""
import collections, glob, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); LOSS = 3.0
STATES = ("task+guard", "task", "guard", "bare")


def state(tick): g = "guard" in (tick.get("held") or []); return ("task+guard" if g else "task") if tick.get("task") else ("guard" if g else "bare")


def measure(ticks, life_before=None):
    """One run's ticks -> {seconds, hits by state, bare_after_task seconds, hits there, first_tick_hit}."""
    sec, hits = collections.Counter(), collections.Counter(); after, after_hits, had_task, first = 0.0, 0, False, 0
    last = life_before
    for i, k in enumerate(ticks):
        s = state(k); dt = (ticks[i + 1]["t"] - k["t"]) if i + 1 < len(ticks) else 0.1; dt = min(max(dt, 0.0), 1.0)
        life = (k.get("vitals") or {}).get("life"); hit = last is not None and life is not None and last - life >= LOSS
        if life is not None: last = life
        if i == 0 and hit: first = 1
        sec[s] += dt; hits[s] += hit
        if k.get("task"): had_task = True
        elif had_task and s == "bare": after += dt; after_hits += hit
    return dict(seconds=dict(sec), hits=dict(hits), bare_after_task=round(after, 1), bare_after_task_hits=after_hits, first_tick_hit=first, life_end=last)


def day(d, say=print):
    files = sorted(glob.glob(os.path.join(HERE, "runs", f"{d}_*.ticks.jsonl"))); tot_s, tot_h = collections.Counter(), collections.Counter()
    after = after_h = first = 0; life = None; rows = []
    for f in files:
        ticks = [json.loads(l) for l in open(f, encoding="utf-8") if l.strip().startswith("{")]
        ticks = [k for k in ticks if "t" in k and "vitals" in k]
        if not ticks: continue
        m = measure(ticks, life); life = m["life_end"] if m["life_end"] is not None else life
        for s in STATES: tot_s[s] += m["seconds"].get(s, 0.0); tot_h[s] += m["hits"].get(s, 0)
        after += m["bare_after_task"]; after_h += m["bare_after_task_hits"]; first += m["first_tick_hit"]; rows.append((os.path.basename(f)[9:15], m))
    say(f"{d}: {len(rows)} loop runs with a tick trace, {sum(tot_s.values()):.0f} s of play")
    say(f"{'state':12s} {'seconds':>8s} {'share':>6s} {'hits':>5s} {'hits a minute':>14s}")
    all_s = sum(tot_s.values()) or 1.0
    for s in STATES:
        say(f"{s:12s} {tot_s[s]:8.0f} {tot_s[s] / all_s:6.0%} {tot_h[s]:5d} {(tot_h[s] / tot_s[s] * 60 if tot_s[s] > 5 else float('nan')):14.1f}")
    say(f"bare seconds after a task ended inside a run (a handoff nobody took): {after:.0f} s, {after_h} hits")
    say(f"hits before a run's first tick: {first}")
    ev = [json.loads(l) for l in open(os.path.join(HERE, "runs", f"{d}.events.jsonl"), encoding="utf-8")] if os.path.exists(os.path.join(HERE, "runs", f"{d}.events.jsonl")) else []
    t0 = min((json.loads(open(f, encoding="utf-8").readline())["t"] for f in files), default=0)
    ev = [e for e in ev if e.get("t", 0) >= t0 - 1]
    txt = lambda e: json.dumps(e, default=str)
    conflict = [e for e in ev if e.get("event") in ("no outcome", "refused", "stance broken") and "held by" in txt(e)]
    c = collections.Counter(e.get("event") for e in ev)
    say(f"events in that time: task set {c['task set']}, done {c['done']}, no outcome {c['no outcome']}, refused {c['refused']}, body refused {c['body refused']}, "
        f"stance broken {c['stance broken']}, idle said {c['idle']}; a unit kept off a channel another held: {len(conflict)}")
    return dict(seconds=dict(tot_s), hits=dict(tot_h), bare_after_task=after, bare_after_task_hits=after_h, first_tick_hits=first, conflicts=len(conflict), rows=rows)


def selftest():
    T = lambda t, life, held=(), task=None: dict(t=t, vitals=dict(life=life), held=list(held), task=task)
    k = [T(0.0, 100, ["guard"], {"name": "go"}), T(.1, 100, ["guard"], {"name": "go"}), T(.2, 100, [], None), T(.3, 90, [], None), T(.4, 90, ["guard"], None), T(.5, 80, ["guard"], None)]
    m = measure(k, life_before=107)
    ok = (m["first_tick_hit"] == 1 and m["hits"].get("task+guard") == 1 and m["hits"].get("bare") == 1 and m["hits"].get("guard") == 1
          and abs(m["bare_after_task"] - .2) < 1e-6 and m["bare_after_task_hits"] == 1 and abs(m["seconds"]["task+guard"] - .2) < 1e-6)
    print("handoffs selftest:", "ALL OK" if ok else f"BAD {m}"); return ok


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "selftest": sys.exit(0 if selftest() else 1)
    day(a[0] if a else time.strftime("%Y%m%d"))
