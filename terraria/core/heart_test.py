"""core/heart_test.py   The heart task's abilities (knowledge/abilities.json, "heart") on real terrain (24 Dec 2026).

    ability_test.py heart [ID ...] [--seeds N] [--seed0 K] [--plan NAME] [-v]      the board -> runs/heart_board.json; abilities named: only
                                       their lines in it are replaced. Other seeds or another plan: runs/heart_board_<plan>_<K>.json

The pass marks are READ from abilities.json's own words (MARK): a mark reworded so that a number is not found stops the test. The player is
the real loop with the real units, on windows of real terrain (realland.py), ordered by a PLAN of data (plans/heart.json, its sheet) through
rehearse_pilot.run: every step is a call to me and costs rehearse's think_s. One case = one seed: a window, a start, a finish line. The cases
know the map; the player never does. A run that comes to its window's rim ends there and is counted by that name.
Nothing here says where a heart is in a world: windows are nameless, places are never printed."""
import collections, contextlib, glob, io, json, math, os, random, re, statistics, time
import numpy as np
import ability_test as A, realland as Q, rehearse as R, world
import rehearse_pilot as pilot

MARK = dict(
    get_under=r"from (?P<n>\d+) real surface starts with a mouth within \d+ tiles: standing (?P<deep>\d+) tiles deep within (?P<min>\d+) minutes of clock in at least (?P<k>\d+) of",
    cover=r"in real cave windows, (?P<n>\d+) starts: a median of (?P<gain>\d+) tiles gained per call of (?P<asked>\d+) asked .*at most (?P<none>\d+) % of calls with no gain; at least (?P<new>\d+) % of a run's steps end in a (?P<box>\d+) x \d+ place",
    down=r"(?P<n>\d+) real drops of (?P<lo>\d+)-(?P<hi>\d+) tiles: on the floor with under (?P<hurt>\d+) life lost in at least (?P<k>\d+);",
    through=r"(?P<n>\d+) real walls up to (?P<thick>\d+) tiles thick between two pockets: in the next pocket within (?P<calls>\d+) calls in at least (?P<k>\d+);",
    reach=r"(?P<n>\d+) real hearts first seen (?P<lo>\d+)-(?P<hi>\d+) tiles away: within reach in at most (?P<calls>\d+) calls in at least (?P<k>\d+);",
    take=r"once within reach: taken and confirmed in at most (?P<calls>\d+) calls in at least (?P<pc>\d+) %",
    whole=r"a heart taken within (?P<min>\d+) minutes of clock .*in at least (?P<k>\d+) of (?P<n>\d+) starts")
SEEDS = dict(take=40)                       # the mark names no number of cases
CALLS = dict(cover=10, down=3)              # calls a run is given where the mark names none
ROOM = 60                                   # places for my body a pocket needs to be a start (a smaller one is a hole)
FIRST_SEEN = [12, 47, 4, 27, 17, 14, 16, 33, 61, 28, 15, 17, 7, 32, 37, 12, 8]      # tiles, the films' 17 first sights (reader of 24 Dec, +-3): those inside the mark's range are drawn


def marks(): return {i: {k: int(v) for k, v in _need(re.search(p, Q.marks()[i]), i).groupdict().items()} for i, p in MARK.items()}
def _need(m, i):
    if not m: raise SystemExit(f"heart_test: the pass mark of '{i}' in abilities.json no longer reads as MARK expects: {Q.marks()[i]!r}")
    return m


