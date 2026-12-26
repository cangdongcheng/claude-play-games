"""core/step.py   One step = one loop with the tasks, stop, the events that matter, ONE parked look, a plain and a brightened picture.

Why (quiz of 21 Dec 2026): a step cost me 30-45 s of clock for 5-20 s of game, through throwaway shell helpers (step.sh, drive.py,
lk.py, br.py, ev.py in the scratchpad). This is them folded into one kept tool, with my own locks (preflight.py) and my own lessons
(rules.py) printed BEFORE anything is sent.

    step.py TASK [TASK ...] [--budget S] [--first FILE] [--box X0,Y0,X1,Y1] [--scale K] [--dry]
        TASK = "unit k=v ..." (a loop task: go, descend, dig, tunnel, place, select, heal) or "stance:NAME k=v ..." (guard, light_pulse)
        --budget S   seconds each task may take before I stop waiting (default 20)
        --first FILE command lines applied before the first tick (orders, tells), as `live.py loop --first`
        --dry        prints preflight, the rules and the EXACT live.py commands; sends nothing, starts nothing
        (23 Dec evening) what preflight predicts is printed and the step goes: the loop refuses what it refuses, before the game is raised
        and in its own words. --anyway is still taken and does nothing.
        --judge on|behind "what I saw"   the goal's pace question is answered in this call, from my newest look when nothing moved me
                     after it (the step's own closing look). The question stops nothing: unanswered, the step goes and it is asked again
        --change "what I change"         with --judge behind, or alone when the goal is behind by its own measure: the same goal goes on
        (23 Dec) the lines are judged IN ORDER, each from what the lines before it are predicted to leave (a torch lights me). Only a line
        in the wrong order (an aim older than my move, a walk after a unit) is not sent: the lines before it are, and the step says why
        `respawn` (a line): wait while dead, no key, until the loop says "respawned" (the loop's own respawn wait)
    step.py cost [--date YYYYMMDD] [--from HH:MM] [--to HH:MM]
        where the clock went in that window, from runs/DATE.events.jsonl and the look pictures (no input)

Live, in this order: preflight + rules per task -> `live.py loop --front --for-seconds N --first FILE` (background; FILE = the --first
lines + the step's own lines up to its first task, so the game never runs with me standing; its output in runs/step_loop.out) -> wait for
"loop started" (a loop that does not start: its own reason lines are printed, at once) -> per further task a `set_task` line and wait for its end event -> `live.py send stop` -> wait for loop.lock to go ->
the events that matter (hits, refusals named by their lock, outcomes) -> `live.py look --park` -> runs/step_last.jpg (plain crop)
and runs/step_last_br.jpg (brightened, a tile ruler through my body) -> the seconds of each part.
Not run live yet (21 Dec night: --dry only)."""
import glob, json, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
RUNS = os.path.join(HERE, "runs"); PY = sys.executable
LIVE = [PY, "-X", "utf8", os.path.join(HERE, "live.py")]
ENDS = ("done", "no outcome", "refused")
MATTER = ("hit", "hits", "low", "dead", "frozen", "no outcome", "refused", "done", "slow", "stance broken", "stance failed", "senses lost", "too slow", "gate override", "body refused", "loop ended", "holding", "carried on", "goal pace", "goal ended", "goal reached")


LOOP_OUT = os.path.join(RUNS, "step_loop.out")          # what the step's loop said (23 Dec: it went to DEVNULL; three refusals in a row were silent)
START_WAIT = 25.0                                        # s for "loop started" while the loop's process lives; its exit ends the wait at once
SAYS_WHY = re.compile(r"REFUSED|NOT READY|NOT SAFE|\bFAIL\b|Error\b|Traceback|QUESTION:")


def loop_said(path=None, n=8, width=420):
    """The loop's own reason lines from its output (refusals, failed checks, errors), at most n; none such: its last lines."""
    try: ls = [l.strip() for l in open(path or LOOP_OUT, encoding="utf-8", errors="replace") if l.strip()]
    except OSError: return ["(the loop's output could not be read)"]
    return [l[:width] for l in ([l for l in ls if SAYS_WHY.search(l)][-n:] or ls[-4:])] or ["(the loop said nothing)"]


def carried(cmds):
    """How many of the step's loop lines go into the loop's own first lines: those up to and with the first task (a wait or a respawn
    ends it). They are there at the first tick; before, the game ran about 2.4 s from the loop's start to my first task."""
    n = 0
    for how, c, _t in cmds:
        if how == "background": continue
        if how not in ("wait end", "no wait"): break
        n += 1
        if how == "wait end": break
    return n


