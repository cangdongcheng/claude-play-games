"""The final test: the body as it is now, once, on the land of a world nobody has played. Only totals come out, and every use is written into docs/test_sets.md.
final.py "WHY"    (e.g. "body of 18 December")"""
import datetime, os, sys
from concurrent.futures import ProcessPoolExecutor
os.environ["FINAL"] = "1"


def f(job):
    import exam
    return exam.one((*job, 2.0, None, 600))


if __name__ == "__main__":
    lines = []
    for kind in ("true thin", "true"):
        with ProcessPoolExecutor(12) as e: v = list(e.map(f, [(s, kind) for s in range(96)]))
        m = sum(q["t"] for q in v) / 60; got = sum(q["got"] for q in v)
        lines.append(f"{'rare hearts' if 'thin' in kind else '4 hearts'}: 96 caves, a heart in {sum(q['got'] > 0 for q in v)}, hearts {got}, per 10 min {10 * got / m:.2f}, land per min {sum(q['seen'] for q in v) / m:.0f}, "
                     f"went home {sum(q['home'] for q in v)}, died {sum(q['dead'] is not None for q in v)}, crashed {sum(q['end'].startswith('CRASH') for q in v)}")
        print(lines[-1], flush=True)
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "test_sets.md")
    open(p, "a", encoding="utf8").write(f"\n- {datetime.datetime.now():%Y-%m-%d %H:%M}, {sys.argv[1] if len(sys.argv) > 1 else 'no reason given'}: " + "; ".join(lines) + "\n")
