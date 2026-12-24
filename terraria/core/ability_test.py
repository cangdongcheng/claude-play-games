"""core/ability_test.py   The abilities of knowledge/abilities.json, each measured on its FAMILY of generated situations (23 Dec 2026).

    ability_test.py [ID ...] [--seeds N] [--quick] [-v]     the board (all, or the named abilities); written to runs/ability_board.json
    ability_test.py hunt [ID ...] [--plan patrol|hunt]           the "hunt" abilities (kill exactly N): hunt_test.py
    ability_test.py heart [ID ...] [--seeds N] [--seed0 K]     the "heart" abilities, on real terrain: heart_test.py
    ability_test.py agree                                   the live events of 23 Dec beside what the stand-in gives for the same order

The player is the real one: loop.Loop, holds.make(), the guards, a goal and a sheet, opened and stepped by rehearse.py (new, step).
The worlds are rehearse.py's generators with ranges from each ability's `params` in abilities.json. An order is a task line as I send it.
CALL    a step that comes back to me before the finish line: a freeze, a hold, a refusal, an ending the sheet does not answer.
POLICY  a call is answered by the SAME order, once. A second call within SAME tiles of the first ends the run ("stuck"); farther on
        it counts as a new place and the order goes once more. Nothing else is ever sent, so later obstacles are measured too.
What a sense reads from a picture, the bag and crafting are not in the stand-in: NOT TESTABLE, never passed."""
import collections, json, math, os, random, re, statistics, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(os.path.dirname(HERE), "limbs"), os.path.dirname(HERE)) if p not in sys.path]
os.environ.setdefault("REHEARSE_DIR", os.path.join(tempfile.gettempdir(), "ability_test"))
import rehearse as R, scenario, world

FILE = os.path.join(os.path.dirname(HERE), "knowledge", "abilities.json"); BOARD = os.path.join(HERE, "runs", "ability_board.json")
SHEET = os.path.join(HERE, "plans", "quiz_ocean_sheet.json")
SAME = 3.0
GOAL = 'what="travel east" why="the ability board" limit=none:asked measure="by look: past the finish line" predict="at the run speed"'
DARK = ' dark="open surface: the walk watches ahead itself and stops short of what it sees"'
def go(n, more=""): return f"go way=east tiles={n} fight=0{more}{DARK}"


# ---------------------------------------------------------------- places
def land(seed, flat=False, spawns=False, night=None, **carry):
    """The surface of rehearse.surface_world with the scene reading on; nothing on it but what a family adds."""
    W = R.surface_world(seed, "day", flat); W.scene_on = True; W.eyes = []
    W.spawn = dict(day_slimes=spawns, night_zombies=spawns); W.carry.update(carry)
    if flat: W.tree.clear()
    if night: W.t_off = scenario.DAY_S + 20.0
    return W
def put(W, x, y=None):
    W.mx = W.x0 = float(x); W.my = W.floor(W.mx, world.Y1 - 1 if y is None else y); W.y0 = W.top_y = W.my; W.last_change = (0.0, W.mx, W.my, 0)
def shift(W, x, h):
    """All the ground from x on h tiles higher (lower: h < 0)."""
    for c in range(x, world.X1 - 4):
        top = W.prof[c] + h; W.solid[c - world.X0, :top - world.Y0] = True; W.solid[c - world.X0, top - world.Y0:] = False; W.prof[c] = W.surface[c] = top
    R._clear_trees(W, x - 2, x + 2); W._top = None
def rough(W, r, p, upto, x=14):
    """Rises, dips, pits, trunks at random spacing up to `upto`. -> text."""
    out = []
    while x < upto:
        k = r.choice(p["kinds"]); q = lambda n: r.randint(*p[n])
        if k == "rise": h, w = q("rise_h"), q("rise_w"); out.append(R.add_ledge(W, x, h, w)); x += w + 3 * h
        elif k == "dip": d = q("dip_d"); out.append(R.add_dip(W, x, d)); x += 3 * d
        elif k == "pit": w = q("pit_w"); out.append(R.add_pit(W, x, q("pit_d"), w)); x += w
        elif k == "lake": w = q("lake_w"); out.append(R.add_lake(W, x, w, q("lake_d"))); x += w
        else: w = q("trunk_w"); out.append(R.add_wall(W, x, R.O["trunk_h"], w).replace("wall", "trunk")); x += w
        x += q("spacing")
    return out


