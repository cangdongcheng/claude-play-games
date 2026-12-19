"""core/eye.py   The Eye of Cthulhu fight, practised before it is tried: a model of the boss, the arenas, my bow, and one fight verb.

    python -X utf8 eye.py table [N]        the gear table: policy x weapon x life x defence x potions, N fights a cell (default 100)
    python -X utf8 eye.py sense [N]        aim error and lag around the best policy
    python -X utf8 eye.py one POLICY       one fight
    python -X utf8 eye.py validate [N]     film (eye_film.json) vs model, the user's gear
    python -X utf8 eye.py report           markdown tables from eye_table.json
    EYE_HITS=0.6 before any of these: the model fitted to the user's damage taken (eye_results.md)

Same style as agent.py: `fight` is a verb (a generator that gets a State and gives an Intent, ends with (hit, why)); `Run.do` runs it
and writes one ledger row. The world here (`Arena`) gives State and takes Intent like limbs/world.py, with a late picture (LAG).

Units inside: points (16 a tile) and ticks (60 a second), y down, my place = the middle of my feet. Outside (State, Intent): tiles, seconds.
Every number has its mark: (wiki) terraria.wiki.gg, Desktop 1.4.4, Classic, read 20 Dec 2026. (source) the game's code as I remember it:
the wiki gives no such number, so it is a GUESS unless `eye_film.py` checked it (then: (film)). (world) from limbs/world.py. (guess) mine.
"""
import math, os, sys, json, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "limbs"))
from world import Intent, State, RUN, PUSH, SLOW, JUMP, HOLD, FALL, FAST, HIGH
from agent import Run, Ledger

# ---- the boss (Classic)
EYE_LIFE = 2800                      # (wiki)
EYE_HALF = 1400                      # (wiki) below half it turns: phase 2
EYE_DEF = (12, 0)                    # (wiki) defence, phase 1 and phase 2
EYE_DMG = (15, 23)                   # (wiki) contact damage, phase 1 and 2 (Expert's low-life 40 does not exist in Classic: wiki)
EYE_BOX = (100, 110)                 # (source) its hit box in points; the sprite is about 105 wide on the film (film)
HOVER = dict(speed=(6.0, 6.0), gain=(.05, .07), above=(200, 200),   # (source) hover: top speed (points a tick), gain a tick toward its spot, points above my head
             ticks=(600, 200))       # (source, fitted to the film) ticks it hovers before its dashes, phase 1 and 2: the Eye stood 8.9 tiles above the user (median) on film; 360/120 gave 3.3
DASH = dict(speed=(6.0, 6.8), full=(40, 40), ticks=(120, 90), n=3)  # (source) a dash: speed (points a tick: 22.5 and 25.5 tiles a second), ticks at full speed,
                                                                      # ticks a dash lasts in all (it slows by .975 a tick after `full`), dashes in a row (wiki: three)
SPIN = 150                           # (source) ticks it spins in place while it turns (wiki: it spins; no number)
SERVANT = dict(life=8, dmg=12, every=110, most=4, speed=4.0, gain=.1, box=20)   # (wiki) life 8, damage 12, defence 0, 3-4 per hover;
                                                                                  # (source) one every 110 ticks of hover, top speed, gain, box: guesses
# ---- me
HURT = 40                            # (wiki) ticks nothing hurts me after a hit
FLUNG = 4.5, 3.5                     # (world, wiki) a hit throws me sideways and up, points a tick
REGEN = (8.0, 1.0)                   # (guess) after 8 s without a hit I heal 1 life a second (the game's clock is faster later; the fight is short)
POTION = dict(heal=50, sick=3600)    # (wiki) Lesser Healing Potion: 50 life; (task) 60 s of Potion Sickness
DAWN = 480.0                         # (guess) seconds of night left after the summon: the Eye leaves at dawn (wiki: night is 9 min)
BOWS = {"wooden": (4, 6.1, 30), "iron": (8, 6.6, 28), "gold": (11, 6.6, 26), "platinum": (13, 6.6, 25)}   # (wiki) damage, velocity, use time
ARROWS = {"wooden": (5, 3.0, 0.0), "flaming": (7, 3.5, 1 / 3)}      # (wiki) damage, velocity; (source) chance to set On Fire!
FIRE = dict(ticks=180, dps=4.0)      # (source) On Fire! on a creature: 3 s, 4 life a second (the Eye is immune only to Confused: wiki)
ARROW_G = (15, .1, 16.0)             # (source) an arrow flies straight for 15 ticks, then falls .1 point a tick a tick, at most 16
VARY, CRIT = .15, .04                # (source) damage varies by 15 % either way; 4 % of shots strike twice as hard
SCREEN = (60, 37)                    # (film) tiles from me to the screen's edge at 1920x1200, zoom 1
# ---- arenas
WIDE = 90                            # (film) tiles of the user's platform rows, roughly; flat ground the same
ROWS = 5                             # (film) tiles between the two platform rows
CART = dict(top=48.75 * 16 / 60, gain=9 * 16 / 3600)   # (wiki) basic Minecart: 48.75 tiles a second at most, 9 tiles a second a second
HIT_SCALE = float(os.environ.get("EYE_HITS", 1.0))   # share of the model's contacts that count. 1: the model as built, which takes about twice the user's
                                                    # damage (eye_results.md: lowest life 166 of 400 vs 261-299 on film). 0.5: fitted so the policy `user` loses what the user lost
