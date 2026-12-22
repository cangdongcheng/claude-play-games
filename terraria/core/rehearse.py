"""core/rehearse.py   The quiz hour, played by ME step by step in a hidden simulated world (22 Dec, before the morning quiz).

Everything built on 21 Dec night (the dark lock that lets me jump out, descend with its own light, explore, the sight line, the water
reader, step.py's preflight and rules, goals.take_in) was tested piece by piece, never together and never with my own decisions in
between. This is the whole hour: the REAL loop.Loop with holds.make() against a seeded world (world.World physics, the REAL dark guard
gamepad.check with win32 calls replaced by nothing, scenario.ScenarioWorld's slimes, zombies and clock), one call = one step of mine.

    rehearse.py new SEED [--task "find a cave, find a heart"] [--minutes 60] [--start day|dusk|night]
    rehearse.py step "TASK k=v" ["TASK k=v" ...] [--first FILE] [--budget S] [--anyway] [--quiet]   (full text: runs/rehearse_log.txt)
    rehearse.py look                     the last look again (free: it is what I already read)
    rehearse.py found "why"              as `live.py found`: clears `missed before` (costs FOUND_S of clock)
    rehearse.py end                      the score and the truth: times, deaths, unlit steps, torches, refusals by lock, minutes by kind, the map
    rehearse.py selftest [N]             a scripted player (fixed policy, task lines only) plays N seeds (10) to the end; scores; the
                                         shortest path cost to the nearest heart per seed (test mode only: it reads the map)
    rehearse.py paths [N]                that cost alone (test mode)
State: runs/rehearse_state.pkl (env REHEARSE_DIR moves it). The look's picture: runs/rehearse_last.png. The end's map: runs/rehearse_map.png.

TASK lines, as step.py takes them:
  loop tasks (REAL holds): go, explore, descend, place, select, dig, tunnel, ride;  stances: "stance:guard side=east", "stance:light_pulse"
  units the world answers here (SIMULATED BY THIS FILE, not units.py's code; each says so in its result):
      use item=WORD dx=N dy=N [seconds=S]   dx east +, dy DOWN +, tiles from my middle (as units.Use). pick on a Life Crystal held
                                            CRYSTAL_S s takes it; pick on a block mines it; sword/pick on a pot breaks it;
                                            item="Life Crystal" (from the hand) = life maximum +20; item=potion heals
      throw item=torch [where=down|east|west]   the torch flies my facing way and lands; light where it lands (not in water)
      mount                                 Quick Mount: a cart when a track is within MOUNT_REACH tiles (wiki, never tried live); again = off
      name dx=N dy=N                        the game's name under the pointer (lit tiles only), as the hover text
      heal                                  a healing potion if carried (wiki 50, sickness 60 s)
      wait seconds=N                        stand; the world runs (held stances keep running)
      found why=TEXT                        as `live.py found` in the same step
      open dx dy                            not simulated (no chests here); its time is spent
  A unit the world cannot answer says "not simulated" and costs its time anyway.
--first FILE: command lines applied when the loop starts, as live (`{"cmd": "tell", "name": "names"|"blind", "value": ...}`,
  `{"cmd": "set_orders", "orders": {...}}`); my card's runs/q2.jsonl works as it is. Without it: no names told, no orders (a hit freezes).
The clock: game seconds + THINK_S for every step (my measured thinking and call time live); the run ends when the minutes are up.
The game is parked between steps (a look is free in game time), so day and night move only with game seconds.

THE WORLD (gen): a surface of 680 columns (-340..339) with hills of +-8, trees, small pits; 2-4 openings 60-250 tiles from spawn (a walk-in
mouth sloping 1 in 2, a chasm 30+ deep whose bottom no light reaches, a pit 6-9 deep whose floor the sky lights, the third kind
always); cave corridors in up to 3 layers (40-150 tiles, 5-8 high, floors wandering by 1), links between layers (slopes, or drops of
18-28), dead ends that are real, pools, one lake, shallow pits, a minecart track in one long corridor, pots, 1-3 Life Crystals (2 x 2,
one near water), slimes underground; day slimes and night zombies near the surface (scenario.py's swarm model; a night start is a
graveyard: rate x2, cap x1.5). Every number: NUMBERS below with its status. World physics, light, water: world.py (its guesses marked there).

What I read after each step is step.py's print (preflight and rules per task, NOT SENT when preflight predicts a refusal unless --anyway,
each task's result, the events that matter with their lock, the dark guard's refusals by key) and ONE look: clock, life, day or night
and minutes to the change, the light on me as the guard reads it, water and bubbles, sight.line() made from the world's TRUTH limited to
LIT tiles (no picture is read: sight.py's own misreadings are NOT rehearsed), things lit and on screen (a plain name within CLOSE tiles,
else "something"), my place, what I carry, and runs/rehearse_last.png (16 px tiles, unlit black). Lines marked "(truth, not shown live)"
are for the score only. Not modelled: chests, rope climbing, background walls (a torch "beside" uses world.py's floor rule), Demon Eyes,
other creatures, life regeneration, ore, the map and minimap, sound, the game's names other than the few here, my own pointer."""
import time
import heapq, io, json, math, os, pickle, random, shlex, sys, time, contextlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), "limbs")]; sys.path.insert(0, HERE)
import numpy as np
import world
world.X0, world.X1, world.Y0, world.Y1 = -340, 340, -150, 50          # a wider, deeper grid than world.py's default (set before any World)
# ---- OFFLINE: nothing reaches Windows. The guard's two senders are replaced at import (World._real_guard does it again per world);
# the raw win32 senders raise, so a path I did not foresee fails loudly instead of pressing a key.
import gamepad, win32api
gamepad._orig["kb"] = lambda *a: None; gamepad._orig["me"] = lambda *a: None


def _offline(*a, **k): raise RuntimeError("rehearse.py is offline: no key, click or pointer move reaches Windows")


for _n in ("keybd_event", "mouse_event", "SetCursorPos"): setattr(win32api, _n, _offline)
import scenario, foes, holds
from loop import Loop
from spine import Board

NUMBERS = {   # value, status (measured | wiki | documented | GUESS), why
    "think_s":      (35.0, "measured", "my thinking and call time per step live (the brief; step.py cost: 30-45 s)"),
    "found_s":      (10.0, "GUESS", "a `live.py found` call between steps"),
    "respawn_s":    (10.0, "GUESS", "the game's respawn wait (my card: `wait 12 --until alive`)"),
    "crystal_s":    (2.0, "GUESS", "the pick held on a Life Crystal until it breaks (the brief)"),
    "crystal_life": (20.0, "wiki", "a Life Crystal used: life maximum +20"),
    "potion_heal":  (50.0, "wiki", "Lesser Healing Potion; 60 s potion sickness"),
    "cart_speed":   (37.0, "wiki", "minecart top speed, tiles/s (my card; never tried live)"),
    "cart_acc":     (30.0, "GUESS", "tiles/s per s a cart gains"),
    "cart_coast":   (6.0, "GUESS", "tiles/s per s a cart loses with no key"),
    "mount_reach":  (2.0, "GUESS", "tiles from my middle to a track for Quick Mount to take"),
    "pick_side":    (5.0, "documented", "pick reach sideways (CLAUDE.md '4 down, 5 sideways')"),
    "pick_down":    (4.0, "documented", "pick reach up/down (CLAUDE.md)"),
    "close":        (8.0, "GUESS", "tiles within which I can tell a lit thing's kind by eye in a 16 px picture; beyond: 'something'"),
    "shaft_fall":   (12.0, "GUESS", "tiles down an OPEN shaft (sky over it) the sky's light reaches; world.SKY_FALL (4) under rock"),
    "throw_v":      (8.0, "GUESS", "tiles/s a thrown torch leaves my hand sideways"),
    "torches":      ((15, 40), "GUESS", "torches carried at the start (seeded)"),
    "graveyard":    (2.0, "GUESS", "night start: zombie rate times this, cap times 1.5 (scenario.py's placeholders 1/8 s, 6)"),
    "day_slime_cap": (2, "GUESS", "surface slimes near me by day (scenario.py has 3, a placeholder)"),
    "pot_loot":     ("torches 3-8 40%, rope 10-20 20%, potion 20%, nothing 20%", "GUESS", "what a pot gives"),
}
N = {k: v[0] for k, v in NUMBERS.items()}
THINK_S, FOUND_S, RESPAWN_S = N["think_s"], N["found_s"], N["respawn_s"]
TO_TASK = 2.4        # step.py (measured 21 Dec): loop started -> first task; the game runs meanwhile
SKY = world.SKY_LIT
VIEW_C, VIEW_R = 60, 34          # a 1920 x 1080 screen at 16 px: 120 x 67.5 tiles, me in the middle
KIND = dict(go="travel", explore="travel", ride="travel", mount="travel", descend="digging", dig="digging", tunnel="digging",
            place="light", throw="light", light_pulse="light", select="other", wait="waiting", use="other", heal="other",
            name="other", open="other", found="other", guard="other")


def _dir(): d = os.environ.get("REHEARSE_DIR") or os.path.join(HERE, "runs"); os.makedirs(d, exist_ok=True); return d
def _p(name): return os.path.join(_dir(), name)