# ---------------------------------------------------------------- one run
dry = lambda W: not (W.in_water() or W.waist_wet() or W.head_under()) and not W.air
def case(W, orders, finish, ok=None, cap=300.0, each=None, sheet=True, lives=1, what="", tag="", x1=None, **kw):
    return dict(W=W, orders=orders, finish=finish, ok=ok or (lambda W, r: r["calls"] == 0), cap=cap, each=each, sheet=sheet, lives=lives, what=what, tag=tag, **kw)


def drive(seed, C, say):
    """The orders in turn under the policy above, until the finish line, the last life, the time cap, or stuck. -> the row."""
    W = C["W"]; x0 = W.mx; buf = []; m = C["m"] = dict(best=x0); sheet = None
    if C["sheet"]: sheet = R._p("ability_sheet.json"); json.dump(json.load(open(SHEET, encoding="utf-8"))["sheet"], open(sheet, "w", encoding="utf-8"))
    S = R.new(seed, "ability " + C["tag"], 1e6, say=buf.append, W=W, goal=GOAL, sheet=sheet)
    if C.get("places"): S["places"] = C["places"]
    t0 = W.t; ends = []; calls = i = 0; at = None; end = None
    def stop(W_, L):
        m["best"] = max(m["best"], W.mx)
        if C["each"]: C["each"](W, L, m)
        return W.life > 0 and C["finish"](W) or W.t - t0 > C["cap"]
    while end is None:
        first = [{"cmd": "tell", "name": "names", "value": dict(W.bar())}, {"cmd": "tell", "name": "blind", "value": False}]
        clear = ['found why="the same order again"'] if S.get("missed_units") or S.get("missed") else []
        S = R.step(clear + [C["orders"][i]], first=first, budget=600.0, say=buf.append, S=S, think=0.0, stop=stop)
        e = (S.get("last_res") or [("", {}, 0)])[-1][1]; txt = f"{e.get('event')}: {e.get('seen') or e.get('why') or ''}"
        if len(S["deaths"]) >= C["lives"]: end = "dead: " + str(S["deaths"][-1]["cause"])
        elif W.life > 0 and C["finish"](W): end = "finished"
        elif W.t - t0 > C["cap"]: end = "time is up"
        elif len(S["deaths"]) > m.get("deaths", 0): m["deaths"] = len(S["deaths"]); i = 0; at = None; ends.append("dead: " + str(S["deaths"][-1]["cause"])); continue
        elif e.get("event") == "done" and e.get("unit") != "hold" and i + 1 < len(C["orders"]): i += 1; at = None; continue
        elif e.get("event") == "done" and C.get("by_done"): end = "finished"
        if end != "finished" and not (end or "").startswith("dead"):
            if end is None: calls += 1; ends.append(txt)
            if end is None and at is not None and abs(W.mx - at) < SAME: end = "stuck"
            at = W.mx
        say(f"    t {W.t - t0:6.1f} x {W.mx - x0:+7.1f} life {W.life:4.0f}  {C['orders'][i][:40]} -> {txt[:200]}")
    last = [f"{e['event']}: {e.get('seen') or e.get('why')}" for e in S.get("last_events", ()) if e["event"] in ("done", "no outcome", "answer did not work")]
    if end.startswith("dead") or end == "time is up": ends.append(end + (f"; the last ending the sheet had answered: {last[-1]}" if end == "time is up" and last else ""))
    r = dict(seed=seed, tag=C["tag"], what=C["what"], end=end, t=round(W.t - t0, 1), x=round(m["best"] - x0, 1), calls=calls, deaths=len(S["deaths"]), life=0 if end.startswith("dead") else round(max(0, W.life)), ends=ends, faults=len((W.faults or {}).get("log", ())))
    r["speed"] = round(r["x"] / max(.1, r["t"]), 2); r.update({k: v for k, v in m.items() if k not in ("best", "deaths") and isinstance(v, (int, float))})
    r["ok"] = bool((end == "finished" or C.get("any_end")) and C["ok"](W, r))
    say(f"  seed {seed} {C['tag']}: {'ok ' if r['ok'] else 'NO '} {end}, +{r['x']} in {r['t']} s, calls {calls}, life {r['life']} {({k: v for k, v in m.items() if k[0] != '_' and k not in ('best', 'fast')}) or ''} | {C['what'][:160]}")
    return r


