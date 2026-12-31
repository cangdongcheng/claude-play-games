"""Paired surface-search benchmark. Run with the project Python on Windows."""
import json
from pathlib import Path
import random
import argparse
import tempfile
import os


def trial(h, plan, seed, trace=None):
    w, _ = h.draw("surface", seed, None)
    # Score only original underground openings, never freshly excavated rock.
    # This mask belongs to the evaluator. It is never passed to the pilot.
    import numpy as np
    terrain = w.cavem.copy()
    visited = np.zeros_like(terrain)
    last = -1
    def finish(body):
        nonlocal last
        if body.t >= last + .5:
            last = body.t
            x, y = int(body.mx), int(body.my)
            cs = np.arange(max(h.world.X0, x-12), min(h.world.X1, x+13))
            rs = np.arange(max(h.world.Y0, y-12), min(h.world.Y1, y+13))
            lit = h.R._tile_light(body, cs, rs).T >= h.world.SEEN_L
            visited[np.ix_(cs-h.world.X0, rs-h.world.Y0)] |= lit
        if body.items["crystal"]:
            return "collected"
    r = h.play(plan, seed, w, finish, minutes=30, phase0=random.Random(seed).choice(("east","west")))
    if trace is not None:
        trace.update(w=w, visited=visited, terrain=terrain, r=r)
    count = int((visited & terrain).sum())
    return dict(seed=seed, tiles=count, per_min=round(count*60/r["clock"],1),
                seen=bool(r["sightings"] or r["crystal_seen"] is not None),
                collected=r["ended"] == "collected", deaths=r["causes"], end=r["ended"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--baseline", action="store_true", help="original search without survey or routing")
    mode.add_argument("--memory", action="store_true", help="prior survey policy without routing")
    parser.add_argument("seeds", nargs="*", type=int)
    args = parser.parse_args()
    from verify_sim import pin
    print("Logical CPU", pin(), flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["REHEARSE_DIR"] = tmp
        import heart_test as h
        plan = json.loads(Path("plans/heart.json").read_text(encoding="utf8"))
        if args.baseline or args.memory:
            plan.update(survey=args.memory, cave_route=False)
        for seed in args.seeds or range(6):
            with h.Q.grid():
                print(json.dumps(trial(h, plan, seed)), flush=True)
