"""replay_export.py   practice caves, old body vs new, recorded for terraria/web_replay/index.html (the player watches them there).

    replay_export.py all [SEED,SEED,...] [FOES]      both bodies on each cave -> ../web_replay/runs.json
    replay_export.py one SEED FOES VARIANT OUT       one run (a child process: the body reads its switches on import)

What is recorded, 8 times a second: my place, life, the slot in hand, every creature where it truly is and whether my eyes had it,
what the body said, and the tiles and light that changed (a torch, a dug block). "old" = the body of commit 4afc0fd (before the evening
of 19 Dec), run from a copy of this folder; "new" = the body as it is now.
"""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "..", "web_replay", "runs.json")
SLOTS = {1: "sword", 2: "pick", 3: "torch", 4: "bow", 5: "rope", 7: "mirror", 9: "plank"}
VARIANTS = {"old": "4afc0fd", "new": None}               # the commit whose body.py runs (None: this folder as it is)


def one(seed, foes, variant, out):
    os.environ["MELEE"] = "1"; code = HERE
    if VARIANTS[variant]:
        import shutil, tempfile
        code = tempfile.mkdtemp(prefix="replay_" + variant + "_"); [shutil.copy(os.path.join(HERE, n), code) for n in os.listdir(HERE) if n.endswith(".py")]
        body = subprocess.run(["git", "show", VARIANTS[variant] + ":terraria/limbs/body.py"], cwd=HERE, capture_output=True, check=True).stdout
        open(os.path.join(code, "body.py"), "wb").write(body)
    sys.path[:0] = [code]; os.chdir(code)
    import numpy as np, exam, skills
    from body import Body, Book
    w, put = exam.world(seed, "made", foes); io = exam.Practice(w); frames = []; said = []; tick = [0]
    k0 = w.k.copy(); l0 = np.clip((w.light * 9).round(), 0, 9).astype(np.int8); prev = dict(k=k0.copy(), l=l0.copy(), lamps=0)
    sense = io.sense

    def S():
        s = sense(); tick[0] += 1
        if tick[0] % 3 == 0:
            k = w.k; l = np.clip((w.light * 9).round(), 0, 9).astype(np.int8)
            dk = np.argwhere(k != prev["k"]); dl = np.argwhere(l != prev["l"])
            seen = [(f[0], f[1]) for f in s.foes]
            fo = []
            for f in w.foes:
                fx, fy = f["x"] / 16, f["y"] / 16
                fo.append([round(fx, 2), round(fy, 2), "bat" if f["bat"] else "zombie" if f["walk"] else "crawler", int(any(abs(a - fx) < 1.2 and abs(b - fy) < 1.2 for a, b in seen))])
            frames.append(dict(t=round(s.t, 2), x=round(s.x, 2), y=round(s.y, 2), life=round(s.life), slot=SLOTS.get(s.slot, str(s.slot)), foes=fo,
                               say=said[:], dk=[[int(c), int(r), int(k[c, r])] for c, r in dk], dl=[[int(c), int(r), int(l[c, r])] for c, r in dl]))
            said.clear(); prev["k"] = k.copy(); prev["l"] = l
        return s
    io.sense = S
    b = Body(io, Book(), lambda *a: said.append(" ".join(map(str, a))))
    try:
        end = b.run(skills.hearts(b, 300, want=min(2, put)), 330)
    except Exception as e:
        end = "crash: " + repr(e)[:200]
    tiles = "".join("".join(str(int(v)) for v in k0[:, r]) for r in range(w.h))
    json.dump(dict(seed=seed, foes=foes, variant=variant, w=int(w.w), h=int(w.h), tiles=tiles, light="".join("".join(str(int(v)) for v in l0[:, r]) for r in range(w.h)),
                   end=end, dead=w.dead, hearts_got=int(w.got), frames=frames), open(out, "w"))


def all_runs(seeds, foes):
    tmp = os.path.join(os.environ.get("TEMP", "."), "replay_parts"); os.makedirs(tmp, exist_ok=True); jobs = []
    for s in seeds:
        for v in VARIANTS:
            out = os.path.join(tmp, f"{s}_{v}.json")
            jobs.append((subprocess.Popen([sys.executable, "-X", "utf8", os.path.abspath(__file__), "one", str(s), str(foes), v, out], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE), out))
    runs = []
    for p, out in jobs:
        err = p.communicate()[1]
        if p.returncode: print("failed:", out, err.decode()[-300:]); continue
        r = json.load(open(out)); runs.append(r); print(f"cave {r['seed']} {r['variant']:3}: {r['end']}, dead by {r['dead']}, {len(r['frames'])} frames")
    os.makedirs(os.path.dirname(OUT), exist_ok=True); json.dump(runs, open(OUT, "w"), separators=(",", ":")); print(OUT, os.path.getsize(OUT) // 1024, "KB")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["one"]: one(int(a[1]), float(a[2]), a[3], a[4])
    else: all_runs([int(x) for x in (a[1] if len(a) > 1 else "104,1,4").split(",")], float(a[2]) if len(a) > 2 else 20.0)
