"""The player's label of 20 Dec (survey cards R1, R2): at the edge of a step down with something behind it, "keep holding the walk
key, after landing then jump". This walks that exact shape many times: a step down, G tiles of ground, then a deadly pit or a step up.
    drops.py [N=20]"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "limbs")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from world import SOLID, EMPTY
from overworld import Overworld
from agent import Run, walk, COUNT


def shape(seed, down, ground, after):
    """after: 'pit' (3 wide, deadly) or a step up of `after` tiles."""
    w = Overworld(seed=seed, pits=0, pools=0, mouths=0, guide=False, pressure=(0.0, 0.0)); a = w.spawn; y0 = int(w.tops[a]); edge = a + 30
    w.k[a - 5:a + 90, :y0] = EMPTY; w.k[a - 5:a + 90, y0:] = SOLID
    w.k[edge:a + 90, :y0 + down] = EMPTY; far = edge + ground
    if after == "pit": w.k[far:far + 3, y0 + down:y0 + down + 34] = EMPTY
    else: w.k[far:a + 90, y0 + down - after:] = SOLID
    w.lit(); return w, far


def one(seed, down, ground, after):
    w, far = shape(seed, down, ground, after)
    def tick():
        for _ in range(3): w.step()
    r = Run(w, tick=tick); row = r.do("walk east", "past it", walk(1, until=lambda s, f: s.x > far + 12, budget=40))
    for _ in range(120): w.step()                                              # two seconds with no key: a stop that slides over the edge is a fall
    fell = w.life <= 0 or w.y / 16 > w.tops[w.spawn] + down + 6
    return ("fell" if fell else row.got), COUNT["bumps"], row.seconds


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    print(f"{n} walks a row. A step down of 3, G tiles of ground, then the thing.\n{'after':>10}{'G':>4}{'past it':>9}{'stopped':>9}{'fell':>6}{'other':>7}{'bumps':>7}{'s':>6}")
    for after in ("pit", 2, 3):
        for g in (2, 3, 4, 5, 6, 8, 12):
            res = [one(s, 3, g, after) for s in range(n)]; got = [x[0] for x in res]; ok = [x for x in res if x[0] == "there"]
            print(f"{str(after) + (' up' if after != 'pit' else ''):>10}{g:>4}{got.count('there'):>9}{got.count('sheer drop'):>9}{got.count('fell'):>6}{n - got.count('there') - got.count('sheer drop') - got.count('fell'):>7}{sum(x[1] for x in res) / n:>7.1f}{(sorted(x[2] for x in ok)[len(ok) // 2] if ok else 0):>6.1f}")
