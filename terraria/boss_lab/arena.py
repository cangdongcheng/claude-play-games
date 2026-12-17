"""Many fights with the same rule: arena.py rules | worse | prepare | prepare25 | eyes."""
import ctypes, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim


def calm():
    """Below-normal priority: the stream goes first."""
    k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = ctypes.c_void_p; k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x4000)


def one(job):
    rule, world, seed = job
    return sim.Fight(world, rule, seed).run()


def fights(jobs):
    """jobs: (name, rule, world, number of fights). Three calm helpers at most."""
    flat = [(r, w, 1000 + i) for _, r, w, n in jobs for i in range(n)]
    with ProcessPoolExecutor(3, initializer=calm) as pool:
        done = list(pool.map(one, flat, chunksize=3))
    out = {}
    for name, _, _, n in jobs:
        out[name], done = done[:n], done[n:]
    return out


def line(name, d):
    won = [q for q in d if q["won"]]; m = lambda k, l: np.mean([q[k] for q in l]) if l else float("nan"); kinds = sorted({k for q in d for k in q["bites"]})
    return (f"{name:34s} won {100 * len(won) / len(d):3.0f} %  life {m('life', won):4.0f}  potions {m('potions', won):3.1f}  time {m('time', won):4.0f} s  boss left {m('boss', d):5.0f}  "
            f"taken {m('taken', d):4.0f}  hits {100 * m('aim', d):2.0f} %  " + " ".join(f"{k}:{np.mean([q['bites'].get(k, 0) for q in d]):.1f}" for k in kinds))


def table(jobs):
    for job in jobs:                                               # one after the other, so that a stopped run still shows something
        for name, d in fights([job]).items():
            print(line(name, d), flush=True)


if __name__ == "__main__":
    from rules import Best
    calm(); W = sim.WORLD; bad = lambda by=.25, **k: dict(sim.worse(W, by), **k); what = sys.argv[1]
    if what == "rules":
        table([("today", sim.Today, {}, 200), ("best", Best, {}, 200)])
    if what == "worse":
        table([("today, 12 % worse", sim.Today, bad(.12), 60), ("today, 25 % worse", sim.Today, bad(), 40), ("best, 25 % worse", Best, bad(), 60), ("best, 25 % worse, 250 life", Best, bad(life=250), 60),
               ("best, 25 %, defence 14, 250 life", Best, bad(defence=14, life=250), 60), ("best, 6 looks a second", Best, dict(looks=6), 60), ("best, 12 % worse, 6 looks", Best, bad(.12, looks=6), 60)])
    if what in ("prepare", "prepare25"):                           # with the best rule and everything unsure 12 or 25 % worse
        by = .12 if what == "prepare" else .25
        table([(name, Best, bad(by, **k), 60) for name, k in {"nothing": {}, "+1 heart": dict(life=200), "+2 hearts": dict(life=220), "+3 hearts": dict(life=240), "250 life": dict(life=250), "defence 10": dict(defence=10),
              "line 120": dict(tiles=120), "line 170": dict(tiles=170), "defence 10, +3 hearts": dict(defence=10, life=240), "defence 14, 250 life": dict(defence=14, life=250)}.items()])
    if what == "eyes":                                             # how much do my eyes matter?
        table([(name, Best, k, 60) for name, k in {"6 looks a second": dict(looks=6), "20 looks a second": dict(looks=20), "0.25 s late": dict(late=.25), "0.08 s late": dict(late=.08), "15 % missed": dict(miss=.15), "potions of 100": dict(heal=100)}.items()])