LAG = .25                            # (world/agent) seconds from what I see to my key working
AIM_ERR = 1.0                        # tiles: where my pointer lands around where I meant (sd; the film: see eye_results.md)


def damage(base, defence, rnd):
    d = base * rnd.uniform(1 - VARY, 1 + VARY)
    return max(1, round(d - defence / 2)) * (2 if rnd.random() < CRIT else 1)


class Arena:
    """One fight. io for Run: sense() -> State (late by LAG), act(Intent). `tick()` = 3 game ticks (the verb looks 20 times a second)."""
    def __init__(self, seed, ground="platforms", life=400, defence=9, bow="gold", arrow="flaming", potions=0, lag=LAG, noise=.15):
        self.rnd = np.random.default_rng(seed); self.ground = ground; self.full = self.life = float(life); self.defence = defence
        self.bow = BOWS[bow]; self.arrow = ARROWS[arrow]; self.potions = potions; self.lag = lag; self.noise = noise
        self.t = 0; self.x = WIDE * 8.0; self.y = 0.0; self.vx = self.vy = 0.0; self.feet = True; self.hold = 0; self.let = True; self.drop = 0
        self.hurt_until = 0; self.last_hit = -9999; self.sick = 0; self.cool = 0; self.cart = 1 if ground == "cart" else 0
        self.ex, self.ey = self.x + self.rnd.uniform(-40, 40) * 16, self.y - 21 - 40 * 16   # it comes in from above the screen (guess)
        self.evx = self.evy = 0.0; self.elife = float(EYE_LIFE); self.phase = 1; self.mode = "hover"; self.k = 0; self.dashes = 0; self.spun = 0
        self.fire = 0; self.servants = []; self.arrows = []; self.past = []; self.i = Intent(); self.low = self.life
        self.hits = []; self.by = {}; self.trace = []; self.shots = self.landed = 0; self.p2_at = None

    # ---- the boss
    def eye(self):
        p = self.phase - 1; cx, cy = self.x, self.y - 21
        if self.mode == "hover":
            tx, ty = cx - self.ex, cy - HOVER["above"][p] - self.ey; d = math.hypot(tx, ty) or 1; sp, g = HOVER["speed"][p], HOVER["gain"][p]
            for v, want in (("evx", tx / d * sp), ("evy", ty / d * sp)):
                a = getattr(self, v)
                if a < want: a += g + (g if a < 0 < want else 0)
                elif a > want: a -= g + (g if a > 0 > want else 0)
                setattr(self, v, a)
            self.k += 1
            if self.phase == 1 and self.k % SERVANT["every"] == 0 and len(self.servants) < SERVANT["most"]:
                self.servants.append([self.ex, self.ey, 0.0, 0.0, SERVANT["life"]])
            if self.phase == 1 and self.elife < EYE_HALF:
                self.mode = "spin"; self.k = 0
            elif self.k >= HOVER["ticks"][p]:
                self.mode = "dash"; self.k = 0; self.dashes = 0; self.aim_dash()
        elif self.mode == "dash":
            self.k += 1
            if self.k > DASH["full"][p]: self.evx *= .975; self.evy *= .975
            if self.k >= DASH["ticks"][p]:
                self.dashes += 1; self.k = 0
                if self.dashes >= DASH["n"]: self.mode = "hover"
                else: self.aim_dash()
        elif self.mode == "spin":
            self.evx *= .95; self.evy *= .95; self.k += 1
            if self.k >= SPIN: self.mode = "hover"; self.phase = 2; self.k = 0; self.p2_at = self.t / 60
        self.ex += self.evx; self.ey += self.evy

    def aim_dash(self):
        p = self.phase - 1; tx, ty = self.x - self.ex, self.y - 21 - self.ey; d = math.hypot(tx, ty) or 1
        self.evx, self.evy = tx / d * DASH["speed"][p], ty / d * DASH["speed"][p]

    def minions(self):
        for s in self.servants:
            tx, ty = self.x - s[0], self.y - 21 - s[1]; d = math.hypot(tx, ty) or 1
            s[2] += max(-SERVANT["gain"], min(SERVANT["gain"], tx / d * SERVANT["speed"] - s[2])); s[3] += max(-SERVANT["gain"], min(SERVANT["gain"], ty / d * SERVANT["speed"] - s[3]))
            s[0] += s[2]; s[1] += s[3]

    def touch(self, x, y, w, h):
        return abs(x - self.x) < w / 2 + 10 and abs(y - (self.y - 21)) < h / 2 + 21

    def bite(self, n, push_from, who="eye"):
        if self.t < self.hurt_until: return
        self.by[who] = self.by.get(who, 0) + 1
        if self.rnd.random() > HIT_SCALE: self.hurt_until = self.t + HURT; return   # calibration: a share of contacts that would not happen to the user (see HIT_SCALE)
        n = max(1, round(n * self.rnd.uniform(1 - VARY, 1 + VARY) - self.defence / 2))
        self.life -= n; self.hurt_until = self.t + HURT; self.last_hit = self.t; self.hits.append((round(self.t / 60, 1), n))
        if not self.cart: self.vx = FLUNG[0] * (1 if self.x > push_from else -1); self.vy = -FLUNG[1]; self.feet = False; self.hold = 0

    # ---- me
    def legs(self, i):
        if self.cart:                                                         # the cart goes by itself; I can only jump (guess: as high as on foot)
            v = abs(self.vx); v = min(CART["top"], v + CART["gain"]); self.vx = v * self.cart
            if self.x + self.vx < 32 or self.x + self.vx > WIDE * 16 - 32: self.cart = -self.cart; self.vx = -self.vx   # a bumper sends it back (guess: at the same speed)
        else:
            if i.side:
                if self.vx * i.side < 0: self.vx += SLOW * i.side
                if self.vx * i.side < RUN: self.vx = min(RUN, self.vx * i.side + PUSH) * i.side
            elif self.feet:
                self.vx = max(0, abs(self.vx) - SLOW) * (1 if self.vx > 0 else -1)
            elif abs(self.vx) > RUN: self.vx *= .98
        if i.up:
            if self.feet and self.let: self.hold = HOLD; self.let = False; self.feet = False
            if self.hold: self.vy = -JUMP; self.hold -= 1
        else:
            self.let = True; self.hold = 0
        if not self.hold: self.vy = min(FAST, self.vy + FALL)
        self.x = min(WIDE * 16 - 12, max(12, self.x + self.vx))
        ny = self.y + self.vy
        if self.vy >= 0:
            floors = [0.0] + ([-ROWS * 16.0] if self.ground == "platforms" and not (i.climb > 0 or self.drop > 0) else [])
            land = [f for f in floors if self.y <= f <= ny]
            if land: self.y = max(land) if False else min(land); self.vy = 0; self.feet = True; self.drop = 0; return
            self.feet = False
        self.y = ny
        if i.climb > 0 and self.feet: self.drop = 12

    def shoot(self, i):
        if self.cool > 0: self.cool -= 1; return
        if not i.use or i.aim is None: return
        dmg, v0, use = self.bow[0] + self.arrow[0], self.bow[1] + self.arrow[1], self.bow[2]
        tx, ty = i.aim; d = math.hypot(tx, ty) or 1
        self.arrows.append([self.x, self.y - 21, tx / d * v0, ty / d * v0, 0]); self.cool = use; self.shots += 1

    def fly(self):
        p = self.phase - 1; hw, hh = EYE_BOX[0] / 2, EYE_BOX[1] / 2
        for a in self.arrows[:]:
            a[4] += 1
            if a[4] > ARROW_G[0]: a[3] = min(ARROW_G[2], a[3] + ARROW_G[1])
            a[0] += a[2]; a[1] += a[3]
            hit = None
            for s in self.servants:
                if abs(a[0] - s[0]) < SERVANT["box"] / 2 + 4 and abs(a[1] - s[1]) < SERVANT["box"] / 2 + 4: hit = s; break
            if hit:
                hit[4] -= damage(self.bow[0] + self.arrow[0], 0, self.rnd); self.arrows.remove(a)
                if hit[4] <= 0: self.servants.remove(hit)
                continue
            if abs(a[0] - self.ex) < hw + 4 and abs(a[1] - self.ey) < hh + 4:
                self.elife -= damage(self.bow[0] + self.arrow[0], EYE_DEF[p], self.rnd); self.landed += 1; self.arrows.remove(a)
                if self.rnd.random() < self.arrow[2]: self.fire = FIRE["ticks"]
                continue
            if a[4] > 600 or abs(a[0] - self.x) > 80 * 16 or abs(a[1] - self.y) > 60 * 16: self.arrows.remove(a)

    def step(self):
        i = self.i
        if getattr(i, "heal", False) and self.potions and self.t >= self.sick and self.life < self.full:
            self.potions -= 1; self.sick = self.t + POTION["sick"]; self.life = min(self.full, self.life + POTION["heal"])
        self.legs(i); self.shoot(i); self.eye(); self.minions(); self.fly()
        if self.fire: self.fire -= 1; self.elife -= FIRE["dps"] / 60
        p = self.phase - 1
        if self.touch(self.ex, self.ey, *EYE_BOX): self.bite(EYE_DMG[p], self.ex, f"eye {self.mode}")
        for s in self.servants:
            if self.touch(s[0], s[1], SERVANT["box"], SERVANT["box"]): self.bite(SERVANT["dmg"], s[0], "servant")
        if self.t - self.last_hit > REGEN[0] * 60: self.life = min(self.full, self.life + REGEN[1] / 60)
        self.low = min(self.low, self.life); self.t += 1
        if self.t % 10 == 0:                                                  # 6 times a second, as eye_film.py reads the film
            dx, dy = (self.ex - self.x) / 16, (self.ey - self.y + 21) / 16
            self.trace.append((self.t / 60, math.hypot(dx, dy), -dy, bool(self.i.use)))

    # ---- what the verb gets and gives (as limbs/world.py)
    def tick(self):
        for _ in range(3):
            if self.life > 0 and self.elife > 0: self.step()

    def act(self, intent):
        self.i = intent

    def sense(self):
        n = self.noise; now = self.t / 60
        seen = abs(self.ex - self.x) < SCREEN[0] * 16 and abs(self.ey - self.y) < SCREEN[1] * 16
        foes = ([(self.ex / 16 + self.rnd.normal(0, n), self.ey / 16 + self.rnd.normal(0, n), self.evx * 3.75, self.evy * 3.75, "eye")] if seen and self.elife > 0 else []) + \
               [(s[0] / 16, s[1] / 16, s[2] * 3.75, s[3] * 3.75, "servant") for s in self.servants]
        s = State(now, self.x / 16, self.y / 16, self.vx * 3.75, self.vy * 3.75, self.feet, max(0, self.life), self.full, 10, 4, foes)
        s.boss = max(0.0, self.elife) / EYE_LIFE; s.potions = self.potions; s.sick = max(0, self.sick - self.t) / 60; s.ground_kind = self.ground
        self.past.append(s); self.past = [q for q in self.past if now - q.t <= self.lag + .2]
        old = next((q for q in reversed(self.past) if now - q.t >= self.lag - 1e-9), self.past[0])
        out = State(**{k: v for k, v in old.__dict__.items() if k in State.__dataclass_fields__}); out.__dict__.update({k: v for k, v in old.__dict__.items() if k not in State.__dataclass_fields__})
        out.t = now; out.won = self.elife <= 0; out.dead = self.life <= 0; return out


