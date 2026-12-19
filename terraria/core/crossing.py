"""The careful pit crossing (agent.cross), on the pits of the practice world: walk east until the walk stops at the pit, then cross.
    crossing.py [N=30]"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "limbs")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from overworld import Overworld
from agent import Run, walk, cross


def one(seed, pressure=(0.0, 0.0), clock=60):
    w = Overworld(seed=seed, clock=clock, pressure=pressure, guide=False, pools=0, mouths=0); pit = next(f for f in w.feats if f[0] == "pit")
    def tick():
        for _ in range(3): w.step()
    r = Run(w, tick=tick); a = r.do("walk east", "past the pit", walk(1, until=lambda s, f: s.x > pit[2] + 15, budget=60))
    if a.got != "sheer drop": return "walk: " + a.got, 0.0, w, pit
    b = r.do("cross", "the far side", cross(1))
    for _ in range(120): w.step()
    got = b.got
    if w.life <= 0 or w.where() == "pit": got = "FELL (" + b.got + ")"
    elif b.hit and not w.x / 16 > pit[2]: got = "FALSE crossed"
    return got, b.seconds, w, pit


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 30; out = {}; secs = []
    for seed in range(n):
        got, t, w, pit = one(seed); out[got] = out.get(got, []) + [seed]
        if got == "crossed": secs.append(t)
    for k, v in sorted(out.items(), key=lambda kv: -len(kv[1])): print(f"{len(v):>4}  {k:<28} seeds {v[:12]}")
    if secs: print(f"a crossing takes {sorted(secs)[len(secs) // 2]:.1f} s (median), {max(secs):.1f} s at most")