# ======================================================================== the world
class RehearseWorld(scenario.ScenarioWorld):
    """ScenarioWorld (slimes, zombies, clock, placing) with world.World's light (lamps, the torch in hand, the sky), its water and the
    REAL dark guard; plus a cart on a track, Life Crystals, pots, and the open-shaft sky light."""

    def __init__(self, seed, torches):
        super().__init__(seed, torches=torches, blocks=0, dirt_to_bag=True)
        self.lighting, self.underground, self.night = True, False, False
        self.guard = "new"; self._real_guard()
        self.life_max = 100.0; self.mounted = False; self.facing = 1; self.path = []; self.cause = None
        self.told = {}; self.prof = {}; self.track = {}; self.crystals = []; self.pots = []; self.grave = False
        self.items = dict(rope=0, potion=0, crystal=0); self.sick_until = -1e9; self.over = 0.0
        self.first_cave = None; self.cavem = np.zeros_like(self.solid); self.spawn_x = 0.0; self._ptr_at = False
        self._nbroken = 0; self._nplace = 0; self.dmg = []

    # ---- the bar: what I carry (the game's names are not modelled: a word per slot)
    def bar(self):
        c = getattr(self, "carry", {}); b = {"1": "sword", "2": "pick", "3": "axe"}
        if c.get("torch", 0) > 0: b["4"] = "torch"
        if c.get("dirt", 0) > 0: b["5"] = "dirt"
        it = getattr(self, "items", {})
        if it.get("rope"): b["6"] = "rope"
        if it.get("potion"): b["7"] = "Lesser Healing Potion"
        if it.get("crystal"): b["8"] = "Life Crystal"
        return b

    # ---- the told readings (readers.FRESH), the loop's needs
    def need(self, names):
        out = []
        for n in names:
            if n == "names": ok = self._fresh("names", 120.0) is not None
            elif n == "sight": ok = (not self.is_night()) or self._fresh("blind", 5.0) is False
            elif n == "enemy": ok = self._fresh("enemy", 2.0) is not None
            else: ok = True
            if not ok: out.append(n)
        return out
    def _fresh(self, name, s):
        v = self.told.get(name)
        return None if v is None or self.t - v[1] > s else v[0]

    # ---- light: world.World's model, the sky also down an open shaft
    def top_of(self, c):
        if getattr(self, "_top", None) is None:
            S = self.solid; idx = S.shape[1] - np.argmax(S[:, ::-1], axis=1); idx[~S.any(axis=1)] = 0; self._top = world.Y0 + idx
        i = c - world.X0
        return int(self._top[i]) if 0 <= i < len(self._top) else 0
    def sky_at(self, c, y):
        p = self.prof.get(c, 0); s = SKY["night" if self.is_night() else "day"]
        if y >= p: return s
        if y >= self.top_of(c): return s * max(0.0, 1.0 - (p - y) / N["shaft_fall"])
        return s * max(0.0, 1.0 - (p - y) / world.SKY_FALL)
    def light_at(self, x, y, sky_y=None):
        lit = 0.0; R = self.torch_r
        for lx, ly in self.lamps:
            if abs(lx - x) < R and abs(ly - y) < R: lit = max(lit, world.TORCH_LIT * max(0.0, 1.0 - math.hypot(lx - x, ly - y) / R))
        if self.holding_torch():
            lit = max(lit, world.TORCH_LIT * max(0.0, 1.0 - math.hypot(self.mx - x, self.my + 1.5 - y) / (R * world.HELD_SHARE)))
        return max(lit, self.sky_at(int(math.floor(x)), y if sky_y is None else sky_y))
    def light(self): return world.World.light(self)
    def seen_cell(self, c, r): return self.seen_tile(c, r)
    def seen_box(self, b):
        x0, x1, y0, y1 = b
        return any(self.light_at(x, y) >= world.SEEN_L for x in (x0 + .1, (x0 + x1) / 2, x1 - .1) for y in (y0 + .1, (y0 + y1) / 2, y1 - .1))
    def all_seen(self): return False
    def torch_in_hand(self): return self.holding_torch()
    def lit_round_me(self): return self.light()[1] >= holds.LIT
    def blind(self):
        d, l = self.light(); return bool(gamepad.blind(d, l))

    # ---- placing: the place task's tap is ScenarioWorld._place (a cell); the held torch's tap is World._place_torch; both light lamps
    def _place(self, item, at):
        n = len(self.place_log); kind = "torch" if item == "torch" else "dirt"
        if kind == "torch" and at != "beside":
            try:
                c = int(math.floor(self.mx + float(at[0]) + 1e-9)); r = int(math.floor(self.my + float(at[1]) + 1e-6))
                if self.wet[c - world.X0, r - world.Y0]: self.place_log.append(dict(t=round(self.t, 2), item=item, at=at, cell=(c, r), ok=False, why="water")); return
            except Exception: pass
        if kind == "torch" and (self.in_water() or self.head_under()):
            self.place_log.append(dict(t=round(self.t, 2), item=item, at=at, cell=None, ok=False, why="in water")); return
        super()._place(item, at)
        e = self.place_log[-1] if len(self.place_log) > n else None
        if e and not e["ok"] and kind == "torch" and at == "beside" and self.carry.get("torch", 0) > 0 and not self.air:
            # no wall at head height in reach: the rule of the torch in hand (world.World._place_torch: the floor under my feet will do).
            # GUESS: the two rules of world.py and scenario.py disagree; the game's (background walls) is not modelled.
            a, b = self.feet(self.mx); hr = int(math.floor(self.my + 1.5))
            if self.s(a, hr - 2) or self.s(b, hr - 2):
                cell = (b, hr); self.torches.append(cell); self.carry["torch"] -= 1; self.place_ready = self.t + scenario.V["place_s"]
                e.update(ok=True, cell=cell, why=None)
        if e and e["ok"]:
            if kind == "torch": self.lamps.append((e["cell"][0] + .5, e["cell"][1] + .5)); self.torches_used += 1
            else: self._top = None
    def _place_torch(self):
        if self._ptr_at: return
        if self.carry.get("torch", 0) <= 0: self.torch_fails += 1; return
        n = len(self.lamps); world.World._place_torch(self)
        if len(self.lamps) > n:
            self.carry["torch"] -= 1; lx, ly = self.lamps[-1]; self.torches.append((int(math.floor(lx)), int(math.floor(ly))))

    # ---- one tick
    def apply(self, c):
        self.night = self.is_night()
        self._ptr_at = (c.get("pointer") or {}).get("at") is not None
        life0, nf, nh = self.life, len(self.falls), len(self.hit_log)
        super().apply(c)
        if len(self.broken) != self._nbroken: self._nbroken = len(self.broken); self._top = None
        if self.life < life0 - 1e-9:
            if len(self.falls) > nf: why = f"fall of {self.falls[-1][1]:.0f} tiles"
            elif len(self.hit_log) > nh: h = self.hit_log[-1]; why = self._ename(h.get("uid"), h.get("kind"))
            elif self.head_under() and self.breath <= 0: why = "drowning"
            else: why = "unknown"
            self.cause = why; self.dmg.append((round(self.t, 2), round(life0 - self.life), why))
        if not self.path or self.t - self.path[-1][0] >= .5: self.path.append((round(self.t, 1), round(self.mx, 1), round(self.my, 1)))
        if self.first_cave is None and self.life > 0:
            cc, rr = int(math.floor(self.mx)), int(math.floor(self.my + 1))
            if 0 <= cc - world.X0 < self.cavem.shape[0] and 0 <= rr - world.Y0 < self.cavem.shape[1] and self.cavem[cc - world.X0, rr - world.Y0]:
                self.first_cave = round(self.t + self.over, 1)

    def _ename(self, uid, kind):
        for s in self.slimes:
            if s.uid == uid: return getattr(s, "plain", "Green Slime")
        return "Zombie" if kind == "zombie" else (kind or "?").title()

    def _step(self, dt, way, jump, dig):
        if way: self.facing = way
        if self.mounted and jump: self.mounted = False
        if self.mounted: return self._cart(dt, way)
        super()._step(dt, way, jump, dig)

    def _cart(self, dt, way):
        v = N["cart_speed"]
        if way: self.vx = max(-v, min(v, self.vx + way * N["cart_acc"] * dt))
        else: self.vx -= math.copysign(min(abs(self.vx), N["cart_coast"] * dt), self.vx)
        nx = self.mx + self.vx * dt
        if int(math.floor(nx)) not in self.track: nx = self.mx; self.vx = 0.0              # the track's end: the cart stops (guess)
        self.mx = nx; self.my = float(self.track.get(int(math.floor(self.mx)), self.my)); self.air = False; self.vy = 0.0; self.top_y = self.my
        self._water(dt)
        if self.head_under(): self.mounted = False                                         # the wiki: water throws me off a mount
        self._foes(dt); self._truth_step(); self.t = round(self.t + dt, 6)

    def _foes(self, dt):
        for s in self.slimes:                                                              # far slimes sleep (the game despawns or idles them)
            if s.alive and not s.air and abs(s.x - self.mx) > 45: s.wait = max(s.wait, .5)
        super()._foes(dt)

    def near_surface(self): return self.my >= self.prof.get(int(math.floor(self.mx)), 0) - 12

    def _spawn(self):
        r = self.srng
        for z in self.zombies:
            if z.alive and abs(z.x - self.mx) > 110: z.alive = False                          # far enemies go (the game despawns them)
        if not self.near_surface() or self.life <= 0: return
        def where():
            x = self.mx + r.choice((-1, 1)) * r.uniform(32.0, 40.0); c = int(math.floor(x))
            return (x, self.surface_y(c)) if world.X0 + 6 <= c < world.X1 - 6 else None
        k = N["graveyard"] if self.grave else 1.0
        if not self.is_night():
            if sum(s.alive and getattr(s, "plain", "") == "Green Slime" for s in self.slimes) < N["day_slime_cap"] and r.random() < scenario.V["day_slime_per_s"] * world.DT:
                p = where()
                if p: s = self.add_slime(p[0]); s.plain = "Green Slime"
        elif sum(z.alive for z in self.zombies) < scenario.V["night_zombie_cap"] * (1 + (k - 1) / 2) and r.random() < scenario.V["night_zombie_per_s"] * k * world.DT:
            p = where()
            if p: self.add_zombie(p[0], p[1] + 1)

    def add_slime_at(self, x, y, plain):
        s = self.add_slime(x); s.y = self.sfloor(x, y + .5, s.w); s.plain = plain; return s

    # ---- things (Life Crystals, pots): the view's "stands out" list (never their names: live it is scene.py's box)
    def sync_things(self):
        self.things = [(d["c"], d["r"], "stands out 2x2 tiles") for d in self.crystals if not d["taken"]] + \
                      [(d["c"], d["r"], "stands out 2x2 tiles") for d in self.pots if not d["broken"]]
    def thing_at(self, c, r):
        for d in self.crystals:
            if not d["taken"] and d["c"] <= c <= d["c"] + 1 and d["r"] <= r <= d["r"] + 1: return "Life Crystal", d
        for d in self.pots:
            if not d["broken"] and d["c"] <= c <= d["c"] + 1 and d["r"] <= r <= d["r"] + 1: return "Pot", d
        return None, None


# ======================================================================== building a world from a seed
def _air(W, c, r0, r1, cave=True):
    if not (world.X0 <= c < world.X1): return
    a, b = max(r0, world.Y0) - world.Y0, min(r1, world.Y1) - world.Y0
    if b <= a: return
    W.solid[c - world.X0, a:b] = False
    if cave: W.cavem[c - world.X0, a:b] = True


def _corridor(W, rng, xa, xb, f0, layer, out):
    xa, xb = max(world.X0 + 6, min(xa, xb)), min(world.X1 - 7, max(xa, xb))
    f, h = f0, rng.randint(5, 7); fl, hh = {}, {}
    for c in range(xa, xb + 1):
        if c != xa and rng.random() < .15: f = max(f0 - 4, min(f0 + 4, f + rng.choice((-1, 1))))
        if rng.random() < .1: h = max(5, min(8, h + rng.choice((-1, 1))))
        fl[c], hh[c] = f, h; _air(W, c, f, f + h)
    C = dict(layer=layer, xa=xa, xb=xb, fl=fl, hh=hh, pool=False, lake=False, track=False); out.append(C); return C


def _slope(W, x, f, d, f_to, h=6):
    """A passage from floor f at column x, one way d, down 1 tile in 2 columns until floor f_to. -> (last column, floor)."""
    k = 0; c = x
    while True:
        c = x + d * k; ff = f - k // 2
        _air(W, c, ff, ff + h, cave=ff + h < W.prof.get(c, 0) - 2)
        if ff <= f_to or not (world.X0 + 8 <= c < world.X1 - 8): return c, ff
        k += 1