# ---- the verb
def lead(s, me, foe, v0, lag):
    """Where to point (tiles from my feet as they will be when the key works) so an arrow meets the foe: its place now + its speed x (lag + flight),
    my own place moved on by my speed x lag; the drop of the arrow after its straight part is added above. Two rounds of the flight time."""
    mx, my = me[0] + s.vx * lag, me[1] + s.vy * lag
    fx, fy = foe[0] + foe[2] * lag, foe[1] + foe[3] * lag; t = 0.0
    for _ in range(2):
        px, py = fx + foe[2] * t, fy + foe[3] * t
        t = math.hypot(px - mx, py - (my - 1.3)) / (v0 * 3.75)
    fall = max(0.0, t * 60 - ARROW_G[0]); drop = .5 * ARROW_G[1] * fall * fall / 16
    return px - mx, py - drop - my


def fight(policy="user", heal_at=.35, aim_err=AIM_ERR, lag=LAG, v0=10.1, jump_every=(1.5, 4.0), seed=0):
    """Kill the Eye of Cthulhu. Aim ahead of it by the arrow's flight, hold fire all the time, move by `policy`:
      user   run one way, turn at the arena's end, jump every few seconds; on platform rows land on the upper row and drop again (the user's film)
      dodge  as user, and jump at once when the Eye dashes at me (the user's tip: 'already running on a platform, jump over it')
      kite   as dodge, and turn whenever the Eye gets ahead of me (more than 2 tiles), so it stays behind; at most once a second
      stand  stand still and shoot
      cart   ride the minecart on its track (it turns at the bumpers by itself); only aim (and jump when it dashes, if `jump` in policy)
    Heal below `heal_at` of my life. Ends: won / dead / dawn."""
    rnd = np.random.default_rng(seed + 777); s = yield Intent(); side = 1; next_jump = s.t + rnd.uniform(*jump_every); up_until = 0; drop_at = 1e9; turned = -9
    while True:
        if getattr(s, "won", False): return True, "won"
        if getattr(s, "dead", False) or s.life <= 0: return False, "dead"
        if s.t > DAWN: return False, "dawn"
        i = Intent(slot=4)
        eye = next((f for f in s.foes if f[4] == "eye"), None)
        near = min((f for f in s.foes if f[4] == "servant"), key=lambda f: math.hypot(f[0] - s.x, f[1] - s.y), default=None)
        target = near if near and math.hypot(near[0] - s.x, near[1] - s.y) < SERVANT_FIRST else eye     # a Servant close by first: it bites every 2/3 s
        if target:
            dx, dy = lead(s, (s.x, s.y), target, v0, lag)
            i.aim = (dx + rnd.normal(0, aim_err), dy + rnd.normal(0, aim_err)); i.use = True
        if s.life < heal_at * s.full and getattr(s, "potions", 0) and getattr(s, "sick", 1) <= 0: i.heal = True
        if policy in ("user", "dodge", "kite"):
            if s.x > WIDE - 4: side = -1; turned = s.t
            elif s.x < 4: side = 1; turned = s.t
            elif policy == "kite" and eye and (eye[0] - s.x) * side > 2 and s.t - turned > 1.0 and min(s.x, WIDE - s.x) > 12:
                side = -side; turned = s.t                                                  # the Eye is ahead of me: turn, keep it behind (the user turned every 4.5 s)
            i.side = side
            if s.t >= next_jump: up_until = s.t + .3; next_jump = s.t + rnd.uniform(*jump_every)
            if policy in ("dodge", "kite") and eye and s.ground:
                ex, ey = eye[0] - s.x, eye[1] - (s.y - 1.3); sp = math.hypot(eye[2], eye[3]); d = math.hypot(ex, ey) or 1
                if sp > 15 and (eye[2] * -ex + eye[3] * -ey) / (sp * d) > .8 and d < 14: up_until = s.t + .3
            i.up = s.t < up_until
            if s.y < -ROWS + .5 and s.ground and drop_at > s.t + 9: drop_at = s.t + rnd.uniform(1.5, 4)   # on the upper row: drop again soon
            if s.t >= drop_at: i.climb = 1; drop_at = 1e9
        elif policy.startswith("cart") and "jump" in policy and eye and s.ground:
            ex, ey = eye[0] - s.x, eye[1] - (s.y - 1.3); sp = math.hypot(eye[2], eye[3]); d = math.hypot(ex, ey) or 1
            if sp > 15 and (eye[2] * -ex + eye[3] * -ey) / (sp * d) > .8 and d < 14: up_until = s.t + .3
            i.up = s.t < up_until
        s = yield i


