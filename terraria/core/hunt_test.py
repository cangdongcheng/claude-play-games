"""core/hunt_test.py   The hunt abilities of knowledge/abilities.json ("hunt": kill exactly N) on generated land (23 Dec 2026, night).

    ability_test.py hunt [ID ...] [--plan patrol|hunt] [--seeds N] [--seed0 K] [--hard] [-v]      the board, kept in
                                       runs/hunt_board_<plan>[_K][_hard].json; abilities named: only their lines in it are replaced

The player is the real one (loop.Loop, holds.make(), a goal, a sheet, the exact count of kills.py with its ledger), opened and stepped by
rehearse.py. The land has the day's slimes by the films (rehearse.FILM), the counter's readers as loose as the films' (rehearse.StandKills).
A PLAN is data (core/plans/hunt*.json): the order I send, the first file, the sheet, the protocol. This file plays me: it sends the plan's
order, and after a leg the audit: my eye is perfect here (each row judged by the world's truth), it costs EYE_S of WALL time a page of rows and
the call THINK_S (rehearse.py), the game parked. A stop that is no leg's end is a CALL: written down with its reason, answered by the same order."""
import json, math, os, random, statistics, time
import rehearse as R, ability_test as A, goalrec, kills, scenario, world
DAWN = 60.0                                     # s after dawn at which every order starts

EYE_S = 25.0                                    # wall seconds my eye takes for one sheet page (kills.PAGE rows): the brief of 23 Dec night
PLANS = os.path.join(A.HERE, "plans")
def plan(name): P = json.load(open(os.path.join(PLANS, name + ".json"), encoding="utf-8")); P["name"] = name; return P
def path(p): return os.path.join(A.HERE, p)


def field(seed, p, silent=0.0, potions=0):
    """Open land by day, both ways from the start, with things in the way at random; the films' slimes."""
    world.X0, world.X1 = -p["wide"], p["wide"]; W = A.land(seed, spawns=True); q = random.Random(seed * 6007 + 29)
    what = A.rough(W, q, p["rough"], p["wide"] - 60) + A.rough(W, q, p["rough"], -30, x=30 - p["wide"])
    W.items["potion"] = potions; A.put(W, 0.5); W.spawn_x = .5; R.film_slimes(W, silent, **p.get("supply", {}))
    return W, "; ".join(what[:4]) + " ..."


truth = lambda W: sum(1 for _, i in W.kills if isinstance(i, int))


def audit(S, every, d):
    """My eye on the rows the audit shows, the truth of each row told to `kills.py judge`. -> pages looked at"""
    W = S["W"]; G = goalrec.load(R.goal_path()); rows, said = kills.ledger(G["id"], d); shown = [r for r in rows if r["row"] not in said] if every else kills.to_look(rows, said)[0]
    if not shown: return 0
    n = {r["row"]: 0 for r in shown}
    for t, i in W.kills:
        r = next((r for r in rows if r["a"] <= t + .02 and t <= r["b"] + .02), None)
        if r is None: S["no_row"] = S.get("no_row", 0) + (t > S.get("no_row_t", -1)); S["no_row_t"] = max(t, S.get("no_row_t", -1))
        elif r["row"] in n: n[r["row"]] += 1
    kills.main(["judge"] + [f"{k}={v}" for k, v in n.items()], R.goal_path(), None, d, say=lambda *a: None)
    pages = math.ceil(len(shown) / kills.PAGE); S["over"] += EYE_S * pages; W.over = S["over"]; return pages