def gen(seed, start=None):
    rng = random.Random(seed * 1009 + 7)
    lo, hi = N["torches"]; W = RehearseWorld(seed, rng.randint(lo, hi))
    X0, X1, Y0 = world.X0, world.X1, world.Y0
    prof = {}
    for side in (1, -1):
        cur, nxt = 0, 6
        for k in range(X1 - X0):
            c = k if side > 0 else -1 - k
            if not (X0 <= c < X1): break
            if k >= nxt: cur = max(-8, min(8, cur + rng.choice((-1, 1)))); nxt = k + rng.randint(3, 9)
            prof[c] = cur
    for c in list(range(X0, X0 + 4)) + list(range(X1 - 4, X1)): prof[c] = 45          # the world's ends: walls
    W.prof = prof
    W.solid[:] = False
    for c in range(X0, X1): W.solid[c - X0, : prof[c] - Y0] = True
    W.surface = dict(prof)
    corrs, links, openings = [], [], []
    L1 = lambda: -rng.randint(28, 38)
    # ---- openings 60-250 tiles from spawn, 50 apart: the three kinds always, sometimes a fourth
    kinds = ["mouth", "chasm", "pit"] + ([rng.choice(["mouth", "chasm", "pit"])] if rng.random() < .5 else []); rng.shuffle(kinds)
    spots = []
    for k in kinds:
        for _ in range(500):
            x = rng.choice((1, -1)) * rng.randint(60, 250)
            if all(abs(x - s) >= 50 for s in spots): break
        spots.append(x); d = 1 if x > 0 else -1
        if k == "mouth":
            f1 = L1(); c, f = _slope(W, x, prof[x], d, f1, h=7)
            C = _corridor(W, rng, c - d * rng.randint(3, 20), c + d * rng.randint(60, 150), f, 1, corrs)
            openings.append(dict(kind="walk-in mouth", x=x))
        elif k == "chasm":
            layer = rng.choice((1, 1, 2)); fl = L1() - (rng.randint(18, 26) if layer == 2 else 0)
            C = _corridor(W, rng, x - rng.randint(30, 75), x + rng.randint(30, 75), fl, layer, corrs)
            w = rng.randint(3, 5)
            for c in range(x, x + w): _air(W, c, C["fl"].get(c, fl), prof[c] + 1, cave=True)
            for c in range(x, x + w):
                W.cavem[c - X0, max(0, prof[c] - 8 - Y0):] = False          # its top 8 tiles are not "a cave reached"
            openings.append(dict(kind="chasm", x=x, depth=prof[x] - C["fl"].get(x, fl)))
        else:
            dp = rng.randint(6, 9); base = min(prof[c] for c in range(x, x + 3)) - dp
            for c in range(x, x + 3): _air(W, c, base, prof[c] + 1, cave=False)
            c, f = _slope(W, x + (3 if d > 0 else -1), base, d, L1())
            _corridor(W, rng, c - d * rng.randint(3, 15), c + d * rng.randint(50, 130), f, 1, corrs)
            openings.append(dict(kind="pit with a floor", x=x, depth=dp))
    # ---- small surface pits (2 wide, 3-4 deep: a jump out)
    for _ in range(rng.randint(2, 4)):
        for _ in range(100):
            x = rng.choice((1, -1)) * rng.randint(12, 320)
            if all(abs(x - s) >= 12 for s in spots) and X0 + 10 < x < X1 - 10: break
        dp = rng.randint(3, 4)
        for c in (x, x + 1): _air(W, c, prof[c] - dp, prof[c] + 1, cave=False)
        spots.append(x)
    # ---- links down a layer from corridors of layers 1 and 2 (a slope, or a drop of 18-28)
    i = 0
    while i < len(corrs):
        C = corrs[i]; i += 1
        if C["layer"] >= 3 or C["xb"] - C["xa"] < 24 or rng.random() > .75: continue
        xs = rng.randint(C["xa"] + 8, C["xb"] - 8); f = C["fl"][xs]; fn = f - rng.randint(18, 28)
        if fn < world.Y0 + 15: continue
        if rng.random() < .55:
            d = rng.choice((1, -1)); c, ff = _slope(W, xs, f, d, fn)
            _corridor(W, rng, c - d * rng.randint(3, 20), c + d * rng.randint(40, 140), ff, C["layer"] + 1, corrs); links.append(("slope", xs, f, ff))
        else:
            w = rng.randint(2, 3); C2 = _corridor(W, rng, xs - rng.randint(20, 70), xs + rng.randint(20, 70), fn, C["layer"] + 1, corrs)
            for c in range(xs, xs + w): _air(W, c, C2["fl"].get(c, fn), f + 1)
            links.append(("drop", xs, f, fn))
    # ---- a few corridors with no natural way in (reached only by digging)
    for _ in range(rng.randint(1, 3)):
        x = rng.randint(-300, 300); layer = rng.randint(1, 3)
        _corridor(W, rng, x - rng.randint(20, 60), x + rng.randint(20, 60), L1() - 24 * (layer - 1), layer, corrs)
    # ---- water: pools in some corridors, one lake
    def basin(C, w, dep, lake=False):
        if C["xb"] - C["xa"] < w + 12: return None
        a = rng.randint(C["xa"] + 5, C["xb"] - w - 5); f = C["fl"][a]
        for c in range(a - 1, a + w + 1):
            if c in C["fl"]:
                C["fl"][c] = f; h = max(C["hh"][c], 5 if lake else 4); C["hh"][c] = h
                W.solid[c - X0, f - Y0:f + h - Y0] = False; W.cavem[c - X0, f - Y0:f + h - Y0] = True
        for c in range(a, a + w):
            _air(W, c, f - dep, f); W.wet[c - X0, f - dep - Y0:f - Y0] = True
        return (a, a + w - 1, f)
    waters = []
    cand = [C for C in corrs if C["layer"] >= 2] or corrs
    lakeC = max(cand, key=lambda C: (C["xb"] - C["xa"]) * rng.random())
    b = basin(lakeC, rng.randint(20, 30), rng.randint(6, 9), lake=True)
    if b: lakeC["lake"] = True; waters.append((lakeC,) + b + ("lake",))
    for C in corrs:
        if not C["lake"] and rng.random() < .4:
            b = basin(C, rng.randint(6, 12), rng.randint(2, 4))
            if b: C["pool"] = True; waters.append((C,) + b + ("pool",))
    # shallow dips (3-5 deep, jumpable)
    for C in corrs:
        if rng.random() < .3 and C["xb"] - C["xa"] > 30:
            a = rng.randint(C["xa"] + 5, C["xb"] - 10)
            if any(W.wet[c - X0].any() for c in range(a - 2, a + 6)): continue
            f = C["fl"][a]; dep = rng.randint(3, 5)
            for c in range(a, a + rng.randint(3, 4)): _air(W, c, f - dep, f)
    # ---- the track: the longest corridor without water, a flat run of 60-120 tiles
    dry = sorted([C for C in corrs if not C["pool"] and not C["lake"] and C["xb"] - C["xa"] >= 80], key=lambda C: C["xb"] - C["xa"], reverse=True)
    if dry:
        C = dry[0]; n = min(C["xb"] - C["xa"] - 10, rng.randint(60, 120)); a = rng.randint(C["xa"] + 3, C["xb"] - n - 3); f = C["fl"][a]
        for c in range(a, a + n):
            W.solid[c - X0, f - 8 - Y0:f - Y0] = True; _air(W, c, f, f + max(C["hh"][c], 4)); C["fl"][c] = f; W.track[c] = f
        C["track"] = True
    W._top = None
    # ---- standing spots for things: a corridor column pair with the same floor, dry, air over it
    def spot(C, avoid=()):
        for _ in range(60):
            c = rng.randint(C["xa"] + 2, C["xb"] - 3); f = C["fl"][c]
            if C["fl"].get(c + 1) != f or c in W.track or c + 1 in W.track: continue
            if not (W.s(c, f - 1) and W.s(c + 1, f - 1)) or any(W.s(cc, rr) for cc in (c, c + 1) for rr in (f, f + 1, f + 2)): continue
            if W.wet[c - X0, f - 1 - Y0] or W.wet[c - X0, f - Y0] or any(abs(c - a) < 4 for a in avoid): continue
            return c, f
        return None
    used = []
    for _ in range(rng.randint(8, 16)):
        C = rng.choice(corrs); p = spot(C, used)
        if not p: continue
        u = rng.random(); loot = ("torch", rng.randint(3, 8)) if u < .4 else ("rope", rng.randint(10, 20)) if u < .6 else ("potion", 1) if u < .8 else (None, 0)
        W.pots.append(dict(c=p[0], r=p[1], loot=loot, broken=False)); used.append(p[0])
    nh = rng.randint(1, 3)
    if waters:                                                                 # one near water: 3-8 tiles off a pool's or the lake's bank
        C, a, b2, f, kind = rng.choice(waters)
        for _ in range(40):
            c = rng.choice((a - rng.randint(3, 8), b2 + rng.randint(2, 7)))
            if c in C["fl"] and C["fl"].get(c + 1) == C["fl"][c] and W.s(c, C["fl"][c] - 1) and W.s(c + 1, C["fl"][c] - 1) and \
               not any(W.s(cc, rr) for cc in (c, c + 1) for rr in range(C["fl"][c], C["fl"][c] + 3)) and not W.wet[c - X0, C["fl"][c] - Y0]:
                W.crystals.append(dict(c=c, r=C["fl"][c], taken=False, near_water=kind, seen=None, named=None)); used.append(c); break
    deep = [C for C in corrs if C["layer"] >= 2] or corrs
    while len(W.crystals) < nh:
        p = None
        for _ in range(20):
            C = rng.choice(deep if rng.random() < .7 else corrs); p = spot(C, used)
            if p: break
        if not p: break
        W.crystals.append(dict(c=p[0], r=p[1], taken=False, near_water=None, seen=None, named=None)); used.append(p[0])
    # ---- slimes underground
    for C in corrs:
        for _ in range(rng.randint(0, 2)):
            c = rng.randint(C["xa"] + 2, C["xb"] - 2); f = C["fl"][c]
            if not W.wet[c - X0, f - Y0]: W.add_slime_at(c + .5, f, "Blue Slime" if C["layer"] == 1 else "Red Slime")
    # ---- trees, not over openings or pits
    c = -330
    while c < 330:
        c += rng.randint(4, 14)
        if abs(c) > 3 and all(abs(c - s) > 7 for s in spots) and W.s(c, prof[c] - 1) and not W.s(c, prof[c]): W.tree.add(c)
    W.sync_things(); W.corrs = [{k: v for k, v in C.items() if k in ("layer", "xa", "xb", "pool", "lake", "track")} for C in corrs]
    W.openings, W.links, W.waters = openings, links, [(w[1], w[2], w[3], w[4]) for w in waters]
    # ---- where I stand and when
    W.mx = W.spawn_x = 0.0; W.my = W.floor(0.0, 30.0); W.y0 = W.top_y = W.my; W.x0 = 0.0; W.vx = W.vy = 0.0; W.air = False
    W.last_change = (0.0, W.mx, W.my, 0)
    kind = start or ("day", "dusk", "night")[seed % 3]
    W.start = kind
    if kind == "day":
        W.t_off = rng.uniform(60.0, 300.0)
        for _ in range(rng.randint(0, 2)): s = W.add_slime(rng.choice((1, -1)) * rng.uniform(20, 50)); s.plain = "Green Slime"
    elif kind == "dusk": W.t_off = scenario.DAY_S - 240.0
    else:
        W.t_off = scenario.DAY_S + rng.uniform(20.0, 120.0); W.grave = True
        for _ in range(2): W.add_zombie(rng.choice((1, -1)) * rng.uniform(12.0, 20.0))
    W.spawn = dict(day_slimes=True, night_zombies=True)
    return W


# ======================================================================== what a look shows (truth limited to what is LIT)
def _onscreen(W, x, y): return abs(x - W.mx) <= VIEW_C and abs(y - (W.my + 1.5)) <= VIEW_R


