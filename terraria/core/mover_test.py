"""core/mover_test.py   The reading "mover" (core/mover.py) by count, against my truth by eye (mover_truth.json). Offline only.

    mover_test.py panels FILM T [T ...]     for each hit time T: the picture 3, 2, 1, 0 s before, brightened, a tile grid round my body
                                           (scratch folder), to write the truth by eye
    mover_test.py cache FILM                small grey pictures of the windows the score needs (before each hit; the calm stretches)
    mover_test.py score [FILM ...]          the marks: found at 1 s and 3 s (side right, within 3 tiles), false alarms a minute
    mover_test.py alarms FILM               the calm-stretch alarms as pictures (scratch), to check by eye that nothing was there
"""
import json, os, sys, tempfile, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
V = "E:/Claude Play Games/videos/"
SCR = os.path.join(tempfile.gettempdir(), "mover"); os.makedirs(SCR, exist_ok=True)
TRUTH = os.path.join(HERE, "mover_truth.json")
TILE = 1280 / 120                       # my films: 1280 x 720, a tile 10.67 px both ways


def frames_at(name, times, every=None):
    """{t: RGB frame} for the frames nearest each time (sorted), decoding forward from a seek before the first."""
    import av
    c = av.open(V + name + ".mkv"); s = c.streams.video[0]; s.thread_type = "AUTO"
    times = sorted(times); out = {}; k = 0
    c.seek(int(max(0, times[0] - 2) / s.time_base), stream=s, backward=True)
    prev = None
    for fr in c.decode(s):
        t = float(fr.pts * s.time_base)
        while k < len(times) and t >= times[k] - 1e-3:
            out[times[k]] = fr.to_ndarray(format="rgb24"); k += 1
        if k >= len(times): break
    return out


def grid(a, half_x=30, half_y=17, gamma=.5, mouse=None):
    """The middle of a film picture (my body in the middle), brightened, with a tick every tile and a line every 5 tiles."""
    H, W = a.shape[:2]; cx, cy = W / 2, H / 2
    x0, x1 = int(cx - half_x * TILE), int(cx + half_x * TILE); y0, y1 = int(cy - half_y * TILE), int(cy + half_y * TILE)
    b = (255 * (a[y0:y1, x0:x1].astype(np.float32) / 255) ** gamma).astype(np.uint8).copy()
    for k in range(-half_x, half_x + 1):
        x = int(round(cx + k * TILE)) - x0
        if 0 <= x < b.shape[1]:
            if k % 5 == 0: b[::4, x] = (0, 160, 255)
            b[:6, x] = (255, 255, 0); b[-6:, x] = (255, 255, 0)
    for k in range(-half_y, half_y + 1):
        y = int(round(cy - k * TILE)) - y0
        if 0 <= y < b.shape[0]:
            if k % 5 == 0: b[y, ::4] = (0, 160, 255)
            b[y, :6] = (255, 255, 0); b[y, -6:] = (255, 255, 0)
    if mouse is not None:
        px, py = int(cx + mouse[0] * W) - x0, int(cy + mouse[1] * H) - y0
        if 2 <= px < b.shape[1] - 2 and 2 <= py < b.shape[0] - 2: b[py - 2:py + 3, px - 2:px + 3] = (255, 0, 255)
    return b


_gt = {}


def game_time(name):
    """(film times of every frame, game times): a gap in the film (> GAP s without a frame) is the game not running (parked or
    frozen while I think: the recorder keeps no frame then), so it counts as one frame of game time."""
    if name not in _gt:
        import av
        c = av.open(V + name + ".mkv"); s = c.streams.video[0]
        ts = np.array(sorted(float(p.pts * s.time_base) for p in c.demux(s) if p.pts is not None))
        _gt[name] = (ts, np.concatenate([[0], np.cumsum(np.minimum(np.diff(ts), GAP))]))
    return _gt[name]


GAP = .2


def film_before(name, t, b):
    """Film time of the frame b s of GAME time before film time t."""
    ts, g = game_time(name); i = min(np.searchsorted(ts, t - 1e-3), len(ts) - 1)
    return float(ts[max(0, np.searchsorted(g, g[i] - b - 1e-6))])


