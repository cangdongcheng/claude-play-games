"""forward.py: my sense of my own body. Where am I now, where shall I be in half a second and in one, and what is there.

The player, 18 Dec: "human does this subconsciously, and we adapt to our own action, and this feedback must be quick".
Three parts, as in a person:
1. Efference copy: every key I send is kept. A model of my legs (the game's rules, as world.py) moves a copy of me with them.
2. Filter: my eyes are late (about .14 s) and shaky. A Kalman filter for each axis joins the model's guess with each picture.
   A picture that disagrees by more than 4 sigma is not believed (gate); many in a row mean I was moved: start again from the eyes.
3. Adaptation: every quarter second I replay the last 0.5 s and 1 s with the keys I really sent, from where I was then,
   and compare with where my eyes find me now. The error nudges the model's numbers (normalised least mean squares, small steps).
   When the filter's surprise suddenly grows (CUSUM on the normalised innovation), I learn ten times faster for 3 s: new boots, water, another game.
And it looks ahead (look()): with the keys I hold now, where am I in 0.5 s and 1 s, where do I land, how far do I fall, and is the floor known.

Units outside: tiles and seconds, x right, y down, my place is the middle of my feet. Inside the model: points (16 a tile) and steps (60 a second), as the game.
Not modelled: rope, hook, being hit (knockback): those times are left out of learning.
"""
import math, os
import numpy as np
from atlas import MID
from gear import NOW
from world import SOLID, PLATFORM, WATER, DARK, HALF, HIGH

P0 = dict(push=.08, slow=.2, run=3.0, g=.4, jump=5.01, hold=15.0, fast=10.0, lag=0.)   # the game's numbers (world.py); what I believe before learning.
LEARN = tuple(P0)                                  # lag: seconds my eyes are later than I think (practice: up to .05 either way); learned like the rest, in steps of .02 s
R_EYE = .06 ** 2                                   # tiles²: how much one picture of my place shakes (shake .04, read jitter)
Q_BASE = 4.0                                       # (tiles/s²)² per second: how much the model may be wrong between pictures
GATE = 16.0                                        # 4 sigma
MU, MU_FAST = 1., 1.                               # 0: do not learn (a test switch)
PRIOR = np.array([.1 ** 2] * 7 + [.02 ** 2])       # how unsure I am of my numbers at first: 15 % each, the lag .03 s
FORGET = .998                                      # each replay counts a little less than the next: memory about 500 replays, two minutes
R_REPLAY = .12 ** 2                                # tiles²: how far a replay misses for reasons that are no number of mine
KNOCK = (4.5, 3.5)                                 # points per step a blow throws me sideways and up (world.py; live: to be measured)
HORIZONS = (.5, 1.0)                               # how far ahead I measure my errors
TEACH = (.25, .5)                                  # how far back I replay to learn: short, so a wall my map lacks spoils little
HUBER = .3                                         # tiles: a bigger error counts only this much (it may be my map, not my legs), but it still counts


class Copy:
    """One copy of me in the model, in points."""
    __slots__ = ("x", "y", "vx", "vy", "feet", "hold", "let", "spare", "top")

    def __init__(self, x=0., y=0., vx=0., vy=0., feet=True):
        self.x, self.y, self.vx, self.vy, self.feet = x, y, vx, vy, feet; self.hold = 0.; self.let = True; self.spare = NOW.again > 0; self.top = y

    def copy(self):
        c = Copy.__new__(Copy)
        for k in Copy.__slots__: setattr(c, k, getattr(self, k))
        return c


PATCH = True                               # kept for play 19 Dec (experiments.md: falls 3.8 -> 2.5 an hour); was a switch      # 1: "what if this floor is not there?" takes away the whole patch I never stood on, not only the tiles under my feet (19 Dec: 16 of 25 fall deaths, a misread patch up to 4 wide)


PATCHMAX = int(os.environ.get("PATCHMAX", 30))      # a patch this big is a real floor (my misreads are up to 4 x 4; 30 made me quit early: 149 of 180 caves "nothing new in reach")


