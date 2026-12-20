"""Rows for light (means.py): night easy and hard, by what I carry. rows_light.py [N=48]"""
import sys, os
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
KITS = [("nothing", []), ("torch", ["Torch"]), ("hands-free", ["Torch", "Mining Helmet"]), ("hands-free + flare", ["Torch", "Mining Helmet", "Flare Gun"])]
ROWS = [(f"night {n}, {k}", sight, own) for n, sight in (("easy", True), ("hard", False)) for k, own in KITS]


def one(a):
    import selftest
    from overworld import DAY
    name, sight, own, seed = a
    w, row, got = selftest.episode(seed, "pass+cross", DAY + 5, sight=sight, own=own)
    return name, got, row.seconds, row.life_lost, w.hits, [x[1:] for x in w.lamp.log]


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 48
    with Pool(4) as p: res = p.map(one, [r + (s,) for r in ROWS for s in range(n)])
    print(f"{n} worlds a row; night; walk east, cross pits, to the cave.\n{'':30}{'cave':>6}{'pit stop':>9}{'fell':>6}{'dead':>6}{'low':>5}{'other':>6} | {'s':>4}{'hits':>6}  means checked")
    for name, *_ in ROWS:
        r = [x for x in res if x[0] == name]; g = [x[1] for x in r]; p = lambda k: f"{g.count(k) / n:.0%}"
        other = n - sum(g.count(k) for k in ("there", "sheer drop", "fell in a pit", "dead", "life low"))
        logs = {}
        for x in r:
            for nm, v in x[5]: logs[nm + " " + v] = logs.get(nm + " " + v, 0) + 1
        print(f"{name:30}{p('there'):>6}{p('sheer drop'):>9}{p('fell in a pit'):>6}{p('dead'):>6}{p('life low'):>5}{other / n:>6.0%} | {sorted(x[2] for x in r)[n // 2]:>4.0f}{sum(x[4] for x in r) / n:>6.1f}  {logs}")
    print("other endings:", sorted({x[1] for x in res} - {"there", "sheer drop", "fell in a pit", "dead", "life low"}))