def first_file(first, cmds, n, path=None):
    """The --first file plus the step's first n loop lines, as `live.py send` would write them. -> the path."""
    path = path or os.path.join(RUNS, "step_first.jsonl"); rows = []
    if first: rows = [l.strip() for l in open(first, encoding="utf-8") if l.strip()]
    import live
    for how, c, _t in [x for x in cmds if x[0] in ("wait end", "no wait")][:n]:
        a = c[len(LIVE) + 1:]; rows.append(json.dumps(live.line_of(a[0], a[1:])))
    with open(path, "w", encoding="utf-8") as f: f.write("".join(r + "\n" for r in rows))
    return path


def tell_loop(c):
    """A `live.py send ...` command as commands() lists it, done in this process: a new python for each line left me standing between two
    tasks for about a second."""
    import live
    a = c[len(LIVE) + 1:]; live.send(a[0], a[1:], inbox=live.INBOX, orders=live.ORDERS)


def ev_path(): return os.path.join(RUNS, time.strftime("%Y%m%d") + ".events.jsonl")


def ev_since(pos, path=None):
    path = path or ev_path()
    if not os.path.exists(path): return [], pos
    with open(path, encoding="utf-8") as f:
        f.seek(pos); rows = [json.loads(l) for l in f if l.strip()]; return rows, f.tell()


def parse_task(s):
    import shlex; p = shlex.split(s); stance = p[0].startswith("stance:")      # quotes keep a name whole: use item='Life Crystal' (22 Dec rehearsal: an underscore was not it)
    # 22 Dec rehearsal: `found why=TEXT` as a task line (the cause of an earlier miss, named in the SAME step as the next try): three
    # steps of 35 s went to "missed before" (then a refusal) because the forecast did not see the found that came first in the step.
    # 22 Dec: `until COND COND ...` (the loop freezes when one turns true: "life<40", "night", "t>=600", "count.Gel>=20", "falling")
    if p[0] == "until": return "until", "until", p[1:]
    if p[0] == "found": return "found", " ".join(p[1:]).split("=", 1)[-1].replace("_", " ") or "found", []
    return ("set_stance" if stance else "set_task"), p[0].split(":", 1)[-1], p[1:]


def grow_s():
    """22 Dec evening (rehearsal fault 4): how much a task's own deadline may grow past the step's budget before the loop's stall check
    ends it: loop.Loop.STALL_PAUSES back-offs and stands after hits (holds.Go.BACK + FIGHT each). The loop's --for-seconds keeps
    this much per task, so that the task's own end, not the loop's, is what the step reads."""
    try:
        import holds, loop; return loop.Loop.STALL_PAUSES * (holds.Go.BACK + holds.Go.FIGHT)
    except Exception: return 50.0


TO_TASK, PER_TASK = 2.4, 2.0        # s, measured 21 Dec 22:19-23:15 (step.py cost): loop started -> first task; a short task (place) takes about 2 s
UNIT_HINT = ("use", "throw", "mount", "open")


def kind_of(t):
    """'loop' (a task or stance of the loop, found), 'sleep' (wait seconds=N while the loop holds its stances) or 'unit' (live.py do).
    22 Dec rehearsal: I had rehearsed `use`, `throw`, `mount` as step lines, and this tool sent every line as a loop task: the
    first `use` of the morning would have been 'no task use'."""
    import holds
    cmd, name, kv = parse_task(t)
    if cmd in ("found", "set_stance", "until"): return "loop"
    if name == "wait": return "sleep"
    if name == "respawn": return "respawn"                 # 23 Dec: the loop's own respawn wait (loop.Loop.dead): no key
    return "loop" if name in {T.name for T in holds.TASKS} else "unit"


def commands(tasks, budget, first=None):
    """The exact live.py commands a step sends, in order (the dry run prints these): (how, command, the task line)."""
    kinds = [kind_of(t) for t in tasks]; n_loop = sum(k != "unit" for k in kinds)
    out = []; tells = []                                   # a unit by `do` is told what the first file tells the loop (names, blind)
    try:
        for l in (open(first, encoding="utf-8") if first else ()):
            d = json.loads(l) if l.strip() else {}
            if d.get("cmd") == "tell": tells += ["--tell", str(d.get("name")), json.dumps(d.get("value"))]
    except Exception: pass
    if n_loop:
        out.append(("background", LIVE + ["loop", "--front", "--for-seconds", f"{(budget + grow_s()) * max(1, n_loop) + 20:g}"] + (["--first", first] if first else []), None))
        for t, k in zip(tasks, kinds):
            cmd, name, kv = parse_task(t)
            if k == "sleep": out.append(("sleep", dict(a.split("=", 1) for a in kv if "=" in a).get("seconds", "2"), t))
            elif k == "respawn": out.append(("respawn", dict(a.split("=", 1) for a in kv if "=" in a).get("seconds", "60"), t))
            elif k == "loop": out.append(("wait end" if cmd == "set_task" else "no wait", LIVE + ["send", cmd] + ([] if cmd == "until" else [name]) + kv, t))
        out.append(("stop", LIVE + ["send", "stop"], None))
    for t, k in zip(tasks, kinds):
        if k == "unit": cmd, name, kv = parse_task(t); out.append(("unit", LIVE + ["do", name] + kv + ["--front"] + tells, t))
    out.append(("look", LIVE + ["look", "--park"], None))
    return out


