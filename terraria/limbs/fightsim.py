"""fightsim.py [N] | trace NAME WEAPON MODE [SEED] [naive]   a fight bench (19 Dec evening, the player: "test your fighter now? simulate
for the enemies you have seen, use different weapons, and take your knock back into consideration ... in case of insufficient
lighting back off first to safety, then light, then start fighting. dont hardcode, fighting should be robust. and sometimes you
are active, sometimes you are passive").

A line world with height (x tiles east +, y tiles above the floor), DT 0.05 s. What it models:
  - the foes from my death log (deaths.md): slime, zombie, demon eye, cave bat, skeleton, ghost, giant antlion charger, plus the
    skeleton archer from the situations, and UNKNOWN creatures with random stats that no rule can know (held out);
  - five weapons with their own reach, timing, shape and knockback; the hit lands part-way through the use, so timing matters;
  - MY knockback: a hit pushes me away from the attacker (about 1.4 + damage/25 tiles in 0.25 s, no control meanwhile) and gives
    0.67 s of immunity; the push can carry me into lava, into the dark, or into a second foe;
  - light: day surface lit; night surface lit 7 tiles round me; caves lit only 6 tiles round torches, 4 round a held torch,
    3 round lava. Eyes as measured (scenarios.py): nothing seen in the dark, within 0.8 tiles of my body or 2 tiles of my
    pointer, 8 % of looks missed; names read within 8 tiles;
  - projectiles (arrows, my arrows) that a jump can clear.
Modes the caller gives: hunt (kill them), hold (keep this place 30 s), pass (reach a point 25 tiles east).
The fighter (fighter.py) gets only the observation dict; the world's stats never reach it.
"""
import math, random, sys, json
from dataclasses import dataclass, field
from percept import Obs, Seen, Act, profile

DT, T_END = .05, 40.0
SAFE_FALL = 25                  # tiles I may fall unhurt; 10 life for each more (world.SAFE, the wiki)
G, JUMP_V, WALK = 20.0, 11.0, 3.0                       # a jump peaks at 3 tiles after 0.55 s

WEAPONS = {                                              # my own gear: the fighter may read these (tooltips)
    "shortsword": dict(shape="stab", use=.25, dmg=7,  reach=1.7, width=.6, kb=1.5),
    "broadsword": dict(shape="arc",  use=.35, dmg=10, reach=2.4, high=2.4, kb=3.5),
    "spear":      dict(shape="stab", use=.55, dmg=9,  reach=3.6, width=.6, kb=3.0),
    "whip":       dict(shape="stab", use=.6,  dmg=10, reach=4.2, width=.8, kb=1.5),
    "bow":        dict(shape="shot", use=.5,  dmg=7,  speed=18.0, range=24.0, width=.5, kb=.5),
}
HIT_AT = .35                                             # the blow lands this far through the use

KINDS = {                                                # the world's secrets
    "slime":     dict(hp=14, dmg=6,  move="hop",   speed=2.5, size=.5, kbm=1.0),
    "zombie":    dict(hp=45, dmg=14, move="walk",  speed=1.3, size=.5, kbm=.5),
    "demon eye": dict(hp=60, dmg=18, move="fly",   speed=4.5, accel=4.0, size=.5, kbm=1.2),
    "cave bat":  dict(hp=16, dmg=13, move="flit",  speed=3.5, size=.4, kbm=1.5),
    "skeleton":  dict(hp=60, dmg=20, move="walk",  speed=2.0, size=.5, kbm=.5),
    "ghost":     dict(hp=50, dmg=20, move="float", speed=1.2, size=.5, kbm=.3, phase=True),
    "antlion charger": dict(hp=45, dmg=22, move="charge", speed=6.0, accel=5.0, size=.6, kbm=.6),
    "archer":    dict(hp=70, dmg=16, move="keep",  speed=1.0, size=.5, kbm=.4, keep=9.0, shoot=dict(every=2.2, speed=15.0, range=18.0, h=1.4)),
    "bunny":     dict(hp=5,  dmg=0,  move="wander", speed=1.0, size=.4, kbm=1.0, harmless=True),
}