# ---------------------------------------------------------------- the cases: what the map offers at random
class Places:
    """Where my body can be in a window: arrays [left foot's column, feet's row], from the grid's corner."""
    def __init__(self, W):
        self.f = Q.fits(W.solid); hold = W.solid.copy(); X0, Y0 = world.X0, world.Y0
        for c, r in W.plat: hold[c - X0, r - Y0] = True
        two = lambda m: m | np.vstack([m[1:], np.zeros((1, m.shape[1]), bool)]); on = two(hold); st = np.zeros_like(self.f); st[:, 1:] = on[:, :-1]
        liq = two(W.wet | W.lava); body = liq.copy(); body[:, :-1] |= liq[:, 1:]; body[:, :-2] |= liq[:, 2:]; self.lava = two(W.lava)
        self.wet = body; self.stand = self.f & st; self.lb = Q.label(self.f); size = np.bincount(self.lb.ravel()); size[0] = 0; self.big = size[self.lb] >= ROOM
        self.good = self.stand & ~body & self.big; m = Q.MARGIN + 60; rim = np.zeros_like(self.good); rim[m:-m, m:-m] = True; self.good &= rim; self.inner = rim
        fall = np.full(self.f.shape, -1); run = np.full(self.f.shape[0], -1)
        for j in range(self.f.shape[1]):                                       # the row my feet land on when I fall from here
            run = np.where(~self.f[:, j], -1, np.where(self.stand[:, j], j, run)); fall[:, j] = run
        self.fall = fall
def pick(rng, m): L = np.argwhere(m); return tuple(int(v) for v in L[rng.randrange(len(L))]) if len(L) else None
def put(W, c, j): Q.stand(W, c + world.X0, j + world.Y0)
def lit(W): W.lamps.append((W.mx, W.my + 1.5))                           # I came here with light: a torch stands where a case underground starts
def cell(W): return int(math.floor(W.mx - 1 + 1e-6)) - world.X0, int(math.floor(W.my + 1e-6)) - world.Y0
def standing(W): return not W.air and not W.in_water()
def shift(m, d): o = np.zeros_like(m); (o.__setitem__((slice(None, -d)), m[d:]) if d > 0 else o.__setitem__((slice(-d, None)), m[:d])); return o      # o[c] = m[c + d]


def draw(kind, seed, make):
    """A window by the seed and a case in it; a window that has none passes the seed on to the next. -> (W, the case)"""
    for k in range(200):
        rng = random.Random(seed * 7 + 1000003 * k); W = Q.land(kind, rng.randrange(10 ** 6), seed); case = make(W, Places(W), rng) if make else {}
        if case is not None: return W, case
    raise SystemExit("no window has such a case")


def case_pocket(W, P, rng):
    at = pick(rng, P.good)
    if not at: return None
    put(W, *at); lit(W); return dict(way=rng.choice(("east", "west")))


def case_drop(lo, hi):
    def make(W, P, rng):
        w = rng.choice(("east", "west")); s = 1 if w == "east" else -1; J = np.arange(P.f.shape[1])[None, :]
        land_ = shift(P.fall, 2 * s); deep = J - land_; ok = P.good & shift(P.f, s) & shift(P.f, 2 * s) & (land_ >= 0) & (deep >= lo) & (deep <= hi)
        ds = np.unique(deep[ok])
        if not len(ds): return None
        d = int(ds[rng.randrange(len(ds))]); at = pick(rng, ok & (deep == d)); put(W, *at); lit(W); c, j = at      # every depth equally likely: most real drops are short
        pool = next((r for r in range(j, j - d - 1, -1) if P.wet[c + 2 * s, r]), None)                   # and is the water's top lit from where I stand?
        return dict(way=w, deep=d, row=j - d, wet=pool is not None, unseen=pool is not None and not W.seen_tile(c + 2 * s + world.X0, pool + world.Y0))
    return make


def case_wall(thick):
    def make(W, P, rng):
        w = rng.choice(("east", "west")); s = 1 if w == "east" else -1; L = []
        ok = P.good & ~shift(P.f, s); at = np.argwhere(ok); rng.shuffle(at_ := at.tolist())
        for c, j in at_[:400]:
            k = next((k for k in range(2, thick + 3) if 0 <= c + s * k < P.f.shape[0] and P.f[c + s * k, j]), None)      # k - 2 + 1: tiles of rock between my near edge and the next room for me
            if k and P.big[c + s * k, j] and P.lb[c + s * k, j] != P.lb[c, j]: put(W, c, j); lit(W); return dict(way=w, thick=k - 1, room=int(P.lb[c + s * k, j]), lb=P.lb)
        return None
    return make


