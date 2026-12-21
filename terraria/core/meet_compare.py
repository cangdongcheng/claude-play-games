"""core/meet_compare.py   Which way of meeting ONE (or two) small creatures in a lit cave corridor costs the fewest hits? (22 Dec night)

SIMULATOR ONLY (scenario.ScenarioWorld = foes.FoeWorld slimes + scenario zombies + world.World body). Nothing here is validated live.
The REAL loop.Loop with holds.make() runs every policy; stances and tasks are set as live sends them (set_stance / set_task with the
same arguments), with the orders of runs/q3.jsonl (hit, hits, idle, stance failed: carry on) plus "low": carry on (so that death can
be counted; live, q3 has no "low" order and the loop would freeze at life 14).

World: a flat corridor (floor row 0, H tiles high, solid rock round it), torches every 6 tiles; me at column 60, standing; the
creature(s) on the floor `dist` tiles away (centre to centre) on the side `toward` (east on even seeds, west on odd: side=auto has
no enemy reading here and defaults to east, so half the seeds test a wrong first side); a second creature 3 tiles further.
Kinds: Blue Slime (foes.py, 4 hits a kill by the wiki) and the scenario Zombie (9 hits a kill).

    python -X utf8 meet_compare.py [N=30] [--only POLICIES]   N seeds per cell, 30 game seconds a run, 4 worker processes
  Three worlds: "model" = the existing simulator unchanged (the table); "lock" = a VARIANT (LockWorld below) in which the sword's side is
  the side I FACE when use goes down, locked while use is held (the user's live finding of 21 Dec, in holds.Guard's comments): foes.py
  itself swings toward the pointer every tick, so the lock is NOT in the existing model; "zthrow" = zombies only, the zombie thrown
  1.5 tiles by a hit (scenario.py's old placeholder) instead of the measured-once 5.72.
Output: the table, best policy per kind and count, the hits of policy a classified, runs/meet_compare.json."""
import json, math, os, sys, tempfile, time
os.environ.setdefault("SCENARIO_DIR", tempfile.mkdtemp(prefix="meet_"))     # never touch runs/scenario_state.pkl
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]

SECONDS = 30.0
H = 7                     # corridor height in tiles (rehearse.py corridors are 5-8 high: a middle value, my choice)
X0C = 60
CONTACT = {"slime": 1.0 + 1.9 / 2, "zombie": 1.0 + 1.59 / 2}     # centre gap at touch: my half width 1 + the creature's half width
ORDERS = {"hit": {"drop": []}, "hits": {"drop": []}, "low_at": 14, "idle": {"drop": []}, "stance failed": {"drop": []}, "low": {"drop": []}}
OPP = {"east": "west", "west": "east"}


def guard(side, item="sword", sure=None):
    p = {"item": item, "side": side}
    if sure: p["sure"] = True
    return ["guard", p]


def policies(tw, S, dist=10):
    """name -> (text, stances, task). tw = the creature's side; S = leap_after for e/f (computed per cell); dist = as the look gave it."""
    aw = OPP[tw]; near = max(0, int(dist) - 5)
    return {
        "a":  ("walk into it, guard side=auto", [guard("auto")], ("go", {"way": tw, "tiles": 30})),
        "b":  ("walk into it, guard side=ahead", [guard("ahead")], ("go", {"way": tw, "tiles": 30})),
        "c":  ("stand, guard side=toward sure", [guard(tw, sure=True)], None),
        "d":  ("stand, guard side=auto", [guard("auto")], None),
        "e":  (f"run over it: leap .45 after S, no guard", [], ("go", {"way": tw, "tiles": 30, "leap": 0.45, "leap_after": S})),
        "f":  (f"run over it: leap .45 after S, guard ahead", [guard("ahead")], ("go", {"way": tw, "tiles": 30, "leap": 0.45, "leap_after": S})),
        "g1": ("walk away, guard side=toward", [guard(tw)], ("go", {"way": aw, "tiles": 30})),
        "g2": ("walk away, no guard", [], ("go", {"way": aw, "tiles": 30})),
        "h":  ("step back 4, then stand guard toward sure", [guard(tw, sure=True)], ("go", {"way": aw, "tiles": 4})),
        # variants (as rehearsal; and the fix tested for question 2)
        "aS": ("as a, item=Sword (the rehearsal's word)", [guard("auto", item="Sword")], ("go", {"way": tw, "tiles": 30})),
        "a0": ("as a, fight=0 (no 2.5 s stand after a hit)", [guard("auto")], ("go", {"way": tw, "tiles": 30, "fight": 0})),
        "an": ("as a, jump=never (no hop after the back-off)", [guard("auto")], ("go", {"way": tw, "tiles": 30, "jump": "never"})),
        # question 2: the hits of a come while I RUN into it (back-off 0.6 s, stand 2.5 s, walk on at full speed: 4 s a cycle).
        "aF": ("as a, fight=30: after the first hit stand guarding ahead, never walk on", [guard("auto")], ("go", {"way": tw, "tiles": 30, "fight": 30})),
        "a8": ("as a, fight=8", [guard("auto")], ("go", {"way": tw, "tiles": 30, "fight": 8})),
        "a15": ("as a, fight=15", [guard("auto")], ("go", {"way": tw, "tiles": 30, "fight": 15})),
        "aT": ("walk to 5 tiles from it (tiles=dist-5), then stand guard toward sure", [guard(tw, sure=True)], ("go", {"way": tw, "tiles": near}) if near else None),
    }