def unknown_kind(r):
    """A creature no rule was written for: random body, speed, toughness and way of attacking."""
    move = r.choice(["walk", "hop", "fly", "flit", "charge", "float", "keep"])
    k = dict(hp=r.uniform(15, 90), dmg=r.uniform(8, 26), move=move, speed=r.uniform(.8, 5.0), accel=r.uniform(2, 6), size=r.uniform(.35, .8),
             kbm=r.uniform(0, 1.5), phase=r.random() < .15)
    if move == "keep": k.update(keep=r.uniform(6, 12), shoot=dict(every=r.uniform(1.4, 3), speed=r.uniform(9, 18), range=r.uniform(12, 20), h=r.uniform(.6, 1.8)))
    return k


@dataclass
class Foe:
    id: int
    name: str
    k: dict
    x: float
    y: float = 0.0
    born: float = 0.0
    hp: float = 0.0
    vx: float = 0.0
    vy: float = 0.0
    push: float = 0.0        # seconds of being knocked back
    cd: float = 0.0
    fly: bool = False


@dataclass
class Shot:
    x: float
    y: float
    vx: float
    dmg: float
    mine: bool
    vy: float = 0.0
    src: float = 0.0
    life: float = 3.0
    hit: set = field(default_factory=set)


def fight(name, place, foes, **kw):
    return dict(name=name, place=place, foes=foes, **kw)


def ledge(side, d, depth):
    """The ground ends d tiles to that side and does not come back."""
    return (d, d + 60.0, depth) if side > 0 else (-d - 60.0, -d, depth)


def gap(x, width, depth):
    """A hole width tiles wide whose near edge is at x."""
    return (x, x + width, depth) if x > 0 else (x - width, x, depth)


