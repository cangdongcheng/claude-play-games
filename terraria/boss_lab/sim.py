"""Practice fight against the Eye of Cthulhu (Classic mode), without the game: no keys, no pictures, no windows.

World: game pixels (16 per tile), y downwards, 60 steps a second. The fighter gets player.py's units: reference pixels, 12.14 per tile.
In WORLD every number is marked: (sure) = wiki or player.py, (memory) = known rule, not checked here, (guess) = my estimate.
The fighter sees only what player.py sees: late, noisy, inside its box, sometimes nothing."""
import math, os, random
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); K = 12.14 / 16
text = open(os.path.join(HERE, "..", "player.py"), encoding="utf8").read()


def real():
    """The real Track, judge and (when there) dodge of player.py: only these pieces of text are run, nothing that has hands."""
    space = {"np": np}
    for line in text.splitlines():
        if line.startswith(("DRY, TILE, ME", "BOX =", "RUN, PUSH", "ARROW =")):
            exec(line.replace('"dry" in sys.argv', "True"), space)
    for a, b in (("class Track:", "def health_bars"), ("MOVES = [", "class Player:")):
        exec(text[text.index(a):text.index(b)], space)
    return space


R = real(); TILE, RUN, BOX, ME, ARROW = R["TILE"], R["RUN"], R["BOX"], R["ME"], R["ARROW"]

WORLD = dict(
    life=180, defence=4, potions=9, heal=50, sick=60.0,            # sure
    tiles=86, under=8, upper=0,                                    # sure; upper: a second line so many tiles higher (0: none)
    boss_life=2800, armour=12, bite1=15, bite2=23, immune=40,      # sure, sure, sure, sure, memory (40 steps)
    width=100, height=110,                                         # memory: the box that bites and is hit
    hover1=5.0, push1=.04, above1=200, wait1=600, servant=110,     # memory
    charge1=6.0, slow1=.98, cycle1=150, glide=40,                  # memory
    hover2=6.0, push2=.07, above2=120, wait2=200,                  # memory
    charge2=6.8, slow2=.97, cycle2=130, change=200,                # memory
    s_life=8, s_bite=12, s_speed=5.0, s_push=.03,                  # sure, sure, memory, memory
    bow=11, arrow=7, use=26, speed=10.1, spread=.15, crit=.04,     # sure (wiki: gold bow 6.6 + flaming arrow 3.5); spread memory
    burn=4.0, burn_for=3.0, burn_chance=1 / 3,                     # sure
    regen=1.0, camp=.5,                                            # memory: natural healing as in the game, campfire
    late=.15, looks=12, noise=8.0, miss=.04, night=540)            # given by the task; noise and misses are guesses


def worse(w, by=.25):
    """Everything that is not sure, 25 % (or less) to my disadvantage."""
    w = dict(w)
    for n in ("hover1", "push1", "hover2", "push2", "charge1", "charge2", "s_speed", "s_push", "late", "noise", "miss"):
        w[n] *= 1 + by
    for n in ("wait1", "wait2", "cycle1", "cycle2", "change", "servant", "immune"):      # more charges, less rest, sooner hurt again
        w[n] = int(w[n] * (1 - by))
    for n in ("regen", "camp", "looks"):
        w[n] *= 1 - by
    w["bigger"] = 1 + by                                             # its biting box, but not the box my arrows hit
    return w


class Feel:
    pass