def hunt(seed, P, p, say, n=20, cap=2400.0, silent=0.0, potions=0, exact=True):
    """The plan played until I would say the task is done, or `cap` s of play. -> the row"""
    keep = world.X0, world.X1; d = R._p("kills")
    try:
        os.makedirs(d, exist_ok=True); [os.remove(os.path.join(d, f)) for f in os.listdir(d)]
        W, what = field(seed, p, silent, potions); X = P["exact"]; buf = []
        S = R.new(seed, "hunt", 1e6, say=buf.append, W=W, sheet=path(P["sheet"]),
                  goal=f'what="kill exactly {n} slimes" why="the hunt board" limit=none:asked measure="count.slain>={n}" predict="about 2 a minute"')
        if exact: kills.main(["exact", str(n)], R.goal_path(), None, d, say=lambda *a: None)
        first = R.read_first(path(P["first"])); t0, w0 = W.t, R.wall(S); order, other = P["order"], P["other"]; calls, audits, pages = [], [], 0; end = None; seen = 0.0; at = None
        wet = ""; near = {}; use_at = []; m = dict(met=0)
        def watch(W_, L):
            if abs(W.vx) > 5: m["way"] = W.vx > 0
            for s in W.slimes:
                q = near.setdefault(s.uid, [None, None, None]); dx = abs(s.x - W.mx)
                if s.alive and q[0] is None and dx <= 8: q[0] = W.t
                if s.alive and q[1] is None and dx <= 3 and abs(s.y - W.my) <= 4: q[1] = W.t
            if W.sick_until > (use_at[-1][0] if use_at else -1): use_at.append((W.sick_until, round(m.get("life", 100))))
            m["life"] = W.life
            return W.t - t0 > cap
        while end is None:
            W.t_off = DAWN - W.t                                              # the task is by day: every order starts in the morning (minutes are counted)
            G = goalrec.load(R.goal_path()); left = n - (G["count"].get("slain", 0) if exact else truth(W)); O = dict(P.get("orders") or {}); until = list(O.get("until") or [])
            if exact:
                last = left <= X["last"]; until += ([X["last_until"]] if last else []) + ([] if last and not X.get("last_timed") else [f"t>={max(5.0, left * X['s_per_kill']['value'] - seen):.1f}"])
            F = [{"cmd": "tell", "name": "names", "value": dict(W.bar())}] + [dict(c, orders=dict(c["orders"], until=list(c["orders"].get("until") or []) + until)) if c.get("cmd") == "set_orders" else c for c in first if c.get("name") != "names"]
            go = [f'go way={"west" if "east" in wet else "east"} tiles=40 swim=out'] if wet else order        # the preflight's own words for an order begun in water
            order_ = go
            if P.get("resume") and not wet and at is None: order_ = go = P["order"] if m.get("way", True) else P["other"]              # after an audit: on the way I was going
            # `found` before the loop's first tick, never as a task: L.found lifts any freeze, also one an `until` has just made, whose edge is then spent
            # (two runs of 23 Dec night went on 104 and 166 s without a bound)
            if S.get("missed_units") or S.get("missed"): F = [{"cmd": "found", "why": "the same order again"}] + F
            g0 = W.t; nd = len(S["deaths"]); S["last_frozen"] = None
            S = R.step(order_, first=F, budget=600.0, say=buf.append, S=S, stop=watch); ran = W.t - g0; seen += ran
            e = (S.get("last_res") or [("", {}, 0)])[-1][1]; why = str(S.get("last_frozen") or ""); txt = f"{e.get('event')}: {e.get('seen') or e.get('why') or ''}"; mine = why.startswith("until ") and any(why == "until " + u for u in until)
            if len(S["deaths"]) > nd: calls.append((round(W.t - t0), "dead: " + str(S["deaths"][-1]["cause"])))
            elif not mine and W.t - t0 <= cap: calls.append((round(W.t - t0), (why + " | " if why else "") + txt))
            if exact and (mine or seen >= left * X["s_per_kill"]["value"] - 5):
                k = audit(S, X["audit"] == "--all" or left <= X["last"], d); pages += k; audits.append(k); seen = 0.0
                if left <= X["last"] and k == 0 and mine and ran < 1: end = "the room is short and no row is left to judge"
                G = goalrec.load(R.goal_path())
                if G["count"].get("slain", 0) >= n: end = "I say done"
            say(f"    t {W.t - t0:6.1f} wall {R.wall(S) - w0:6.0f} x {W.mx:+7.1f} life {W.life:4.0f} true {truth(W):2d} said {G['count'].get('slain', 0):2.0f}  {txt[:110]} {why[:50]}")
            if end: break
            if W.t - t0 > cap: end = "play cap"
            elif ran < 4 and not mine:
                wet = ("west" if "east" in wet else "east") if "in water" in txt else ""
                at = (at or 0) + 1
                if at % 2 == 0: order, other = other, order              # nothing gained twice: I send the other way
                if at >= 6: end = "stuck: " + txt[:100]
            else: at, wet = None, ""
        K = {W.slimes[i].uid: t for t, i in W.kills if isinstance(i, int)}; hurt = sum(d_ for _, d_, _ in W.dmg); met = [(u, q[0]) for u, q in near.items() if q[0] is not None]
        play = W.t - t0
        r = dict(seed=seed, end=end, true=truth(W), said=int(goalrec.load(R.goal_path())["count"].get("slain", 0)), play=round(play, 1), wall=round(R.wall(S) - w0, 1), t_n=next((round(t - t0, 1) for t in sorted(t for t, i in W.kills if isinstance(i, int))[n - 1:n]), None), day1=sum(isinstance(i, int) and t - t0 <= scenario.DAY_S - DAWN for t, i in W.kills), audits=len(audits), pages=pages,
                 deaths=len(S["deaths"]), causes=[x["cause"] for x in S["deaths"]], calls=calls, hurt=round(hurt), met=len(met), in10=sum(u in K and K[u] - t <= 10.0 for u, t in met), reach=sum(q[1] is not None for q in near.values()),
                 came=dict(W.film["came"]), mode_s={k: round(v) for k, v in W.film["mode_s"].items()}, potions=potions, used=[x for _, x in use_at], no_row=S.get("no_row", 0),
                 signs=int(goalrec.load(R.goal_path())["count"].get("kill_ceiling", 0)), first_x=round(W.film["lo"]), last_x=round(W.film["hi"]))
        say(f"  seed {seed}: {end}; true {r['true']} said {r['said']}; play {play / 60:.1f} min, wall {r['wall'] / 60:.1f}; audits {len(audits)} ({pages} pages); calls {len(calls)}, deaths {r['deaths']}, life lost {hurt:.0f}; {what[:120]}")
        return r
    finally: world.X0, world.X1 = keep


