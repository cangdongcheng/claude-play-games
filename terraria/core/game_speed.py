"""core/game_speed.py   The game's speed on every film of 20 Dec, read off my own sword's swing. Offline: reads films, sends nothing.

Why (20 Dec night): with my recorder on, the game ran at 0.55-0.91 of real time; every filmed live row's seconds are stretched.
The clock: the Hurtful Wooden Sword under autoswing swings every 0.33 s at full game speed (live, recorder off, two runs .329-.331 s),
so game_speed = 0.33 / period_on_film. The period comes from speed_probe.period() (changed-pixel centroid, autocorrelation).

    game_speed.py run [NN ...] [--duty K]   --duty K: after each decoded film second, sleep K x its decode time (and below-normal
                                 priority): keeps the load near 1/(K+1) of one core while someone plays
    game_speed.py run [NN ...]   read windows of 4 s (step 2 s) where 'use' was held over the whole window; writes game_speed.json
    game_speed.py selftest       a made swing of known period through the same window code is read back within 5 %
    game_speed.py apply          guard_runs.json rows get game_speed, game_speed_n, game_speed_by (run_table.measured_speed's rule)
    game_speed.py show           per film: n kept, median speed, min-max (from game_speed.json)

Which windows count as the SWORD (the clock): the window lies inside a live loop of 20261220.events.jsonl, after a 'stance set guard'
and after the last dig/tunnel/descend task of that loop (those hold the pickaxe, another period). Windows held in other phases
are read too and kept with phase 'pick' or 'none' for information, never used as a clock.
Acceptance rule for a reading: period in 0.30-0.70 s, strength (autocorrelation peak) >= 0.40, use held >= 85 % of the window (my key starts .45 s into a run),
>= 60 pictures in the window. Each kept reading: [t_unix of the window's middle, period, speed, strength, phase].
"""
import json, os, sys, glob, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from speed_probe import period
VID = "E:/Claude Play Games/videos"; EVENTS = os.path.join(HERE, "runs", "20261220.events.jsonl"); OUT = os.path.join(HERE, "game_speed.json")
SWING = 0.33; WIN, STEP = 4.0, 1.0; P_LO, P_HI, MIN_STRENGTH, MIN_USE, MIN_PICS = 0.30, 0.70, 0.40, 0.85, 60
PICK_TASKS = ("dig", "tunnel", "descend")


def loops():
    """live loops: list of (start, end, [(t, kind, unit)])"""
    out, cur = [], None
    for line in open(EVENTS, encoding="utf-8"):
        e = json.loads(line); t = e.get("t") or 0; ev = e.get("event")
        if t < 1e9: continue                                                     # film-mode replays (t from 0): not live
        if ev == "loop started": cur = [t, None, []]; out.append(cur)
        elif cur is not None:
            if ev == "loop ended": cur[1] = t; cur = None
            elif ev in ("stance set", "task set"): cur[2].append((t, ev, e.get("unit")))
    return [(a, b if b else a + 120, ev) for a, b, ev in out]


def phase(L, a, b):
    """'guard' if [a, b] lies inside one live loop with the sword's autoswing on, 'pick' if a pickaxe task is on, else 'none'."""
    for s, e, ev in L:
        if s - 1.0 <= a and b <= e + 1.0:                                       # 1 s slack: the film starts a moment before the loop
            last_guard = max([t for t, k, u in ev if k == "stance set" and u == "guard" and t <= a + 1.0] or [None], key=lambda x: -1 if x is None else x)
            last_pick = max([t for t, k, u in ev if k == "task set" and u in PICK_TASKS and t <= b] or [-1])
            if last_guard is not None and last_guard > last_pick: return "guard"
            return "pick" if last_pick > 0 else "none"
    return "none"


def windows(begin, keys, L):
    """[(a, b, phase)] in film seconds: 4 s windows, step 1 s, 'use' held over >= 85 % of the key lines inside."""
    T = np.array([k["t"] for k in keys]); U = np.array(["use" in k["keys"] for k in keys])
    out = []
    if len(T) == 0: return out
    a = 0.0
    while a + WIN <= T[-1] + 1e-6:
        m = (T >= a) & (T < a + WIN)
        if m.sum() > 20 and U[m].mean() >= MIN_USE: out.append((a, a + WIN, phase(L, begin + a, begin + a + WIN)))
        a += STEP
    return out


DUTY = 0.0


def low_priority():
    try:
        import ctypes; k = ctypes.windll.kernel32; k.SetPriorityClass(k.GetCurrentProcess(), 0x00004000)     # BELOW_NORMAL_PRIORITY_CLASS
    except Exception as e: print("priority not lowered:", e)


