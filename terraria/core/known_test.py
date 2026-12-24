"""core/known_test.py   Checks of known.py, offline: pictures, films and my saved looks; no game, no key.

    known_test.py selftest            the thing's picture pasted into made caves (several lights, tints, three scales) is found where it
                                      is; decoys and the interface's own part of the screen give nothing. Exit 1 on failure
    known_test.py film --set tune|held|all [--every S]
                                      the pass mark of "see_known" (knowledge/abilities.json, heart), as written: each located heart
                                      marked at least once in the 30 s before its pickup, within NEAR tiles of its traced place. Every
                                      mark that is NOT at a traced heart is cut out, numbered, for judging by eye. Exit 1 when the
                                      share or a missing heart fails the mark; false marks are judged by eye, never by this program
    known_test.py looks [N]           N of my own saved 1920 x 1080 looks: every mark cut out for the eye, and the seconds a look costs

Truth: knowledge/known/hearts.json (film, pickup second, places traced through the film: seconds and pixels). A picture = a key picture of
the film, about one a second. Sheets go to runs/known/ (never in git)."""
import glob, json, os, random, sys, time
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
import known
from scene import FILMS
OUT = os.path.join(HERE, "runs", "known"); TRUTH = os.path.join(HERE, "..", "knowledge", "known", "hearts.json")
BEFORE = 30.0                    # s before the pickup that count (the pass mark)
NEAR = 4.0                       # tiles from the traced place ("a few tiles": the traces of far hearts are +-3 tiles or worse)
STALE = 1.0                      # s from the nearest traced point beyond which the place is not known


