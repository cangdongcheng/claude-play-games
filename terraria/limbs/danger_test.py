"""danger_test.py N FIRST [FOES]   old body (OLD_REFLEX=1) against new, on the same practice caves, set like Claude Two's evening:
100 life, dense foes (FOES spawn chances a minute, default 6), 5 minutes each. Counts deaths first, then hearts and land.
Practice may reject an idea, never approve it (experiments.md): the live game decides."""
import os, sys, time
from concurrent.futures import ProcessPoolExecutor


def one(job):
    seed, foes, old = job
    os.environ["NEW_REFLEX"] = "" if old else "1"
    import importlib, body, exam, skills
    importlib.reload(body); importlib.reload(skills); importlib.reload(exam)
    w, put = exam.world(seed, "true", foes)
    w.life = w.full = 100
    b = body.Body(exam.Practice(w), exam.Book())
    try:
        end = b.run(skills.hearts(b, 300, want=min(2, put)), 330)
    except Exception as e:
        end = "CRASH " + repr(e)[:200]
    return dict(seed=seed, dead=w.dead, got=w.got, t=w.tick / 60, seen=int((b.atlas.lit > 0).sum()), hurt=len(w.hurt), kills=w.kills, end=end)


if __name__ == "__main__":
    n, first = int(sys.argv[1]), int(sys.argv[2]); foes = float(sys.argv[3]) if len(sys.argv) > 3 else 6.0
    for old in (True, False):
        t = time.time()
        with ProcessPoolExecutor(12) as e:
            v = list(e.map(one, [(s, foes, old) for s in range(first, first + n)]))
        m = sum(q["t"] for q in v) / 60
        print(f"{'old' if old else 'new'}: died {sum(q['dead'] is not None for q in v)}/{n}, hits taken {sum(q['hurt'] for q in v)}, kills {sum(q['kills'] for q in v)}, "
              f"hearts {sum(q['got'] for q in v)}, minutes {m:.0f}, land per min {sum(q['seen'] for q in v) / m:.0f}, crashes {sum(q['end'].startswith('CRASH') for q in v)}, real {time.time() - t:.0f} s", flush=True)