SERVANT_FIRST = 8                    # tiles: a Servant nearer than this is shot before the Eye (guess)
ARENA = dict(kite="platforms", user="platforms", dodge="platforms", stand="platforms", cart="cart", cartjump="cart")


def one(policy="user", seed=0, ground=None, life=400, defence=9, bow="gold", arrow="flaming", potions=0, heal_at=.35, aim_err=AIM_ERR, lag=LAG, ledger=None):
    """One fight -> dict: won, why, seconds, life lost (my lowest life below full), hits, share of arrows that landed, phase 2 time."""
    a = Arena(seed, ground or ARENA[policy], life, defence, bow, arrow, potions, lag); v0 = BOWS[bow][1] + ARROWS[arrow][1]
    row = Run(a, ledger, a.tick).do("eye_fight", f"{policy} {bow}+{arrow} {life}/{defence} pots {potions}", fight(policy, heal_at, aim_err, lag, v0, seed=seed))
    tr = a.trace; passes = []
    for p, q, r in zip(tr, tr[1:], tr[2:]):
        if q[1] < 5 and q[1] <= p[1] and q[1] <= r[1] and (not passes or q[0] - passes[-1] > .6): passes.append(q[0])
    film = dict(fire=float(np.mean([q[3] for q in tr])) if tr else 0, dist=float(np.median([q[1] for q in tr])) if tr else 0,
                above=float(np.median([q[2] for q in tr])) if tr else 0, passes=len(passes))
    return dict(film=film, won=row.hit, why=row.got, seconds=a.t / 60, lost=a.full - a.low, hits=len(a.hits), landed=a.landed / max(1, a.shots), p2=a.p2_at, p2_len=(a.t / 60 - a.p2_at) if a.p2_at else None, by=a.by)


