"""The plan with a minimal reactive pilot: my own rules between steps, reading only the look (as live).
The plan file (terraria/core/plans/quiz_*.json) has:
  goal, sheet, first-less (names and blind are told from the look each step, as my card does),
  limit_s (wall), think (s a step), world (surface|gen), surprises (list | "seeded:<kinds>"), truth (the task's measure by the world's truth),
  cycle: [ {"if": COND, "tasks": [...], "budget": S} ...]  the first entry whose `if` holds (or has none) is the step.
COND words (from the look only): night, day, dusk_in<S, wet, dark, foe_near, crystal, have_crystal, missed, gel>=N, picks>=N, x>=N, x<=N, phase==NAME.
heart: a named Life Crystal at any distance that I have not given up ("give_up": looks with it in view; crystal: only one close by); reach: it is
within the pick's reach; hx: tiles sideways to it, hy: tiles down (up: below 0), and in a task {hs} its side, {hn} the tiles sideways to come
within reach, {hd} {hu} the tiles down or up to its level. "sheet" may be a file of core/plans.
wets: steps in a row that told of water. still: steps in a row that left me where I was (under 1.5 tiles), a death and its respawn too. "anyway": send what preflight warns of, as step.py does live since 23 Dec.
"set": {"phase": NAME} on an entry changes the pilot's phase after it runs ("turn": to the other of `ways`).
usage: rehearse_pilot.py PLAN SEEDS(a-b) STARTS OUT.jsonl"""
import json, os, sys, re, io, contextlib, shlex, random, math
CORE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("REHEARSE_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "runs", "rehearse_pilot"))
os.makedirs(os.environ["REHEARSE_DIR"], exist_ok=True)
sys.path.insert(0, CORE); os.chdir(CORE)
import rehearse, goalrec, scenario, gamepad

def seeded_surprises(seed, spec, span):
    r = random.Random(seed * 7919 + 101); out = []; used = []
    def spot(w, lo=20):
        for _ in range(300):
            x = r.randint(lo, span - w - 5)
            if all(x + w + 8 < a or x > b + 8 for a, b in used): used.append((x, x + w)); return x
        return None
    kinds = spec.split(":", 1)[1].split(",")
    for k in kinds:
        if k == "lake" and r.random() < .6:
            w = r.randint(4, 60); x = spot(w)
            if x: out.append(dict(kind="lake", x=x, w=w, d=r.randint(2, 12)))
        if k == "pit" and r.random() < .4:
            x = spot(2)
            if x: out.append(dict(kind="pit", x=x, d=r.randint(2, 6)))
        if k == "wall" and r.random() < .3:
            x = spot(2)
            if x: out.append(dict(kind="wall", x=x, h=r.randint(3, 10)))
        if k.startswith("slimes"):          # a slime field: n slimes between a and b tiles east (GUESS density)
            m = re.match(r"slimes(\d+)@(\d+)-(\d+)", k); n, a, b = map(int, m.groups())
            xs = sorted(r.uniform(a, b) for _ in range(n)); xs = [x for x in xs if not any(p - 1 <= x <= q + 1 for p, q in used)]
            out.append(dict(kind="enemies", xs=xs))
    return out

def phase_way(P, phase):
    return (P.get("ways") or {}).get(phase, P.get("way", "east"))

def cond_ok(c, ctx):
    if "|" in c: return any(cond_ok1(x, ctx) for x in c.split("|"))
    return cond_ok1(c, ctx)

def cond_ok1(c, ctx):
    for part in c.split("&"):
        part = part.strip(); neg = part.startswith("!"); part = part.lstrip("!")
        if not part: continue
        if "~" in part:
            name, v = part.split("~", 1); ok = v.lower() in str(ctx.get(name.strip(), "")).lower()
            if ok == neg: return False
            continue
        m = re.match(r"^(\w+)\s*(<=|>=|==|<|>)?\s*(.*)$", part); name, op, v = m.groups()
        val = ctx.get(name)
        if op:
            try: v = float(v)
            except ValueError: pass
            ok = {"<": lambda a, b: a < b, ">": lambda a, b: a > b, "<=": lambda a, b: a <= b, ">=": lambda a, b: a >= b, "==": lambda a, b: a == b}[op](val, v) if val is not None else False
        else: ok = bool(val)
        if ok == neg: return False
    return True

def run(P, seed, start, W=None, stop=None, calls=400):
    """W: a world made by the caller. stop(W, L): the caller's finish line, asked after every tick (L None: between steps); its words, or None.
    calls: steps of mine at most."""
    sink = []; ended = None; tries = {}; ask = stop or (lambda W, L: None)
    watch = P.get("watch_crystals", False)
    navigator = None
    downhill = False
    if P.get("cave_route"):
        from cave_route import CaveRoute
        navigator = CaveRoute()
    survey = None
    if P.get("survey"):
        from cave_survey import Survey
        survey = Survey()
    target = None
    sightings = 0
    passage = None

    def location(body, dx, dy):
        return round(body.x() / rehearse.world.TILE + dx, 1), round(body.y() + dy, 1)

    def point_key(point):
        return tuple(round(v) for v in point)

    def interrupt(body, loop):
        nonlocal target, sightings
        if ask(body, loop):
            return True
        if navigator and loop is not None:
            meter = body.reading("water")
            bubbles = meter.value.get("bubbles") if meter.known and meter.value.get("under") else None
            if navigator.interrupt(tasks[-1], location(body, 0, 0)[0], body.t, bubbles):
                return True
        if watch and target is None and loop is not None and not body.head_under():
            reading = body.reading("in_sight")
            for obj in reading.value if reading.known else ():
                point = location(body, obj["dx"], obj["dy"])
                key = point_key(point)
                if obj["what"] == "Life Crystal" and tries.get(key, 0) < P.get("give_up", 8):
                    sightings += 1
                    target = point
                    return True
        return False

    world_kind = P.get("world", "surface")
    W = W or (rehearse.surface_world(seed, start) if world_kind == "surface" else rehearse.gen(seed, start))
    if world_kind == "gen": W.start = start
    sur = P.get("surprises", [])
    if isinstance(sur, str): sur = seeded_surprises(seed, sur, P.get("span", 400))
    texts = [rehearse.surprise(W, d) for d in sur]
    if P.get("dusk_at") is not None: rehearse.add_dusk(W, float(P["dusk_at"])); texts.append(f"dusk at game {P['dusk_at']} s")
    S = rehearse.new(seed, P.get("task", "plan"), P.get("limit_s", 600) / 60.0 + 5, start, say=sink.append, W=W, goal_on=True)
    sp = os.path.join(os.environ["REHEARSE_DIR"], "sheet.json"); sheet = P["sheet"] if isinstance(P["sheet"], dict) else json.load(open(os.path.join(CORE, "plans", P["sheet"]), encoding="utf-8")); json.dump(sheet, open(sp, "w", encoding="utf-8"))
    buf = []; S["over"] += P.get("goal_think", 60.0)
    rc = goalrec.cli_goal(["set"] + shlex.split(P["goal"]) + [f"sheet={sp}"], rehearse.goal_path(), None, clock=lambda: rehearse.wall(S), say=buf.append, extra=False)
    if rc: return dict(crash="goal not set: " + " | ".join(buf[-3:]))
    rows = []; phase = P.get("phase0", "go"); last = None; picks = 0; judged = 0; founds = 0
    limit = P.get("limit_s", 600); think = P.get("think", rehearse.THINK_S)
    T = P.get("truth", {})
    for n in range(400):
        ended = ("dead: " + str(S["deaths"][-1]["cause"]) if P.get("one_life") and S["deaths"] else None) or ask(S["W"], None) or ("the clock" if rehearse.wall(S) >= limit else f"{calls} calls" if S["steps"] >= calls else None)
        if ended: break
        if T.get("stop_on_measure", True) and measure_done(T, S, picks): break
        Lk = rehearse.look(S, mark=True); W = S["W"]
        left, why = W.until_change()
        G = goalrec.load(rehearse.goal_path()) or {}
        if G.get("ended"): ended = "the goal record ended"; break
        pre = []
        if G.get("ask"):          # a by-look checkpoint: I judge by what the look shows (a step of mine: think time)
            v = "on" if measure_done(T, S, picks) or T.get("judge_on", True) else "behind"
            S["over"] += 15.0; goalrec.cli_goal(["judge", v, "pilot: judged from the look"], rehearse.goal_path(), None, clock=lambda: rehearse.wall(S), say=buf.append, extra=False); judged += 1
            rows.append(dict(step="judge", clock=round(rehearse.wall(S), 1), ev="judged " + v)); continue
        if G.get("miss") or S.get("missed") or S.get("missed_units"):
            pre = [f'found why="{(last or "the pace is behind")[:80]}"']; founds += 1
        th = Lk["things"]
        ctx = dict(night=Lk["night"], day=not Lk["night"], dusk_in=(left if why == "dusk" else 1e9), wet=Lk["wet"] or Lk["under"], dark=Lk["blind"],
                   foe_near=any(t[3][0] == "enemy" and t[4] <= 10 for t in th), slime_near=any(t[3][0] == "enemy" and "Slime" in t[0] for t in th),
                   crystal=next((t for t in th if t[0] == "Life Crystal" and t[4] <= rehearse.N["named"]["*"]), None), foe=next((t for t in th if t[3][0] == "enemy"), None), have_crystal=W.items["crystal"] > 0,
                   gel=(G.get("count") or {}).get("Gel", 0), picks=picks, x=W.mx - W.spawn_x, depth=Lk["depth"], phase=phase, life=W.life,
                   surface=W.near_surface())
        def place(t):
            if watch:
                return point_key(location(W, t[1], t[2]))
            return round(W.mx + t[1]), round(W.my - t[2])
        limit_tries = P.get("give_up", 8)
        h = next((t for t in th if t[0] == "Life Crystal" and tries.get(place(t), 0) < limit_tries), None)
        if watch:
            if ctx["have_crystal"]:
                target = None
            elif h:
                target = location(W, h[1], h[2])
            elif target is not None:
                if tries.get(point_key(target), 0) >= limit_tries:
                    target = None
                else:
                    x, y = location(W, 0, 0)
                    h = ("Life Crystal", round(target[0] - x, 1), round(target[1] - y, 1))
        ctx["heart"] = h
        hx, hy = (h[1], h[2]) if h else (0.0, 0.0)
        # Escaping water is not an attempt to approach a crystal.
        if h and not (watch and ctx["wet"]):
            tries[place(h)] = tries.get(place(h), 0) + 1
        ctx.update(hx=abs(hx), hy=hy, reach=h and abs(hx) <= rehearse.N["pick_side"] and abs(hy) <= rehearse.N["pick_down"])
        ctx["passage"] = passage
        ctx["submerged"] = Lk["under"]
        if passage:
            phase = passage
        way = phase_way(P, phase)
        if survey and not (h or ctx["have_crystal"]):
            route = survey.detour(*location(W, 0, 0), Lk["s"]["floor"], way, Lk["s"]["water"])
            if route and not (ctx["wet"] or passage):
                phase = way = route
                ctx["detour"] = True
        ends = [x["at"] for x in rows if x.get("at")]; still = 0
        while still + 1 < len(ends) and math.dist(ends[-1 - still], ends[-2 - still]) < 1.5: still += 1
        if navigator and not (h or ctx["have_crystal"]):
            action, direction = navigator.choose(*location(W, 0, 0), way, Lk["s"]["floor"],
                                                 Lk["s"]["water"], ctx["surface"], ctx["wet"], passage, Lk["s"].get("slope", {}))
            if action:
                ctx["route"] = action
                way = direction
                # Preserve a chosen downhill route during recovery. In a
                # blind shaft, follow the climb away from the flooded side.
                if action == "scout":
                    downhill = True
                if action != "escape" and (action != "climb" or not downhill):
                    phase = way
        ctx["still"] = still; ctx["wets"] = next((k for k, x in enumerate(x for x in reversed(rows) if x.get("tasks")) if "water" not in f"{x['txt']} {x['own']}".lower()), len(rows))
        fl = Lk["s"]["floor"]["E" if way == "east" else "W"]; flo = Lk["s"]["floor"]["W" if way == "east" else "E"]
        ctx.update(cave_in=W.first_cave is not None and not W.near_surface(), floor=fl, floor_back=flo, way=way, last=last or "", tod=left if why == "dusk" else -left)
        e = next((e for e in P["cycle"] if cond_ok(e.get("if", ""), ctx)), None)
        if e is None: ended = "no line of the plan fits"; break
        back = "west" if way == "east" else "east"
        hn, hv = max(1, math.ceil(abs(hx) - rehearse.N["pick_side"])), max(1, math.ceil(abs(hy) - 1))
        tasks = [t.format(hx=hx, hy=hy, hs="east" if hx > 0 else "west", hn=hn, hd=hv, hu=hv, cx=ctx["crystal"][1] if ctx["crystal"] else 0, cy=ctx["crystal"][2] if ctx["crystal"] else 0, way=way, back=back,
                          fl=int(fl), fl45=int(min(P.get("cap", 45), fl)), flb=int(min(P.get("cap", 45), flo)),
                          fx=ctx["foe"][1] if ctx.get("foe") else 0, fside=("east" if ctx.get("foe") and ctx["foe"][1] > 0 else "west")) for t in e["tasks"]]
        first = [{"cmd": "tell", "name": "names", "value": dict(W.bar())}, {"cmd": "tell", "name": "blind", "value": bool(Lk["blind"])}] + P.get("first", [])
        out = []
        S = rehearse.step(pre + tasks, first=first, budget=float(e.get("budget", 25)), anyway=bool(P.get("anyway")), say=out.append, S=S, think=think, stop=interrupt if stop or watch else None)
        evs = S.get("last_events") or []
        if navigator:
            navigator.update(evs, W.life <= 0 or any(x["event"] == "dead" for x in evs))
        if watch:
            passage = next((x["way"] for x in evs if x["event"] == "passage"), None)
            if W.life <= 0 or any(x["event"] == "dead" for x in evs):
                target = passage = None
        np_ = sum(1 for x in evs if x.get("event") == "picked up")
        picks += np_
        res = S.get("last_res") or []
        o = res[-1][1] if res else {}
        ev = str(o.get("event")); txt = str(o.get("seen") or o.get("why") or "")
        fz = [x for x in evs if x.get("event") == "frozen" and x.get("why") != "stop"]
        idle = sum(b - a for a, b, w in (S.get("acc") or {}).get("idle", []) if b - a >= 1 and abs((b - a) - rehearse.TO_TASK) > .05)
        refs = [str(x[1].get("why"))[:160] for x in res if x[1].get("event") in ("NOT SENT", "refused")] + [str(x.get("why"))[:160] for x in evs if x.get("event") == "refused"]
        rows.append(dict(line=P["cycle"].index(e), at=(round(W.mx, 1), round(W.my, 1)), dead=bool(evs and any(x.get("event") == "dead" for x in evs)), step=n, clock=round(rehearse.wall(S), 1), game=round(W.t, 1), tasks=pre + tasks, ev=ev, txt=txt[:160], own=next((str(x.get("seen") or x.get("why") or "") for x in evs if x.get("event") in ("done", "no outcome") and x.get("unit") == tasks[-1].split()[0]), ""), frozen=[str(x.get("why"))[:160] for x in fz],
                         idle=round(idle, 1), refused=refs, x=round(W.mx - W.spawn_x, 1), life=round(max(0, W.life)), night=W.is_night(), picks=picks,
                         sheet=[f"{x.get('unit')}->{x.get('do')}" for x in evs if x.get("event") == "sheet line"], held=[str(x.get("seen") or x.get("why"))[:100] for x in evs if x.get("event") == "held"]))
        last = f"{ev}: {txt}"
        if e.get("set"): p = e["set"].get("phase", phase); phase = next((w for w in P["ways"] if w != phase), phase) if p == "turn" else p
    W = S["W"]; G = goalrec.load(rehearse.goal_path()) or {}
    sk = [k for k in W.kills if not str(k[1]).startswith("z")]; zk = [k for k in W.kills if str(k[1]).startswith("z")]
    r = dict(seed=seed, start=start, sightings=sightings, surprises=texts, clock=round(rehearse.wall(S), 1), game=round(W.t, 1), x=round(W.mx - W.spawn_x, 1), depth=round(W.prof.get(0, 0) - W.my, 1),
             life=round(max(0, W.life)), deaths=len(S["deaths"]), causes=[d["cause"] for d in S["deaths"]], death_clock=[d["clock"] for d in S["deaths"]],
             night=W.is_night(), slime_kills=len(sk), zombie_kills=len(zk), picks=picks, gel=(G.get("count") or {}).get("Gel", 0),
             cave=W.first_cave, surface=W.near_surface(), crystal_seen=min([c["seen"] for c in W.crystals if c["seen"] is not None], default=None),
             taken=any(c["taken"] for c in W.crystals), used=S["used"], hits=len(W.dmg), judged=judged, founds=founds, steps=S["steps"],
             goal_ended=G.get("ended"), refusals=S["refusals"], rows=rows, measure=measure_value(T, S, picks), maxx=max([x for t, x, y in W.path] or [W.mx]) - W.spawn_x, minx=min([x for t, x, y in W.path] or [W.mx]) - W.spawn_x)
    r["reached"] = measure_done(T, S, picks); r["ended"] = ended
    if "reach_x" in T:
        tx = T["reach_x"]; sg = 1 if tx > 0 else -1
        h = next((t for t, x, y in W.path if (x - W.spawn_x) * sg >= abs(tx)), None)
        r["reach_t_game"] = h
        # wall clock when reached: the step row whose game time passes it
        r["reach_clock"] = next((row["clock"] for row in rows if row.get("game") is not None and h is not None and row["game"] >= h), None)
    if "night_at" in T:        # T4: where was I when night came, and after
        r["sheltered_at_night"] = night_shelter(W)
    return r

def night_shelter(W):
    # the path's first night sample: under the surface by 3+ tiles, or not on the open surface
    import scenario
    out = []
    for t, x, y in W.path:
        if (W.t_off + t) % (scenario.DAY_S + scenario.NIGHT_S) >= scenario.DAY_S:
            c = int(math.floor(x)); out.append(W.prof.get(c, 0) - y); break
    return out[0] if out else None

def measure_value(T, S, picks):
    W = S["W"]; k = T.get("kind")
    if k == "kills": return len([1 for _, w in W.kills if not str(w).startswith("z")])
    if k == "reach": return round((W.mx - W.spawn_x), 1)
    if k == "heart": return dict(cave=W.first_cave, taken=any(c["taken"] for c in W.crystals))
    return None

def measure_done(T, S, picks):
    W = S["W"]; k = T.get("kind"); G = goalrec.load(rehearse.goal_path()) or {}
    if k == "kills":   # the pilot's own stop: by its counter (Gel or pickups), never by the truth
        src = T.get("stop_by", "gel")
        if src == "gel": return (G.get("count") or {}).get("Gel", 0) >= T["gel_target"]
        return picks >= T["target"]
    if k == "reach":
        tx = T["reach_x"]; sg = 1 if tx > 0 else -1
        return any((x - W.spawn_x) * sg >= abs(tx) for t, x, y in W.path)
    if k == "heart": return S["used"] is not None
    return False

def main():
    a = sys.argv[1:]; path, seeds, starts, out = a[0], a[1], a[2].split(","), a[3]
    s0, s1 = map(int, seeds.split("-")); P = json.load(open(path, encoding="utf-8"))
    with open(out, "w", encoding="utf-8") as f:
        for start in starts:
            for seed in range(s0, s1 + 1):
                try:
                    with contextlib.redirect_stdout(io.StringIO()): r = run(P, seed, start)
                except Exception as e:
                    import traceback; r = dict(seed=seed, start=start, crash=f"{type(e).__name__}: {e}", tb=traceback.format_exc()[-2000:])
                r["plan"] = os.path.basename(path); f.write(json.dumps(r, default=str) + "\n"); f.flush()
    print("done", out)

if __name__ == "__main__": main()
