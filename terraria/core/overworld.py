"""core/overworld.py   The surface by day and by night: the part of the game the practice caves never had, and where I died live.

Why (20 Dec, deaths 68 and 69; the player: "validation failed completely ... you should have enough real data to build better
simulations and address the domain gap"): the practice world was caves only, with at most 4 made-up creatures. Live I walked a
surface with steps, my own 38-tile shaft, the Guide, slimes by day, zombies and Demon Eyes by night, holding a Wooden Sword.

Built on limbs/world.py (its legs were fitted to the player's film on 18 Dec). New here:
  land()      a surface with steps up to 3 tiles, pits (fall damage), walkable cave mouths into a big cave, pools, the sea at both ends
  the clock   15 minutes of day, 9 of night (wiki); by night the sun gives NIGHT_SUN
  creatures   by their real numbers (wiki): life, damage, defense, knockback resistance; how they move from the game's code as I
              remember it (the wiki gives no speeds). The Guide: moves, never bites, takes no blow, and keeps two thirds of the enemies away
  arrivals    the game's own rule (wiki): one chance in 600 a tick by day, 360 by night, sooner when few are alive, at most 5 / 6
              alive, born 62 to 84 tiles away, gone 12.5 s after leaving my surroundings
  weapons     Wooden Sword and Copper Shortsword by their real numbers; the sword's arc: behind and over me, then in front
  healing     the game's (wiki): a clock since the last hit; nothing for 10 s, then faster and faster (live 20 Dec: 57 -> 100 in 45 s)

Every number carries its mark: (wiki), (source) = the game's code from memory, a guess until measured, or (guess).
`validate.py` holds the numbers measured live that this world has to reproduce before a result from it counts.
"""
import math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "limbs"))
import world
from world import World, EMPTY, SOLID, WATER, WHIP, HALF, HIGH

world.MELEE = True
# Marks: (wiki) terraria.wiki.gg, Desktop, Classic, read 20 Dec 2026. (source) the game's code as I remember it: the wiki gives no
# number, so it is a GUESS until measured on a film. (guess) mine.
WEAPONS = {"wooden sword": dict(time=20, dmg=7, knock=5.0, size=32, reach=2.4, high=2.4),      # (wiki, since 1.4.4) damage 7, use time 20, knockback 5, swings by itself. size: the blade's box in points (source)
           "copper shortsword": dict(time=13, dmg=5, knock=4.0, size=0, reach=1.7, high=1.0)}  # (wiki) damage 5, use time 13, knockback 4. A stab: its reach and height in tiles (guess)
KINDS = dict(                                   # (wiki, Classic) life, damage, defense; push = 1 - knockback resistance. box: width, height in points (source)
    green=dict(life=14, dmg=6, armour=0, push=1.2, move="hop", box=(22, 16)),
    blue=dict(life=25, dmg=7, armour=2, push=1.0, move="hop", box=(24, 18)),
    zombie=dict(life=45, dmg=14, armour=6, push=.5, move="walk", box=(18, 40)),
    eye=dict(life=60, dmg=18, armour=2, push=.8, move="fly", box=(30, 32)),
    guide=dict(life=250, dmg=0, armour=15, push=0, move="stroll", box=(18, 40), friendly=True),
    # ---- strangers (fear.py's test, 20 Dec): kinds the walker has never met and has no rule for. ALL (guess), made up on purpose;
    # they arrive only with Overworld(strangers=True). A flyer that flits, one that passes through blocks, a fast runner, one that
    # strikes from range (its shots are not things the senses show).
    bat=dict(life=16, dmg=12, armour=0, push=1.0, move="flit", box=(18, 16)),
    ghost=dict(life=40, dmg=16, armour=4, push=.3, move="phase", box=(24, 36)),
    runner=dict(life=30, dmg=14, armour=2, push=.7, move="dash", box=(18, 36)),
    spitter=dict(life=35, dmg=12, armour=2, push=.5, move="spit", box=(20, 30)))
STRANGE = dict(night=dict(zombie=.3, eye=.1, bat=.15, ghost=.15, runner=.15, spitter=.15),      # (guess) which kind arrives, with strangers=True
               day=dict(green=.4, blue=.2, runner=.2, spitter=.2))
