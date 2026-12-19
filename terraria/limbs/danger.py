"""danger.py   what can hurt me, from one picture at a time (docs/danger_design.md). Tested by danger_sim.py (a swarm of
simulated attacks on real backgrounds) and on the player's films.

    d = Danger(); d.look(screen) -> [(x, y, tiles away, source)], nearest first; after each look d.hit_now, d.hit_side and
    d.hit_kind: "seen" (a threat within 3 tiles: fight it), "unseen" (knockback, nothing seen: one strike that side, then step
    away), "place" (drops without knockback, again and again: lava, spikes, poison, burning: leave, do not fight air)

Effects first (any attack, after it lands): the hearts dim, a red number rises over my head, the land jumps (knockback pushes me
away from where the hit came from). Then warnings (before contact): what moves over the land (player.Tracker), small fast things
coming at me (shots: the Tracker drops anything faster than 24 tiles a second as my own arrows), health bars (a wounded creature,
even when it sits still on me), and memory (a creature that came at me and vanished is most likely inside my body box)."""
import math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import player as pl

TILE, ME, BOX = pl.TILE, pl.ME, pl.BOX
_a = sys.argv; sys.argv = ["x"]; import day; sys.argv = _a


INVULN = .67      # after a hit nothing hurts me for 40 frames (2/3 s): one hit per window, not 2-4 (the player, 20 Dec)


class Mark:
    """A threat with no track behind it (a shot, a hit): where it is on the land, for day.py's fight."""
    bar = False; size = 30; vx = vy = 0.0; path = ()

    def __init__(self, x, y): self.x, self.y = x, y

    def at(self, t): return self.x, self.y