def cell(args):
    kw, n = args
    rs = [one(seed=k, **kw) for k in range(n)]
    return dict(kw=kw, win=float(np.mean([r["won"] for r in rs])), sec=float(np.median([r["seconds"] for r in rs if r["won"]] or [np.nan])),
                lost=float(np.median([r["lost"] for r in rs])), hits=float(np.median([r["hits"] for r in rs])), landed=float(np.mean([r["landed"] for r in rs])),
                p2=float(np.median([r["p2"] for r in rs if r["p2"]] or [np.nan])), p2_len=float(np.median([r["p2_len"] for r in rs if r["p2_len"] and r["won"]] or [np.nan])),
                why={w: sum(r["why"] == w for r in rs) for w in ("won", "dead", "dawn")})


def validate(n=100):
    """Film vs model: the user's own fight (player_09: Gold Bow + Flaming Arrows, 20 hearts = 400 life, defence 9, platform rows, no potion used)
    against `n` fights of the policy `user` with the same gear. The film's numbers come from eye_film.py (its cache eye_film.json)."""
    import eye_film as ef
    f = ef.summary(json.load(open(os.path.join(HERE, "eye_film.json"))), ef.keylog())
    rs = [one("user", seed=k, life=400, defence=9) for k in range(n)]
    q = lambda xs: "%.1f (%.1f-%.1f)" % (np.median(xs), np.percentile(xs, 10), np.percentile(xs, 90))
    film_lost = ((20 - f["hearts_low"]) * 20 - 19, (20 - f["hearts_low"]) * 20 + 19)
    rows = [("fight seconds", f["seconds"], q([r["seconds"] for r in rs])),
            ("phase 2 begins, s", f["phase2_at"], q([r["p2"] for r in rs if r["p2"]])),
            ("phase 2 lasts, s", f["phase2_seconds"], q([r["p2_len"] for r in rs if r["p2_len"]])),
            ("share of time firing", f["fire_share"], q([r["film"]["fire"] for r in rs])),
            ("Eye's distance from me, tiles (median)", f["eye_dist_median"], q([r["film"]["dist"] for r in rs])),
            ("Eye above me, tiles (median)", f["eye_above_median"], q([r["film"]["above"] for r in rs])),
            ("close passes (< 5 tiles)", "%d (Eye seen in %d %% of frames)" % (len(f["close_passes"]), 100 * f["eye_seen"]), q([r["film"]["passes"] for r in rs])),
            ("lowest life, of 400", "%d-%d (hearts read whole: %d of 20)" % (400 - film_lost[1], 400 - film_lost[0], f["hearts_low"]), q([400 - r["lost"] for r in rs])),
            ("hits taken", "not readable (a hit is 10-19 life, under one heart)", q([r["hits"] for r in rs])),
            ("arrows that land", "not readable", q([r["landed"] for r in rs])),
            ("won", "yes", "%d of %d" % (sum(r["won"] for r in rs), n))]
    print("%-40s %-45s %s" % ("", "film (player_09)", "model, median (10-90 %%), %d fights" % n))
    for r in rows: print("%-40s %-45s %s" % r)
    return rows


