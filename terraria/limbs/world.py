"""The practice world: the rules of the game without the game. No keys, no screen, no windows.

Why: on 17 December every skill learned in the live game, and a mistake cost a life. Here a body can fall ten thousand times a night.
The skills cannot tell it from the real one: limbs/game.py gives the same State and takes the same Intent.

What is made WORSE on purpose, as in life (NOISE): pictures come late, the ground reader errs and errs again at the same tile,
dark tiles are unknown, keys arrive late, my counted place drifts. Numbers: (game) known rule, (wiki), (measured) by me live, (guess).
Units outside: tiles and seconds, x right, y down; my place is the middle of my feet. Inside: 16 points per tile, 60 steps a second.
"""
import math, os
from dataclasses import dataclass, field
import numpy as np
from gear import NOW
MAGIC = bool(os.environ.get("MAGICWHEEL"))
MELEE = bool(os.environ.get("MELEE"))          # 1: a fresh character as the player plays it (19 Dec): a sword (copper, auto swing), no bow; zombies that walk at me besides crawlers and bats
SWORD = dict(time=18, dmg=10, reach=2.3, high=2.4, knock=4.0)
if os.environ.get("SWORD") == "short": SWORD = dict(time=12, dmg=7, reach=1.7, high=1.0, knock=3.0)      # a copper shortsword (guess): a short stab straight ahead, not an arc                  # ticks a swing, damage (crawler 45, bat 20, zombie 50: 4-5 hits, as the player's copper fights), tiles in front, tiles up and down, push

EMPTY, SOLID, PLATFORM, WATER, DARK = range(5); ROPE, HEART = 5, 6            # the first five are those of ground.py
HALF, HIGH = 10, 42                                                           # my box (game)
RUN, PUSH, SLOW, JUMP, HOLD, FALL, FAST = 3.0, .08, .2, 5.01, 15, .4, 10.0    # (game)
_phys = dict(x.split("=") for x in os.environ.get("PHYS", "").split(",") if x)          # PHYS=g=1.2,run=.8: a world whose legs differ from what the body believes (forward.py's test)
RUN, PUSH, SLOW, JUMP, FALL, FAST = (v * float(_phys.get(k, 1)) for v, k in zip((RUN, PUSH, SLOW, JUMP, FALL, FAST), ("run", "push", "slow", "jump", "g", "fast"))); HOLD = int(round(HOLD * float(_phys.get("hold", 1))))
ROPE_UP, ROPE_DOWN = 3.5, 4.5                                                 # points per step: 13 and 17 tiles a second (down measured, up guess; the wiki says faster)
HOOK_FLY, HOOK_PULL, HOOK_FAR = 11.5, 11.0, 25 * 16                           # Candy Cane Hook (wiki)
REACH = 5.3, 4.3                                                              # how far my arm gets, in tiles (game, roughly)
EYES = (.12, .25, .18) if os.environ.get("OLD_EYES") else (.06, .11, .09)      # light my eyes need on rock, air, a heart. The live reader reads brightness 7 of 255 at 95 %:
                                                                              # about .06 on rock and .11 on air with a wall behind (18 Dec; the old numbers hid what the game shows)
SAFE = 25                                                                     # tiles I may fall; 10 life for each more (wiki)
WHIP, PICK, TORCH, BOW, STRAND, MIRROR, PLANK = 1, 2, 3, 4, 5, 7, 9          # slots of my bar; the torch beside the bow: one notch of the wheel
NOISE = dict(late=.12, read=.40, age=.25, keys=.04, fixed=.03, fresh=.02, drift=.12, notch=.11, shake=.04)   # drift: live 18 Dec after the repair of my sense of movement, worst 0.12 tiles, median 0.09 (place_live.py)


