"""One change, old against new, on the same caves.  compare.py VARIABLE N FIRST [KIND,KIND]  (VARIABLE=1 in the environment means the old way)"""
import collections, os, sys
from concurrent.futures import ProcessPoolExecutor


def f(job):
    import exam
    return exam.one((*job, 2.0, None, 600))


if __name__ == "__main__":
    name, n, first = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    for kind in (sys.argv[4].split(",") if len(sys.argv) > 4 else ("true thin", "true")):
        for old in ("1", ""):
            os.environ[name] = old
            with ProcessPoolExecutor(12) as e: v = list(e.map(f, [(s, kind) for s in range(first, first + n)]))
            m = sum(q["t"] for q in v) / 60; got = sum(q["got"] for q in v); z = [r for q in v for r in q["rows"] if r["skill"] == "bridge"]
            print(f"{kind:9} {'old' if old else 'new'} | hearts {got} seen {sum(q['met'] for q in v)} | {m:.0f} min | per 10 min {10 * got / m:.2f} | land per min {sum(q['seen'] for q in v) / m:.0f} | home {sum(q['home'] for q in v)} | died {sum(q['dead'] is not None for q in v)} | crash {sum(q['end'].startswith('CRASH') for q in v)} | bridges {len(z)}, done {sum(r['end'] == 'done' for r in z)}, {sum(r['s'] for r in z) / max(1, len(z)):.1f} s each", flush=True)
