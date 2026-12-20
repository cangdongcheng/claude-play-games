"""core/calib.py   Numbers for sim.py, measured on films and key logs only (no game, no key). Writes calib_player.json.

    calib.py feel FILM [FILM ...]     my sideways/up place on every picture (player.Feel), cached in runs/calib_feel_FILM.npz
    calib.py                          the numbers from the caches, the tick traces and the by-eye notes below -> calib_player.json

How (each number in the json says which):
  run      a side key held alone >= 2 s (key log, 60 Hz): speed = Feel's slide in each 1 s window from key down + 1 s (n = windows;
           windows where Feel lost the land are left out); the
           time to full speed = key down (from under 1 tile/s) to 90 % of that hold's speed.
  jump     the jump key's down edge: the highest rise of Feel's y in the next 1.2 s (tiles); its length = x travelled until y
           is back within .5 tile of its start, only when a side key was held all the while at over 8 tiles/s.
  hits     the loop's tick traces (runs/20261220_*.ticks.jsonl, live runs only; claude_14 had no trace): a hit = life down
           >= 6 within .3 s; damage = the drop; the gap between hits = a top bound for the time I cannot be hit again.
  thrown   Feel's x .5 s after a hit minus where the speed before the hit would have taken me (my films only).
Feel is the land's slide: a scrolling backdrop, a long fall or a dark screen fool it (holds.Go's 'weak'). Player films were
1920 x 1200 squeezed into 1280 x 720: one tile is 12.13 reference points across but 10.92 up (FilmBody maps 1280 x 720 to 1456 x 819).
"""
import json, os, sys, glob
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..")]
FOLDER = "E:/Claude Play Games/videos"
TILE = 1456 / 120
UPTILE = {"player": 9.6 * 819 / 720}          # reference points per tile up, squeezed films
OUT = os.path.join(HERE, "calib_player.json")


def feel(film):
    import av, player
    assert "player_04" not in film
    c = av.open(os.path.join(FOLDER, film + ".mkv")); F = player.Feel(); T, X, Y = [], [], []
    class S: pass
    for f in c.decode(video=0):
        a = f.to_ndarray(format="rgb24")[:, :1280]; H, W = a.shape[:2]; kx, ky = W / 1456, H / 819
        s = S(); s.time = float(f.time)
        s.crop = lambda _h, b, a=a: a[max(0, int(b[1] * ky)):int(b[3] * ky), max(0, int(b[0] * kx)):int(b[2] * kx)]
        F.look(s); T.append(s.time); X.append(F.x); Y.append(F.y)
    np.savez(os.path.join(HERE, "runs", f"calib_feel_{film}.npz"), t=np.array(T), x=np.array(X), y=np.array(Y))
    print(film, len(T), "pictures")


def keys(film):
    K = [json.loads(l) for l in open(os.path.join(FOLDER, film + ".jsonl"))]
    return np.array([k["t"] for k in K]), [set(k["keys"]) for k in K]


def stat(v, how, unit=""):
    v = [float(x) for x in v if x is not None and np.isfinite(x)]
    if not v: return dict(n=0, how=how, value="not measured")
    q = np.percentile(v, [10, 50, 90])
    return dict(n=len(v), median=round(float(q[1]), 2), p10=round(float(q[0]), 2), p90=round(float(q[2]), 2), unit=unit, how=how)


def moves(film):
    """-> runs [(speed, time to 90 %)], jumps [(height, length)] in tiles, from the Feel cache and the key log."""
    p = os.path.join(HERE, "runs", f"calib_feel_{film}.npz")
    if not os.path.exists(p): return [], [], []
    d = np.load(p); t, x, y = d["t"], d["x"] / TILE, d["y"] / UPTILE.get(film.split("_")[0], TILE)
    kt, ks = keys(film)
    at = lambda arr, tt: np.interp(tt, t, arr)
    side = np.array([("left" in k) ^ ("right" in k) for k in ks])
    runs, starts = [], []
    i = 0
    while i < len(kt):
        if side[i]:
            j = i; way = "left" if "left" in ks[i] else "right"
            while j + 1 < len(kt) and way in ks[j + 1] and side[j + 1]: j += 1
            t0, t1 = kt[i], kt[j]
            if t1 - t0 >= 2.0 and t0 > t[0] and t1 < t[-1]:
                # 1 s windows from 1 s after the key; a window where Feel lost the land (x exactly unchanged for .3 s: a dark
                # screen, claude_16/18) says nothing and is left out
                vs = []
                for a in np.arange(t0 + 1.0, t1 - 1.0 + 1e-9, 1.0):
                    m = (t >= a) & (t <= a + 1.0); xs = x[m]
                    if len(xs) < 20 or max(np.sum(np.diff(xs) == 0) / len(xs), 0) > .3: continue
                    vs.append(abs(xs[-1] - xs[0]) / (t[m][-1] - t[m][0]))
                runs += vs; v = float(np.median(vs)) if vs else 0.0
                v0 = abs(at(x, t0) - at(x, t0 - .3)) / .3
                if v0 < 1.0 and v > 4:
                    tt = np.arange(t0, t0 + 2.0, 1 / 30); sp = np.abs(np.gradient(at(x, tt), tt))
                    sp = np.convolve(sp, np.ones(5) / 5, "same"); k = np.argmax(sp >= .9 * v)
                    if sp[k] >= .9 * v: starts.append(tt[k] - t0)
            i = j + 1
        else: i += 1
    jumps = []
    jk = np.array(["jump" in k for k in ks]); edges = np.where(jk[1:] & ~jk[:-1])[0] + 1
    for e in edges:
        t0 = kt[e]
        if t0 - .3 < t[0] or t0 + 1.5 > t[-1]: continue
        if np.any(jk[max(0, e - 30):e]): continue                     # a fresh press after .5 s on the ground-ish
        tt = np.arange(t0, t0 + 1.2, 1 / 30); yy = at(y, tt) - at(y, t0); s = np.sign(at(y, t0 + .2) - at(y, t0)) or -1
        up = yy * s; h = up.max()
        if h < .5: continue
        jumps.append((h, None))
        k = np.argmax(up); back = np.where(up[k:] < .5)[0]
        held = all(side[(kt >= t0) & (kt <= tt[k + back[0]] if len(back) else False)]) if len(back) else False
        if len(back) and held:
            L = abs(at(x, tt[k + back[0]]) - at(x, t0)); dur = tt[k + back[0]] - t0
            if L / dur > 8: jumps[-1] = (h, L)
    return runs, starts, jumps


