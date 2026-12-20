"""core/speed_probe.py   How fast is the GAME running? A clock read off my own sword. Reads only; sends no input.

Why (20 Dec night): my sword's swing took .433 s on film against the documented 20 ticks = .333 s at 60 ticks a second, and my walk
was 5.5-8.7 tiles/s against 11. If the game runs slower than real time under my loop's grabs and the recorder, every number I
measure in seconds is stretched. The swing of a held sword is a clock inside the game: period .333 s x (60 / the game's real rate).

    speed_probe.py live SECONDS [NAME]   small fast grabs (8 x 8 tiles round my body, as fast as they come) while the sword swings;
                                         prints the period, the game speed it means, and how sure; appends a row to runs/speed_probe.jsonl
    speed_probe.py film FILM A B         the same estimate from a film between seconds A and B (the check of the estimator itself)
    speed_probe.py selftest              a made-up swing of a known period is read back within 5 %
The estimate: per picture, the pixels that differ from the stretch's median picture (the moving blade; the camera stands still when I
stand); their centroid, left-right and up-down of my body, is a wave with the swing's period; the period is the first strong
peak of its autocorrelation between .2 and .9 s. 'strength' under .3 = no clear swing: the number is not to be used."""
import json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TICKS, RATE = 20, 60.0      # the wooden sword's use time (wiki), the game's nominal rate
LOG = os.path.join(HERE, "runs", "speed_probe.jsonl")


def period(T, frames):
    """(period s, strength 0-1, swings) from grey pictures frames[i] taken at T[i] (seconds)."""
    F = np.asarray(frames, dtype=np.float32); T = np.asarray(T, dtype=float)
    med = np.median(F, axis=0); D = np.abs(F - med) > 25.0
    h, w = D.shape[1:]; ys, xs = np.mgrid[0:h, 0:w]; n = D.reshape(len(D), -1).sum(1).astype(float)
    cx = np.where(n > 8, (D * xs).reshape(len(D), -1).sum(1) / np.maximum(n, 1) - w / 2.0, np.nan)
    cy = np.where(n > 8, (D * ys).reshape(len(D), -1).sum(1) / np.maximum(n, 1) - h / 2.0, np.nan)
    big = n > 4 * max(1.0, float(np.nanmedian(n)))                           # the whole view changed (a hit threw me, the camera moved): not the blade
    cx[big] = np.nan; cy[big] = np.nan
    ok = ~np.isnan(cx)
    if ok.sum() < 12 or T[-1] - T[0] < 1.5: return None, 0.0, 0
    tt = np.arange(T[0], T[-1], 1 / 120.0); best = (None, 0.0)
    acs = []
    for s in (cx, cy):
        v = np.interp(tt, T[ok], s[ok]); v = v - v.mean()
        if v.std() < 1e-6: continue
        ac = np.correlate(v, v, "full")[len(v) - 1:]; ac = ac / (ac[0] + 1e-9) * (len(v) / np.maximum(1, len(v) - np.arange(len(ac)))); acs.append(ac)
    if not acs: return None, 0.0, 0
    ac = np.mean(acs, axis=0); lag = np.arange(len(ac)) / 120.0
    lo = int(np.argmax(ac < 0)) if (ac < 0).any() else 0                     # past the first fall below zero: no edge-of-window peak
    win = np.where((lag >= max(.2, lag[lo])) & (lag <= .9))[0]
    if len(win) < 3: return None, 0.0, 0
    top = float(ac[win].max())
    if top < .2: return None, top, 0
    k = int(win[int(np.argmax(ac[win]))])
    if k in (win[0], win[-1]): return None, top, 0                           # a maximum on the window's edge is not a peak
    # a wave repeats at 2 and 3 periods too (selftest: .433 read as .866; live 23:11: .665 for .33): go down to half, a third,
    # while there is a real peak there (a local maximum, at least .35 of the top, and not below .2 s)
    for div in (3, 2):
        j0 = int(round(k / div))
        if j0 / 120.0 < .2: continue
        js = [j for j in range(max(1, j0 - 4), j0 + 5) if ac[j] >= ac[j - 1] and ac[j] > ac[j + 1]]
        if js and max(ac[j] for j in js) >= .35 * top: k = max(js, key=lambda j: ac[j]); break
    a, b, c = ac[k - 1], ac[k], ac[k + 1]; off = .5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0.0
    p = (k + off) / 120.0
    return float(p), float(ac[k]), int((T[-1] - T[0]) / p)