def situations(r, held_out=False):
    """Fights from my death log and their cousins. foes: (kind, x, y, born). Sides random where it should not matter."""
    j = lambda a, b: r.uniform(a, b); s = lambda: r.choice((-1, 1))
    if held_out:
        out = []
        for i in range(6):
            place = r.choice(["day", "night", "cave"]); n = r.choice([1, 1, 2])
            fs = [("?", s() * j(6, 14), j(0, 3), j(0, 3)) for _ in range(n)]
            kw = {}
            if place == "cave": kw = dict(torches=r.choice([[0, 6], [-9], []]), torch_n=r.choice([0, 4]))
            if r.random() < .3: kw["lava"] = (lambda a: (a, a + 2.5))(-fs[0][1] / abs(fs[0][1]) * j(2.5, 4) - 1.25)
            out.append(fight(f"unknown creature {i + 1}", place, fs, **kw))
        for i, sit in enumerate(out):                                     # drops too, drawn apart so the old draws stay as they were
            rr = random.Random(hash((r.getstate()[1][i + 7], i)))
            if rr.random() < .3: sit["pits"] = [ledge(-1 if sit["foes"][0][1] > 0 else 1, rr.uniform(2, 4), rr.choice([10, 45]))]
        return out
    a, b = s(), s()
    return [
        fight("slime, day", "day", [("slime", a * j(5, 9), 0, 0)]),
        fight("two slimes, both sides, day", "day", [("slime", j(5, 8), 0, 0), ("slime", -j(5, 8), 0, j(0, 1.5))]),
        fight("zombie, night", "night", [("zombie", a * j(8, 12), 0, 0)]),
        fight("three zombies, night", "night", [("zombie", a * j(9, 12), 0, 0), ("zombie", a * j(12, 15), 0, j(0, 2)), ("zombie", -a * j(9, 13), 0, j(1, 3))]),
        fight("demon eye, night", "night", [("demon eye", a * j(10, 14), 4, 0)]),
        fight("two demon eyes, night", "night", [("demon eye", a * j(10, 14), 4, 0), ("demon eye", b * j(12, 16), 5, j(1, 4))]),
        fight("cave bat, lit cave", "cave", [("cave bat", a * j(6, 9), 1.5, 0)], torches=[0, a * 6, -a * 6]),
        fight("cave bat, dark cave", "cave", [("cave bat", a * j(6, 9), 1.5, 0)], torches=[], torch_n=5),
        fight("skeleton, dark, light behind", "cave", [("skeleton", a * j(8, 11), 0, 0)], torches=[-a * 7], torch_n=3),
        fight("skeleton, dark, no torches", "cave", [("skeleton", a * j(8, 11), 0, 0)], torches=[-a * 8], torch_n=0),
        fight("ghost through the wall, night", "night", [("ghost", a * j(9, 12), 1.5, 0)], walls=[a * 3.0]),
        fight("antlion charger, day", "day", [("antlion charger", a * j(12, 16), 0, 0)]),
        fight("archer in a lit cave", "cave", [("archer", a * j(12, 15), 0, 0)], torches=[0, a * 6, a * 12, -a * 6]),
        fight("archer in the dark", "cave", [("archer", a * j(12, 15), 0, 0)], torches=[0], torch_n=4),
        fight("zombie, lava behind me, night", "night", [("zombie", a * j(7, 10), 0, 0)], lava=(-a * j(2.5, 3.5) - 1.25, -a * j(2.5, 3.5) + 1.25)),
        fight("bat, lava behind me, lit cave", "cave", [("cave bat", a * j(6, 9), 1.5, 0)], torches=[0, a * 6], lava=(-a * 3 - 1.25, -a * 3 + 1.25)),
        fight("slime and skeleton pincer, cave", "cave", [("slime", a * j(4, 6), 0, 0), ("skeleton", -a * j(7, 10), 0, 0)], torches=[0, 6, -6]),
        fight("bunny and a zombie, night", "night", [("bunny", a * j(2, 4), 0, 0), ("zombie", -a * j(9, 12), 0, j(1, 3))]),
        # the ground ends (19 Dec, the brains' first run on the body: knocked off a ledge, a fall of about 60 tiles)
        fight("slime, cliff behind me, day", "day", [("slime", a * j(5, 8), 0, 0)], pits=[ledge(-a, j(2, 3.5), 60)]),
        fight("zombie, gap behind me, night", "night", [("zombie", a * j(8, 11), 0, 0)], pits=[gap(-a * j(2.5, 3.5), 2.0, 40)]),
        fight("cave bat, ledge behind me, lit cave", "cave", [("cave bat", a * j(6, 9), 1.5, 0)], torches=[0, a * 6, -a * 6], pits=[ledge(-a, j(2, 3), 45)]),
        fight("skeleton, dark ledge behind me", "cave", [("skeleton", a * j(8, 11), 0, 0)], torches=[a * 3], torch_n=3, pits=[ledge(-a, j(2.5, 4), 45)]),
        fight("slime, a gap on the way, day", "day", [("slime", a * j(5, 8), 0, 0)], pits=[gap(j(9, 11), 2.0, 40)]),
    ]