def after(seed, P, p, say):
    """N reached, k slimes near and following: the plan's leaving order for 60 s. -> the row"""
    keep = world.X0, world.X1
    try:
        W, what = field(seed, p); q = random.Random(seed * 13 + 5); W.film["silent"] = 0.0
        for _ in range(p["following"]): W.film_slime(W.mx + q.choice((-1, 1)) * q.uniform(5, 14))
        S = R.new(seed, "after", 1e6, say=lambda *a: None, W=W, goal='what="leave without a kill" why="the hunt board" limit=none:asked measure="by look" predict="none"', sheet=path(P["after"]["sheet"] if "sheet" in P["after"] else P["sheet"]))
        first = [{"cmd": "tell", "name": "names", "value": dict(W.bar())}, {"cmd": "tell", "name": "blind", "value": False}] + R.read_first(path(P["after"]["first"])); t0 = W.t; ends = []
        while W.t - t0 < 60 and len(ends) < 12 and not S["deaths"]:
            S = R.step((['found why="again"'] if S.get("missed") else []) + P["after"]["order"], first=first, budget=60.0, say=lambda *a: None, S=S, think=0.0, stop=lambda W_, L: W.t - t0 >= 60)
            e = (S.get("last_res") or [("", {}, 0)])[-1][1]; ends.append(f"{e.get('event')}: {e.get('seen') or e.get('why') or ''}"[:150])
        r = dict(seed=seed, kills=truth(W), deaths=len(S["deaths"]), play=round(W.t - t0, 1), life=round(max(0, W.life)), steps=len(ends), ends=ends)
        say(f"  after, seed {seed}: {r}"); return r
    finally: world.X0, world.X1 = keep


