"""variants.py N FIRST NAME=ENV[,ENV] ...   the same practice caves (Claude Two: 100 life, 15 torches, no rope, foes 6, 5 min) under several switches.
Example: variants.py 48 9400 old=OLD_DROP=1,OLD_EYES=1,GEAR=hook new=   Reports deaths by cause, falls, hearts, land."""
import os, sys, collections, subprocess, json, time
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
CODE = r'''
import json, os, sys, exam, body, skills
seed = int(sys.argv[1]); w, put = exam.world(seed, os.environ.get("KIND", "made"), 6); w.life = w.full = 100; w.torches, w.ropes = (50, 100) if os.environ.get("KIT") == "player" else (15, 0)      # KIT=player: what the player has on the training page
b = body.Body(exam.Practice(w), exam.Book())
try: end = str(b.run(skills.hearts(b, int(os.environ.get("SECS", 300)), want=min(2, put)), int(os.environ.get("SECS", 300)) + 30))
except Exception as e: end = "CRASH " + repr(e)[:80]
print(json.dumps(dict(end=end, dead=w.dead, got=w.got, deepest=round(max(h for h in [w.y / 16] + [w.top / 16]) ),  falls=sum(1 for h in w.hurt if h[1] == "fall"), fall_harm=round(sum(h[2] for h in w.hurt if h[1] == "fall")), land=int((b.atlas.lit > 0).sum()))))
'''
def one(job):
    seed, env = job; e = dict(os.environ, LIMBS="practice", **env)
    r = subprocess.run([sys.executable, "-X", "utf8", "-c", CODE, str(seed)], cwd=HERE, env=e, capture_output=True, text=True, timeout=900)
    try: return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: return dict(end="CRASH " + r.stderr[-200:], dead=None, got=0, falls=0, fall_harm=0, land=0)
if __name__ == "__main__":
    n, first = int(sys.argv[1]), int(sys.argv[2]); t = time.time()
    for arg in sys.argv[3:]:
        name, _, spec = arg.partition("="); env = dict(x.split("=", 1) for x in spec.split(",") if x)
        with ProcessPoolExecutor(10) as ex: r = list(ex.map(one, [(s, env) for s in range(first, first + n)]))
        dead = collections.Counter(x["dead"] for x in r if x["dead"]); ends = collections.Counter(x["end"].split(":")[0] + ":" + x["end"].split(":")[1][:12] if ":" in x["end"] else x["end"] for x in r)
        print(f"{name:5} died {sum(dead.values())}/{n} {dict(dead)}, falls {sum(x['falls'] for x in r)} (harm {sum(x['fall_harm'] for x in r)}), hearts {sum(x['got'] for x in r)}, "
              f"land {sum(x['land'] for x in r) // n}/cave, crashes {sum(x['end'].startswith('CRASH') for x in r)}, ends {dict(ends.most_common(4))}", flush=True)
    print("real", round(time.time() - t), "s")
