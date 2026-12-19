"""core/film_test.py   The walker's ground rules against the player's own film. Reads films and key logs only: no game, no key.

    film_test.py                  the tables (senses the film first if the cache is empty: about 20 minutes)
    film_test.py sense            only fill the cache            film_test.py masks       write real_masks.npz again
    film_test.py moments          the worst moments with film times
    --cache DIR                   where the sensed states are kept (default: the system's temp folder, film_test_cache)

What is tested, on what the live senses (limbs/game.py on a Film) give for player_08 (new character to the first boss, with keys):
  1. agent.ahead() open loop: at every look while the player holds left or right, what would I have done, against what they did.
  2. walk()'s blocked rule (under 1 tile/s for .25 s = jump), against a second, independent measure of movement.
  3. How much of the ground ahead is unknown / pit / known; real windows for the practice world (real_masks.npz).

Time: the key log's t and the film's picture time are the same clock (watch_player.py writes both from time.time() - begin).
"""
import json, math, os, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "limbs")); sys.path.insert(0, HERE)

FOLDER = "E:/Claude Play Games/videos"; FILM = "player_08"
CACHE = sys.argv[sys.argv.index("--cache") + 1] if "--cache" in sys.argv else os.environ.get("FILM_TEST_CACHE", os.path.join(tempfile.gettempdir(), "film_test_cache"))
# film seconds, chosen from a picture every 30 s and the share of time a side key is held (player_04 is never opened)
STRETCHES = [(240, 330), (330, 700), (700, 1000), (1200, 1500), (2200, 2400), (2520, 2850), (3840, 4320), (6000, 6300), (7020, 7150)]
# Until minute 40 the player walks as I do. Then: a balloon (jumps of 10 rows), from minute 55 fast boots and a Flying Carpet.
HIGH = {"player_08": 800, "player_09": 800}    # these two were filmed on the 1920 x 1200 screen and squeezed into 1280 x 720: a tile is 10.67 points wide
                                                # but 9.6 high, and the ground reader (square tiles) lays its rows half a tile off. Stretched back to 800 rows, the middle 720 kept.
ROWS = 68                                       # the reader gives 66 or 67 rows of 119 tiles; kept in one block
PX = 1280 / 120                                 # film points per tile


