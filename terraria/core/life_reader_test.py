"""core/life_reader_test.py   The life reader (heart_reader.py, through little_hands.life) against my truth by eye, and the shadow's counts.

    life_reader_test.py labels [--show]          old and new reader on the 220 labelled moments (life_truth.json); time per call
    life_reader_test.py shadow LOG [LOG ...]     from runs/shadow_*.jsonl: "hit" events, how many come back within 1 s / 3 s,
                                                 "dead" events against the deaths by eye (DEATHS): caught within 0.5 s, false
    life_reader_test.py sheet OUT.png            crops of the hearts at the named seconds with the old and new readings written on

The truth (life_truth.json, 21 Dec): 220 moments of player_10/11/12 (every second named in docs/player_run_2026-12-21/shadow.md,
each of the 8 deaths +0.4 s and -20 s, 60 of the old reader's "hit" events, 105 at random), hearts counted by eye on enlarged crops
with slot ticks, written down BEFORE heart_reader.py existed (and without the old reader's value shown). max = slots x 20,
life = (full hearts + the partial heart's size against a full one) x 20; None = hearts not shown (map, menu). Right = within 5 % of max.
No game, no key: frames come from the films on E:. player_04 is never opened."""
import json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE)
sys.path[:0] = [p for p in (HERE, UP, os.path.join(UP, "limbs")) if p not in sys.path]
FILMS = "E:/Claude Play Games/videos"
TRUTH = os.path.join(HERE, "life_truth.json")
HEARTS = (1225, 8, 1425, 54)
DEATHS = {"player_10": [634.27, 705.40, 923.90, 3157.53], "player_11": [700.83, 1168.60, 3594.40], "player_12": [1032.40],
          "claude_18": None, "claude_23": None}          # None: my films; their deaths are the ones the old shadow caught (kept)


def crop(a, box):
    H, W = a.shape[:2]; kx, ky = W / 1456, H / 819
    return a[max(0, int(box[1] * ky)):int(box[3] * ky), max(0, int(box[0] * kx)):int(box[2] * kx)]


def old_life(g):
    """The reader before 21 Dec (little_hands.hearts/life of 20 Dec), kept here only to score it."""
    g = g.astype(np.int16)
    heart = (g[..., 0] > 170) & (g[..., 1] < 80) & (g[..., 2] < 120) | (g[..., 0] > 35) & (g[..., 0] < 95) & (g[..., 1] < 20) & (g[..., 2] < 20)
    lit = (g[..., 0] > 170) & (g[..., 1] < 68) & (g[..., 2] < 120)
    def runs(v):
        i = np.flatnonzero(np.diff(np.r_[0, v.astype(np.int8), 0])); return list(zip(i[::2], i[1::2]))
    boxes = [(a, b, c, d) for a, b in runs(heart.any(1)) for c, d in runs(heart[a:b].any(0))]
    if not boxes: return None
    mh, mw = np.median([b - a for a, b, _, _ in boxes]), np.median([d - c for _, _, c, d in boxes])
    cells = [(int(lit[a:b, c:d].sum()), (b - a) * (d - c)) for a, b, c, d in boxes if b - a >= mh / 2 and d - c >= mw / 2]
    if not cells: return None
    ref = max(max(r for r, _ in cells), .25 * np.median([a for _, a in cells]))
    return 20.0 * sum(min(1.0, r / ref) for r, _ in cells), 20.0 * len(cells)


def new_life(g):
    import little_hands
    return little_hands.life(g)


def frames(items):
    """{(film, t): 1280 x 720 picture} for the items, film by film in time order."""
    import av
    out = {}
    for film in sorted({m["film"] for m in items}):
        assert "player_04" not in film
        c = av.open(f"{FILMS}/{film}.mkv"); s = c.streams.video[0]; s.thread_type = "AUTO"; it = None; cur = -1e9; last = None
        for t in sorted({m["t"] for m in items if m["film"] == film}):
            if it is None or t - cur > 20:
                c.seek(int(max(0, t - 2) / s.time_base), stream=s, backward=True); it = c.decode(s); cur = -1e9
            while cur < t - 1e-3:
                f = next(it)
                if f.time is None: continue
                cur = float(f.time); last = f
            out[(film, t)] = np.ascontiguousarray(last.to_ndarray(format="rgb24")[:, :1280])
        c.close()
    return out