def sight_truth(W):
    """sight.py's dict from the world's truth, limited to lit tiles: rays W/E along my body's 3 rows, U/D from my 2 columns; 'wall' only
    where a LIT solid tile ends the ray; 'dark' where the light ends; 'edge' at the screen's edge. Floor: walkable lit columns."""
    import sight
    a, b = W.feet(W.mx); ft = int(round(W.my)); sn = W.seen_tile
    def ray(cells, lim):
        n = 0
        for c, r in cells[:lim]:
            if not sn(c, r): return dict(n=n, end="dark")
            if W.s(c, r): return dict(n=n, end="wall")
            n += 1
        return dict(n=n, end="edge")
    s = {}
    for way, sg, c0 in (("W", -1, a - 1), ("E", 1, b + 1)):
        s[way] = sight._join([dict(ray([(c0 + sg * d, ft + k) for d in range(VIEW_C)], VIEW_C - 1), row=k + 1, prof=[]) for k in range(3)])
    s["U"] = sight._join([dict(ray([(c, ft + 3 + d) for d in range(VIEW_R)], VIEW_R - 2), col=c, prof=[]) for c in (a, b)])
    s["D"] = sight._join([dict(ray([(c, ft - 1 - d) for d in range(VIEW_R)], VIEW_R - 2), col=c, prof=[]) for c in (a, b)])
    fl = {}
    for way, sg, c0 in (("W", -1, a - 1), ("E", 1, b + 1)):
        n, prev = 0, 0
        for d in range(VIEW_C - 1):
            k = W._column(c0 + sg * d, ft)
            if not isinstance(k, int) or k - prev > 5 or k - prev < -6: break
            prev = k; n += 1
        fl[way] = n
    s["floor"] = fl
    wat = []
    for c in range(int(W.mx) - VIEW_C, int(W.mx) + VIEW_C):
        if not (world.X0 <= c < world.X1): continue
        col = W.wet[c - world.X0]
        if not col.any(): continue
        rows = np.nonzero(col)[0]; top = int(rows.max()) + world.Y0
        if abs(top - ft) <= VIEW_R and sn(c, top):
            wat.append((abs(c + .5 - W.mx), c, top))
    s["water"] = []
    if wat:
        _, c, top = min(wat); dx = int(round(c + .5 - W.mx))
        s["water"] = [dict(way="E" if dx > 0 else "W" if dx < 0 else "here", dx=dx, dy=int(ft - top - 1), w=1)]
    return s


def things_seen(W):
    """[(text, dx, dy_down, truth)] for what is lit and on screen: a plain name within CLOSE tiles, else 'something'."""
    out = []; mid = W.my + 1.5
    def add(name, x, y, truth):
        dx, dy = x - W.mx, mid - y; d = math.hypot(dx, dy)
        out.append((name if d <= N["close"] else "something", round(dx, 1), round(dy, 1), truth, d))
    for d in W.crystals:
        if not d["taken"] and _onscreen(W, d["c"] + 1, d["r"] + 1) and any(W.seen_tile(c, r) for c in (d["c"], d["c"] + 1) for r in (d["r"], d["r"] + 1)):
            add("Life Crystal", d["c"] + 1, d["r"] + 1, ("crystal", d))
    for d in W.pots:
        if not d["broken"] and _onscreen(W, d["c"] + 1, d["r"] + 1) and any(W.seen_tile(c, r) for c in (d["c"], d["c"] + 1) for r in (d["r"], d["r"] + 1)):
            add("Pot", d["c"] + 1, d["r"] + 1, ("pot", d))
    for e in W.enemies():
        b = e.box(W.N)
        if _onscreen(W, e.x, e.y) and W.seen_box(b):
            add("Zombie" if isinstance(e, scenario.Zombie) else getattr(e, "plain", "Green Slime"), e.x, (b[2] + b[3]) / 2, ("enemy", e))
    tr = [(abs(c + .5 - W.mx) + abs(r - W.my), c, r) for c, r in W.track.items() if _onscreen(W, c, r) and W.seen_tile(c, r)]
    if tr: _, c, r = min(tr); add("Minecart Track", c + .5, r + .2, ("track", None))
    return sorted(out, key=lambda t: t[4])


def look(S, mark=True):
    """The look line(s), and marks a heart as seen. -> dict(text, s, things, ...) for the scripted player."""
    import sight
    W = S["W"]; s = sight_truth(W); th = things_seen(W); d, l = W.light(); clock = W.t + S["over"]
    left, why = W.until_change(); night = W.is_night()
    under = bool(W.head_under()); bub = int(math.ceil(10 * max(0.0, W.breath) / world.BREATH_S))
    if mark:
        for t in th:
            if t[3][0] == "crystal":
                c = t[3][1]
                if c["seen"] is None: c["seen"] = round(clock, 1)
                if t[0] == "Life Crystal" and c["named"] is None: c["named"] = round(clock, 1)
    depth = W.prof.get(0, 0) - W.my
    lines = [f"LOOK clock {_mmss(clock)} of {_mmss(S['minutes'] * 60)} (step {S['steps']}) | game {_mmss(W.t)} | life {max(0, W.life):.0f}/{W.life_max:.0f} | "
             f"{'NIGHT' if night else 'day'}, {left / 60:.1f} min to {why} | lit round me: {'yes' if l >= holds.LIT else 'NO'} (light {l:.2f}, dark {d:.2f}"
             f"{', BLIND for the guard' if gamepad.blind(d, l) else ''}) | water: {('HEAD UNDER, ' + str(bub) + '/10 bubbles') if under else 'in it (head out)' if W.in_water() else 'no'}"
             + (" | IN A CART" if W.mounted else ""),
             "  " + sight.line(s),
             "  things (dx east, dy DOWN, tiles from my middle, as `use` takes them): " + ("; ".join(f"{n} at ({dx:+.1f}, {dy:+.1f})" for n, dx, dy, _, _ in th[:10]) or "nothing lit"),
             f"  my place: {W.mx - W.spawn_x:+.0f} tiles east of spawn, {depth:.0f} under spawn's ground | carry: torch {W.carry.get('torch', 0)}, dirt {W.carry.get('dirt', 0)}"
             + "".join(f", {k} {v}" for k, v in W.items.items() if v) + f" | in hand: {W.item}"
             + (f"\n  missed: {', '.join(_missed_units(S))}: name the cause first (`found why=...` as the step's first line)" if S.get("missed") else ""),
             f"  picture: {render(W, _p('rehearse_last.png'))}"]
    if clock >= S["minutes"] * 60: lines.append(f"TIME IS UP ({_mmss(clock)}): `rehearse.py end`")
    return dict(text="\n".join(lines), s=s, things=th, night=night, lit=l, blind=bool(gamepad.blind(d, l)), under=under, wet=bool(W.in_water()),
                depth=depth, life=W.life, clock=clock)


def _mmss(s): s = max(0, int(s)); return f"{s // 60}:{s % 60:02d}"


# ======================================================================== pictures
COL = dict(dirt=(151, 107, 75), stone=(128, 128, 128), grass=(40, 160, 50), wall=(62, 46, 36), sky_day=(110, 160, 250), sky_night=(14, 20, 50),
           water=(40, 80, 210), track=(200, 200, 200), crystal=(240, 50, 110), pot=(180, 110, 60), torch=(255, 225, 90), trunk=(120, 80, 40),
           leaf=(50, 130, 40), me=(235, 235, 235), slime_g=(90, 210, 90), slime_b=(80, 130, 240), slime_r=(230, 70, 60), zombie=(100, 150, 100))


def _tile_light(W, cs, rs):
    """Light at tile centres (vectorised world light: lamps, the torch in hand, the sky with the open-shaft rule)."""
    X, Y = np.meshgrid(cs + .5, rs + .5); L = np.zeros(X.shape); R = W.torch_r
    for lx, ly in W.lamps: L = np.maximum(L, world.TORCH_LIT * np.clip(1 - np.hypot(X - lx, Y - ly) / R, 0, None))
    if W.holding_torch(): L = np.maximum(L, world.TORCH_LIT * np.clip(1 - np.hypot(X - W.mx, Y - W.my - 1.5) / (R * world.HELD_SHARE), 0, None))
    s = SKY["night" if W.is_night() else "day"]
    P = np.array([W.prof.get(int(c), 45) for c in cs], float)[None, :]; T = np.array([W.top_of(int(c)) for c in cs], float)[None, :]
    sk = np.where(Y >= P, s, np.where(Y >= T, s * np.clip(1 - (P - Y) / N["shaft_fall"], 0, 1), s * np.clip(1 - (P - Y) / world.SKY_FALL, 0, 1)))
    return np.maximum(L, sk)


def _colours(W, cs, rs, lit_only=True):
    X0, Y0 = world.X0, world.Y0
    H, Wd = len(rs), len(cs); img = np.zeros((H, Wd, 3), float)
    ci = np.clip(cs - X0, 0, W.solid.shape[0] - 1); ri = np.clip(rs - Y0, 0, W.solid.shape[1] - 1)
    inside = ((cs >= X0) & (cs < world.X1))[None, :] & ((rs >= Y0) & (rs < world.Y1))[:, None]
    sol = W.solid[np.ix_(ci, ri)].T & inside; wet = W.wet[np.ix_(ci, ri)].T & inside
    P = np.array([W.prof.get(int(c), 45) for c in cs])[None, :]; Rr = rs[:, None]
    under = Rr < P - 1
    img[:] = np.where(under[..., None], COL["wall"], COL["sky_night" if W.is_night() else "sky_day"])
    rock = np.where((Rr < P - 14)[..., None], COL["stone"], COL["dirt"])
    img = np.where(sol[..., None], rock, img)
    above = np.vstack([np.zeros((1, Wd), bool), sol[:-1]]) if False else np.vstack([sol[1:], np.zeros((1, Wd), bool)])
    top = sol & ~np.roll(sol, 1, axis=0)
    top[0] = False
    img = np.where((top & (Rr >= P - 2))[..., None], COL["grass"], img)
    img = np.where(wet[..., None], COL["water"], img)
    def put(c, r, col):
        i = np.nonzero(rs == r)[0]; j = np.nonzero(cs == c)[0]
        if len(i) and len(j): img[i[0], j[0]] = col
    for c in W.tree:
        if cs[0] <= c <= cs[-1]:
            p = W.prof.get(c, 0)
            for r in range(p, p + 6): put(c, r, COL["trunk"])
            for dc in (-1, 0, 1):
                for r in (p + 6, p + 7): put(c + dc, r, COL["leaf"])
    for c, r in W.track.items(): put(c, r, COL["track"])
    for d in W.pots:
        if not d["broken"]:
            for dc in (0, 1):
                for dr in (0, 1): put(d["c"] + dc, d["r"] + dr, COL["pot"])
    for d in W.crystals:
        if not d["taken"]:
            for dc in (0, 1):
                for dr in (0, 1): put(d["c"] + dc, d["r"] + dr, COL["crystal"])
    for c, r in W.torches: put(c, r, COL["torch"])
    return img