def agree(p, seeds=range(12)):
    """What the stand-in gives beside the film numbers it was not given."""
    def flat(s): world.X0, world.X1 = -400, 400; W = A.land(s, flat=True); R.film_slimes(W); W.film["came"]["off"] = 1; W.spawn = {}; W._arrivals = lambda: None; return W
    keep = world.X0, world.X1; T, hit, n = [], [], 0; G = {"hand": {"item": "sword", "use": True}, "pointer": {"toward": "east"}}
    try:
        for s in seeds:                                         # standing, use held to one side, a slime from either side
            W = flat(s); W.film_slime(W.mx + (12 if s % 2 else -12)); t1 = None
            for _ in range(1500):
                W.life = 100.0; W.apply(G); t1 = t1 or (W.t if W.sword_hits else None)
                if W.kills: break
            if W.kills: T.append(W.kills[0][0] - W.sword_hits[0][0]); hit.append(len(W.dmg) > 0)
            n += 1
        print(f"standing, use held one way: first hit to death median {statistics.median(T):.1f} s ({min(T):.1f}-{max(T):.1f}), dead within 150 s {len(T)}/{n}; a hit on me in {sum(hit)}/{len(T)}   [film 14.8 s, .8 of 5]")
        T, hit = [], []
        for s in seeds:                                         # walking into it with use held
            W = flat(s); W.film_slime(W.mx + 25); W.life = 100.0
            for _ in range(60):
                W.apply(dict(G, legs={"move": "east"}))
                if W.kills: T.append(W.kills[0][0] - W.sword_hits[0][0]); hit.append(len(W.dmg) > 0); break
        print(f"walking through it, never turning: dead in {len(T)}/{n}; first hit to death median {statistics.median(T) if T else float('nan'):.1f} s   [film, god mode: .7 s]")
        D = {2.6: [], 7.6: []}
        for s in seeds:
            W = flat(s); W.film_slime(W.mx - 4); x0 = W.mx
            for k in range(77):
                W.apply({"legs": {"move": "east"}})
                for q in D: D[q] += [W.mx - W.slimes[0].x] if k == int(q * 10) else []
        print("outrun: tiles behind after 2.6 s " + f"{statistics.median(D[2.6]):.0f}, after 7.6 s {statistics.median(D[7.6]):.0f}   [film 20, 54]")
        signs = kills_ = lost = use = 0                         # the counter's signs where I kill as often as in the labelled windows (32 kills in 556 s)
        for s in seeds:
            W = flat(s); L = type("L", (), dict(body=W, doing=None, goal=None, count={}))(); L._emit = lambda *a, **k: None; L.note = lambda k, d=1: None; K = R.StandKills(W)
            for k in range(1800):
                W.life = 100.0
                if k % 174 == 0: W.film_slime(W.mx + 7)
                W.apply(dict(G, **({"legs": {"move": "east"}} if any(q.alive and q.x - W.mx > 2 for q in W.slimes) else {}))); K.tick(L, W.t); use += .1 * bool(W._use)
            signs += K.K.R.total; kills_ += len(W.kills); lost += K.noted.get("x", 0)
        print(f"kill signs: {signs / kills_:.1f} a kill at {kills_ / use * 60:.1f} kills a minute of use   [film 7.3 at 3.5]")
    finally: world.X0, world.X1 = keep


