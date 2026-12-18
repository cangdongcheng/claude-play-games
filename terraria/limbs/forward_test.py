"""forward_test.py N FIRST NAME=ENV[,ENV] ...   How well does forward.py predict me, and does it learn a world whose legs differ?
Example: forward_test.py 10 7200 same= "heavy=PHYS=g=1.25,jump=.9" "nolearn=PHYS=g=1.25,jump=.9;FWD_NOLEARN=1"   (switches apart by ;)
Prints, per horizon (0.5 s, 1 s): mean error in tiles in the first and the last third of each run, and the numbers learned (1 = the game's)."""
import os, sys, json, subprocess, time
import numpy as np
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
CODE = r'''
import json, os, sys, exam, body, skills, forward
if os.environ.get("FWD_NOLEARN"): forward.MU = forward.MU_FAST = 0
seed = int(sys.argv[1]); w, put = exam.world(seed, os.environ.get("KIND", "deep"), 6, json.loads(os.environ.get("NOISE", "null"))); w.life = w.full = 100; w.torches, w.ropes = 50, 100
b = body.Body(exam.Practice(w), exam.Book())
try: end = str(b.run(skills.hearts(b, int(os.environ.get("SECS", 240)), want=min(2, put)), int(os.environ.get("SECS", 240)) + 30))
except Exception as e: end = "CRASH " + repr(e)[:120]
print(json.dumps(dict(end=end, dead=w.dead, fwd=b.fwd.report())))
'''
def one(job):
    seed, env = job; e = dict(os.environ, LIMBS="practice", **env)
    r = subprocess.run([sys.executable, "-X", "utf8", "-c", CODE, str(seed)], cwd=HERE, env=e, capture_output=True, text=True, timeout=1200)
    try: return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: return dict(end="CRASH " + r.stderr[-300:], dead=None, fwd=None)
if __name__ == "__main__":
    n, first = int(sys.argv[1]), int(sys.argv[2]); t = time.time()
    for arg in sys.argv[3:]:
        name, _, spec = arg.partition("=")
        env = {}
        for part in spec.split(";"):
            if part: k, _, v = part.partition("="); env[k] = v
        with ProcessPoolExecutor(10) as ex: r = list(ex.map(one, [(s, env) for s in range(first, first + n)]))
        ok = [x["fwd"] for x in r if x["fwd"]]; crash = [x["end"] for x in r if x["end"].startswith("CRASH")]
        line = f"{name:8} died {sum(1 for x in r if x['dead'])}/{n}"
        for h in ("0.5", "1.0"):
            e = [f["err"][h] for f in ok if h in f["err"]]
            if e: line += f" | {h}s: {np.mean([q[0] for q in e]):.2f} -> {np.mean([q[1] for q in e]):.2f} tiles ({sum(q[2] for q in e)} replays)"
        p = {k: round(float(np.median([f["p"][k] for f in ok])), 2) for k in ok[0]["p"]} if ok else {}
        print(line, "| learned", p, "| gated", sum(f["gated"] for f in ok), "resets", sum(f["resets"] for f in ok), "| crashes", len(crash), crash[:1], flush=True)
    print("real", round(time.time() - t), "s")