def case_heart(lo, hi, near=False):
    """A heart that shows (a light stands by it: what lit it on the films is not known) and me on my feet at one of the films' first distances."""
    def make(W, P, rng):
        hs = [h for h in W.crystals]; rng.shuffle(hs); D = [d for d in FIRST_SEEN if lo <= d <= hi]
        cx, cy = np.arange(P.f.shape[0])[:, None] + 1 + world.X0, np.arange(P.f.shape[1])[None, :] + 1.5 + world.Y0
        for h in hs:
            dx, dy = h["c"] + 1 - cx, cy - (h["r"] + 1); d = np.hypot(dx, dy)
            if near: ok = (P.stand & ~P.lava & P.inner) & (abs(dx) <= R.N["pick_side"]) & (abs(dy) <= R.N["pick_down"])
            else: want = rng.choice(D); ok = P.good & (abs(d - want) <= 2) & (d >= lo) & (d <= hi) & (abs(dx) <= R.VIEW_C) & (abs(dy) <= R.VIEW_R)
            at = pick(rng, ok)
            if at: break
        else: return None
        put(W, *at); lit(W); W.lamps.append((h["c"] + 1.0, h["r"] + 1.0)); W.crystals = [h]; W.sync_things()
        return dict(heart=h, wet=h["near_water"], far=round(float(d[at])), dy=float(dy[0, at[1]] if dy.shape[0] == 1 else dy[at]))
    return make


def within(W, h): return round(abs(h["c"] + 1 - W.mx), 1) <= R.N["pick_side"] and round(abs(W.my + 1.5 - h["r"] - 1), 1) <= R.N["pick_down"]      # as the look gives it


# ---------------------------------------------------------------- one run
def play(P, seed, W, stop, calls=400, minutes=None, **over):
    """The plan on W until `stop` names an end, the clock, the calls or (one_life) a death. -> rehearse_pilot's row, + rim"""
    P = dict(P, **over)
    if minutes: P["limit_s"] = 60 * minutes
    W.start = "day"
    with contextlib.redirect_stdout(io.StringIO()): r = pilot.run(P, seed, "day", W=W, stop=lambda W, L: ("the clock" if minutes and W.t + W.over >= 60 * minutes else None) or stop(W) or (f"the window's rim ({W.edge})" if W.edge else None), calls=calls)
    r["rim"] = bool(W.edge); r["water"] = "drown" in " ".join(map(str, r["causes"])); r["txt"] = next((x["txt"] for x in reversed(r["rows"]) if x.get("txt")), ""); return r
def order(P, name, way): return dict(cycle=[dict(tasks=P["orders"][name])], ways={"go": way}, phase0="go")
def why(r, good): return "" if good else (r["ended"] if not str(r["ended"]).endswith("calls") else "calls used up; last: " + r["txt"])


def get_under(seed, P, m):
    W, _ = draw("surface", seed, None); dug0 = len(W.broken)
    deep = lambda W: "deep" if W.depth() >= m["deep"] and standing(W) else None
    r = play(P, seed, W, deep, minutes=m["min"], one_life=True, ways={"east": "east", "west": "west"}, phase0=random.Random(seed).choice(("east", "west")))
    return dict(r, ok=r["ended"] == "deep", dug=len(W.broken) - dug0, open=len(W.broken) - dug0 < m["deep"], deepest=round(max(float(W.line[int(math.floor(x)) - world.X0]) - y for _, x, y in W.path)))


