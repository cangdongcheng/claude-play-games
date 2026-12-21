"""core/explore_sim.py   holds.Explore in seeded cave corridors (world.py, the REAL loop, holds and dark guard). Offline: nothing
reaches Windows (world.World._real_guard replaces win32api's calls by nothing).

    explore_sim.py corridors [N]     N seeded corridors, 120 tiles, a pool / a pit of 10+ / a wall / nothing (+ N//3 with a thing):
                                     per ending kind how many ended on the right reason, the most tiles ever walked onto unlit
                                     ground, torches placed per 10 tiles, tiles per second of game; and plain `go` (with and without
                                     a light pulse) in the same corridors: how many end in the water or the pit
    explore_sim.py corridors N rough dim   the same with a rough floor (steps of 2-3 up and down) and/or dimmer torches (reach 6-9)
    explore_sim.py one SEED KIND     one corridor, every event printed

EVERY light, water and view number in world.py is a GUESS (marked there): the counts say that the code paths work together in a
world that behaves as I guessed, not that the game does. Only a live run validates."""
import os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), "limbs")]; sys.path.insert(0, HERE)
import world
from world import World
import holds
from loop import Loop
from spine import Board

KINDS = ("pool", "pit", "wall", "none")
LEN, H = 120, 5                          # corridor length, air rows


def corridor(seed, kind, guard="new", rough=False, dim=False):
    """A cave corridor from col -10 to LEN: floor rows wander by 1 (seeded), H rows of air, solid everywhere else; underground (no
    sky), one torch where I stand at the start (as after arriving). The feature at a seeded column 25-90. -> (World, feature col)."""
    rng = random.Random(seed * 7 + KINDS.index(kind) if kind in KINDS else seed * 7 + 11)
    f, air, water, things, at = 0, [], [], [], rng.randint(25, 90)
    floors = {}
    for c in range(-10, LEN):
        if c > 12 and rng.random() < .15: f = max(-2, min(2, f + rng.choice((-1, 1))))
        if rough and c > 12 and rng.random() < .08: f = max(-6, min(6, f + rng.choice((-3, -2, 2, 3))))      # steps of 2-3 up or down
        floors[c] = f
    if kind == "pool":
        w = rng.randint(8, 14); dep = rng.randint(3, 5)
        for c in range(at, at + w): water.append((c, floors[at] - dep, floors[at])); floors[c] = floors[at]
        for c in range(at - 2, at): floors[c] = floors[at]                 # the bank is level with the water's top
    h = H + 3 if rough else H                                          # room to jump a step of 3 (my body 3, my jump 5)
    for c in range(-10, LEN): air.append((c, floors[c], floors[c] + h))
    if kind == "pit":
        w = rng.randint(3, 5); dep = rng.randint(10, 16)
        for c in range(at, at + w): air.append((c, floors[at] - dep, floors[c] + h))
    blocks = []
    if kind == "wall":
        for c in (at, at + 1):
            for r in range(floors[at] - 1, floors[at] + h + 1): blocks.append((c, r))
    if kind == "thing": things.append((at, floors[at], "Life Crystal"))
    t = dict(profile=[60] * 400, air=air, water=water, blocks=blocks, light=True, underground=True, guard=guard,
             torch_r=rng.uniform(6.0, 9.0) if dim else rng.uniform(9.0, 13.0), things=things)
    W = World(t); W.lamps = [(W.mx, W.my + 1.5)]
    return W, at


def run_loop(W, task, params, stances=(), seconds=60.0):
    st, ts = holds.make(); L = Loop(W, st, ts, mode="practice", board=Board(None), clock=lambda: W.t, orders={})
    for n, p in stances: L.set_stance(n, **p)
    L.set_task(task, **params); out = None; wet = False; t0 = W.t
    while W.t - t0 < seconds and W.life > 0 and not L.frozen:
        n = getattr(W, "applied", 0); L.tick()
        if getattr(W, "applied", 0) == n and not L.frozen: W.apply(W.last_cmd or {})
        wet = wet or bool(W.in_water())
        ev = [e for e in L.events if e["event"] in ("done", "no outcome", "refused") and e.get("unit") == task]
        if ev: out = ev[-1]; break
    return dict(event=out["event"] if out else ("dead" if W.life <= 0 else "cut"), seen=(out or {}).get("seen", ""),
                secs=round(W.t - t0, 1), got=W.mx, wet=wet, fell=min([0] + [-d for _, d, _ in W.falls]), low=W.my, L=L)


