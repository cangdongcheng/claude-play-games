"""gear_gap.py N FIRST   does practice see more because it carries more? (the player, 18 Dec: "for your training data, you can still see
some of the surrounding, in real game i dont think you can see so clearly")
Same made-up caves, 100 life, foes 6, 5 min: practice gear (100 torches, 160 ropes) against Claude Two's (15 torches, no ropes).
Reports the share of the 120 x 66 view the body could read, torches used, deaths, hearts."""
import os, sys, time
import numpy as np
from concurrent.futures import ProcessPoolExecutor


def one(job):
    seed, torches, ropes = job
    import exam, body, skills
    from world import DARK
    w, put = exam.world(seed, "made", 6); w.life = w.full = 100; w.torches, w.ropes = torches, ropes
    b = body.Body(exam.Practice(w), exam.Book()); vis = []; orig = w.read

    def rd():
        g, at, h = orig(); vis.append(float((g != DARK).mean())); return g, at, h
    w.read = rd
    try:
        b.run(skills.hearts(b, 300, want=min(2, put)), 330); crash = 0
    except Exception:
        crash = 1
    return dict(seen=float(np.median(vis)) if vis else 0, used=torches - w.torches, dead=bool(w.dead), got=w.got, crash=crash, land=int((b.atlas.lit > 0).sum()))


if __name__ == "__main__":
    n, first = int(sys.argv[1]), int(sys.argv[2]); t = time.time()
    for name, tor, rop in (("practice gear, 100 torches 160 ropes", 100, 160), ("Claude Two's gear, 15 torches 0 ropes", 15, 0)):
        with ProcessPoolExecutor(8) as ex:
            r = list(ex.map(one, [(s, tor, rop) for s in range(first, first + n)]))
        f = lambda k: sum(x[k] for x in r)
        print(f"{name}: view readable {np.median([x['seen'] for x in r]):.1%} (median), torches used {f('used') / n:.1f} per cave, "
              f"died {f('dead')}/{n}, hearts {f('got')}, land {f('land') // n} tiles per cave, crashes {f('crash')}", flush=True)
    print("real", round(time.time() - t), "s")