MAIN = ["a", "b", "c", "d", "e", "f", "g1", "g2", "h"]
VARIANTS = ["aS", "a0", "an", "aF", "aT", "a8", "a15"]
ZTHROW = 1.5               # scenario.py's old placeholder for the zombie's throw by one hit (the measured 5.72 is n=1, "may be 2 hits")


def worlds():
    import world, foes, scenario

    class MeetWorld(scenario.ScenarioWorld):
        """ScenarioWorld unchanged, plus a record of every contact hit: where the creature was (just before that sub-step) and
        what my sword was doing."""
        def setup(self, toward):
            self.tsign = 1 if toward == "east" else -1; self.cls = []
        def _foes(self, dt):
            pre = {id(e): (e.x, e.y, e.air, e.vy) for e in self.enemies()}
            me = (self.mx, self.my, self.vx, self.air)
            sw = (bool(self._use and self.item == "sword" and self._side in ("east", "west")), self._side)
            ns, nz = len(self.hits), len(self.hit_log)
            super()._foes(dt)
            new = [self.slimes[i] for (_, i, _) in self.hits[ns:]]
            new += [z for h in self.hit_log[nz:] if h["kind"] == "zombie" for z in self.zombies if z.uid == h["uid"]]
            for e in new:
                ex, ey, eair, evy = pre.get(id(e), (e.x, e.y, e.air, e.vy)); dx = ex - me[0]
                place = "front" if dx * self.tsign >= 0 else "behind"            # front = the side it started on
                high = "above" if (eair and ey >= me[1] + 1.5) else "level"       # its feet above my middle, in the air
                if not sw[0]: swing = "no swing"
                else: swing = "swing toward it" if (1 if sw[1] == "east" else -1) * (1 if dx >= 0 else -1) > 0 else "swing away from it"
                run = me[2] * (1 if dx >= 0 else -1) > 6.0                         # I was moving at over half run speed toward it
                self.cls.append(dict(t=round(self.t, 2), kind=getattr(e, "kind", "?"), dx=round(dx, 2), dy=round(ey - me[1], 2), run_in=run,
                                     air=bool(eair), my_vx=round(me[2], 1), cls=f"{place}-{high} / {swing}"))

    class LockWorld(MeetWorld):
        """VARIANT (not in foes.py): the swing's side = the side I face when use goes down, locked while use is held; I face the way
        my legs last moved while use is up. First facing drawn per seed."""
        def setup(self, toward):
            super().setup(toward); import random
            self.facing = random.Random(self.seed_ * 31 + 7).choice((1, -1)); self._lk_use = False; self.lock = None
        def apply(self, c):
            live = not (self.frozen or self.life <= 0) and self.t >= self.lag - 1e-9
            use = live and bool((c.get("hand") or {}).get("use"))
            if use and not self._lk_use: self.lock = "east" if self.facing > 0 else "west"
            self._lk_use = use
            if use: c = dict(c); c["pointer"] = dict(c.get("pointer") or {}, toward=self.lock)
            super().apply(c)
        def _step(self, dt, way, jump, dig):
            if way and not self._lk_use: self.facing = way
            super()._step(dt, way, jump, dig)
    return MeetWorld, LockWorld


