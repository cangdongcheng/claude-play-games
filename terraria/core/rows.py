"""Rows of the self-test side by side, four worlds at a time: day, and the night seen two ways (easy: every enemy on the surface
shows, as by day; hard: only what my light shows), with and without the torch in hand.
    rows.py [N=24]"""
import sys, os
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROWS = [("day", 60, True, True), ("night easy, sword only", None, True, False), ("night easy, torch", None, True, True), ("night hard, sword only", None, False, False), ("night hard, torch", None, False, True)]


def one(a):
    import selftest, agent
    from overworld import DAY
    name, clock, sight, torch, seed = a
    w, row, got = selftest.episode(seed, "pass+cross", DAY + 5 if clock is None else clock, sight=sight, torch=torch)
    return name, got, row.seconds, row.keys, row.life_lost, w.hits, dict(agent.COUNT)


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 24
    with Pool(4) as p: res = p.map(one, [r + (s,) for r in ROWS for s in range(n)])
    print(f"{n} worlds a row; walk east, cross pits carefully, to the cave.\n{'':24}{'in the cave':>12}{'stopped: pit':>13}{'fell in pit':>12}{'life low':>9}{'dead':>6}{'other':>7}{'false claim':>12} | {'s':>4}{'life lost':>10}{'hits':>6}{'over':>6}{'pools':>6}")
    for name, *_ in ROWS:
        r = [x for x in res if x[0] == name]; g = [x[1] for x in r]; p = lambda k: f"{g.count(k) / n:.0%}"
        other = n - sum(g.count(k) for k in ("there", "sheer drop", "fell in a pit", "life low", "dead", "FALSE there"))
        print(f"{name:24}{p('there'):>12}{p('sheer drop'):>13}{p('fell in a pit'):>12}{p('life low'):>9}{p('dead'):>6}{other / n:>7.0%}{p('FALSE there'):>12} | {sorted(x[2] for x in r)[n // 2]:>4.0f}{sum(x[4] for x in r) / n:>10.0f}{sum(x[5] for x in r) / n:>6.1f}{sum(x[6]['over'] for x in r) / n:>6.1f}{sum(x[6]['pools'] for x in r) / n:>6.1f}")
    others = sorted({x[1] for x in res} - {"there", "sheer drop", "fell in a pit", "life low", "dead", "FALSE there"})
    if others: print("other endings:", others)