class Danger:
    def __init__(self):
        self.feel, self.eyes = pl.Feel(), pl.Tracker(); self.sense = day.Sense(self.eyes)
        self.past, self.prev, self.dots, self.red, self.vx = [], None, [], 0, []
        self.hurt_t, self.hit_now, self.hit_side, self.hits, self.knock, self.hit_kind = -9.0, False, 0, [], (0, -9.0), None
        self.on_me = []                                                    # threats made by a hit: (x, y, until, source)

    # ---------- effects ----------
    def effects(self, s, now):
        """A hit = the hearts dim, or a red number appears over my head. Its side = where the knockback came from."""
        L = day.life(s); hit = False
        if L is not None:
            recent = [v for t0, v in self.past if now - t0 < .7 and t0 > self.hurt_t]; self.past.append((now, L)); del self.past[:-60]   # (counted one drop twice)
            hit = bool(recent) and L < max(recent) - .06
        g = s.crop(0, (ME[0] - 50, ME[1] - 95, ME[0] + 50, ME[1] - 25)).astype(np.int16)
        red = int(((g[..., 0] > 200) & (g[..., 1] < 120) & (g[..., 2] < 120)).sum())
        dimmed = L is not None and bool(recent) and L < max(recent) - .012        # about 1 life point (680 bright pixels at 100 life)
        hit = hit or red > self.red + 12 and dimmed; self.red = red                 # red alone was a red item falling from a tree (Claude 4, 20 Dec: 6 "hits" at full life)
        self.vx.append((now, self.feel.x)); del self.vx[:-40]               # where I am: the land estimate jitters 15 points a look in the dark,
        self.hit_now = hit and now - self.hurt_t > INVULN                        # so knockback is read from the drift over 0.25 s, not one look
        if self.hit_now:
            self.hurt_t = now; self.hit_side = 0; self.hits.append(now); self.side_due = True
        if getattr(self, "side_due", False) and now - self.hurt_t >= .25:
            at = lambda t: min(self.vx, key=lambda q: abs(q[0] - t))[1]
            h = self.hurt_t; before = (at(h - .05) - at(h - .3)) / .25; drift = at(now) - at(h - .05) - before * (now - h + .05)
            if abs(drift) > .6 * TILE:
                self.hit_side = -int(math.copysign(1, drift)); self.knock = (-self.hit_side, now)   # pushed right = it came from the left
                for i, m in enumerate(self.on_me):
                    if m[3] == "hit": self.on_me[i] = (ME[0] + self.hit_side * TILE, ME[1], m[2], "hit")
                if self.hit_kind == "place": self.hit_kind = "unseen"
            self.side_due = False

    # ---------- small fast things ----------
    def fast(self, s, now):
        """Shots: groups of a few changed points that jump 0.4 to 4 tiles between two looks, on a line that passes near me."""
        g = s.crop(0, BOX)[::2, ::2].astype(np.int16).sum(2); k = (BOX[2] - BOX[0]) / g.shape[1]; out = []
        if self.prev is not None and self.prev.shape == g.shape:
            X, Y = round(self.feel.dx / k), round(self.feel.dy / k); old = np.roll(self.prev, (-Y, -X), (0, 1))
            move = (np.abs(g - old) > 150) & (g > 300)                     # bright and changed: shots glow
            e = abs(X) + abs(Y) + 2; move[:e] = move[-e:] = False; move[:, :e] = move[:, -e:] = False
            for mx, my in [s.mouse]:
                x, y = int((mx - BOX[0]) / k), int((my - BOX[1]) / k); m = int(16 / k)
                move[max(0, y - m):max(0, y + 2 * m), max(0, x - m):max(0, x + 2 * m)] = False
            ys, xs = np.nonzero(move); dots = []
            if 0 < len(xs) < 400:
                cell = (ys // 3) * 10000 + xs // 3; order = np.argsort(cell); seen = {}
                for c, y, x in zip(cell[order], ys[order], xs[order]): seen.setdefault(c, []).append((x, y))
                for c, pts in seen.items():
                    x, y = np.mean(pts, 0); dots.append((BOX[0] + x * k - ME[0], BOX[1] + y * k - ME[1], len(pts)))
                merged = []
                for x, y, n in dots:
                    for m in merged:
                        if abs(m[0] - x) < 10 and abs(m[1] - y) < 10: m[0] = (m[0] * m[2] + x * n) / (m[2] + n); m[1] = (m[1] * m[2] + y * n) / (m[2] + n); m[2] += n; break
                    else: merged.append([x, y, n])
                dots = [(x, y) for x, y, n in merged if 2 <= n <= 120 and not (abs(x) < 20 and abs(y) < 30)]
            new = []
            for x, y in dots:                                              # pair with a dot from the look before: a step of 0.4 to 4.5 tiles
                best = None
                for px, py, pt, pv in self.dots:
                    dx, dy = x - px, y - py; step = math.hypot(dx, dy) / TILE
                    if .4 < step < 4.5 and now - pt < .1:
                        v = (dx / (now - pt), dy / (now - pt))
                        if pv is not None:                                 # and the step before went the same way at the same speed: a shot flies straight
                            c = (v[0] * pv[0] + v[1] * pv[1]) / (math.hypot(*v) * math.hypot(*pv) + 1e-9); ratio = math.hypot(*v) / (math.hypot(*pv) + 1e-9)
                            if c > .9 and .6 < ratio < 1.6: best = (v, True); break
                        best = best or (v, False)
                new.append((x, y, now, best[0] if best else None))
                if best and best[1]:
                    vx, vy = best[0]; speed = math.hypot(vx, vy); tt = -(x * vx + y * vy) / (speed * speed)   # time of closest approach to me
                    miss = math.hypot(x + vx * tt, y + vy * tt) / TILE
                    if 0 < tt < .8 and miss < 3:
                        out.append((ME[0] + x, ME[1] + y, math.hypot(x, y) / TILE, "shot"))
            self.dots = new[:40]
        self.prev = g; return out

    def look(self, s):
        now = s.time; self.feel.look(s); self.effects(s, now)
        seen = self.sense.look(s, self.feel, now, self.hurt_t); objs = {(round(x, 1), round(y, 1)): q for d, x, y, q in seen}
        threats = [(x, y, d, type(q).__name__) for d, x, y, q in seen]
        for q in self.eyes.tracks:                                         # what the Tracker drops as my own arrows: keep it if it comes at me
            if not q.alive() or q.top < 290: continue
            x, y = q.at(now); x, y = x - self.feel.x, y - self.feel.y; sp = math.hypot(q.vx, q.vy) or 1
            tt = -(x * q.vx + y * q.vy) / (sp * sp); miss = math.hypot(x + q.vx * tt, y + q.vy * tt) / TILE
            if 0 < tt < .8 and miss < 3: threats.append((ME[0] + x, ME[1] + y, math.hypot(x, y) / TILE, "fast")); objs[(round(ME[0] + x, 1), round(ME[1] + y, 1))] = q
        threats += self.fast(s, now)
        if self.hit_now:                                                   # hit: something is on me, on the side it came from
            near = [t for t in threats if t[2] < 4]; quiet = [h for h in self.hits[:-1] if now - h < 3]
            self.hit_kind = "seen" if any(t[2] < 3 for t in threats) else "place" if quiet else "unseen"   # place turns unseen if knockback shows
            if self.hit_side: x = ME[0] + self.hit_side * TILE
            elif near: x = min(near, key=lambda t: t[2])[0]
            else: x = ME[0]
            self.on_me.append((x, ME[1] - (0 if self.hit_side or near else TILE), now + .6, "hit"))
        self.on_me = [m for m in self.on_me if m[2] > now]
        threats += [(x, y, math.hypot(x - ME[0], y - ME[1]) / TILE, src) for x, y, until, src in self.on_me]
        threats.sort(key=lambda t: t[2])
        self.foes = [(d, x, y, objs.get((round(x, 1), round(y, 1))) or Mark(x - ME[0] + self.feel.x, y - ME[1] + self.feel.y)) for x, y, d, src in threats]
        return threats
