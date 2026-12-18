"""player_motion.py track | fit     The player's own film and keys (watch_player.py, 18 Dec) as paired data: keys in, movement out.

track: Terraria's camera keeps the player in the middle, so the world's shift between two pictures is the player's movement.
       Phase correlation (FFT) of each picture with the one before gives that shift to a fraction of a pixel; its peak says how sure.
       The game's bars (hotbar, map, life) stand still and the player's own figure moves with the camera: both are masked out.
       -> E:/Claude Play Games/videos/player_01_motion.npz (t, dx, dy in pixels of the 1280 x 720 film, peak, light)
fit:   pixels per tile, the lag between keys and movement (cross-correlation), top speeds, gravity, jump; compared with forward.P0.
Reads only the player's own files on the WD Black; writes only beside them.
"""
import json, os, sys
import numpy as np

FOLDER = r"E:/Claude Play Games/videos"; NAME = sys.argv[2] if len(sys.argv) > 2 else "player_01"
FILM, KEYS, OUT = (os.path.join(FOLDER, NAME + e) for e in (".mkv", ".jsonl", "_motion.npz"))
BOX = (90, 660, 60, 1220)                       # rows and columns kept (the bars at the top and the chat at the bottom fall away)
ME = (360 - 60, 360 + 60, 640 - 45, 640 + 45)    # the player's figure in the middle


def track():
    import av
    r0, r1, c0, c1 = BOX; h, w = (r1 - r0) // 2, (c1 - c0) // 2
    mask = np.ones((h, w), np.float32); a, b, c, d = ((v - o) // 2 for v, o in zip(ME, (r0, r0, c0, c0))); mask[a:b, c:d] = 0
    win = np.outer(np.hanning(h), np.hanning(w)).astype(np.float32) * mask
    prev = None; rows = []; film = av.open(FILM)
    for k, f in enumerate(film.decode(video=0)):
        g = f.to_ndarray(format="gray")[r0:r1, c0:c1].astype(np.float32); g = (g[0::2, 0::2] + g[1::2, 0::2] + g[0::2, 1::2] + g[1::2, 1::2]) / 4
        light = float(g.mean()); F = np.fft.rfft2((g - g.mean()) * win)
        if prev is not None:
            X = prev * np.conj(F); X /= np.abs(X) + 1e-6; c = np.fft.irfft2(X, s=(h, w)); i = np.unravel_index(int(c.argmax()), c.shape); peak = float(c[i])
            sub = []
            for ax, n in ((0, h), (1, w)):
                j = list(i); lo = j.copy(); hi = j.copy(); lo[ax] = (j[ax] - 1) % n; hi[ax] = (j[ax] + 1) % n; y0, y1, y2 = c[tuple(lo)], c[i], c[tuple(hi)]
                s = (y0 - y2) / (2 * (y0 - 2 * y1 + y2)) if (y0 - 2 * y1 + y2) != 0 else 0.; v = i[ax] + s; sub.append(v - n if v > n / 2 else v)
            rows.append((float(f.pts * f.time_base), sub[1] * 2, sub[0] * 2, peak, light))         # the world moved by (dx, dy): I moved the other way
        prev = F
        if k % 3000 == 0: print(k, flush=True)
    a = np.array(rows); np.savez(OUT, t=a[:, 0], dx=-a[:, 1], dy=-a[:, 2], peak=a[:, 3], light=a[:, 4]); print("saved", OUT, len(a))


def keys():
    t, side, jump, down = [], [], [], []
    for line in open(KEYS):
        q = json.loads(line); k = q["keys"]; t.append(q["t"]); side.append(("right" in k) - ("left" in k)); jump.append("jump" in k); down.append("down" in k)
    return np.array(t), np.array(side, float), np.array(jump, float), np.array(down, float)


def fit():
    m = np.load(OUT); t, dx, dy, peak = m["t"], m["dx"], m["dy"], m["peak"]; dt = np.diff(np.concatenate([[t[0] - 1 / 30], t]))
    good = (peak > .08) & (dt > .01) & (dt < .1); vx, vy = dx / dt, dy / dt                              # pixels a second
    kt, side, jump, down = keys(); S = np.interp(t, kt, side); J = np.interp(t, kt, jump)
    print(f"pictures {len(t)}, sure {good.mean():.0%}; |vx| px/s quantiles", np.round(np.quantile(abs(vx[good]), [.5, .9, .99]), 0), "vy", np.round(np.quantile(vy[good], [.01, .5, .99]), 0))
    # lag: the keys' side against the horizontal speed, both on a 100 Hz grid
    g = np.arange(t[0], t[-1], .01); v = np.interp(g, t[good], vx[good]); s = np.interp(g, kt, side); v -= v.mean(); s -= s.mean()
    lags = np.arange(0, 40); cc = [float(np.dot(s[:len(s) - L], v[L:])) for L in lags]; L = int(lags[int(np.argmax(cc))])
    print("keys -> movement lag (s):", L / 100, "  (correlation by lag:", [round(c / max(cc), 2) for c in cc[::4]], ")")
    # top speed: holding one side, not jumping, steady
    hold = good & (abs(S) == 1) & (J == 0); top = np.quantile(abs(vx[hold]), .9) if hold.any() else float("nan")
    print("run speed while a side key is held (90th pct, px/s):", round(float(top)))
    # falling: the steepest steady downward speeds and the accelerations on the way there
    fall = good & (vy > 0); term = np.quantile(vy[fall], .99) if fall.any() else float("nan")
    acc = np.diff(vy) / np.diff(t); ok = good[1:] & good[:-1] & (vy[1:] > 50) & (vy[1:] < .8 * term) & (J[1:] == 0); gpx = np.median(acc[ok]) if ok.any() else float("nan")
    print("fall speed 99th pct (px/s):", round(float(term)), " gravity, median accel while falling (px/s²):", round(float(gpx)), "from", int(ok.sum()), "pairs")
    # in tiles, if the game's numbers hold: run 11.25 tiles/s, terminal 37.5 tiles/s, gravity 90 tiles/s²
    for name, val, game in (("run", top, 11.25), ("fall", term, 37.5), ("gravity", gpx, 90.)):
        print(f"  {name}: {val / game:.1f} px per tile if the game's {name} is {game}")


if __name__ == "__main__":
    {"track": track, "fit": fit}[sys.argv[1]]()