def build(seed, kind, count, dist, lock=False, empty=False):
    import world, foes, scenario
    MeetWorld, LockWorld = worlds()
    tw = "east" if seed % 2 == 0 else "west"; sg = 1 if tw == "east" else -1
    W = (LockWorld if lock else MeetWorld)(seed); W.seed_ = seed
    W.build(lambda c: 20, air=[(c, 0, H) for c in range(world.X0 + 2, world.X1 - 2)],
            torches=[(c, 2) for c in range(world.X0 + 3, world.X1 - 3, 6)], y_search=1.0)
    W.setup(tw)
    if not empty:
        for k in range(count):
            x = W.mx + sg * (dist + 3 * k)
            if kind == "zombie": W.add_zombie(x, 1.0)
            else:
                N = W.N; bw, bh = N.box_kind.get("plain", (N.ph["slime_width"], N.ph["slime_height"]))
                gmax = max(N.ground.get("values") or [N.ground.get("max", 0)])
                s = foes.Slime(x, W.sfloor(x, 1.0, bw), W.rng.uniform(0, float(gmax))); s.kind, s.w, s.h = "blue", bw, bh
                s.hpk = N.hpk_kind.get("blue", N.ph["hits_per_kill"]); s.uid = W.next_uid; W.next_uid += 1; s.name = "slime"; W.slimes.append(s)
    return W, tw


def drive(W, stances, task, seconds=SECONDS, trace=None):
    import world, holds
    from loop import Loop
    from spine import Board
    st, ts = holds.make()
    L = Loop(W, st, ts, mode="practice", board=Board(None), clock=lambda: W.t, orders=dict(ORDERS))
    W.frozen = False; W.lag = W.t + world.START_LAG; W.legq = []; W._prev_cmd = None
    ev = [L.set_stance(n, **dict(p)) for n, p in stances]
    if task: ev.append(L.set_task(task[0], **dict(task[1])))
    t0 = W.t
    while W.t - t0 < seconds - 1e-6 and not L.frozen and W.life > 0:
        n = W.napply; L.tick()
        if trace is not None: trace.append((round(W.t - t0, 2), W.mx))
        if W.napply == n and not L.frozen: W.apply(W.last_cmd or {})
    if W.life <= 0 and not L.frozen: L.tick()
    return L, [e for e in ev if e["event"] == "refused"]


def leap_after(kind, dist):
    """S for leap_after: the time from the task's start at which the gap to the first creature is 3 tiles, from a dry run of the
    same go with no creature (my progress p(t)); a slime counted as standing still, a zombie as walking at its speed toward me."""
    import scenario
    W, tw = build(0, kind, 1, dist, empty=True); tr = []
    drive(W, [], ("go", {"way": tw, "tiles": 30}), seconds=4.0, trace=tr)
    vz = scenario.V["zombie_speed"] if kind == "zombie" else 0.0
    need = dist - CONTACT[kind] - 3.0
    if need <= 0: return 0.0
    for t, x in tr:
        if abs(x - X0C) + vz * t >= need: return round(max(0.0, t - .1), 2)    # -.1: the tick before
    return round(tr[-1][0], 2)


_ZT = {}


