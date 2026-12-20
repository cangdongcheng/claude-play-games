"""core/enemy_test.py   The reading "enemy" by count, against my truth by eye (enemy_truth.json).

    enemy_test.py            score: tuning half (even moments) and held-out half (odd); writes readers_score.json["enemy"]
                             from the held-out half only
    enemy_test.py --show     one line per moment (truth -> read)

Measures (the task of 20 Dec night):
  (a) "is anything within 6 tiles": right or wrong on every scored moment
  (b) the side of the nearest thing within 10 tiles: on the moments whose nearest is at least 1 tile to one side
  (c) false alarms: moments with no enemy within 10 tiles where the reader says something within 10
Frames: the three pictures .1 s apart stored with the truth (film moments; the films are on E:)."""
import json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import enemy
TRUTH = os.path.join(HERE, "enemy_truth.json")


def tile_of(key): return (1280 / 120, 1280 / 120) if key.startswith("claude") else (1280 / 120, 16 * 720 / 1200)


def frames(key, folder):
    return list(np.load(os.path.join(folder, key + ".npz"))["a"])


def judge(truth, got):
    th = [((x * x + y * y) ** .5, x, y) for x, y in truth["things"]]; th.sort()
    a_t = any(d <= 6 for d, _, _ in th); a_g = any(e["tiles"] <= 6 for e in got)
    near = [t for t in th if t[0] <= 10]
    b = None
    if near and abs(near[0][1]) >= 1:
        side = "east" if near[0][1] > 0 else "west"
        g10 = [e for e in got if e["tiles"] <= 12]
        b = bool(g10) and g10[0]["side"] == side
    c = None
    if not near: c = any(e["tiles"] <= 10 for e in got)
    return a_t == a_g, b, c


def run(show=False):
    T = json.load(open(TRUTH)); folder = T["frames"]; keys = [k for k, v in T["moments"].items() if v["state"] in ("ok", "frozen")]
    halves = {"tune": keys[0::2], "held": keys[1::2]}; res = {}; ms = []
    for name, ks in halves.items():
        A = B = C = nb = nc = 0
        for k in ks:
            fr = frames(k, folder); t0 = time.perf_counter(); got = enemy.read(fr, tile_of(k)); ms.append((time.perf_counter() - t0) * 1000)
            a, b, c = judge(T["moments"][k], got); A += a
            if b is not None: B += b; nb += 1
            if c is not None: C += c; nc += 1
            if show:
                tr = T["moments"][k]["things"][:3]
                print(f"{name} {k:22s} a={'ok' if a else 'XX'} b={'-' if b is None else 'ok' if b else 'XX'} c={'-' if c is None else 'FA' if c else 'ok'}"
                      f"  truth {tr}  read {[(e['east'], e['up']) for e in got[:3]]}")
        res[name] = dict(a=(A, len(ks)), b=(B, nb), c=(C, nc))
    print(f"ms a tick (3 pictures, film size 1280 x 720): median {np.median(ms):.1f}, max {max(ms):.1f}")
    for n, r in res.items():
        print(f"{n}: (a) within 6 right {r['a'][0]} of {r['a'][1]};  (b) side of nearest {r['b'][0]} of {r['b'][1]};  "
              f"(c) false alarms {r['c'][0]} of {r['c'][1]} no-enemy moments")
    return res


if __name__ == "__main__":
    r = run("--show" in sys.argv)
    if "--write" in sys.argv:                      # the held-out half is the reader's score: the worse of (a) and (b), (c) as misses
        import readers
        h = r["held"]; good = min(h["a"][0] / h["a"][1], h["b"][0] / max(1, h["b"][1]))
        sc = readers.scores(); sc["enemy"] = (int(round(good * h["a"][1])), h["a"][1])
        json.dump({k: list(v) for k, v in sc.items()}, open(readers.SCORE, "w"), indent=1); print("written", sc["enemy"])