SHOT = dict(every=150, speed=5.0, far=16, dmg=12)  # (guess) a spitter: one shot each 2.5 s when I am within 16 tiles, 19 tiles a second, stopped by solid ground
DAY, NIGHT = 15 * 60.0, 9 * 60.0                # (wiki) seconds: day from 4:30 AM to 7:30 PM, 24 minutes in all
SPAWN = dict(day=(600, 5), night=(360, 6),      # (wiki, Forest surface) one chance in N each tick; how many may be alive
             near=(62, 84),                     # (wiki) tiles to my side where a creature is born: outside the screen
             keep=(60, 37.5), fresh=937, kept=750,   # (wiki) within these tiles of me its clock is held at 12.5 s; born with 15.6 s; at 0 it is gone
             eye=1 / 6, green=2 / 3)            # (source) by night one in six is a Demon Eye, the rest Zombies (far more eyes at new moon: wiki). By day green or blue (guess)
HURT = 40                                       # (wiki) ticks nothing can hurt me after a hit: 0.67 s
FLUNG = 4.5, 3.5                                # (wiki) a hit throws me 23 mph away and 18 mph up: points a tick
WALK = dict(top=1.0, gain=.07, drag=.8)         # (source) a Zombie: at most 1 point a tick (3.75 tiles a second), gains .07 a tick; pushed faster, it loses a fifth each tick on the ground
EYE = dict(top=(4.0, 1.5), gain=(.1, .04), turn=(.05, .01))    # (source) a Demon Eye, sideways and up/down: top speed, gain a tick toward me, gain a tick while still flying away
HOP = dict(small=(2.0, 6.0), big=(3.0, 8.0), wait=(120, 120, 200), air=(.2, 3.0))   # (source) a slime: two small hops and a big one; the wait counts 1 a tick, 2 once it is after me
NIGHT_SUN = .2                                  # (guess) the surface at night: the top two rows of ground readable, creatures seen
PIT, MOUTH = 34, 16                             # rows a pit goes down (my live shaft: 38); rows a cave mouth slopes down


def land(seed, width=700, h=110, pits=1, mouths=1, pools=1):
    """-> tiles[col, row], top row of each column, the spawn column, features [(what, col from, col to)].
    Features stand east of spawn first (the walk goes east), the rest west."""
    r = np.random.default_rng(seed); k = np.zeros((width, h), np.int8); top = np.zeros(width, int); y = 34; c = 0
    while c < width:
        run = int(r.integers(3, 14)); y = int(np.clip(y + int(r.choice([0, 0, 0, 1, -1, 1, -1, 2, -2, 3, -3])), 24, 46)); top[c:c + run] = y; c += run
    spawn = width // 2; top[spawn - 5:spawn + 6] = top[spawn]
    for c in range(width): k[c, top[c]:] = SOLID
    feats = []; spots = [spawn + 45 + 70 * i + int(r.integers(0, 25)) for i in range(pits + mouths + pools)]
    what = ["pit"] * pits + ["pool"] * pools + ["mouth"] * mouths                    # the mouth last: pits and pools lie on the way to it
    for name, c0 in zip(what, spots):
        if c0 > width - 90: c0 = spawn - (c0 - spawn)                              # no room east: it goes west
        if name == "pit":
            raised = r.random() < .5; y0 = int(top[c0:c0 + 3].min()) if raised else int(top[c0 - 7]); lo = c0 - (2 if raised else 6)      # half on a raised lip (a step at the pit), half with a flat way up to it
            top[lo:c0 + 5] = y0; k[lo:c0 + 5, :y0] = EMPTY; k[lo:c0 + 5, y0:] = SOLID; k[c0:c0 + 3, y0:y0 + PIT] = EMPTY; feats.append(("pit", c0, c0 + 3))
        elif name == "pool":
            y0 = int(top[c0:c0 + 7].max()); top[c0 - 1:c0 + 8] = y0; k[c0 - 1:c0 + 8, :y0] = EMPTY; k[c0 - 1:c0 + 8, y0:] = SOLID; k[c0:c0 + 7, y0:y0 + 2] = WATER; feats.append(("pool", c0, c0 + 7))
        else:
            y0 = int(top[c0]); top[c0 - 3:c0 + 6] = y0; k[c0 - 3:c0 + 6, :y0] = EMPTY; k[c0 - 3:c0 + 6, y0:] = SOLID
            for i in range(MOUTH + 6):                                             # a slope of one down per tile east, 5 tiles of headroom
                k[c0 + i:c0 + i + 2, y0 - 1 + min(i, MOUTH):y0 + 5 + min(i, MOUTH)] = EMPTY
            cx, cy = c0 + MOUTH + 26, y0 + MOUTH + 1                               # the big cave: about 52 x 14 tiles
            for a in range(cx - 26, cx + 27):
                for b in range(cy - 8, cy + 7):
                    if ((a - cx) / 26) ** 2 + ((b - cy) / 7.5) ** 2 < 1 and 0 < a < width - 1: k[a, b] = EMPTY
            feats.append(("mouth", c0, c0 + MOUTH)); feats.append(("cave", cx - 20, cx + 20, cy))
    for a, b in ((0, 30), (width - 30, width)):                                    # the sea at both ends
        k[a:b, :44] = EMPTY; k[a:b, 36:44] = WATER; k[a:b, 44:] = SOLID
    return k, top, spawn, feats