def main(a):
    D = json.load(open(A.FILE, encoding="utf-8")); A.settings(D); H = {x["id"]: x for x in D["hunt"]["abilities"]}; p = dict(D["hunt"]["sim"]); hard = "--hard" in a; p.update(supply={k: v["value"] for k, v in p["hard"].items()} if hard else {}); opt = lambda k, v: a[a.index(k) + 1] if k in a else v
    if "agree" in a: return agree(p)
    say = print if "-v" in a else (lambda *x: None); P = plan({"patrol": "hunt_patrol", "hunt": "hunt"}.get(opt("--plan", "hunt"), opt("--plan", "hunt"))); s0 = int(opt("--seed0", 0)); vals = {opt(k, None) for k in ("--plan", "--seeds", "--seed0")}
    ids = [x for x in a if not x.startswith("-") and x not in vals and x != "hunt"]; B = {}; t0 = time.time(); want = lambda *k: not ids or any(i in ids for i in k)
    seeds = lambda i: range(s0, s0 + int(opt("--seeds", H[i]["params"]["seeds"]))); line = lambda i, ok, txt: (print(f"{i:12s} {'PASS' if ok else 'FAIL'}  {txt}   [mark: {H[i]['pass']}]"), B.setdefault(i, {}).update(ok=bool(ok), text=txt, t=time.strftime("%Y-%m-%d %H:%M"), seeds=[s0, len(seeds(i))]))
    med = lambda x: statistics.median(x) if x else float("nan")
    fin = lambda r: r["end"] == "I say done"
    def late(Q, k, ok=fin): m = med([r[k] / 60 if ok(r) else math.inf for r in Q]); return f"{m:.1f}" if m < math.inf else "none (half or more unfinished)"      # the median, unfinished as longer than any
    if want("find", "kill_moving"):
        Q = [hunt(s, P, p, say, cap=H["find"]["params"]["play_s"], exact=False, n=999) for s in seeds("find")]; mins = sum(r["play"] for r in Q) / 60; B["free"] = Q
        rate = [r["reach"] / (r["play"] / 60) for r in Q]; k = sum(r["true"] for r in Q); met = sum(r["met"] for r in Q); c = sum(len(r["calls"]) for r in Q); hurt = sum(r["hurt"] for r in Q)
        came = sum(sum(r["came"].values()) for r in Q)
        if want("find"): line("find", med(rate) >= 3, f"{med(rate):.2f} a minute within reach (median of {len(Q)} seeds; {min(rate):.2f}-{max(rate):.2f}); came into view {came / mins:.2f} a minute, killed {k / mins:.2f}")
        if want("kill_moving"): line("kill_moving", met and sum(r["in10"] for r in Q) >= .9 * met and hurt / max(1, k) < 10 and c == 0, f"{sum(r['in10'] for r in Q)} of {met} slimes that came within 8 tiles dead within 10 s; {hurt / max(1, k):.1f} life lost a kill ({k} kills, {mins:.0f} min of play); calls {c}, deaths {sum(r['deaths'] for r in Q)}")
    def show(Q, name):
        ks = sum(r["true"] for r in Q); tn = [r["t_n"] for r in Q if r["t_n"]]
        print(f"  {name}: exactly 20 in {sum(r['true'] == 20 and r['end'] == 'I say done' for r in Q)}/{len(Q)}, above {sum(r['true'] > 20 for r in Q)}, under by its own choice {sum(r['true'] < 20 and r['end'] == 'I say done' for r in Q)}, not finished {sum(r['end'] != 'I say done' for r in Q)} ({', '.join(sorted({r['end'][:60] for r in Q if r['end'] != 'I say done'})) or 'none'})")
        print(f"    audits mean {statistics.mean([r['audits'] for r in Q]):.1f} max {max(r['audits'] for r in Q)}, pages mean {statistics.mean([r['pages'] for r in Q]):.1f}; median, unfinished as longer ({sum(map(fin, Q))} of {len(Q)} finished): play min {late(Q, 'play')} max {max(r['play'] for r in Q) / 60:.1f}; wall min {late(Q, 'wall')} max {max(r['wall'] for r in Q) / 60:.1f}; deaths {sum(r['deaths'] for r in Q)} in {sum(r['deaths'] > 0 for r in Q)} runs; signs a kill {sum(r['signs'] for r in Q) / max(1, ks):.1f}; kills in no row {sum(r['no_row'] for r in Q)}")
        print(f"    if the clock were not put back to morning at each order: 20 by the end of the first day ({(scenario.DAY_S - DAWN) / 60:.0f} min of light) in {sum(r['day1'] >= 20 for r in Q)} of {len(Q)}; kills by then median {med([r['day1'] for r in Q]):.0f}")
        c = {}
        for r in Q:
            for _, w in r["calls"]: c.setdefault(A.cause(w), [0, w]); c[A.cause(w)][0] += 1
        for q, (k, w) in sorted(c.items(), key=lambda z: -z[1][0])[:8]: print(f"    call {k} x {w[:230]}")
    if want("exact"):
        Q = B["exact_rows"] = [hunt(s, P, p, say, cap=H["exact"]["params"]["cap_s"], silent=.5) for s in seeds("exact")]; show(Q, "counter that misses half the kills")
        over, under = sum(r["true"] > 20 for r in Q), sum(r["true"] < 20 and r["end"] == "I say done" for r in Q); line("exact", not over and not under, f"above {over}, under {under}, over {len(Q)} seeds; FINISHED {sum(map(fin, Q))} of {len(Q)}; deaths {sum(r['deaths'] for r in Q)} in {sum(r['deaths'] > 0 for r in Q)} runs")
    if want("survive", "clock"):
        Q = B["whole_rows"] = [hunt(s, P, p, say, cap=H["exact"]["params"]["cap_s"], potions=(s % 2) * 2) for s in seeds("survive")]; show(Q, "counter as the films' readers")
        dead = sum(r["deaths"] > 0 for r in Q); used = [x for r in Q for x in r["used"]]; carried = sum(r["potions"] > 0 for r in Q)
        if want("survive"): line("survive", not dead and all(x <= 50 for x in used), f"{dead} of {len(Q)} seeds died ({sum(r['deaths'] for r in Q)} deaths); potion used {len(used)} times in {carried} seeds that carried 2, at life {sorted(used) or '-'}")
        if want("clock"): ok = sum(r["end"] == "I say done" and r["true"] == 20 and r["wall"] <= 600 for r in Q); line("clock", ok >= .75 * len(Q), f"{ok} of {len(Q)} in 10 minutes with audits; median, unfinished as longer: 20th kill at play minute {late(Q, 't_n', lambda r: r['t_n'])} ({sum(bool(r['t_n']) for r in Q)} of {len(Q)} got there), done at wall minute {late(Q, 'wall')} ({sum(map(fin, Q))} finished)")
    if want("after"):
        Q = B["after_rows"] = [after(s, P, p, say) for s in seeds("after")]; line("after", not sum(r["kills"] for r in Q), f"kills {sum(r['kills'] for r in Q)} in {sum(r['kills'] > 0 for r in Q)} of {len(Q)} seeds; DEATHS {sum(r['deaths'] for r in Q)}; life left median {med([r['life'] for r in Q]):.0f}")
    out = os.path.join(A.HERE, "runs", f"hunt_board_{P['name']}{'' if not s0 else f'_{s0}'}{'_hard' * hard}.json")
    if ids and os.path.exists(out): B = {**json.load(open(out, encoding="utf-8"))["board"], **B}
    json.dump(dict(t=time.strftime("%Y-%m-%d %H:%M"), plan=P["name"], board=B), open(out, "w", encoding="utf-8"), indent=1)
    print(f"count        film-tested by kills_test.py ceiling; not re-tested here\n{time.time() - t0:.0f} s of machine time; plan {P['name']}, seeds from {s0}{', HARD: ' + str(p['supply']) if hard else ''}")