def read_windows(path, wins):
    """period per window from one sequential decode of the film; only the 84 x 84 luma box round my body is kept."""
    import av
    if not wins: return []
    c = av.open(path); s = c.streams.video[0]; s.thread_count = 1
    need_a, need_b = min(w[0] for w in wins), max(w[1] for w in wins)
    T, F = [], []; tick = time.perf_counter(); film_sec = None
    for f in c.decode(s):
        t = float(f.pts * s.time_base)
        if DUTY > 0:                                                                  # throttle: per film second, sleep DUTY x its cost
            if film_sec is None: film_sec = int(t)
            elif int(t) != film_sec:
                film_sec = int(t); cost = time.perf_counter() - tick; time.sleep(DUTY * cost); tick = time.perf_counter()
        if t < need_a: continue
        if t > need_b: break
        if not any(a <= t <= b for a, b, _ in wins): continue
        w, h = f.width, f.height; y = f.planes[0]; Y = np.frombuffer(y, np.uint8).reshape(h, y.line_size)[:, :w]
        r = int(4 * w / 120.0); T.append(t); F.append(Y[h // 2 - r:h // 2 + r, w // 2 - r:w // 2 + r].astype(np.float32))
    c.close(); T = np.array(T); out = []
    for a, b, ph in wins:
        idx = np.where((T >= a) & (T <= b))[0]
        if len(idx) < MIN_PICS: out.append((a, b, ph, None, 0.0, len(idx))); continue
        p, st, _ = period(T[idx], [F[i] for i in idx]); out.append((a, b, ph, p, st, len(idx)))
    return out


def accept(p, st): return p is not None and P_LO <= p <= P_HI and st >= MIN_STRENGTH


def run(nums=None):
    L = loops(); res = json.load(open(OUT)) if (nums and os.path.exists(OUT)) else {}
    films = sorted(glob.glob(os.path.join(VID, "claude_*.mkv")))
    for path in films:
        name = os.path.basename(path)[:-4]
        if nums and name.split("_")[1] not in nums: continue
        meta = os.path.join(VID, name + ".json"); kf = os.path.join(VID, name + ".jsonl")
        if not (os.path.exists(meta) and os.path.exists(kf)): continue
        begin = json.load(open(meta))["begin"]
        if time.strftime("%Y%m%d", time.localtime(begin)) != "20261220": continue
        keys = [json.loads(l) for l in open(kf)]; wins = windows(begin, keys, L)
        rd = read_windows(path, wins)
        rows = [[round(begin + (a + b) / 2, 2), round(p, 4), round(SWING / p, 3), round(st, 2), ph] for a, b, ph, p, st, n in rd if accept(p, st)]
        rej = [[round(begin + (a + b) / 2, 2), None if p is None else round(p, 4), round(st, 2), ph] for a, b, ph, p, st, n in rd if not accept(p, st)]
        res[name] = dict(begin=begin, windows=len(wins), kept=rows, rejected=rej)
        json.dump(res, open(OUT, "w"), indent=1); summary(name, res[name]); time.sleep(0.5)
    json.dump(dict(sorted(res.items())), open(OUT, "w"), indent=1)
    return res


def summary(name, d):
    by = {}
    for r in d["kept"]: by.setdefault(r[4], []).append(r[2])
    g = by.get("guard", [])
    line = f"{name}: {d['windows']} windows held, {len(d['kept'])} kept"
    line += f"; guard n={len(g)} median {np.median(g):.2f} range {min(g):.2f}-{max(g):.2f}" if g else "; guard n=0"
    for ph in ("pick", "none"):
        if by.get(ph): line += f"; {ph} n={len(by[ph])} median {np.median(by[ph]):.2f}"
    print(line)


def show():
    res = json.load(open(OUT))
    for k, d in res.items(): summary(k, d)
    allg = [r[2] for d in res.values() for r in d["kept"] if r[4] == "guard"]
    if allg: print(f"ALL guard readings n={len(allg)} median {np.median(allg):.2f} range {min(allg):.2f}-{max(allg):.2f}; above 1.03: {sum(x > 1.03 for x in allg)}")


def apply():
    import run_table
    p = os.path.join(HERE, "guard_runs.json"); D = json.load(open(p, encoding="utf8")); from collections import Counter
    for r in D["rows"]:
        meta = os.path.join(VID, (r.get("film") or "-") + ".json")
        if not os.path.exists(meta): r.update(game_speed=None, game_speed_n=0, game_speed_by="no film"); continue
        t0 = json.load(open(meta))["begin"] + float(r.get("film_offset_s") or 0.0); sp, n, by = run_table.measured_speed(r["film"], t0, t0 + float(r["seconds"] or 0.0))
        r.update(recorder="on", game_speed=sp, game_speed_n=n, game_speed_by=by)
    json.dump(D, open(p, "w", encoding="utf8"), indent=1, ensure_ascii=False)
    print("guard_runs.json game speed by:", dict(Counter(str(r["game_speed_by"]) for r in D["rows"])))
    for r in D["rows"]: print(f"   run {r['run']:>5} {r['set']:8} {r['film']} speed {r['game_speed']} n={r['game_speed_n']} ({r['game_speed_by']})")


def selftest():
    """a made swing (same picture model as speed_probe's selftest) cut into this file's 4 s windows, at film-like 30 pictures a second"""
    rng = np.random.default_rng(7); ok = True
    for true in (.33, .40, .55):
        T = np.cumsum(rng.uniform(.7 / 30, 1.3 / 30, int(12 * 30))); F = []
        for t in T:
            g = np.full((84, 84), 60.0, np.float32) + rng.normal(0, 3, (84, 84)); ph = (t % true) / true; ang = -2.4 + 4.2 * ph
            for rr in range(8, 34): y, x = int(42 - rr * np.cos(ang)), int(42 + rr * np.sin(ang)); g[max(0, y - 1):y + 2, max(0, x - 1):x + 2] = 200.0
            F.append(g)
        a = T[0]
        while a + WIN <= T[-1]:
            idx = np.where((T >= a) & (T <= a + WIN))[0]; p, st, _ = period(T[idx], [F[i] for i in idx])
            good = accept(p, st) and abs(p - true) / true < .05; ok = ok and good
            print(("ok   " if good else "BAD  ") + f"swing {true} s, window {a - T[0]:.0f}-{a - T[0] + WIN:.0f} s: read {p} strength {st:.2f} speed {SWING / p if p else None}")
            a += STEP
    print("game_speed selftest:", "ALL OK" if ok else "FAILS"); return ok


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "selftest": sys.exit(0 if selftest() else 1)
    if a[0] == "run":
        if "--duty" in a: i = a.index("--duty"); DUTY = float(a[i + 1]); del a[i:i + 2]; low_priority()
        run(a[1:] or None)
    elif a[0] == "show": show()
    elif a[0] == "apply": apply()
