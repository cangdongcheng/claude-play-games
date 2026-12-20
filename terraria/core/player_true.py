"""core/player_true.py   The body's movement at TRUE game speed, measured on the player's films (player_10..12). Offline only; reads films.

Why: world_calib.json's time numbers were fitted on my own films of 20 Dec, when my recorder slowed the game to about 0.68.
The player's films of 21 Dec ran at 0.94-0.96 (their *_ups.jsonl, the game's own counter). Never opens player_04.

How: the camera keeps the body in the middle of the picture, so the body's motion is the terrain's scroll between pictures, the other
way round. Each picture pair is matched by phase correlation (whitened cross-power spectrum, Hann window, sub-pixel by a parabola
through the peak) on the band round the body (rows 250-490, full width; the surface line by day), body blanked; each picture
against a reference picture renewed every 100 px (x) / 60 px (y) of travel, so sub-pixel errors do not add up picture by picture. 1 tile = 16 game px = 10.667 film px (1920x1080 ->
1280x720). Body displacement = -(terrain shift). Film time = the picture's pts (film seconds, = clock seconds since 'begin').
Times are raw film seconds; game speed beside them from the ups logs (speed = min(ups, 60)/60), never divided out.

    player_true.py extract FILM T0 T1          terrain position of every picture -> scratch/FILM_T0_T1.npz (player_10 0 900 and 900 1800: ~35 min each)
    player_true.py find FILM T0 T1             candidate runs, jumps, falls printed (for choosing and checking by eye)
    player_true.py measure                     the measurements on player_10 0-1800 s -> scratch/measure_raw.json (needs the npz, key log, film)
    player_true.py write                       scratch/measure_raw.json + game-speed notes -> player_true.json
    player_true.py sheet FILM T0 T1 [STEP]     pictures of a stretch -> scratch (for looking by eye)
    player_true.py selftest                    the measuring functions on made data (no film needed)
"""
import json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = "E:/Claude Play Games/videos"
SCRATCH = "C:/Users/CANG_DONGCHENG/AppData/Local/Temp/claude/s/458659044268/scratchpad/true"
OUT = os.path.join(HERE, "player_true.json")
PX_TILE = 1280 / 1920 * 16                     # 10.667 film px a tile
FILMS = ("player_10", "player_11", "player_12")
SIDE = {"left", "right"}


# ---------------------------------------------------------------- picture matching
_HANN = {}


def _hann(h, w):
    if (h, w) not in _HANN: _HANN[h, w] = np.outer(np.hanning(h), np.hanning(w)).astype(np.float32)
    return _HANN[h, w]


def prep(img, mask=None):
    """grey picture -> windowed, mean-free float spectrum input; mask (bool, True = blank) set to the mean first."""
    a = img.astype(np.float32)
    if mask is not None: a = a.copy(); a[mask] = a[~mask].mean() if (~mask).any() else 0
    a = a - a.mean()
    return np.fft.rfft2(a * _hann(*a.shape))


def _parab(c, i, n):
    """sub-pixel offset of the peak at index i along a 1-D slice c (wraps)."""
    l, m, r = c[(i - 1) % n], c[i], c[(i + 1) % n]
    d = l - 2 * m + r
    return 0.0 if d == 0 else .5 * (l - r) / d


def phase_shift(Fa, Fb, shape):
    """Spectra of picture a and b -> (dx, dy, peak): b(x, y) = a(x - dx, y - dy), i.e. the content moved by (dx, dy) px
    (x right, y down). peak = the normalised correlation peak (1 = perfect; under about .05 = no match)."""
    R = Fb * np.conj(Fa); R /= np.abs(R) + 1e-9
    c = np.fft.irfft2(R, s=shape)
    h, w = shape; i = int(np.argmax(c)); y, x = divmod(i, w)
    dy = y + _parab(c[:, x], y, h); dx = x + _parab(c[y, :], x, w)
    if dy > h / 2: dy -= h
    if dx > w / 2: dx -= w
    return float(dx), float(dy), float(c[y, x])