# ---------------------------------------------------------------- the families: (seed, its random stream, params) -> cases, one row each
def f_ground(s, r, p):
    W = land(s); what = "; ".join(rough(W, r, p, p["tiles"] - 5)); fin = p["tiles"]
    return [case(W, [go(fin + 20)], lambda W: W.mx >= fin, cap=fin / p["min_speed"] * 2, what=what)]


def f_see_ahead(s, r, p):
    out = []
    for kind in p["kinds"]:
        for dark in (False, True):
            W = land(s, flat=True, night=dark); x = r.randint(*p["run_up"])
            if dark: W.night_dim = [(world.X0, world.X1, 0.0)]
            if kind == "water": w = R.add_lake(W, x, r.randint(*p["lake_w"]), r.randint(*p["lake_d"]))
            elif kind == "drop": w = R.add_pit(W, x, p["drop_d"], r.randint(*p["drop_w"]))
            elif kind == "wall": w = R.add_wall(W, x, R.O["trunk_h"], 4)
            else: w = R.draw_cave_hill(W, x, r)
            def each(W, L, m, x=x):
                d = x - (W.feet(W.mx)[1] + 1)
                if "warn" not in m and W.vx > 6: m["fast"] = 1.0
                if "warn" not in m and m.get("fast") and ((W.last_cmd or {}).get("legs") or {}).get("move") != "east": m["warn"] = float(d)      # my legs let go of the key
            out.append(case(W, [go(x + 60)], lambda W, x=x: W.mx > x + 3, lambda W, r_: r_.get("warn", 0.0) >= p["warn"], cap=60, each=each, sheet=False, any_end=True, what=w, tag=kind + (" dark" if dark else " day")))
    return out


def in_water(s, r, p, limit):
    W = land(s, flat=True, platform=p.get("platforms", 0)); w, d = r.randint(*p["in_w"]), r.randint(*p["in_d"]); x = 10; what = R.add_lake(W, x, w, d)
    a = r.randint(3, w - 3); put(W, x + a, -d + .5); way = "west" if a < w / 2 else "east"
    return case(W, [f"go way={way} tiles={w} swim=out"], dry, lambda W, r_: r_["t"] <= limit, cap=60, tag="start in it", what=f"{what}, start {a} in")
def f_water(s, r, p):
    W = land(s, platform=p["platforms"]); x, w = r.randint(20, 40), r.randint(*p["lake_w"]); what = R.add_lake(W, x, w, r.randint(*p["lake_d"]))
    return [case(W, [go(x + w + 15)], lambda W: W.mx >= x + w + 4 and dry(W), lambda W, r_: W.breath_min >= world.BREATH_S / 2, cap=200, tag="cross", what=what), in_water(s, r, p, p["out_s"])]


