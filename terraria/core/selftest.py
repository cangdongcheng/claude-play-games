"""core/selftest.py   The walker in the practice world, many worlds, old way against new. Prints one table.
    selftest.py [WORLDS=40]
Outcome = what the verb said, checked against the truth of the world ('there' counts only if I am in the cave mouth or the cave)."""
import sys, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from overworld import Overworld, DAY
from agent import Run, walk, cross, in_cave, light_far, NEED_OF
import means


def episode(seed, policy, clock, pressure=(1.0, 1.0), budget=400, sight=True, torch=True, own=None):
    """policy 'pass+cross': a stop at a pit is followed by the careful crossing, and a crossing by the walk again (at most 3 pits).
    own: what I carry for light (means.py names); None = the torch or nothing, by `torch` (the old rows). A crossing that ends on
    something unseen asks means.py for a far light (flare, glowstick), lights it and tries once more.
    The row returned is the last verb's, with the seconds, keys and life lost of all of them."""
    own = list(own) if own is not None else (["Torch"] if torch else [])
    w = Overworld(seed=seed, clock=clock, pressure=pressure, night_sight=sight, have=own); lamp = means.Light(own); w.lamp = lamp
    def tick():
        for _ in range(3): w.step()
    r = Run(w, tick=tick); pol = policy.split("+")[0]; cave = in_cave(); rows = []
    for _ in range(4):
        row = r.do("walk east", "inside a cave", walk(1, pol, until=cave, budget=budget, light=lamp)); rows.append(row)
        if row.got != "sheer drop" or "cross" not in policy: break
        c = r.do("cross the pit", "the far side", cross(1)); rows.append(c)
        if c.got in NEED_OF and r.do("light it", NEED_OF[c.got], light_far(1, NEED_OF[c.got], lamp)).hit:
            c = r.do("cross the pit", "the far side", cross(1)); rows.append(c)
        if not c.hit:
            row.got = "sheer drop" if c.got not in ("dead", "fell", "blocked") else c.got; break
    row.seconds = round(sum(x.seconds for x in rows), 1); row.keys = sum(x.keys for x in rows); row.life_lost = round(sum(x.life_lost for x in rows), 1)
    for _ in range(120): w.step()                                              # two seconds with no key before I score: the world runs on after a verb ends
    where = w.where()
    if w.life <= 0 and row.got not in ("dead", "life low"): row.got = "dead"   # it ended alive and died standing there
    got = row.got
    if got == "there" and where not in ("cave", "mouth"): got = "FALSE there"
    if got in ("dead", "life low") and where == "pit": got = "fell in a pit"
    return w, row, got


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    print(f"{n} worlds each. The walk: east from spawn, past a deadly pit and a pool, to a cave mouth about 200 tiles away.")
    print(f"{'':22}{'in the cave':>12}{'stopped: pit':>13}{'fell in pit':>12}{'life low':>9}{'dead':>6}{'other':>7}{'false claim':>12} | {'s':>4}{'keys/min':>9}{'life lost':>10}{'hits':>6}")
    for clock, tag in ((60, "day"), (DAY + 5, "night")):
        for pol, name in [x for x in (("stand", "old: stand and fight"), ("pass", "new: pass"), ("pass+cross", "pass, then cross")) if len(sys.argv) < 3 or x[0] in sys.argv[2:]]:
            got = {}; secs = []; keys = []; lost = []; hits = []
            for seed in range(n):
                w, row, g = episode(seed, pol, clock); got[g] = got.get(g, 0) + 1; secs.append(row.seconds); keys.append(row.keys / max(row.seconds / 60, .1)); lost.append(row.life_lost); hits.append(w.hits)
            p = lambda k: f"{got.get(k, 0) / n:.0%}"; other = n - sum(got.get(k, 0) for k in ("there", "sheer drop", "fell in a pit", "life low", "dead", "FALSE there"))
            print(f"{tag + ', ' + name:22}{p('there'):>12}{p('sheer drop'):>13}{p('fell in a pit'):>12}{p('life low'):>9}{p('dead'):>6}{other / n:>7.0%}{p('FALSE there'):>12} | {np.median(secs):>4.0f}{np.median(keys):>9.0f}{np.mean(lost):>10.0f}{np.mean(hits):>6.1f}")