def first_tells(first):
    """Names told in the --first file: they are told when the loop starts (and age from there)."""
    told = set()
    try:
        for l in open(first, encoding="utf-8"):
            d = json.loads(l) if l.strip() else {}
            if d.get("cmd") == "tell": told.add(d.get("name"))
    except Exception: pass
    return told


class Verdict:
    """before()'s answer: truthy when every task is sent; n = how many tasks from the start are (a partial step sends those); why = what
    is wrong with the order of the first one that is not. A predicted refusal is printed and changes nothing here."""
    def __init__(self, ok, n, why=""): self.ok, self.n, self.why = ok, n, why
    def __bool__(self): return bool(self.ok)


def before(tasks, say=print, first=None, judge=None, change=None):
    """preflight (my locks) and rules (my lessons) for each task, IN ORDER. -> Verdict. A reading told in --first is fresh at the loop's start and ages while the tasks before this one run (blind is fresh
    5 s only: 23:07:47, a descend after a 2 s torch was refused 'needs a look').
    23 Dec (quiz 22 Dec 21:37:25: `place item=torch at=beside` then `heal`, NOT SENT because heal was judged from the picture before the
    torch): each task is judged from the state the tasks before it are predicted to leave (preflight.after: a torch lights me, a move
    leaves the light unknown), and what was assumed is said. The tasks before the first one in the wrong order are the
    step's `n`: run() sends those and stops there with the reason. What preflight predicts is said and withholds nothing.
    judge: ("on"|"behind", "what I saw"), change: what I change; they answer the goal's pace question (see run()). An open question is
    said here and refuses nothing (23 Dec)."""
    import preflight, rules
    ok = True; n_go = None; stop = ""; told = first_tells(first) if first else set(); cleared = False; walked = {}; unit_seen = False
    carry, assumed = {}, []
    def miss(i, why):
        nonlocal ok, n_go, stop
        ok = False
        if n_go is None: n_go, stop = i, why
    # 22 Dec, rule 7 (core/goalrec.py): no goal or an ended one is remarked, a pace check asks (23 Dec); neither stops the step.
    import goalrec
    G = goalrec.load(goalrec.GOAL)
    if G is not None: G = json.loads(json.dumps(G)); goalrec.check(G, time.time())      # what is due NOW, as the loop's gate will judge it (on a copy)
    say(goalrec.line(G)); r = goalrec.remark(G); q = goalrec.question(G)
    if r: say(f"REMARK goal: {r}")
    elif judge or change:
        jw = judge_ok(judge) if judge else None
        if jw: say(f"preflight goal: the pace question is answered in this call by --judge {judge[0]}: {jw}" + (f"; I change: {change}" if change else ""))
        elif judge: say("QUESTION still open: --judge is not taken, an input moved me after my newest look (or there is none); the step goes, answer from its closing look")
        else: say(f"preflight goal: I change: {change}")
    elif q: say("QUESTION: " + q)
    for i, t in enumerate(tasks):
        cmd, name, kv = parse_task(t); target = dict(a.split("=", 1) for a in kv if "=" in a)
        if name == "go" and target.get("way"): target["_before"] = walked.get(target["way"], 0); walked[target["way"]] = walked.get(target["way"], 0) + float(target.get("tiles", 0) or 0)
        elif name in ("travel", "explore", "descend", "tunnel", "ride", "dig", "bridge", "ladder"): walked = {"east": 999.0, "west": 999.0}      # the picture is old after these: a go behind them is blind
        if name in ("use", "open", "name") and walked and ("dx" in target or "at" in target):       # 22 Dec rehearsal, step 10: `go 4` then `use dx=1 dy=1` at a pot seen 5 tiles away: I went 5.6, the pot was under me, the swing hit air. An aim written before a move is the 19 Dec quiz's blind aim again.
            say(f"preflight {name}: REFUSED by 'aim older than my move': a spot (dx, dy) is read from a look, and a move comes before it in this step. Clears: end the step after the move; aim from the new look"); miss(i, f"{name}: aim older than my move"); continue
        if name == "place" and walked: target["_moved"] = 1      # 22 Dec rehearsal: 'already lit' was forecast from the picture BEFORE the walk in the same step
        if kind_of(t) == "unit": unit_seen = True
        elif unit_seen: say(f"preflight {name}: REFUSED by 'a unit goes last': after {'/'.join(sorted(UNIT_HINT))} comes a look, not another walk. Clears: put the units at the end of the step, or take a second step"); miss(i, f"{name}: a unit goes last"); continue
        if cmd == "found": cleared = True; say(f"found: {name}  (clears 'missed before' for the tasks after it)"); continue
        if name in ("respawn", "wait"): say(f"{name}: no key (the loop waits; nothing for a lock to refuse)"); continue
        age = TO_TASK + PER_TASK * i; facts = {}
        if "names" in told: facts["told_names"] = age
        if "blind" in told: facts["told_blind"] = age
        S = preflight.state(facts)
        if cleared: S["missed"] = []
        if "blind" in told: S["told_blind_value"] = False
        for k, v in carry.items():                                 # what the tasks before this one are predicted to leave
            S[k] = v; S["src"][k if k in ("dark", "wet") else k] = "predicted from the lines before it in this step"
        if assumed: say(f"   assumed for '{name}' (line {i + 1}): " + "; ".join(assumed))
        F = preflight.show(name, target, S, say=say)
        rules.before(name, {**target, **({"night": S["night"]} if S.get("night") is not None else {}), **({"dark": 1} if preflight.blind(S) else {})}, say=say)
        if n_go is None:
            o, said = preflight.after(name, target, S, F); carry.update(o); assumed += said
    return Verdict(ok, len(tasks) if n_go is None else n_go, stop)


