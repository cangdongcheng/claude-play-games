"""core/sim_gap_L2.py   The gap test of level L2 (one enemy kind, slime, against my sword, by day; docs/sim_levels_2026-12-20.md).

For every row of guard_runs.json not excluded and with a readable start: the scene is built in foes.FoeWorld (terrain from
`terrain_under_me` by one general keyword rule; enemies at their read side and distance), and the SAME stances and tasks are replayed
on the real loop.Loop with the real holds units at the times the live events (runs/20261220.events.jsonl) set them, for the row's
seconds, 50 seeds. Standing orders as live: the stances/tasks an order set at a live hit (or idle) form that order; none = carry on.
Compared with the film: hits on me (observed vs the simulated 10-90 % band), life lost, slimes killed.
Classes kept apart, out of the pass mark: excluded by the table, night, unreadable start, no enemy at the start with 0 hits
(trivial), no enemy at the start but hits (a slime ARRIVED: L3), enemy kind not a readable slime.
Tuning: only placeholders (unmeasured general numbers), only on `set` = tune rows; the verdict on held-out rows only.
Pass mark: observed hits inside the simulated 10-90 % band, band at most 3 hits wide, in 8 of 10 held-out rows; under 10 usable
held-out rows = "n too small to pass". Any placeholder left = "NOT USABLE" whatever the scores.

    python -X utf8 sim_gap_L2.py          (reads foes_calib.json at run time; writes runs/sim_gap_L2.txt)
"""
import io, itertools, json, math, os, re, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
import numpy as np
import foes, holds, world
from loop import Loop
from spine import Board

SEEDS = 50
TUNE_SEEDS = 50
GRID = {"sword_reach_side": [1.0, 1.75, 2.5, 3.25], "sword_reach_up": [1.5, 3.1], "slime_throw_tiles": [1.0, 3.0, 5.0]}   # placeholders tuned on tune rows (if still placeholders)
TASKS = {"go", "dig", "descend", "tunnel", "select", "heal"}


# ---------------------------------------------------------------- the rows
def classify(r):
    ex = (r.get("exclude_from_L2") or "").strip()
    if ex: return f"excluded by the table ({ex})"
    light = r.get("light", "")
    if (light.startswith("dark") or light.startswith("dim")) and "underground" not in light: return "night (zombies/Demon Eyes: not L2)"
    en = r.get("enemies_at_start")
    if en == "unreadable" or r.get("terrain_under_me") == "unreadable" or "unreadable" in (r.get("start_note") or ""): return "unreadable start"
    foes_ = [e for e in en if "critter" not in e.get("kind", "")]
    if not foes_: return "no enemy at the start, 0 hits (trivial)" if not r["hits_film"] else "no enemy at the start but hits: a slime ARRIVED (L3)"
    if any("slime" not in e["kind"] or "unreadable" in e["kind"] or "like" in e["kind"] for e in foes_): return "enemy kind not a readable slime"
    return "usable"


def enemies(r):
    out = []
    for e in r["enemies_at_start"]:
        if "critter" in e.get("kind", ""): continue
        d = float(e["distance_tiles"]); s = {"right": 1, "left": -1}.get(e["side"], 0)
        out.append(dict(x=s * d, air=e.get("where") == "air", kind=e.get("kind")))
    return out