class Overworld(World):
    def __init__(self, seed=0, width=700, clock=0.0, pressure=(1.0, 1.0), weapon="wooden sword", life=100, guide=True, pits=1, mouths=1, pools=1, noise=None, night_sight=True, have=(), strangers=False):
        """clock: seconds after dawn at the start. pressure: how many times the game's own arrival rate, by day and by night
        (1.0 = the game, SPAWN; until 20 Dec this was arrivals a minute, a guess)."""
        k, self.tops, self.spawn, self.feats = land(seed, width, pits=pits, mouths=mouths, pools=pools); self.night_sight = night_sight
        world.SWORD.update(WEAPONS[weapon]); self.clock0, self.pressure, self.dark = clock, pressure, None; self.slain = []; self.last_hit = -9999; self.hits = 0
        super().__init__(k, np.zeros(k.shape, bool), (self.spawn + .5, float(self.tops[self.spawn])), seed=seed, foes=0, noise=noise, sky=k.shape[1], life=life)
        self.strangers = strangers; self.shots = []; self.unseen_hits = 0                # unseen_hits: hits by a thing my senses did not show at that moment (scoring only)
        self.slot = self.want_slot = WHIP; self.torches = 11; self.ropes = 0
        self.have = {h.lower() for h in have}; self.glow = 0.0; self.glow_on = None; self.glow_till = 0; self.flares = []      # lights besides the hand torch (means.py): what I carry, a light on me, lights far away
        if guide:
            self.foes.append(dict(kind="guide", x=(self.spawn + 4) * 16.0, y=self.tops[self.spawn + 4] * 16.0, vx=.4, vy=0.0, life=250, rest=0, stun=0, home=(self.spawn + 4) * 16.0))
        self.beasts()

    # ---- the clock and the light
    def night(self):
        return (self.clock0 + self.tick / 60) % (DAY + NIGHT) >= DAY

    def relight(self):
        self.light = self.sun * (NIGHT_SUN if self.dark else 1.0)
        for c, r in self.lamps: self.light[c, r] = 1
        for t0, c, r, b, t1 in getattr(self, "flares", []):
            if t0 <= self.tick < t1: self.light[c, r] = max(self.light[c, r], b)
        self.spread(self.light, self.k)

    def step(self):
        """Life comes back as in the game (wiki, Health regeneration), not by the cave world's steady .7 a second: a clock runs since
        the last hit; each 300 ticks of it (600 past 1800, 9 steps at most) add to the rate; standing still x 1.25, moving x .5;
        100 life earns .3625 of it; rounded; 120 of it are one life. So: nothing for 10 s, then .5, 1, 1.5, 2 life a second standing."""
        if self.flares: self.lights_far()
        pre = self.life; self.took = 0.0; super().step()
        if self.life <= 0: return
        self.life = pre - self.took                                                # the cave world's own healing, undone
        t = self.regen_t = min(3600, getattr(self, "regen_t", 3600) + 1); steps = t // 300 if t <= 1800 else 6 + (t - 1800) // 600
        self.regen_n = getattr(self, "regen_n", 0) + round((self.full * .85 / 400 + .15) * steps * (1.25 if abs(self.vx) < .01 else .5))
        if self.regen_n >= 120: self.regen_n -= 120; self.life = min(self.full, self.life + 1)

    def bite(self, n, who, quiet=False):
        self.took = getattr(self, "took", 0.0) + n; self.regen_t = 0               # any damage sets the healing clock back to nothing (wiki)
        if not quiet: self.last_hit = self.tick; self.hits += 1
        super().bite(n, who, quiet)

    # ---- lights besides the hand torch: the means of core/means.py. Light only; nothing here moves me or a creature.
    def act(self, intent):
        item = getattr(intent, "item", None)
        if item and item.lower() in self.have:
            import means
            r = means.row(item); delay = 17 if r["on"] == "drink" else 20                    # (wiki) use time 17 a potion, 20 a pet; equip (guess) the same
            if r["kind"] == means.WORN:
                self.glow_on = (self.tick + delay, r["light"], self.tick + delay + int(r["seconds"] * 60) if r["seconds"] else None)
            elif r["kind"] == means.FAR and intent.aim is not None:                           # it flies on my aim and sticks to the first block (wiki: a flare sticks)
                x0, y0 = self.x / 16, self.y / 16 - 1.5; dx, dy = intent.aim; n = math.hypot(dx, dy) or 1
                for k in range(1, 41):                                                         # 40 tiles at most (guess); straight, no drop (guess)
                    c, rr = int(x0 + dx / n * k), int(y0 + dy / n * k)
                    if not (0 <= c < self.w and 0 <= rr < self.h) or self.k[c, rr] == SOLID:
                        c, rr = int(x0 + dx / n * (k - 1)), int(y0 + dy / n * (k - 1)); break
                self.flares.append((self.tick + 30 + k, c, rr, r["light"], self.tick + 30 + k + int((r["seconds"] or 60) * 60)))      # flight .5 s (guess)
        super().act(intent)

    def body_light(self):
        """The hands-free light on me now: its brightness, 0 if none."""
        g = self.glow_on
        if g and self.tick >= g[0] and (g[2] is None or self.tick < g[2]): return g[1]
        return 0.0

    def read(self):
        """As the cave world's, with a hands-free light on me (helmet, potion, pet) spread like the hand torch's, at its brightness."""
        b = self.body_light()
        if not b or self.slot == world.TORCH: return super().read()
        c, r = int(np.clip(self.x // 16, 0, self.w - 1)), int(np.clip(self.y // 16 - 2, 0, self.h - 1)); x0, y0, x1, y1 = max(0, c - 30), max(0, r - 30), min(self.w, c + 31), min(self.h, r + 31)
        old = self.light[x0:x1, y0:y1].copy(); a = np.zeros(old.shape, np.float32); a[c - x0, r - y0] = b
        self.light[x0:x1, y0:y1] = np.maximum(old, self.spread(a, self.k[x0:x1, y0:y1]))
        try: return super().read()
        finally: self.light[x0:x1, y0:y1] = old

    def lights_far(self):
        """Far lights land and go out: the light is laid anew when one does."""
        due = [f for f in self.flares if f[0] == self.tick or f[4] == self.tick]
        if due: self.relight()

    # ---- creatures
    def ground_row(self, c):
        col = self.k[int(np.clip(c, 0, self.w - 1))]; rows = np.nonzero(col == SOLID)[0]; return int(rows[0]) if len(rows) else self.h - 1

    def arrive(self, kind):
        """(wiki) Born on the ground 62 to 84 tiles to one side of me, never nearer; up to 50 tries. A Demon Eye too: it flies from there."""
        K = KINDS[kind]
        for _ in range(50):
            c = int(self.x / 16 + self.rnd.choice((-1, 1)) * self.rnd.integers(SPAWN["near"][0], SPAWN["near"][1] + 1))
            if not 2 < c < self.w - 2: continue
            r = self.ground_row(c)
            if self.k[c, r - 1] == WATER: continue
            x = c * 16 + 8.0; y = r * 16.0 - (K["box"][1] / 2 if K["move"] == "fly" else 0)      # y: its feet; of a flyer, its middle
            self.foes.append(dict(kind=kind, x=x, y=y, vx=0.0, vy=0.0, life=K["life"], rest=0, stun=0, left=SPAWN["fresh"], dir=1 if self.x > x else -1, count=-100, hop=0, was=None)); return

    def beasts(self):
        dark = self.night()
        if dark != self.dark: self.dark = dark; self.relight()
        # ---- arrivals, by the game's own rule (wiki, NPC spawning)
        wild = sum(1 for f in self.foes if not KINDS[f["kind"]].get("friendly")); den, cap = SPAWN["night" if dark else "day"]
        if wild < cap:
            share = wild / cap; den = int(den * (.6 if share < .2 else .7 if share < .4 else .8 if share < .6 else .9 if share < .8 else 1))     # few alive: the next comes sooner
            town = sum(1 for f in self.foes if KINDS[f["kind"]].get("friendly") and abs(f["x"] - self.x) < 120 * 16 and abs(f["y"] - self.y) < 75 * 16)
            calm = (1, 1 / 3, 1 / 9, 0)[min(town, 3)]                              # a townsperson within 120 tiles: a third of the enemies; two: a ninth; three: none
            roll = self.rnd.random() < self.pressure[dark] * calm / den                # one draw, as before strangers: default worlds are the same worlds
            if roll and self.strangers:
                q = STRANGE["night" if dark else "day"]; self.arrive(str(self.rnd.choice(list(q), p=list(q.values()))))
            elif roll:
                self.arrive(("eye" if self.rnd.random() < SPAWN["eye"] else "zombie") if dark else ("green" if self.rnd.random() < SPAWN["green"] else "blue"))
        for f in self.foes[:]:
            K = KINDS[f["kind"]]; bw, bh = K["box"]; move = K["move"]; fly = move == "fly"
            dx, dy = self.x - f["x"], self.y - 21 - (f["y"] if fly else f["y"] - bh / 2); s = 1 if dx > 0 else -1          # from its middle to mine
            flee = not dark and f["kind"] in ("zombie", "eye")                       # (wiki) the creatures of the night run or fly away when day starts
            if move in ("flit", "phase"):                                         # a bat: fast and jittery, bounces off blocks; a ghost: slow, straight at me THROUGH blocks
                top, acc = (3.0, .12) if move == "flit" else (1.2, .04); d = math.hypot(dx, dy) or 1
                f["vx"] += acc * dx / d + (self.rnd.normal(0, .25) if move == "flit" else 0); f["vy"] += acc * dy / d + (self.rnd.normal(0, .25) if move == "flit" else 0)
                v = math.hypot(f["vx"], f["vy"]); k = min(1, top / max(v, .01)); f["vx"] *= k; f["vy"] *= k
                for ax, v in (("x", "vx"), ("y", "vy")):
                    new = f[ax] + f[v]
                    if move == "flit" and self.hard(int((new if ax == "x" else f["x"]) // 16), int((new if ax == "y" else f["y"]) // 16)): f[v] = -f[v] * .5
                    else: f[ax] = new
            elif fly:                                                              # a Demon Eye: heavy to turn. It flies through me, far past, and comes again
                aim = (1 if f["vx"] > 0 else -1, -1) if flee else (s, 1 if dy > 0 else -1)
                for i, v in enumerate(("vx", "vy")):
                    u = f[v] * aim[i]
                    if u < EYE["top"][i]: u = min(EYE["top"][i], u + (EYE["gain"][i] if u + EYE["gain"][i] >= 0 else EYE["turn"][i]))
                    f[v] = u * aim[i]
                for ax, v, half, least in (("x", "vx", bw / 2, 2.0), ("y", "vy", bh / 2, 1.0)):    # it bounces off the ground at half its speed, never slower than `least`
                    new = f[ax] + f[v]; edge = new + (half if f[v] > 0 else -half); cx, cy = (edge, f["y"]) if ax == "x" else (f["x"], edge)
                    if self.hard(int(cx // 16), int(cy // 16)): f[v] = -math.copysign(max(least, abs(f[v]) * .5), f[v])
                    else: f[ax] = new
            else:
                f["vy"] = min(10, f["vy"] + .3); ground = f["vy"] >= 0 and self.hard(int(f["x"] // 16), int((f["y"] + 2) // 16))       # standing: not thrown up by a blow
                if move == "spit" and abs(dx) < SHOT["far"] * 16 and not flee:     # a spitter: stops in range and shoots at me
                    f["vx"] *= .8; f["shot"] = f.get("shot", 0) + 1
                    if f["shot"] >= SHOT["every"]:
                        f["shot"] = 0; ex, ey = self.x - f["x"], self.y - 21 - (f["y"] - bh / 2); d = math.hypot(ex, ey) or 1
                        self.shots.append([f["x"], f["y"] - bh / 2, ex / d * SHOT["speed"], ey / d * SHOT["speed"], 240, id(f)])
                elif move in ("walk", "dash", "spit"):                             # a Zombie: walks at me, jumps what is in its way
                    d = -s if flee else s; u = f["vx"] * d; top = WALK["top"] * (2.4 if move == "dash" else 1)      # a runner: 2.4 times a zombie (guess)
                    if abs(f["vx"]) > top: f["vx"] *= WALK["drag"] if ground else 1
                    elif u < top: f["vx"] = min(top, u + WALK["gain"] * (3 if move == "dash" else 1)) * d
                    c = int((f["x"] + (bw / 2 + 2) * d) // 16); r = int((f["y"] - 1) // 16)
                    if ground and self.hard(c, r): f["vy"] = -float(4 + min(4, sum(1 for j in range(4) if self.hard(c, r - j))))      # -5 for one tile, -8 for four (source)
                    elif ground and dy <= 0 and u > 0 and not self.hard(c, r + 1) and not self.hard(c + d, r + 1): f["vy"] = -8.0; f["vx"] *= 1.5      # a hole ahead and I am not below it: it jumps the hole (wiki: 'jump over holes'; numbers: source)
                elif move == "hop":                                                # a slime: by day it hops on the way it was born facing and leaves me alone, until it is hurt
                    after = dark or f["life"] < K["life"]                           # (wiki) or night falls
                    if ground:
                        f["vx"] = f["vx"] * .8 if abs(f["vx"]) > .1 else 0.0; f["count"] += 2 if after else 1
                        if f["was"] is not None:                                   # a big hop that got nowhere: it turns round
                            if abs(f["was"] - f["x"]) < 1: f["dir"] = -f["dir"]
                            f["was"] = None
                        if f["count"] >= 0:
                            if after: f["dir"] = s
                            big = f["hop"] % 3 == 2; jx, jy = HOP["big" if big else "small"]; f["vx"] += jx * f["dir"]; f["vy"] = -jy
                            f["count"] = -HOP["wait"][f["hop"] % 3]; f["hop"] += 1; f["was"] = f["x"] if big else None
                    elif not ground and f["vx"] * f["dir"] < HOP["air"][1]:
                        f["vx"] = f["vx"] + HOP["air"][0] * f["dir"] if f["vx"] * f["dir"] > -.01 else f["vx"] * .93
                elif move == "stroll" and ground:                                  # the Guide: wanders near home (guess)
                    if f["rest"] < 0: f["vx"] = float(self.rnd.choice((-.4, 0, .4))) if abs(f["x"] - f["home"]) < 200 else .4 * (1 if f["home"] > f["x"] else -1); f["rest"] = int(self.rnd.integers(60, 240))
                    f["rest"] -= 1
                    if f["vx"] and self.hard(int((f["x"] + 11 * (1 if f["vx"] > 0 else -1)) // 16), int((f["y"] - 8) // 16)): f["vy"] = -4.6
                nx = f["x"] + f["vx"]                                              # sideways: a wall stops it
                if f["vx"] and self.hard(int((nx + math.copysign(bw / 2, f["vx"])) // 16), int((f["y"] - 1) // 16)): f["vx"] = 0.0
                else: f["x"] = nx
                ny = f["y"] + f["vy"]                                              # down: it lands on the tile; up: its head stops it
                if f["vy"] >= 0 and self.hard(int(f["x"] // 16), int(ny // 16)): f["y"] = float(int(ny // 16) * 16); f["vy"] = 0.0
                elif f["vy"] < 0 and self.hard(int(f["x"] // 16), int((ny - bh) // 16)): f["vy"] = 0.0
                else: f["y"] = ny
            if K.get("friendly"): continue
            fly = fly or move in ("flit", "phase")
            top = f["y"] - (bh / 2 if fly else bh)                                 # its box on mine: a hit, unless I was hit within HURT ticks
            if abs(self.x - f["x"]) < HALF + bw / 2 and top < self.y and top + bh > self.y - HIGH and self.tick > self.safe:
                self.safe = self.tick + HURT; self.unseen_hits += not self.visible(f["x"] / 16, f["y"] / 16); self.bite(float(round(K["dmg"] * self.rnd.uniform(.85, 1.15))), f["kind"])     # (wiki) damage +-15 %, less half my defense: I have none
                self.vx = FLUNG[0] * s; self.vy = -FLUNG[1]; self.feet = False; self.top = self.y                              # thrown away from it; the throw starts my fall anew (wiki)
            f["left"] = SPAWN["kept"] if abs(dx) < SPAWN["keep"][0] * 16 + bw and abs(dy) < SPAWN["keep"][1] * 16 + bh else f["left"] - 1
            if f["left"] <= 0: self.foes.remove(f)
        for q in self.shots[:]:                                                    # spitters' shots: straight, stopped by solid ground; never shown to my senses
            q[0] += q[2]; q[1] += q[3]; q[4] -= 1
            if q[4] <= 0 or self.hard(int(q[0] // 16), int(q[1] // 16)): self.shots.remove(q); continue
            if abs(self.x - q[0]) < HALF + 4 and self.y - HIGH < q[1] < self.y and self.tick > self.safe:
                src = next((f for f in self.foes if id(f) == q[5]), None); self.shots.remove(q)
                self.safe = self.tick + HURT; self.unseen_hits += not (src and self.visible(src["x"] / 16, src["y"] / 16)); self.bite(float(SHOT["dmg"]), "spitter")
                self.vx = FLUNG[0] * (1 if q[2] > 0 else -1); self.vy = -FLUNG[1]; self.feet = False; self.top = self.y

    def slash(self, face, hit):
        """A swing, each tick of it. (source) The blade's box moves: the first third of the swing it is over my head and BEHIND me, the
        second in front at head height, the last in front down to my feet and longest (1.4 blades). A creature is struck once a swing.
        (wiki) Damage +-15 %, less half its defense, at least 1; 4 % of blows count double. The push: knockback x (1 - resistance); a
        blow worth over a tenth of its full life adds that to its speed, a weaker one SETS its speed to that x (1 - resistance) again.
        Up: .75 of it, .5 for a flyer. The Guide takes nothing and shows no bar."""
        W = world.SWORD; z = W.get("size", 0); top = self.y - HIGH; ph = self.swing / W["time"]
        if not z: u0, u1, y0, y1 = -2, W["reach"] * 16, self.y - 21 - W["high"] * 16, self.y - 21 + W["high"] * 16               # a stab (guess)
        elif ph > 2 / 3: u0, u1, y0, y1 = -10 - 1.2 * z, -10 + .8 * z, top + 10 - 1.4 * z, top + 10
        elif ph > 1 / 3: u0, u1, y0, y1 = z / 2 - 10, 1.5 * z - 10, top + 10 - z, top + 10
        else: u0, u1, y0, y1 = z / 2 - 10, 1.9 * z - 10, top + 24 - z / 2, top + 24 + .6 * z
        for f in self.foes[:]:
            K = KINDS[f["kind"]]; bw, bh = K["box"]; fly = K["move"] == "fly"; u = (f["x"] - self.x) * face; ft = f["y"] - (bh / 2 if fly else bh)
            if id(f) in hit or not (u - bw / 2 < u1 and u + bw / 2 > u0 and ft < y1 and ft + bh > y0): continue
            hit.add(id(f))
            if K.get("friendly"): continue
            crit = self.rnd.random() < .04; d = max(1.0, math.floor(round(W["dmg"] * self.rnd.uniform(.85, 1.15)) - K["armour"] / 2)) * (2 if crit else 1)
            f["life"] -= d; f["bar"] = True; kb = W["knock"] * K["push"] * (1.4 if crit else 1); up = -kb * (.5 if fly else .75)
            if d * 10 > K["life"]:
                v = f["vx"] * face
                if v < kb: f["vx"] = min(kb, v + (2 * kb if v < 0 else kb)) * face
                if f["vy"] > up: f["vy"] = max(up, f["vy"] + up)
            else:
                f["vx"] = kb * K["push"] * face; f["vy"] = up * K["push"]
            if f["life"] <= 0:
                self.foes.remove(f); self.kills += 1; self.slain.append(f["kind"])

    def visible(self, x, y):
        """Would my senses show a thing at tile (x, y) now? The rule of World.sense and of sense() below (scoring only)."""
        if abs(x - self.x / 16) >= 33 or abs(y - self.y / 16) >= 24: return False
        lit = self.light[int(np.clip(x, 0, self.w - 1)), int(np.clip(y - 1, 0, self.h - 1))] > .1 or self.slot == world.TORCH and self.torches > 0 and .91 ** (abs(x - self.x / 16) + abs(y - self.y / 16)) > .1
        if not lit: return False
        if self.dark and not self.night_sight:
            m = abs(x - self.x / 16) + abs(y - self.y / 16); hand = max(1.0 if self.slot == world.TORCH and self.torches > 0 else 0.0, self.body_light())
            return m < 3.5 or hand * .91 ** m > .1 or any(t0 <= self.tick < t1 and b * .91 ** (abs(x - c) + abs(y - r)) > .1 for t0, c, r, b, t1 in self.flares) or any(.91 ** (abs(x - c) + abs(y - r)) > .1 for c, r in self.lamps)
        return True

    def sense(self):
        """As the cave world's, and for each thing seen whether it shows a health bar (it does once struck), and whether it is night."""
        s = super().sense(); s.bars = []
        if self.dark and not self.night_sight:                                   # the hard night: only what stands within 3.5 tiles, or in the light of a torch in my hand.
            lit = max(1.0 if self.slot == world.TORCH and self.torches > 0 else 0.0, self.body_light())                  # Which night is the real one is not known (the player, 20 Dec: "not sure how you see the zombie at far"):
            s.foes = [f for f in s.foes if abs(f[0] - s.x) + abs(f[1] - s.y) < 3.5 or lit * .91 ** (abs(f[0] - s.x) + abs(f[1] - s.y)) > .1
                      or any(t0 <= self.tick < t1 and b * .91 ** (abs(f[0] - c) + abs(f[1] - r)) > .1 for t0, c, r, b, t1 in self.flares)
                      or any(.91 ** (abs(f[0] - c) + abs(f[1] - r)) > .1 for c, r in self.lamps)]      # a torch placed on the ground shows them too      # a way of playing has to hold in both
        for x, y, vx, vy in s.foes:
            f = min(self.foes, key=lambda q: abs(q["x"] / 16 - x) + abs(q["y"] / 16 - y), default=None); s.bars.append(bool(f and f.get("bar")))
        s.night = bool(self.dark); return s

    # ---- the truth, for scoring only
    def where(self):
        """'cave' inside the big cave, else 'surface' / 'pit' / 'sea'."""
        c, r = self.x / 16, self.y / 16
        for f in self.feats:
            if f[0] == "cave" and f[1] <= c <= f[2] and r > f[3] - 6: return "cave"
            if f[0] == "mouth" and f[1] + 6 <= c <= f[2] + 12 and r > self.tops[f[1]] + 2: return "mouth"
            if f[0] == "pit" and f[1] - .5 <= c <= f[2] + .5 and r > self.tops[f[1] - 2] + 3: return "pit"
        return "sea" if c < 30 or c > self.w - 30 else "surface"