def one(args):
    pol, kind, count, dist, seed, var, S = args
    import scenario
    _ZT.setdefault("v", scenario.V["zombie_throw_tiles"])
    scenario.V["zombie_throw_tiles"] = ZTHROW if var == "zthrow" else _ZT["v"]
    lock = var == "lock"
    W, tw = build(seed, kind, count, dist, lock=lock)
    text, stances, task = policies(tw, S, dist)[pol]
    L, refused = drive(W, stances, task)
    sg = 1 if tw == "east" else -1
    alive = [e for e in (list(W.slimes) + list(W.zombies)) if e.alive]
    dx = [(e.x - W.mx) * sg for e in alive]
    kills = len(W.kills); kt = [k[0] for k in W.kills]
    clear_any = all(abs(d) > 12 for d in dx)
    past = all(d < -12 for d in dx)                     # every living one is behind me > 12 tiles (a killed one counts as gone)
    return dict(pol=pol, kind=kind, count=count, dist=dist, seed=seed, lock=var, S=S, toward=tw,
                hits=len(W.hit_log), life=round(max(0.0, W.life)), dead=W.life <= 0, kills=kills,
                t_first_kill=round(kt[0], 2) if kt else None, t_all_killed=round(kt[-1], 2) if kills >= count else None,
                past=past, away=clear_any, sword_hits=len(W.sword_hits),
                cls=W.cls, refused=[r.get("why") for r in refused], frozen=L.alarm if L.frozen else None,
                events={k: sum(1 for e in L.events if e["event"] == k) for k in ("hit", "done", "no outcome", "stance failed", "stance broken")})


def agg(rs):
    n = len(rs)
    tk = [r["t_all_killed"] for r in rs if r["t_all_killed"] is not None]
    return dict(n=n, hits=round(sum(r["hits"] for r in rs) / n, 2), zero=round(sum(r["hits"] == 0 for r in rs) / n, 2),
                kills=round(sum(r["kills"] for r in rs) / n, 2), t_kill=round(sum(tk) / len(tk), 1) if tk else None, n_killed_all=len(tk),
                dead=round(sum(r["dead"] for r in rs) / n, 2), past=round(sum(r["past"] for r in rs) / n, 2),
                away=round(sum(r["away"] for r in rs) / n, 2), life=round(sum(r["life"] for r in rs) / n, 1))


def table(A, var, pols, cols, dists, full=True):
    for d in dists:
        for p in pols:
            row = f"{p + '@' + str(d):8}"
            for k, c in cols:
                a = A.get((var, p, k, c, d))
                if not a: row += f"{'-':>24}"; continue
                ex = f"d{a['dead']:.2f}" + (f" p{a['past']:.2f}" if p in ("e", "f") else f" a{a['away']:.2f}" if p in ("g1", "g2") else "")
                row += f"{a['hits']:>6.2f}/{a['zero']:.2f}/{a['kills']:.1f} {ex:>10}"
            print(row)


def best_lines(A, var, cols, dists, pols):
    out = []
    for k, c in cols:
        rk = {d: sorted([p for p in pols if (var, p, k, c, d) in A], key=lambda p: (A[(var, p, k, c, d)]["hits"], A[(var, p, k, c, d)]["dead"], -A[(var, p, k, c, d)]["kills"])) for d in dists}
        out.append(f"best {k} x{c}: @4 {rk[4][0]} ({A[(var, rk[4][0], k, c, 4)]['hits']:.2f} hits), @10 {rk[10][0]} ({A[(var, rk[10][0], k, c, 10)]['hits']:.2f}); "
                   f"order @4 {' '.join(rk[4][:5])} | @10 {' '.join(rk[10][:5])}")
    rho = []
    for k, c in cols:
        P = [p for p in pols if (var, p, k, c, 4) in A]
        r4 = sorted(P, key=lambda p: A[(var, p, k, c, 4)]["hits"]); r10 = sorted(P, key=lambda p: A[(var, p, k, c, 10)]["hits"])
        nn = len(P); dd = sum((r4.index(p) - r10.index(p)) ** 2 for p in P); rho.append(f"{k}x{c} {1 - 6 * dd / (nn * (nn * nn - 1)):+.2f}")
    out.append("same ranking at 4 and 10 tiles? Spearman rho over the 9 main policies: " + ", ".join(rho) + " (1 = same order)")
    return out


def classes(runs, var, pol):
    cl, n_run = {}, 0
    for r in runs:
        if r["lock"] == var and r["pol"] == pol:
            for h in r["cls"]:
                k = f"{r['kind']} {h['cls']}" + (" RUNNING IN" if h.get("run_in") else ""); cl[k] = cl.get(k, 0) + 1
    return dict(sorted(cl.items(), key=lambda x: -x[1]))