def keylog(name):
    rows = [json.loads(l) for l in open(V + name + ".jsonl", encoding="utf-8")]
    return np.array([r["t"] for r in rows]), rows


def mouse_at(T, rows, t):
    i = int(np.clip(np.searchsorted(T, t) - 1, 0, len(T) - 1)); return rows[i]["mouse"] or [0, 0], rows[i]["keys"]


def panels(name, hits, back=(3, 2, 1, 0), scale=1.0):
    from PIL import Image, ImageDraw
    T, rows = keylog(name)
    for h in hits:
        want = [round(film_before(name, h, b), 3) for b in back]; fr = frames_at(name, want); tiles = []
        for b, t in zip(back, want):
            m, keys = mouse_at(T, rows, t)
            g = Image.fromarray(grid(fr[t], mouse=m)); d = ImageDraw.Draw(g)
            d.text((8, 8), f"{name} {t:.2f}s  (hit-{b}s) keys {','.join(keys)}", fill=(255, 255, 255))
            tiles.append(g)
        w, hh = tiles[0].size; out = Image.new("RGB", (2 * w, 2 * hh))
        for k, g in enumerate(tiles): out.paste(g, ((k % 2) * w, (k // 2) * hh))
        if scale != 1: out = out.resize((int(out.width * scale), int(out.height * scale)))
        p = os.path.join(SCR, f"{name}_{h:.2f}.png"); out.save(p); print(p)


CALM = {"claude_61": [(720, 791), (813, 1160), (1183, 1271), (1291, 1700)],      # no hit within 10 s, in the game (sheet by eye)
        "claude_62": [(45, 715)],
        "claude_59": [(500, 1370)]}                                                # held out: a calm stretch of the day film
CACHE = os.path.join(SCR, "cache"); os.makedirs(CACHE, exist_ok=True)


def windows(name):
    T = json.load(open(TRUTH)); hits = [h["t"] for part in ("tune", "held") for h in T[part].get(name, [])]
    return [(film_before(name, h, 4.4) - .05, h + .1, 1) for h in hits] + [(a, b, 2) for a, b in CALM.get(name, [])]


def cache(name):
    """Small grey pictures (mover.prep) of every frame in the hit windows and every 2nd frame in the calm windows."""
    import av, mover
    W = sorted(windows(name)); ts, smalls = [], []
    c = av.open(V + name + ".mkv"); s = c.streams.video[0]; s.thread_type = "AUTO"
    for a, b, every in W:
        c.seek(int(max(0, a - 1) / s.time_base), stream=s, backward=True); k = 0
        for fr in c.decode(s):
            t = float(fr.pts * s.time_base)
            if t < a: continue
            if t > b: break
            k += 1
            if (k - 1) % every: continue
            if ts and abs(t - ts[-1]) < 1e-3: continue
            ts.append(t); smalls.append(mover.prep(fr.to_ndarray(format="rgb24"), TILE))
        print(name, a, b, len(ts), flush=True)
    o = np.argsort(ts); ts = np.array(ts)[o]; smalls = np.array(smalls)[o]
    keep = np.concatenate([[True], np.diff(ts) > 1e-3]); ts, smalls = ts[keep], smalls[keep]
    np.save(os.path.join(CACHE, name + "_t.npy"), ts); np.save(os.path.join(CACHE, name + "_g.npy"), smalls)
    print(name, "cached", len(ts), smalls.shape)


_mem = {}


def load(name):
    if name not in _mem:
        T = np.load(os.path.join(CACHE, name + "_t.npy")); G = np.load(os.path.join(CACHE, name + "_g.npy"), mmap_mode="r")
        KT, rows = keylog(name); _mem[name] = (T, G, KT, rows)
    return _mem[name]


def read_at(name, t, hist=1.2, gap=.13, show=False):
    """The reading at film time t, the tracker fed the cached pictures of the last `hist` s about `gap` s apart."""
    import mover
    T, G, KT, rows = load(name); tr = mover.Tracker(); v = None; last = -9; ms = []
    fts, gts = game_time(name); gT = np.interp(T, fts, gts)                # game time of each cached picture
    gt = float(np.interp(t, fts, gts))
    idx = np.nonzero((gT >= gt - hist - 1e-3) & (T <= t + 1e-3))[0]
    for i in idx:
        if gT[i] - last < gap - .02 and i != idx[-1]: continue
        last = gT[i]; m, keys = mouse_at(KT, rows, T[i])
        ptr = (m[0] * 1280 / TILE, -m[1] * 720 / TILE)
        t0 = time.perf_counter(); v = tr.update(np.asarray(G[i]), float(gT[i]), TILE / max(1, round(TILE / mover.STEP_TILE)), ptr, "use" in keys)
        ms.append((time.perf_counter() - t0) * 1000)
    return v, ms


def found(v, cands, tol=3.0):
    if v is None: return False
    for e, u in cands:
        d = (e * e + u * u) ** .5; sides = ("E", "W") if abs(e) < 1 else (("E",) if e > 0 else ("W",))
        for s in sides:
            x = v.get(s)
            if isinstance(x, dict) and abs(x["tiles"] - d) <= tol: return True
    return False


def score(part="tune", show=False, backs=("1", "3")):
    Tr = json.load(open(TRUTH))[part]; res = {b: [0, 0] for b in backs}; fro = {b: [0, 0] for b in backs}; ms = []
    for name, hits in Tr.items():
        for h in hits:
            row = []
            for b in backs:
                tru = h[b]; v, m = read_at(name, film_before(name, h["t"], float(b))); ms += m
                if isinstance(tru, str): row.append(f"{b}s {tru:5s} read {_short(v)}"); continue
                ok = found(v, tru); frozen = h.get("frozen") or (h.get("frozen_3_2") and b in ("3", "2"))
                (fro if frozen else res)[b][0] += ok; (fro if frozen else res)[b][1] += 1
                row.append(f"{b}s {'OK' if ok else 'XX'}{' (frozen)' if frozen else ''} truth {tru} read {_short(v)}")
            if show: print(f"{name} {h['t']:8.2f}  " + "  |  ".join(row))
    for b in backs: print(f"{part}: at {b} s found {res[b][0]} of {res[b][1]} visible" + (f"; frozen game {fro[b][0]} of {fro[b][1]}" if fro[b][1] else ""))
    if ms: print(f"ms a picture: median {np.median(ms):.1f}, p90 {np.percentile(ms, 90):.1f}")
    return res


def _short(v):
    if v is None: return "None"
    return " ".join(f"{s}:{x if isinstance(x, str) else str(x['tiles']) + '@' + str(x['east']) + ',' + str(x['up'])}" for s, x in v.items())


def calm(names, show=False, near=8.0, step=1.0):
    """False alarms on the calm stretches: a reading each `step` s; an alarm = a mover within `near` tiles on either side."""
    out = []; n = 0
    for name in names:
        for a, b in CALM.get(name, []):
            for t in np.arange(a + 1.4, b, step):
                v, _ = read_at(name, float(t)); n += 1
                al = [(s, x) for s, x in (v or {}).items() if isinstance(x, dict) and x["tiles"] <= near]
                if al: out.append((name, float(t), al))
                if show and al: print(name, round(float(t), 1), al)
    mins = n * step / 60
    print(f"calm {'+'.join(names)}: {n} readings over {mins:.1f} min, alarms {len(out)} = {len(out) / max(mins, 1e-9):.2f} a minute")
    return out, mins


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "panels": panels(sys.argv[2], [float(x) for x in sys.argv[3:]])
    elif what == "score":
        score(sys.argv[2] if len(sys.argv) > 2 else "tune", show="--show" in sys.argv)
    elif what == "calm":
        calm([a for a in sys.argv[2:] if not a.startswith("--")], show="--show" in sys.argv)
    elif what == "cache":
        for n in sys.argv[2:]: cache(n)