class World:
    def __init__(self, s, weapon, mode, rng):
        self.s, self.r, self.mode = s, rng, mode; self.w = WEAPONS[weapon]; self.weapon = weapon
        self.place = s["place"]; self.walls = list(s.get("walls", []))
        self.torches = list(s.get("torches", [])); self.torch_n = s.get("torch_n", 5); self.lava = s.get("lava")
        self.t = 0.0; self.me = 0.0; self.my = 0.0; self.vy = 0.0; self.push = 0.0; self.push_v = 0.0; self.life = 100.0; self.iframe = 0.0
        self.use_cd = 0.0; self.pending = None; self.aim = (99.0, 0.0); self.busy = 0.0; self.held = False
        self.goal = 25.0 if mode == "pass" else None; self.home = 0.0
        self.foes = []
        for i, (kind, x, y, b) in enumerate(s["foes"]):
            k = unknown_kind(rng) if kind == "?" else KINDS[kind]
            name = "unknown creature" if kind == "?" else kind
            self.foes.append(Foe(i, name, k, x, y if k["move"] in ("fly", "flit", "float") else 0.0, b, k["hp"], fly=k["move"] in ("fly", "flit", "float")))
        self.shots = []; self.hit_now = None; self.burned = 0.0; self.kills = 0; self.harmless_hit = 0; self.swings = 0; self.whiffs = 0
        self.torches_used = 0; self.hits = 0; self.blind_hits = 0; self.events = []
        self.pits = list(s.get("pits", [])); self.in_pit = None; self.fell = 0          # (west, east, depth): the ground ends there

    # --- light and sight --------------------------------------------------------------------------------------------------
    def light(self, x):
        if self.lava and self.lava[0] - 3 <= x <= self.lava[1] + 3: return True
        if self.place == "day": return True
        if self.place == "night": return abs(x - self.me) < 7 or any(abs(x - t) < 6 for t in self.torches)
        return any(abs(x - t) < 6 and not self.blocked(t, x) for t in self.torches) or (self.held and abs(x - self.me) < 4)

    def blocked(self, a, b):
        lo, hi = min(a, b), max(a, b)
        return any(lo < w < hi for w in self.walls)

    def seen(self, f):
        if self.t < f.born or f.hp <= 0 or not self.light(f.x): return False
        if math.hypot(f.x - self.me, f.y - (self.my + 1.3)) < .8: return False
        if math.hypot(f.x - self.me - self.aim[0], f.y - self.my - 1.3 - self.aim[1]) < 2: return False
        if self.blocked(f.x, self.me): return False
        return self.r.random() > .08

    # --- harm -------------------------------------------------------------------------------------------------------------
    def hurt(self, dmg, frm):
        if self.iframe > 0: return False
        self.life -= dmg; self.iframe = .67; self.hits += 1
        side = 0 if frm is None else (1 if self.me >= frm else -1)
        if side:
            self.push, self.push_v = .25, side * (1.4 + dmg / 25) / .25
            self.pending = None; self.busy = 0.0                       # a hit breaks what I was doing
        self.hit_now = side
        return True

    def touch(self, f):
        return abs(f.x - self.me) < .5 + f.k["size"] and self.my - f.k["size"] <= f.y <= self.my + 2.6 + f.k["size"]

    def move_me(self, dx):
        x1 = self.me + dx
        for w in self.walls:
            if self.me < w <= x1 + .5: x1 = w - .6
            if x1 - .5 <= w < self.me: x1 = w + .6
        self.me = x1
        if self.in_pit: self.me = min(max(self.me, self.in_pit[0] + .3), self.in_pit[1] - .3)    # at the bottom: no way back up

    # --- one step ---------------------------------------------------------------------------------------------------------
    def step(self, a):
        self.hit_now = None; self.held = False; dt = DT
        # my body
        if self.busy > 0:
            self.busy -= dt
            if self.busy <= 0 and self.torch_n > 0: self.torches.append(self.me); self.torch_n -= 1; self.torches_used += 1
        elif self.push > 0:
            self.push -= dt; self.move_me(self.push_v * dt)
        else:
            self.move_me(a.move * WALK * dt)
            if a.jump and self.my <= 0: self.vy = JUMP_V
            u = a.use
            if u == "torch" and self.torch_n > 0 and self.pending is None: self.busy = .3
            elif u == "hold" and self.torch_n > 0: self.held = True
            elif isinstance(u, tuple) and self.use_cd <= 0:
                ax, ay = u; self.aim = (ax, ay)                  # the pointer sits on the screen: it moves with me
                self.use_cd = self.w["use"]; self.pending = (self.w["use"] * HIT_AT, ax, ay); self.swings += 1
        if self.my > 0 or self.vy > 0:
            self.my += self.vy * dt; self.vy -= G * dt
            if self.my <= 0: self.my, self.vy = 0.0, 0.0
        self.use_cd -= dt; self.iframe -= dt
        if self.pending:
            left, ax, ay = self.pending; left -= dt
            if left <= 0: self.blow(ax, ay); self.pending = None
            else: self.pending = (left, ax, ay)
        # the foes
        for f in self.foes:
            if self.t < f.born or f.hp <= 0: continue
            self.foe_step(f, dt)
        # projectiles
        for p in self.shots:
            p.x += p.vx * dt; p.y += p.vy * dt; p.life -= dt
            if any(min(p.x - p.vx * dt, p.x) < w < max(p.x - p.vx * dt, p.x) for w in self.walls): p.life = 0; continue
            if p.mine:
                for f in self.foes:
                    if f.hp > 0 and self.t >= f.born and f.id not in p.hit and abs(f.x - p.x) < .4 + f.k["size"] and abs(f.y + (0 if f.fly else .5) - p.y) < .5 + f.k["size"]:
                        self.damage(f, p.dmg, 1 if p.vx > 0 else -1); p.life = 0; break
            elif abs(p.x - self.me) < .5 and self.my - .2 <= p.y <= self.my + 2.6:
                if self.hurt(p.dmg, p.src): pass
                p.life = 0
        self.shots = [p for p in self.shots if p.life > 0]
        if self.lava and self.lava[0] <= self.me <= self.lava[1] and self.my < .3:
            if self.hurt(12, None): self.burned += 12
        if self.in_pit is None and self.my < .3:
            for a, b, depth in self.pits:
                if a <= self.me <= b:                                             # off the edge: the fall hurts whatever my immunity
                    self.in_pit = (a, b); self.fell += 1; dmg = max(0, depth - SAFE_FALL) * 10
                    if dmg: self.life -= dmg; self.hit_now = 0
                    break
        self.t += dt

    def blow(self, ax, ay):
        w = self.w; face = 1 if ax >= 0 else -1; hx, hy = self.me, self.my + 1.3
        if w["shape"] == "shot":
            d = max(.01, math.hypot(ax, ay)); self.shots.append(Shot(hx, hy, ax / d * w["speed"], w["dmg"], True, vy=ay / d * w["speed"], life=w["range"] / w["speed"]))
            return
        hit = False
        for f in self.foes:
            if f.hp <= 0 or self.t < f.born or self.blocked(f.x, self.me): continue
            fy = f.y + (0 if f.fly else .5); dx, dy = f.x - hx, fy - hy
            if w["shape"] == "arc":
                ok = -.3 <= dx * face <= w["reach"] + f.k["size"] and -1.8 <= dy <= w["high"]
            else:
                d = max(.01, math.hypot(ax, ay)); ux, uy = ax / d, ay / d
                along = dx * ux + dy * uy; across = abs(dx * uy - dy * ux)
                ok = -.2 <= along <= w["reach"] + f.k["size"] and across <= w["width"] + f.k["size"]
            if ok: self.damage(f, w["dmg"], face); hit = True
        if not hit: self.whiffs += 1

    def damage(self, f, dmg, face):
        f.hp -= dmg
        if f.k.get("harmless"): self.harmless_hit += 1
        if f.hp <= 0: self.kills += 1; return
        kb = self.w["kb"] * f.k["kbm"]
        if kb > 0: f.push = .25; f.vx = face * kb / .25

    def foe_step(self, f, dt):
        k = f.k; dx = self.me - f.x; side = 1 if dx > 0 else -1; mv = k["move"]
        if f.push > 0:
            f.push -= dt; nx = f.x + f.vx * dt
            if k.get("phase") or not self.blocked(f.x, nx): f.x = nx
            if f.push <= 0: f.vx = 0.0
            return
        if k.get("harmless"):
            f.x += self.r.uniform(-1, 1) * k["speed"] * dt; return
        tx = f.x
        if mv == "walk":
            if abs(dx) > .2: tx = f.x + side * min(k["speed"] * dt, abs(dx))
        elif mv == "hop":
            f.cd -= dt
            if f.y > 0 or f.vy > 0:
                tx = f.x + f.vx * dt; f.y += f.vy * dt; f.vy -= G * dt
                if f.y <= 0: f.y, f.vy, f.vx = 0.0, 0.0, 0.0
            elif f.cd <= 0:
                f.cd = self.r.uniform(.6, 1.4); f.vy = 7.0; f.vx = side * min(k["speed"], abs(dx) / .7 + .3) * self.r.uniform(.8, 1.3)
        elif mv in ("fly", "charge"):
            f.vx += side * k.get("accel", 4) * dt; f.vx = max(-k["speed"], min(k["speed"], f.vx)); tx = f.x + f.vx * dt
            if mv == "fly":
                ty = self.my + 1.3 + math.sin(self.t * 2 + f.id) * 1.2; f.y += max(-3 * dt, min(3 * dt, ty - f.y))
        elif mv == "flit":
            f.vx += (side * k["speed"] - f.vx) * 2 * dt + self.r.gauss(0, 1) * 10 * dt; f.vx = max(-k["speed"] * 1.3, min(k["speed"] * 1.3, f.vx))
            tx = f.x + f.vx * dt; f.y = min(3.0, max(.3, f.y + self.r.gauss(0, 1) * 4 * dt + (self.my + 1.3 - f.y) * dt))
        elif mv == "float":
            if abs(dx) > .2: tx = f.x + side * min(k["speed"] * dt, abs(dx))
            f.y += (self.my + 1.3 - f.y) * dt
        elif mv == "keep":
            d = abs(dx)
            if d < k["keep"] - 2: tx = f.x - side * k["speed"] * dt
            elif d > k["keep"] + 3: tx = f.x + side * k["speed"] * dt
            f.cd -= dt; sh = k["shoot"]
            if f.cd <= 0 and d < sh["range"] and not self.blocked(f.x, self.me):
                f.cd = sh["every"] * self.r.uniform(.8, 1.2); self.shots.append(Shot(f.x, sh["h"], side * sh["speed"], k["dmg"], False, src=f.x))
        if k.get("phase") or not self.blocked(f.x, tx): f.x = tx
        elif mv in ("fly", "charge", "flit"): f.vx = 0.0
        if self.touch(f):
            if self.hurt(k["dmg"], f.x):
                if mv in ("fly", "charge", "flit"): f.vx = -side * abs(f.vx) * .6         # it bounces off and comes round again

    # --- what my senses report --------------------------------------------------------------------------------------------
    def obs(self):
        lit_me = self.light(self.me)
        knock = None
        if self.hit_now is not None: knock = self.hit_now if self.r.random() < (.9 if lit_me else .4) else None
        seen = []
        for f in self.foes:
            if self.seen(f):
                seen.append(Seen(f.id, round(f.x - self.me, 2), round(f.y, 2), f.name if abs(f.x - self.me) < 8 else "unknown"))
        shots = [(round(p.x - self.me, 2), round(p.y, 2), p.vx) for p in self.shots if not p.mine and self.light(p.x)]
        hazards = []
        if self.lava and (self.lava[0] - self.me < 14 and self.me - self.lava[1] < 14): hazards.append((self.lava[0] - self.me, self.lava[1] - self.me, "lava"))
        for a, b, depth in self.pits:                                             # an edge is seen only where it is lit
            edge = a if a > self.me else b if b < self.me else self.me
            if abs(edge - self.me) < 14 and depth > 4 and self.light(edge): hazards.append((a - self.me, b - self.me, "drop"))
        walls = {sd: min([abs(w - self.me) for w in self.walls if (w - self.me) * sd > 0] + [99]) for sd in (-1, 1)}
        return Obs(t=round(self.t, 2), pos=round(self.me + self.r.gauss(0, .05), 2), y=round(self.my, 2), life=self.life, hit=self.hit_now is not None,
                   knock=knock, seen=seen, shots=shots, light=profile(lambda d: self.light(self.me + d)), hazards=hazards, walls=walls, torch_n=self.torch_n,
                   weapon=self.w, ready=self.use_cd <= 0 and self.busy <= 0 and self.push <= 0, pushed=self.push > 0, busy=self.busy > 0, mode=self.mode,
                   place=self.place, night=self.place == "night", goal=None if self.goal is None else self.goal - self.me)

    def over(self):
        hostile = [f for f in self.foes if f.hp > 0 and not f.k.get("harmless")]
        if self.mode == "pass": return self.me >= self.goal
        if self.mode == "hold": return self.t >= 30 or not hostile
        return not hostile


