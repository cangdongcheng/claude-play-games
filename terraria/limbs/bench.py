"""bench.py run NAME N FIRST [ENV=V;ENV=V]   |   bench.py compare A B   |   bench.py show NAME
The deep-cave benchmark (the player, 18 Dec night: "we are building somewhat like a benchmark? then we need to check if its the benchmark
problem or our tuning problem, or design problem").

run: every cave of FIRST..FIRST+N-1 (deep caves, the player's kit, foes 6, 7 min), one process each; per cave: how it ended, the cause of death,
     falls and their harm, hearts, land seen, and the forward model's own numbers (prediction error, what it learned, gates, brakes).
     -> bench/NAME.json
compare: the same caves under two arms, cave by cave. Scores (19 Dec, after the first benchmark counted deaths only, and a body that gave up
     early "won" because it could not die): deaths and fall deaths per hour alive (exposure), hits per hour, crystals and land per cave;
     each difference with a 95 % interval from a paired bootstrap over caves. An interval that holds 0 is no difference. Run an A/A arm (a change too small to matter, e.g. PHYS=g=1.0001) to see how much
     two runs of the same body differ by chance alone: a difference smaller than that is no difference.
"""
import json, os, sys, subprocess, time, collections
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); BENCH = os.path.join(HERE, "bench"); os.makedirs(BENCH, exist_ok=True)
CODE = r'''
import json, os, sys, exam, body, skills
seed = int(sys.argv[1]); w, put = exam.world(seed, "deep", 6); w.life = w.full = 100; w.torches, w.ropes = dict(fresh=(15, 0), dark=(15, 100), norope=(50, 0)).get(os.environ.get("KIT"), (50, 100))   # dark, norope: split the fresh kit (19 Dec)
b = body.Body(exam.Practice(w), exam.Book()); first_fall = [None]
try: end = str(b.run(skills.hearts(b, 420, want=min(2, put)), 450))
except Exception as e: end = "CRASH " + repr(e)[:120]
f = b.fwd.report(); falls = [h for h in w.hurt if h[1] == "fall"]
print(json.dumps(dict(seed=seed, end=end, dead=w.dead, t=round(w.tick / 60), got=w.got, put=put, falls=len(falls), fall_harm=round(sum(h[2] for h in falls)),
    worst_fall=round(max([h[2] for h in falls], default=0)), hits=sum(1 for h in w.hurt if h[1] != "fall"), land=int((b.atlas.lit > 0).sum()),
    err05=f["err"].get(0.5, (None, None, 0)), err10=f["err"].get(1.0, (None, None, 0)), p=f["p"], gated=f["gated"], resets=f["resets"], maps=f["maps"], walls=f["walls"], n=f["n"],
    vetoes=getattr(b, "vetoes", 0), recovers=getattr(b, "recovers", 0), braced=getattr(b, "braced", 0)), default=float))
'''


def freeze(name):
    """The code as it is when the arm starts: every cave of an arm runs the same body, whatever I edit meanwhile (19 Dec: edits leaked into arm m_up)."""
    import shutil, glob
    d = os.path.join(BENCH, "code", name); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    for f in glob.glob(os.path.join(HERE, "*.py")) + glob.glob(os.path.join(HERE, "*.txt")) + glob.glob(os.path.join(HERE, "*.json")): shutil.copy2(f, d)
    return d


def one(job):
    seed, env, code = job if len(job) == 3 else (*job, HERE); e = dict(os.environ, LIMBS="practice", **env)
    r = subprocess.run([sys.executable, "-X", "utf8", "-c", CODE, str(seed)], cwd=code, env=e, capture_output=True, text=True, timeout=1500)
    try: return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: return dict(seed=seed, end="CRASH " + r.stderr[-300:], dead=None)


def load(name): return {r["seed"]: r for r in json.load(open(os.path.join(BENCH, name + ".json")))}


def rate(key, per):
    """events per hour alive (or per cave): a ratio over all caves, not a mean of ratios."""
    def f(rs):
        hours = sum(max(r.get("t", 0), 1) for r in rs) / 3600
        return sum(key(r) for r in rs) / (hours if per == "hour" else len(rs))
    return f


METRICS = {"deaths per hour": rate(lambda r: bool(r.get("dead")), "hour"), "fall deaths per hour": rate(lambda r: r.get("dead") == "fall", "hour"),
           "hits per hour": rate(lambda r: r.get("hits", 0), "hour"), "crystals per cave": rate(lambda r: r.get("got", 0), "cave"),
           "land per cave": rate(lambda r: r.get("land", 0) / 1000, "cave"), "minutes per cave": rate(lambda r: r.get("t", 0) / 60, "cave")}


def paired(A, B, f, n=2000, seed=0):
    import numpy as np
    g = np.random.default_rng(seed); k = len(A); d = []
    for _ in range(n):
        i = g.integers(0, k, k); d.append(f([B[j] for j in i]) - f([A[j] for j in i]))
    return f(B) - f(A), float(np.quantile(d, .025)), float(np.quantile(d, .975))


def summary(rs):
    rs = list(rs); dead = collections.Counter(r["dead"] for r in rs if r.get("dead"))
    return (f"died {sum(dead.values())}/{len(rs)} {dict(dead)}, falls {sum(r.get('falls', 0) for r in rs)} (harm {sum(r.get('fall_harm', 0) for r in rs)}), "
            f"hearts {sum(r.get('got', 0) for r in rs)}, land {sum(r.get('land', 0) for r in rs) // max(1, len(rs))}/cave, crashes {sum(r['end'].startswith('CRASH') for r in rs)}")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "run":
        name, n, first = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); env = {}
        for part in (sys.argv[5] if len(sys.argv) > 5 else "").split(";"):
            if part: k, _, v = part.partition("="); env[k] = v
        t = time.time(); code = os.path.join(BENCH, "code", sys.argv[6]) if len(sys.argv) > 6 else freeze(name)      # a sixth word: the snapshot every arm of a set shares
        with ProcessPoolExecutor(10) as ex: rs = list(ex.map(one, [(s, env, code) for s in range(first, first + n)]))
        json.dump(dict(env=env, runs=rs) if False else rs, open(os.path.join(BENCH, name + ".json"), "w"), indent=0)
        print(name, env, summary(rs), f"({round(time.time() - t)} s)")
    elif cmd == "freeze":
        print(freeze(sys.argv[2]))
    elif cmd == "compare":
        a, b = load(sys.argv[2]), load(sys.argv[3]); both = sorted(set(a) & set(b))
        print(sys.argv[2], summary(a[s] for s in both)); print(sys.argv[3], summary(b[s] for s in both))
        flip = collections.Counter((bool(a[s]["dead"]), bool(b[s]["dead"])) for s in both)
        print(f"caves where the outcome differs: died only in {sys.argv[2]} {flip[(True, False)]}, only in {sys.argv[3]} {flip[(False, True)]}, both {flip[(True, True)]}, neither {flip[(False, False)]}")
        for name, f in METRICS.items():
            d, lo, hi = paired([a[s] for s in both], [b[s] for s in both], f)
            print(f"  {name:22} {f([a[s] for s in both]):8.2f} -> {f([b[s] for s in both]):8.2f}   change {d:+8.2f}  [{lo:+.2f}, {hi:+.2f}]{'' if lo <= 0 <= hi else '  *'}")
    elif cmd == "show":
        for r in sorted(load(sys.argv[2]).values(), key=lambda r: r["seed"]): print(r)