@dataclass
class State:
    """Everything a skill may know."""
    t: float = 0; x: float = 0; y: float = 0; vx: float = 0; vy: float = 0; ground: bool = True; life: float = 180; full: float = 180
    air: float = 10; slot: int = 4; foes: list = field(default_factory=list); hearts: list = field(default_factory=list)
    grid: object = None; at: tuple = (0, 0); moved: bool = False; ropes: int = 160; torches: int = 100; planks: int = 99
    radar: int = -1                     # enemies on the radar line, lit or not (live: radar_line.py); -1 = not known               # grid[row, col] is tile (at[0] + col, at[1] + row); None: no new reading


@dataclass
class Intent:
    """Everything a skill may want. Legs and hands are two things: I can walk and shoot."""
    side: int = 0; up: bool = False; climb: int = 0                            # climb: -1 W, +1 S
    slot: int = 0; aim: tuple = None; use: bool = False; hook: bool = False    # aim: tile from my feet (dx, dy), where the click goes
    deep: bool = False                                                         # I mean to fall: the brake waits longer


class World:
    def __init__(self, kind, wall, start, seed=0, foes=0, noise=None, sky=0, life=180):
        self.k = kind; self.wall = wall; self.w, self.h = kind.shape; self.rnd = np.random.default_rng(seed); self.n = dict(NOISE); self.n.update(noise or {}); self.n["late"] *= self.rnd.uniform(.7, 1.4); self.n["keys"] *= self.rnd.uniform(.7, 1.5); self.eye = None      # (the body only knows the usual delay)
        self.x, self.y = (start[0]) * 16.0, start[1] * 16.0; self.vx = self.vy = 0.0; self.hold = 0; self.let = True; self.rope = False; self.feet = True; self.spare = False
        self.life = self.full = life; self.air = 600; self.safe = 0; self.top = self.y; self.tick = 0; self.slot = 4; self.want_slot = 4; self.wheel = 0
        self.hook = None; self.swing = 0; self.work = {}; self.ropes = 160; self.torches = 100; self.planks = 99; self.got = 0; self.drops = []; self.dead = None; self.home = False; self.mirror = 0
        self.sky = sky; self.sun = np.zeros(kind.shape, np.float32); self.lamps = []; self.light = np.zeros(kind.shape, np.float32); self.lit()
        # a tile that looks like something else looks so every time (texture), the rest of the mistakes comes and goes
        self.odd = self.rnd.random(kind.shape) < self.n["fixed"] * .4; self.like = self.rnd.choice([EMPTY, SOLID, SOLID, PLATFORM], kind.shape).astype(np.int8)
        for _ in range(int(kind.size * self.n["fixed"] * .6 / 7)):                                    # most mistakes come in patches (7 tiles on average)
            c, r = int(self.rnd.integers(2, self.w - 6)), int(self.rnd.integers(2, self.h - 6)); a, b = self.rnd.integers(1, 5, 2); self.odd[c:c + a, r:r + b] = True; self.like[c:c + a, r:r + b] = self.rnd.choice([EMPTY, SOLID])
        from wheel import Wheel
        self.turner = Wheel(); self.notches = []
        self.off = np.zeros(2); self.past = []; self.queue = []; self.last_read = -9; self.pending = None; self.foes = []; self.want_foes = foes; self.kills = 0; self.hurt = []; self.keys = Intent(); self.drink = 0; self.potions = 5

    # ---- the land
    def hard(self, c, r):
        return not (0 <= c < self.w and 0 <= r < self.h) or self.k[c, r] == SOLID

    def lit(self, lamp=None):
        """Light loses 9 % per tile of air and 44 % per tile of earth (game)."""
        if lamp is None:
            for c in range(self.w):
                for r in range(self.sky):
                    if self.k[c, r] == SOLID:
                        break
                    self.sun[c, r] = 1
            self.light = np.maximum(self.light, self.sun); box = (0, 0, self.w, self.h)
        else:
            c, r = lamp; self.light[c, r] = 1; box = max(0, c - 34), max(0, r - 34), min(self.w, c + 35), min(self.h, r + 35)
        self.spread(self.light[box[0]:box[2], box[1]:box[3]], self.k[box[0]:box[2], box[1]:box[3]])

    @staticmethod
    def spread(a, k):
        keep = np.where(k == SOLID, .56, .91).astype(np.float32)
        for _ in range(30):
            b = a.copy(); b[1:] = np.maximum(b[1:], a[:-1]); b[:-1] = np.maximum(b[:-1], a[1:]); b[:, 1:] = np.maximum(b[:, 1:], a[:, :-1]); b[:, :-1] = np.maximum(b[:, :-1], a[:, 1:])
            a[:] = np.maximum(a, b * keep)
        return a

    # ---- one step of 1/60 s
    def free(self, x, y):
        """Does my box fit with the feet at y?"""
        return not any(self.hard(c, r) for c in range(int((x - HALF) // 16), int((x + HALF - .01) // 16) + 1) for r in range(int((y - HIGH) // 16), int((y - .01) // 16) + 1))

    def floor(self, y, drop):
        """Is there something to stand on exactly at y?"""
        r = int(y // 16)
        if abs(y - r * 16) > .01:
            return False
        return any(self.hard(c, r) or 0 <= c < self.w and r < self.h and self.k[c, r] == PLATFORM and not drop for c in range(int((self.x - HALF) // 16), int((self.x + HALF - .01) // 16) + 1))

    def step(self):
        self.tick += 1
        while self.queue and self.queue[0][0] <= self.tick:
            self.keys = self.queue.pop(0)[1]
        i = self.keys; c = int(self.x // 16); wet = 0 <= c < self.w and self.k[c, int(min(self.h - 1, (self.y - 30) // 16))] == WATER
        self.arm(i); self.legs(i, wet); self.beasts()
        if wet:
            self.air -= 1; self.top = self.y
            if self.air < 0:
                self.bite(.5, "water", True)
        else:
            self.air = min(600, self.air + 6)
        if self.tick % 60 == 0 and self.life > 0:
            self.life = min(self.full, self.life + .7)
        for d in self.drops[:]:
            if abs(d[0] * 16 - self.x) < 40 and abs(d[1] * 16 - self.y + 16) < 48:
                self.drops.remove(d); self.got += 1

    def bite(self, n, who, quiet=False):
        self.life -= n
        if not quiet:
            self.hurt.append((self.tick / 60, who, round(n)))
        if self.life <= 0 and not self.dead:
            self.dead = who

    def legs(self, i, wet):
        if self.hook and self.hook[0] == "pull":
            hx, hy = self.hook[1:3]; dx, dy = hx - self.x, hy - (self.y - 21); d = math.hypot(dx, dy); self.vx = self.vy = 0; self.top = self.y
            if i.up and self.let:
                self.hook = None; self.vy = -JUMP; self.hold = 10; self.let = False; return
            self.let = self.let or not i.up
            if d > 4:
                nx, ny = self.x + dx / d * min(d, HOOK_PULL), self.y + dy / d * min(d, HOOK_PULL)
                if self.free(nx, self.y):
                    self.x = nx
                if self.free(self.x, ny):
                    self.y = ny
            return
        c = int(self.x // 16); on = [r for r in range(int((self.y - HIGH) // 16), int((self.y - 1) // 16) + 1) if 0 <= c < self.w and 0 <= r < self.h and self.k[c, r] == ROPE]
        if not self.rope and i.climb and on and not i.up:
            self.rope = True; self.grip = 0; self.vy = 0; self.flank = 1 if self.x > c * 16 + 8 else -1; self.shove = 0
        if self.rope:
            if not on or i.up and self.let:
                self.rope = False; self.let = False
                if i.up:
                    self.vy = -JUMP; self.hold = 12
            else:
                self.top = self.y; self.vx = 0; self.let = self.let or not i.up; self.hold = 0
                self.sway(c); self.grip = min(30, self.grip + 1) if i.climb else 0
                v = (ROPE_DOWN if i.climb > 0 else ROPE_UP) * self.grip / 30 * i.climb       # it starts slowly (measured)
                top = min(on)
                if v < 0 and self.y + v - HIGH < (top - 1) * 16 and not (0 <= c < self.w and top > 0 and self.k[c, top - 1] == ROPE):
                    v = min(0, max(v, (top - 1) * 16 + HIGH - self.y))                       # the upper end
                if v and not self.free(self.x, self.y + v) and self.free(c * 16 + 8 - 6 * self.flank, self.y + v):
                    self.flank = -self.flank; self.x = c * 16 + 8.0 + 6 * self.flank         # a corner in the way: round the rope
                if v and self.free(self.x, self.y + v):
                    self.y += v
                elif v > 0:                                                                  # feet on the floor
                    self.y = math.ceil(self.y / 16) * 16.0 if self.free(self.x, math.ceil(self.y / 16) * 16.0) else self.y; self.rope = False
                if i.side and not i.climb:                                                   # pushing sideways: off
                    self.shove += 1
                    if self.shove > 10 and self.flank != i.side and self.free(c * 16 + 8 + 6 * i.side, self.y):
                        self.flank = i.side; self.shove = 0                                  # the first push only swings me to the other side (measured)
                    elif self.shove > 10:
                        self.rope = False; self.vx = i.side * 1.0; self.shove = 0
                else:
                    self.shove = 0
                return
        speed, weight = (RUN / 2, FALL / 2) if wet else (RUN, FALL)
        if i.side:
            if self.vx * i.side < 0:
                self.vx += SLOW * i.side
            if self.vx * i.side < speed:
                self.vx = min(speed, self.vx * i.side + PUSH) * i.side
            elif self.feet and not wet and self.vx * i.side < NOW.run:
                self.vx = min(NOW.run, self.vx * i.side + PUSH * .2) * i.side           # boots: the rest comes slowly
        if not i.side or abs(self.vx) > (speed if wet else max(speed, NOW.run)):
            s = SLOW if self.feet else .1; self.vx = max(0, abs(self.vx) - s) * (1 if self.vx > 0 else -1)
        if i.up:
            if self.feet and self.let or wet and self.let:
                self.hold = HOLD; self.let = False
            elif self.let and self.spare and not self.feet:                  # the second jump, out of a bottle
                self.hold = NOW.again; self.let = self.spare = False; self.top = self.y
            if self.hold:
                self.vy = -JUMP * (.6 if wet else 1); self.hold -= 1
        else:
            self.let = True; self.hold = 0
        if not self.hold:
            self.vy = min(FAST / (2 if wet else 1), self.vy + weight)
        nx = self.x + self.vx                                        # sideways; one tile is climbed without a jump (game)
        if self.free(nx, self.y):
            self.x = nx
        elif self.feet and self.free(nx, self.y - 16) and self.free(self.x, self.y - 16):
            self.x = nx; self.y -= 16
        else:
            self.vx = 0
        ny = self.y + self.vy
        if self.vy > 0:
            r0, r1 = int(math.ceil(self.y / 16 - 1e-6)), int(ny // 16)
            for r in range(r0, r1 + 1):
                if self.floor(r * 16.0, i.climb > 0):
                    self.land(r * 16.0); return
            self.y = ny; self.feet = False
        else:
            if self.free(self.x, ny):
                self.y = ny
            else:
                self.vy = 0; self.hold = 0
            self.feet = False; self.top = min(self.top, self.y)

    def sway(self, c):
        """I hang 6 points beside the rope, so a shaft two tiles wide is enough (game)."""
        for side in (self.flank, -self.flank):
            x = c * 16 + 8.0 + 6 * side
            if self.free(x, self.y):
                self.flank = side; self.x += max(-3, min(3, x - self.x)); return

    def land(self, y):
        fall = (y - self.top) / 16; self.y = y; self.vy = 0; self.feet = True; self.top = y; self.spare = NOW.again > 0; c = int(self.x // 16)
        if fall > SAFE and not NOW.soft and not (0 <= c < self.w and self.k[c, int(y // 16) - 1] == WATER):
            self.bite(10 * (fall - SAFE), "fall")

    # ---- hands
    def arm(self, i):
        if i.slot:
            self.want_slot = i.slot
        if MAGIC and self.slot != self.want_slot and not self.swing:          # the old practice: the slot turned by itself (compare.py MAGICWHEEL)
            self.wheel += 1
            if self.wheel >= self.n["notch"] * 60:
                self.wheel = 0; self.slot = (self.slot - 1 + (1 if (self.want_slot - self.slot) % 10 <= 5 else -1)) % 10 + 1
        while not MAGIC and self.notches and self.notches[0][0] <= self.tick:              # notches come as late as keys; one sent while I swing is lost, as in the game
            d = self.notches.pop(0)[1]
            if not self.swing: self.slot = (self.slot - 1 - d) % 10 + 1
        x, y = self.x, self.y - 21
        if i.hook and not getattr(self, "pressed", False) and i.aim:
            tx, ty = self.x + i.aim[0] * 16, self.y + i.aim[1] * 16; d = math.hypot(tx - x, ty - y) or 1; self.hook = ["fly", x, y, (tx - x) / d * HOOK_FLY, (ty - y) / d * HOOK_FLY]; self.rope = False
        self.pressed = i.hook
        if self.hook and self.hook[0] == "fly":
            h = self.hook; h[1] += h[3]; h[2] += h[4]; c, r = int(h[1] // 16), int(h[2] // 16)
            if math.hypot(h[1] - x, h[2] - y) > HOOK_FAR or not (0 <= c < self.w and 0 <= r < self.h):
                self.hook = None
            elif self.k[c, r] in (SOLID, PLATFORM):
                self.hook = ["pull", c * 16 + 8.0, r * 16 + 8.0]; self.rope = False
        self.swing = max(0, self.swing - 1)
        if MELEE and getattr(self, "blade", None) and self.swing > 0: self.slash(*self.blade)      # the blade hurts all through its swing, not only as it starts
        self.mirror = self.mirror + 1 if i.use and self.slot == MIRROR else 0
        if self.mirror > 80:
            self.home = True
        if not i.use or self.swing or i.aim is None or self.slot != self.want_slot:
            return
        tx, ty = self.x / 16 + i.aim[0], self.y / 16 + i.aim[1]; c, r = int(tx // 1), int(ty // 1); near = abs(tx - x / 16) < REACH[0] and abs(ty - y / 16) < REACH[1] and 0 < c < self.w - 1 and 0 < r < self.h - 1
        if self.slot == BOW:
            self.swing = 26; self.shoot(tx, ty); return
        if self.slot == WHIP and MELEE:
            self.swing = SWORD["time"]; self.blade = (1 if i.aim[0] >= 0 else -1, set()); self.slash(*self.blade); return
        if not near:
            return
        touch = lambda c, r, also=(): self.wall[c, r] or any(self.k[a, b] in (SOLID, PLATFORM) + also for a, b in ((c - 1, r), (c + 1, r), (c, r - 1), (c, r + 1)))
        if self.slot == TORCH and self.k[c, r] == EMPTY and (c, r) not in self.lamps and self.torches and (self.wall[c, r] or any(self.k[a, b] == SOLID for a, b in ((c - 1, r), (c + 1, r), (c, r + 1)))):
            self.swing = 15; self.torches -= 1; self.lamps.append((c, r)); self.lit((c, r))
        elif self.slot == STRAND and self.ropes:
            while r < self.h - 1 and self.k[c, r] == ROPE:             # a rope on a rope grows at its lower end (wiki, measured)
                r += 1
            if self.k[c, r] == EMPTY and (c, r) not in self.lamps and touch(c, r, (ROPE,)):
                self.swing = 7; self.ropes -= 1; self.k[c, r] = ROPE
        elif self.slot == PLANK and self.planks and self.k[c, r] in (EMPTY, WATER) and (c, r) not in self.lamps and touch(c, r):
            self.swing = 12; self.planks -= 1; self.k[c, r] = PLATFORM                              # (guess: five a second)
        elif self.slot == PICK and self.k[c, r] in (SOLID, HEART, PLATFORM):
            self.swing = 15; what = self.k[c, r]; self.work[c, r] = self.work.get((c, r), 0) + 1
            if self.work[c, r] >= (2 if what != HEART else 3):
                if what == HEART:
                    for a in range(c - 1, c + 2):
                        for b in range(r - 1, r + 2):
                            if self.k[a, b] == HEART:
                                self.k[a, b] = EMPTY
                    self.drops.append((c + .5, r + 1.0))
                else:
                    self.k[c, r] = EMPTY

    # ---- creatures, simple ones: crawlers that hop after me, bats that flutter
    def beasts(self):
        if self.want_foes and self.tick % 60 == 0 and len(self.foes) < 4 and self.rnd.random() < self.want_foes / 60:
            for _ in range(20):
                c, r = int(self.x / 16 + self.rnd.choice((-1, 1)) * self.rnd.integers(20, 34)), int(self.y / 16 + self.rnd.integers(-12, 12))
                if 2 < c < self.w - 2 and 3 < r < self.h - 2 and all(self.k[c, r - j] == EMPTY for j in range(2)):
                    bat = self.rnd.random() < .35; walk = MELEE and not bat and self.rnd.random() < .5
                    self.foes.append(dict(x=c * 16 + 8.0, y=r * 16.0, vx=0.0, vy=0.0, bat=bat, walk=walk, life=20 if bat else 50 if walk else 45, rest=0, stun=0)); break
        for f in self.foes[:]:
            dx, dy = self.x - f["x"], self.y - 20 - f["y"]; s = 1 if dx > 0 else -1
            if f["bat"]:
                d = math.hypot(dx, dy) or 1; f["vx"] += .06 * dx / d + self.rnd.normal(0, .12); f["vy"] += .06 * dy / d + self.rnd.normal(0, .12); v = math.hypot(f["vx"], f["vy"]); k = min(1, 2.6 / max(v, .01)); f["vx"] *= k; f["vy"] *= k
            elif f.get("walk"):                                                     # a zombie: walks at me, steps up a tile, slowed while knocked back
                f["vy"] = min(10, f["vy"] + .3); f["stun"] = f.get("stun", 0) - 1; ground = self.hard(int(f["x"] // 16), int((f["y"] + 2) // 16))
                if f["stun"] < 0 and ground:
                    f["vx"] = .85 * s
                    if self.hard(int((f["x"] + 10 * s) // 16), int((f["y"] - 8) // 16)): f["vy"] = -4.6
            else:
                f["vy"] = min(10, f["vy"] + .3); f["rest"] -= 1
                if f["rest"] < 0 and self.hard(int(f["x"] // 16), int((f["y"] + 2) // 16)):
                    f["vy"] = -5.5; f["vx"] = 1.6 * s; f["rest"] = int(self.rnd.integers(50, 110))
            for ax, v in (("x", "vx"), ("y", "vy")):
                new = dict(f); new[ax] += f[v]
                if self.hard(int(new["x"] // 16), int((new["y"] - .01) // 16)):
                    if ax == "x" or not f["bat"]:
                        f[v] = 0 if ax == "y" else -f[v] * .5
                    if ax == "y":
                        f["vx"] *= .5 if not f["bat"] else 1
                        f["y"] = round(f["y"] / 16) * 16.0 if not f["bat"] else f["y"]
                else:
                    f[ax] = new[ax]
            if abs(dx) < 20 and abs(self.y - f["y"]) < 44 and self.tick > self.safe:
                self.safe = self.tick + 40; self.bite(self.rnd.uniform(13, 22), "bat" if f["bat"] else "zombie" if f.get("walk") else "crawler"); self.vx = 4.5 * s; self.vy = -3.5; self.feet = False; self.rope = False
            if math.hypot(dx, dy) > 60 * 16:
                self.foes.remove(f)

    def slash(self, face, hit):
        """A swing in front of me: every foe in its arc loses life and is pushed back (knockback is what keeps a held spot safe: the player, 00:28)."""
        x0, y0 = self.x / 16, self.y / 16 - 1.3
        for f in self.foes[:]:
            fx, fy = (f["x"] / 16 - x0) * face, f["y"] / 16 - .6 - y0
            if id(f) not in hit and -.6 < fx < SWORD["reach"] + .6 and abs(fy) < SWORD["high"]:
                hit.add(id(f))
                f["life"] -= SWORD["dmg"]; f["vx"] = face * SWORD["knock"]; f["vy"] = -2.5; f["rest"] = max(f.get("rest", 0), 30); f["stun"] = 20
                if f["life"] <= 0:
                    self.foes.remove(f); self.kills += 1

    def shoot(self, tx, ty):
        """An arrow hits what stands on its way, seven times out of ten (guess), if no earth lies between."""
        x0, y0 = self.x / 16, self.y / 16 - 1.3; d = math.hypot(tx - x0, ty - y0) or 1; ux, uy = (tx - x0) / d, (ty - y0) / d
        for f in sorted(self.foes, key=lambda f: math.hypot(f["x"] / 16 - x0, f["y"] / 16 - y0)):
            fx, fy = f["x"] / 16 - x0, f["y"] / 16 - .7 - y0; along = fx * ux + fy * uy; side = abs(fx * uy - fy * ux)
            if 0 < along < 34 and side < 1.2 + along * .04 and not any(self.hard(int(x0 + ux * s), int(y0 + uy * s)) for s in np.arange(.5, along, .5)):
                if self.rnd.random() < .7:
                    f["life"] -= 16; f["vx"] += 1.5 * ux
                    if f["life"] <= 0:
                        self.foes.remove(f); self.kills += 1
                return

    # ---- what the skills get and give, like limbs/game.py
    def act(self, intent):
        now = self.tick / 60; seen = next((q for q in reversed(self.past) if now - q.t >= self.n["late"]), self.past[0]).slot if self.past else self.slot
        d = self.turner.turn(seen, intent.slot, now)                         # the wheel as in limbs/game.py: I see my slot only in the late picture
        if d: self.notches.append((self.tick + int(self.n["keys"] * 60 * self.rnd.uniform(.5, 1.6)), d)); self.notches.sort(key=lambda q: q[0])
        self.queue.append((self.tick + int(self.n["keys"] * 60 * self.rnd.uniform(.5, 1.6)), intent)); self.queue.sort(key=lambda q: q[0])

    def potion(self):
        if self.tick >= self.drink and self.potions:
            self.drink = self.tick + 3600; self.potions -= 1; self.life = min(self.full, self.life + 50); return True

    def sense(self):
        """A picture of a moment ago. The ground reader works beside and answers later still."""
        n = self.n; self.off = np.clip(self.off + self.rnd.normal(0, .02, 2), -n["drift"], n["drift"]); now = self.tick / 60
        foes = [(f["x"] / 16 + self.rnd.normal(0, .15), f["y"] / 16 + self.rnd.normal(0, .15), f["vx"] * 3.75, f["vy"] * 3.75) for f in self.foes if abs(f["x"] - self.x) < 33 * 16 and abs(f["y"] - self.y) < 24 * 16
                and (self.light[int(np.clip(f["x"] // 16, 0, self.w - 1)), int(np.clip(f["y"] // 16 - 1, 0, self.h - 1))] > .1
                     or self.slot == TORCH and self.torches > 0 and .91 ** ((abs(f["x"] - self.x) + abs(f["y"] - self.y)) / 16) > .1)]      # a torch in my hand shows them too, as in the game (19 Dec: bats ate me unseen while I held one)
        x, y = self.x / 16 + self.off[0] + self.rnd.normal(0, n["shake"]), self.y / 16 + self.off[1] + self.rnd.normal(0, n["shake"])
        if self.eye is None or now - self.eye[0] > .5:
            self.eye = now, x, y, 0.0, 0.0
        elif now > self.eye[0]:                                          # speed is only guessed from two places, and smoothed (as in player.py)
            dt = now - self.eye[0]; self.eye = now, x, y, .5 * self.eye[3] + .5 * (x - self.eye[1]) / dt, .5 * self.eye[4] + .5 * (y - self.eye[2]) / dt
        s = State(now, x, y, self.eye[3], self.eye[4], False, max(0, self.life), self.full, max(0, self.air / 60), self.slot, foes)
        s.radar = sum(1 for f in self.foes if math.hypot(f["x"] - self.x, f["y"] - self.y) < 50 * 16)          # the radar line: every foe, dark or not (range a guess: 50 tiles)
        s.ropes, s.torches, s.planks = self.ropes, self.torches, self.planks; s.moved = self.home                                             # ground stays False here: nobody tells me. The body feels it: not falling, not rising
        if self.pending and now >= self.pending[0]:
            _, s.grid, s.at, s.hearts = self.pending; self.pending = None
        if self.pending is None and now - self.last_read >= n["read"]:
            self.last_read = now; self.pending = (now + n["age"], *self.read())
        self.past.append(s); self.past = [q for q in self.past if now - q.t <= .6]
        old = next((q for q in reversed(self.past) if now - q.t >= n["late"]), self.past[0]); out = State(**{**old.__dict__}); out.grid, out.at, out.hearts = s.grid, s.at, s.hearts; out.t = now; return out

    def read(self):
        """120 x 66 tiles around me as the ground reader gives them. It knows no ropes: they are air to it."""
        ox, oy = int(round(self.x / 16 + self.off[0])) - int(round(self.x / 16)), int(round(self.y / 16 + self.off[1])) - int(round(self.y / 16)); cx, cy = int(round(self.x / 16)), int(round(self.y / 16)); x0, x1, y0, y1 = max(0, cx - 59), min(self.w, cx + 59), max(0, cy - 33), min(self.h, cy + 32)
        k = self.k[x0:x1, y0:y1]; l = self.light[x0:x1, y0:y1]; g = np.where(k >= ROPE, EMPTY, k).astype(np.int8)
        g = np.where(self.odd[x0:x1, y0:y1], self.like[x0:x1, y0:y1], g); r = self.rnd.random(g.shape) < self.n["fresh"]; g = np.where(r, self.rnd.choice([EMPTY, SOLID], g.shape), g)
        if self.slot == TORCH:                                          # a torch in my hand lights the way too
            a = np.zeros(k.shape, np.float32); a[min(a.shape[0] - 1, max(0, int(self.x // 16) - x0)), min(a.shape[1] - 1, max(0, int(self.y // 16) - 2 - y0))] = 1; l = np.maximum(l, self.spread(a, k))
        g = np.where(l > np.where(k == SOLID, *EYES[:2]), g, DARK); hearts = []
        for c, j in zip(*np.nonzero((k == HEART) & (l > EYES[2]))):
            c, j = c + x0, j + y0
            if self.k[c - 1, j] != HEART and self.k[c, j - 1] != HEART and abs(c - cx) < 55 and self.rnd.random() < .85:
                hearts.append((c + 1.0 + ox, j + 2.0 + oy))                    # the middle of its foot
        return g.T, (x0 + ox, y0 + oy), hearts