def score(items, pics, reader, scale=1.0):
    from PIL import Image
    n = ok = wrong = unk = cov = cov_ok = maxok = 0; T = []; bad = []
    for m in items:
        a = pics[(m["film"], m["t"])]
        if scale != 1.0: a = np.asarray(Image.fromarray(a).resize((int(1280 * scale), int(720 * scale)), Image.BILINEAR))
        g = crop(a, HEARTS); t0 = time.perf_counter(); q = reader(g); T.append(time.perf_counter() - t0); n += 1
        if m["max"] is None:
            cov += 1; cov_ok += q is None
            if q is not None: wrong += 1; bad.append((m, q))
            continue
        if q is None: unk += 1; continue
        if abs(q[0] - m["life"]) <= .05 * m["max"]: ok += 1
        else: wrong += 1; bad.append((m, q))
        maxok += q[1] == m["max"]
    shown = n - cov
    return dict(n=n, shown=shown, within5=ok, max_right=maxok, unknown=unk, covered=cov, covered_unknown=cov_ok, wrong=wrong,
                ms_median=round(float(np.median(T)) * 1e3, 2), ms_max=round(float(np.max(T)) * 1e3, 2)), bad


def labels(show=False):
    items = json.load(open(TRUTH)); pics = frames(items)
    for scale, tag in ((1.0, "film 1280 x 720"), (1.5, "live size 1920 x 1080 (film scaled up)")):
        for name, r in (("old", old_life), ("new", new_life)):
            s, bad = score(items, pics, r, scale)
            print(f"{tag:40s} {name}: within 5 % {s['within5']} of {s['shown']} ({s['within5'] / s['shown']:.1%}), max right {s['max_right']}, "
                  f"unknown {s['unknown']}, covered {s['covered']} (said unknown {s['covered_unknown']}), wrong numbers {s['wrong']} of {s['n']} "
                  f"({s['wrong'] / s['n']:.1%}); per call median {s['ms_median']} ms, max {s['ms_max']} ms")
            if show:
                for m, q in bad: print(f"    {m['film']} {m['t']:8.2f} {m['why']:9s} truth {m['life']}/{m['max']}  read {q and (round(q[0]), q[1])}")


def shadow(paths):
    for p in paths:
        rows = [json.loads(l) for l in open(p, encoding="utf-8")]
        film = rows[0].get("film"); ticks = [r for r in rows if "life" in r and "t" in r]
        tt = np.array([r["t"] for r in ticks]); ll = [r["life"] for r in ticks]
        hits = [r for r in rows if r.get("ev") == "hit"]; known = back1 = back3 = 0
        for h in hits:
            try: a = float(h["seen"].split("life ")[1].split(" ->")[0])
            except Exception: continue
            known += 1
            i0 = np.searchsorted(tt, h["t"], side="right"); after = [(tt[i], ll[i]) for i in range(i0, min(len(tt), i0 + 40))]
            back1 += any(l is not None and l >= a - 1 and t <= h["t"] + 1.0 for t, l in after)
            back3 += any(l is not None and l >= a - 1 and t <= h["t"] + 3.0 for t, l in after)
        dead = [r["t"] for r in rows if r.get("ev") == "dead"]; D = DEATHS.get(film)
        line = f"{film}: hit events {len(hits)}, with a life before {known}, back within 1 s {back1}, within 3 s {back3}; dead events {len(dead)}"
        if D:
            caught = [d for d in D if any(d - .05 <= x <= d + .5 for x in dead)]
            false = [x for x in dead if not any(d - .05 <= x <= d + 15 for d in D)]
            line += f"; deaths caught within 0.5 s {len(caught)} of {len(D)}; false {len(false)} {false}"
        else:
            line += f" at {dead}"
        print(line)


def sheet(out):
    """The hearts at the named seconds (and a few deaths), 3 x enlarged, with truth, old and new readings written on."""
    from PIL import Image, ImageDraw
    items = [m for m in json.load(open(TRUTH)) if m["why"] in ("named", "death")]; pics = frames(items); tiles = []
    for m in items:
        a = pics[(m["film"], m["t"])]; g = crop(a, HEARTS); o, n = old_life(g), new_life(g)
        im = Image.fromarray(a[0:52, 1060:1262]).resize((202 * 3, 52 * 3), Image.NEAREST)
        T = Image.new("RGB", (im.width, im.height + 18), (30, 30, 30)); T.paste(im, (0, 0)); d = ImageDraw.Draw(T)
        tr = "hidden" if m["max"] is None else f"{m['life']:.0f}/{m['max']:.0f}"
        d.text((4, im.height + 3), f"{m['film'][-2:]} {m['t']:.1f}s  eye {tr}  old {o and f'{o[0]:.0f}/{o[1]:.0f}'}  new {n and f'{n[0]:.0f}/{n[1]:.0f}'}",
               fill=(255, 255, 255)); tiles.append(T)
    W, H = tiles[0].size; cols = 3; S = Image.new("RGB", (W * cols, H * ((len(tiles) + cols - 1) // cols)))
    for i, t in enumerate(tiles): S.paste(t, ((i % cols) * W, (i // cols) * H))
    S.save(out); print(out, len(tiles))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["labels"]: labels("--show" in a)
    elif a[:1] == ["shadow"]: shadow(a[1:])
    elif a[:1] == ["sheet"]: sheet(a[1])
    else: print(__doc__)