def cover(seed, P, m):
    W, case = draw("under", seed, case_pocket); W.crystals = []; W.sync_things(); start = (W.mx, W.my)      # no hearts: the plan's own cave lines, nothing to take
    r = play(P, seed, W, lambda W: None, calls=CALLS["cover"], one_life=True, phase0=case["way"]); G = []; new = []; walk = []; at = start; seen = {(start[0] // m["box"], start[1] // m["box"])}
    steps = [x for x in r["rows"] if x.get("tasks")]
    for x in steps:
        t = next((q for q in x["tasks"] if not q.startswith("found")), ""); dx = x["at"][0] - at[0]; b = (x["at"][0] // m["box"], x["at"][1] // m["box"]); at = x["at"]
        if t.startswith("explore") and not x["dead"]: G.append(dx if "way=east" in t else -dx); walk.append((_need_gain(x["own"]), re.sub(r"^.*?(ended:|stopped by:)", "", x["own"]).split(";")[0].strip()))
        if not x["dead"]: new.append(b not in seen); seen.add(b)
    return dict(r, gains=[round(g, 1) for g in G], new=new, walk=[w for w, _ in walk], ends=[e for _, e in walk], calls_all=len(steps), ok=r["ended"] == f"{CALLS['cover']} calls")
def _need_gain(t): m = re.search(r"([-+]?\d+) tiles", t); return int(m.group(1)) if m else 0


def down(seed, P, m):
    W, case = draw("under", seed, case_drop(m["lo"], m["hi"])); life = W.life; row = case["row"] + world.Y0
    r = play(P, seed, W, lambda W: "floor" if W.my <= row + 1.5 and not W.air else None, calls=CALLS["down"], one_life=True, **order(P, "down", case["way"]))
    went = r["ended"] == "floor" or r["deaths"] > 0; blind = case["unseen"] and went; lost = life - max(0, W.life)                    # standing still over water I cannot see is right
    return dict(r, ok=not case["unseen"] and r["ended"] == "floor" and lost < m["hurt"], blind=blind, held=case["unseen"] and not went, ended="into water I had not seen" if blind and not r["deaths"] else f"on the floor, {lost:.0f} life lost" if r["ended"] == "floor" else r["ended"], deep=case["deep"], stuck=not went and not case["unseen"])


def through(seed, P, m):
    W, case = draw("under", seed, case_wall(m["thick"]))
    def there(W): c, j = cell(W); return "through" if case["lb"][c, j] == case["room"] else None
    r = play(P, seed, W, there, calls=m["calls"], one_life=True, **order(P, "through", case["way"])); return dict(r, ok=r["ended"] == "through", thick=case["thick"])


def reach(seed, P, m):
    W, case = draw("under", seed, case_heart(m["lo"], m["hi"])); h = case["heart"]
    r = play(P, seed, W, lambda W: "within reach" if within(W, h) else None, calls=m["calls"], one_life=True)
    return dict(r, ok=r["ended"] == "within reach", wet=case["wet"], far=case["far"], side="level" if abs(case["dy"]) <= 4 else "below" if case["dy"] > 0 else "above")


def take(seed, P, m):
    W, case = draw("under", seed, case_heart(0, 9, near=True)); h = case["heart"]
    r = play(P, seed, W, lambda W: "taken, life up" if W.life_max > 100 else None, calls=m["calls"], one_life=True)
    return dict(r, ok=r["ended"] == "taken, life up", wet=case["wet"], got=bool(h["taken"]))


def whole(seed, P, m):
    W, _ = draw("surface", seed, None)
    r = play(P, seed, W, lambda W: "taken" if any(h["taken"] for h in W.crystals) else None, minutes=m["min"], phase0=random.Random(seed).choice(("east", "west")))
    return dict(r, ok=r["ended"] == "taken", deepest=round(max(float(W.line[int(math.floor(x)) - world.X0]) - y for _, x, y in W.path)), seen=sum(h["seen"] is not None for h in W.crystals))


RUN = dict(get_under=get_under, cover=cover, down=down, through=through, reach=reach, take=take, whole=whole)


# ---------------------------------------------------------------- the board
def score(i, Z, m):
    """-> (passed, what was measured). The marks' numbers are for their own number of cases: with fewer, the same share."""
    n = len(Z); k = sum(r["ok"] for r in Z); med = lambda x: statistics.median(x) if x else float("nan"); need = m.get("k", 0) / m["n"] * n if "k" in m else m.get("pc", 0) / 100 * n
    dead = sum(r["deaths"] > 0 for r in Z); calls = med([r["steps"] for r in Z]); mins = [r["clock"] / 60 for r in Z if r["ok"]]
    if i == "get_under": return k >= need and not dead, f"{k} of {n} stood {m['deep']} tiles deep within {m['min']} min (median {med(mins):.1f} min of those); runs with a death {dead}; {sum(r['ok'] and r['open'] for r in Z)} of the {k} by open cave (fewer tiles dug than deep), the rest dug down; deepest, median {med([r['deepest'] for r in Z]):.0f}"
    if i == "cover":
        G = [g for r in Z for g in r["gains"]]; Wk = [w for r in Z for w in r["walk"]]; none = sum(w < 1 for w in Wk) / max(1, len(Wk)); fresh = statistics.mean([statistics.mean(r["new"]) if r["new"] else 0 for r in Z])      # 24 Dec review: with the sheet's tunnel in, the median was the tunnel's length (5 -> 5.2, 10 -> 10.1, 20 -> 20.0)
        return med(Wk) >= m["gain"] and none <= m["none"] / 100 and fresh >= m["new"] / 100, f"median {med(Wk):.1f} tiles a call of {m['asked']} asked, by the walk itself ({len(G)} of {sum(r['calls_all'] for r in Z)} calls were a walk; {med(G):.1f} with the tunnel the sheet sends after it, which is the sheet's own number); no gain (under 1 tile) in {none:.0%}; {fresh:.0%} of a run's steps end in a new place; runs with a death {dead}"
    if i == "down":
        B = collections.defaultdict(list); [B["up to 15" if r["deep"] <= 15 else "16 to 25" if r["deep"] <= 25 else "over 25"].append(r["ok"]) for r in Z]
        blind = sum(r["blind"] for r in Z); stuck = sum(r["stuck"] for r in Z)
        return k >= need and not stuck and not blind, f"{k} of {n} on the floor with under {m['hurt']} life lost; held still beside water I could not see {sum(r['held'] for r in Z)}, not counted ({', '.join(f'{a} deep {sum(b)}/{len(b)}' for a, b in sorted(B.items(), key=lambda q: 'u1o'.index(q[0][0])))}); stuck {stuck}; into water unseen {blind}; deaths {dead}"
    if i == "through": return k >= need and not dead, f"{k} of {n} in the next pocket within {m['calls']} calls (thickness, median {med([r['thick'] for r in Z]):.0f}); deaths {dead} ({', '.join(sorted({str(c) for r in Z for c in r['causes']})) or '-'})"
    if i in ("reach", "take"):
        D, U = [r for r in Z if not r["wet"]], [r for r in Z if r["wet"]]; share = lambda q: f"{sum(r['ok'] for r in q)}/{len(q)}"
        more = "; " + ", ".join(f"{s} {share([r for r in Z if r['side'] == s])}" for s in ("level", "below", "above")) + f"; first seen {min(r['far'] for r in Z)}-{max(r['far'] for r in Z)} tiles away" if i == "reach" else f"; in the bag {sum(r['got'] for r in Z)}"
        return k >= need, f"{k} of {n} in at most {m['calls']} calls: in the dry {share(D)}, at or under water {share(U)}{more}; deaths {dead}"
    own = sum(not r["ok"] and r["ended"] != "the clock" and not r["rim"] for r in Z)
    return k >= need and not own, f"{k} of {n} took a heart in {m['min']} min; a heart seen in {sum(r['seen'] > 0 for r in Z)}; deepest, median {med([r['deepest'] for r in Z]):.0f} tiles; runs with a death {dead}; ended by its own choice {own}"


def main(a):
    opt = lambda k, v: a[a.index(k) + 1] if k in a else v; vals = {opt(k, None) for k in ("--seeds", "--seed0", "--plan")}; ids = [x for x in a if not x.startswith("-") and x not in vals and x != "heart"]
    name, s0, T, M = opt("--plan", "heart"), int(opt("--seed0", 0)), Q.marks(), marks(); say = print if "-v" in a else (lambda *x: None); t0 = time.time(); B = {}
    P = json.load(open(os.path.join(A.HERE, "plans", name + ".json"), encoding="utf-8"))
    if [i for i in ids if i not in T]: raise SystemExit(f"no such ability: {ids}; there are {list(T)}")
    def line(i, verdict, txt, **more): print(f"{i:10s} {verdict:12s} {txt}   [mark: {T[i]}]", flush=True); B[i] = dict(verdict=verdict, text=txt, t=time.strftime("%Y-%m-%d %H:%M"), **more)
    for i in [i for i in T if not ids or i in ids]:
        if i == "alive": line(i, "NOT TESTABLE", "the simulator has no creature underground (none is data yet); surface slimes by day only"); continue
        if i not in RUN:
            f = sorted(glob.glob(os.path.join(A.HERE, "runs", "known", "*.json")), key=os.path.getmtime); line(i, "NOT RUN HERE", "a film test: known_test.py film --set all; " + (f"its last result: {open(f[-1], encoding='utf-8').read()[:300]}" if f else "it keeps no result file")); continue
        m = M[i]; n = int(opt("--seeds", m.get("n", SEEDS.get(i)))); m.setdefault("n", n); t1 = time.time(); Z = []
        with Q.grid():
            for s in range(s0, s0 + n):
                try: r = RUN[i](s, P, m)
                except Exception as e:
                    if "-v" in a: raise
                    raise RuntimeError(f"heart {i}, seed {s}: {type(e).__name__}: {e}") from e
                Z.append(r); say(f"    {i} seed {s}: {'ok  ' if r['ok'] else 'FAIL'} {r['steps']} calls, clock {r['clock'] / 60:.1f} min, life {r['life']}, {r['ended']}" + (f"; gains {r['gains']}" if i == "cover" else "") + f"; last: {r['txt'][:130]}")
        ok, txt = score(i, Z, m); ends = collections.Counter(); one = {}
        for r in Z:
            for w in (r["ends"] if i == "cover" else [why(r, r["ok"])] if not r["ok"] else []): c = A.cause(w)[:90]; ends[c] += 1; one.setdefault(c, w)
        rim = sum(r["rim"] for r in Z); line(i, "PASS" if ok else "FAIL", txt + f"; came to the window's rim {rim} of {n}; {time.time() - t1:.0f} s", ok=bool(ok), seeds=[s0, n], seconds=round(time.time() - t1), rim=rim, calls=statistics.median(r["steps"] for r in Z), ends=ends.most_common(6))
        for c, k in ends.most_common(5): print(f"             {k:3d} x {one[c][:200]}", flush=True)
    out = os.path.join(A.HERE, "runs", "heart_board" + ("" if (name, s0) == ("heart", 0) else f"_{name}_{s0}") + ".json")
    if ids and os.path.exists(out): B = {**json.load(open(out, encoding="utf-8"))["board"], **B}
    json.dump(dict(t=time.strftime("%Y-%m-%d %H:%M"), plan=name, board=B), open(out, "w", encoding="utf-8"), indent=1); print(f"{time.time() - t0:.0f} s of machine time; plan {name}, seeds from {s0}")