def patch(atlas, under, most=PATCHMAX):
    """The tiles I never stood on joined to these (4-neighbours), up to most: my eyes misread patches, not single tiles."""
    k, sure = atlas.kind, atlas.sure; got = set(under); todo = list(under)
    while todo and len(got) < most:
        c, r = todo.pop()
        for q in ((c + 1, r), (c - 1, r), (c, r + 1), (c, r - 1)):
            C, R = q[0] + MID[0], q[1] + MID[1]
            if q not in got and 0 <= C < k.shape[0] and 0 <= R < k.shape[1] and k[C, R] not in (0, 3, 4) and not sure[C, R]:
                got.add(q); todo.append(q)
    return tuple(got)


class Land:
    """The atlas seen as the model needs it. dark_floor: may an unknown tile hold me? (the filter: yes, I stand on something; looking ahead: no)"""
    def __init__(self, atlas, dark_floor, skip=()):
        self.k = atlas.kind; self.dark = dark_floor; self.skip = set(skip)          # skip: tiles taken away ("what if this floor is not there?")
        self.seen = {}; self.W, self.H = self.k.shape; self.item = self.k.item       # a rollout asks the same few tiles thousands of times (72 % of a practice run, 19 Dec): remember them

    def tile(self, c, r):
        q = (c, r); v = self.seen.get(q)
        if v is None:
            if q in self.skip: v = 0
            else:
                c, r = c + MID[0], r + MID[1]
                v = self.item(c, r) if 0 <= c < self.W and 0 <= r < self.H else SOLID
            self.seen[q] = v
        return v

    def free(self, x, y):
        for c in range(int((x - HALF) // 16), int((x + HALF - .01) // 16) + 1):
            for r in range(int((y - HIGH) // 16), int((y - .01) // 16) + 1):
                if self.tile(c, r) == SOLID: return False
        return True

    def floor(self, x, y, drop):
        r = int(y // 16)
        for c in range(int((x - HALF) // 16), int((x + HALF - .01) // 16) + 1):
            k = self.tile(c, r)
            if k == SOLID or k == PLATFORM and not drop or k == DARK and self.dark: return True
        return False


def move(m, side, up, drop, p, land):
    """One step (1/60 s) of my legs: world.legs without rope and hook."""
    wet = land.tile(int(m.x // 16), int((m.y - 30) // 16)) == WATER
    speed, weight = (p["run"] / 2, p["g"] / 2) if wet else (p["run"], p["g"])
    if side:
        if m.vx * side < 0: m.vx += p["slow"] * side
        if m.vx * side < speed: m.vx = min(speed, m.vx * side + p["push"]) * side
    if not side or abs(m.vx) > speed:
        s = p["slow"] if m.feet else p["slow"] * .5; m.vx = max(0., abs(m.vx) - s) * (1 if m.vx > 0 else -1)
    if up:
        if m.let and (m.feet or wet):
            m.hold = p["hold"]; m.let = False
        elif m.let and m.spare and not m.feet:
            m.hold = float(NOW.again); m.let = m.spare = False; m.top = m.y
        if m.hold > 0:
            f = min(1., m.hold); m.hold = max(0., m.hold - 1)
            m.vy = -p["jump"] * (.6 if wet else 1) * f + (1 - f) * min(p["fast"], m.vy + weight)
    else:
        m.let = True; m.hold = 0.
    if m.hold <= 0:
        m.vy = min(p["fast"] / (2 if wet else 1), m.vy + weight)
    nx = m.x + m.vx
    if land.free(nx, m.y): m.x = nx
    elif m.feet and land.free(nx, m.y - 16) and land.free(m.x, m.y - 16): m.x = nx; m.y -= 16
    else: m.vx = 0.
    ny = m.y + m.vy
    if m.vy > 0:
        for r in range(int(math.ceil(m.y / 16 - 1e-6)), int(ny // 16) + 1):
            if land.floor(m.x, r * 16., drop):
                m.y = r * 16.; m.vy = 0.; m.feet = True; m.spare = NOW.again > 0; return True
        m.y = ny; m.feet = False
    else:
        if land.free(m.x, ny): m.y = ny
        else: m.vy = 0.; m.hold = 0.
        m.feet = False; m.top = min(m.top, m.y)
    return False


class Forward:
    def __init__(self, late=(.14, .045)):
        self.view, self.keys = late; self.p = dict(P0); self.sent = []; self.m = None; self.te = None
        self.P = [np.eye(2) * .1, np.eye(2) * .1]; self.misses = 0; self.g = 0.; self.alarm = -9; self.resets = 0
        self.cov = np.diag(PRIOR); self.hist = []; self.next = 0.; self.err = {h: [] for h in HORIZONS + TEACH}; self.free_since = 0.; self.gated = 0; self.n = 0

    # ---- what I sent
    def send(self, t, side, up, drop):
        """Every key leaves me at t and arrives at t + keys."""
        self.sent.append((t + self.keys, side, up, drop)); self.sent = self.sent[-200:]

    def keys_at(self, t):
        for q in reversed(self.sent):
            if q[0] <= t: return q[1:]
        return 0, False, False

    def run(self, m, t0, t1, p, land, keys=None):
        """Moves the copy m from t0 to t1 (seconds) with the keys I sent then, or with fixed keys."""
        n = max(0, int(round((t1 - t0) * 60)))
        for k in range(n):
            side, up, drop = keys or self.keys_at(t0 + (k + .5) / 60 - p["lag"]); move(m, side, up, drop, p, land)
        return m

    # ---- what I see
    def see(self, t, x, y, atlas, free=True):
        """A picture taken at t - view: my place x, y in tiles. free: nothing pushes me (no hit, rope or hook) since the last one."""
        te = t - self.view; land = Land(atlas, True); self.n += 1
        if self.m is None or te - self.te > 1.0:
            self.m = Copy(x * 16, y * 16); self.te = te; self.z = (te, x, y); self.P = [np.eye(2) * .1, np.eye(2) * .1]; return
        dt = te - self.te
        if dt <= 0: return
        last = self.z; self.z = (te, x, y)
        if not free:                                         # rope, hook, a blow: my model does not know these. Follow the eyes, learn nothing
            self.free_since = te; self.m.vx = .5 * self.m.vx + .5 * (x - last[1]) / dt * 16 / 60; self.m.vy = .5 * self.m.vy + .5 * (y - last[2]) / dt * 16 / 60
            self.m.x, self.m.y = x * 16, y * 16; self.m.feet = False; self.m.hold = 0.; self.te = te; self.misses = 0
            self.hist.append((te, x, y, self.m.copy(), False)); return
        self.run(self.m, self.te, te, self.p, land); self.te = te
        q = Q_BASE * (10 if te - self.alarm < 3 else 1); F = np.array([[1, dt], [0, 1]]); Q = q * np.array([[dt ** 3 / 3, dt ** 2 / 2], [dt ** 2 / 2, dt]])
        nis = 0.; ok = True; lost = False
        for a, z in ((0, x), (1, y)):
            P = F @ self.P[a] @ F.T + Q; pos = (self.m.x if a == 0 else self.m.y) / 16; r = z - pos; S = P[0, 0] + R_EYE; e = r * r / S; nis += min(e, GATE)
            if e > GATE:                                     # this picture is not believed on this axis
                self.gated += 1; self.P[a] = P                 # a replay may still learn from it: a wrong number of mine is exactly what makes my eyes disagree
                if a == 1 and abs(r) < 1.7 and abs(y - last[2]) < .3:      # a tile up or down while my eyes see me calm: my map was wrong (a step, a misread floor), not my legs
                    self.m.y = y * 16; self.m.vy = 0.; self.m.feet = True; self.maps = getattr(self, "maps", 0) + 1; ok = False
                else: lost = True
                continue
            K = P[:, 0] / S; dv = K[1] * r
            if a == 0: self.m.x += K[0] * r * 16; self.m.vx += dv * 16 / 60
            elif self.m.feet and abs(r) < .35: continue                  # standing: the floor knows my height better than my eyes
            else:
                self.m.y += K[0] * r * 16
                if not self.m.feet: self.m.vy += dv * 16 / 60
            self.P[a] = (np.eye(2) - np.outer(K, [1, 0])) @ P
        self.settle(land)
        self.misses = self.misses + 1 if lost else 0
        if self.misses > 5:                                  # six pictures in a row disagree: I was moved, or my model is lost. Start again from the eyes
            self.m = Copy(x * 16, y * 16, feet=self.m.feet); self.P = [np.eye(2) * .1, np.eye(2) * .1]; self.misses = 0; self.resets += 1; self.free_since = te; ok = False
        self.g = max(0., self.g + nis / 2 - 1.5)                           # CUSUM: the mean surprise per axis is 1 when the model is right
        if self.g > 25: self.alarm = te; self.g = 0.; self.cov = np.maximum(self.cov, np.diag(PRIOR))      # a surprise: I may have changed, believe my numbers less
        self.hist.append((te, x, y, self.m.copy(), ok)); self.hist = [h for h in self.hist if te - h[0] < 1.3]
        if te >= self.next:
            self.next = te + .25; self.learn(te, x, y, land)

    def settle(self, land):
        """My eyes see my feet a little off the floor (drift, shake). Where a floor is within .35 tiles and I do not move up or down fast, I stand on it:
        else the model starts inside the floor, or above it, and falls a tile where I stood still."""
        m = self.m; r = int(round(m.y / 16))
        if abs(m.y - r * 16) < .35 * 16 and abs(m.vy) < 1.5 and m.hold <= 0 and land.floor(m.x, r * 16., False) and land.free(m.x, r * 16.):
            m.y = r * 16.; m.vy = 0.; m.feet = True

    def learn(self, te, x, y, land):
        """Replays the last half second and second with the keys I really sent; nudges my numbers toward what my eyes saw."""
        rows, errs = [], []
        for h in sorted(set(HORIZONS + TEACH)):
            if te - h < self.free_since: continue
            start = min(self.hist, key=lambda q: abs(q[0] - (te - h)))
            if abs(start[0] - (te - h)) > .08 or not all(q[4] for q in self.hist if q[0] >= start[0]): continue
            base = self.run(start[3].copy(), start[0], te, self.p, land); e = np.array([x - base.x / 16, y - base.y / 16]); self.err[h].append((te, float(np.hypot(*e))))
            if h not in TEACH: continue
            seen = [q for q in self.hist if q[0] >= start[0]]; late = [q for q in seen if q[0] >= te - .2]
            push = {self.keys_at(q[0] - self.p["lag"])[0] for q in seen} - {0}
            if push and abs(late[-1][1] - late[0][1]) < .1 and abs(base.x / 16 - start[3].x / 16) > abs(x - start[3].x / 16) + .4:
                self.walls = getattr(self, "walls", 0) + 1; continue          # I pushed and stood: a wall my map lacks. My legs are not to blame
            size = float(np.hypot(*e)); e = e * min(1., HUBER / size) if size > 0 else e
            J = np.zeros((2, len(LEARN)))
            for j, k in enumerate(LEARN):
                p = dict(self.p); d = .02 if k == "lag" else .05
                if k == "lag": p[k] += d
                else: p[k] *= 1 + d
                m = self.run(start[3].copy(), start[0], te, p, land); J[:, j] = np.array([m.x - base.x, m.y - base.y]) / 16 / d      # per relative unit; the lag per second
            rows.append(J); errs.append(e)
        if not rows or not MU: return
        J = np.vstack(rows); e = np.concatenate(errs); C = self.cov                                   # recursive least squares: e ≈ J · change of my numbers
        S = J @ C @ J.T + R_REPLAY * np.eye(len(e)); K = C @ J.T @ np.linalg.inv(S); step = np.clip(K @ e, -.2, .2)
        self.cov = (C - K @ J @ C) / FORGET; self.cov = (self.cov + self.cov.T) / 2
        D = np.sqrt(np.minimum(1., PRIOR / np.diag(self.cov))); self.cov = D[:, None] * self.cov * D[None, :]          # no wind-up where nothing teaches: never less sure than at first
        for j, k in enumerate(LEARN):
            if k == "lag": self.p[k] = max(-.06, min(.06, self.p[k] + step[j]))
            else: self.p[k] = min(P0[k] * 2, max(P0[k] * .5, self.p[k] * (1 + step[j])))

    # ---- where I shall be
    def now(self, t, atlas):
        """My place and speed (tiles, tiles/s) when the key I send now arrives: the filtered picture, moved on with what I sent since."""
        if self.m is None: return None
        m = self.run(self.m.copy(), self.te, t + self.keys, self.p, Land(atlas, True)); return m.x / 16, m.vx * 3.75, m.y / 16, m.vy * 3.75, m

    def wall_backup(self, t, atlas, side, x, y):
        """WALL: what if the wall that stops me is a misread? Take away the never-touched tiles in my way (2 columns ahead, my height) and look again."""
        got = self.now(t, atlas)
        if got is None: return None
        c0 = int(math.floor(x + side * .63)); way = [(c0 + side * d, r) for d in (0, 1, 2) for r in range(int(round(y)) - 3, int(round(y)))]
        way = [q for q in way if atlas.kind[q[0] + MID[0], q[1] + MID[1]] in (SOLID, PLATFORM) and not atlas.sure[q[0] + MID[0], q[1] + MID[1]]]
        if not way: return None
        return self.fall(got[4].copy(), Land(atlas, False, patch(atlas, way)), side, False, False, 3.0, atlas)

    def look(self, t, atlas, side, up, drop, until_land=3.0, knock=0, backup=False):
        """With these keys held: when do I leave the ground (off), where and when do I land, from how high (fall); whether I ever stood on that floor (sure).
        An unknown tile does not hold me here: a floor I have not seen is no floor. at: my place after .5 s and 1 s.
        backup: the same fall again with that floor taken away: what it costs if my map was wrong about it (19 Dec, cave 7254)."""
        got = self.now(t, atlas)
        if got is None: return None
        m0 = got[4]
        if knock: m0.vx = KNOCK[0] * knock; m0.vy = -KNOCK[1]; m0.feet = False; m0.hold = 0.           # "if I am hit now, thrown to this side"
        out = self.fall(m0.copy(), Land(atlas, False), side, up, drop, until_land, atlas)
        if backup and out["land"] is not None:
            skip = out["under"]
            if PATCH and not out["sure"]:
                skip = patch(atlas, out["under"]); out["patch"] = len(skip)
            out["backup"] = self.fall(m0.copy(), Land(atlas, False, skip), side, up, drop, until_land, atlas)
        return out

    def fall(self, m, land, side, up, drop, until_land, atlas):
        out = dict(at={}, off=None, land=None, fall=0., sure=False, under=()); air = False; top = m.y
        for k in range(int(until_land * 60)):
            landed = move(m, side, up, drop, self.p, land); tt = round((k + 1) / 60, 3)
            if tt in HORIZONS: out["at"][tt] = (m.x / 16, m.y / 16)
            if not landed and not m.feet:
                if not air: air = True; out["off"] = tt; top = m.y; out["off_at"] = (m.x / 16, m.y / 16)
                top = min(top, m.y)
            elif air:
                r = int(m.y // 16); under = [(c, r) for c in range(int((m.x - HALF) // 16), int((m.x + HALF - .01) // 16) + 1) if land.tile(c, r) != 0]
                out.update(land=(m.x / 16, m.y / 16, tt), fall=(m.y - top) / 16, under=tuple(under),
                           sure=bool(under) and all(atlas.sure[c + MID[0], r + MID[1]] for c, r in under)); break
        else:
            if air: out["fall"] = (m.y - top) / 16
        return out

    def report(self):
        """Mean error (tiles) of the replays, first and last third of the run, per horizon; my numbers against the game's."""
        r = {}
        for h, e in self.err.items():
            if len(e) < 6: continue
            n = len(e) // 3; r[h] = (round(float(np.mean([q[1] for q in e[:n]])), 3), round(float(np.mean([q[1] for q in e[-n:]])), 3), len(e))
        return dict(err=r, p={k: round(v if k == "lag" else v / P0[k], 3) for k, v in self.p.items()}, gated=self.gated, resets=self.resets, n=self.n, maps=getattr(self, "maps", 0), walls=getattr(self, "walls", 0))