def judge_ok(judge):
    """23 Dec (quiz 22 Dec 21:30:21 and 21:36:09): a goal checkpoint 'asks a look' (goalrec: a by-look measure is judged by my eyes, at
    30 % and 60 % of the limit, so that a pace that cannot make it is said while it can still change). The step's own closing look,
    taken seconds before, IS such a look when nothing moved me after it: then the judgement may come in the same call as the next
    step. -> what it rests on (text), or None when an input that moves me came after the newest look picture."""
    import preflight
    fs = glob.glob(os.path.join(RUNS, "*_look.png"))
    if not fs or not judge or judge[0] not in ("on", "behind") or not str(judge[1]).strip(): return None
    f = max(fs, key=os.path.getmtime); t = preflight.pic_time(f) or os.path.getmtime(f)
    if preflight.inputs_since(t, time.time()): return None
    return f"the look {os.path.basename(f)} ({time.time() - t:.0f} s ago, nothing moved me since): {judge[1]}"


def goalrec_gate(say, always=True):
    """The goal's due checkpoints judged and saved (goalrec.gate), and the remark on no goal or an ended one. always=False: said only when
    a question is open or there is such a remark."""
    import goalrec, live
    out = []; goalrec.gate("step", send=False, path=goalrec.GOAL, status=goalrec.STATUS, say=out.append, emit=live.event_writer())
    G = goalrec.load(goalrec.GOAL)
    r = goalrec.remark(G)
    if always or goalrec.question(G) or r:
        for l in out + ([f"REMARK goal: {r}"] if r else []): say(l)


def answer(judge, change, say=print):
    """My answer to the goal's pace question, kept in the record: a judgement by look, with what I change; or the change alone."""
    import goalrec
    if judge: goalrec.cli_goal(["judge", judge[0], judge[1]] + ([f"change={change}"] if change else []), goalrec.GOAL, goalrec.STATUS, say=say)
    elif change:
        G = goalrec.load(goalrec.GOAL)
        if goalrec.found(G, change): goalrec.save(G, goalrec.GOAL, goalrec.STATUS); say(f"goal:     what I change is recorded: {change}")
        else: say("goal:     --change with no `behind` open: nothing to answer")