def say(name, p, strength, swings, fps, extra=None, log=True):
    if p is None: line = dict(name=name, period=None, strength=round(strength, 2), fps=round(fps, 1))
    else: line = dict(name=name, period=round(p, 3), game_speed=round((TICKS / RATE) / p, 2), strength=round(strength, 2), swings=swings, fps=round(fps, 1))
    line.update(extra or {}); line["at"] = time.strftime("%H:%M:%S"); print(json.dumps(line))
    if log:
        with open(LOG, "a", encoding="utf-8") as f: f.write(json.dumps(line) + "\n")
    return line


def film(path, a, b, log=False):
    import av
    c = av.open(path); s = c.streams.video[0]; T, F = [], []
    for f in c.decode(s):
        t = float(f.pts * s.time_base)
        if t < a: continue
        if t > b: break
        g = f.to_ndarray(format="gray"); h, w = g.shape; r = int(4 * w / 120.0)
        T.append(t); F.append(g[h // 2 - r:h // 2 + r, w // 2 - r:w // 2 + r])
    p, st, n = period(T, F); return say(os.path.basename(path) + f" {a:g}-{b:g}", p, st, n, len(T) / max(1e-6, T[-1] - T[0]), log=log)


def live(seconds, name="live"):
    import win32gui
    sys.path.insert(0, os.path.join(HERE, "..")); import gamepad, terra_io          # the repo's own grab: reads the screen, sends nothing
    hwnd = gamepad.hwnd(); half = 4 * terra_io.REF_W / 120.0; cx, cy = terra_io.REF_W / 2.0, terra_io.REF_H / 2.0
    box = (cx - half, cy - half, cx + half, cy + half)
    T, F = [], []; t0 = time.perf_counter()
    while time.perf_counter() - t0 < seconds:
        if win32gui.GetForegroundWindow() != hwnd: time.sleep(.05); continue              # only while the game is in front (it is frozen otherwise)
        g = terra_io.grab(hwnd, box, own=True).mean(axis=2); T.append(time.perf_counter() - t0); F.append(g.astype(np.float32))
        time.sleep(.015)                                                                # at most about 50 pictures a second: the probe is a load too
    if len(T) < 30: return say(name, None, 0.0, 0, 0.0, dict(note=f"only {len(T)} pictures with the game in front"))
    try:                                                                                  # what the probe saw, kept for my own check
        from PIL import Image
        A = np.asarray(F); Image.fromarray(np.hstack([A[0], A[len(A) // 2], np.median(A, axis=0), np.abs(A[len(A) // 2] - np.median(A, axis=0))]).clip(0, 255).astype("uint8")).save(os.path.join(HERE, "runs", "speed_probe_last.png"))
        np.savez_compressed(os.path.join(HERE, "runs", "speed_probe_last.npz"), T=np.asarray(T), F=A.astype("uint8"))
    except Exception as e: print("could not keep the pictures:", e)
    p, st, n = period(T, F); return say(name, p, st, n, len(T) / max(1e-6, T[-1] - T[0]), dict(span=round(T[-1] - T[0], 1)))


def selftest():
    rng = np.random.default_rng(1); ok = True
    for true, fps in ((.333, 60.0), (.433, 30.0), (.60, 45.0)):
        T = np.cumsum(rng.uniform(.6 / fps, 1.4 / fps, int(6 * fps))); F = []
        for t in T:
            g = np.full((96, 96), 60.0, np.float32) + rng.normal(0, 3, (96, 96)); ph = (t % true) / true; ang = -2.4 + 4.2 * ph    # behind-up to front-down
            for rr in range(8, 34): y, x = int(48 - rr * np.cos(ang)), int(48 + rr * np.sin(ang)); g[max(0, y - 1):y + 2, max(0, x - 1):x + 2] = 200.0
            F.append(g)
        p, st, n = period(T, F); good = p is not None and abs(p - true) / true < .05 and st > .3; ok = ok and good
        print(("ok   " if good else "BAD  ") + f"a swing of {true} s at {fps:g} uneven pictures a second is read as {p} (strength {st:.2f})")
    print("speed_probe selftest:", "ALL OK" if ok else "FAILS"); return ok


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "selftest": sys.exit(0 if selftest() else 1)
    if a[0] == "film": film(a[1], float(a[2]), float(a[3]))
    elif a[0] == "live": live(float(a[1]), a[2] if len(a) > 2 else "live")