def kind_of(seen):
    s = seen or ""
    for k, words in (("water", ("water ahead",)), ("fell in water", ("fell into water",)), ("pit", ("pit deeper", "drop whose floor")),
                     ("wall", ("wall above", "blocked")), ("thing", ("stands out",)), ("tiles", ("tiles done",)),
                     ("unlit", ("stays unlit",)), ("hit", ("a hit",)), ("no view", ("unreadable",)), ("time", ("out of time",))):
        if any(w in s for w in words): return k
    return "other"


RIGHT = dict(pool="water", pit="pit", wall="wall", none="tiles", thing="thing")


def corridors(n=30, **kw):
    rows = []; kinds = [KINDS[i % 4] for i in range(n)] + ["thing"] * (n // 3)
    for i, kind in enumerate(kinds):
        W, at = corridor(i, kind, **kw); r = run_loop(W, "explore", dict(way="east", tiles=100))
        k = kind_of(r["seen"]); before = W.mx < at + (0 if kind != "thing" else 0) or kind == "none"
        rows.append(dict(i=i, kind=kind, at=at, end=k, right=k == RIGHT[kind], before=W.mx < at, unlit=W.unlit_max, steps_unlit=W.unlit_steps,
                         torches=W.torches_used, taps=r["L"].T["explore"].taps, tiles=W.mx, secs=r["secs"], wet=r["wet"], low=W.my, seen=r["seen"]))
    print(f"EXPLORE (seeded corridors, 120 tiles{', rough floor (steps of 2-3)' if kw.get('rough') else ''}{', dim torches (reach 6-9)' if kw.get('dim') else ''}; light numbers are guesses: world.py)")
    for kind in KINDS + ("thing",):
        rs = [r for r in rows if r["kind"] == kind]
        if not rs: continue
        ends = {}
        for r in rs: ends[r["end"]] = ends.get(r["end"], 0) + 1
        print(f"  {kind:6s} {sum(r['right'] for r in rs)} of {len(rs)} ended on the right reason; endings {ends}; stood before it {sum(r['before'] for r in rs)}; "
              f"in water {sum(r['wet'] for r in rs)}; below -6 {sum(r['low'] < -6 for r in rs)}")
    tiles = sum(max(0.0, r["tiles"]) for r in rows); secs = sum(r["secs"] for r in rows)
    print(f"  most tiles walked in a row onto ground unlit when stepped: {max(r['unlit'] for r in rows)} (all steps onto unlit ground: {sum(r['steps_unlit'] for r in rows)})")
    print(f"  torches placed {sum(r['torches'] for r in rows)} of {sum(r['taps'] for r in rows)} taps over {tiles:.0f} tiles: {10 * sum(r['torches'] for r in rows) / max(1, tiles):.2f} per 10 tiles; "
          f"{tiles / max(.1, secs):.1f} tiles a second of game ({secs:.0f} s)")
    bad = [r for r in rows if not r["right"]]
    for r in bad[:8]: print(f"    miss: seed {r['i']} {r['kind']} at {r['at']}: {r['seen'][:150]}")
    print("PLAIN GO in the same corridors (tiles=100)")
    for label, stances in (("go alone", ()), ("go + light_pulse", (("light_pulse", {}),))):
        cnt = {}; um = 0
        for i, kind in enumerate(KINDS[i % 4] for i in range(n)):
            W, at = corridor(i, kind, **kw); r = run_loop(W, "go", dict(way="east", tiles=100), stances=stances)
            key = (kind, "in the water" if r["wet"] else "in the pit" if W.my < -6 else "stopped before" if W.mx < at else "past it" if kind != "none" else "")
            cnt[key] = cnt.get(key, 0) + 1
            cnt[("refusals", "")] = cnt.get(("refusals", ""), 0) + len(W.refusals); um = max(um, W.unlit_max)
        print(f"  {label}: " + "; ".join(f"{k[0]} {k[1]}: {v}" for k, v in sorted(cnt.items())) + f"; most tiles in a row onto unlit ground {um}")
    return rows


def one(seed, kind):
    W, at = corridor(int(seed), kind); r = run_loop(W, "explore", dict(way="east", tiles=100))
    print(f"feature {kind} at col {at}; ended at x {W.mx:.1f}, y {W.my:.1f}; unlit max {W.unlit_max}; torches {W.torches_used}; refusals {len(W.refusals)}")
    for e in r["L"].events: print(" ", {k: v for k, v in e.items() if k in ("t", "event", "unit", "seen", "why", "seconds")})


if __name__ == "__main__":
    a = sys.argv[1:] or ["corridors"]
    if a[0] == "corridors": corridors(int(a[1]) if len(a) > 1 else 30, rough="rough" in a, dim="dim" in a)
    elif a[0] == "one": one(a[1], a[2])