def render(W, path):
    """The lit view round me, 16 px a tile, unlit black (as the game draws it), a tile ruler on the row under my feet."""
    from PIL import Image, ImageDraw
    cs = np.arange(int(math.floor(W.mx)) - VIEW_C, int(math.floor(W.mx)) + VIEW_C)
    r_mid = int(math.floor(W.my + 1.5)); rs = np.arange(r_mid + VIEW_R, r_mid - VIEW_R - 1, -1)
    L = _tile_light(W, cs, rs); img = _colours(W, cs, rs)
    k = np.clip(L / .45, 0, 1); k = np.where(L >= world.SEEN_L, np.maximum(k, .12), 0.0)
    img = img * k[..., None]
    def box(x0, x1, y0, y1, col, need_lit=True):
        for c in range(int(math.floor(x0)), int(math.ceil(x1))):
            for r in range(int(math.floor(y0)), int(math.ceil(y1))):
                i = np.nonzero(rs == r)[0]; j = np.nonzero(cs == c)[0]
                if len(i) and len(j) and (not need_lit or L[i[0], j[0]] >= world.SEEN_L): img[i[0], j[0]] = np.array(col) * max(.4, k[i[0], j[0]])
    for e in W.enemies():
        b = e.box(W.N); nm = "Zombie" if isinstance(e, scenario.Zombie) else getattr(e, "plain", "Green Slime")
        box(*b, COL["zombie"] if nm == "Zombie" else COL["slime_r"] if "Red" in nm else COL["slime_b"] if "Blue" in nm else COL["slime_g"])
    a, b2 = W.feet(W.mx)
    for c in (a, b2):
        for r in range(int(round(W.my)), int(round(W.my)) + 3):
            i = np.nonzero(rs == r)[0]; j = np.nonzero(cs == c)[0]
            if len(i) and len(j): img[i[0], j[0]] = COL["me"]
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((len(cs) * 16, len(rs) * 16), Image.NEAREST)
    im = im.crop((0, 8, 1920, 1088)); d = ImageDraw.Draw(im)
    fy = (r_mid + VIEW_R - int(round(W.my)) + 1) * 16 - 8; cx = VIEW_C * 16 + (W.mx - math.floor(W.mx)) * 16
    for n in range(-60, 61, 5):
        x = cx + n * 16; d.line([(x, fy - 3), (x, fy + 3)], fill=(255, 0, 255) if n % 10 == 0 else (0, 200, 200))
        if n % 10 == 0 and n: d.text((x + 2, fy + 5), str(n), fill=(255, 0, 255))
    im.save(path); return path


def render_map(W, path, S):
    from PIL import Image, ImageDraw
    cs = np.arange(world.X0, world.X1); rs = np.arange(world.Y1 - 1, world.Y0 - 1, -1)
    img = _colours(W, cs, rs); k = 3
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((len(cs) * k, len(rs) * k), Image.NEAREST); d = ImageDraw.Draw(im)
    X = lambda x: (x - world.X0) * k; Y = lambda y: (world.Y1 - y) * k
    pts = [(X(x), Y(y + 1)) for _, x, y in W.path]
    for p, q in zip(pts, pts[1:]):
        if abs(p[0] - q[0]) < 60 * k: d.line([p, q], fill=(255, 40, 40), width=2)
    for dd in S["deaths"]: x, y = dd["at"]; d.line([(X(x) - 6, Y(y) - 6), (X(x) + 6, Y(y) + 6)], fill=(255, 255, 0), width=3); d.line([(X(x) - 6, Y(y) + 6), (X(x) + 6, Y(y) - 6)], fill=(255, 255, 0), width=3)
    for c in W.crystals: d.rectangle([X(c["c"]) - 4, Y(c["r"] + 2) - 4, X(c["c"] + 2) + 4, Y(c["r"]) + 4], outline=(255, 80, 160), width=2)
    d.text((X(0), Y(W.prof.get(0, 0)) - 40), "spawn", fill=(255, 255, 255))
    im.save(path); return path