TICKS = {  # live runs with a tick trace -> film, its begin (claude_NN.json) and what the run was
    "20261220_180342": ("claude_16", "guarded retreat east"), "20261220_180752": ("claude_17", "restart 1"),
    "20261220_180824": ("claude_17", "restart 2"), "20261220_181147": ("claude_18", "east from respawn"),
    "20261220_183834": ("claude_19", "select at 67 life"), "20261220_184340": ("claude_20", "west 60 tiles")}


def hits(path):
    R = [json.loads(l) for l in open(path)]
    T = [(r["t"], r["vitals"]["life"] if r.get("vitals") else None, (r.get("vitals") or {}).get("slain")) for r in R]
    out, last, i = [], None, 0
    T = [(t, l, s) for t, l, s in T if l is not None or s]
    while i < len(T):
        t, l, s = T[i]
        hi = max([ll for tt, ll, _ in T if t - .3 <= tt < t and ll is not None] or [l or 0])
        cur = 0.0 if s else l
        if hi - cur >= 6 and (not out or t - out[-1][0] > .25):
            j = i
            while j + 1 < len(T) and T[j + 1][0] - t <= .3 and (T[j + 1][2] or (T[j + 1][1] or 0) < (T[j][1] or 0)): j += 1
            low = 0.0 if T[j][2] else T[j][1]
            out.append((t, hi, low))
        i += 1
    return T[0][0], T, out


def main():
    M = {"_how": __doc__.split("How (each number in the json says which):")[1].strip(), "_films": {}}
    R, S, J = [], [], []
    for film in ["claude_14", "claude_16", "claude_17", "claude_18", "claude_20", "player_05", "player_06", "player_07"]:
        r, s, j = moves(film); R += [(film, v) for v in r]; S += s; J += j
        M["_films"][film] = dict(runs=len(r), starts=len(s), jumps=len(j))
    mine = [v for f, v in R if f.startswith("claude")]; theirs = [v for f, v in R if f.startswith("player")]
    M["run_speed_mine"] = stat(mine, "side key held >= 2 s on my films, Feel's slide from 1 s after the key", "tiles/s")
    M["run_speed_player"] = stat(theirs, "the same on the player's films 05-07 (their character may wear boots)", "tiles/s")
    M["time_to_full_speed"] = stat(S, "key down from under 1 tile/s to 90 % of that hold's speed, all films", "s")
    M["jump_height"] = stat([h for h, _ in J], "jump key down edge: the highest rise of Feel's y in 1.2 s, all films", "tiles")
    M["jump_length_at_run"] = stat([L for _, L in J if L], "x travelled from the press until back within .5 tile of the start height, side key held, over 8 tiles/s", "tiles")
    dmg, gaps, first5, runs = [], [], [], {}
    for p in sorted(glob.glob(os.path.join(HERE, "runs", "20261220_18*.ticks.jsonl"))):
        name = os.path.basename(p)[:15]
        if name not in TICKS: continue
        t0, T, H = hits(p)
        dmg += [hi - lo for _, hi, lo in H]; gaps += [b[0] - a[0] for a, b in zip(H, H[1:]) if b[0] - a[0] < 3]
        runs[name] = dict(film=TICKS[name][0], what=TICKS[name][1], start_life=round(T[0][1] or 0), seconds=round(T[-1][0] - t0, 1),
                          hits=[dict(t=round(t - t0, 2), life=f"{hi:.0f} -> {lo:.0f}") for t, hi, lo in H], dead=bool(T[-1][2] or (T[-1][1] or 1) <= 0))
    M["hit_damage"] = stat(dmg, "life drops >= 6 within .3 s in the live tick traces (kinds mixed: zombies and Demon Eyes, not told apart per hit)", "life")
    M["hit_gap_under_3s"] = stat(gaps, "seconds between two hits under 3 s apart; the smallest bounds the time I cannot be hit again from above", "s")
    M["hit_gap_min"] = dict(value=round(min(gaps), 2) if gaps else None, n=len(gaps), how="the smallest gap between two hits in the traces")
    M["live_runs"] = runs
    if os.path.exists(os.path.join(HERE, "calib_by_eye.json")): M.update(json.load(open(os.path.join(HERE, "calib_by_eye.json"), encoding="utf8")))
    json.dump(M, open(OUT, "w", encoding="utf8"), indent=1)
    for k, v in M.items():
        if not k.startswith("_") and k != "live_runs": print(k, {a: b for a, b in v.items() if a != "how"} if isinstance(v, dict) else v)
    return M


if __name__ == "__main__":
    if sys.argv[1:2] == ["feel"]:
        for f in sys.argv[2:]: feel(f)
    else: main()