class Fight:
    def __init__(self, world, rule, seed, film=None):
        self.w = w = dict(WORLD, bigger=1.0); w.update(world); self.rnd = random.Random(seed); self.rule = rule(self); self.film = film
        self.half = w["tiles"] * 8; self.x = self.y = self.vx = self.vy = 0.0; self.floor = 0; self.jump = 0; self.let = True; self.hook = 0      # y: my middle; 0 = standing on the line
        side = self.rnd.choice((-1, 1)); self.bx, self.by, self.bvx, self.bvy = side * self.rnd.uniform(700, 1000), -self.rnd.uniform(400, 700), 0.0, 0.0
        self.phase, self.mode, self.t2, self.t3, self.tr = 1, 0, 0, 0, 0; self.blife = w["boss_life"]; self.burning = 0
        self.life = w["life"]; self.safe = 0; self.rest = 0; self.grow = 0.0; self.sick = 0; self.potions = w["potions"]
        self.servants = []; self.arrows = []; self.tick = 0; self.ready = 0
        self.side = self.up = self.down = self.fire = False; self.aim = (0, -1); self.bites = {}; self.shots = self.hits = 0; self.fell = 0; self.taken = 0

    # ---- world
    def body(self):
        w = self.w; side = self.side
        if self.hook:                                              # drawn back up to the line by the hook
            self.hook -= 1; self.vx = 0; self.vy = 0
            if self.hook < 20:
                self.y += (0 - self.y) / max(1, self.hook)
            if not self.hook:
                self.y = 0; self.floor = 0
            return
        if side:
            if self.vx * side < 0:
                self.vx += .2 * side
            if self.vx * side < 3:
                self.vx = min(3, self.vx * side + .08) * side
        if not side or abs(self.vx) > 3:
            s = .2 if self.vy == 0 else .1; self.vx = max(0, abs(self.vx) - s) * (1 if self.vx > 0 else -1)
        stand = self.vy == 0 and self.on(self.y)
        if self.up:
            if stand and self.let:
                self.jump = 15; self.let = False
            if self.jump:
                self.vy = -5.01; self.jump -= 1
        else:
            self.let = True; self.jump = 0
        if not self.jump:
            self.vy = min(10, self.vy + .4)
        new = self.y + self.vy; self.x += self.vx
        if self.vy > 0:
            for f in self.floors():
                if self.y <= f + .01 and new >= f and not (self.down and f < w["under"] * 16):
                    new = f; self.vy = 0; break
            if new >= w["under"] * 16:
                self.fell += self.y < w["under"] * 16; new = w["under"] * 16; self.vy = 0
        self.y = new

    def floors(self):
        inside = abs(self.x) < self.half + 8; return ([-16 * self.w["upper"]] if self.w["upper"] and inside else []) + ([0] if inside else []) + [self.w["under"] * 16]

    def on(self, y):
        return any(abs(y - f) < .02 for f in self.floors())

    def toward(self, vx, vy, tx, ty, speed, push):
        d = math.hypot(tx, ty) or 1; tx, ty = tx / d * speed, ty / d * speed
        for_ = []
        for v, t in ((vx, tx), (vy, ty)):
            if v < t:
                v += push * (2 if v < 0 < t else 1)
            elif v > t:
                v -= push * (2 if v > 0 > t else 1)
            for_.append(v)
        return for_

    def boss(self):
        w = self.w; dx, dy = self.x - self.bx, self.y - self.by; one = self.phase == 1
        if self.phase == 1 and self.blife < w["boss_life"] / 2:
            self.phase, self.tr, self.mode, self.t2, self.t3 = 1.5, 0, 0, 0, 0
        if self.phase == 1.5:
            self.tr += 1; self.bvx *= .98; self.bvy *= .98
            if self.tr >= w["change"]:
                self.phase = 2
        elif self.mode == 0:
            above = w["above1"] if one else w["above2"]
            self.bvx, self.bvy = self.toward(self.bvx, self.bvy, dx, dy - above, *((w["hover1"], w["push1"]) if one else (w["hover2"], w["push2"])))
            self.t2 += 1
            if self.t2 >= (w["wait1"] if one else w["wait2"]):
                self.mode, self.t2, self.t3 = 1, 0, 0
            elif one and self.by + 55 < self.y - 21 and math.hypot(dx, dy - above) < 500:
                self.tr += 1
                if self.tr >= w["servant"]:
                    self.tr = 0; d = math.hypot(dx, dy) or 1; self.servants.append([self.bx, self.by, dx / d * 5, dy / d * 5, w["s_life"], len(self.servants) + self.tick])
        elif self.mode == 1:
            v = w["charge1"] if one else w["charge2"]; d = math.hypot(dx, dy) or 1; self.bvx, self.bvy = dx / d * v, dy / d * v; self.mode = 2; self.t2 = 0
        else:
            self.t2 += 1
            if self.t2 >= w["glide"]:
                s = w["slow1"] if one else w["slow2"]; self.bvx *= s; self.bvy *= s
            if self.t2 >= (w["cycle1"] if one else w["cycle2"]):
                self.t3 += 1; self.mode, self.t2 = (0, 0) if self.t3 >= 3 else (1, 0)
        self.bx += self.bvx; self.by += self.bvy

    def hurt(self, bite, x, name):
        """The bite, 15 % more or less, minus half of my defence; thrown away from it."""
        if self.safe:
            return
        d = max(1, round(bite * self.rnd.uniform(.85, 1.15) - self.w["defence"] / 2)); self.life -= d; self.taken += d; self.safe = self.w["immune"]; self.rest = 0
        self.bites[name] = self.bites.get(name, 0) + 1; self.vx = 4.5 * (1 if self.x > x else -1); self.vy = -3.5; self.jump = 0

    def heal(self):
        w = self.w; self.rest += 1; q = self.rest
        bonus = 0 if q < 300 else min(6, 1 + (q - 300) // 300) if q < 1800 else 6 + min(3, (q - 1800) // 600)
        units = bonus * (1.25 if self.vx == 0 and self.vy == 0 else .5) * (w["life"] / 400 * .85 + .15) * w["regen"]
        self.life = min(w["life"], self.life + units / 120 + w["camp"] / 60)

    def shoot(self):
        w = self.w
        if self.ready:
            self.ready -= 1
        if self.fire and not self.ready and not self.hook:
            self.ready = w["use"]; d = math.hypot(*self.aim) or 1; self.arrows.append([self.x, self.y, self.aim[0] / d * w["speed"], self.aim[1] / d * w["speed"], 0]); self.shots += 1
        left = []
        for a in self.arrows:
            a[4] += 1; a[3] += .1 if a[4] >= 15 else 0; a[0] += a[2]; a[1] += a[3]
            force = (w["bow"] + w["arrow"]) * self.rnd.uniform(1 - w["spread"], 1 + w["spread"]); two = 2 if self.rnd.random() < w["crit"] else 1
            if abs(a[0] - self.bx) < w["width"] / 2 + 5 and abs(a[1] - self.by) < w["height"] / 2 + 5:
                self.blife -= max(1, force - (w["armour"] / 2 if self.phase != 2 else 0)) * two; self.hits += 1
                if self.rnd.random() < w["burn_chance"]:
                    self.burning = w["burn_for"] * 60
                continue
            s = next((s for s in self.servants if abs(a[0] - s[0]) < 15 and abs(a[1] - s[1]) < 15), None)
            if s:
                self.servants.remove(s); continue
            if a[4] < 200 and a[1] < w["under"] * 16 + 20:
                left.append(a)
        self.arrows = left
        if self.burning > 0:
            self.burning -= 1; self.blife -= w["burn"] / 60

    def run(self):
        w = self.w; past = []; next_ = 0.0; blind = 0
        while (self.life > 0 or w.get("ghost")) and self.blife > 0 and self.tick < w["night"] * 60:
            self.tick += 1; now = self.tick / 60
            self.body(); self.boss()
            for s in self.servants:
                s[2], s[3] = self.toward(s[2], s[3], self.x - s[0], self.y - s[1], w["s_speed"], w["s_push"]); s[0] += s[2]; s[1] += s[3]
                if abs(s[0] - self.x) < 20 and abs(s[1] - self.y) < 31:
                    self.hurt(w["s_bite"], s[0], "servant")
            if abs(self.bx - self.x) < w["width"] / 2 * w["bigger"] + 10 and abs(self.by - self.y) < w["height"] / 2 * w["bigger"] + 21:
                self.hurt(w["bite1"] if self.phase != 2 else w["bite2"], self.bx, f"{'change' if self.phase == 1.5 else 'hover' if self.mode == 0 else 'charge'} {int(self.phase)}")
            self.shoot(); self.heal()
            self.safe = max(0, self.safe - 1); self.sick = max(0, self.sick - 1 / 60)
            past.append((now, self.x, self.y, self.vx, self.vy, self.bx, self.by, [(s[0], s[1], s[5]) for s in self.servants], self.life)); past = past[-40:]
            if now >= next_ and len(past) > 20:
                next_ = now + self.rnd.uniform(.8, 1.2) / w["looks"]; then = past[-1 - min(round(w["late"] * 60), 30)]
                if not blind and self.rnd.random() < w["miss"]:
                    blind = self.rnd.randint(2, 5)
                self.rule.look(then, bool(blind)); blind = max(0, blind - 1)
            if self.film is not None:
                self.film.append((now, self.x, self.y, self.bx, self.by, self.phase, self.mode, self.life, self.blife))
        return dict(won=self.blife <= 0, life=max(0, self.life), potions=self.potions, time=self.tick / 60, boss=max(0, self.blife), taken=self.taken, aim=self.hits / max(1, self.shots), fell=self.fell, **{"bites": self.bites})


class Today:
    """player.py's step() for the order `boss`, with the real Track and judge. Lines that only serve walls, loot and water are left out."""
    drink = .48; under = False                             # under: shoot at the big one also when it is below me

    def __init__(self, fight):
        self.g = fight; self.f = f = Feel(); f.x = f.y = f.vx = f.vy = 0.0; self.old = None; self.tracks = {}; self.want = 1; self.jumping = 0; self.shot = 0

    def look(self, then, blind):
        g, f = self.g, self.f; now, x, y, _, _, bx, by, servants, life = then; noise = lambda: g.rnd.gauss(0, g.w["noise"])
        x, y = x * K, y * K
        if self.old:
            dt = max(.02, now - self.old[0]); f.vx = .5 * f.vx + .5 * (x - self.old[1]) / dt; f.vy = .5 * f.vy + .5 * (y - self.old[2]) / dt
        self.old = now, x, y; f.x, f.y = x, y
        self.tracks = {n: q for n, q in self.tracks.items() if now - q.seen < .45}
        for name, px, py, size in [] if blind else [("boss", bx, by, g.rnd.uniform(250, 500))] + [(n, u, v, g.rnd.uniform(25, 50)) for u, v, n in servants]:
            px, py = px * K + noise() * (1 if size > 99 else .4), py * K + noise() * (1 if size > 99 else .4)
            if BOX[0] < px - x + ME[0] < BOX[2] and BOX[1] < py - y + ME[1] < BOX[3] and (abs(px - x) > 26 or abs(py - y) > 38 or size > 99):
                self.tracks[name].add(px, py, size, now) if name in self.tracks else self.tracks.update({name: R["Track"](px, py, size, now)})
        foes = [q for q in self.tracks.values() if q.alive()]
        if life < g.w["life"] * self.drink and g.sick <= 0 and g.potions:
            g.potions -= 1; g.sick = g.w["sick"] + 1; g.life = min(g.w["life"], g.life + g.w["heal"])
        self.shoot(foes, now); self.legs(foes, now)

    def legs(self, foes, now):
        g, f = self.g, self.f; half = g.half * K; low, high = -half + 97, half - 97; edge = min(RUN * .95, .3 * (high - low))
        self.want = -1 if f.x > high - edge else 1 if f.x < low + edge else self.want; grounded = abs(f.vy) < 25
        _, side, jump = R["judge"](f, foes, self.want, low, high, grounded, now < self.jumping, now)
        if jump and grounded and now > self.jumping + .1:
            self.jumping = now + .28
        g.side, g.up, g.down = side, now < self.jumping, False

    def shoot(self, foes, now):
        g, f = self.g, self.f; best = None
        for q in foes:
            x, y = q.at(now); far = np.hypot(x - f.x, y - f.y); coming = -((x - f.x) * q.vx + (y - f.y) * q.vy) / max(far, 1)
            worth = self.worth(q, far, coming)
            if far < 360 and (q.size > 24 and now - q.born > .3) and (y - f.y < 60 or self.under and q.size > 110) and (best is None or worth > best[0]):
                best = worth, q, x, y, far
        if best:
            _, q, x, y, far = best; tx, ty = x + q.vx * .12, y + q.vy * .12; fly = far / ARROW
            for _ in range(2):
                tx, ty = x + q.vx * fly, y + q.vy * fly; fly = np.hypot(tx - f.x, ty - f.y) / ARROW
            g.aim = tx - f.x, ty - f.y - 136 * max(0, fly - .25) ** 2; g.fire = True; self.shot = now
        elif now - self.shot > .35:
            g.fire = False

    def worth(self, q, far, coming):
        return min(q.size, 400) * 3 + coming * .4 - far