def run(s, Fighter, weapon, mode, seed, rec=None):
    rng = random.Random(seed); w = World(s, weapon, mode, rng); me = Fighter(weapon=WEAPONS[weapon], mode=mode)
    while w.t < T_END and w.life > 0 and not w.over():
        o = w.obs(); a = me.step(o)
        if rec is not None: rec(w, o, a, me)
        w.step(a)
    hostile = [f for f in w.foes if not f.k.get("harmless")]
    return dict(died=w.life <= 0, lost=round(100 - max(w.life, 0), 1), ok=w.life > 0 and w.over(), t=round(w.t, 1), kills=w.kills, of=len(hostile),
                burned=w.burned, fell=w.fell, harmless=w.harmless_hit, swings=w.swings, whiffs=w.whiffs, torches=w.torches_used, hits=w.hits)


def bench(Fighters, N=10, held_out=False, modes=("hunt", "hold", "pass"), weapons=tuple(WEAPONS)):
    names = [x["name"] for x in situations(random.Random(0), held_out)]
    res = {}
    for i, n in enumerate(names):
        for wpn in weapons:
            for m in modes:
                for who, F in Fighters.items():
                    rs = [run(situations(random.Random(k), held_out)[i], F, wpn, m, 1000 * i + k) for k in range(N)]
                    res[(n, wpn, m, who)] = rs
    return names, res


