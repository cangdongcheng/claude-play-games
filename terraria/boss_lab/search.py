"""Random numbers for the judge of rules.py, scored by the damage taken until the Eye is dead (the fighter cannot die here)."""
import random, sys, time
import numpy as np
import arena, sim
from rules import *
if __name__ == "__main__":
    r = random.Random(int(sys.argv[1])); end = time.time() + float(sys.argv[2]); seen = []; bad = dict(sim.worse(sim.WORLD), ghost=1)
    while time.time() < end:
        jobs = []
        for _ in range(6):
            p = dict(want=r.choice((.7, 1, 1.5, 2, 3)), jump=r.choice((0, .05, .1)), wide=r.choice((5, 12, 20, 30)), high=r.choice((5, 12, 20)), ahead=r.choice((8, 10, 12)), near=r.choice((220, 260, 320)),
                     room=r.choice((20, 40)), turn=r.choice((40, 80, 130)), flee=r.choice((.6, 1, 1.5, 2.5)), stay=r.choice((0, 0, 1)), soft=r.choice((1, 1.5)), small=r.choice((.5, .8)), drink=.7)
            jobs += [((str(p), 0), With(Dodge, **p), dict(ghost=1), 12), ((str(p), 1), With(Dodge, **p), bad, 4)]
        out = arena.fights(jobs)
        for (name, w), d in out.items():
            if not w:
                a, b = (np.mean([q["taken"] for q in l]) for l in (d, out[name, 1])); seen.append((a + b / 3, a, b, name))
    for q in sorted(seen)[:9] + sorted(seen)[-3:]:
        print(*(round(v) for v in q[:3]), q[3], flush=True)
    print(len(seen))