def main(argv):
    from multiprocessing import Pool
    n = int(argv[0]) if argv and argv[0].isdigit() else 30
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else MAIN + VARIANTS
    T0 = time.time()
    kinds, counts, dists = ("slime", "zombie"), (1, 2), (4, 10)
    Smap = {f"{k}_{d}": leap_after(k, d) for k in kinds for d in dists}
    sens = [p for p in ("a", "c", "d", "h", "aF", "aT") if p in only]
    jobs = [(p, k, c, d, s, "model", Smap[f"{k}_{d}"]) for p in only for k in kinds for c in counts for d in dists for s in range(1, n + 1)]
    jobs += [(p, k, c, d, s, "lock", Smap[f"{k}_{d}"]) for p in only for k in kinds for c in counts for d in dists for s in range(1, n + 1)]
    jobs += [(p, "zombie", c, d, s, "zthrow", Smap[f"zombie_{d}"]) for p in [x for x in only if x in MAIN] + [x for x in ("aF", "aT") if x in only]
             for c in counts for d in dists for s in range(1, n + 1)]
    with Pool(4) as pool: runs = pool.map(one, jobs, chunksize=8)
    cells = {}
    for r in runs: cells.setdefault((r["lock"], r["pol"], r["kind"], r["count"], r["dist"]), []).append(r)
    A = {k: agg(v) for k, v in cells.items()}
    cols = [(k, c) for k in kinds for c in counts]
    print(f"meet_compare: N={n} seeds x 30 game s per cell, lit corridor {H} high, the REAL Loop + holds, q3 orders + low: carry on. SIMULATOR ONLY.")
    print("cell = mean hits on me / share of runs with 0 hits / mean kills, then d = share dead, p = past (living ones >12 behind), a = away (>12)")
    print(f"{'pol@dist':8}" + "".join(f"{k + ' x' + str(c):>24}" for k, c in cols))
    table(A, "model", only, cols, dists)
    main_p = [p for p in MAIN if p in only]
    for l in best_lines(A, "model", cols, dists, main_p): print(l)
    ca = classes(runs, "model", "a"); tot = sum(ca.values())
    print(f"(1) policy a, {tot} hits: " + "; ".join(f"{k} {v}" for k, v in ca.items()))
    print("lock variant (swing side = facing at press, locked; first facing random): " + " | ".join(best_lines(A, "lock", cols, dists, main_p)[:4]))
    print("lock: a/aF/c/d/h hits per cell (s1 s2 z1 z2 @4; @10): " + "; ".join(
        f"{p} " + " ".join(f"{A[('lock', p, k, c, 4)]['hits']:.1f}" for k, c in cols) + " ; " + " ".join(f"{A[('lock', p, k, c, 10)]['hits']:.1f}" for k, c in cols)
        for p in ("a", "aF", "aT", "c", "d", "h") if ("lock", p, "slime", 1, 4) in A))
    print(f"zombie throw {ZTHROW} tiles instead of 5.72: " + "; ".join(
        f"{p} " + " ".join(f"{A[('zthrow', p, 'zombie', c, d)]['hits']:.1f}/{A[('zthrow', p, 'zombie', c, d)]['dead']:.2f}" for c in counts for d in dists)
        for p in [x for x in MAIN + ["aF", "aT"] if ("zthrow", x, "zombie", 1, 4) in A]) + "  (hits/dead for x1@4 x1@10 x2@4 x2@10)")
    out = {"N": n, "seconds": SECONDS, "corridor_H": H, "orders": ORDERS, "leap_after_S": Smap, "zthrow_variant": ZTHROW,
           "policies": {p: policies("east", "S")[p][0] for p in MAIN + VARIANTS},
           "cells": {var: {f"{p}|{k}|{c}|{d}": A[(v_, p, k, c, d)] for (v_, p, k, c, d) in A if v_ == var} for var in ("model", "lock", "zthrow")},
           "classes": {var: {p: classes(runs, var, p) for p in only} for var in ("model", "lock", "zthrow")}, "runs": runs}
    pth = os.path.join(HERE, "runs", "meet_compare.json")
    json.dump(out, open(pth, "w", encoding="utf8"), indent=0, default=str)
    print(f"saved runs/meet_compare.json: {len(runs)} runs (model, lock variant, zombie throw {ZTHROW}), leap_after S {Smap}, {time.time() - T0:.0f} s")


if __name__ == "__main__":
    main(sys.argv[1:])