def ascii_map(W, S, cw=5, rh=5):
    rows = []; pathc = {(int((x - world.X0) // cw), int((world.Y1 - 1 - y) // rh)) for _, x, y in W.path}
    for i in range((world.Y1 - world.Y0) // rh):
        line = []
        for j in range((world.X1 - world.X0) // cw):
            c0, r1 = world.X0 + j * cw, world.Y1 - 1 - i * rh
            blk = W.solid[c0 - world.X0:c0 - world.X0 + cw, r1 - rh + 1 - world.Y0:r1 + 1 - world.Y0]
            wet = W.wet[c0 - world.X0:c0 - world.X0 + cw, r1 - rh + 1 - world.Y0:r1 + 1 - world.Y0]
            ch = "#" if blk.mean() > .6 else ("~" if wet.any() else " ")
            if any(c0 <= c < c0 + cw and r1 - rh < r <= r1 for c, r in W.track.items()): ch = "="
            if (j, i) in pathc: ch = "*"
            if any(c0 <= d["c"] + 1 < c0 + cw and r1 - rh < d["r"] <= r1 for d in W.crystals): ch = "H"
            if any(c0 <= dd["at"][0] < c0 + cw and r1 - rh < dd["at"][1] <= r1 for dd in S["deaths"]): ch = "X"
            if c0 <= 0 < c0 + cw and r1 - rh < W.prof.get(0, 0) <= r1: ch = "S"
            line.append(ch)
        rows.append("".join(line).rstrip())
    return "\n".join(rows)


# ======================================================================== state
def load():
    p = _p("rehearse_state.pkl")
    if not os.path.exists(p): raise SystemExit("no rehearsal: `rehearse.py new SEED` first")
    with open(p, "rb") as f: S = pickle.load(f)
    W = S["W"]; W._real_guard()                                           # the guard's senders replaced BEFORE anything can tick
    for k, v in S.get("gp", {}).items():
        o = getattr(gamepad, k); o.clear() if hasattr(o, "clear") else None
        if isinstance(o, dict): o.update(v)
        elif isinstance(o, list): o.extend(v)
    return S


def save(S):
    S["gp"] = dict(_refused=list(gamepad._refused), _tried=dict(gamepad._tried), _override=dict(gamepad._override), _torch=dict(gamepad._torch), _wet=dict(gamepad._wet))
    p = _p("rehearse_state.pkl"); tmp = p + ".tmp"
    with open(tmp, "wb") as f: pickle.dump(S, f)
    for i in range(20):                                    # Windows: another reader (a scanner) may hold the old file for a moment
        try: os.replace(tmp, p); break
        except PermissionError:
            if i == 19: raise
            time.sleep(.05)


def new(seed, task="find a cave, find a heart", minutes=60.0, start=None, say=print):
    W = gen(int(seed), start)
    S = dict(seed=int(seed), task=task, minutes=float(minutes), W=W, steps=0, over=0.0, missed=[], orders={}, deaths=[], refusals={},
             kinds={}, notsent=0, log=[], last=None, used=None, ended=False)
    try:
        import goals
        buf = []; goals.show_take_in(goals.take_in(task, float(minutes)), say=buf.append); took = "\n".join(buf)
    except Exception as e: took = f"(goals.py takein not run here: {type(e).__name__})"
    say(f"REHEARSAL seed {seed}: the task \"{task}\", {minutes:g} minutes on the clock (game seconds + {THINK_S:g} s a step). The map is hidden.")
    if took: say("goals.takein:\n  " + took.replace("\n", "\n  ")[:1500])
    say(f"I carry: {', '.join(W.bar().values())}; torches {W.carry['torch']}; life {W.life:.0f}/{W.life_max:.0f}. I know nothing of this world.")
    say("Steps: rehearse.py step \"TASK k=v\" ... [--first runs/q2.jsonl] (names and blind told, orders: as my card). Help: rehearse.py -h")
    L = look(S); S["last"] = L["text"]; say(L["text"]); save(S); return S


# ======================================================================== one step
def _val(v):
    try: return json.loads(v)
    except Exception: return v


def parse(t):
    p = shlex.split(t); stance = p[0].startswith("stance:")
    return ("stance" if stance else "task"), p[0].split(":", 1)[-1], {k: _val(v) for k, v in (a.split("=", 1) for a in p[1:] if "=" in a)}


LOOP_TASKS = ("go", "explore", "descend", "place", "select", "dig", "tunnel", "ride")
SIM_UNITS = ("use", "throw", "mount", "name", "heal", "wait", "found", "open")


def read_first(path):
    if not path: return []
    for p in (path, os.path.join(HERE, path)):
        if os.path.exists(p): return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
    raise SystemExit(f"--first {path}: no such file")


def _missed_units(S): return sorted({k.split(" ", 1)[0] for k in S["missed"]})


def _lit_ahead(W, way):
    s = sight_truth(W); return s["floor"]["E" if way == "east" else "W"]


def predict(S, kind, name, kv, i, first, say):
    """step.before: preflight (my locks) and rules (my lessons), from the simulated state."""
    import preflight, rules
    W = S["W"]; d, l = W.light()
    told = {c.get("name") for c in first if c.get("cmd") == "tell"}
    facts = dict(dark=d, lit=l, night=int(W.is_night()), missed=",".join(_missed_units(S)), lock=0, alarm=None, life=W.life,
                 water=int(bool(W.head_under() or W.in_water())))
    if S["orders"].get("low_at") is not None or any(c.get("cmd") == "set_orders" for c in first):
        o = next((c["orders"] for c in first if c.get("cmd") == "set_orders"), S["orders"]); facts["low_at"] = o.get("low_at") if o.get("low_at") is not None else None
        if facts["low_at"] is None: facts.pop("low_at")
    if name in ("go", "explore", "tunnel", "ride") and kv.get("way") in ("east", "west"): facts["lit_ahead"] = _lit_ahead(W, kv["way"])
    with contextlib.redirect_stdout(io.StringIO()): P = preflight.state(facts)
    age = TO_TASK + 2.0 * i
    for n in ("names", "blind"):
        if n in told: P["told_" + n] = age; P["src"]["told_" + n] = "--first (told at the loop's start)"
        elif n in W.told: P["told_" + n] = W.t + age - W.told[n][1]; P["src"]["told_" + n] = "told in an earlier step"
        else: P["told_" + n] = None; P["src"]["told_" + n] = "never told"
    bv = next((c.get("value") for c in first if c.get("cmd") == "tell" and c.get("name") == "blind"), W.told.get("blind", (None,))[0])
    P["told_blind_value"] = bv; P["src"]["dark"] = P["src"]["night"] = "the simulated light (world.py's guesses)"
    target = {k: v for k, v in kv.items()}
    F = preflight.show(name, target, P, say=say)
    rules.before(name, {**{k: v for k, v in kv.items() if isinstance(v, (str, int, float))}, "night": int(W.is_night()), **({"dark": 1} if preflight.blind(P) else {})}, say=say)
    return F[0]


def _tick_loop(W, L, seconds, until=None):
    t0 = W.t
    while W.t - t0 < seconds - 1e-6 and not L.frozen and W.life > 0:
        if W.frozen: break                # 22 Dec (selftest hung on seed 7): the game parked while the loop is not frozen = no time passes
        n = W.napply; L.tick()
        if W.napply == n and not L.frozen: W.apply(W.last_cmd or {})
        if until and until(): return True
    if W.life <= 0 and not L.frozen: L.tick()
    return False


def _stand(W, seconds, L=None, stances=False):
    if L is not None and stances: return _tick_loop(W, L, seconds)
    t0, life0 = W.t, W.life
    while W.t - t0 < seconds - 1e-6 and W.life > 0 and not W.frozen:
        W.apply({})
        if W.life < life0 - 1e-9: return True
    return False


def _guard_ok(W, what):
    try: gamepad.check(what, free_if_torch=what == "left click torch"); return None
    except gamepad.Dark as e: return str(e)[-120:]


def sim_unit(S, L, name, kv, held, say):
    """Units this world answers itself (not units.py's code). -> (event, seen, seconds of game)."""
    W = S["W"]; t0 = W.t
    needs = dict(use=("names",), throw=("names",), mount=("sight",), name=(), heal=(), wait=(), found=(), open=("sight",))
    if name in S["missed_units"] and name not in ("found", "wait", "name"):
        return "refused", f"'{name}' missed before and no found(why) since [lock: missed before]", 0.0
    un = W.need(needs.get(name, ()))
    if un: return "refused", f"needs a look: {', '.join(un)} [lock: needs a look]", 0.0
    if name == "wait":
        s = float(kv.get("seconds", kv.get("s", 5))); hit = _stand(W, s, L, held)
        return "done", f"waited {W.t - t0:.1f} s" + (f"; life fell to {W.life:.0f}" if hit else ""), W.t - t0
    if name == "found":
        L.found(str(kv.get("why", "found"))); S["missed"] = []; S["missed_units"] = []; S["over"] += FOUND_S
        W.frozen = False                 # 22 Dec: as live, the next line raises the game again (it was parked by the loop's freeze)
        return "done", f"found: {kv.get('why', '')} (missed cleared; {FOUND_S:g} s of clock)", 0.0
    if name == "open":
        _stand(W, .3); return "no outcome", "open: not simulated (this world has no chests); .3 s spent", W.t - t0
    if name == "name":
        dx, dy = float(kv.get("dx", 0)), float(kv.get("dy", 0)); _stand(W, 1.0)
        c, r = int(math.floor(W.mx + dx)), int(math.floor(W.my + 1.5 - dy))
        if not W.seen_tile(c, r): return "no outcome", f"name at ({dx:+g}, {dy:+g}): dark there: the game names nothing I cannot see", W.t - t0
        for e in W.enemies():
            x0, x1, y0, y1 = e.box(W.N)
            if x0 - .5 <= c + .5 <= x1 + .5 and y0 - .5 <= r + .5 <= y1 + .5:
                return "done", f"name at ({dx:+g}, {dy:+g}): {'Zombie' if isinstance(e, scenario.Zombie) else getattr(e, 'plain', 'Green Slime')}", W.t - t0
        nm, _ = W.thing_at(c, r)
        if nm is None and c in W.track and abs(r - W.track[c]) <= 1: nm = "Minecart Track"
        return ("done", f"name at ({dx:+g}, {dy:+g}): {nm}", W.t - t0) if nm else ("no outcome", f"name at ({dx:+g}, {dy:+g}): no name (a tile, or nothing)", W.t - t0)
    if name == "heal":
        _stand(W, .5)
        if W.items["potion"] <= 0: return "no outcome", "heal: no healing potion carried (simulated by rehearse)", W.t - t0
        if W.t < W.sick_until: return "no outcome", f"heal: potion sickness for {W.sick_until - W.t:.0f} s more", W.t - t0
        a = W.life; W.life = min(W.life_max, W.life + N["potion_heal"]); W.items["potion"] -= 1; W.sick_until = W.t + 60
        return "done", f"heal: life {a:.0f} -> {W.life:.0f} (simulated by rehearse)", W.t - t0
    if name == "mount":
        g = _guard_ok(W, "key QuickMount")
        if g: return "no outcome", f"mount: the QuickMount key refused [lock: dark guard] {g}", 0.0
        _stand(W, 1.0)
        if W.mounted: W.mounted = False; return "done", "mount: off the cart", W.t - t0
        near = [c for c in W.track if abs(c + .5 - W.mx) <= N["mount_reach"] and abs(W.track[c] - W.my) <= 2]
        if not near: return "no outcome", "mount: round my feet unchanged: no track in reach (or the key not taken): look", W.t - t0
        c = min(near, key=lambda c: abs(c + .5 - W.mx)); W.mx = c + .5; W.my = float(W.track[c]); W.mounted = True; W.vx = 0.0
        return "done", f"mount: in a cart on the track (simulated by rehearse: wiki speed {N['cart_speed']:g} t/s); `ride way=W tiles=N`", W.t - t0
    if name == "throw":
        if W.carry.get("torch", 0) <= 0: return "no outcome", "throw: no 'torch' on the bar", 0.0
        g = _guard_ok(W, "key Throw")
        if g: return "no outcome", f"throw: the Throw key refused [lock: dark guard] {g}", 0.0
        where = str(kv.get("where", "down")); sg = W.facing if where == "down" else (1 if where == "east" else -1)
        x, y = W.mx + sg * 1.0, W.my + 2.0; vx = sg * (2.0 if where == "down" else N["throw_v"]); vy = 0.0 if where == "down" else 3.0
        box = lambda: np.mean([W.light_at(W.mx + sg * dx, W.my - dy) for dx in range(-6 if where == "down" else 2, 7 if where == "down" else 13, 2) for dy in range(-1, 12, 2)])
        b0 = box(); W.carry["torch"] -= 1; T = 0.0; out = "fell out of the world"
        while T < 6.0:
            T += .02; vy -= world.G * .02; nx, ny = x + vx * .02, y + vy * .02
            ci, ri = int(math.floor(nx)), int(math.floor(ny))
            if world.X0 <= ci < world.X1 and world.Y0 <= ri < world.Y1 and W.wet[ci - world.X0, ri - world.Y0]: out = "water"; break
            if W.s(ci, ri):
                if W.s(int(math.floor(x)), ri): vx = 0.0; nx = x
                if W.s(int(math.floor(nx)), int(math.floor(ny))): out = "ground"; break
            x, y = nx, ny
        if out == "ground": W.lamps.append((x, y + .5)); W.torches.append((int(math.floor(x)), int(math.floor(y)))); W.torches_used += 1
        _stand(W, 2.0); b1 = box()
        return ("done" if b1 >= b0 + .03 else "no outcome"), f"throw {where}: the box {where} light {b0:.2f} -> {b1:.2f} (simulated by rehearse; where it fell is not read)", W.t - t0
    if name == "use":
        word = str(kv.get("item", "pick")).lower(); dx, dy = float(kv.get("dx", 0)), float(kv.get("dy", 0))
        sec = float(kv.get("seconds", N["crystal_s"] if word.startswith("pick") else .5))
        if W.slot_for(word.split()[0]) is None and word not in ("life crystal", "crystal", "potion"):
            return "no outcome", f"no '{word}' on the bar by names {W.bar()}", 0.0
        if word in ("life crystal", "crystal"):
            if W.items["crystal"] <= 0: return "no outcome", "no 'Life Crystal' on the bar", 0.0
            _stand(W, .5); W.items["crystal"] -= 1; a = W.life_max; W.life_max = min(400.0, W.life_max + N["crystal_life"]); W.life += N["crystal_life"]
            S["used"] = S["used"] or round(W.t + S["over"], 1)
            return "done", f"Life Crystal used: life maximum {a:.0f} -> {W.life_max:.0f}", W.t - t0
        if "potion" in word: return sim_unit(S, L, "heal", {}, held, say)
        g = _guard_ok(W, "left click")
        if g: return "no outcome", f"use: the left click refused [lock: dark guard] {g}", 0.0
        c, r = int(math.floor(W.mx + dx)), int(math.floor(W.my + 1.5 - dy))
        if abs(dx) > N["pick_side"] + .5 or abs(dy) > N["pick_down"] + .5:
            _stand(W, sec); return "no outcome", f"use {word} at ({dx:+g}, {dy:+g}): out of reach ({N['pick_side']:g} sideways, {N['pick_down']:g} up/down); nothing changed", W.t - t0
        nm, d = W.thing_at(c, r)
        if nm == "Life Crystal" and word.startswith("pick"):
            d["work"] = d.get("work", 0.0) + sec; _stand(W, sec)
            if d["work"] + 1e-6 >= N["crystal_s"]:
                d["taken"] = round(W.t + S["over"], 1); W.items["crystal"] += 1; W.sync_things()
                return "done", "use pick: the Life Crystal broke and is in my bag ('Life Crystal' on the bar)", W.t - t0
            return "no outcome", f"use pick: the crystal took {d['work']:.1f} of {N['crystal_s']:g} s, not yet broken", W.t - t0
        if nm == "Pot" and (word.startswith("pick") or word.startswith("sword")):
            _stand(W, .4); d["broken"] = True; W.sync_things(); k, n = d["loot"]
            if k == "torch": W.carry["torch"] += n
            elif k: W.items[k] += n
            return "done", f"use {word}: the pot broke" + (f"; got {n} {k}" if k else "; nothing in it"), W.t - t0
        if W.s(c, r) and word.startswith("pick"):
            _stand(W, min(sec, world.DIG_S)); W.solid[c - world.X0, r - world.Y0] = False; W.broken.append((round(W.t, 2), (c, r))); W._top = None; W.carry["dirt"] += 1
            return "done", f"use pick: the tile at ({dx:+g}, {dy:+g}) mined", W.t - t0
        _stand(W, sec)
        return "no outcome", f"use {word} at ({dx:+g}, {dy:+g}): nothing changed there (simulated by rehearse)", W.t - t0
    _stand(W, 1.0)
    return "no outcome", f"{name}: not simulated; 1 s spent", W.t - t0


def step(tasks, first=None, budget=20.0, anyway=False, say=print, S=None):
    S = S or load(); W = S["W"]
    if S.get("ended"): say("the rehearsal has ended: `rehearse.py new SEED`"); return S
    if W.t + S["over"] >= S["minutes"] * 60: say("TIME IS UP: `rehearse.py end`"); return S
    t_real = time.time(); S["steps"] += 1; S["over"] += THINK_S; W.over = S["over"]
    S.setdefault("missed_units", [])
    first = read_first(first) if isinstance(first, str) else (first or [])
    parsed = [parse(t) for t in tasks]
    # ---- preflight and rules (step.before)
    go = True; cleared = False; walked = {}
    for i, (kind, name, kv) in enumerate(parsed):
        if name == "go" and kv.get("way"): kv["_before"] = walked.get(kv["way"], 0); walked[kv["way"]] = walked.get(kv["way"], 0) + float(kv.get("tiles", 0) or 0)
        elif name in ("explore", "descend", "tunnel", "ride", "dig"): walked = {"east": 999.0, "west": 999.0}
        if name in ("use", "open", "name") and walked and "dx" in kv:      # as step.py: 22 Dec rehearsal, step 10: `go 4` then `use dx=1 dy=1` at a pot seen 5 tiles away: I went 5.6, the pot was under me, the swing hit air. An aim written before a move is the 19 Dec quiz's blind aim again.
            say(f"preflight {name}: REFUSED by 'aim older than my move': a spot (dx, dy) is read from a look, and a move comes before it in this step. Clears: end the step after the move; aim from the new look")
            go = False; S["refusals"]["NOT SENT: aim older than my move"] = S["refusals"].get("NOT SENT: aim older than my move", 0) + 1; continue
        if name == "found": cleared = True        # as step.py: a found earlier in the step clears 'missed before' for the tasks after it
        if name in SIM_UNITS:
            say(f"preflight {name}: (a unit this world answers itself; its own lock checks run when it runs)"); continue
        keep = S["missed"]; S["missed"] = [] if cleared else keep
        if name == "place" and walked: kv["_moved"] = 1
        try: F = predict(S, kind, name, kv, i, first, say)
        finally: S["missed"] = keep; kv.pop("_before", None); kv.pop("_moved", None)
        if F["verdict"] not in ("go", "WARN"):
            go = False; k = ("predicted, sent --anyway: " if anyway else "NOT SENT: ") + str(F["lock"]); S["refusals"][k] = S["refusals"].get(k, 0) + 1
    if not go and not anyway:
        say("NOT SENT: preflight predicts a refusal (above). Clear it first, or --anyway with the reason.")
        S["notsent"] += 1; L = look(S); S["last"] = L["text"]; say(L["text"]); save(S); return S
    # ---- the loop (step.run), against the world
    st, ts = holds.make(); L = Loop(W, st, ts, mode="practice", board=Board(None), clock=lambda: W.t, orders=dict(S["orders"]))
    L.missed = set(S["missed"])
    W.frozen = False; W.lag = W.t + world.START_LAG; W.legq = []; W._prev_cmd = None
    t_step = W.t; life0 = W.life; nsw, nkill = len(W.sword_hits), len(W.kills); nref = len(W.refusals); nunlit = W.unlit_steps; ntorch = W.carry.get("torch", 0)
    # 22 Dec (seed 101): every command of --first, in order, as live.dispatch does at the first tick. Before this, set_stance /
    # drop_stance / set_task lines were dropped silently: the guard of runs/q3.jsonl was never held and no sword swung.
    first_tasks = []
    for c in first:
        cmd = c.get("cmd")
        if cmd == "set_orders": L.set_orders(c["orders"]); S["orders"] = dict(c["orders"])
        elif cmd == "tell": W.told[c["name"]] = (c.get("value"), W.t)
        elif cmd == "found": L.found(c.get("why", "")); S["missed_units"] = []
        elif cmd == "set_stance":
            e = L.set_stance(c["name"], **dict(c.get("p", {}))); held_first = e["event"] != "refused"
            if not held_first: say(f"--first set_stance {c['name']}: REFUSED {e.get('why', '')}")
        elif cmd == "drop_stance": L.drop_stance(c["name"])
        elif cmd == "set_task": L.set_task(c["name"], **dict(c.get("p", {}))); first_tasks.append(c["name"])
        elif cmd == "stop": break
        else: say(f"--first: unknown command {cmd} (live would emit 'command refused')")
    _tick_loop(W, L, TO_TASK)                                              # loop started -> first task: the game runs AND the loop ticks (held stances act)
    res = []; held = bool(L.held); frozen_note = None
    for (kind, name, kv), t in zip(parsed, tasks):
        g0 = W.t
        if W.life <= 0: res.append((t, dict(event="dead"), 0.0)); break
        if kind == "stance":
            e = L.set_stance(name, **kv); held = held or e["event"] != "refused"
            res.append((t, e if e["event"] == "refused" else "STANCE", 0.0)); S["kinds"][KIND.get(name, "other")] = S["kinds"].get(KIND.get(name, "other"), 0.0)
            if e["event"] == "refused": break
            continue
        if name in SIM_UNITS or name not in LOOP_TASKS:
            ev, seen, secs = sim_unit(S, L, name, kv, held, say)
            if ev == "no outcome" and name not in ("name", "wait", "found", "open"): S["missed_units"] = sorted(set(S["missed_units"]) | {name})
            res.append((t, dict(event=ev, seen=seen), round(W.t - g0, 1)))
            k = "heart" if name == "use" and "Crystal" in seen else KIND.get(name, "other"); S["kinds"][k] = S["kinds"].get(k, 0.0) + (W.t - g0)
            if ev == "refused": _count_lock(S, seen)
            if ev in ("refused", "no outcome") or W.life <= 0: break
            continue
        if W.frozen and L.frozen: res.append((t, dict(event="refused", why="frozen"), 0.0)); break
        e = L.set_task(name, **kv)
        if e["event"] == "refused":
            res.append((t, e, 0.0)); _count_lock(S, e.get("why", "")); break
        end = None; n0 = len(L.events)
        def ended():
            nonlocal end
            for x in L.events[n0:]:
                if (x["event"] in ("done", "no outcome", "refused") and x.get("unit") == name) or x["event"] in ("frozen",):
                    end = x; return True
            return False
        _tick_loop(W, L, budget, until=ended)
        if end is None and W.life <= 0: end = dict(event="dead")
        res.append((t, end, round(W.t - g0, 1)))
        S["kinds"][KIND.get(name, "other")] = S["kinds"].get(KIND.get(name, "other"), 0.0) + (W.t - g0)
        if end is None or end["event"] in ("frozen", "no outcome", "refused", "dead"): break
    if not L.frozen and W.life > 0: L.stop()                               # step.py: send stop (no order for it = the freeze, as live)
    W.kheld = set(); gamepad._downs.clear(); W.look_since = None
    if W.item_back: W.item = W.item_back; W.item_back = None
    S["missed"] = sorted(L.missed)
    for k in L.missed:
        u = k.split(" ", 1)[0]
        if u not in S["missed_units"]: S["missed_units"].append(u)
    # ---- what I would read (step.run's prints)
    for t, e, s in res:
        if e == "STANCE": say(f"task {t}: set (a stance: held for the rest of this step)")
        elif e is None: say(f"task {t}: NO END EVENT within {budget:g} s (the step's budget; `--budget S` for a longer task); then stop")
        else: say(f"task {t}: {e['event']} in {s} s  {str(e.get('seen') or e.get('why') or '')[:300]}")
    for r in L.events:
        if r["event"] == "frozen" and r.get("why") == "stop": continue
        if r["event"] in ("hit", "hits", "low", "dead", "frozen", "no outcome", "refused", "slow", "stance broken", "stance failed", "too slow", "order applied") and r["event"] != "done":
            why = str(r.get("seen") or r.get("why") or "")
            lock = " [lock: missed before]" if "missed before" in why else " [lock: needs a look]" if "needs a look" in why else ""
            say(f"  t {r['t']:.1f} {r['event']} {r.get('unit') or ''} {why[:160]}{lock}")
            if r["event"] == "refused": _count_lock(S, why)
    if len(W.refusals) > nref:
        import preflight
        cnt = {}
        for x in W.refusals[nref:]:
            k = x["why"].split(":")[0].replace("key ", "")
            try: k = preflight.KEYNAME.get(int(k), k)
            except Exception: k = preflight.KEYNAME.get(k, k)
            cnt[k] = cnt.get(k, 0) + 1
        say("  body refused [lock: dark guard]: " + ", ".join(f"{k} x{n}" for k, n in cnt.items()))
        S["refusals"]["dark guard (body)"] = S["refusals"].get("dark guard (body)", 0) + sum(cnt.values())
    if len(W.sword_hits) > nsw or len(W.kills) > nkill: say(f"  my sword: {len(W.sword_hits) - nsw} hit(s) given, {len(W.kills) - nkill} kill(s)")
    if W.life < life0 - .5: say(f"  life {life0:.0f} -> {max(0, W.life):.0f}: " + "; ".join(f"{d} by {w}" for t, d, w in W.dmg if t >= t_step))
    nh = sum(1 for t, d, w in W.dmg if t >= t_step)
    say(f"HITS: {nh} taken, life {life0:.0f} -> {max(0, W.life):.0f}; my sword {len(W.sword_hits) - nsw} given, {len(W.kills) - nkill} kill(s)")
    if W.unlit_steps > nunlit: say(f"  (truth, not shown live: {W.unlit_steps - nunlit} tiles stepped onto ground that was unlit when stepped)")
    # ---- death: the game's red line, respawn
    if W.life <= 0:
        S["deaths"].append(dict(clock=round(W.t + S["over"], 1), cause=W.cause, at=(round(W.mx, 1), round(W.my, 1))))
        say(f"YOU DIED: {W.cause} (the game's red line). Respawn in {RESPAWN_S:g} s at spawn.")
        _respawn(W)
    L2 = look(S); S["last"] = L2["text"]; say(L2["text"])
    S["log"].append(dict(step=S["steps"], tasks=list(tasks), game=round(W.t - t_step, 1), clock=round(W.t + S["over"], 1), real=round(time.time() - t_real, 2)))
    save(S); return S


def _count_lock(S, why):
    w = str(why); k = "missed before" if "missed before" in w else "needs a look" if "needs a look" in w else "dark guard" if "dark" in w.lower() else "frozen" if "frozen" in w else w[:40]
    S["refusals"][k] = S["refusals"].get(k, 0) + 1


def _respawn(W):
    W.t = round(W.t + RESPAWN_S, 6); W.mounted = False
    W.mx = W.spawn_x; W.my = W.floor(W.mx, 45.0); W.y0 = W.top_y = W.my; W.vx = W.vy = 0.0; W.air = False
    W.life = W.life_max; W.breath = world.BREATH_S; W.kb_until = W.imm_until = -9.0; W.frozen = False; W.item = "sword"; W.want_item = "sword"


# ======================================================================== the end: score and truth
def end(say=print, S=None):
    S = S or load(); W = S["W"]; S["ended"] = True
    clock = W.t + S["over"]
    say(f"END of seed {S['seed']} ({W.start} start): clock {_mmss(clock)} of {_mmss(S['minutes'] * 60)}, {S['steps']} steps, game {_mmss(W.t)}")
    say(f"  task: {S['task']}")
    say(f"  first cave reached: {_mmss(W.first_cave) if W.first_cave is not None else 'NEVER'}")
    for i, c in enumerate(W.crystals):
        say(f"  heart {i + 1} at ({c['c'] - W.spawn_x:+.0f} east, {W.prof.get(0, 0) - c['r']:.0f} down){' near the ' + c['near_water'] if c['near_water'] else ''}: "
            f"in a look {_mmss(c['seen']) if c['seen'] is not None else 'never'}, named {_mmss(c['named']) if c['named'] is not None else 'never'}, "
            f"taken {_mmss(c['taken']) if c['taken'] else 'never'}")
    say(f"  heart used: {_mmss(S['used']) if S['used'] else 'never'} (life maximum {W.life_max:.0f})")
    say(f"  deaths {len(S['deaths'])}: " + ("; ".join(f"{_mmss(d['clock'])} {d['cause']} at ({d['at'][0]:+.0f}, {d['at'][1]:+.0f})" for d in S["deaths"]) or "none"))
    say(f"  tiles stepped onto unlit ground: {W.unlit_steps} (longest run {W.unlit_max}); torches used {W.torches_used}; NOT SENT steps {S['notsent']}")
    say("  refusals by lock: " + (", ".join(f"{k} {v}" for k, v in sorted(S["refusals"].items())) or "none"))
    kinds = dict(S["kinds"]); kinds["thinking and calls"] = THINK_S * S["steps"] + (S["over"] - THINK_S * S["steps"])
    kinds["dead (respawn)"] = RESPAWN_S * len(S["deaths"]); rest = W.t - sum(v for k, v in S["kinds"].items()) - RESPAWN_S * len(S["deaths"])
    kinds["loop start-up and other"] = rest
    say("  minutes by kind: " + ", ".join(f"{k} {v / 60:.1f}" for k, v in sorted(kinds.items(), key=lambda x: -x[1]) if v > .5))
    say(f"  openings (truth): " + "; ".join(f"{o['kind']} at {o['x']:+d}" + (f" ({o.get('depth')} deep)" if o.get('depth') else "") for o in W.openings))
    say(f"  map: {render_map(W, _p('rehearse_map.png'), S)} (red: my path; yellow X: deaths; pink boxes: hearts)")
    say("  map, 5 x 5 tiles a character (# rock, ~ water, = track, * my path, H heart, X death, S spawn):")
    say(ascii_map(W, S))
    save(S)
    return dict(cave=W.first_cave, seen=min([c["seen"] for c in W.crystals if c["seen"] is not None] or [None]) if any(c["seen"] is not None for c in W.crystals) else None,
                taken=any(c["taken"] for c in W.crystals), used=S["used"], deaths=len(S["deaths"]), unlit=W.unlit_steps, torches=W.torches_used,
                steps=S["steps"], refusals=dict(S["refusals"]))


# ======================================================================== test mode: is the world winnable? (reads the map)
def path_cost(W, trace=None):
    """Seconds from spawn to the nearest Life Crystal in reach, by Dijkstra over standing spots: walk (run speed), step up 1, jump up to
    5, fall up to 25 (no damage), swim at half speed, and digging (descend 1.2 tiles/s measured; tunnel 12.9 tiles in 30 s measured)."""
    X0, Y0 = world.X0, world.Y0; S_ = W.solid; WT = W.wet
    nc, nr = S_.shape
    air = ~S_
    body = np.zeros_like(S_)                                                 # cols c, c+1 and rows r..r+2 free
    body[:-1, :-3] = air[:-1, :-3] & air[1:, :-3] & air[:-1, 1:-2] & air[1:, 1:-2] & air[:-1, 2:-1] & air[1:, 2:-1]
    ground = np.zeros_like(S_); ground[:-1, 1:] = S_[:-1, :-1] | S_[1:, :-1]
    wetb = np.zeros_like(S_); wetb[:-1, :] = WT[:-1, :] | WT[1:, :]
    stand = body & (ground | wetb)
    goals = set()
    for d in W.crystals:
        for c in range(d["c"] - 5, d["c"] + 3):
            for r in range(d["r"] - 4, d["r"] + 4):
                if 0 <= c - X0 < nc and 0 <= r - Y0 < nr and stand[c - X0, r - Y0]: goals.add((c - X0, r - Y0))
    sc = int(math.floor(W.spawn_x - 1)) - X0; sr = int(round(W.floor(W.spawn_x, 45.0))) - Y0
    dist = {(sc, sr): 0.0}; pq = [(0.0, sc, sr)]; prev = {}; run = world.RUN; DOWN, SIDE = 1 / 1.2, 30 / 12.9
    while pq:
        t, c, r = heapq.heappop(pq)
        if (c, r) in goals:
            if trace is not None:
                k = (c, r)
                while k in prev: trace.append((k[0] + X0, k[1] + Y0)); k = prev[k]
            return t
        if t > dist.get((c, r), 1e18): continue
        nb = []
        swim = wetb[c, r]
        for dc in (-1, 1):
            c2 = c + dc
            if not (1 <= c2 < nc - 2): continue
            for k in range(0, 6):                                            # up 0..5
                r2 = r + k
                if r2 + 3 >= nr: break
                if k and not body[c, r + k]: break                           # head room over me for the jump
                if stand[c2, r2] or (swim and body[c2, r2]): nb.append((c2, r2, (1 / run if not swim else 2 / run) + (.4 if k > 1 else 0))); break
            else: pass
            if body[c2, r] and not stand[c2, r]:                             # walk off: fall
                for k in range(1, 26):
                    r2 = r - k
                    if r2 < 1 or not body[c2, r2]: break
                    if stand[c2, r2]: nb.append((c2, r2, 1 / run + k * .05)); break
            if not body[c2, r] and (stand[c, r] or not body[c, r]): nb.append((c2, r, SIDE))   # tunnel one column (from a standing or a dug spot)
        if r > 1 and not body[c, r - 1] and (stand[c, r] or not body[c, r]): nb.append((c, r - 1, DOWN))    # dig down one (a dug spot stands on rock)
        if swim and r + 1 < nr - 3 and body[c, r + 1]: nb.append((c, r + 1, 2 / run))
        if swim and r > 1 and body[c, r - 1]: nb.append((c, r - 1, 2 / run))
        if not stand[c, r] and not swim and r > 1 and body[c, r - 1]:      # free below and nothing holds me: fall to the floor, 25 at most
            for k in range(1, 26):
                if r - k < 1 or not body[c, r - k]: break
                if stand[c, r - k] or wetb[c, r - k]: nb.append((c, r - k, .05 * k)); break
        for c2, r2, w in nb:
            nt = t + w
            if nt < dist.get((c2, r2), 1e18): dist[(c2, r2)] = nt; prev[(c2, r2)] = (c, r); heapq.heappush(pq, (nt, c2, r2))
    return None


def paths(n=10, say=print):
    out = []
    for seed in range(n):
        W = gen(seed); t = path_cost(W)
        out.append(t); say(f"  seed {seed} ({W.start}): {len(W.crystals)} heart(s); shortest way to the nearest, in reach of the pick: "
                           + (f"{t / 60:.1f} min of game" if t is not None else "NONE FOUND"))
    return out


# ======================================================================== the scripted player (not me): a fixed policy, task lines only
FIRST = [{"cmd": "set_orders", "orders": {"hit": {"drop": []}, "hits": {"drop": []}, "low_at": 10, "idle": {"drop": []}, "stance failed": {"drop": []}}},
         {"cmd": "tell", "name": "names", "value": {"1": "sword", "2": "pick", "3": "axe", "4": "torch"}},
         {"cmd": "tell", "name": "blind", "value": False}]


def policy_play(seed, minutes=60.0, quiet=True, max_steps=400):
    sink = (lambda *a, **k: None) if quiet else print
    S = new(seed, minutes=minutes, say=sink); way = "east" if seed % 2 == 0 else "west"; turns = 0; worst = 0.0; buf = []
    say = lambda s="": buf.append(s)
    for _ in range(max_steps):
        W = S["W"]
        if W.t + S["over"] >= S["minutes"] * 60: break
        Lk = look(S, mark=False)
        named = [t for t in Lk["things"] if t[0] == "Life Crystal"]
        foes_ = [t for t in Lk["things"] if t[3][0] == "enemy" and t[4] <= 7]
        pre = ['found why="policy: next way"'] if (S.get("missed_units") or S["missed"]) else []
        if W.items["crystal"]: tasks = pre + ['use item="Life Crystal"']
        elif named: n, dx, dy = named[0][:3]; tasks = pre + [f"use item=pick dx={dx} dy={dy}"]
        elif foes_: tasks = pre + [f"stance:guard item=sword side={'east' if foes_[0][1] > 0 else 'west'} sure=true", "wait seconds=4"]
        elif Lk["under"] or Lk["wet"]: tasks = pre + [f"go way={way} tiles=6 dark=swim"]
        else: tasks = pre + [f"explore way={way} tiles=60"]
        buf.clear(); t0 = time.time()
        S = step(tasks, first=FIRST, budget=40.0, anyway=True, say=say, S=S); worst = max(worst, time.time() - t0)
        txt = "\n".join(buf)
        if "explore" in tasks[0]:
            if any(k in txt for k in ("a pit deeper", "a drop whose floor", "stays unlit", "blocked", "wall above", "water ahead")):
                turns += 1
                if turns % 3 == 0: S = step(["descend tiles=12"], first=FIRST, budget=40.0, anyway=True, say=say, S=S)
                else: way = "west" if way == "east" else "east"
            if "NO END EVENT" in txt: pass
    r = end(say=sink, S=S); r["worst_step_s"] = round(worst, 2); r["seed"] = seed; r["start"] = S["W"].start
    return r


def selftest(n=10, say=print):
    os.environ["REHEARSE_DIR"] = os.path.join(_dir(), "rehearse_selftest"); os.makedirs(os.environ["REHEARSE_DIR"], exist_ok=True)
    rows = []
    for seed in range(n):
        t0 = time.time(); r = policy_play(seed); r["real_s"] = round(time.time() - t0, 1); rows.append(r)
        say(f"  seed {seed} ({r['start']}): cave {_mmss(r['cave']) if r['cave'] is not None else 'never'}, heart seen {_mmss(r['seen']) if r['seen'] is not None else 'never'}, "
            f"taken {r['taken']}, used {_mmss(r['used']) if r['used'] else 'never'}, deaths {r['deaths']}, unlit steps {r['unlit']}, torches {r['torches']}, "
            f"steps {r['steps']}, refusals {r['refusals']}, slowest step {r['worst_step_s']} s real")
    got = sum(1 for r in rows if r["taken"])
    say(f"  scripted player: heart taken in {got} of {n} seeds; seen in {sum(r['seen'] is not None for r in rows)}; cave in {sum(r['cave'] is not None for r in rows)}; "
        f"slowest step {max(r['worst_step_s'] for r in rows)} s real")
    say("  winnable? shortest path to a heart per seed (test mode):"); P = paths(n, say)
    assert all(r["steps"] > 0 for r in rows)
    say(f"rehearse selftest: OK ({n} seeds played to the end without an exception; hearts taken {got}; worlds with a path {sum(p is not None for p in P)} of {n})")


# ======================================================================== command line
def main(argv):
    if not argv or argv[0] in ("-h", "--help"): print(__doc__); return
    cmd = argv[0]
    if cmd == "new":
        a = argv[1:]; seed = a[0] if a else "0"; o = dict(zip(a[1::2], a[2::2]))
        new(seed, o.get("--task", "find a cave, find a heart"), float(o.get("--minutes", 60)), o.get("--start")); return
    if cmd == "step":
        tasks, first, budget, anyway, quiet, i = [], None, 20.0, False, False, 1
        while i < len(argv):
            x = argv[i]
            if x == "--first": first = argv[i + 1]; i += 1
            elif x == "--budget": budget = float(argv[i + 1]); i += 1
            elif x == "--anyway": anyway = True
            elif x == "--quiet": quiet = True
            else: tasks.append(x)
            i += 1
        if not tasks: print("no task given"); return
        lines = []
        step(tasks, first, budget, anyway, say=lines.append)
        # 22 Dec: every step's full text appended to rehearse_log.txt beside the state; --quiet prints only the task results, the
        # one-line hit summary and the look (the full text is in the log).
        with open(os.path.join(_dir(), "rehearse_log.txt"), "a", encoding="utf8") as f:
            f.write(f"===== step {' '.join(repr(t) for t in tasks)}" + (f" --first {first}" if first else "") + f" --budget {budget:g}" + (" --anyway" if anyway else "") + "\n")
            f.write("\n".join(map(str, lines)) + "\n")
        keep = ("task ", "HITS:", "LOOK", "  sight", "  things", "  my place", "  picture", "YOU DIED", "NOT SENT", "TIME IS UP", "the rehearsal", "--first")
        for x in lines:
            if not quiet or str(x).startswith(keep): print(x)
        return
    if cmd == "look": S = load(); print(S["last"]); return
    if cmd == "found":
        S = load(); S["missed"] = []; S["missed_units"] = []; S["over"] += FOUND_S; save(S)
        print(f"found: {' '.join(argv[1:])} (missed cleared; {FOUND_S:g} s of clock)"); return
    if cmd == "end": end(); return
    if cmd == "selftest": selftest(int(argv[1]) if len(argv) > 1 else 10); return
    if cmd == "paths": paths(int(argv[1]) if len(argv) > 1 else 10); return
    print(__doc__)


if __name__ == "__main__":
    import rehearse                      # run as the module `rehearse`, so the pickled world's classes load from any caller
    rehearse.main(sys.argv[1:])