# ---------------------------------------------------------------- made pictures
def cave(rng, W=1920, H=1080):
    """a picture of real tiles (stone, dirt) with open holes, before light: (rgb, open cells)"""
    import gamefiles
    a = np.zeros((H, W, 3), np.float32); sheets = [gamefiles.tile_sheet(t) for t in (0, 1)]; free = np.zeros((H // 16 + 1, W // 16 + 1), bool)
    for _ in range(14):
        r, c = rng.integers(8, free.shape[0] - 6), rng.integers(6, free.shape[1] - 14); free[r - 4:r + 5, c - 5:c + 13] = True
    for r in range(free.shape[0]):
        for c in range(free.shape[1]):
            s = sheets[int(rng.random() < .5)]; x, y = 18 * rng.integers(1, 4), 18
            t = s[y:y + 16, x:x + 16, :3] * (.35 if free[r, c] else 1.0); p = a[r * 16:r * 16 + 16, c * 16:c * 16 + 16]; p[:] = t[:p.shape[0], :p.shape[1]]
    return a, free


def paste(a, pic, x, y):
    p = a[y:y + pic.shape[0], x:x + pic.shape[1]]; al = pic[..., 3:] / 255.0; p[:] = p * (1 - al) + pic[..., :3]


def decoys(pics):
    """things that share the outline, the colours or the size, not the pattern"""
    import gamefiles
    p = pics[0]; flat = p.copy(); inside = p[..., 3] > 0; flat[inside, :3] = p[inside, :3].mean(0)
    rng = np.random.default_rng(5); mixed = p.copy(); mixed[inside, :3] = rng.permutation(p[inside, :3])
    chest = known.pictures(dict(tile=21, size=[2, 2], at=[0, 0])); pot = known.pictures(dict(tile=28, size=[2, 2], at=[0, 0]))
    return dict(silhouette=flat, shuffled=mixed, upside_down=p[::-1], chest=chest[0], pot=pot[0])


def selftest():
    rng = np.random.default_rng(24); bad = []; n = 0; seen = []
    lights = dict(full=(1, 1, 1), half=(.5, .5, .5), dim=(.2, .2, .2), dark=(.1, .1, .1), blue=(.25, .35, .9), red=(.9, .3, .25), green=(.3, .8, .3))
    scales = dict(look=(1920, 1080), film=(1280, 720), squeezed=(1280, 720))
    for name, e in known.things().items():
        pics = known.pictures(e)
        for scale, (w, h) in scales.items():
            full = (1920, 1200) if scale == "squeezed" else (1920, 1080); tile = (w * 16 / full[0], h * 16 / full[1])
            for k, (light, tint) in enumerate(lights.items()):
                for what in ("thing", "decoys"):
                    a, free = cave(rng, *full); spots = [(c, r) for r, c in zip(*np.where(free)) if 12 < r < free.shape[0] - 4 and 34 < c < free.shape[1] - 32]
                    put = [pics[int(rng.integers(len(pics)))]] if what == "thing" else list(decoys(pics).values()); at = []
                    for pic in put:
                        for _ in range(200):
                            c, r = spots[int(rng.integers(len(spots)))]; x, y = c * 16 + int(rng.integers(16)), r * 16 + int(rng.integers(16))
                            if all(abs(x - q) + abs(y - v) > 80 for q, v in at): break
                        paste(a, pic, x, y); at.append((x, y))
                    X = np.linspace(.85, 1.0, full[0], dtype=np.float32)[None, :, None]                 # light is never quite even
                    a = np.clip(a * X * np.array(tint, np.float32), 0, 255).astype(np.uint8)
                    if (w, h) != full: a = np.asarray(Image.fromarray(a).resize((w, h), Image.BOX))
                    got = known.find_known(a, [name], tile_px=tile); n += 1
                    if what == "decoys":
                        if got: bad.append(f"{name} {scale} {light}: decoy marked {got[0]}")
                        continue
                    x, y = at[0]; cx, cy = ((x + 16 - full[0] / 2) / 16, (y + 16 - full[1] / 2) / 16)
                    hit = [q for q in got if abs(q["dx"] - cx) < .6 and abs(q["dy"] - cy) < .6]
                    if len(got) != 1 or not hit: bad.append(f"{name} {scale} {light}: put at ({cx:+.1f}, {cy:+.1f}), got {got}")
                    else: seen.append(hit[0]["score"])
        a, _ = cave(rng); paste(a, pics[0], 1700, 20)                                                     # where the life row is drawn
        n += 1; got = known.find_known(np.clip(a, 0, 255).astype(np.uint8), [name])
        if got: bad.append(f"{name}: marked in the interface's own part of the screen {got[0]}")
    for b in bad: print("   FAILED", b)
    print(f"known selftest: {n - len(bad)} of {n} pictures right; lowest score of a pasted thing {min(seen, default=0):.2f}" + ("" if bad else ": ALL OK"))
    return not bad


# ---------------------------------------------------------------- films
def keys(film, spans, every=0.0):
    """(t, picture) of the film's key pictures inside the spans [(t0, t1)]"""
    import av
    assert film != "player_04"
    c = av.open(os.path.join(FILMS, film + ".mkv")); s = c.streams.video[0]; s.codec_context.skip_frame = "NONKEY"
    for t0, t1 in spans:
        c.seek(int(max(0, t0) / s.time_base), stream=s); last = -1e9
        for f in c.decode(s):
            t = float(f.pts * s.time_base)
            if t > t1: break
            if t < t0 or t - last < every: continue
            last = t; yield t, f.to_ndarray(format="rgb24")
    c.close()


def spans_of(hearts):
    out = []
    for a, b in sorted((h["end"] - BEFORE, h["end"]) for h in hearts):
        if out and a <= out[-1][1]: out[-1][1] = max(out[-1][1], b)
        else: out.append([a, b])
    return out


def place(h, t):
    """the traced pixel place at second t, or None where it is not known"""
    p = np.array(h["places"], float)
    if not len(p) or np.abs(p[:, 0] - t).min() > STALE: return None
    return float(np.interp(t, p[:, 0], p[:, 1])), float(np.interp(t, p[:, 0], p[:, 2]))


def sheet(cuts, name):
    """numbered cut-outs, brightened, 12 a row"""
    if not cuts: return None
    os.makedirs(OUT, exist_ok=True); s = Image.new("RGB", (12 * 130, -(-len(cuts) // 12) * 146))
    for i, (a, box, say) in enumerate(cuts):
        x, y = (box[0] + box[2]) // 2, (box[1] + box[3]) // 2; r = round(1.6 * (box[2] - box[0]))
        c = np.pad(a, ((r, r), (r, r), (0, 0)))[y:y + 2 * r, x:x + 2 * r].astype(np.float32); c = np.clip(c / max(40.0, np.percentile(c, 99)), 0, 1) ** .7 * 255
        s.paste(Image.fromarray(c.astype(np.uint8)).resize((126, 126), Image.NEAREST), (i % 12 * 130, i // 12 * 146 + 16)); ImageDraw.Draw(s).text((i % 12 * 130 + 2, i // 12 * 146 + 2), f"{i} {say}", fill=(255, 255, 0))
    p = os.path.join(OUT, name); s.save(p); return os.path.relpath(p, HERE)


def film(which, every=0.0):
    T = json.load(open(TRUTH, encoding="utf-8")); hearts = [dict(h, end=h["pickup"] or h["until"]) for h in T["hearts"] if which == "all" or h["set"] == which]
    n = 0; away = []; at = []; took = []
    for h in hearts: h.update(marks=[], pictures=0)
    for name in dict.fromkeys(h["film"] for h in hearts):
        mine = [h for h in hearts if h["film"] == name]; tile = T["films"][name]["tile_px"]
        for t, a in keys(name, spans_of(mine), every):
            q = time.perf_counter(); got = known.find_known(a, ["Life Crystal"], tile_px=tile); took.append(time.perf_counter() - q); n += 1
            now = [(h, place(h, t)) for h in mine if h["end"] - BEFORE <= t <= h["end"]]
            for h, p in now: h["pictures"] += p is not None and 0 <= p[0] < a.shape[1] and 0 <= p[1] < a.shape[0]
            for m in got:
                x, y = (m["box"][0] + m["box"][2]) / 2, (m["box"][1] + m["box"][3]) / 2
                near = [(np.hypot((x - p[0]) / tile[0], (y - p[1]) / tile[1]), h) for h, p in now if p]
                d, h = min(near, key=lambda v: v[0], default=(99, None))
                if d <= NEAR: h["marks"].append((t, m)); at.append((a, m["box"], f"{t:.0f} {m['score']:.2f}"))
                else: away.append((a, m["box"], f"{name[-2:]} {t:.0f} {m['score']:.2f}")); print(f"   away from every traced heart: #{len(away) - 1} {name} {t:.1f} s, box {m['box']}, score {m['score']:.2f}, brightness {m['bright']:.0f}")
    taken = [h for h in hearts if h["pickup"]]; ok = 0
    for h in hearts:
        m = h["marks"]; ok += bool(m) and bool(h["pickup"])
        far = max((np.hypot(q["dx"], q["dy"]) for _, q in m), default=0)
        print(f"   {h['film']} {'taken at' if h['pickup'] else 'seen until'} {h['end']:.0f} s: " + (f"marked in {len(m)} of {h['pictures']} pictures with its place on screen, first {h['end'] - m[0][0]:.0f} s before, farthest {far:.0f} tiles, best {max(q['score'] for _, q in m):.2f}, darkest {min(q['bright'] for _, q in m):.0f}" if m else f"NOT MARKED ({h['pictures']} pictures with its place on screen)"))
    share = ok / max(1, len(taken)); need = T["asked"].get(which)
    print(f"{which}: {ok} of {len(taken)} taken hearts marked at least once in the {BEFORE:.0f} s before ({share:.0%}); {n} pictures, median {np.median(took):.2f} s each" + (f"; the mark asks {need}" if need else ""))
    print(f"marks at traced hearts: {len(at)}, sheet {sheet(at, f'at_{which}.png')}\nmarks away from them: {len(away)} in {n} pictures, sheet {sheet(away, f'away_{which}.png')}: judge by eye (a real heart that was not traced is no false mark); the mark allows 1 false place per 200 looks")
    return share >= .9 if which != "held" else ok >= need


def looks(n):
    P = sorted(glob.glob(os.path.join(HERE, "runs", "*_look*.png"))); random.Random(7).shuffle(P); cuts = []; took = []
    for p in P:
        if len(took) >= n: break
        try: a = np.asarray(Image.open(p).convert("RGB"))
        except Exception: continue
        if a.shape != (1080, 1920, 3): continue
        q = time.perf_counter(); got = known.find_known(a); took.append(time.perf_counter() - q)
        for m in got: cuts.append((a, m["box"], f"{m['score']:.2f}")); print(f"   #{len(cuts) - 1} {os.path.basename(p)} {known.line(m)}")
    print(f"{len(took)} looks of 1920 x 1080: {len(cuts)} marks, sheet {sheet(cuts, 'looks.png')}; one look costs median {np.median(took):.2f} s, longest {max(took):.2f} s (the mark: at most 1.0)")
    return max(took) <= 1.0


if __name__ == "__main__":
    w = sys.argv[1:]
    if w[:1] == ["selftest"]: ok = selftest()
    elif w[:1] == ["film"] and "--set" in w and w[w.index("--set") + 1] in ("tune", "held", "all"):
        ok = film(w[w.index("--set") + 1], float(w[w.index("--every") + 1]) if "--every" in w else 0.0)
    elif w[:1] == ["looks"]: ok = looks(int(w[1]) if len(w) > 1 else 200)
    else: print(__doc__); sys.exit(2)
    sys.exit(0 if ok else 1)