def report():
    """Markdown tables from eye_table.json: win rate per policy; then, for the best policy, win / median seconds / median life lost."""
    out = json.load(open(os.path.join(HERE, "eye_table%s.json" % ("" if HIT_SCALE == 1 else "_hits%g" % HIT_SCALE)))); pols = sorted({c["kw"]["policy"] for c in out}, key=lambda p: -np.mean([c["win"] for c in out if c["kw"]["policy"] == p]))
    W = lambda b, a: f"{b} bow + {a} arrow"
    print("Mean win rate over all gear cells:", ", ".join("%s %.2f" % (p, np.mean([c["win"] for c in out if c["kw"]["policy"] == p])) for p in pols))
    for p in pols:
        print(f"\n**{p}**: win rate (no potions / 5 Lesser Healing Potions)\n\n| weapon | life | def 0 | def 5 | def 9 |\n|---|---|---|---|---|")
        for b, a in WEAPONS:
            for l in (100, 200, 300):
                cs = {(c["kw"]["defence"], c["kw"]["potions"]): c for c in out if c["kw"]["policy"] == p and c["kw"]["bow"] == b and c["kw"]["arrow"] == a and c["kw"]["life"] == l}
                print(f"| {W(b, a)} | {l} | " + " | ".join("%.2f / %.2f" % (cs[(d, 0)]["win"], cs[(d, 5)]["win"]) for d in (0, 5, 9)) + " |")
    p = pols[0]
    print(f"\n**{p}**, median seconds of a won fight and median life lost (no potions), def 0 / 5 / 9\n\n| weapon | life | seconds | life lost | lost by: dead / dawn of 100 (def 0) |\n|---|---|---|---|---|")
    for b, a in WEAPONS:
        for l in (100, 200, 300):
            cs = {c["kw"]["defence"]: c for c in out if c["kw"]["policy"] == p and c["kw"]["bow"] == b and c["kw"]["arrow"] == a and c["kw"]["life"] == l and c["kw"]["potions"] == 0}
            print(f"| {W(b, a)} | {l} | " + " / ".join("%.0f" % cs[d]["sec"] for d in (0, 5, 9)) + " | " + " / ".join("%.0f" % cs[d]["lost"] for d in (0, 5, 9)) + " | %d / %d |" % (cs[0]["why"]["dead"], cs[0]["why"]["dawn"]))


