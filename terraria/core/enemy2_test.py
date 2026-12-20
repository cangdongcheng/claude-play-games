"""core/enemy2_test.py   Both enemy readers on the player's own labels (play_labels.json). Offline only; player_09 is held out (never tuned on).

    enemy2_test.py run FILM [N]     read the moments (attacks within reach, quiet) of FILM -> enemy2_runs/FILM.json (N: a spread sample)
    enemy2_test.py sheet FILM       contact sheets of FILM's attacks, pointer (green), old reader (blue), bars (red) -> scratch folder
    enemy2_test.py score            the three numbers of each reader, per film, against the truth by eye (enemy2_eye.json) where there is one

Truth: an attack moment counts only if my eye saw a creature at the pointer's side (enemy2_eye.json: {film_t: "creature"|"world"|...});
then side = the pointer's side, within 6 = the pointer within 6 tiles. Quiet moments: no creature within 10 tiles (checked by eye on 20).
Readers: old = enemy.read on the 3 pictures .2, .1, 0 s before the press; new = enemy2.read on the pictures .1 and 0 s before the press,
and (after) on the picture .4 s after the press (a hit draws its bar)."""
import json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import play_labels as P, enemy, enemy2
RUNS = os.path.join(HERE, "enemy2_runs"); EYE = os.path.join(HERE, "enemy2_eye.json")
TILE = (1280 / 120, 16 * 720 / 1200)


def run(film, n=None, far=False, t0=0.0, t1=1e9, tag=""):
    """far: the attacks beyond reach (bow shots) between t0 and t1 instead (player_09's Eye fight, 560-680 s)."""
    allm = [m for m in json.load(open(P.OUT))["moments"] if m["film"] == film and t0 <= m["t"] <= t1 and
            ((m["kind"] == "attack" and m["far"]) if far else (m["kind"] == "quiet" or (m["kind"] == "attack" and not m["far"])))]
    if n and len(allm) > n:
        idx = np.linspace(0, len(allm) - 1, n).astype(int); allm = [allm[i] for i in idx]
    fr = P.frames_at(film, [m["t"] for m in allm], before=(.2, .1, 0.0, -.4)); out = []; ms = []
    for m in allm:
        f = fr[m["t"]]
        if len(f) < 4: continue
        old = enemy.read(f[:3], TILE); t0 = time.perf_counter(); new = enemy2.read(f[1:3], TILE); ms.append((time.perf_counter() - t0) * 1000)
        after = enemy2.read(f[3:4], TILE)
        out.append(dict(m, old=[(e["east"], e["up"]) for e in old[:4]], new=[(e["east"], e["up"]) for e in new[:4]], after=[(e["east"], e["up"]) for e in after[:4]]))
    os.makedirs(RUNS, exist_ok=True); json.dump(out, open(os.path.join(RUNS, film + tag + ".json"), "w"))
    print(film, len(out), "moments; bars ms median %.1f (film size)" % np.median(ms))


def sheet(film, kind="attack", when=0.4):
    from PIL import Image, ImageDraw
    rows = [r for r in json.load(open(os.path.join(RUNS, film + ".json"))) if r["kind"] == kind]
    fr = P.frames_at(film, [r["t"] for r in rows], before=(-when,)); paths = []
    for k in range(0, len(rows), 4):
        W, H = 768, 480; S = Image.new("RGB", (2 * W, 2 * H))
        for j, r in enumerate(rows[k:k + 4]):
            a = (np.sqrt(fr[r["t"]][0] / 255.0) * 255).astype(np.uint8); im = P.mark(a, r["cursor"]); d = ImageDraw.Draw(im)
            for pts, col in ((r["old"], (0, 128, 255)), (r["after"], (255, 0, 0))):
                for e, u in pts:
                    x, y = 640 + e * TILE[0], 360 - u * TILE[1]; d.rectangle([x - 8, y - 8, x + 8, y + 8], outline=col, width=2)
            im = im.crop((256, 120, 1024, 600)); ImageDraw.Draw(im).text((4, 4), f"#{k + j} t={r['t']}", fill=(255, 0, 255))
            S.paste(im, ((j % 2) * W, (j // 2) * H))
        p = os.path.join(P.SCRATCH, f"{film}_{kind}_{k // 4:02d}.png"); S.save(p); paths.append(p)
    print("\n".join(paths))


def judge(r, pts, truth):
    near = [(e * e + u * u) ** .5 for e, u in pts]
    if truth == "quiet": return None, None, any(d <= 10 for d in near)
    c = r["cursor"]; w6 = (c[0] ** 2 + c[1] ** 2) ** .5 <= 6
    a = None if r.get("far") else w6 == any(d <= 6 for d in near)        # a bow shot says the side, not the distance
    g = [p for p, d in zip(pts, near) if d <= (25 if r.get("far") else 12)]
    b = bool(g) and ((g[0][0] >= 0) == (c[0] >= 0)) if abs(c[0]) >= 1 else None
    return a, b, None


def score(films=None):
    eye = json.load(open(EYE)) if os.path.exists(EYE) else {}; res = {}
    for film in films or [f for f in P.FILMS if os.path.exists(os.path.join(RUNS, f + ".json"))]:
        rows = json.load(open(os.path.join(RUNS, film + ".json"))); R = {}
        for name in ("old", "new", "after"):
            A = B = C = na = nb = nc = 0
            for r in rows:
                key = f"{r['film']}_{r['t']}"
                truth = "quiet" if r["kind"] == "quiet" and eye.get(key, "quiet") == "quiet" else eye.get(key) if r["kind"] == "attack" else None
                if truth not in ("creature", "quiet"): continue
                a, b, c = judge(r, r[name], truth)
                if a is not None: A += a; na += 1
                if b is not None: B += b; nb += 1
                if c is not None: C += c; nc += 1
            R[name] = dict(within6=(A, na), side=(B, nb), false_alarms=(C, nc))
        res[film] = R
        for n, v in R.items(): print(f"{film} {n:6s} within 6: {v['within6'][0]} of {v['within6'][1]};  side: {v['side'][0]} of {v['side'][1]};  false alarms: {v['false_alarms'][0]} of {v['false_alarms'][1]} quiet")
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "run": run(a[1], int(a[2]) if len(a) > 2 else None)
    elif a[0] == "runfar": run(a[1], None, True, float(a[2]), float(a[3]), "_far")
    elif a[0] == "sheet": sheet(a[1], *(a[2:3] or ["attack"]))
    else: score()