def summary(names, res, who_list, by="name"):
    def agg(rs):
        n = len(rs)
        return dict(died=sum(r["died"] for r in rs) / n, lost=sum(r["lost"] for r in rs) / n, ok=sum(r["ok"] for r in rs) / n,
                    burned=sum(r["burned"] > 0 for r in rs) / n, fell=sum(r["fell"] > 0 for r in rs) / n, harmless=sum(r["harmless"] > 0 for r in rs) / n)
    keys = {"name": 0, "weapon": 1, "mode": 2}[by]; groups = {}
    for key, rs in res.items(): groups.setdefault((key[keys], key[3]), []).extend(rs)
    rows = sorted({g[0] for g in groups}, key=lambda x: names.index(x) if x in names else 0)
    print(f"{by:34s} " + "  ".join(f"{w + ' died/lost/ok':>22s}" for w in who_list))
    for r_ in rows:
        cells = []
        for w in who_list:
            a = agg(groups[(r_, w)]); cells.append(f"{a['died']:4.0%} {a['lost']:5.1f} {a['ok']:4.0%}")
        print(f"{r_:34s} " + "  ".join(f"{c:>22s}" for c in cells))
    for w in who_list:
        a = agg([r for (k, rs) in res.items() if k[3] == w for r in rs])
        print(f"  {w}: died {a['died']:.1%}, lost {a['lost']:.1f}, done {a['ok']:.0%}, burned in lava {a['burned']:.1%}, fell {a['fell']:.1%}, hit a harmless one {a['harmless']:.1%}")