WEAPONS = [("wooden", "wooden"), ("wooden", "flaming"), ("iron", "flaming"), ("gold", "flaming")]


def grid(cells, n, procs=14):
    from multiprocessing import Pool
    with Pool(procs) as p: return p.map(cell, [(kw, n) for kw in cells], chunksize=1)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "one"
    if what == "one":
        r = one(*(sys.argv[2:3] or ["user"])); print(r)
    elif what == "table":
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 100; pol = sys.argv[3].split(",") if len(sys.argv) > 3 else ["user", "dodge", "kite", "stand", "cart"]
        cells = [dict(policy=p, bow=b, arrow=a, life=l, defence=d, potions=k) for p in pol for b, a in WEAPONS for l in (100, 200, 300) for d in (0, 5, 9) for k in (0, 5)]
        t = time.time(); out = grid(cells, n); json.dump(out, open(os.path.join(HERE, "eye_table%s.json" % ("" if HIT_SCALE == 1 else "_hits%g" % HIT_SCALE)), "w")); print("cells", len(out), "in %.0f s" % (time.time() - t))
    elif what == "report":
        report()
    elif what == "validate":
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 100; validate(n)
    elif what == "sense":
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 100; base = json.loads(sys.argv[3]) if len(sys.argv) > 3 else dict(policy="dodge", bow="gold", arrow="flaming", life=200, defence=5, potions=0)
        cells = [dict(base, aim_err=e) for e in (1, 2, 4)] + [dict(base, lag=l) for l in (.15, .25, .4)]
        out = grid(cells, n); json.dump(out, open(os.path.join(HERE, "eye_sense.json"), "w"))
        for c in out: print(c["kw"], "win %.2f sec %.0f lost %.0f landed %.2f" % (c["win"], c["sec"], c["lost"], c["landed"]))