def terrain(r):
    """One general keyword rule (no per-row cases). Columns: my feet on -1 and 0. A feature whose side is not named goes on the side
    away from the nearest enemy (the enemy stands on ground there)."""
    t = r["terrain_under_me"]; prof = [0] * 25; H = lambda c, h: prof.__setitem__(c + 12, h)
    en = enemies(r); near = min(en, key=lambda e: abs(e["x"]))["x"] if en else 1
    away = -1 if near > 0 else 1
    if "slope" in t:
        sg = 1 if "up to the right" in t else (-1 if "down to the right" in t else 0)
        for c in range(-12, 13): H(c, sg * (c // 2) if c >= 1 else sg * -((-c + 1) // 2) if c <= -2 else 0)
    if "step up to the right" in t:
        for c in range(2, 13): H(c, 1)
    if "dip" in t:
        for c in list(range(-12, -2)) + list(range(2, 13)): H(c, 1)
    if "pit" in t:
        side = -1 if "left" in t else (1 if "right" in t else away)
        H(1 if side > 0 else -2, -1)
    if "shaft" in t:
        cols = (1, 2) if away > 0 else (-3, -2)
        for c in cols: H(c, "S")
    return dict(profile=prof)


def script(r, E, by):
    """From the live events of this loop: [(t, op, unit, params)], the hit and idle orders, task params."""
    i = by[r["run"]]; t0 = E[i]["t"]; ev = []
    for e in E[i + 1:]:
        ev.append(e)
        if e["event"] == "loop ended": break
    params = {}
    for e in ev:
        if e.get("target") and e.get("unit") in TASKS: params.setdefault(e["unit"], []).append((e["t"], e["target"]))
    def par(u, t):
        p = [x for (tt, x) in params.get(u, []) if tt >= t - 1e-6]; return dict(p[0] if p else (params.get(u) or [(0, {})])[-1][1])
    trig = {"hit": [e["t"] for e in ev if e["event"] == "hit"], "idle": [e["t"] for e in ev if e["event"] == "order applied" and e.get("why") == "idle"]}
    hit_t = [e["t"] for e in ev if e["event"] in ("hit",)]
    orders, sched = {k: {"stances": []} for k in trig}, []
    def by_order(e): return any(abs(e["t"] - h) < .05 for h in hit_t)
    first_hit = {}
    for e in ev:
        if e["event"] in ("stance set", "task set") and by_order(e):
            h = min(hit_t, key=lambda h: abs(e["t"] - h)); o = first_hit.setdefault(h, {"stances": []})
            if e["event"] == "stance set": o["stances"].append([e["unit"], {}])
            else: o["task"] = [e["unit"], par(e["unit"], e["t"])]
            continue
        rel = e["t"] - t0
        if e["event"] == "stance set": sched.append((rel, "set_stance", e["unit"], {}))
        elif e["event"] == "stance dropped": sched.append((rel, "drop_stance", e["unit"], {}))
        elif e["event"] == "task set": sched.append((rel, "set_task", e["unit"], par(e["unit"], e["t"])))
        elif e["event"] == "refused" and e.get("unit") in TASKS: sched.append((rel, "set_task", e["unit"], par(e["unit"], e["t"])))
    if first_hit: orders["hit"] = first_hit[min(first_hit)]
    return sched, orders


def kills_obs(r):
    m = re.match(r"\s*(\d+)", str(r.get("kills", ""))); return int(m.group(1)) if m else None


# ---------------------------------------------------------------- one replay
def replay(job):
    r, sched, orders, seed, over = job
    foes.OVERRIDE.clear(); foes.OVERRIDE.update(over)
    W = foes.FoeWorld(terrain(r), foes=enemies(r), seed=seed, life=float(r["life_start"]), item="sword", first=True)
    st, ts = holds.make()
    L = Loop(W, st, ts, mode="practice", board=Board(None), clock=lambda: W.t, orders=orders)
    k = 0; S = sorted(sched, key=lambda s: s[0])
    while W.t < r["seconds"] - 1e-9 and W.life > 0 and not L.frozen:
        while k < len(S) and S[k][0] <= W.t + 1e-9:
            _, op, u, p = S[k]; k += 1
            getattr(L, op)(u) if op == "drop_stance" else getattr(L, op)(u, **dict(p))
        t = W.t; L.tick()
        if W.t == t and not L.frozen: W.apply(W.last_cmd or {})
        if W.t == t: break
    return dict(ph_used=sorted(W.ph_used), hits=len(W.hits), lost=float(r["life_start"]) - max(0.0, W.life), kills=len(W.kills), frozen=L.frozen, t=round(W.t, 1))


def band(xs):
    s = sorted(xs); n = len(s); return s[int(.1 * n)], s[min(n - 1, int(math.ceil(.9 * n)) - 1)]


def run_rows(pool, rows, scripts, seeds, over):
    jobs = [(r, *scripts[r["run"]], s, over) for r in rows for s in range(seeds)]
    out = pool.map(replay, jobs, chunksize=4); res = {}
    for j, o in zip(jobs, out): res.setdefault(j[0]["run"], []).append(o)
    return res


def judge(r, sims):
    h = [s["hits"] for s in sims]; lo, hi = band(h)
    ok = lo <= r["hits_film"] <= hi and hi - lo <= 3
    return dict(lo=lo, hi=hi, med=float(np.median(h)), ok=ok, lost=float(np.median([s["lost"] for s in sims])),
                kills=float(np.median([s["kills"] for s in sims])), miss=abs(r["hits_film"] - float(np.median(h))))


def main():
    D = json.load(open(os.path.join(HERE, "guard_runs.json"), encoding="utf8")); rows = D["rows"]
    E = [json.loads(l) for l in open(os.path.join(HERE, "runs", "20261220.events.jsonl"), encoding="utf8")]
    by = {e["n"]: i for i, e in enumerate(E) if e["event"] == "loop started"}
    buf = io.StringIO(); P = lambda *a: (print(*a), print(*a, file=buf))
    N = foes.Numbers()
    cls = {r["run"]: classify(r) for r in rows}
    use = [r for r in rows if cls[r["run"]] == "usable"]
    scripts = {r["run"]: script(r, E, by) for r in use}
    P("sim_gap_L2: level L2 (slime vs my sword, by day), foes.FoeWorld + the real loop and holds; 50 seeds a row")
    P("sources of the numbers (read at run time from foes_calib.json / world_calib.json):")
    for k, v in N.src.items(): P(f"   {k:18} {v}")
    P("")
    from collections import Counter
    for s in ("tune", "held-out"):
        c = Counter(cls[r["run"]] for r in rows if r["set"] == s)
        P(f"{s:8}: {len(rows and [r for r in rows if r['set'] == s])} rows; usable {c.get('usable', 0)}; left out: " +
          "; ".join(f"{k}: {v} ({', '.join(str(r['run']) for r in rows if r['set'] == s and cls[r['run']] == k)})" for k, v in sorted(c.items()) if k != "usable"))
    P("not read: whether a slime ARRIVED during a usable row (guard_runs.json has no column for it); such a row is in the test as if L2")
    P("")
    with Pool(2) as pool:
        tune = [r for r in use if r["set"] == "tune"]; held = [r for r in use if r["set"] == "held-out"]
        free = [k for k in GRID if k in N.placeholders]; over = {}
        if free and tune:
            P(f"tuning on {len(tune)} tune rows ({TUNE_SEEDS} seeds), placeholders only: {free}")
            best = None; scores = []; combos = []
            for combo in itertools.product(*[GRID[k] for k in free]):
                o = dict(zip(free, combo)); res = run_rows(pool, tune, scripts, TUNE_SEEDS, o)
                J = [judge(r, res[r["run"]]) for r in tune]
                # ties: the combination nearest the untuned placeholder values wins (a placeholder moves only when the tune rows prefer it)
                near = -sum(abs(v - foes.PLACEHOLDERS[k]["value"]) / foes.PLACEHOLDERS[k]["value"] for k, v in o.items())
                sc = (sum(j["ok"] for j in J), -round(sum(j["miss"] for j in J), 6), near)
                P(f"   {o}: in band {sc[0]} of {len(tune)}, total |obs - median| {-sc[1]:.1f}")
                scores.append(sc); combos.append(o)
                if best is None or sc > best[0]: best = (sc, o)
            top = [o_ for sc_, o_ in zip(scores, combos) if sc_[0] == best[0][0]]
            for k_ in free: P(f"   {k_}: values in the combinations with the best in-band count ({best[0][0]} of {len(tune)} tune rows): {sorted({o_[k_] for o_ in top})} of grid {GRID[k_]}")
            over = best[1]; ties = sum(1 for x in scores if x[:2] == best[0][:2])
            P(f"   chosen: {over} (n = {len(tune)} tune rows; {ties} of {len(scores)} combinations tie on the tune score, the tie goes to "
              "the one nearest the untuned placeholders; still placeholders, unmeasured)")
            foes.OVERRIDE.update(over); N = foes.Numbers()
        P("")
        res = run_rows(pool, use, scripts, SEEDS, over)
    P(f"{'run':>5} {'set':8} {'film':9} {'units':22} {'terrain':38} {'enemies (x tiles, air)':26} | hits obs  sim 10-90% (med) | life lost obs/sim | kills obs/sim | ok")
    J = {}
    for r in use:
        j = J[r["run"]] = judge(r, res[r["run"]]); sched = scripts[r["run"]][0]
        units = ",".join(sorted({u for _, op, u, _ in sched if op != "drop_stance"}))
        en = " ".join(f"{e['x']:+.1f}{'a' if e['air'] else ''}" for e in enemies(r))
        lo_obs = float(r["life_start"]) - float(r["life_end"]); ko = kills_obs(r)
        P(f"{r['run']:>5} {r['set']:8} {r['film']:9} {units:22} {r['terrain_under_me'][:38]:38} {en:26} | {r['hits_film']:>4}  {j['lo']:>3}-{j['hi']:<3} ({j['med']:.1f})"
          f"     | {lo_obs:5.1f} / {j['lost']:5.1f}   | {('-' if ko is None else ko):>3} / {j['kills']:.0f}     | {'IN BAND' if j['ok'] else ('BAND TOO WIDE' if j['hi'] - j['lo'] > 3 and j['lo'] <= r['hits_film'] <= j['hi'] else 'OUT')}")
    P("   (life lost observed includes regeneration, which is not simulated; kills '-' = not checked or unproven on film)")
    P("")
    for s in ("tune", "held-out"):
        R = [r for r in use if r["set"] == s]; k = sum(J[r["run"]]["ok"] for r in R)
        P(f"{s:8}: observed hits inside the band (at most 3 wide) {k} of {len(R)}")
    R = [r for r in use if r["set"] == "held-out"]; k = sum(J[r["run"]]["ok"] for r in R)
    ph = list(N.placeholders) + sorted({x for r in use for s_ in res[r["run"]] for x in s_["ph_used"]} - set(N.placeholders))
    if len(R) < 10: score = f"n too small to pass: {k} of {len(R)}"
    else: score = "passes the mark" if k >= .8 * len(R) else f"DOES NOT PASS ({k} of {len(R)}): not to be believed"
    verdict = (f"NOT USABLE: {len(ph)} numbers unmeasured ({', '.join(ph)}); " if ph else "") + f"held-out: {score}"
    if ph or len(R) < 10 or k < .8 * len(R): verdict += ". L2 is NOT to be believed for any question."
    P(""); P("VERDICT L2: " + verdict); P("")
    worst = sorted(use, key=lambda r: -J[r["run"]]["miss"])[:3]
    P("largest mismatches (|observed hits - simulated median|): " + "; ".join(f"{r['run']} ({r['set']}) obs {r['hits_film']} vs sim {J[r['run']]['med']:.1f}" for r in worst))
    un = [r for r in use if r["hits_film"] > J[r["run"]]["hi"] and J[r["run"]]["kills"] >= 1]
    if un: P(f"UNEXPLAINED: in {len(un)} rows ({', '.join(str(r['run']) for r in un)}) the film shows more hits than the band while the simulated "
             "sword kills the slime (median kills >= 1). Ruled out as causes: the guard's side (the same holds.Guard code points the same "
             "way, east by default, and these slimes stood east), contact numbers (immunity and knockback cannot add hits). Not ruled out: "
             "the sword's real reach/arc over a swing (placeholders), a slime arriving unseen during the run (not read), the hand not "
             "holding the sword live.")
    P("rerun after foes_calib.json improves: python -X utf8 sim_gap_L2.py   (in terraria/core)")
    P(""); P("numbers, source and n:")
    for k_, v in N.src.items(): P(f"   {k_:18} {v}")
    open(os.path.join(HERE, "runs", "sim_gap_L2.txt"), "w", encoding="utf8").write(buf.getvalue())


if __name__ == "__main__": main()