if __name__ == "__main__":
    import fighter
    F = {"naive": fighter.Naive, "fighter": fighter.Fighter}
    a = sys.argv[1:]
    if a and a[0] == "trace":
        name, wpn, mode = a[1], a[2], a[3]; seed = int(a[4]) if len(a) > 4 else 1; who = a[5] if len(a) > 5 else "fighter"
        held = name.startswith("unknown")
        i = [x["name"] for x in situations(random.Random(0), held)].index(next(x["name"] for x in situations(random.Random(0), held) if x["name"].startswith(name)))
        s = situations(random.Random(seed), held)[i]; last = [None]
        def rec(w, o, act, me):
            key = (str(act), getattr(me, "why", ""))
            if key != last[0] or o.hit:
                truth = ", ".join(f"{f.name}@{f.x - w.me:+.1f}/{f.y:.1f} hp{f.hp:.0f}" + ("" if w.seen(f) else "(unseen)") for f in w.foes if f.hp > 0 and w.t >= f.born)
                print(f"{w.t:5.2f} me {w.me:6.2f} y{w.my:3.1f} life {w.life:5.1f} {'HIT' if o.hit else '   '} k {str(o.knock):>4} -> {act} | {getattr(me, 'why', '')}   [{truth}]")
                last[0] = key
        print(s["name"], wpn, mode); print(run(s, F[who], wpn, mode, 1000 * i + seed, rec)); sys.exit()      # the same run as the bench's
    N = int(a[0]) if a else 10
    names, res = bench(F, N)
    for by in ("name", "weapon", "mode"): summary(names, res, list(F), by); print()
    names, res = bench(F, N, held_out=True)
    print("HELD OUT (creatures with random stats):"); summary(names, res, list(F), "name")