def regions(shape=(720, 1280)):
    """the two regions (slices into the 720x1280 grey picture) and their masks of UI and body."""
    H, W = shape
    A = (slice(250, 490), slice(0, W))
    mA = np.zeros((240, W), bool); mA[50:170, 590:690] = True           # the body (rows 300-420)
    B = (slice(0, H, 4), slice(0, W, 4))
    mB = np.zeros((H // 4, W // 4), bool)
    mB[:23, :130] = True; mB[:65, 265:] = True; mB[73:108, 145:175] = True   # hotbar+buffs, hearts+map+'enemies nearby', the body
    return (A, mA), (B, mB)


def extract(film, t0, t1, out=None, far=(100, 60), min_peak=.15):
    """terrain position of every picture against a REFERENCE picture (not the one before): summing picture-to-picture sub-pixel
    shifts drifts (a one-tile step split over two pictures summed to .97 tile; measured on the dig at 147-155 s, where reference
    matching gives 1.000 per tile). The reference is renewed when the shift passes `far` px (x, y) or the match peak falls under
    min_peak; then the new reference's position is the matched one (or, if that match was weak, the previous picture's position plus
    the picture-to-picture shift). Region A only (the band round the body). Saves t, ax, ay (per-picture differences of the
    position, film px, so track() gives the position), ap (peak), ref (1 = reference renewed here), lum."""
    import av
    c = av.open(os.path.join(DIR, film + ".mkv")); s = c.streams.video[0]; s.thread_type = "AUTO"
    c.seek(int(max(0, t0 - 1) * 1000), stream=s)
    (A, mA), _ = regions(); shape = (A[0].stop - A[0].start, 1280)
    rows = []; ref = None; prev = None; pos = np.zeros(2); n = 0
    for f in c.decode(s):
        t = float(f.time)
        if t < t0: continue
        if t > t1: break
        g = f.to_ndarray(format="gray"); F = prep(g[A], mA); renew = 0
        if ref is None: ref = (F, pos.copy()); rows.append((t, 0.0, 0.0, 1.0, 1, float(g.mean()))); prev = (F, pos.copy()); continue
        dx, dy, pk = phase_shift(ref[0], F, shape)
        if pk >= min_peak: new = ref[1] + (dx, dy)
        else:
            ddx, ddy, pk2 = phase_shift(prev[0], F, shape); new = prev[1] + (ddx, ddy); pk = min(pk, pk2); renew = 1
        if renew or abs(dx) > far[0] or abs(dy) > far[1]: ref = (F, new.copy()); renew = 1
        rows.append((t, new[0] - pos[0], new[1] - pos[1], pk, renew, float(g.mean()))); pos = new; prev = (F, new.copy()); n += 1
        if n % 3000 == 0: print(f"  {film} {t:.0f} s", flush=True)
    out = out or os.path.join(SCRATCH, f"{film}_{int(t0)}_{int(t1)}.npz")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    a = np.array(rows, float)
    np.savez_compressed(out, t=a[:, 0], ax=a[:, 1], ay=a[:, 2], ap=a[:, 3], ref=a[:, 4], lum=a[:, 5])
    print(f"{film} {t0}-{t1}: {len(a)} pictures -> {out}")


def sheet(film, t0, t1, step=.5):
    import av
    from PIL import Image
    c = av.open(os.path.join(DIR, film + ".mkv")); s = c.streams.video[0]
    c.seek(int(max(0, t0 - 1) * 1000), stream=s); nxt = t0; ims = []
    for f in c.decode(s):
        t = float(f.time)
        if t < nxt: continue
        if t > t1: break
        im = f.to_image().resize((640, 360)); ims.append((t, im)); nxt = t + step
    cols = 3; rws = math.ceil(len(ims) / cols)
    S = Image.new("RGB", (640 * cols, 360 * rws))
    from PIL import ImageDraw
    for k, (t, im) in enumerate(ims):
        d = ImageDraw.Draw(im); d.text((5, 340), f"{t:.2f}", fill=(255, 255, 0)); S.paste(im, (640 * (k % cols), 360 * (k // cols)))
    p = os.path.join(SCRATCH, f"sheet_{film}_{t0:.1f}_{t1:.1f}.png"); os.makedirs(SCRATCH, exist_ok=True); S.save(p); print(p)


HAPPY_AT = ("player_10", 100.0)                 # a picture with the sun-face buff (Happy!, sunflowers near) in buff slot 1
BUFF_BOX = (51, 70, 23, 40)                      # rows, cols of buff slot 1 on the film; slot k is 26 px further right


def ncc(a, b):
    a = a.astype(float) - a.mean(); b = b.astype(float) - b.mean(); d = math.sqrt((a * a).sum() * (b * b).sum())
    return float((a * b).sum() / d) if d > 0 else 0.0


def buff_icons(film, times, template=None):
    """for each time: the best normalised correlation (zero mean, unit variance: the icon is half transparent, so its brightness
    follows the sky) between the Happy! icon (template) and buff slots 1-3 (over about .6 = the icon is there; checked by eye)."""
    import av
    c = av.open(os.path.join(DIR, film + ".mkv")); s = c.streams.video[0]; r0, r1, c0, c1 = BUFF_BOX; out = []
    def grab(t):
        c.seek(int(max(0, t - .3) * 1000), stream=s, backward=True)
        for f in c.decode(s):
            if f.time >= t: return f.to_ndarray(format="rgb24").astype(np.int16)
    if template is None: template = grab(HAPPY_AT[1])[r0:r1, c0:c1].mean(2) if film == HAPPY_AT[0] else None
    for t in times:
        rgb = grab(t)
        if inventory_open(rgb): out.append(None); continue
        g = rgb.mean(2); out.append(round(max(ncc(g[r0:r1, c0 + 26 * k:c1 + 26 * k], template) for k in range(3)), 2))
    return out


def inventory_open(rgb):
    """the inventory grid is open (the buffs then sit elsewhere): over half of the band under the hotbar (rows 80-100, x 15-300) is
    the slots' dark blue (checked: 0.81-0.87 with it open at 445.5, 717.5, 727.7, 787.8 s; 0.00 at 100, 160, 655.9, 1144, 1213.6, 1475.6)."""
    g = rgb[80:100, 15:300]; R, G, B = g[..., 0], g[..., 1], g[..., 2]
    return float(((B >= 100) & (B <= 180) & (R < 75) & (G < 95) & (B - R > 50)).mean()) > .5


# ---------------------------------------------------------------- logs
def keylog(film):
    rows = [json.loads(l) for l in open(os.path.join(DIR, film + ".jsonl"), encoding="utf-8")]
    return np.array([r["t"] for r in rows]), [set(r["keys"]) for r in rows], np.array([r["mouse"] or [0, 0] for r in rows], float)


def speed_at(film, t, span=(0, 0)):
    """game speed over film seconds [t+span0, t+span1] from FILM_ups.jsonl: (median, n) or (None, 0). player_10: a 'front' row
    without 'ups' counts 61 (the old reader refused it; the brief)."""
    p = os.path.join(DIR, film + "_ups.jsonl")
    if not os.path.exists(p): return None, 0
    begin = json.load(open(os.path.join(DIR, film + ".json")))["begin"]
    a, b = begin + t + span[0] - .5, begin + t + span[1] + .5; v = []
    for l in open(p, encoding="utf8"):
        r = json.loads(l)
        if not (a <= r["t"] <= b): continue
        u = r.get("ups")
        if u is None and film == "player_10" and r.get("front"): u = 61
        if u is not None: v.append(min(u, 60) / 60)
    return (round(float(np.median(v)), 3), len(v)) if v else (None, 0)


def held(t, K, key, t0=None, t1=None):
    """(start, end) of each stretch where `key` (a name or a predicate on the key set) is held."""
    f = key if callable(key) else (lambda k: key in k)
    on = np.array([f(k) for k in K]); out = []; s = None
    for i, v in enumerate(on):
        if v and s is None: s = i
        if not v and s is not None: out.append((t[s], t[i])); s = None
    if s is not None: out.append((t[s], t[-1]))
    return [(a, b) for a, b in out if (t0 is None or a >= t0) and (t1 is None or b <= t1)]


# ---------------------------------------------------------------- measuring functions (pure, tested in selftest)
def track(t, dx, dy):
    """per-pair terrain shifts (px) -> body position in tiles (x east, y up) at each picture time; position 0 at the first."""
    return t, -np.cumsum(dx) / PX_TILE, np.cumsum(dy) / PX_TILE


def velocity(t, x, win=.2):
    """least-squares slope of x over +-win/2 s around each time (tiles/s)."""
    v = np.full(len(t), np.nan)
    for i in range(len(t)):
        m = np.abs(t - t[i]) <= win / 2 + 1e-9
        if m.sum() >= 3 and np.ptp(t[m]) > 0: v[i] = np.polyfit(t[m], x[m], 1)[0]
    return v


def run_stats(t, x, t_down, top_window=(1.0, None)):
    """a side key held from t_down (body still before): -> dict(full = speed in the plateau (median velocity from t_down+1 s to the
    end), t_move = first time |x - x(t_down)| > .25 tile, t_full = first time the .2 s velocity reaches 95 % of full)."""
    v = velocity(t, x)
    a = t_down + top_window[0]; b = top_window[1] if top_window[1] is not None else t[-1]
    pl = np.abs(v[(t >= a) & (t <= b)]); pl = pl[~np.isnan(pl)]
    if len(pl) < 5: return None
    full = float(np.median(pl))
    x0 = np.interp(t_down, t, x); after = t >= t_down
    mv = np.where(after & (np.abs(x - x0) > .25))[0]
    fu = np.where(after & (np.abs(v) >= .95 * full))[0]
    return dict(full=full, t_move=float(t[mv[0]] - t_down) if len(mv) else None, t_full=float(t[fu[0]] - t_down) if len(fu) else None)


def flat_speed(t, x, y, a, b, win=.5, flat=.2):
    """speed on flat ground inside [a, b]: least-squares slope of x over each `win` s window whose height range is under `flat`
    tiles -> (median |speed|, n windows, starts); windows step win/2."""
    out = []; s = a
    while s + win <= b + 1e-9:
        m = (t >= s) & (t <= s + win)
        if m.sum() >= 6 and np.ptp(y[m]) < flat: out.append((s, abs(float(np.polyfit(t[m], x[m], 1)[0]))))
        s += win / 2
    return (float(np.median([v for _, v in out])), len(out), [round(s_, 2) for s_, _ in out]) if out else (None, 0, [])


def start_stats(t, x, t_down, full, eps=.05):
    """from rest at t_down: (first movement = first |x - x0| > eps tiles, time to 95 % of `full` by a .2 s slope)."""
    v = velocity(t, x); x0 = np.interp(t_down, t, x); after = t >= t_down
    mv = np.where(after & (np.abs(x - x0) > eps))[0]; fu = np.where(after & (np.abs(v) >= .95 * full))[0]
    return (float(t[mv[0]] - t_down) if len(mv) else None, float(t[fu[0]] - t_down) if len(fu) else None)


def ramp_fit(t, x, t_down, full, upto=1.2):
    """x(t) after a side key at t_down, from rest: constant push from t_down + lag to `full` speed in `ramp` s, then steady (the
    simulation's model: legs answer `lag` s late, then a straight speed ramp). Least squares on [t_down - .2, t_down + upto] ->
    (lag, ramp, rms tiles)."""
    m = (t >= t_down - .2) & (t <= t_down + upto); tt = t[m] - t_down; xx = x[m] - np.interp(t_down, t, x); best = None
    for lag in np.arange(0, .4, .005):
        for ramp in np.arange(.1, 1.2, .005):
            tau = np.clip(tt - lag, 0, None); acc = full / ramp
            mod = np.where(tau < ramp, .5 * acc * tau ** 2, .5 * full * ramp + full * (tau - ramp))
            e = float(((mod - xx) ** 2).sum())
            if best is None or e < best[0]: best = (e, float(lag), float(ramp))
    return best[1], best[2], math.sqrt(best[0] / max(1, m.sum()))


def jump_stats(t, y, t_press):
    """a jump pressed at t_press from the ground: -> dict(height = top - start (tiles), air = time until back at the start height
    (tiles within .3) after the top, t_top)."""
    y0 = np.interp(t_press, t, y); m = t >= t_press
    tt, yy = t[m], y[m] - y0
    if len(tt) < 5: return None
    k = int(np.argmax(yy)); h = float(yy[k])
    back = np.where((np.arange(len(tt)) > k) & (yy <= .3))[0]
    if not len(back): return dict(height=h, air=None, t_top=float(tt[k] - t_press))
    j = back[0]; tl = float(np.interp(.3, [yy[j], yy[j - 1]], [tt[j], tt[j - 1]])) if yy[j - 1] != yy[j] else float(tt[j])
    return dict(height=h, air=tl - t_press, t_top=float(tt[k] - t_press))


def fall_stats(t, y, t_start):
    """a free fall from rest starting at t_start (y falls): -> dict(v05 = speed .4-.6 s in, v10 = .9-1.1 s in, vmax = top .2 s speed,
    d05 / d10 = tiles fallen after .5 / 1 s)."""
    v = -velocity(t, y, .2); y0 = np.interp(t_start, t, y)
    def vb(a, b):
        m = (t >= t_start + a) & (t <= t_start + b); q = v[m]; q = q[~np.isnan(q)]; return float(np.median(q)) if len(q) else None
    def d(s): return float(y0 - np.interp(t_start + s, t, y)) if t[-1] >= t_start + s else None
    m = t >= t_start; q = v[m]; q = q[~np.isnan(q)]
    return dict(v05=vb(.4, .6), v10=vb(.9, 1.1), vmax=float(np.max(q)) if len(q) else None, d05=d(.5), d10=d(1.0))


def fall_model(tau, g, vt):
    """tiles fallen tau s after leaving the ground from rest: gravity g t/s/s up to the terminal speed vt."""
    tau = np.clip(np.asarray(tau, float), 0, None); tc = vt / g
    return np.where(tau < tc, .5 * g * tau ** 2, .5 * g * tc ** 2 + vt * (tau - tc))


def fit_fall(t, y):
    """least squares of y(t) = y0 - fall_model(t - t0, g, vt) on a stretch that starts at rest: -> (t0, g, vt, rms tiles)."""
    best = None; y0 = float(np.median(y[:3]))
    for t0 in np.arange(t[0], t[-1] - .2, .01):
        for g in np.arange(20, 200, 5.0):
            V = np.arange(15, 50, .5)[:, None]
            r = ((y0 - fall_model(t - t0, g, V)) - y) ** 2; e = r.sum(1); k = int(np.argmin(e))
            if best is None or e[k] < best[0]: best = (float(e[k]), float(t0), float(g), float(V[k, 0]))
    return best[1], best[2], best[3], math.sqrt(best[0] / len(t))


def dig_rate(t, y, a, b):
    """straight dig down between a and b: (tiles sunk, seconds per tile row) from the body's height track (whole rows only:
    the sink is rounded to whole tiles, the time runs from the hold's start to the last whole-tile drop)."""
    m = (t >= a) & (t <= b); tt, yy = t[m], y[m] - np.interp(a, t, y)
    n = int(round(-float(yy.min())))
    if n < 1: return 0, None
    j = np.where(yy <= -(n - .5))[0][0]
    return n, float(tt[j] - a) / n


def swing_film(film, a, b):
    """the period of the held swing from the pictures round the body (speed_probe.period: changed-pixel centroid, autocorrelation)."""
    import av
    from speed_probe import period
    c = av.open(os.path.join(DIR, film + ".mkv")); s = c.streams.video[0]; c.seek(int(max(0, a - 1) * 1000), stream=s); T, F = [], []
    for f in c.decode(s):
        t = float(f.time)
        if t < a: continue
        if t > b: break
        g = f.to_ndarray(format="gray"); h, w = g.shape; r = 40                       # 80 px box: the body and the blade's arc
        T.append(t); F.append(g[h // 2 - r:h // 2 + r, w // 2 - r:w // 2 + r])
    return period(T, F)


def swing_period(times):
    """start times of successive swings -> (median period, n periods)."""
    d = np.diff(np.asarray(times, float)); return (float(np.median(d)), len(d)) if len(d) else (None, 0)


def summ(vals):
    v = [float(x) for x in vals if x is not None and not (isinstance(x, float) and math.isnan(x))]
    return dict(n=len(v), median=round(float(np.median(v)), 3), min=round(min(v), 3), max=round(max(v), 3)) if v else dict(n=0)


# ---------------------------------------------------------------- candidates on a film (printed for checking by eye)
def retime(t, half=15, gap=.25):
    """the films' picture stamps jitter (pairs share a stamp, then a double step) while the scroll per picture is steady, so the
    pictures come evenly: each stamp is replaced by a straight line fitted to the stamps against picture number over +-half pictures,
    inside stretches cut at stamp gaps over `gap` s (recorder pauses)."""
    t = np.asarray(t, float); out = t.copy(); cuts = [0] + [i + 1 for i in np.where(np.diff(t) > gap)[0]] + [len(t)]
    for a, b in zip(cuts[:-1], cuts[1:]):
        idx = np.arange(a, b)
        for i in idx:
            lo, hi = max(a, i - half), min(b, i + half + 1)
            if hi - lo >= 3: k, c = np.polyfit(np.arange(lo, hi), t[lo:hi], 1); out[i] = k * i + c
    return out


def load(film, t0, t1):
    """all extracted npz of a film overlapping [t0, t1] -> t (retimed), ax, ay, ap."""
    import glob
    parts = []
    for f in glob.glob(os.path.join(SCRATCH, film + "_*.npz")):
        d = np.load(f); m = (d["t"] >= t0) & (d["t"] <= t1)
        if m.any(): parts.append(np.stack([d["t"][m], d["ax"][m], d["ay"][m], d["ap"][m]], 1))
    a = np.concatenate(parts); a = a[np.argsort(a[:, 0], kind="stable")]
    return retime(a[:, 0]), a[:, 1], a[:, 2], a[:, 3]


def find(film, t0, t1):
    t, ax, ay, ap = load(film, t0, t1); T, X, Y = track(t, ax, ay)
    kt, K, M = keylog(film)
    def keys_in(a, b): m = (kt >= a) & (kt <= b); return set().union(*[K[i] for i in np.where(m)[0]]) if m.any() else set()
    def seg(a, b): m = (T >= a) & (T <= b); return T[m], X[m], Y[m], ap[m]
    print("RUNS (side key held >= 1.8 s after >= .5 s with no side key)")
    for key in ("right", "left"):
        sg = 1 if key == "right" else -1
        for a, b in held(kt, K, key, t0, t1):
            if b - a < 1.8 or (keys_in(a - .5, a - .02) & SIDE): continue
            tt, xx, yy, pp = seg(a - .5, b)
            if len(tt) < 20: continue
            r = run_stats(tt, sg * xx, a, (1.0, b))
            mp = (tt >= a + 1) & (tt <= b)
            print(f"  {key:5} {a:8.2f}-{b:8.2f} keys {sorted(keys_in(a, b) - {key})} full {r and round(r['full'], 2)} t_move {r and r['t_move']} "
                  f"t_full {r and r['t_full']} y range {np.ptp(yy[mp]) if mp.any() else -1:.2f} peak {np.median(pp):.2f} speed {speed_at(film, a, (0, b - a))}")
    print("FLAT (side key held >= 1.5 s, no jump during it; speed from 1 s after the key on .5 s windows with height range < .2 tile)")
    for key in ("right", "left"):
        for a, b in held(kt, K, key, t0, t1):
            ks = keys_in(a, b)
            if b - a < 1.5 or "jump" in ks or (ks & SIDE) - {key}: continue
            rest = not (keys_in(a - .5, a - .02) & SIDE)
            tt, xx, yy, pp = seg(a - .5, b + .1)
            if len(tt) < 20: continue
            fs = flat_speed(tt, xx, yy, a + 1.0, b)
            st = start_stats(tt, xx, a, fs[0]) if (fs[0] and rest) else (None, None)
            print(f"  {key:5} {a:8.2f}-{b:8.2f} rest {rest} keys {sorted(ks - {key})} flat speed {fs[0] and round(fs[0], 2)} n {fs[1]} first move {st[0]} to 95% {st[1]} "
                  f"speed {speed_at(film, a, (0, b - a))}")
    print("JUMPS (jump held >= .35 s)")
    for a, b in held(kt, K, "jump", t0, t1):
        if b - a < .35: continue
        tt, xx, yy, pp = seg(a - .3, a + 2.0)
        if len(tt) < 20: continue
        j = jump_stats(tt, yy, a); v = velocity(tt, xx); v0 = np.nanmedian(np.abs(v[(tt >= a - .15) & (tt <= a)]))
        print(f"  {a:8.2f} hold {b - a:.2f} keys {sorted(keys_in(a, a + 1.2))} vx at press {v0:.1f} height {j['height']:.2f} air {j['air']} "
              f"dx {float(np.interp(a + (j['air'] or 0), tt, xx) - np.interp(a, tt, xx)):.2f} peak {np.median(pp):.2f}")
    print("FALLS (vertical speed under -15 t/s for >= .3 s)")
    vy = velocity(T, Y, .2); fast = vy < -15; i = 0
    while i < len(T):
        if fast[i]:
            j = i
            while j + 1 < len(T) and fast[j + 1]: j += 1
            if T[j] - T[i] >= .3:
                k = i
                while k > 0 and vy[k] < -1: k -= 1
                f = fall_stats(*seg(T[k], T[j] + .1)[:1], seg(T[k], T[j] + .1)[2], T[k])
                print(f"  start {T[k]:8.2f} fast {T[i]:.2f}-{T[j]:.2f} drop {Y[k] - Y[j]:.1f} {({k_: (round(v_, 2) if v_ is not None else None) for k_, v_ in f.items()})} "
                      f"keys {sorted(keys_in(T[k] - .3, T[j]))}")
            i = j + 1
        else: i += 1


# ---------------------------------------------------------------- the measurements (player_10, early: no movement accessories)
BASE = ("player_10", 0.0, 1800.0)                # first 30 min: no movement accessory (Hasty Shackle etc. from about minute 30, not checked)
DIG_SEEN = [(147.19, 155.1, "Annoying Copper Pickaxe (hotbar name), surface dirt ('Dirt Block' picked up), straight down, mouse still")]
SWORD_SEEN = [(126.22, 144.72, "Wooden Sword (hotbar name), use held, walking right")]
HAPPY_MIN = .45


def measure(film=BASE[0], t0=BASE[1], t1=BASE[2]):
    t, ax, ay, ap = load(film, t0, t1); T, X, Y = track(t, ax, ay); VX = velocity(T, X); VY = velocity(T, Y)
    kt, K, M = keylog(film)
    def keys_in(a, b): m = (kt >= a) & (kt <= b); return set().union(*[K[i] for i in np.where(m)[0]]) if m.any() else set()
    def seg(a, b): m = (T >= a) & (T <= b); return T[m], X[m], Y[m]
    res = dict(film=film, span=[t0, t1], px_per_tile=round(PX_TILE, 3))
    # 1. run: flat windows of every side hold
    wins = []
    for key in ("right", "left"):
        for a, b in held(kt, K, key, t0, t1):
            if b - a < 1.4 or (keys_in(a, b) & SIDE) - {key}: continue
            tt, xx, yy = seg(a - .1, b + .1)
            for s_ in flat_speed(tt, xx, yy, a + 1.0, b)[2]:
                m = (tt >= s_) & (tt <= s_ + .5); v = abs(float(np.polyfit(tt[m], xx[m], 1)[0]))
                if v >= 6: wins.append(dict(hold=round(a, 2), t=round(s_, 2), v=round(v, 2)))
    hb = buff_icons(film, [w["t"] + .25 for w in wins])
    for w, h in zip(wins, hb): w["happy"] = None if h is None else h >= HAPPY_MIN; w["ncc"] = h
    run = {}
    for g, name in ((False, "no_buff"), (True, "happy_buff")):
        W_ = [w for w in wins if w["happy"] == g]
        holds = sorted({w["hold"] for w in W_})
        per_hold = [float(np.median([w["v"] for w in W_ if w["hold"] == h])) for h in holds]
        run[name] = dict(windows=summ([w["v"] for w in W_]), holds=summ(per_hold), hold_starts=holds)
    res["run_speed"] = dict(run, how="side key held >= 1.4 s alone; from 1 s after the key down, .5 s windows (step .25) whose height range is "
                            "under .2 tile, slope of the terrain scroll; windows under 6 t/s (blocked, digging) dropped; buff slot read per window "
                            "(the sun-face Happy! buff of sunflowers: normalised correlation >= .45 in slots 1-3; windows with the inventory open, where the buffs move, "
                            "are left out: happy = null)", windows=wins)
    full = {False: run["no_buff"]["windows"].get("median"), True: run["happy_buff"]["windows"].get("median")}
    # 2. start from rest
    starts = []
    for key in ("right", "left"):
        sg = 1 if key == "right" else -1
        for a, b in held(kt, K, key, t0, t1):
            if b - a < 1.0 or (keys_in(a - .5, a - .02) & SIDE) or "jump" in keys_in(a - .3, a + 1.2) or (keys_in(a, b) & SIDE) - {key}: continue
            tt, xx, yy = seg(a - .4, a + 1.3)
            if len(tt) < 20 or not (tt <= a).any() or np.ptp(xx[tt <= a]) > .05 or np.ptp(yy[tt >= a]) > 2.1: continue
            h = buff_icons(film, [a])[0]
            if h is None: continue
            h = h >= HAPPY_MIN
            mv, fu = start_stats(tt, sg * xx, a, full[h])
            if fu is None or fu > 1.2: continue                                    # never reached full speed: blocked
            lag, ramp, rms = ramp_fit(tt, sg * xx, a, full[h])
            starts.append(dict(t=round(a, 2), happy=h, height_range=round(float(np.ptp(yy[tt >= a])), 2), first_move=mv and round(mv, 3), to_95=round(fu, 3),
                               fit_lag=round(lag, 3), fit_ramp=round(ramp, 3), fit_rms=round(rms, 3)))
    res["start"] = dict(first_move=summ([s_["first_move"] for s_ in starts]), to_95_full=summ([s_["to_95"] for s_ in starts]),
                        fit_lag=summ([s_["fit_lag"] for s_ in starts]), fit_ramp=summ([s_["fit_ramp"] for s_ in starts]),
                        to_95_no_buff=summ([s_["to_95"] for s_ in starts if not s_["happy"]]), rows=starts,
                        how="side key down (key log) after >= .5 s with no side key, body still .4 s before (x range < .05), no jump and a height range "
                            "under 2.1 tiles (one-tile auto-steps allowed) for 1.2 s after; first move = |x| > .05 tile; to_95 = first time the .2 s "
                            "slope reaches 95 % of the group's full speed (no buff 'run_speed.no_buff', Happy! 'happy_buff'); holds that never got there "
                            "within 1.2 s dropped (blocked); fit_lag / fit_ramp = ramp_fit (the simulation's own model: no motion for `lag` s after the "
                            "key, then a straight speed ramp to full in `ramp` s), least squares over the first 1.2 s")
    # 3. jumps: every jump held >= .3 s (the game lifts for .25 s at most)
    jumps = []
    for a, b in held(kt, K, "jump", t0, t1):
        if b - a < .3: continue
        tt, xx, yy = seg(a - .3, a + 2.2)
        if len(tt) < 20: continue
        y0 = float(np.interp(a, tt, yy)); x0 = float(np.interp(a, tt, xx)); k = int(np.argmax(np.where(tt <= a + .6, yy, -1e9))); land = None
        for i in range(k + 1, len(tt) - 3):
            if np.ptp(yy[i:i + 4]) < .05: land = i; break
        if land is None: continue
        vx = float(np.interp(a, T, VX)); air = float(tt[land] - a); side = "right" if vx > 0 else "left"
        held_side = all(side in kk for kk in [K[i] for i in np.where((kt >= a - .3) & (kt <= a + air))[0]])
        jumps.append(dict(t=round(a, 2), hold=round(b - a, 2), vx=round(vx, 2), height=round(float(yy[k] - y0), 2), air=round(air, 3),
                          land_dh=round(float(yy[land] - y0), 2), length=round(abs(float(xx[land] - x0)), 2), side_held=held_side))
    free = [j for j in jumps if j["height"] >= 5.0]
    same = [j for j in free if abs(j["land_dh"]) < .3]
    for j in same: h = buff_icons(film, [j["t"]])[0]; j["happy"] = None if h is None else h >= HAPPY_MIN
    runj = [j for j in same if j["side_held"] and j["happy"] is not None and abs(j["vx"]) >= .85 * full[j["happy"]]]
    res["jump"] = dict(height_free=summ([j["height"] for j in free]), air_same_height=summ([j["air"] for j in same]),
                       height_same_height=summ([j["height"] for j in same]), rows=jumps,
                       how="jump key held >= .3 s; height = top of the scroll track above the press within .6 s (the top comes about .4 s in); landing = first .1 s with the height still "
                           "(range < .05) after the top; 'free' = height >= 5 tiles (lower ones hit a ceiling: 912.70 checked by eye, a sloped "
                           "tunnel); air = press to landing on jumps landing within .3 tile of the start height")
    res["jump_run"] = dict(rows=runj, length=summ([j["length"] for j in runj]), length_no_buff=summ([j["length"] for j in runj if not j["happy"]]),
                           derived_no_buff=round(full[False] * res["jump"]["air_same_height"]["median"], 2),
                           how="free jumps landing at the start height, the same side key held from .3 s before the press to the landing, "
                               "|vx| >= 85 % of the group's full speed at the press; length = x from press to landing. derived_no_buff = "
                               "run_speed.no_buff median x jump.air_same_height median (INFERRED, not a measured jump)")
    # 4. falls from rest: fit y = y0 - fall_model(t - t0) on .6 s before the fast part to its end
    falls = []; fast = VY < -15; i = 0
    while i < len(T):
        if not fast[i]: i += 1; continue
        j = i
        while j + 1 < len(T) and fast[j + 1]: j += 1
        k = i
        while k > 3 and np.ptp(Y[k - 3:k + 1]) >= .05 and T[i] - T[k] < 1.0: k -= 1     # back to the last rest (4 pictures still)
        a_ = T[k - 3]
        if T[j] - T[i] >= .3 and T[i] - T[k] < 1.0 and "jump" not in keys_in(a_ - .5, T[i]):
            m = (T >= a_) & (T <= T[j]); tt, yy = T[m], Y[m]
            if len(tt) >= 12:
                f0, fg, fv, rms = fit_fall(tt, yy)
                if rms < .35 and f0 > a_ + .05:
                    falls.append(dict(t0=round(f0, 2), drop=round(float(yy[0] - yy[-1]), 1), seconds=round(float(tt[-1] - f0), 2), g=fg, terminal=fv,
                                      rms=round(rms, 2), d05=round(float(fall_model(.5, fg, fv)), 2), d10=round(float(fall_model(1.0, fg, fv)), 2),
                                      v05=round(min(fv, fg * .5), 2), keys=sorted(keys_in(f0 - .3, T[j]))))
        i = j + 1
    res["fall"] = dict(g=summ([f["g"] for f in falls]), terminal=summ([f["terminal"] for f in falls if f["seconds"] >= .6]),
                       terminal_all=summ([f["terminal"] for f in falls]), d_after_05=summ([f["d05"] for f in falls]),
                       d_after_10=summ([f["d10"] for f in falls if f["seconds"] >= 1.0]), rows=falls,
                       how="stretches with the vertical scroll under -15 t/s for >= .3 s, fitted from the last rest before (4 pictures with a height range "
                           "< .05, at most 1 s before), no jump key from .5 s before that; least squares of y0 - fall_model(t - t0, g, vt) "
                           "(constant gravity g to a terminal speed vt), kept when rms < .35 tile; 'terminal' only from falls lasting >= .6 s; "
                           "d_after_10 only from falls lasting >= 1 s")
    # 5. dig
    digs = []
    for a, b, note in DIG_SEEN:
        n, spt = dig_rate(T, Y, a, b); digs.append(dict(t=[a, b], rows_sunk=n, s_per_row=spt and round(spt, 3), note=note))
    res["dig"] = dict(rows=digs, how="straight dig down: whole tiles sunk by the scroll track, time from the use key down to the last whole-tile "
                                      "drop, divided by the rows; each row is 2 dirt tiles (the body is 2 wide; the picked-up count 'Dirt Block' "
                                      "read by eye: 2 at 148.6 s, 8 at 152.0 s, 14 at 155.2 s), so seconds per dirt tile = s_per_row / 2")
    # 6. swing
    sw = []
    for a, b, note in SWORD_SEEN:
        s_ = a + .5
        while s_ + 4 <= b:
            p_, st, n_ = swing_film(film, s_, s_ + 4)
            if p_ and st >= .4: sw.append(dict(t=round(s_, 2), period=round(p_, 4), strength=round(st, 2)))
            s_ += 2
    res["sword_swing"] = dict(period=summ([w["period"] for w in sw]), rows=sw, note=SWORD_SEEN[0][2],
                              how="speed_probe.period (changed-pixel centroid round the body, autocorrelation) on 4 s windows, step 2 s, strength >= .4")
    return res


GAME_SPEED_NOTE = dict(
    ups_log="player_10_ups.jsonl covers film 2198-3600 s only: none of the stretches used (0-1800 s)",
    sword_clock="Wooden Sword swing, use held, 126.7-144.7 s: period .332-.350 s (n 6, median .335); at the wiki's 20 ticks = .333 s that is "
                "game speed .95-1.00 (median .99)",
    on_screen_counter="the game's own counter (bottom left, shown from about 1100 s) read by eye on crops at 1118, 1144, 1214, 1277, "
                      "1475, 1643, 1659, 1760 s: 53, 58, 61, 60, 60, 56, 60, 59 ups, i.e. .88-1.00 of 60 (median 60)",
    rule="every number here is in RAW FILM SECONDS (nothing divided by game speed). Game speed in these stretches was about .95-1.00, so "
         "full-speed values are at most about 5 % above the raw ones (speeds) / below them (times)")


def write():
    r = json.load(open(os.path.join(SCRATCH, "measure_raw.json"), encoding="utf8"))
    rs = r["run_speed"]; st = r["start"]; jp = r["jump"]; jr = r["jump_run"]; fa = r["fall"]; dg = r["dig"]["rows"][0]; sw = r["sword_swing"]
    summary = dict(
        run_speed_no_buff=dict(rs["no_buff"]["windows"], unit="tiles/s, raw film", holds=rs["no_buff"]["holds"]["n"]),
        run_speed_happy_buff=dict(rs["happy_buff"]["windows"], unit="tiles/s, raw film; the Happy! buff (sunflowers near home) is an item/place effect",
                                  holds=rs["happy_buff"]["holds"]["n"]),
        start_first_move=dict(st["first_move"], unit="s from the side key (key log) to .05 tile of motion"),
        start_to_95=dict(st["to_95_full"], unit="s from the side key to 95 % of full speed"),
        start_fit_lag=dict(st["fit_lag"], unit="s: the simulation's model fitted (no motion for lag, then a straight ramp)"),
        start_fit_ramp=dict(st["fit_ramp"], unit="s: ramp from rest to full speed in the same fit"),
        jump_height_free=dict(jp["height_free"], unit="tiles: top of every jump held >= .3 s that rose >= 5 (lower ones met a ceiling)"),
        jump_height_same_height=dict(jp["height_same_height"], unit="tiles, jumps that landed back at the start height"),
        jump_air=dict(jp["air_same_height"], unit="s, press to landing at the start height"),
        jump_length_at_run=dict(jr["length"], unit="tiles; no clean jump at full speed landing at the start height was found"),
        jump_length_derived=dict(value=jr["derived_no_buff"], unit="tiles, INFERRED = run_speed_no_buff median x jump_air median"),
        fall_gravity=dict(fa["g"], unit="tiles/s/s, model fit per fall"),
        fall_terminal=dict(fa["terminal"], unit="tiles/s, falls lasting >= .6 s"),
        fall_after_05s=dict(fa["d_after_05"], unit="tiles fallen .5 s after leaving the ground (from each fall's fit)"),
        fall_after_1s=dict(fa["d_after_10"], unit="tiles; no clean fall lasted 1 s (the model gives about 27-29)"),
        dig_copper_row=dict(n=dg["rows_sunk"], seconds_per_row=dg["s_per_row"], seconds_per_dirt_tile=round(dg["s_per_row"] / 2, 3), t=dg["t"],
                            note=dg["note"] + "; one row = 2 dirt tiles (the body is 2 wide; 14 Dirt Blocks picked up for 7 rows). Reference only: "
                                 "my pickaxe is another one. No stone dig seen."),
        sword_swing_period=dict(sw["period"], unit="s", note=sw["note"]))
    out = dict(_how=__doc__.strip().splitlines()[0] + " Film player_10, 0-1800 s (no movement accessory then, by another reader's notes; "
               "not checked by me beyond the buff slots). Tile = 10.667 film px, checked on the dig: reference-matched steps 1.000 tile each.",
               game_speed=GAME_SPEED_NOTE, summary=summary, detail=r)
    json.dump(out, open(OUT, "w", encoding="utf8"), indent=1, default=float); print("->", OUT)


# ---------------------------------------------------------------- selftest
def selftest():
    rng = np.random.default_rng(1)
    base = rng.random((300, 400)).astype(np.float32)
    from numpy.fft import fft2, ifft2
    def sh(img, dx, dy):                                   # exact sub-pixel shift by Fourier phase
        ky = np.fft.fftfreq(img.shape[0])[:, None]; kx = np.fft.fftfreq(img.shape[1])[None, :]
        return np.real(ifft2(fft2(img) * np.exp(-2j * np.pi * (kx * dx + ky * dy)))).astype(np.float32)
    for dx, dy in ((3.0, 0.0), (-7.4, 2.3), (0.0, -12.6)):
        a = base; b = sh(base, dx, dy)
        gx, gy, p = phase_shift(prep(a), prep(b), a.shape)
        assert abs(gx - dx) < .35 and abs(gy - dy) < .35 and p > .1, (dx, dy, gx, gy, p)
    m = np.zeros(base.shape, bool); m[100:200, 150:250] = True                       # a blanked body does not pin the match at 0
    b = sh(base, 5, 0); b[100:200, 150:250] = base[100:200, 150:250]
    gx, gy, _ = phase_shift(prep(base, m), prep(b, m), base.shape); assert abs(gx - 5) < .5 and abs(gy) < .5, (gx, gy)
    # made motion: run 11.25 t/s reached in .625 s at a constant push, starting .1 s after the key; 30 pictures a second
    t = np.arange(0, 3, 1 / 30); acc = 11.25 / .625
    tt = np.clip(t - .1, 0, None); v = np.minimum(acc * tt, 11.25)
    x = np.where(tt < .625, .5 * acc * tt ** 2, .5 * acc * .625 ** 2 + 11.25 * (tt - .625))
    dx = -np.diff(x) * PX_TILE; T, X, _ = track(t[1:], dx, np.zeros_like(dx)); X = np.concatenate([[0], X]); T = t
    r = run_stats(T, X, 0.0)
    assert abs(r["full"] - 11.25) < .1 and abs(r["t_full"] - .7) < .1 and .1 < r["t_move"] < .4, r
    # made jump: up at v0, gravity g, back to the ground
    g, v0 = 90.0, 22.0; y = np.maximum(0, v0 * (t - .2) - .5 * g * (t - .2) ** 2) * (t >= .2)
    j = jump_stats(t, y, .2); assert abs(j["height"] - v0 ** 2 / 2 / g) < .1 and abs(j["air"] - 2 * v0 / g) < .05, j
    # made fall: g 90 t/s/s to 37.5 t/s terminal
    vf = np.minimum(90 * t, 37.5); yf = -np.cumsum(vf) / 30
    f = fall_stats(t, yf, 0.0); assert abs(f["v10"] - 37.5) < 1 and abs(f["vmax"] - 37.5) < 1 and abs(f["v05"] - 37.5) < 4, f
    fs = flat_speed(T, X, np.zeros_like(T), 1.0, 3.0); assert abs(fs[0] - 11.25) < .1 and fs[1] >= 6, fs
    lg, rp, _ = ramp_fit(T, X, 0.0, 11.25); assert abs(lg - .1) < .02 and abs(rp - .625) < .03, (lg, rp)
    st = start_stats(T, X, 0.0, 11.25); assert .1 < st[0] < .25 and abs(st[1] - .7) < .1, st
    tf = np.arange(0, 1.6, 1 / 30); yf2 = -fall_model(tf - .3, 90, 37.5) + np.random.default_rng(2).normal(0, .05, len(tf))
    f0, fg, fv, frms = fit_fall(tf, yf2); assert abs(f0 - .3) < .03 and abs(fg - 90) < 15 and abs(fv - 37.5) < 1.5 and frms < .1, (f0, fg, fv, frms)
    assert swing_period([0, .33, .67, 1.0])[0] - .333 < .01
    yd = -np.floor(np.clip(t - .2, 0, None) / 1.1)                                    # made dig: one row each 1.1 s from .2 s
    n, spt = dig_rate(t, yd, .2, 2.9); assert n == 2 and abs(spt - 1.1) < .05, (n, spt)
    assert held(np.array([0, .1, .2, .3, .4]), [set(), {"right"}, {"right"}, set(), set()], "right") == [(.1, .3)]
    inv = np.zeros((120, 320, 3), np.int16); inv[..., 2] = 140; inv[..., 0] = 45; inv[..., 1] = 50; sky = inv.copy(); sky[..., 2] = 240; sky[..., 0] = 95
    assert inventory_open(inv) and not inventory_open(sky)
    assert ncc(base[:20, :20], 3 * base[:20, :20] + 7) > .99 and abs(ncc(base[:20, :20], base[40:60, 40:60])) < .3
    tj = np.arange(200) / 30.0; tj2 = tj.copy(); tj2[1::4] += 1 / 30; tj2[2::4] -= 0 ; tj2[3::4] -= 1 / 30   # stamps in pairs, then a double step
    tj2 = np.concatenate([tj2, 10 + tj]); tr = retime(tj2)
    assert np.abs(tr[15:185] - tj[15:185]).max() < .005 and abs(tr[200] - 10) < .01, np.abs(tr[:200] - tj).max()
    s = summ([1, 2, 3, None]); assert s == dict(n=3, median=2.0, min=1.0, max=3.0), s
    print("player_true selftest: ALL OK (phase match 3 shifts + masked body; run, jump, fall, swing on made motion)")


if __name__ == "__main__":
    a = sys.argv[1:] or ["selftest"]
    if a[0] == "selftest": selftest()
    elif a[0] == "extract": extract(a[1], float(a[2]), float(a[3]))
    elif a[0] == "sheet": sheet(a[1], float(a[2]), float(a[3]), float(a[4]) if len(a) > 4 else .5)
    elif a[0] == "find": find(a[1], float(a[2]), float(a[3]))
    elif a[0] == "measure":
        r = measure(); json.dump(r, open(os.path.join(SCRATCH, "measure_raw.json"), "w"), indent=1)
        for k, v in r.items():
            if isinstance(v, dict): print(k, {a_: b_ for a_, b_ in v.items() if a_ not in ("windows", "rows", "how", "hold_starts")})
    elif a[0] == "write":
        write()
