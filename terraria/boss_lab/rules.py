"""Contestants. Each is a small change of Today; numbers in reference pixels and seconds, as in player.py."""
import numpy as np
import sim
from sim import K, RUN, R
PUSH, JUMP, HOLD, FALL = R["PUSH"], R["JUMP"], R["HOLD"], R["FALL"]
DROP = 97                                                  # the ground under the line


class Run(sim.Today):
    """Only run to and fro, never jump, never look at the boss."""
    room = 60; hop = False
    def legs(self, foes, now):
        g, f = self.g, self.f; half = g.half * K
        self.want = -1 if f.x > half - self.room - 60 else 1 if f.x < -half + self.room + 60 else self.want
        boss = next((q for q in foes if q.size > 99), None); grounded = abs(f.vy) < 25
        if self.hop and boss and grounded and now > self.jumping + .35:
            x, y = boss.at(now); x += boss.vx * .45 - f.x - f.vx * .45; y += boss.vy * .45 - f.y
            if abs(x) < 70 and y > -40 and np.hypot(boss.vx, boss.vy) > 130:
                self.jumping = now + .28
        g.side, g.up, g.down = self.want, now < self.jumping, False


class Hop(Run):
    """The same, and jump when a charge arrives low."""
    hop = True


class Dodge(sim.Today):
    """Judge with the true size of the biting box, with the delay taken into account, and servants shot first when near."""
    P = dict(late=.15, room=60, turn=70, want=.15, jump=.05, wide=12, high=12, big=1.0, small=.5, ahead=10, soft=2, flee=0.0, near=0, drink=.48, down=0, stay=1, plan=0, pause=2.6, end=100)

    def __init__(self, fight, **change):
        super().__init__(fight); self.p = dict(self.P, **change); self.drink = self.p["drink"]; self.keys = (0, 0)

    def legs(self, foes, now):
        g, f, p = self.g, self.f, self.p; half = g.half * K; low, high = -half + p["room"], half - p["room"]
        self.want = -1 if f.x > high - p["turn"] else 1 if f.x < low + p["turn"] else self.want
        if p["plan"]:
            self.cross(foes, now, low, high)
        grounded = abs(f.vy) < 25; best = None; n = p["ahead"]; late = p["late"]; up = now < self.jumping
        t = [late + .1 * (i + 1) for i in range(n)]; foe = []
        boss = None
        for q in foes:
            x, y = q.at(now); big = q.size > 99; boss = (x, y) if big else boss
            foe.append(([x + q.vx * s for s in t], [y + q.vy * s for s in t], (45 if big else 7.6) + 7.6 + p["wide"] * (1 if big else .6), (42 if big else 7.6) + 16 + p["high"] * (1 if big else .6), p["big"] if big else p["small"]))
        x0 = f.x + f.vx * late; floor = 0 if f.y < 4 else DROP
        y0 = f.y if grounded else min(floor, f.y + f.vy * late + FALL / 2 * late * late); vy0 = 0 if grounded else f.vy + FALL * late
        if not grounded and y0 >= floor:
            y0, vy0 = floor, 0
        free = y0 >= floor - 1
        for jump in (0, 1, 2) if p["down"] and free and floor == 0 else (0, 1):
            if jump == 1 and not (free or up):
                continue
            for side in (0, -1, 1) if p["stay"] else (self.want, -self.want):
                v, x, y, vy, cost = f.vx, x0, y0, vy0, p["jump"] * (jump == 1) + p["down"] * (jump == 2)
                hold = HOLD if jump == 1 else 0; ground = DROP if jump == 2 else floor
                for i in range(n):
                    v = max(-RUN, min(RUN, v + side * PUSH * .1)) if side else v * .3; x += v * .1
                    if hold > 0:
                        part = min(.1, hold); y -= JUMP * part; hold -= .1; vy = -JUMP
                        if part < .1:
                            y += vy * (.1 - part); vy += FALL * (.1 - part)
                    elif y < ground or vy < 0:
                        y += vy * .1 + FALL * .005; vy += FALL * .1
                        if y >= ground:
                            y, vy = ground, 0
                    for fx, fy, w, h, weight in foe:
                        d = max(abs(fx[i] - x) / w, abs(fy[i] - y) / h)
                        if d < 2:
                            cost += weight * np.exp(-d ** (2 * p["soft"])) * (1.3 - .08 * i) if d < 1.8 else 0
                cost -= p["want"] * self.want * (x - x0) / 100
                if p["flee"] and boss:
                    cost -= p["flee"] * min(2.0, abs(x - boss[0]) / 100)
                cost += .03 * max(0, low - x) + .03 * max(0, x - high)
                if best is None or cost < best[0] - 1e-9:
                    best = cost, side, jump
        _, side, jump = best
        if jump == 1 and grounded and now > self.jumping + .1:
            self.jumping = now + .28
        g.side, g.up, g.down = side, now < self.jumping, jump == 2

    charge = start = -9; goal = 1
    def cross(self, foes, now, low, high):
        """Wait near one end while it hangs over me; when it charges, run the whole line to the other end."""
        f, p = self.f, self.p; boss = next((q for q in foes if q.size > 99), None)
        if boss and np.hypot(boss.vx, boss.vy) > 225:
            if now - self.charge > p["pause"]:
                self.goal = 1 if f.x < 0 else -1; self.start = now
            self.charge = now
        if now - self.charge < p["pause"]:
            self.want = self.goal
            if self.goal * f.x > high - p["turn"]:
                self.goal = -self.goal
        else:
            side = 1 if f.x > 0 else -1; a, b = (high - p["end"], high) if side > 0 else (low, low + p["end"])
            self.want = 1 if f.x < a else -1 if f.x > b - 30 else self.want

    def worth(self, q, far, coming):
        if q.size < 99 and far < self.p["near"]:
            return 2000 - far
        return super().worth(q, far, coming)


class With:
    """A rule with other numbers, so that it can be sent to a helper process."""
    def __init__(self, kind, **change):
        self.kind, self.change = kind, change
    def __call__(self, fight):
        return self.kind(fight, **self.change)


class Best(sim.Today):
    """The rule as it now stands in player.py: its own dodge(), servants first, whole line, potion at 70 %."""
    under = True
    def __init__(self, fight, drink=.7, near=260):
        super().__init__(fight); self.drink, self.near = drink, near; self.lows = []

    def legs(self, foes, now):
        g, f = self.g, self.f; half = g.half * K; low, high = -half + 40, half - 40; grounded = abs(f.vy) < 25
        self.want = -1 if f.x > high - 80 else 1 if f.x < low + 80 else self.want
        self.lows = [(y, w) for y, w in self.lows if now - w < 1] + [(f.y, now)]; floor = max(y for y, _ in self.lows)
        _, side, jump = R["dodge"](f, foes, self.want, low, high, floor, grounded, now < self.jumping, now)
        if jump and grounded and now > self.jumping + .1:
            self.jumping = now + .28
        g.side, g.up, g.down = side, now < self.jumping, False

    def worth(self, q, far, coming):
        return 2000 - far if q.size < 100 and far < self.near and coming > 0 else super().worth(q, far, coming)