def f_heights(s, r, p):
    out = []; soft = lambda W, r_: all(d <= p["fall_dmg"] for _, _, d in W.falls)
    for kind in ("cliff", "sloped foot", "overhang", "drop"):
        W = land(s, flat=True, platform=p["platforms"]); W.items["rope"] = p["rope"]; x = 20; put(W, x - 4)
        if kind == "drop":
            d = r.randint(*p["drop"]); shift(W, x, -d)
            out.append(case(W, [f"descend tiles={d}", f"tunnel way=east tiles=12 item=pick"], lambda W, d=d: W.mx > x + 2 and W.my <= -d + 1 and not W.air, soft, cap=60 + 4 * d, tag=kind, what=f"{d} down")); continue
        h = r.randint(*p["cliff"])
        if kind == "sloped foot":
            for c in range(x - 5, x): W.solid[c - world.X0, :(c - x + 6) // 2 - world.Y0] = True; W.prof[c] = (c - x + 6) // 2
            put(W, x - 4)
        shift(W, x, h)
        if kind == "overhang":
            for c in range(x - 7, x): W.solid[c - world.X0, min(h, p["lip"]) - world.Y0:h + 1 - world.Y0] = True; W.prof[c] = W.surface[c] = h + 1
            W._top = None
        out.append(case(W, [f'ladder up={h} item="Wood Platform" way=east', go(12)], lambda W, h=h: W.mx > x + 1 and W.my >= h and not W.air, soft, cap=60 + 6 * h, tag=kind, what=f"{h} up"))
    return out


def f_enemies(s, r, p):
    out = []
    for night in (False, True):
        def ground(spawns): W = land(s, spawns=spawns, night=night); W.eyes_on = spawns; return W
        fin = p["tiles"]; b = drive(s, case(ground(False), [go(fin + 20)], lambda W: W.mx >= fin, cap=200, tag="empty"), lambda *a: None); W = ground(True)
        xs = sorted(r.uniform(15, fin - 10) for _ in range(r.randint(*p["n"]))); what = R.add_enemies(W, xs, night)
        out.append(case(W, [go(fin + 20)], lambda W: W.mx >= fin, lambda W, r_, b=b: r_["life"] >= p["life"] and r_["calls"] == 0 and r_["speed"] >= .5 * b["speed"], cap=200, tag="night" if night else "day", what=f"{what}; empty ground {b['speed']} t/s ({b['end']})"))
    return out


def f_life(s, r, p):
    W = land(s); W.items["potion"] = p["potions"]; xs = sorted(r.uniform(12, 90) for _ in range(p["slimes"])); what = R.add_enemies(W, xs, False)
    for _ in range(p["zombies"]): W.add_zombie(r.uniform(20, 90))
    def each(W, L, m):
        if W.life <= W.life_max / 2: m["low"] = 1.0
        if W.items["potion"] < p["potions"]: m.setdefault("healed_at", W.dmg[-1][0] if W.dmg else 0.0)
    return [case(W, [go(140)], lambda W: W.mx >= 120, lambda W, r_: "healed_at" in r_ and r_["deaths"] == 0, cap=200, each=each, any_end=True, only="low", what=what + f", {p['zombies']} walkers")]


def f_night(s, r, p):
    """From nightfall to dawn on a wide surface, moonlit or as black as the slope of 23 Dec 10:06 (light on me 0 %)."""
    keep = world.X0, world.X1; world.X0, world.X1 = -60, p["wide"] + 40; black = r.random() < p["black"]
    W = land(s, spawns=True, platform=p["platforms"], torch=p["torches"]); W.eyes_on = True; W.t_off = scenario.DAY_S
    if black: W.night_dim = [(world.X0, world.X1, 0.0)]
    what = "; ".join(rough(W, r, p["rough"], p["wide"] - 40)[:12])
    def each(W, L, m):
        if W.roofed() and abs(W.vx) < 1: m["sealed"] = round(m.get("sealed", 0.0) + world.DT, 2)
    return [case(W, [go(p["wide"])], lambda W: not W.is_night() or W.mx > p["wide"] - 60, lambda W, r_: r_["x"] >= p["tiles"] and r_["deaths"] == 0 and r_.get("sealed", 0) < p["sealed_s"], cap=scenario.NIGHT_S + 5, each=each, what=what, tag="black" if black else "moonlit", grid=keep)]


def blind_legs(W, L, m):
    mv = ((W.last_cmd or {}).get("legs") or {}).get("move"); m["_b"] = m.get("_b", 0.0) + world.DT if mv and abs(W.vx) > 1 and W.blind() else 0.0; m["blind_s"] = round(max(m.get("blind_s", 0.0), m["_b"]), 1); m["torches"] = W.torches_used
def f_light(s, r, p):
    good = lambda W, r_: r_.get("blind_s", 0) <= p["blind_s"] and r_.get("torches", 0) <= max(1, r_["x"] / p["torch_tiles"]); n = r.randint(*p["dark"]); out = []
    W = land(s, night=True, torch=p["torches"]); W.night_dim = [(30, 30 + n, 0.0)]
    out.append(case(W, [go(n + 60)], lambda W: W.mx >= 40 + n, good, cap=200, each=blind_legs, tag="night", what=f"{n} tiles of black country"))
    W = land(s, flat=True, torch=p["torches"]); f = -20
    for c in range(-6, n + 20): R._air(W, c, f, f + 5)
    put(W, 0, f + 1); out.append(case(W, [f"explore way=east tiles={n}"], lambda W: W.mx >= n - 2, good, cap=200, each=blind_legs, tag="cave", what=f"a level cave of {n}"))
    return out


def f_route(s, r, p):
    import places; out = []; out_of_it = lambda W, r_: W.first_cave is None
    for marked in (False, True):
        q = random.Random(s * 77 + 1); W = land(s, flat=True, platform=p["platforms"]); x = q.randint(*p["run_up"]); what = R.draw_cave_hill(W, x, q); far = x + W.hill_len; kw = {}
        if marked:
            root = tempfile.mkdtemp(); places.save_pose("ability", places.Pose(), root); kw = dict(places=("ability", root))
            places.add("ability", "death", x + 26, x + 34, 13.0, "a shaft in this cave: a fall of 48", "felt (the loop's dead)", 3.0, "drop", root)
        out.append(case(W, [go(far + 20 - int(W.mx))], lambda W, far=far: W.mx > far + 2, out_of_it, cap=200, tag="marked deadly" if marked else "cave mouth", what=what, **kw))
    return out


def f_recover(s, r, p):
    W = land(s, flat=True); d = p["pit_d"]; R.add_pit(W, -1, d, 2); put(W, 0, 0); what = f"pit {d} deep, slimes"
    for _ in range(r.randint(*p["slimes"])): W.add_slime(r.choice((-1, 1)) * r.uniform(3, 9))
    out = [case(W, [go(12)], lambda W: W.my >= 0 and not W.air, lambda W, r_: r_["t"] <= p["out_s"] and r_["deaths"] == 0, cap=60, tag="pit", what=what), in_water(s, r, p, p["out_s"])]
    W = land(s, flat=True); w, h = r.randint(*p["lake_w"]), r.randint(*p["cliff"]); x = 20 + w + 20; what = f"{R.add_lake(W, 20, w, 8)} with my row over it, then {h} up beside my ladder"; shift(W, x, h)
    W.plat = {(c, -1) for c in range(20, 20 + w)} | {(c, k) for c in (x - 2, x - 1) for k in range(0, h)}; fin = x + p["beyond"]
    return out + [case(W, [go(fin + 10)], lambda W: W.mx >= fin, lambda W, r_: r_["t"] <= p["times"] * fin / world.RUN, cap=120, tag="way back", what=what)]


def f_whole(s, r, p):
    keep = world.X0, world.X1; R.OCEAN_X, was = p["tiles"], R.OCEAN_X
    try: W, sur = R.ocean_world(s)
    finally: R.OCEAN_X = was
    W.carry.update(platform=p["platforms"], torch=p["torches"]); W.items["potion"] = p["potions"]; W.block_reach = (5, 3.5); R.add_faults(W, s); fin = p["tiles"] - 12
    return [case(W, [go(fin + 100)], lambda W: W.mx >= fin, lambda W, r_: r_["deaths"] <= 1 and r_["calls"] <= r_["x"] / 200, cap=p["days"] * (scenario.DAY_S + scenario.NIGHT_S), lives=p["lives"], grid=keep, what="; ".join(sur))]


FAMILY = dict(ground=f_ground, see_ahead=f_see_ahead, water=f_water, heights=f_heights, enemies_moving=f_enemies, life=f_life, night=f_night, light=f_light,
              route=f_route, recover=f_recover, whole=f_whole)


# ---------------------------------------------------------------- the board
def cause(t):
    """An ending without its numbers, to count it by."""
    return re.sub(r"[-+]?\d+(\.\d+)?", "#", t)[:60]


def measure(A, seeds, say):
    p = A["params"]; rows = []; t0 = time.time()
    if A["id"] not in FAMILY: return dict(id=A["id"], verdict="NOT TESTABLE", why=p["not_testable"])
    for s in seeds:
        for C in FAMILY[A["id"]](s, random.Random(s * 6007 + 29), p):
            grid = C.get("grid")
            try: rw = drive(s, C, say)
            finally:
                if grid: world.X0, world.X1 = grid
            if C.get("only") and not rw.get(C["only"]): rw["ok"] = None                 # the situation asked about never came up in this run
            rows.append(rw)
    J = [r for r in rows if r["ok"] is not None]; rate = sum(r["ok"] for r in J) / max(1, len(J)); by = {}; ends = [(cause(e), e) for r in rows for e in r["ends"]]
    for r in J: by.setdefault(r["tag"], []).append(r["ok"])
    med = statistics.median([r["speed"] for r in rows]); more = p.get("median_speed"); tiles = sum(r["x"] for r in rows)
    B = dict(id=A["id"], verdict="PASS" if J and rate >= p["rate"] - 1e-9 and (not more or med >= more) else "FAIL", rate=round(rate, 3), mark=p["rate"], seeds=len(seeds), runs=len(rows), judged=len(J), by={k: f"{sum(v)}/{len(v)}" for k, v in by.items()},
             speed=round(med, 2), calls=sum(r["calls"] for r in rows), calls_per_100=round(100 * sum(r["calls"] for r in rows) / max(1.0, tiles), 2), deaths=sum(r["deaths"] for r in rows), not_tested=p.get("not_tested"),
             top=[(n, next(e for c_, e in ends if c_ == c)[:200]) for c, n in collections.Counter(c for c, _ in ends).most_common(3)], real_s=round(time.time() - t0), rows=rows)
    return B


def show(B, say=print):
    if B["verdict"] == "NOT TESTABLE": say(f"{B['id']:15s} NOT TESTABLE: {B['why']}"); return
    say(f"{B['id']:15s} {B['verdict']}  {B['rate']:4.0%} (mark {B['mark']:.0%}) of {B['judged']}/{B['runs']} runs, {B['seeds']} seeds; {B['speed']:5.2f} t/s; calls {B['calls']} = {B['calls_per_100']}/100 tiles; deaths {B['deaths']}; {B['real_s']} s"
        + ("  " + ", ".join(f"{k} {v}" for k, v in B["by"].items()) if len(B["by"]) > 1 else ""))
    for n, e in B["top"]: say(f"{'':17s}{n:3d} x {e[:170]}")
    if B["not_tested"]: say(f"{'':17s}not tested: {B['not_tested']}")


def settings(D):
    """The stand-in's switches for every ability (abilities.json "sim")."""
    os.makedirs(R._dir(), exist_ok=True); world.FILM_WATER = bool(D["sim"]["film_water"]); scenario.V["zombie_speed"] = R.OCEAN_ZOMBIE


def main(a):
    D = json.load(open(FILE, encoding="utf-8")); settings(D); quick = "--quick" in a; t0 = time.time(); said = print if "-v" in a else (lambda *x: None)
    if a[:1] == ["agree"]: return agree(said)
    if a[:1] == ["hunt"]: import hunt_test; return hunt_test.main(a)
    if a[:1] == ["heart"]: import heart_test; return heart_test.main(a)
    n = int(a[a.index("--seeds") + 1]) if "--seeds" in a else None; ids = [x for i, x in enumerate(a) if not x.startswith("-") and a[i - 1:i] != ["--seeds"]]; board = []
    for A in D["abilities"]:
        if ids and A["id"] not in ids: continue
        B = measure(A, range(n or A["params"].get("quick" if quick else "seeds", 1)), said); show(B); board.append(B)
    if not ids: json.dump(dict(t=time.strftime("%Y-%m-%d %H:%M"), command="ability_test.py " + " ".join(a), real_s=round(time.time() - t0), board=board), open(BOARD, "w", encoding="utf-8"), indent=1)
    print(f"{sum(B['verdict'] == 'PASS' for B in board)} of {len(board)} pass, {sum(B['verdict'] == 'NOT TESTABLE' for B in board)} not testable; {time.time() - t0:.0f} s" + ("" if ids else f"; {BOARD}"))


# ---------------------------------------------------------------- the live events of 23 Dec beside the stand-in
def agree(said):
    def run(W, orders, finish=lambda W: False, **kw): C = case(W, orders, finish, **kw); r = drive(1, C, said); r["last"] = (r["ends"] or [r["end"]])[0][:150]; return r
    P = [("order", "live", "stand-in", "agree")]
    def row(o, live, sim, ok): P.append((o, live, sim, "yes" if ok else "NO"))
    W = land(1, flat=True); R.add_cave_hill(W, 40, 7, 15, 4, 12, (4, 3), 3, 48, seen=False); r = run(W, [go(120)], cap=60)
    row("go toward a hill, cave mouth level with the ground (deaths 92-94)", "in 24-28 tiles, a fall of about 48, dead", f"{r['end']}, {r['x']:.0f} tiles on (mouth at 40): {r['last']}", W.first_cave is not None and r["deaths"])
    W = land(1, flat=True); W.solid[36 - world.X0:, :5 - world.Y0] = True; R.add_lake(W, 20, 16, 5); W.prof.update({c: 5 for c in range(36, world.X1 - 4)}); W._top = None; r = run(W, [go(60, ' cross="the far bank is in view"')], lambda W: W.mx > 38, cap=80, sheet=False)
    row("go into a pond 16 wide, 5 deep, its far bank a 5-tile wall (death 91)", "at the wall under water 40 s; drowned", f"{r['end']}, breath least {W.breath_min:.0f} s of {world.BREATH_S:.0f}, +{r['x']:.0f}: {r['last']}", r["end"] == "dead")       # live I drowned: only a death agrees (a stop in the water is a different outcome)
    W = land(1, flat=True, platform=20); W.apply({}); n = [W._place_cell("wood platform", int(math.floor(W.mx + d)), int(W.my)) for d in (0, 1.5)]
    row("a platform in my own tile, then beside me", "9 clicks there none laid; beside me every one", f"{n[0]}; beside: {n[1] or 'laid'}", bool(n[0]) and not n[1])
    W = land(1, flat=True, platform=40); r = run(W, ['ladder up=8 item="Wood Platform" way=west'], lambda W: W.my >= 8 and not W.air, cap=40)
    row("ladder up=8 beside me", "8 up in 10 s", f"{W.my:.0f} up in {r['t']} s", 5 <= r["t"] <= 20)
    W = land(1, flat=True, platform=40); W.solid[-8 - world.X0:6 - world.X0, 4 - world.Y0:9 - world.Y0] = True; r = run(W, ['ladder up=8 item="Wood Platform" way=west'], cap=30)
    row("ladder right under a roof lip", "0 up", f"{W.my:.0f} up: {r['last']}", W.my < 3)
    W = land(1, flat=True); put(W, 0, 0); R.add_lake(W, 30, 14, 10); f = -10
    for c in range(-4, 2): R._air(W, c, f, f + 4)
    for x in (33, 37, 41): W.add_slime(x)
    put(W, 0, f + 1); W.lamps = [(0, f + 2)]; W.t_off = scenario.DAY_S + 60; r = run(W, ["tunnel way=east tiles=10 item=pick", "place item=torch at=beside"] * 4, cap=120)
    row("a level tunnel at the depth of a pond's floor, at night", "flooded, three slimes came in: life 100 to 36 in 40 s", f"water in my tunnel: {bool(W.wet[:30 - world.X0].any())}, hits {len(W.dmg)}, life {W.life:.0f}, +{r['x']:.0f}: {r['last']}", bool(W.wet[:30 - world.X0].any()) and len(W.dmg) > 0)
    W = land(1, flat=True); R.add_pit(W, -1, 5, 2); put(W, 0, 0); [W.add_slime(x) for x in (-5, 4, 7)]; r = run(W, [go(30)], lambda W: W.mx > 20, cap=60, sheet=False)
    row("go from inside my pit, 5 deep and 2 wide, three slimes near", "3 jumps, blocked; life 100 to 60", f"{r['end']}, +{r['x']:.0f}, life {r['life']}: {r['last']}", "blocked" in r["last"])
    W = land(1, flat=True, platform=40); r = run(W, ['ladder up=8 item="Wood Platform" way=west'], lambda W: W.my >= 8 and not W.air, cap=40); s = W.add_slime(W.mx + 9); y = 0.0
    for _ in range(300): W.frozen = False; W.life = 100.0; W.apply({}); y = max(y, s.y if not s.air else 0.0)
    row("stand on my ladder's top, a slime below", "it followed me up and took 20", f"the slime stood {y:.0f} up; hits {len(W.dmg)}", y >= 3 and len(W.dmg) > 0)
    W = land(1, flat=True); R.add_faults(W, 1, 0.0); W.faults.update(kind="slide", until=5.0, log=[]); W._slid = 0.0; r = run(W, [go(37)], cap=30, sheet=False, by_done=True)
    row("go tiles=37 while the land's slide is not read", "about 60 tiles (before the bound by the legs' count, 18:43)", f"+{r['x']:.0f}: {r['end']} {r['last']}", r["x"] > 45)
    for q in P: print(" | ".join(q))


if __name__ == "__main__": main(sys.argv[1:])