def _br(src, dst, box=None, scale=.5):
    import numpy as np
    from PIL import Image, ImageDraw
    im = Image.open(src).convert("RGB"); W, H = im.size; k = W / 1456.0; cx, fy = 728 * k, 405 * k + 1.5 * W / 120.0
    a = np.asarray(im).astype(np.float32) / 255; b = Image.fromarray((np.clip(a ** .35 * 1.15, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(b)
    t = W / 120.0
    for n in range(-60, 61, 5):
        x = cx + n * t; d.line([(x, fy - 4), (x, fy + 4)], fill=(255, 0, 255) if n % 10 == 0 else (0, 255, 255))
        if n % 10 == 0: d.text((x + 2, fy + 6), str(n), fill=(255, 0, 255))
    for n in range(-30, 31, 5):
        y = fy + n * t; d.line([(cx - 4, y), (cx + 4, y)], fill=(255, 0, 255))
        if n % 10 == 0: d.text((cx + 6, y), str(n), fill=(255, 0, 255))
    for img, out in ((im, dst[0]), (b, dst[1])):
        c = img.crop(tuple(box)) if box else img
        c.resize((max(1, int(c.size[0] * scale)), max(1, int(c.size[1] * scale)))).save(out, quality=85)


def follow(rows, st, now):
    """The wait for one task's end, fed the loop's new events in order. st: dict(unit, deadline) kept between calls. The deadline
    follows the task's OWN deadline as the loop says it ("task set" and "task budget": left = s from then).
    22 Dec night (flight claude_66, 19:19:49): an `until` turned true, the holding state replaced the go ("task set hold"; the go got
    no end event of its own) and this wait ran its full 25 s, 21 s idle. The step ends when its task ENDED, was REPLACED (another
    "task set" after mine: the wait then follows the one that replaced it, a hit's order or the holding state, to its own end, so
    the loop is never stopped under it), or the loop FROZE or ended, whichever comes first; the end row says which (step_end).
    -> the end row or None."""
    for r in rows:
        e, u = r["event"], r.get("unit")
        if e == "holding": st["why"] = r.get("why")
        if e == "dead":                                    # 23 Dec: the loop waits for the respawn in front (loop.DEAD_MAX), then hands over
            st["deadline"] = max(st["deadline"], now + 65.0); st.setdefault("by", []).append(f"{st['unit']} dropped: dead"); st["mine"] = True
        if e == "respawned": st.setdefault("by", []).append(f"respawned ({r.get('seen')})")
        if e == "task set":
            if not st.get("mine") and u == st["unit"]: st["mine"] = True
            elif st.get("mine"):
                st.setdefault("by", []).append(f"{st['unit']} replaced by {u}" + (f" ({st.get('why')})" if u == "hold" and st.get("why") else ""))
                st["unit"] = u
        if u == st["unit"] and e in ("task set", "task budget"):
            st["deadline"] = max(st["deadline"], now + float(r.get("left", r.get("budget", 0)) or 0) + 2.0)
        if e in ENDS and u == st["unit"] and r.get("then"):      # 23 Dec: the sheet has a line for this ending: the loop goes on by itself
            st.setdefault("by", []).append(f"{u} {e} -> sheet: {r['then']}"[:90]); st["mine"] = True; st["deadline"] = max(st["deadline"], now + 5.0); continue
        if e in ENDS and u == st["unit"] or e in ("frozen", "loop ended"):
            how = ("frozen" if e == "frozen" else "loop ended") if e in ("frozen", "loop ended") else ("ended" if not st.get("by") else "replaced")
            return dict(r, step_end=f"{how}: " + "; ".join(st.get("by", []) + [f"{e} {u or ''} {str(r.get('why') or '')[:60]}".strip()]))
    return None


def run(tasks, budget=40.0, first=None, box=None, scale=.5, dry=False, anyway=False, say=print, judge=None, change=None):
    T = {"start": time.time()}
    go = before(tasks, say=say, first=first, judge=judge, change=change)
    # 23 Dec: a step with a task in the wrong order sends the tasks BEFORE it and stops there, with the reason. The first can never be one.
    if not go:
        say(f"PARTIAL: sending the first {go.n} of {len(tasks)} line(s); stopping before line {go.n + 1} ('{tasks[go.n]}'): {go.why}")
        tasks = tasks[:go.n]
    # 22 Dec rehearsal: 20 s cut a descend of 20 tiles (28.7 s). A task with tiles=N gets the time its tiles need (about 1.5 s a tile dug, .4 s a tile walked).
    for t in tasks:
        m = re.search(r"tiles=(\d+)", t)
        if m: budget = max(budget, 8 + int(m.group(1)) * (1.6 if t.split()[0] in ("descend", "tunnel", "dig") else .5))
    cmds = commands(tasks, budget, first)
    if dry:
        say("DRY: nothing is sent. The commands, in order:"); nc, k = carried(cmds), 0
        for how, c, _t in cmds:
            k += how != "background"; say(f"  [{how}{', in the first lines of the loop' if how != 'background' and k <= nc else ''}] " + (subprocess.list2cmdline(c) if isinstance(c, list) else f"sleep {c} s while the loop holds its stances"))
        say(f"  then: wait for loop.lock to go; read {os.path.basename(ev_path())}; newest runs/*_look.png -> runs/step_last.jpg, runs/step_last_br.jpg")
        return None
    import preflight                                         # not a forecast: a second step would park the game under the loop that runs
    if preflight.check("loop", {}, preflight.state())[0]["verdict"] != "go": say("NOT SENT: a loop already runs (loop.lock)"); return None
    import goalrec
    goalrec_gate(lambda *_: None)                            # a due checkpoint is judged now and saved; before() has said its question
    answer(judge if judge and judge_ok(judge) else None, change, say)
    G = goalrec.load(goalrec.GOAL)
    if G and G.get("miss"):                                  # the step's own found says what I change: the goal's question is answered too
        why = next((parse_task(t)[1] for t in tasks if parse_task(t)[0] == "found"), None)
        if why: subprocess.run(LIVE + ["found", why], cwd=HERE, capture_output=True); say(f"found (goal behind): {why}")
    pos = os.path.getsize(ev_path()) if os.path.exists(ev_path()) else 0
    rows_all, res, broke, feed, started = [], [], False, [], None
    def more():
        nonlocal pos, feed
        got, feed = feed, []
        rows, pos = ev_since(pos); rows_all.extend(rows); return got + rows
    loop_cmd = next((c for how, c, _t in cmds if how == "background"), None)
    if loop_cmd:
        nc = carried(cmds); c = [x for x in loop_cmd]; ff = first_file(first, cmds, nc)
        if "--first" in c: c[c.index("--first") + 1] = ff
        else: c += ["--first", ff]
        with open(LOOP_OUT, "w", encoding="utf-8") as out:
            proc = subprocess.Popen(c, cwd=HERE, stdout=out, stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONUNBUFFERED="1"))
        ended = False; t_wait = time.time()
        while time.time() - t_wait < START_WAIT and started is None and not ended:
            alive = proc.poll() is None; rows = more()                       # asked before the read: what it wrote last is read
            k = next((i for i, r in enumerate(rows) if r["event"] == "loop started"), None)
            if k is not None: started, feed = rows[k], rows[k + 1:]           # its first task may already be set, or ended
            elif not alive or any(r["event"] == "loop ended" for r in rows): ended = True
            else: time.sleep(.1)
        T["loop started"] = time.time()
        if started is None:
            broke = True
            say("THE LOOP DID NOT START" + (f" (its process ended after {T['loop started'] - t_wait:.1f} s)" if proc.poll() is not None else f" in {START_WAIT:g} s; it is told to stop") + f". It said ({LOOP_OUT}):")
            for l in loop_said(): say("  " + l)
        else:
            sent = 0
            for how, c, t in cmds:
                if how not in ("wait end", "no wait", "sleep", "respawn"): continue
                t0 = time.time(); end = None; sent += 1; mine = sent <= nc      # mine: already in the loop's first lines
                if how == "respawn":                                 # 23 Dec: dead, the loop keeps the game in front and sends nothing
                    while time.time() - t0 < float(c) and end is None:
                        time.sleep(.15); end = next((r for r in more() if r["event"] in ("respawned", "frozen", "loop ended")), None)
                    res.append((t, end or {"event": "no outcome", "seen": f"no respawn read in {c} s"}, round(time.time() - t0, 1)))
                    if not end or end["event"] != "respawned": broke = True; break
                    continue
                if how == "sleep":                                   # a wait ends early when the loop froze (an `until`, low life, hits) or ended
                    while time.time() - t0 < float(c) and end is None:
                        time.sleep(.15); end = next((r for r in more() if r["event"] in ("frozen", "loop ended")), None)
                    if end: res.append((t, end, round(time.time() - t0, 1))); broke = True; break
                    res.append((t, {"event": "done", "seen": f"waited {c} s (stances held)"}, round(time.time() - t0, 1))); continue
                if not mine: tell_loop(c)
                name = parse_task(t)[1]
                if how == "no wait": res.append((t, {"event": "sent"}, 0.0)); continue
                # 22 Dec evening (rehearsal fault 4): the wait follows the task's OWN deadline as the loop says it ("task set" and "task
                # budget": left = s from then): a hit's back-off and stand lengthen it, and the loop always ends the task by it (or by
                # its stall check, or "loop ended"). The step's budget is only the least wait. Before: a fixed wait, NO END EVENT.
                st = dict(unit=name, deadline=t0 + budget)
                while time.time() < st["deadline"] and end is None:
                    rows = more(); end = follow(rows, st, time.time())
                    if end is None and proc.poll() is not None and not rows: end = dict(event="loop ended", why="the loop's process is gone")
                    if end is None: time.sleep(.15)
                res.append((t, end, round(time.time() - t0, 1)))
                if end and (end["event"] in ("frozen", "loop ended", "no outcome", "refused") or str(end.get("step_end", "")).startswith("replaced")): broke = True; break
        T["tasks"] = time.time(); stop = next(c for how, c, _t in cmds if how == "stop"); late = False
        if proc.poll() is None: tell_loop(stop)
        for _ in range(150):
            if proc.poll() is not None and not os.path.exists(os.path.join(HERE, "loop.lock")): break
            # a loop that starts after I gave up reads only what comes after its start: told again, or it would run with nobody behind it
            if started is None and not late and any(r["event"] == "loop started" for r in more()): late = True; tell_loop(stop)
            time.sleep(.1)
        if started and not any(r["event"] in ("task set", "stance set", "respawn wait") for r in rows_all + more()):
            say(f"THE LOOP ENDED BEFORE ITS FIRST TASK. It said ({LOOP_OUT}):")
            for l in loop_said(): say("  " + l)
    more(); T["stopped"] = time.time()
    for how, c, t in cmds:                                   # the units, one `live.py do` each, only when the loop part ended well
        if how != "unit": continue
        if broke: res.append((t, {"event": "not sent", "seen": "an earlier line of this step did not end well"}, 0.0)); continue
        t0 = time.time(); r = subprocess.run(c, cwd=HERE, capture_output=True, text=True, encoding="utf-8", errors="replace")
        ls = [l.strip() for l in ((r.stdout or "") + (r.stderr or "")).splitlines() if l.strip()]
        rl = next((l for l in ls if l.lower().startswith("result")), None); sl = next((l for l in ls if l.lower().startswith("seen")), "")
        rl = rl or next((l for l in ls if SAYS_WHY.search(l)), ls[-1] if ls else "no output")     # a refusal in its own words, not the last line
        ev = "done" if "done" in rl.lower() else "refused" if "refus" in rl.lower() else "no outcome"
        res.append((t, {"event": ev, "seen": (sl + " | " + rl)[:300]}, round(time.time() - t0, 1)))
        if ev != "done": broke = True
    if any(how == "unit" for how, _c, _t in cmds): T["units"] = time.time()
    for t, e, s in res: say(f"task {t}: {e['event'] if e else 'NO END EVENT within ' + str(budget) + ' s'} in {s} s  " + (f"[{e['step_end']}] " if e and e.get("step_end") else "") + f"{str((e or {}).get('seen') or (e or {}).get('why') or '')[:300]}")
    refused = {}
    for r in rows_all:
        if r["event"] == "body refused":
            k = re.search(r"blocked ([^;)]+)", str(r.get("why"))); refused[k.group(1) if k else str(r.get("why"))[:40]] = refused.get(k.group(1) if k else str(r.get("why"))[:40], 0) + 1
        elif r["event"] == "remark":                             # the goal's own is said at the step's start and end (goalrec_gate)
            if r.get("unit") != "goal": say(f"  {r.get('wall')} REMARK {r.get('unit')}: {str(r.get('why') or '')[:500]}")
        elif r["event"] in MATTER and r["event"] not in ("done",) and not (started is None and r["event"] == "refused"):      # a refused start is said above, in full
            lock = " [lock: missed before]" if "missed before" in str(r.get("why")) else " [lock: needs a look]" if "needs a look" in str(r.get("why")) else ""
            say(f"  {r.get('wall')} {r['event']} {r.get('unit') or ''} {str((r.get('why') if r['event'] in ('refused', 'goal pace') else None) or r.get('seen') or r.get('why') or '')[:300 if r['event'] == 'refused' else 120]}{lock}")
    if refused: say("  body refused [lock: dark guard]: " + ", ".join(f"{k} x{n}" for k, n in refused.items()))
    look = subprocess.run(next(c for how, c, _t in cmds if how == "look"), cwd=HERE, capture_output=True, text=True, encoding="utf-8"); T["look"] = time.time()
    say("look: " + " | ".join(l.strip()[:160 if l.strip().startswith("known") else 70] for l in (look.stdout or "").splitlines() if l.strip().startswith(("life", "menu", "lit", "parked", "slain", "night", "NOT SAFE", "safe", "known"))))
    fs = glob.glob(os.path.join(RUNS, "*_look.png"))
    if fs:
        f = max(fs, key=os.path.getmtime); out = (os.path.join(RUNS, "step_last.jpg"), os.path.join(RUNS, "step_last_br.jpg"))
        _br(f, out, box, scale); say(f"pictures: {out[0]} (plain), {out[1]} (brightened) from {os.path.basename(f)}")
    goalrec_gate(say, always=False)                          # the mind is here now: an open pace question is asked at this end, not in the run
    T["pictures"] = time.time()
    ks = list(T); say("clock: " + ", ".join(f"{ks[i]} {T[ks[i]] - T[ks[i - 1]]:.1f} s" for i in range(1, len(ks))) + f"; total {T[ks[-1]] - T['start']:.1f} s")
    return res


# ---------------------------------------------------------------- where the seconds went (no input)
def cost(date="20261221", t0="22:19", t1="23:15", say=print):
    ev = [json.loads(l) for l in open(os.path.join(RUNS, f"{date}.events.jsonl"), encoding="utf-8")]
    ev = [e for e in ev if t0 <= e.get("wall", "99")[:5] < t1]
    looks = sorted(os.path.getmtime(f) for f in glob.glob(os.path.join(RUNS, f"{date}_*_look.png")))
    loops, cur = [], None
    for e in ev:
        if e["event"] == "loop started": cur = dict(start=e["t"], tasks=[], ends=[], end=None)
        elif cur is None: continue
        elif e["event"] == "task set": cur["tasks"].append(e["t"])
        elif e["event"] in ("done", "no outcome") and e.get("unit") not in (None,): cur["ends"].append(e["t"])
        elif e["event"] == "loop ended": cur["end"] = e["t"]; loops.append(cur); cur = None
    rows = []
    for i, L in enumerate(loops):
        if not L["tasks"] or not L["ends"] or L["end"] is None: continue
        nxt = loops[i + 1]["start"] if i + 1 < len(loops) else None
        lk = [t for t in looks if L["end"] <= t <= (nxt or L["end"] + 120)]
        game = sum(max(0.0, e - s) for s, e in zip(L["tasks"], L["ends"]))
        rows.append(dict(to_task=L["tasks"][0] - L["start"], game=game, between=(L["ends"][-1] - L["tasks"][0]) - game,
                         stop=L["end"] - L["ends"][-1], look=(lk[0] - L["end"]) if lk else None, think=(nxt - (lk[-1] if lk else L["end"])) if nxt else None,
                         cycle=(nxt - L["start"]) if nxt else None, nlook=len(lk)))
    if not rows: say("no loops with tasks in the window"); return rows
    def med(k):
        v = sorted(r[k] for r in rows if r[k] is not None); return (v[len(v) // 2], sum(v) / len(v), len(v)) if v else (None, None, 0)
    cyc = [r for r in rows if r["cycle"] is not None and r["cycle"] < 180]
    say(f"{len(rows)} loops with a task, {date} {t0}-{t1} (cycles over 180 s left out of the cycle line: {sum(1 for r in rows if r['cycle'] and r['cycle'] >= 180)})")
    for k, what in (("to_task", "loop started -> first task set (drive.py's fixed 1.5 s + send)"), ("game", "tasks running (game time)"),
                    ("between", "between tasks in one loop (drive.py's 1.3 s + send)"), ("stop", "last outcome -> loop ended (send stop, the stop order)"),
                    ("look", "loop ended -> the look's picture (live.py look --park start-up)"), ("think", "the look -> the next loop started (my reading + the next loop's start-up and preflight)"),
                    ("cycle", "one loop start to the next")):
        m, a, n = med(k)
        if k == "cycle": v = sorted(r["cycle"] for r in cyc); m, a, n = (v[len(v) // 2], sum(v) / len(v), len(v)) if v else (None, None, 0)
        say(f"  {what:95s} median {m:6.1f} s, mean {a:6.1f} s (n {n})" if m is not None else f"  {what}: no data")
    g = sum(r["game"] for r in cyc); c = sum(r["cycle"] for r in cyc)
    say(f"  game time is {g:.0f} of {c:.0f} s of clock in the cycles under 180 s ({100 * g / c:.0f} %)" if c else "")
    return rows


def main(argv):
    if not argv or argv[0] in ("-h", "--help"): print(__doc__); return
    if argv[0] == "cost":
        a = dict(zip(argv[1::2], argv[2::2])); cost(a.get("--date", "20261221"), a.get("--from", "22:19"), a.get("--to", "23:15")); return
    tasks, opt, i = [], dict(budget=20.0, first=None, box=None, scale=.5, dry=False, anyway=False, judge=None, change=None), 0
    while i < len(argv):
        a = argv[i]
        if a == "--dry": opt["dry"] = True
        elif a == "--anyway": opt["anyway"] = True
        elif a in ("--budget", "--scale"): opt[a[2:]] = float(argv[i + 1]); i += 1
        elif a == "--first": opt["first"] = argv[i + 1]; i += 1
        elif a == "--judge": opt["judge"] = (argv[i + 1], argv[i + 2]); i += 2        # 23 Dec: on|behind "what I saw" (judge_ok)
        elif a == "--change": opt["change"] = argv[i + 1]; i += 1
        elif a == "--box": opt["box"] = [int(x) for x in argv[i + 1].split(",")]; i += 1
        else: tasks.append(a)
        i += 1
    if not tasks: print("no task given"); return
    run(tasks, **opt)


if __name__ == "__main__":
    main(sys.argv[1:])