# ---------------------------------------------------------------- the senses on the film, kept
def sense(start, end, film=FILM):
    """Every look of the live senses from `start` to `end`, and a second measure of my movement that shares nothing with Feel
    but the pictures: whole picture, half size, phase correlation with the look before (limbs/player_motion.py)."""
    import game
    high = HIGH.get(film, 720)

    class Film(game.Film):
        def look(self):
            for _ in range(self.every):
                f = next(self.frames, None)
                if f is None:
                    self.over = True; return
                while f.time < self.start:
                    f = next(self.frames)
            self.raw = f.to_ndarray(format="rgb24")[:, :1280]; self.time = f.time
            self.all = self.raw if high == 720 else np.ascontiguousarray(f.reformat(width=f.width, height=high, format="rgb24").to_ndarray()[(high - 720) // 2:(high + 720) // 2, :1280])
            self.all = np.ascontiguousarray(self.all); self.h, self.w = self.all.shape[:2]

    g = game.Game(source=Film(f"{FOLDER}/{film}.mkv", start, every=1)); g.full = max(1, g.full); rows = []; grids = []; ats = []; gi = []; ph = []; prev = None
    r0, r1, c0, c1 = 88, 664, 64, 1216; h, w = (r1 - r0) // 2, (c1 - c0) // 2; mask = np.ones((h, w), np.float32); mask[(300 - r0) // 2:(420 - r0) // 2, (595 - c0) // 2:(685 - c0) // 2] = 0     # 288 x 576: quick to transform; my own figure out
    win = np.outer(np.hanning(h), np.hanning(w)).astype(np.float32) * mask
    try:
        while True:
            s = g.sense()
            if s.t > end: break
            a = g.s.all; q = a[r0:r1:2, c0:c1:2, :2].sum(2, dtype=np.float32); F = np.fft.rfft2((q - q.mean()) * win); dx = dy = pk = 0.0
            if prev is not None:
                X = prev * np.conj(F); X /= np.abs(X) + 1e-6; c = np.fft.irfft2(X, s=(h, w)); i = np.unravel_index(int(c.argmax()), c.shape); pk = float(c[i]); sub = []
                for ax, n in ((0, h), (1, w)):
                    lo, hi = list(i), list(i); lo[ax] = (i[ax] - 1) % n; hi[ax] = (i[ax] + 1) % n; y0, y1, y2 = c[tuple(lo)], c[i], c[tuple(hi)]; d = y0 - 2 * y1 + y2
                    v = i[ax] + ((y0 - y2) / (2 * d) if d else 0.0); sub.append(v - n if v > n / 2 else v)
                dx, dy = sub[1] * 2 / PX, sub[0] * 2 / PX                           # tiles I moved (the land slid the other way: prev * conj(new))
            prev = F
            raw = g.s.raw; b = raw[110:134, 1153:1176].astype(int); sky = float(((b[..., 2] > 200) & (b[..., 0] < 190) & (b[..., 1] > 130)).mean())
            rows.append((s.t, s.x, s.y, s.vx, s.vy, len(s.foes), sky, float(raw[60:200, 300:1000].mean()), dx, dy, pk))
            if s.grid is not None:
                G = np.full((ROWS, 119), 4, np.int8); k = np.asarray(s.grid)[:ROWS, :119]; G[:k.shape[0], :k.shape[1]] = k
                grids.append(G); ats.append(s.at); gi.append(len(rows) - 1); ph.append(tuple(float(v) for v in g.ground.at))
    except EOFError:
        pass
    g.close(); return dict(look=np.array(rows, np.float64), grid=np.array(grids, np.int8), at=np.array(ats, np.int32), gi=np.array(gi, np.int32), phase=np.array(ph, np.float32))


def cached(start, end, film=FILM, make=True):
    os.makedirs(CACHE, exist_ok=True); f = os.path.join(CACHE, f"{film}_h{HIGH.get(film, 720)}_{start}_{end}.npz")
    if not os.path.exists(f):
        if not make: return None
        print(f"sensing {film} {start}-{end} s ...", flush=True); np.savez_compressed(f, **sense(start, end, film))
    z = np.load(f); return {k: z[k] for k in z.files}


def keys(film=FILM):
    f = os.path.join(CACHE, f"{film}_keys.npz")
    if not os.path.exists(f):
        os.makedirs(CACHE, exist_ok=True); t, side, jump, down, hook, use = [], [], [], [], [], []
        for line in open(f"{FOLDER}/{film}.jsonl"):
            q = json.loads(line); k = q["keys"]; t.append(q["t"]); side.append(("right" in k) - ("left" in k)); jump.append("jump" in k); down.append("down" in k); hook.append("hook" in k); use.append("use" in k)
        np.savez_compressed(f, t=np.array(t), side=np.array(side, np.int8), jump=np.array(jump), down=np.array(down), hook=np.array(hook), use=np.array(use))
    z = np.load(f); return {k: z[k] for k in z.files}


# ---------------------------------------------------------------- one stretch, ready to judge
CONDS = ["day", "night", "cave"]
NAME = ["day", "night", "cave", "day+", "night+", "cave+"]      # + = after minute 40 (LATER): the player has a balloon (jumps of 10 rows), from minute 55 fast boots and a Flying Carpet. Legs I do not have.
LATER = 2400
SKY, DAY = .25, 40.0                            # sky on the minimap: .4-.8 on the surface day and night, 0 below; upper picture: night 6-32, rain 51-61, day 77-200
EVERY = int(sys.argv[sys.argv.index("--every") + 1]) if "--every" in sys.argv else 3
LATE = float(sys.argv[sys.argv.index("--late") + 1]) if "--late" in sys.argv else .25


class Stretch:
    def __init__(self, start, end, K, film=FILM):
        z = cached(start, end, film); L = z["look"]; self.start, self.end = start, end
        self.t, self.x, self.y, self.vx, self.vy, self.nfoes, self.sky, self.light, self.ix, self.iy, self.ipk = L.T; n = len(self.t); self.n = n
        self.grid, self.at, self.gi, self.phase = z["grid"], z["at"], z["gi"], z["phase"]
        self.dt = np.diff(self.t, prepend=self.t[0] - 1 / 30)
        # the keys at each look: the last line of the log before it; no line within .15 s = the log was silent (chat, another window)
        kt = K["t"]; j = np.clip(np.searchsorted(kt, self.t, "right") - 1, 0, len(kt) - 1); ok = (self.t - kt[j] < .15) & (self.t >= kt[j])
        self.side = np.where(ok, K["side"][j], 0).astype(int); self.jump = np.where(ok, K["jump"][j], False); self.use = np.where(ok, K["use"][j], False); self.keyed = ok; self.K = K
        # where am I: sky on the minimap just over me = the surface (limbs/game.py sky()); light in the upper picture = day
        w = 31; pad = np.pad(self.sky, w // 2, mode="edge"); sky = np.median(np.lib.stride_tricks.sliding_window_view(pad, w), 1)
        pad = np.pad(self.light, w // 2, mode="edge"); light = np.median(np.lib.stride_tricks.sliding_window_view(pad, w), 1)
        self.cond = np.where(sky > SKY, np.where(light > DAY, 0, 1), np.where(sky < .03, 2, -1))
        self.row = np.where(self.cond >= 0, self.cond + (3 if start >= LATER else 0), -1)
        # on foot: the reader saw ground or a platform within 3 rows under my feet (my column or one beside) in the last second.
        # Without this the film's flights count as walking: from minute 55 the player rides a Flying Carpet, and floats with a balloon.
        g = []
        for j, i in enumerate(self.gi):
            r = int(math.floor(self.y[i])) - int(self.at[j][1]); c = int(math.floor(self.x[i])) - int(self.at[j][0]); G = self.grid[j]
            if 0 <= r < G.shape[0] - 3 and 1 <= c < G.shape[1] - 1 and np.isin(G[r:r + 3, c - 1:c + 2], (1, 2)).any(): g.append(self.t[i])
        g = np.array(g if g else [-9.0]); k = np.clip(np.searchsorted(g, self.t, "right") - 1, 0, None); self.foot = (self.t >= g[k]) & (self.t - g[k] <= 1.0)

    def floors(self, every=None, late=None):
        """Yield (i, floor) look by look, the floor as walk() would hold it. On a film the reader answers at once and six times
        a second; live it answers about twice a second and late. So: every 3rd reading, .25 s after its picture (--every, --late)."""
        from agent import Floor
        f = Floor(); every = every or EVERY; late = LATE if late is None else late; due = [(self.t[i] + late, j) for j, i in enumerate(self.gi) if j % every == 0]; k = 0
        for i in range(self.n):
            while k < len(due) and due[k][0] <= self.t[i]:
                j = due[k][1]; f.grid, f.at, f.t = self.grid[j], (int(self.at[j][0]), int(self.at[j][1])), self.t[i]; k += 1
            yield i, f

    def after(self, i, secs):
        """The look `secs` after look i, or None where the film has a hole."""
        j = int(np.searchsorted(self.t, self.t[i] + secs)); return j if j < self.n and self.t[j] - self.t[i] < secs + .4 else None

    def kept(self, i, secs=1.5, tiles=3.0):
        """Did the player keep going the same way for the next `secs`? True / False / None (the log or the film has a hole there)."""
        K = self.K; a, b = np.searchsorted(K["t"], [self.t[i], self.t[i] + secs]); j = self.after(i, secs)
        if b - a < 40 * secs or j is None: return None
        return bool((K["side"][a:b] == self.side[i]).mean() >= .8 and (self.x[j] - self.x[i]) * self.side[i] >= tiles)

    def jumped(self, i, before=.4, after=.9):
        K = self.K; a, b = np.searchsorted(K["t"], [self.t[i] - before, self.t[i] + after]); return bool(K["jump"][a:b].any())

    def fell(self, i, secs=2.0):
        """Rows my feet went down within `secs` after look i (the most)."""
        j = self.after(i, secs); return float(self.y[i:(j or i) + 1].max() - self.y[i])


def stretches(K=None):
    K = K or keys(); return [Stretch(a, b, K) for a, b in STRETCHES]


# ---------------------------------------------------------------- 1. ahead(), open loop, as walk() calls it
def judge_walk(S):
    """walk()'s ground part on the film's looks while the player holds a side key (each hold = one walk): my speed the middle of
    five looks, ahead() closed for .9 s after a 'jump', a hop not within .25 s of a jump, blocked = a bump.
    -> the verdict of ahead() at each look (None: no key), and the acts walk() would have made: (look, what, notes).
    A stop ends a real walk; the film goes on, so I go on judging and count the same stop once a second at most."""
    import agent, inspect
    vy_too = "vy" in inspect.signature(agent.ahead).parameters; v = [None] * S.n; acts = []; side = 0
    for i, f in S.floors():
        if not S.side[i] or S.side[i] != side or S.dt[i] > .5:
            side = int(S.side[i]); still = 0.0; jumps = 0; jump_till = hold_gap = stop_ref = -1.0; last = i; best = S.x[i]; vxs = []; was_back = False; continue
        now = S.t[i]; dt = max(1e-3, now - S.t[last]); vxs = (vxs + [S.vx[i]])[-5:]; vx = sorted(vxs)[len(vxs) // 2]
        raw = agent.ahead(f, S.x[i], S.y[i], vx, side, S.vy[i]) if vy_too else agent.ahead(f, S.x[i], S.y[i], vx, side); v[i] = raw; what = raw if now > hold_gap else "walk"
        if what in ("sea", "sheer drop") and now > stop_ref: acts.append((i, what, dict(getattr(agent, "SAW", {})) if what == "sheer drop" else {})); stop_ref = now + 1.0
        if what in ("jump", "pool"): jump_till = now + .45; hold_gap = now + .9; acts.append((i, what, {}))
        if what in ("hop", "hop high") and now > jump_till + .25: jump_till = now + (.15 if what == "hop" else .45); acts.append((i, "hop", {}))
        if what == "back" and not was_back: acts.append((i, what, {}))
        was_back = what == "back"
        moved = abs(S.x[i] - S.x[last]) / dt; still = still + dt if moved < 1.0 and now > jump_till else 0.0
        if abs(S.x[i] - best) > 1.5: best = S.x[i]; jumps = 0
        if still > .25:
            acts.append((i, "blocked" if jumps >= 3 else "bump", {})); jumps = 0 if jumps >= 3 else jumps + 1; jump_till = now + .4; still = 0.0
        last = i
    return v, acts


def falls(S, least=4.0):
    """Real drops the player took on foot: my feet went down `least` tiles or more in one go, a side key held when it began.
    -> (look where it began, tiles fallen, walked off (no jump key in the second before))."""
    out = []; i = 1; vy = np.diff(S.y, prepend=S.y[0]) / np.maximum(S.dt, 1e-3)
    while i < S.n:
        if vy[i] > 6 and S.dt[i] < .2:
            a = i
            while i < S.n and vy[i] > 3 and S.dt[i] < .2: i += 1
            h = S.y[i - 1] - S.y[a - 1]
            if h >= least and S.side[a] and S.keyed[a] and S.foot[a - 1]:
                k0 = np.searchsorted(S.K["t"], S.t[a] - 1.0); k1 = np.searchsorted(S.K["t"], S.t[a]); out.append((a, float(h), not S.K["jump"][k0:k1].any()))
        else: i += 1
    return out


# ---------------------------------------------------------------- 2. blocked = under 1 tile/s for .25 s
def judge_blocked(S, slow=1.0, wait=.25):
    """walk()'s rule alone on the film's looks -> events (look, tiles the second measure says I moved in the .3 s before, the same
    after, how sure the second measure was)."""
    ev = []; still = 0.0; jump_till = -1.0; last = None; side = 0
    for i in range(S.n):
        if not S.side[i] or S.side[i] != side or S.dt[i] > .5: side = S.side[i]; still = 0.0; last = i; continue
        dt = max(1e-3, S.t[i] - S.t[last]); moved = abs(S.x[i] - S.x[last]) / dt; still = still + dt if moved < slow and S.t[i] > jump_till else 0.0; last = i
        if still > wait:
            a, b = np.searchsorted(S.t, [S.t[i] - .3, S.t[i] + .3]); m = slice(a + 1, i + 1); sure = S.ipk[m].min() if i > a else 0
            ev.append((i, float(S.ix[m].sum()) * side, float(S.ix[i + 1:b + 1].sum()) * side, float(sure))); jump_till = S.t[i] + .4; still = 0.0
    return ev


# ---------------------------------------------------------------- 3. what the reader knows of the ground ahead
def windows(S):
    """Each ground reading: the 14 x 41 window from my feet row down, and Floor.drop for the 20 columns ahead (the way I walk; both ways when
    no key is held) from the row ahead() uses (feet + base). -> list of (look, window, counts [None, PIT, wall, floor], base kind)."""
    from agent import Floor, PIT
    out = []; f = Floor()
    for j, i in enumerate(S.gi):
        f.grid, f.at = S.grid[j], (int(S.at[j][0]), int(S.at[j][1])); feet = int(round(S.y[i])); col = int(math.floor(S.x[i])); r, c = feet - f.at[1], col - f.at[0]
        W = np.full((14, 41), 4, np.int8); G = S.grid[j]; r0, r1, c0, c1 = max(0, r), min(G.shape[0], r + 14), max(0, c - 20), min(G.shape[1], c + 21)
        if r1 > r0 and c1 > c0: W[r0 - r:r1 - r, c0 - (c - 20):c1 - (c - 20)] = G[r0:r1, c0:c1]
        base = f.drop(col, feet, down=20); kind = "none" if base is None else "pit" if base == PIT else "air" if base > 1 else "ground"; row = feet + (base if kind == "ground" else 0); n = [0, 0, 0, 0]
        for side in ([int(S.side[i])] if S.side[i] else [-1, 1]):
            for k in range(1, 21):
                d = f.drop(col + side * k, row); n[0 if d is None else 1 if d == PIT else 2 if d < 0 else 3] += 1
        out.append((i, W, n, kind))
    return out


def standing(S):
    """Coordinates: readings taken while I stand or walk on the ground (no jump, down or hook key for a second, no rise or fall).
    -> list of (part of a tile of y, tiles 3 columns beside me in the rows floor(y) - 2 .. + 2, x - at[0] + phase - 60, where, the same tiles of my own column)."""
    out = []; K = S.K
    for j, i in enumerate(S.gi):
        a, b = np.searchsorted(K["t"], [S.t[i] - 1.0, S.t[i] + .1])
        if b - a < 40 or K["jump"][a:b].any() or K["down"][a:b].any() or K["hook"][a:b].any() or abs(S.vy[i]) > .5 or i < 15 or abs(S.y[i] - S.y[i - 15]) > .2: continue
        r = int(math.floor(S.y[i])) - int(S.at[j][1]); c = int(math.floor(S.x[i])) - int(S.at[j][0]); G = S.grid[j]
        if 3 <= r < G.shape[0] - 3: out.append((S.y[i] % 1, [int(G[r + k, c + 3]) for k in range(-2, 3)], S.x[i] - S.at[j][0] + S.phase[j][0] - 60, int(S.cond[i]), [int(G[r + k, c]) for k in range(-2, 3)]))
    return out


# ---------------------------------------------------------------- the tables
def lag(SS, K):
    """Key log against film time: the side key against my speed (second measure), on a 100 Hz grid; the shift that fits best."""
    cc = np.zeros(61)
    for S in SS:
        g = np.arange(S.t[0], S.t[-1], .01); ok = (S.dt < .1) & (S.ipk > .05); v = np.interp(g, S.t[ok], (S.ix / np.maximum(S.dt, 1e-3))[ok]); k = np.interp(g, K["t"], K["side"].astype(float)); v -= v.mean(); k -= k.mean()
        for n, L in enumerate(range(-30, 31)): cc[n] += float(np.dot(k[30:-30], v[30 + L:len(v) - 30 + L]))
    return (int(cc.argmax()) - 30) / 100, cc / cc.max()


def report(moments=False):
    import agent, hashlib, time
    K = keys(); SS = stretches(K); stand = []; DEEP = agent.SAFE_DROP; RW = [c for c in (0, 2, 1, 3, 5, 4) if any((S.row == c).any() for S in SS)]
    per = {c: dict(min=0.0, flown=0.0, calls={}, acts=[], pj=0, pjm=0, falls=[], blk=[], spd=[], spd2=[], spd3=[], win=[]) for c in range(6)}
    for S in SS:
        v, acts = judge_walk(S); held = (S.side != 0) & S.foot; flown = (S.side != 0) & ~S.foot; d = np.minimum(S.dt, .2); rise = S.jump & ~np.roll(S.jump, 1); F = falls(S); B = judge_blocked(S); W = windows(S); stand += standing(S)
        step = np.abs(np.diff(S.x, prepend=S.x[0])) / np.maximum(S.dt, 1e-3); ind = np.abs(S.ix) / np.maximum(S.dt, 1e-3); press = np.array([S.t[i] for i, w, _ in acts if w in ("jump", "pool", "hop", "bump", "blocked")])
        for c in range(6):
            m = held & (S.row == c); p = per[c]; p["min"] += d[m].sum() / 60; p["flown"] += d[flown & (S.row == c)].sum() / 60; p["pj"] += int((rise & m).sum())
            for i in np.nonzero(m)[0]:
                if v[i] is not None: p["calls"][v[i]] = p["calls"].get(v[i], 0) + 1
            for i in np.nonzero(rise & m)[0]: p["pjm"] += bool(len(press) and np.abs(press - S.t[i]).min() < .6)
            p["spd"] += list(np.abs(S.vx[m & (S.dt < .1)])); p["spd2"] += list(ind[m & (S.dt < .1) & (S.ipk > .05)]); p["spd3"] += list(step[m & (S.dt < .1)])
        for i, w, note in acts:
            if S.row[i] >= 0 and S.foot[i]: per[S.row[i]]["acts"].append(dict(S=S, i=i, t=S.t[i], side=S.side[i], w=w, note=note, kept=S.kept(i), pj=S.jumped(i), pj_after=S.jumped(i, 0, 1.2), fell=S.fell(i), rose=(lambda j: None if j is None else float(S.y[i] - S.y[j]))(S.after(i, 1.5))))
        for a, h, walked in F:
            if S.row[a] >= 0:
                b = np.searchsorted(S.t, S.t[a] - 1.5); said = {x for x in v[b:a + 1] if x}; per[S.row[a]]["falls"].append((S, a, h, walked, said))
        for i, before, after, sure in B:
            if S.row[i] >= 0 and S.foot[i]: per[S.row[i]]["blk"].append((S, i, before, after, sure))
        for i, Wd, n, kind in W:
            if S.row[i] >= 0 and S.foot[i]: per[S.row[i]]["win"].append((S.t[i], Wd, n, kind, bool(S.side[i])))
    L, cc = lag(SS, K); st = np.array([q[0] for q in stand]); tl = np.array([q[1] for q in stand]); ex = np.array([q[2] for q in stand]); own = np.array([q[4] for q in stand]); src = open(agent.__file__, "rb").read()
    print(f"agent.py as of {time.strftime('%d %b %H:%M', time.localtime(os.path.getmtime(agent.__file__)))} (md5 {hashlib.md5(src).hexdigest()[:8]}): SAFE_DROP {agent.SAFE_DROP}, PIT_AIR {agent.PIT_AIR}, LAG {agent.LAG}. The floor: every {EVERY}rd reading, {LATE} s late.")
    print(f"FILM {FILM}: {len(SS)} stretches, {sum(S.t[-1] - S.t[0] for S in SS) / 60:.0f} film minutes sensed, {sum(S.n for S in SS)} looks ({np.median(np.concatenate([S.dt for S in SS])) * 1000:.0f} ms apart), {sum(len(S.gi) for S in SS)} ground readings")
    print(f"\nTIME   side key against my speed: best fit when the film is read {L:+.2f} s after the key log (correlation at -.2 -.1 0 +.1 +.2 +.3 s: {' '.join(f'{cc[30 + k]:.2f}' for k in (-20, -10, 0, 10, 20, 30))})")
    print(f"PLACE  {len(st)} readings standing or walking on the ground. Part of a tile of State.y: quartiles {np.percentile(st, 25):.2f} {np.percentile(st, 50):.2f} {np.percentile(st, 75):.2f}; within .15 of a whole number {np.mean((st < .15) | (st > .85)):.0%} (feet on a tile border would be all of them)")
    for k in range(5):
        col = tl[:, k]; mine = own[:, k]; print(f"       row floor(y){k - 2:+d}: 3 columns beside me solid/platform {np.isin(col, (1, 2)).mean():4.0%} empty {(col == 0).mean():4.0%} unknown {(col == 4).mean():4.0%} | my own column solid/platform {np.isin(mine, (1, 2)).mean():4.0%} empty {(mine == 0).mean():4.0%} unknown {(mine == 4).mean():4.0%}")
    print(f"       x - at[0] + reader's phase - 60 (0 = I am the middle of the picture): median {np.median(ex):+.2f}, 5th..95th {np.percentile(ex, 5):+.2f}..{np.percentile(ex, 95):+.2f}")

    print("\n1. ahead() OPEN LOOP, as walk() calls it while the player holds a side key and is on foot (min = minutes of that)")
    names = sorted({k for c in RW for k in per[c]["calls"]}, key=lambda k: -sum(per[c]["calls"].get(k, 0) for c in RW))
    print(f"{'':7} {'min':>5} {'(in the air, left out)':>22} {'calls':>6} | verdicts %: " + "  ".join(f"{k:>10}" for k in names))
    for c in RW:
        p = per[c]; n = max(1, sum(p["calls"].values())); print(f"{NAME[c]:7} {p['min']:5.1f} {p['flown']:22.1f} {n:6d} |             " + "  ".join(f"{100 * p['calls'].get(k, 0) / n:10.2f}" for k in names))
    print(f"\n   STOPS ('sheer drop', 'sea'; the same stop once a second at most)       the player then, in the next 1.5 s:")
    print(f"{'':7} {'stops':>5} {'/min':>5} | {'stopped/turned':>14} | went on: {'and fell >' + str(DEEP):>11} {'with a jump':>11} {'just walked':>11} = FALSE {'/min':>5} | {'film hole':>9} | of them 'sea'")
    for c in RW:
        p = per[c]; m = max(p["min"], 1e-9); A = [a for a in p["acts"] if a["w"] in ("sheer drop", "sea")]; on = [a for a in A if a["kept"]]; deep = [a for a in on if a["fell"] > DEEP]; jm = [a for a in on if a["fell"] <= DEEP and a["pj_after"]]; fs = [a for a in on if a["fell"] <= DEEP and not a["pj_after"]]
        p["fs"], p["fsj"], p["stops"] = fs, jm, A
        print(f"{NAME[c]:7} {len(A):5d} {len(A) / m:5.1f} | {sum(1 for a in A if a['kept'] is False):14d} |          {len(deep):11d} {len(jm):11d} {len(fs):11d}         {len(fs) / m:5.1f} | {sum(1 for a in A if a['kept'] is None):9d} | {sum(1 for a in A if a['w'] == 'sea')}")
    print(f"\n   JUMP KEY: what walk() would press, against the player's own presses")
    print(f"{'':7} | {'pit jumps':>9} {'/min':>5} {'pl.jumped':>9} | {'hops':>5} {'/min':>5} {'pl.jumped':>9} {'ground rose 1.5+':>16} | {'bumps':>5} {'/min':>5} | {'all /min':>8} | {'player /min':>11} {'of them matched by mine':>23} | {'back':>4} {'pl. went on':>11}")
    for c in RW:
        p = per[c]; m = max(p["min"], 1e-9); A = p["acts"]; J = [a for a in A if a["w"] in ("jump", "pool")]; H = [a for a in A if a["w"] == "hop"]; Bm = [a for a in A if a["w"] in ("bump", "blocked")]; Bk = [a for a in A if a["w"] == "back"]
        p["fj"] = [a for a in J if not a["pj"]]; p["fh"] = [a for a in H if not a["pj"] and (a["rose"] or 0) < 1.5]; p["fb"] = [a for a in Bk if a["kept"]]
        print(f"{NAME[c]:7} | {len(J):9d} {len(J) / m:5.1f} {sum(a['pj'] for a in J):9d} | {len(H):5d} {len(H) / m:5.1f} {sum(a['pj'] for a in H):9d} {sum(1 for a in H if (a['rose'] or 0) >= 1.5):16d} | {len(Bm):5d} {len(Bm) / m:5.1f} | {(len(J) + len(H) + len(Bm)) / m:8.1f} | {p['pj'] / m:11.1f} {p['pjm'] / max(1, p['pj']):23.0%} | {len(Bk):4d} {len(p['fb']):11d}")
    print("   pl.jumped: the player's jump key from .4 s before to .9 s after mine. matched: mine within .6 s of theirs.")
    print(f"\n   REAL DROPS the player took with a side key held (feet down 4 rows or more in one go); what ahead() said in the 1.5 s before:")
    for c in RW:
        for lo, hi, name in ((4, DEEP + .5, f"4-{DEEP} rows (walk is right)"), (DEEP + .5, 999, f"more than {DEEP} rows (a pit to me)")):
            q = [f for f in per[c]["falls"] if lo <= f[2] < hi]; w = [f for f in q if f[3]]; warned = [f for f in w if f[4] & {"jump", "sheer drop", "back"}]
            print(f"   {NAME[c]:7} {name:30} {len(q):3d}, walked off {len(w):3d}: ahead() never warned {len(w) - len(warned):3d}, said jump / sheer drop / back {len(warned):3d}")

    print("\n2. BLOCKED RULE alone (step speed under 1 tile/s for .25 s while a side key is held -> a jump). The second measure of movement decides what was true:")
    print(f"{'':7} {'min':>5} {'events':>6} {'/min':>5} | {'really still':>12} {'(pl. jumped)':>12} {'(using item)':>12} | {'really moving':>13} {'/min':>5} | {'slow, unclear':>13}")
    for c in RW:
        p = per[c]; m = max(p["min"], 1e-9); B = p["blk"]; still = [b for b in B if abs(b[2]) < .15]; mov = [b for b in B if b[2] >= .6]; p["mov"] = mov
        print(f"{NAME[c]:7} {p['min']:5.1f} {len(B):6d} {len(B) / m:5.1f} | {len(still):12d} {sum(1 for b in still if b[0].jumped(b[1], .3, 1.0)):12d} {sum(1 for b in still if b[0].use[b[1]]):12d} | {len(mov):13d} {len(mov) / m:5.1f} | {len(B) - len(still) - len(mov):13d}")
    print("   really still: under .15 tile in the .3 s before (second measure). really moving: .6 tile or more (2 tiles/s).")
    print("\n   SPEED while a side key is held, tiles/s (the practice world runs 11): share under 1, then 10th 25th 50th 75th 90th 99th")
    for c in RW:
        for name, key in (("State.vx", "spd"), ("|step of x| / dt", "spd3"), ("second measure", "spd2")):
            a = np.array(per[c][key]) if per[c][key] else np.zeros(1); print(f"   {NAME[c]:7} {name:17} n {len(a):6d}  under 1: {np.mean(a < 1):4.0%}   {'  '.join(f'{x:5.1f}' for x in np.percentile(a, [10, 25, 50, 75, 90, 99]))}")

    print("\n3. THE GROUND AHEAD per reading: Floor.drop for the 20 columns ahead, from the row ahead() uses")
    print(f"{'':7} {'readings':>8} | {'unknown':>8} {'PIT':>6} {'wall':>6} {'floor':>6} | under me: {'ground':>7} {'unknown':>8} {'in air':>7} {'pit':>5} | unknown tiles in the 14 x 41 window")
    for c in RW:
        W = per[c]["win"]; n = np.array([w[2] for w in W]).sum(0) if W else np.zeros(4); tot = max(1, n.sum()); kinds = [w[3] for w in W]; N = max(1, len(W)); dark = np.mean([(w[1] == 4).mean() for w in W]) if W else 0
        print(f"{NAME[c]:7} {len(W):8d} | {n[0] / tot:8.1%} {n[1] / tot:6.1%} {n[2] / tot:6.1%} {n[3] / tot:6.1%} |           {kinds.count('ground') / N:7.1%} {kinds.count('none') / N:8.1%} {kinds.count('air') / N:7.1%} {kinds.count('pit') / N:5.1%} | {dark:.1%}")
    if moments:
        tm = lambda a: f"{a['t']:.1f}{'<' if a['side'] < 0 else '>'}"
        print("\nMOMENTS (film seconds; < left, > right)")
        for c in RW:
            p = per[c]
            for name, E in (("false stop (just walked on)", p["fs"]), ("stop, the player went on with a jump", p["fsj"]), ("pit jump, the player did not jump", p["fj"]), ("hop, no jump by the player and no rise", p["fh"]), ("back, the player went on", p["fb"])):
                print(f"   {NAME[c]} {name}: {len(E)}:", " ".join(tm(a) + ("s" if a["w"] == "sea" else "") for a in E[:50]))
                for a in E[:6]:
                    if a["note"]: print(f"        {a['t']:7.1f} far {a['note'].get('far')} pit {a['note'].get('pit')} flat {a['note'].get('flat')} wall {a['note'].get('wall')} vx {a['note'].get('vx')} prof " + " ".join("?" if d is None else "P" if d == agent.PIT else str(d) for d in a["note"].get("prof", [])))
            print(f"   {NAME[c]} blocked while really moving:", " ".join(f"{b[0].t[b[1]]:.1f}({b[2]:.1f})" for b in p["mov"][:50]))
            print(f"   {NAME[c]} falls (rows, w = walked off / j = jumped off, then what ahead() said):", " ".join(f"{f[0].t[f[1]]:.1f}:{f[2]:.0f}{'w' if f[3] else 'j'}[{','.join(sorted(f[4]))}]" for f in p["falls"]))
    return per


def masks(per=None, path=os.path.join(HERE, "real_masks.npz"), most=3000):
    """Real windows for the practice world: 14 rows from my feet row down x 41 columns centred on me, the reader's tile values
    (0 empty, 1 solid, 2 platform, 3 water, 4 unknown) as int8; arrays day, night, cave, and the film second of each (day_t ...)."""
    per = per or report(); out = {}
    for c in range(3):
        W = sorted(per[c]["win"] + per[c + 3]["win"], key=lambda w: w[0]); pick = np.linspace(0, len(W) - 1, min(most, len(W))).astype(int) if W else []
        out[CONDS[c]] = np.array([W[i][1] for i in pick], np.int8).reshape(-1, 14, 41); out[CONDS[c] + "_t"] = np.array([W[i][0] for i in pick], np.float32)
    np.savez_compressed(path, **out); print("\nsaved", path, {k: v.shape for k, v in out.items() if not k.endswith("_t")})


if __name__ == "__main__":
    a = [x for i, x in enumerate(sys.argv[1:], 1) if not x.startswith("--") and not sys.argv[i - 1].startswith("--")]
    if a and a[0] == "sense":
        for s, e in ([(int(a[i]), int(a[i + 1])) for i in range(1, len(a), 2)] or STRETCHES): cached(s, e)
    elif a and a[0] == "masks": masks()
    else: report(moments=bool(a and a[0] == "moments"))
