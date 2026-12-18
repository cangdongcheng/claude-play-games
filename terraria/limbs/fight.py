"""fight.py [N] [ENV ...]   a benchmark for fights alone (19 Dec, the player: "feel free to build new benchmarks also for new skills").
Small lit arenas, set enemies, the body standing with nothing else to do (a skill that only waits): the reflexes fight.
Per arena and arm: deaths, life lost, kills, seconds until the last enemy is dead. N tries per arena (noise differs per try).
Arms are switches, apart by ';', e.g.  fight.py 20 "MELEE=1;OLD_FIGHT=1" "MELEE=1" "MELEE=1;SWORD=short"
Practice may reject an idea, never approve it: the live game decides."""
import os, sys, json, subprocess, time
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
#            name           floor steps (column from, column to, rise)   enemies: (kind, tiles from me (+ right), tiles up)
ARENAS = {"one zombie":     ([], [("Z", 12, 0)]),
          "two sides":      ([], [("Z", 12, 0), ("Z", -11, 0)]),
          "three in a row": ([], [("Z", 10, 0), ("Z", 14, 0), ("Z", 19, 0)]),
          "zombie+crawler": ([], [("Z", 12, 0), ("C", 9, 0)]),
          "from a ledge":   ([(6, 40, 2)], [("Z", 12, 2)]),
          "two bats":       ([], [("B", 8, 5), ("B", -9, 4)]),
          "crawler pair":   ([], [("C", 7, 0), ("C", -8, 0)])}

CODE = r'''
import sys, json, numpy as np
import exam, body, skills, world
from world import *
name, seed = sys.argv[1], int(sys.argv[2]); steps, foes = json.loads(sys.argv[3])
k = np.full((120, 60), EMPTY, np.int8); k[:, 40:] = SOLID; k[:2] = k[-2:] = SOLID; k[:, :2] = SOLID
for a, b, rise in steps: k[60 + a:60 + b, 40 - rise:40] = SOLID
w = World(k, np.zeros(k.shape, bool), (60, 40), seed, 0, sky=60); w.life = w.full = 100; w.torches, w.ropes = 50, 100
for kind, dx, up in foes:
    c = 60 + dx; r = 40 - up
    w.foes.append(dict(x=c * 16 + 8.0, y=r * 16.0, vx=0.0, vy=0.0, bat=kind == "B", walk=kind == "Z", life=20 if kind == "B" else 50 if kind == "Z" else 45, rest=int(w.rnd.integers(0, 40)), stun=0))
n0 = len(w.foes); b = body.Body(exam.Practice(w), exam.Book()); clear = None
def watch():
    global clear
    if clear is None and not w.foes: clear = w.tick / 60
step = w.step
def st(): step(); watch()
w.step = st
try: b.run(skills.wait(25), 26)
except Exception as e: print(json.dumps(dict(crash=repr(e)[:200]))); raise SystemExit
print(json.dumps(dict(dead=w.dead is not None, lost=round(100 - max(0, w.life)), kills=w.kills, of=n0, clear=clear, hits=len(w.hurt))))
'''


def one(job):
    name, seed, env = job; e = dict(os.environ, LIMBS="practice", **env)
    r = subprocess.run([sys.executable, "-X", "utf8", "-c", CODE, name, str(seed), json.dumps(ARENAS[name])], cwd=HERE, env=e, capture_output=True, text=True, timeout=600)
    try: return name, json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: return name, dict(crash=r.stderr[-300:])


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 20; arms = sys.argv[2:] or ["MELEE=1"]; out = {}
    for arm in arms:
        env = dict(p.split("=", 1) for p in arm.split(";") if p); t = time.time()
        with ProcessPoolExecutor(10) as ex: rs = list(ex.map(one, [(a, 9000 + i, env) for a in ARENAS for i in range(n)]))
        out[arm] = rs; print(f"== {arm}  ({round(time.time() - t)} s)")
        for a in ARENAS:
            got = [r for nm, r in rs if nm == a and "crash" not in r]; bad = sum(1 for nm, r in rs if nm == a and "crash" in r)
            if not got: print(f"  {a:16} all crashed: {next(r for nm, r in rs if nm == a)}"); continue
            cl = [r["clear"] for r in got if r["clear"] is not None]
            print(f"  {a:16} died {sum(r['dead'] for r in got):2}/{len(got)}  life lost {sum(r['lost'] for r in got) / len(got):5.1f}  kills {sum(r['kills'] for r in got) / len(got):4.1f}/{got[0]['of']}"
                  f"  cleared {len(cl):2}/{len(got)} in {sum(cl) / max(1, len(cl)):4.1f} s" + (f"  crashes {bad}" if bad else ""))
    json.dump(out, open(os.path.join(HERE, "bench", "fight.json"), "w"))
