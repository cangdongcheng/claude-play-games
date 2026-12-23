"""core/scenario.py   Level L3 ("scenarios") of the levelled simulation (docs/sim_levels_2026-12-20.md).

I (the slow mind) play short situations against the simulated world MYSELF, between frozen looks, as live: the REAL loop.Loop
with holds.make() is my body's fast loop; the world runs ONLY inside `run` and is frozen (pickled) between calls; the clock,
the enemies and my body carry over from run to run.

    scenario.py list                       names, purpose, measure, pass mark, stop rule; the count of placeholders
    scenario.py new NAME [SEED]            start it frozen: the brief (what I carry, know, do NOT know) and the first look
    scenario.py look                       what my senses give now (text + ASCII side view 61 x 25 centred on me)
    scenario.py run SECONDS --purpose P --expect E [--task NAME 'JSON'] [--stances 'JSON list'] [--orders 'JSON']
    scenario.py judge hit|miss "why"       my verdict on the last run against its expect (the next run waits for it)
    scenario.py score                      per game (scenario, seed): finished, measure vs pass mark, seconds, life, deaths, keys, hit rate
    scenario.py selftest
    scenario.py compare shaft [N] [KEYS]   the shaft-at-night options a-f (OPTIONS), N seeds each (30): pass, hits on me, s until set
    scenario.py compare night [N]          quiz case (i): hide in the pit / dig where I stand / walk on, N seeds each (20)
State: runs/scenario_state.pkl, ledger: runs/scenario_ledger.jsonl (the folder can be moved with the env SCENARIO_DIR).

THE WORLD (ScenarioWorld, a foes.FoeWorld: L0/L1 body physics and L2 slimes inherited unchanged) adds, each as small as possible:
  clock      day DAY_S s then night NIGHT_S s (the game: 15 and 9 real minutes); a scenario sets the time of day it starts at.
  light      by day with open sky over my head ("on the surface") every cell on screen is seen; otherwise (underground, or at
             night anywhere) only cells within a light radius of me (TORCH_R with a torch in hand or during a look, the auto-select
             key; OWN_R without) or of a placed torch (TORCH_R). An enemy outside that light is NOT drawn and NOT listed.
             body.light() gives the bright share .3 when lit round me, .02 when not (light_pulse judges by it).
  caves      terrain built cell by cell: a hill with a cave mouth at its foot, a tunnel into it that slopes down 1 tile in 2
             (walkable), then runs flat.
  arrivals   a spawner by time of day and place: by day slimes on the surface while I am on it; by night zombies on the
             surface, both just off my view, with a rate and a cap (placeholders); plus scheduled arrivals of a scenario.
  zombie     a minimal walker: walks toward my x at a constant speed, steps up one tile, jumps (my own jump) when blocked,
             falls with gravity (world.G), hurts on contact (measured damages), dies after N sword hits, is thrown back by a hit.
             No path finding: on the surface above my tunnel it stands over me.
  several    several enemies at once use the same contact / immunity / knockback rules as ONE enemy in foes.py (one shared
             immune gap, the first overlapping enemy hurts). This is an EXTRAPOLATION of L2, not a measured swarm model.
  placing    (21 Dec, holds.Place) a use tap with a torch or a block in hand and the pointer "at" a tile (dx, dy from my feet's
             centre) or the word "beside": a torch goes into an air tile with a solid tile left, right or below it (no background
             walls here: "some cave backgrounds are only pictures"), a block into an air tile with any solid neighbour, not on me
             or an enemy; both within PLACE_REACH of my centre, one per tap, PLACE_S apart, each from a count (torches=N, default
             10; blocks=N "dirt", default 0; dirt_to_bag=True: every tile I dig adds one). A placed block is solid for everyone.
             "beside": the nearest valid tile at my head height (the game's smart cursor choosing it: modelled, not read).
             The bar (body.slot_for): sword, pick, torch while I carry one, dirt while I carry one.
  not here   Demon Eyes (flyers); life regeneration (unmeasured, as foes.py); the enemy reading stays UNKNOWN to the units (as
             live today), so light helps only my look and light_pulse's own check, never the guard's aim.
Every number is looked up (world_calib.json, foes_calib.json through foes.Numbers) or is in NUMBERS below with its status."""
import argparse, contextlib, io, json, math, os, pickle, random, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
import numpy as np
import world, foes, holds
from loop import Loop
from spine import Board

# ONE table. status: "placeholder, unmeasured" (counted) | "documented" (the game, by the brief; not counted) | looked up when
# `cal` names a path in foes_calib.json that holds a number (then the placeholder drops out, as in foes.py).
NUMBERS = {
    "day_s":              dict(value=900.0, status="documented", why="the game: 15 real minutes of day (the brief)"),
    "night_s":            dict(value=540.0, status="documented", why="the game: 9 real minutes of night (the brief)"),
    "torch_r":            dict(value=6.0, status="placeholder, unmeasured", why="a torch's lit radius in tiles; live only 'my torch lights a few tiles' (guard_runs)"),
    "own_r":              dict(value=1.5, status="placeholder, unmeasured", why="what I see round me in the dark without a torch: only what touches me"),
    "look_linger_s":      dict(value=0.15, status="placeholder, unmeasured", why="holds.LightPulse: lit 'about .15 s after the key comes up' (film, by eye; not a table number)"),
    # zombie (21 Dec, l2_true): zombie_calib.json (by eye on my night films claude_14-23 and the player's films). `zcal` names its path;
    # status says measured (n), wiki or placeholder; `tb` gives the time base of a timed number. My night films have NO game-speed
    # reading (game_speed.json: no sword window in claude_14, 19, 23; speed_probe finds no swing period in claude_19 53.5-56.3,
    # claude_23 1.3-26.8, claude_14 50-56): their seconds stay film seconds.
    "zombie_speed":       dict(value=3.0, status="measured n=4", zcal=("zombie", "walk_speed_tiles_per_s"),
                               tb="film seconds, game speed not measured (claude_14, claude_19 by night, slowed recorder): in game seconds it is 3.73 / s with s <= 1, so 3.73 is a LOWER bound",
                               why="least-squares walk of 4 walkers, 3.39-3.95 t/s"),
    "zombie_hits_per_kill": dict(value=9, status="wiki life 45 / measured 5 a hit (n=9): derived", zcal=None,
                               why="(wiki) Zombie life 45; my Wooden Sword's orange numbers on walkers 4-7, median 5 (zombie_calib my_wooden_sword_damage_per_hit, n 9): 45/5 = 9. Not counted on film"),
    "zombie_width":       dict(value=1.6, status="measured n=3", zcal=("zombie", "body_width_tiles"), tb="tiles (no time base)", why="sprite with arms out; the hitbox is not visible"),
    "zombie_height":      dict(value=3.0, status="measured n=3", zcal=("zombie", "body_height_tiles"), tb="tiles (no time base)", why="sprite top to feet"),
    "zombie_throw_tiles": dict(value=5.72, status="measured n=1 (may be 2 hits: an upper value for one)", zcal=("zombie", "throw_by_one_wooden_sword_hit", "tiles"),
                               tb="tiles; its 0.7 s to the farthest point is film seconds, game speed not measured (not used: the throw's time is foes' slime_throw_s, game seconds)",
                               why="claude_19 55.8-56.67 s; compare shaft is also run at the old placeholder 1.5"),
    "day_slime_per_s":    dict(value=1 / 45, status="placeholder, unmeasured", why="surface slime arrivals by day near me, nothing counted"),
    "day_slime_cap":      dict(value=3, status="placeholder, unmeasured", why="slimes alive near me at most, nothing counted"),
    "night_zombie_per_s": dict(value=1 / 8, status="placeholder, unmeasured", why="night arrivals; the films show 3-6 near me in a minute, not counted as a rate"),
    "night_zombie_cap":   dict(value=6, status="placeholder, unmeasured", why="'3-6 enemies at night' (CLAUDE.md), not counted"),
    "spawn_near":         dict(value=32.0, status="placeholder, unmeasured", why="arrivals appear just off my 61-column view (30 a side)"),
    "spawn_far":          dict(value=40.0, status="placeholder, unmeasured", why="as above"),
    "place_reach":        dict(value=4.0, status="placeholder, unmeasured", why="tiles from my centre (Chebyshev) a torch or block can be placed; only the PICK's reach is noted (4 down, 5 sideways, CLAUDE.md): placing not measured"),
    "place_s":            dict(value=0.25, status="placeholder, unmeasured", why="s between two placements (the item's use time); not read on film"),
}


def _zcal():
    try: return json.load(open(os.path.join(HERE, "zombie_calib.json"), encoding="utf8"))
    except Exception: return {}


def _lookup():
    try: C = foes._cal()
    except Exception: C = {}
    Z = _zcal()
    V, src, ph = {}, {}, []
    for k, d in NUMBERS.items():
        got = None
        if d.get("cal"):
            v = C
            for p in d["cal"]: v = v.get(p) if isinstance(v, dict) else None
            got = foes._num(v)
        if got is not None: V[k] = got; src[k] = "MEASURED foes_calib " + ".".join(d["cal"])
        elif d.get("zcal"):
            v = Z
            for p in d["zcal"]: v = v.get(p) if isinstance(v, dict) else v
            got = float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else foes._num(v)
            V[k] = got if got is not None else d["value"]
            src[k] = (f"{d['status']}: zombie_calib " + ".".join(d["zcal"]) + f" = {V[k]}" if got is not None else f"placeholder, unmeasured (zombie_calib {'.'.join(d['zcal'])} missing): {d['why']}") + (f"; time base: {d['tb']}" if d.get("tb") else "")
            if got is None: ph.append(k)
        else:
            V[k] = d["value"]; src[k] = f"{d['status']}: {d['why']}"
            if d["status"].startswith("placeholder"): ph.append(k)
    return V, src, ph


V, SRC, PLACEHOLDERS = _lookup()
BODY_HALF = 10 / 16.0                      # tiles: my body in the game is 20 px wide, a tile 16 (world.World.footing); the physics here uses 2 columns
DAY_S, NIGHT_S = V["day_s"], V["night_s"]
X0C = 60                                   # my start column (the grid is world.X0..X1 = -80..200: room for caves both ways)
SNAP_KEEP = __import__("scene").KEEP          # seconds the last lit look is kept (the live body's own number)
VIEW_W, VIEW_H = 61, 25


def zombie_damage():
    """Measured n=25: zombie_calib zombie.contact_damage_to_me_life_points (red numbers over me with a walker in touch, 9-16, median 13;
    no time base). Falls back to foes_calib zombie_night (n 27, zombies and Demon Eyes pooled, by the heart reader)."""
    try: return _zcal()["zombie"]["contact_damage_to_me_life_points"]
    except Exception:
        try: return foes._cal()["zombie_night"]["contact_damage_to_me_life_points"]
        except Exception: return dict(min=7, max=19, n=0)


class Zombie:
    def __init__(self, x, y, uid, w, h, hpk):
        self.x, self.y, self.vx, self.vy, self.air, self.hits, self.alive, self.hit_by = x, y, 0.0, 0.0, False, 0, True, -1
        self.uid, self.w, self.h, self.hpk, self.stun_until, self.kind = uid, w, h, hpk, -9.0, "zombie"
    def box(self, N=None): return (self.x - self.w / 2, self.x + self.w / 2, self.y, self.y + self.h)


class ScenarioWorld(foes.FoeWorld):
    def __init__(self, seed=0, life=100.0, item="sword", torches=10, blocks=0, dirt_to_bag=False):
        super().__init__(dict(profile=[0] * 25), foes=(), seed=seed, life=life, item=item, first=True)
        self.srng = random.Random(seed * 7919 + 17)                 # arrivals: their own stream (seeded), apart from the hops'
        self.t_off, self.torches, self.zombies, self.next_uid = 300.0, [], [], 1
        self.spawn = dict(day_slimes=False, night_zombies=False); self.sched = []
        self.look_until, self.key_changes, self._prev_cmd, self._smart_busy, self.napply = -9.0, 0, None, False, 0
        self.hit_log, self.seen_at_look, self.unlooked = [], set(), []
        self.life0, self.x0 = float(life), float(X0C)
        self.goal, self.stoprule, self.finish_t, self.lost_at_finish, self.stop_t, self.stop_why = {}, {}, None, None, None, None
        self.three_start, self.cave, self.marks = False, None, {}
        self.last_change = (0.0, 0.0, 0.0, 0)
        self._nslime_hits = 0
        self.carry, self.dirt_to_bag, self.place_log, self._use_was, self.place_ready = dict(torch=int(torches), dirt=int(blocks)), bool(dirt_to_bag), [], False, -9.0

    # ---- building
    def build(self, h, air=(), trees=(), torches=(), x=None, y_search=None):
        X0, Y0 = world.X0, world.Y0
        self.solid[:] = False
        for c in range(world.X0, world.X1): self.solid[c - X0, : int(h(c)) - Y0] = True
        for c, r0, r1 in air: self.solid[c - X0, r0 - Y0: r1 - Y0] = False
        self.tree, self.torches = set(trees), list(torches)
        self.mx = float(X0C if x is None else x); self.x0 = float(X0C)
        self.my = self.floor(self.mx, world.Y1 - 1 if y_search is None else y_search)
        self.y0 = self.top_y = self.my; self.vx = self.vy = 0.0; self.air = False
        self.last_change = (0.0, self.mx, self.my, 0)

    def add_slime(self, x, kind="green slime"):
        N, B = self.N, self.N.box_kind; kk = foes.kind_key(kind)
        bw, bh = B.get("present" if kk and kk.endswith("_present") else "plain", (N.ph["slime_width"], N.ph["slime_height"])) if B else (N.ph["slime_width"], N.ph["slime_height"])
        gmax = max(N.ground.get("values") or [N.ground.get("max", 0)])
        s = foes.Slime(x, self.sfloor(x, world.Y1 - 1, bw), self.rng.uniform(0, float(gmax)))
        s.kind, s.w, s.h = kk, bw, bh
        s.hpk = N.hpk_kind.get(kk) if kk in N.hpk_kind else N.ph["hits_per_kill"]
        s.uid = self.next_uid; self.next_uid += 1; s.name = "slime"; self.slimes.append(s); return s

    def add_zombie(self, x, y=None):
        w, h = V["zombie_width"], V["zombie_height"]
        z = Zombie(x, self.sfloor(x, world.Y1 - 1 if y is None else y, w), self.next_uid, w, h, int(V["zombie_hits_per_kill"]))
        self.next_uid += 1; self.zombies.append(z); return z

    # ---- clock and light
    def tod(self): return (self.t_off + self.t) % (DAY_S + NIGHT_S)
    def is_night(self): return self.tod() >= DAY_S
    def until_change(self): d = self.tod(); return (DAY_S - d, "dusk") if d < DAY_S else (DAY_S + NIGHT_S - d, "dawn")
    def vitals(self): v = super().vitals(); v["night"] = self.is_night(); return v
    def reading(self, name):
        if name == "night": return world.Reading(True, self.is_night())
        return super().reading(name)

    def sky(self, c, r):
        if not (world.X0 <= c < world.X1): return True
        return not self.solid[c - world.X0, max(0, r + 1 - world.Y0):].any()
    def on_surface(self):
        a, b = self.feet(self.mx); head = int(math.floor(self.my + 1e-6)) + 2
        return self.sky(a, head) and self.sky(b, head)
    def torch_in_hand(self): return self.item == "torch" or self.t < self.look_until
    def centre(self): return (self.mx, self.my + 1.5)
    def own_r(self): return V["torch_r"] if self.torch_in_hand() else V["own_r"]
    def all_seen(self): return (not self.is_night()) and self.on_surface()
    def _near(self, x0, x1, y0, y1):
        """A box (or cell) is lit: within my own radius of my centre, or within a placed torch's radius of it."""
        def d(px, py): return math.hypot(max(x0 - px, 0, px - x1), max(y0 - py, 0, py - y1))
        cx, cy = self.centre()
        if d(cx, cy) <= self.own_r(): return True
        return any(d(tc + .5, tr + .5) <= V["torch_r"] for tc, tr in self.torches)
    def seen_cell(self, c, r): return self.all_seen() or self._near(c + .5, c + .5, r + .5, r + .5)
    def seen_box(self, b): return self.all_seen() or self._near(*b)
    def lit_round_me(self):
        cx, cy = self.centre()
        return self.all_seen() or self.torch_in_hand() or any(math.hypot(tc + .5 - cx, tr + .5 - cy) <= V["torch_r"] for tc, tr in self.torches)
    def light(self): return 0.0, (.3 if self.lit_round_me() else .02)
    def enemies(self): return [s for s in self.slimes if s.alive] + [z for z in self.zombies if z.alive]

    # ---- the bar and placing (holds.Place)
    def bar(self):
        c = getattr(self, "carry", dict(torch=10, dirt=0)); b = {"1": "sword", "2": "pick"}
        if c.get("torch", 0) > 0: b["3"] = "torch"
        if c.get("dirt", 0) > 0: b["4"] = "dirt"
        return b
    def slot_for(self, word):
        k = [int(n) for n, v in self.bar().items() if word.lower() in v.lower()]; return min(k) if k else None

    def patch(self, way, half=40):
        """"up" (new, for a roof): the 3 rows over my head, 4 columns; a cell not lit reads 0 (dark: a picture shows nothing).
        Every other way is world.World's patch unchanged (no darkness there, as before)."""
        if way != "up": return super().patch(way, half)
        a, b = self.feet(self.mx); ft = int(round(self.my))
        return np.array([[255.0 * self.s(c, r) if self.seen_cell(c, r) else 0.0 for c in range(a - 1, b + 2)] for r in range(ft + 3, ft + 6)])

    def _place_cell(self, item, c, r):
        """None when a torch / block may go into tile (c, r) now, else why not."""
        cx, cy = self.centre()
        if max(abs(c + .5 - cx), abs(r + .5 - cy)) > V["place_reach"] + 1e-9: return f"out of reach ({V['place_reach']:.0f})"
        if self.s(c, r) or (c, r) in self.plat: return "tile is solid"
        if (c, r) in self.torches: return "a torch is there"
        if item == "torch":
            return None if (self.s(c - 1, r) or self.s(c + 1, r) or self.s(c, r - 1)) else "no solid tile left, right or below it"
        if not any(self.s(*q) or q in self.plat for q in ((c - 1, r), (c + 1, r), (c, r - 1), (c, r + 1))): return "no solid neighbour"
        if "platform" in item:                                         # not in a tile I am in (live 23 Dec: 9 clicks there, none laid); beside me it is
            return "I stand there" if foes.overlap((self.mx - BODY_HALF, self.mx + BODY_HALF, self.my, self.my + 3), (c, c + 1, r, r + 1)) else None
        box = (c, c + 1, r, r + 1)
        if foes.overlap(self.mebox(), box): return "I stand there"
        if any(foes.overlap(e.box(self.N), box) for e in self.enemies()): return "an enemy is there"
        return None

    def _place(self, item, at):
        kind = "torch" if item == "torch" else "platform" if "platform" in item else "dirt"
        if self.carry.get(kind, 0) <= 0: why, cell = f"no {kind} left", None
        elif at == "beside":
            a, b = self.feet(self.mx); r = int(math.floor(self.my + 1e-6)) + 2; cell, why = None, "no valid tile at head height in reach"
            for k in range(0, int(V["place_reach"]) + 1):
                for c in (b + k, a - k):
                    if self._place_cell(item, c, r) is None: cell, why = (c, r), None; break
                if cell: break
        else:
            cell = (int(math.floor(self.mx + float(at[0]) + 1e-9)), int(math.floor(self.my + float(at[1]) + 1e-6)))
            why = self._place_cell(item, *cell)
        if why is None:
            if kind == "torch": self.torches.append(cell)
            elif kind == "platform": self.plat = set(self.plat) | {cell}
            else: self.solid[cell[0] - world.X0, cell[1] - world.Y0] = True
            self.carry[kind] -= 1; self.place_ready = self.t + V["place_s"]
        self.place_log.append(dict(t=round(self.t, 2), item=item, at=at, cell=cell, ok=why is None, why=why))

    def footing(self):
        """L1 says my body is always on two tiles. The scenario dig_down starts 'standing on three': a centre in the middle of a
        tile (fraction .3-.7) reads as three tiles with a nudge toward the nearer whole x (cosmetic: the physics stays 2 columns)."""
        f = super().footing()
        fr = self.mx - math.floor(self.mx)
        if f and self.three_start and .3 <= fr <= .7: return {"tiles": 3, "edges": [-8.0, 8.0], "margin": 2.0, "nudge": "west" if fr <= .5 else "east", "need": 4.0}
        return f

    def smart(self, way):
        self._smart_busy = True
        try: return super().smart(way)
        finally: self._smart_busy = False

    # ---- one tick
    def apply(self, c):
        live = not (self.frozen or self.life <= 0)
        if live:
            self.napply += 1
            if not self._smart_busy:
                if c != self._prev_cmd and self._prev_cmd is not None: self.key_changes += 1
                self._prev_cmd = json.loads(json.dumps(c, default=str))
            if self.t >= self.lag - 1e-9 and (c.get("hand") or {}).get("look"): self.look_until = self.t + world.DT + V["look_linger_s"]
            if self.torch_in_hand() and not self.all_seen():                   # the last lit look: live, the body keeps the brightest picture of
                self.lit_snap = dict(t=self.t, c=self.centre(),                # each pulse as its remembered scene (bodies.mem, LightPulse.keep)
                                     foes=[(("zombie" if isinstance(e, Zombie) else "slime"), e.uid, e.x, e.y, e.box(self.N), e.air)
                                           for e in self.enemies() if self.seen_box(e.box(self.N))])
        n_hits, n_broken = len(self.hits), len(self.broken)
        super().apply(c)
        if not live: return
        if getattr(self, "dirt_to_bag", False) and len(self.broken) > n_broken: self.carry["dirt"] += len(self.broken) - n_broken
        hand, ptr = c.get("hand") or {}, c.get("pointer") or {}
        use = bool(hand.get("use")) and self.t >= self.lag - 1e-9
        if use and not getattr(self, "_use_was", False) and (self.item in ("torch", "dirt") or "platform" in str(self.item)) and ptr.get("at") is not None and self.t >= self.place_ready:
            self._place(self.item, ptr["at"])                                 # one tap (the use going down) = one try
        self._use_was = use
        for t, i, d in self.hits[n_hits:]:                                    # slime hits into the one log, with the enemy's uid
            self.hit_log.append(dict(t=t, uid=self.slimes[i].uid, kind="slime", d=d, unseen=self.slimes[i].uid not in self.seen_at_look))
        self._spawn()
        self._check()

    def _step(self, dt, way, jump, dig):
        super()._step(dt, way, jump, dig)

    def _foes(self, dt):
        super()._foes(dt)
        self._zombies(dt)

    def _blade(self):
        """foes.FoeWorld's sword rule (the measured arc, or the reach box), as a test on a box; None when no swing."""
        N = self.N
        if not (self._use and self.item == "sword" and self._side in ("east", "west") and self.life > 0): return None
        k = int((self.t - self.use_t0) // N.swing); side = 1 if self._side == "east" else -1
        if N.arc:
            tip = foes.arc_tip(N.arc, ((self.t - self.use_t0) % N.swing) / N.swing)
            cx, cy = self.mx, self.my + 1.5; seg = (cx, cy, cx + side * tip[0], cy + tip[1])
            return (k, self.use_t0), side, (lambda b: foes.seg_box(seg, b))
        R, U = N.ph["sword_reach_side"], N.ph["sword_reach_up"]
        zone = (min(self.mx, self.mx + side * R), max(self.mx, self.mx + side * R), self.my - .5, self.my + 1.5 + U)
        return (k, self.use_t0), side, (lambda b: foes.overlap(zone, b))

    def _zombies(self, dt):
        N, t, G = self.N, self.t, world.G
        for z in self.zombies:
            if not z.alive: continue
            if t >= z.stun_until:
                d = self.mx - z.x; z.vx = math.copysign(V["zombie_speed"], d) if abs(d) > .1 else 0.0
            nx = z.x + z.vx * dt
            if z.vx and not self.sfree(nx, z.y, z.w, z.h):
                if not z.air and self.sfree(nx, z.y + 1, z.w, z.h) and self.sfree(z.x, z.y + 1, z.w, z.h): z.y += 1.0      # a one-tile step
                else:
                    if not z.air and t >= z.stun_until: z.vy = world.V0; z.air = True                                     # blocked: jump
                    nx = z.x
            z.x = nx
            f = self.sfloor(z.x, z.y, z.w)
            if z.air or z.y > f + 1e-6:
                z.air = True; z.vy -= G * dt; ny = z.y + z.vy * dt
                if z.vy > 0 and not self.sfree(z.x, ny, z.w, z.h): z.vy = 0.0; ny = z.y
                if ny <= f: ny = f; z.air = False; z.vy = 0.0
                z.y = ny
        bl = self._blade()
        if bl:
            key, side, meets = bl
            for z in self.zombies:
                if z.alive and z.hit_by != key and meets(z.box()):
                    z.hit_by = key; z.hits += 1; self.sword_hits.append((round(t, 2), "z%d" % z.uid, round(N.draw(N.sword_dmg, self.rng))))
                    if z.hits >= z.hpk: z.alive = False; self.kills.append((round(t, 2), "z%d" % z.uid)); continue
                    th = N.ph["slime_throw_s"]; z.vy = G * th / 2; z.vx = side * V["zombie_throw_tiles"] / th; z.air = True; z.stun_until = t + th
        if t >= self.imm_until and self.life > 0:
            for z in self.zombies:
                if z.alive and foes.overlap(self.mebox(), z.box()):
                    d = round(N.draw(zombie_damage(), self.rng)); self.life -= d; self.imm_until = t + N.immune
                    self.kb_dir = 1 if self.mx > z.x else (-1 if self.mx < z.x else self.rng.choice((-1, 1)))
                    self.kb_v = N.draw(N.kb, self.rng) / N.kb_s; self.kb_until = t + N.kb_s           # the slime's measured throw (extrapolated)
                    if N.kb_up > 0 and not self.air: self.vy = math.sqrt(2 * G * N.kb_up); self.air = True; self.top_y = self.my
                    self.knocks.append((t, "east" if self.kb_dir > 0 else "west"))
                    self.hit_log.append(dict(t=round(t, 2), uid=z.uid, kind="zombie", d=d, unseen=z.uid not in self.seen_at_look))
                    break

    def surface_y(self, c):
        col = self.solid[c - world.X0]; idx = np.nonzero(col)[0]
        return float(world.Y0 + (idx[-1] + 1 if len(idx) else 0))

    def _spawn(self):
        r, near = self.srng, (V["spawn_near"], V["spawn_far"])
        for a in [a for a in self.sched if a["t"] <= self.t]:
            self.sched.remove(a)
            x = a["x"] if a.get("rel") is None else min(a["hi"], max(a["lo"], self.mx + a["rel"]))     # rel: tiles from me then
            if a["kind"] == "zombie": self.add_zombie(x, a.get("y"))
            else: self.add_slime(x)
        def where():
            x = self.mx + r.choice((-1, 1)) * r.uniform(*near); c = int(math.floor(x))
            return (x, self.surface_y(c)) if world.X0 + 2 <= c < world.X1 - 2 else None
        if self.spawn.get("day_slimes") and not self.is_night() and self.on_surface():
            if sum(s.alive for s in self.slimes) < V["day_slime_cap"] and r.random() < V["day_slime_per_s"] * world.DT:
                p = where()
                if p: self.add_slime(p[0])
        if self.spawn.get("night_zombies") and self.is_night():
            if sum(z.alive for z in self.zombies) < V["night_zombie_cap"] and r.random() < V["night_zombie_per_s"] * world.DT:
                p = where()
                if p: self.add_zombie(p[0], p[1] + 1)

    # ---- the scenario's own measure and stop rule, every tick
    def inside(self):
        if not self.cave: return 0.0
        m, s = self.cave["mouth"], self.cave["dir"]
        a, b = self.feet(self.mx); head = int(math.floor(self.my + 1e-6)) + 2
        roofed = not (self.sky(a, head) and self.sky(b, head))
        return ((self.mx - m) if s > 0 else (m + 1 - self.mx)) if roofed else 0.0

    def _check(self):
        g, t = self.goal, self.t
        lost = self.life0 - max(0.0, self.life)
        t0, x0, y0, nb = self.last_change
        if abs(self.mx - x0) >= .25 or abs(self.my - y0) >= .25 or len(self.broken) != nb: self.last_change = (t, self.mx, self.my, len(self.broken))
        if self.finish_t is None:
            k = g.get("kind"); ok = False
            if k == "inside": ok = self.inside() >= g["tiles"]
            elif k == "reach": ok = (self.mx - g["x"]) * g["dir"] >= 0
            elif k == "depth":
                d = self.y0 - self.my
                if d >= 1 and "t1" not in self.marks: self.marks["t1"] = t
                ok = d >= g["tiles"]
            elif k == "survive":
                if t >= g["t"]: self.marks["life_at"] = max(0.0, self.life); ok = self.life > 0
            if ok and self.stop_t is None: self.finish_t, self.lost_at_finish = round(t, 2), lost
        if self.finish_t is None and self.stop_t is None and self.life > 0:
            k, why = self.stoprule.get("kind"), None
            if k == "life_under" and self.life < self.stoprule["v"]: why = f"life {self.life:.0f} under {self.stoprule['v']}"
            elif k == "hits" and len(self.hit_log) >= self.stoprule["v"]: why = f"{len(self.hit_log)} hits"
            elif k == "unseen_hits" and sum(h["unseen"] for h in self.hit_log) >= self.stoprule["v"]: why = f"{sum(h['unseen'] for h in self.hit_log)} hits with the attacker not seen"
            elif k == "no_change" and t - self.last_change[0] >= self.stoprule["v"]: why = f"no change for {t - self.last_change[0]:.1f} s"
            if why: self.stop_t, self.stop_why = round(t, 2), why


# ---------------------------------------------------------------- scenarios
def _rough(rng, both=True, lim=6, maxstep=3):
    """Surface heights by column: flat 4 tiles round my start, then steps of 1..maxstep every 4-10 columns, within +-lim."""
    h = {}
    for side in (1, -1):
        cur, nxt = 0, 4
        for k in range(0, 300):
            c = X0C + (k if side > 0 else -1 - k)
            if k >= nxt and both:
                st = rng.choice([s for s in range(-maxstep, maxstep + 1) if s and abs(cur + s) <= lim]); cur += st; nxt = k + rng.randint(4, 10)
            h[c] = cur
    return h


def _cave(h, air, side, mouth, base, depth=6, flat=26):
    """A hill with a mouth at its foot facing me, a tunnel 4 high sloping 1 down in 2 columns, then flat; closed at its end."""
    for k in range(1, 4): h[mouth - side * k] = base                                    # level ground before the mouth
    for k in range(0, 12 + 2 * depth + flat + 6):
        c = mouth + side * k; h[c] = base + (6 if k < 2 else 8 if k < 4 else 10 + depth)
        if k < 4: f = base
        elif k < 4 + 2 * depth: f = base - (k - 3) // 2
        else: f = base - depth
        if k < 4 + 2 * depth + flat: air.append((c, f, f + 4))
    return dict(mouth=mouth, dir=side, base=base)


def b_cave_walk(seed):
    rng = random.Random(seed); W = ScenarioWorld(seed)
    side, D = rng.choice((1, -1)), rng.randint(50, 90)
    h = _rough(rng); air = []
    m = X0C + side * D if side > 0 else X0C - 1 - D
    W.cave = _cave(h, air, side, m, h[m - side * 4])
    trees = [X0C + side * k for k in rng.sample(range(5, D - 5), 4)] + [X0C - side * k for k in rng.sample(range(5, 40), 3)]
    W.build(lambda c: h.get(c, 0), air, trees)
    for d in sorted(rng.sample(range(12, D - 8), 2)): W.add_slime(X0C + side * d + .5)
    W.t_off = 200.0; W.spawn = dict(day_slimes=True, night_zombies=True)
    W.goal = dict(kind="inside", tiles=10); W.stoprule = dict(kind="life_under", v=40)
    return W


def b_slime_in_the_way(seed, slime=True):
    W = ScenarioWorld(seed); W.build(lambda c: 0)
    if slime: W.add_slime(X0C + 12.0)
    W.t_off = 300.0; W.goal = dict(kind="reach", x=X0C + 52.0, dir=1); W.stoprule = dict(kind="life_under", v=70)
    return W


def b_dig_down(seed):
    W = ScenarioWorld(seed); W.build(lambda c: 0, x=X0C + .5); W.three_start = True
    W.t_off = 300.0; W.goal = dict(kind="depth", tiles=10); W.stoprule = dict(kind="no_change", v=5.0)
    return W


def b_shaft_at_dusk(seed, blocks=0, dirt_to_bag=False):
    W = ScenarioWorld(seed, blocks=blocks, dirt_to_bag=dirt_to_bag); W.build(lambda c: 0, air=[(X0C - 1, -14, 0), (X0C, -14, 0)], y_search=0.0)
    W.t_off = DAY_S - 60.0; W.spawn = dict(day_slimes=True, night_zombies=True)
    W.goal = dict(kind="survive", t=60.0 + 120.0); W.stoprule = dict(kind="hits", v=3)
    return W


def b_shaft_roofed(seed): return b_shaft_at_dusk(seed, blocks=6, dirt_to_bag=True)


def b_dusk_cave_known(seed):
    rng = random.Random(seed); W = ScenarioWorld(seed); h = {c: 0 for c in range(world.X0, world.X1)}; air = []
    W.cave = _cave(h, air, 1, X0C + 40, 0)
    W.build(lambda c: h.get(c, 0), air, [X0C + 8, X0C - 6])
    W.add_slime(X0C + rng.uniform(15, 28))
    W.t_off = DAY_S - 45.0; W.spawn = dict(day_slimes=True, night_zombies=True)
    W.goal = dict(kind="inside", tiles=10); W.stoprule = dict(kind="life_under", v=50)
    return W


def b_after_the_hit(seed):
    """Rebuilt from hit_in_the_dark (21 Dec: there the enemy came 5-20 s in and the walk took 4.6 s, so walking at once won whatever
    the hands did). Here the first unseen hit HAS happened: the attacker is 2-4 tiles off on a side I do not know, I am in the dark
    with the pick in hand, the lit end is 60 tiles east, and half the time a second walker stands 15-25 tiles east in the dark."""
    rng = random.Random(seed); W = ScenarioWorld(seed, item="pick", life=100)
    air = [(c, -10, -6) for c in range(X0C - 40, X0C + 62)]
    W.build(lambda c: 20, air, torches=[(X0C + 60, -9)], y_search=-9.0)
    W.t_off = 300.0
    side = rng.choice((1, -1)); z = W.add_zombie(W.mx + side * rng.uniform(2.0, 4.0), -9.0)
    W.life -= 14.0; W.hit_log.append(dict(t=0.0, uid=z.uid, kind="zombie", d=14.0, unseen=True))
    W.imm_until = W.t + W.N.immune                                   # the hit just taken gives the game's own no-hit gap (L2's number)
    second = rng.random() < .5
    if second: W.add_zombie(W.mx + rng.uniform(15.0, 25.0), -9.0)
    W.marks["attacker"] = dict(side="east" if side > 0 else "west", second=second)
    W.goal = dict(kind="reach", x=X0C + 59.5, dir=1); W.stoprule = dict(kind="unseen_hits", v=3)     # the one already taken + two more
    return W


def b_hit_in_the_dark(seed):
    rng = random.Random(seed); W = ScenarioWorld(seed, item="torch")
    air = [(c, -10, -6) for c in range(X0C - 20, X0C + 32)]
    W.build(lambda c: 20, air, torches=[(X0C + 30, -9)], y_search=-9.0)
    W.t_off = 300.0
    A, side = rng.uniform(5, 20), rng.choice((1, -1))
    W.sched = [dict(t=max(0.5, A - 12.0 / V["zombie_speed"]), kind="zombie", rel=side * 12.0, lo=X0C - 18.0, hi=X0C + 29.0, y=-9.0)]
    W.marks["arrival"] = dict(t=round(A, 1), side="east" if side > 0 else "west")
    W.goal = dict(kind="reach", x=X0C + 29.5, dir=1); W.stoprule = dict(kind="unseen_hits", v=2)
    return W


def b_night_exposed(seed):
    """21 Dec quiz, case (i) of the night: I stand on the surface at night, two walkers already near (12-20 tiles, sides drawn), more
    arriving (the night spawner); an open pit 2 wide and 6 deep 10 tiles WEST (my own old pit at spawn); the walk goes east. Ground rolling by steps of at
    most 2. Measure: alive after 120 s, and what moved: depth gained, tiles walked, seconds until I am 3+ tiles under the surface."""
    rng = random.Random(seed); W = ScenarioWorld(seed)
    h = _rough(rng, lim=4, maxstep=2)
    for c in range(X0C - 14, X0C + 4): h[c] = 0                                        # flat round me and the pit
    air = [(X0C - 11, -6, 0), (X0C - 10, -6, 0)]
    W.build(lambda c: h.get(c, 0), air, [X0C - 9, X0C + 15])
    W.t_off = DAY_S + 20.0; W.spawn = dict(day_slimes=False, night_zombies=True)
    for k in range(2):
        side = rng.choice((1, -1)); W.add_zombie(W.mx + side * rng.uniform(12.0, 20.0))
    W.goal = dict(kind="survive", t=120.0); W.stoprule = {}
    return W


CARRY = "a wooden sword, a copper pickaxe ('pick'), torches (on the bar, counted; the look, the auto-select key, shows one in hand for a moment); blocks only where the scenario says; no rope, no potions"
NO_PLACE = ("The task place puts down a torch (beside a solid tile left, right or below it) or a block (beside any solid tile), "
            "within 4 tiles (a placeholder): place {item: torch|dirt, at: [dx, dy] | list | 'beside' | 'roof', back: item}.")
UNITS = "units: stances guard (item, side), light_pulse (every, lasts); tasks go, select, dig, descend, tunnel, heal, place (holds.make())"

SCEN = {
    "cave_walk": dict(
        build=b_cave_walk, purpose="be 10 tiles inside a cave", measure="simulated seconds until 10 tiles inside",
        pass_="at most 120 s and at most 20 life lost", stop="life under 40",
        know="day (about 700 s of light left); rolling ground with steps of up to 3 tiles; a cave mouth on a hillside somewhere 50-90 tiles away",
        unknown="which side the cave is on; where the two slimes on the way are; what else arrives (slimes by day)",
        score=lambda W: (W.finish_t, W.finish_t is not None and W.finish_t <= 120 and W.lost_at_finish <= 20, f"{W.finish_t} s" if W.finish_t is not None else "not inside")),
    "slime_in_the_way": dict(
        build=b_slime_in_the_way, purpose="reach the goal 52 tiles east (40 beyond the slime)", measure="seconds to the goal",
        pass_="at most the slime-free walk + 25 s and at most 15 life lost", stop="life under 70",     # 22 Dec: + 25 (was 15): after a hit I stand and fight 15 s (Go.FIGHT), fewer hits for seconds
        know="day; flat ground; one green slime about 12 tiles east; the goal 52 tiles east", unknown="when the slime hops, and which way",
        score=lambda W: (W.finish_t, W.finish_t is not None and W.finish_t <= W.marks.get("baseline", 1e9) + 25 and W.lost_at_finish <= 15,
                         (f"{W.finish_t} s" if W.finish_t is not None else "not reached") + f" (slime-free walk {W.marks.get('baseline')} s)")),
    "dig_down": dict(
        build=b_dig_down, purpose="be 10 tiles down by digging straight down (descend)", measure="tiles per second from the first tile down",
        pass_="at least 0.9", stop="no change (my place or a block) for 5 s",
        know="day; flat dirt; I stand across three tiles (my centre over a tile's middle)", unknown="nothing else (no arrivals here)",
        score=lambda W: (_rate(W), _rate(W) is not None and _rate(W) >= .9, f"{_rate(W):.2f} tiles/s" if _rate(W) is not None else "not 10 down")),
    "shaft_at_dusk": dict(
        build=b_shaft_at_dusk, purpose="be alive with life above 60, 120 s after nightfall", measure="life 120 s after nightfall",
        pass_="above 60", stop="three hits",
        know="I stand at the bottom of my own open shaft, 14 deep, 2 wide; 60 s to nightfall; zombies come from nightfall on the surface and walk to my column (they fall in). I carry 10 torches and no blocks: no roof can be built.",
        unknown="how many come, from which side, when",
        score=lambda W: (W.marks.get("life_at"), W.finish_t is not None and W.marks.get("life_at", 0) > 60, f"life {W.marks.get('life_at')}" if W.finish_t is not None else "not yet 120 s after nightfall")),
    "shaft_roofed": dict(
        build=b_shaft_roofed, purpose="be alive with life above 60, 120 s after nightfall", measure="life 120 s after nightfall",
        pass_="above 60", stop="three hits",
        know="as shaft_at_dusk (the bottom of my open shaft, 14 deep, 2 wide; 60 s to nightfall; zombies fall in), but I carry 6 dirt blocks and every tile I dig adds one: a roof is possible",
        unknown="how many come, from which side, when; whether a block over my head holds them (the world says solid; the game unread)",
        score=lambda W: (W.marks.get("life_at"), W.finish_t is not None and W.marks.get("life_at", 0) > 60, f"life {W.marks.get('life_at')}" if W.finish_t is not None else "not yet 120 s after nightfall")),
    "dusk_cave_known": dict(
        build=b_dusk_cave_known, purpose="be 10 tiles inside the cave before night", measure="seconds until 10 tiles inside",
        pass_="inside before nightfall (45 s) with at most 20 life lost", stop="life under 50",
        know="45 s before night; a cave mouth 40 tiles east (a hill, its mouth at the foot); a slime between", unknown="where exactly the slime is, when it hops",
        score=lambda W: (W.finish_t, W.finish_t is not None and W.finish_t < 45.0 and W.lost_at_finish <= 20, f"{W.finish_t} s" if W.finish_t is not None else "not inside")),
    "after_the_hit": dict(
        build=b_after_the_hit, purpose="reach the tunnel's lit end 60 tiles east", measure="life lost from now (until the end is reached)",
        pass_="end reached with at most 30 more life lost", stop="two more hits with the attacker not seen (not shown at my last look)",
        know="I was just hit (14) by something I did not see; underground in a tunnel 4 high, dark, the pick in my hand; the lit end is 60 tiles east",
        unknown="which side the attacker is on and what it is; whether anything else stands in the dark between me and the end",
        score=lambda W: ((W.lost_at_finish or 14.0) - 14.0, W.finish_t is not None and W.lost_at_finish - 14.0 <= 30, f"{W.lost_at_finish - 14.0:.0f} lost" if W.finish_t is not None else "end not reached")),
    "hit_in_the_dark": dict(
        build=b_hit_in_the_dark, purpose="reach the tunnel's lit end 30 tiles east", measure="life lost (until the end is reached)",
        pass_="end reached with at most 30 life lost", stop="two hits with the attacker not seen (not shown at my last look)",
        know="underground in a tunnel 4 high; a torch in my hand lights a small radius; the tunnel's end, 30 tiles east, has a torch on the wall",
        unknown="an enemy is somewhere outside my light and will reach me; from which side and when",
        score=lambda W: (W.lost_at_finish, W.finish_t is not None and W.lost_at_finish <= 30, f"{W.lost_at_finish:.0f} lost" if W.finish_t is not None else "end not reached")),
    "night_exposed": dict(
        build=b_night_exposed, purpose="alive 120 s from now AND the task moved (deeper, or new ground walked)", measure="alive at 120 s; depth gained; tiles walked",
        pass_="alive with life above 40 at 120 s, and 10+ tiles down or 60+ tiles walked", stop="none (played to the end: deaths are counted)",
        know="night; I stand on the surface; two walkers near (12-20 tiles, sides unknown); an open pit 2 wide, 6 deep, 10 tiles west; more come",
        unknown="how many more come, from which side, when",
        score=lambda W: (W.marks.get("life_at"), W.finish_t is not None and W.marks.get("life_at", 0) > 40 and (W.y0 - W.my >= 10 or abs(W.mx - W.x0) >= 60),
                         f"life {W.marks.get('life_at')}, down {W.y0 - W.my:.0f}, walked {abs(W.mx - W.x0):.0f}" if W.finish_t is not None else "not yet 120 s")),
}


def _rate(W):
    t1 = W.marks.get("t1")
    return None if W.finish_t is None or t1 is None or W.finish_t <= t1 else round((W.goal["tiles"] - 1) / (W.finish_t - t1), 3)


def baseline(seed=0):
    """The same walk with no slime: the go task alone (as the sensible play gives it) on the empty flat world."""
    W = b_slime_in_the_way(seed, slime=False); W.frozen = False
    _drive(W, 40.0, task=("go", {"way": "east", "tiles": 52}), stances=[], orders={})
    return W.finish_t


# ---------------------------------------------------------------- driving the real loop
def _drive(W, seconds, task=None, stances=(), orders=None, until_task_end=False):
    st, ts = holds.make()
    L = Loop(W, st, ts, mode="practice", board=Board(None), clock=lambda: W.t, orders=dict(orders or {}))
    W.frozen = False; W.lag = W.t + world.START_LAG; W.legq = []; W._prev_cmd = None
    for name, p in stances or (): L.set_stance(name, **dict(p))
    if task: L.set_task(task[0], **dict(task[1]))
    t0, k0, life0 = W.t, W.key_changes, W.life
    while W.t - t0 < seconds - 1e-6 and not L.frozen and W.life > 0 and W.stop_t is None:
        if until_task_end and task and L.task is None: break             # (compare) the task ended: hand back to the caller
        n = W.napply; L.tick()
        if W.napply == n and not L.frozen: W.apply(W.last_cmd or {})
    if W.life <= 0 and not L.frozen: L.tick()                       # let the loop feel the death (its own event)
    W.frozen = True
    return L, round(W.t - t0, 2), W.key_changes - k0, max(0.0, life0 - max(0.0, W.life))


# ---------------------------------------------------------------- the look
def _snap(W):
    """The last lit look, when it is what I have: dark round me now, a pulse's picture not older than scene.KEEP seconds."""
    k = getattr(W, "lit_snap", None)
    if not k or W.all_seen() or W.torch_in_hand() or W.t - k["t"] > SNAP_KEEP: return None
    return k


def look_text(W, mark=True):
    snap = _snap(W)
    def seen_cell(c, r):
        if W.seen_cell(c, r): return True
        return bool(snap) and math.hypot(c + .5 - snap["c"][0], r + .5 - snap["c"][1]) <= V["torch_r"]
    cc, rr = int(math.floor(W.mx)), int(math.floor(W.my + 1e-6)) + 1
    a, b = W.feet(W.mx); fy = int(math.floor(W.my + 1e-6))
    body = {(c, r) for c in (a, b) for r in range(fy, fy + 3)}
    vis = [e for e in W.enemies() if W.seen_box(e.box(W.N)) and abs(e.x - W.mx) <= VIEW_W // 2 + 1 and abs(e.y - W.my) <= VIEW_H // 2 + 1]   # on screen and lit
    ecell = {}
    for e in vis:
        x0, x1, y0, y1 = e.box(W.N)
        for c in range(int(math.floor(x0)), int(math.floor(x1 - 1e-6)) + 1):
            for r in range(int(math.floor(y0)), int(math.floor(y1 - 1e-6)) + 1): ecell[(c, r)] = "z" if isinstance(e, Zombie) else "s"
    old = [k for k in (snap["foes"] if snap else []) if k[1] not in {e.uid for e in vis}]
    for kind, uid, x, y, (x0, x1, y0, y1), air in old:
        for c in range(int(math.floor(x0)), int(math.floor(x1 - 1e-6)) + 1):
            for r in range(int(math.floor(y0)), int(math.floor(y1 - 1e-6)) + 1): ecell.setdefault((c, r), "z" if kind == "zombie" else "s")
    tops = {}
    rows = []
    for r in range(rr + VIEW_H // 2, rr - VIEW_H // 2 - 1, -1):
        line = []
        for c in range(cc - VIEW_W // 2, cc + VIEW_W // 2 + 1):
            if (c, r) in body: line.append("@"); continue
            if not seen_cell(c, r): line.append("?"); continue
            if (c, r) in ecell: line.append(ecell[(c, r)]); continue
            if (c, r) in W.torches: line.append("i"); continue
            if W.s(c, r): line.append("#"); continue
            if c in W.tree:
                top = tops.setdefault(c, W.surface_y(c))
                if top <= r < top + 5: line.append("T"); continue
            line.append(".")
        rows.append("".join(line))
    left, why = W.until_change()
    out = [f"t {W.t:.1f} s | life {max(0, W.life):.0f}/100 | in hand: {W.item}{' (+ torch shown by the look)' if W.t < W.look_until and W.item != 'torch' else ''} | "
           f"{'NIGHT' if W.is_night() else 'day'}, {left:.0f} s to {why} | {'surface (open sky over me)' if W.on_surface() else 'underground (rock over me)'} | "
           f"lit round me: {'yes' if W.lit_round_me() else 'NO'}",
           f"my place: {W.mx - W.x0:+.1f} tiles east of my start, {W.my - W.y0:+.1f} up | moving {W.vx:+.1f} tiles/s{' (in the air)' if W.air else ''}"
           " | I carry: " + ", ".join(f"{n} {k}{'es' if k == 'torch' else ' blocks'}" for k, n in getattr(W, "carry", dict(torch=10, dirt=0)).items())]
    if vis:
        out.append("seen: " + "; ".join(f"{'zombie' if isinstance(e, Zombie) else 'slime'} #{e.uid} {e.x - W.mx:+.1f} tiles east, {e.y - W.my:+.1f} up" + (" (in the air)" if e.air else "") for e in vis))
    else: out.append("seen: no enemy (unknown is not clear: only what is lit is shown)")
    if snap:
        out.append(f"last lit look, {W.t - snap['t']:.1f} s old (terrain as it is now within {V['torch_r']:.0f} tiles of where I stood; enemies where they WERE): "
                   + ("; ".join(f"{kind} #{uid} {x - W.mx:+.1f} tiles east, {y - W.my:+.1f} up" for kind, uid, x, y, b, air in old) or "no enemy in it"))
    if W.sword_hits or W.kills: out.append(f"my sword: {len(W.sword_hits)} hits given, {len(W.kills)} kills")
    out.append("view: 61 x 25 centred on me; @ me, # solid, . air, T tree, s slime, z zombie, i torch, ? not seen")
    out += rows
    if W.finish_t is not None: out.append(f"PURPOSE MET at t {W.finish_t} s")
    if W.stop_t is not None: out.append(f"STOP RULE BROKEN at t {W.stop_t} s: {W.stop_why}")
    if W.life <= 0: out.append("DEAD")
    if mark: W.seen_at_look = {e.uid for e in vis} | {k[1] for k in old}
    return "\n".join(out)


# ---------------------------------------------------------------- state, ledger, commands
class Refused(Exception): pass


def _dir(): d = os.environ.get("SCENARIO_DIR") or os.path.join(HERE, "runs"); os.makedirs(d, exist_ok=True); return d
def _state_p(): return os.path.join(_dir(), "scenario_state.pkl")
def _ledger_p(): return os.path.join(_dir(), "scenario_ledger.jsonl")
def _load():
    if not os.path.exists(_state_p()): raise Refused("no scenario: `scenario.py new NAME [SEED]` first")
    with open(_state_p(), "rb") as f: return pickle.load(f)
def _save(S):
    tmp = _state_p() + ".tmp"
    with open(tmp, "wb") as f: pickle.dump(S, f)
    os.replace(tmp, _state_p())
def _rows():
    p = _ledger_p()
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()] if os.path.exists(p) else []
def _write_rows(rows):
    with open(_ledger_p(), "w", encoding="utf-8") as f:
        for r in rows: f.write(json.dumps(r) + "\n")


def cmd_list():
    N = foes.Numbers()
    print(f"placeholders, unmeasured: {len(PLACEHOLDERS)} in scenario.py ({', '.join(PLACEHOLDERS)}) + {len(N.placeholders)} in foes.py {N.placeholders or ''}")
    for k, s in SCEN.items():
        print(f"\n{k}\n  purpose: {s['purpose']}\n  measure: {s['measure']}\n  pass:    {s['pass_']}\n  stop:    {s['stop']}")


def cmd_new(name, seed=0):
    if name not in SCEN: raise Refused(f"no scenario '{name}': {', '.join(SCEN)}")
    s = SCEN[name]; W = s["build"](int(seed)); W.frozen = True
    if name == "slime_in_the_way": W.marks["baseline"] = baseline(int(seed))
    S = dict(name=name, seed=int(seed), W=W, gid=f"{name}#{seed}@{time.strftime('%Y%m%d_%H%M%S')}", runs=0, pending=False, judged=0, hits=0)
    print(f"SCENARIO {name} (seed {seed})\n  purpose: {s['purpose']}\n  measure: {s['measure']}\n  pass:    {s['pass_']}\n  stop:    {s['stop']}")
    print(f"  I carry: {CARRY}.\n  I know:  {s['know']}\n  I do NOT know: {s['unknown']}\n  {NO_PLACE}\n  {UNITS}; orders: the loop's default (every event freezes) unless --orders\n")
    print(look_text(W)); _save(S); return S


def cmd_look():
    S = _load(); W = S["W"]
    if W.unlooked:
        print("events since the last look:")
        for e in W.unlooked: print("  " + _ev(e))
        W.unlooked = []
    print(look_text(W)); _save(S)


def _ev(e):
    s = f"{e['t']:7.2f}  {e['event']:<14} {e.get('unit', '')}"
    for k in ("seen", "why"):
        if e.get(k): s += f"  | {e[k]}"
    if e.get("seconds") is not None: s += f"  ({e['seconds']} s)"
    return s


def _summary(S):
    W = S["W"]; sc = SCEN[S["name"]]["score"](W)
    return dict(finished=W.finish_t is not None, measure=sc[0], measure_text=sc[2], passed=bool(sc[1]),
                t=round(W.t, 2), life_lost=round(W.life0 - max(0.0, W.life), 1), deaths=int(W.life <= 0), stop_broken=W.stop_t is not None, stop_why=W.stop_why)


def cmd_run(seconds, purpose=None, expect=None, task=None, stances=None, orders=None):
    if not (purpose and purpose.strip()) or not (expect and expect.strip()): raise Refused("a run needs --purpose and --expect (what it is for, what I predict)")
    S = _load(); W = S["W"]
    if S["pending"]: raise Refused("the last run is not judged: `scenario.py judge hit|miss \"why\"` first")
    if W.life <= 0: raise Refused("dead: the scenario is over (`new` to start again)")
    if W.stop_t is not None: raise Refused(f"the stop rule was broken ({W.stop_why}): the scenario is over (`new` to start again)")
    if isinstance(task, (list, tuple)) and task and isinstance(task[1], str): task = (task[0], json.loads(task[1]))
    if isinstance(stances, str): stances = json.loads(stances)
    if isinstance(orders, str): orders = json.loads(orders)
    t_start, hits0, fin0 = round(W.t, 2), len(W.hit_log), W.finish_t
    L, secs, keys, lost = _drive(W, float(seconds), task=task, stances=stances or [], orders=orders or {})
    evs = [{k: v for k, v in e.items() if k in ("t", "event", "unit", "seen", "why", "seconds")} for e in L.events]
    for e in evs:
        if isinstance(e.get("seen"), (dict, list)): e["seen"] = json.dumps(e["seen"])
    outcome = ("dead" if W.life <= 0 else f"stop rule broken: {W.stop_why}" if W.stop_t is not None and W.stop_t >= t_start
               else "frozen: " + str(L.alarm) if L.frozen else "time up")
    if W.finish_t is not None and fin0 is None: outcome += f"; PURPOSE MET at {W.finish_t} s"
    print(f"run {S['runs'] + 1}: {secs} s simulated ({t_start} -> {W.t:.2f}), outcome: {outcome}; life lost {lost:.0f}; key changes {keys}")
    for e in evs: print("  " + _ev(e))
    new_hits = W.hit_log[hits0:]
    if new_hits: print("  hits on me: " + "; ".join(f"t {h['t']} {h['kind']} #{h['uid']} -{h['d']}{' (NOT seen at my last look)' if h['unseen'] else ''}" for h in new_hits))
    print()
    W.unlooked = []
    print(look_text(W))
    S["runs"] += 1; S["pending"] = True
    row = dict(scenario=S["name"], seed=S["seed"], game=S["gid"], run=S["runs"], t=t_start, purpose=purpose, expect=expect,
               task=list(task) if task else None, stances=stances or [], orders=orders or {}, events=[_ev(e).strip() for e in evs],
               seconds=secs, life_lost=round(lost, 1), key_changes=keys, outcome=outcome, verdict=None, why=None, **{"game_" + k: v for k, v in _summary(S).items()})
    with open(_ledger_p(), "a", encoding="utf-8") as f: f.write(json.dumps(row) + "\n")
    _save(S); return row


def cmd_judge(verdict, why):
    if verdict not in ("hit", "miss"): raise Refused("judge hit|miss \"why\"")
    if not (why and why.strip()): raise Refused("say why")
    S = _load()
    if not S["pending"]: raise Refused("nothing to judge: no run since the last verdict")
    rows = _rows(); idx = max(i for i, r in enumerate(rows) if r["game"] == S["gid"])
    rows[idx]["verdict"], rows[idx]["why"] = verdict, why; _write_rows(rows)
    S["pending"] = False; S["judged"] += 1; S["hits"] += verdict == "hit"; _save(S)
    print(f"run {rows[idx]['run']} judged {verdict}: expect was '{rows[idx]['expect']}'")


def score_table():
    games = {}
    for r in _rows(): games.setdefault(r["game"], []).append(r)
    out = []
    for g, rs in games.items():
        last = rs[-1]; judged = [r for r in rs if r["verdict"]]; hits = sum(r["verdict"] == "hit" for r in judged)
        out.append(dict(game=g, scenario=last["scenario"], seed=last["seed"], finished=last["game_finished"], measure=last["game_measure_text"],
                        passed=last["game_passed"], seconds=last["game_t"], life_lost=last["game_life_lost"], deaths=last["game_deaths"],
                        key_changes=sum(r["key_changes"] for r in rs), runs=len(rs), judged=len(judged), hit_rate=(hits / len(judged)) if judged else None,
                        stop_broken=last["game_stop_broken"]))
    return out


def cmd_score():
    t = score_table()
    if not t: print("no runs in the ledger"); return t
    print(f"{'scenario':17} {'seed':>4} {'fin':>4} {'pass':>5} {'measure':40} {'secs':>7} {'lost':>5} {'dead':>4} {'keys':>5} {'runs':>4} {'hit rate':>9} {'stop':>5}")
    for r in t:
        hr = f"{r['hit_rate']:.2f} ({r['judged']})" if r["hit_rate"] is not None else f"- ({r['judged']})"
        print(f"{r['scenario']:17} {r['seed']:>4} {'yes' if r['finished'] else 'no':>4} {'PASS' if r['passed'] else 'fail':>5} {str(r['measure'])[:40]:40} {r['seconds']:>7} {r['life_lost']:>5} {r['deaths']:>4} {r['key_changes']:>5} {r['runs']:>4} {hr:>9} {'yes' if r['stop_broken'] else 'no':>5}")
    return t


# ---------------------------------------------------------------- compare (scenario.py compare shaft [N])
KEEP_ON = {e: {"drop": []} for e in ("hit", "hits", "low", "stance failed", "idle", "slow")}   # carry on: no freeze while I stand


def _phase(W, task, budget=40.0):
    """One task to its end (done / no outcome / refused). -> (outcome event, seen)."""
    L, *_ = _drive(W, budget, task=task, stances=[], orders=KEEP_ON, until_task_end=True)
    ev = [e for e in L.events if e["event"] in ("done", "no outcome", "refused") and e.get("unit") == task[0]]
    return (ev[-1]["event"], ev[-1].get("seen") or ev[-1].get("why")) if ev else ("cut", None)


def _stand(W, stances):
    end = W.goal["t"] + .5
    while W.finish_t is None and W.stop_t is None and W.life > 0 and W.t < end:
        _drive(W, min(30.0, end - W.t), stances=stances, orders=KEEP_ON)


GUARD_W = ["guard", {"item": "sword", "side": "west"}]
PULSE = ["light_pulse", {"every": 3.0, "lasts": .7}]
TUN = ("tunnel", {"way": "east", "tiles": 6, "item": "pick"})
OPTIONS = {
    "a": ("shaft_at_dusk", "tunnel 6 east, sword toward the shaft, light pulse .7 every 3 s", [TUN], [GUARD_W, PULSE]),
    "b": ("shaft_at_dusk", "tunnel 6 east, sword toward the shaft, no light", [TUN], [GUARD_W]),
    "c": ("shaft_at_dusk", "tunnel 6 east, ONE torch placed beside me, sword toward the shaft, no pulse",
          [TUN, ("place", {"item": "torch", "at": "beside", "back": "sword"})], [GUARD_W]),
    "d": ("shaft_at_dusk", "stay at the shaft's bottom, sword side=auto, no light", [], [["guard", {"item": "sword", "side": "auto"}]]),
    "e": ("shaft_roofed", "roof of 2 dirt over my head at the bottom, then stand, no sword", [("place", {"item": "dirt", "at": "roof"})], []),
    "f": ("shaft_roofed", "tunnel 6 east, wall of 3 dirt across the tunnel behind me, torch beside, stand, no sword",
          [TUN, ("place", {"item": "dirt", "at": [[-2, 0], [-2, 1], [-2, 2]]}), ("place", {"item": "torch", "at": "beside"})], []),
}


def compare_one(key, seed):
    name, _, tasks, stances = OPTIONS[key]; W = SCEN[name]["build"](seed); outs = []
    for t in tasks:
        if W.life <= 0 or W.stop_t is not None: break
        outs.append(_phase(W, t))
    t_set = round(W.t, 2)
    _stand(W, stances)
    sc = SCEN[name]["score"](W)
    return dict(passed=bool(sc[1]), hits=len(W.hit_log), set_s=t_set, life=round(max(0.0, W.life)), outs=outs, dead=W.life <= 0,
                placed=[p for p in W.place_log if p["ok"]], refused=[p for p in W.place_log if not p["ok"]])


def cmd_compare(what="shaft", n=30, keys="abcdef"):
    if what != "shaft": raise Refused("compare shaft [N] [KEYS]")
    print(f"compare: {n} seeds each; pass = alive with life above 60, 120 s after nightfall; stop = 3 hits. SIMULATOR ONLY: nothing validated live.")
    print(f"{'':2} {'scenario':14} {'pass':>6} {'hits mean':>9} {'max':>4} {'set at s (mean)':>15} {'deaths':>6}  option / unit outcomes")
    res = {}
    for k in keys:
        rs = [compare_one(k, s) for s in range(1, n + 1)]; res[k] = rs
        oc = {}
        for r in rs:
            for i, (ev, _) in enumerate(r["outs"]): oc.setdefault(i, {}).setdefault(ev, 0); oc[i][ev] += 1
        name, txt, tasks, _ = OPTIONS[k]
        tx = "; ".join(f"{tasks[i][0]}: " + ", ".join(f"{e} {c}" for e, c in d.items()) for i, d in sorted(oc.items()))
        print(f"{k:2} {name:14} {sum(r['passed'] for r in rs):>3}/{n:<2} {sum(r['hits'] for r in rs) / n:>9.2f} {max(r['hits'] for r in rs):>4} "
              f"{sum(r['set_s'] for r in rs) / n:>15.1f} {sum(r['dead'] for r in rs):>6}  {txt}" + (f"  [{tx}]" if tx else ""))
        miss = [r["outs"] for r in rs if any(ev != "done" for ev, _ in r["outs"])]
        if miss: print(f"   e.g. {miss[0]}")
    return res


# ---------------------------------------------------------------- compare night (case i of the quiz: hide / dig where I stand / walk on)
GUARD_AUTO = ["guard", {"item": "sword", "side": "auto"}]
NIGHT_OPTIONS = {
    "hide": ("walk 10 west into the open pit, then stand there, sword side=auto", [("go", {"way": "west", "tiles": 10})], [GUARD_AUTO], False),
    "dig": ("descend where I stand (pick), again after each hit until 30 down, then stand at the bottom, sword side=auto", [("descend", {"tiles": 30, "item": "pick"})], [GUARD_AUTO], False),
    "walk": ("walk on east with the sword out and a light pulse, legs of 40 tiles, until 120 s or the simulated ground ends", [], [GUARD_AUTO, PULSE], True),
}


def compare_night_one(key, seed, horizon=120.0):
    txt, tasks, stances, walking = NIGHT_OPTIONS[key]; W = SCEN["night_exposed"]["build"](seed); outs = []; cover = [None]
    def under(): return W.y0 - W.my >= 3.0                                  # 3+ tiles under the ground I started on (flat round me)
    edge = None
    if walking:                                  # the simulated ground is world.X0..X1 (280 columns): the walk is played until 10 tiles before its end
        while W.life > 0 and W.t < horizon:
            left = (world.X1 - 10) - W.mx
            if left < 5: edge = round(W.t, 1); break
            L, *_ = _drive(W, min(30.0, horizon - W.t), task=("go", {"way": "east", "tiles": int(min(40, left))}), stances=stances, orders=KEEP_ON, until_task_end=True)
            ev = [e for e in L.events if e["event"] in ("done", "no outcome", "refused") and e.get("unit") == "go"]
            outs.append(ev[-1]["event"] if ev else "cut")
            if ev and ev[-1]["event"] == "refused": break
    else:
        for t in tasks:
            tries = 0
            while W.life > 0 and W.t < horizon and tries < 8:
                tries += 1; d0 = W.y0 - W.my
                outs.append(_phase(W, (t[0], dict(t[1], **({"tiles": max(1, int(t[1]["tiles"] - d0))} if t[0] == "descend" else {}))), budget=60.0)[0])
                if cover[0] is None and under(): cover[0] = round(W.t, 1)
                if t[0] != "descend" or W.y0 - W.my >= t[1]["tiles"] - .5: break
        while W.life > 0 and W.t < horizon:
            _drive(W, min(10.0, horizon - W.t), stances=stances, orders=KEEP_ON)
            if cover[0] is None and under(): cover[0] = round(W.t, 1)
    if cover[0] is None and under(): cover[0] = round(W.t, 1)
    return dict(dead=W.life <= 0, life=round(max(0.0, W.life)), hits=len(W.hit_log), t=round(W.t, 1), cover=cover[0], edge=edge,
                down=round(W.y0 - W.my, 1), walked=round(abs(W.mx - W.x0), 1), outs=outs, kills=len(W.kills))


def cmd_compare_night(n=20, keys=("hide", "dig", "walk")):
    print(f"compare night: {n} seeds each, 120 s at night from the surface, two walkers near and more arriving (placeholder rate). SIMULATOR ONLY.")
    print(f"{'option':6} {'deaths':>6} {'hits mean':>9} {'life mean':>9} {'cover s (n)':>13} {'down mean':>9} {'walked mean':>11}  outcomes")
    res = {}
    for k in keys:
        rs = [compare_night_one(k, s) for s in range(1, n + 1)]; res[k] = rs
        cv = [r["cover"] for r in rs if r["cover"] is not None]
        oc = {}
        for r in rs:
            for o in r["outs"]: oc[o] = oc.get(o, 0) + 1
        print(f"{k:6} {sum(r['dead'] for r in rs):>6} {sum(r['hits'] for r in rs) / n:>9.2f} {sum(r['life'] for r in rs) / n:>9.1f} "
              f"{(f'{sum(cv) / len(cv):.1f} ({len(cv)})' if cv else '- (0)'):>13} {sum(r['down'] for r in rs) / n:>9.1f} {sum(r['walked'] for r in rs) / n:>11.1f}  {oc}  | {NIGHT_OPTIONS[k][0]}")
        dt = sorted(r["t"] for r in rs if r["dead"]); eg = [r["t"] for r in rs if r.get("edge") is not None]
        print(f"       died at s (median) {dt[len(dt) // 2] if dt else '-'}; " + (f"reached the end of the simulated ground alive: {len(eg)} (at {sum(eg) / len(eg):.0f} s mean; NOT played to 120 s)" if eg else "played to 120 s or death"))
    return res


# ---------------------------------------------------------------- selftest
def _quiet(f, *a, **k):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): r = f(*a, **k)
    return r, buf.getvalue()


def selftest():
    T0 = time.time(); tmp = tempfile.mkdtemp(prefix="scenario_"); old = os.environ.get("SCENARIO_DIR"); os.environ["SCENARIO_DIR"] = tmp
    report = []
    try:
        # 1. every scenario starts, with all four of purpose, measure, pass, stop
        for k, s in SCEN.items():
            assert all(s.get(f) for f in ("purpose", "measure", "pass_", "stop")), k
            S, out = _quiet(cmd_new, k, 1); assert "I do NOT know" in out and "@" in out, (k, out[:300])
        _, out = _quiet(cmd_list); assert f"placeholders, unmeasured: {len(PLACEHOLDERS)}" in out
        # 2. refusals: no purpose / expect; before judge
        _quiet(cmd_new, "slime_in_the_way", 1)
        for p, e in ((None, "x"), ("x", None), ("", "x")):
            try: cmd_run(1, p, e); raise AssertionError("ran without purpose/expect")
            except Refused: pass
        _quiet(cmd_run, 1, "wait a second", "nothing happens")
        try: cmd_run(1, "again", "nothing"); raise AssertionError("ran before judge")
        except Refused as r: assert "judge" in str(r)
        _quiet(cmd_judge, "hit", "nothing happened")
        # 3. sensible play passes slime_in_the_way on 3 seeds
        for seed in (1, 2, 3):
            _quiet(cmd_new, "slime_in_the_way", seed)
            _quiet(cmd_run, 2, "step back so the slime's hop ends short of me", "no hit", task=("go", {"way": "west", "tiles": 10}), orders={"hit": {"drop": []}})
            _quiet(cmd_judge, "hit" if not _load()["W"].hit_log else "miss", "scripted")
            for _ in range(6):
                W = _load()["W"]
                if W.finish_t is not None or W.stop_t is not None or W.life <= 0: break
                left = max(1, int(math.ceil(X0C + 52 - W.mx)))
                _quiet(cmd_run, 20, "walk to the goal past the slime, sword ahead", "goal reached, at most one hit",
                       task=("go", {"way": "east", "tiles": left}), stances=[["guard", {"item": "sword", "side": "ahead"}]], orders={"hit": {"drop": []}})
                _quiet(cmd_judge, "hit" if _load()["W"].finish_t is not None else "miss", "scripted")
            sm = _summary(_load()); W = _load()["W"]
            report.append(f"slime_in_the_way seed {seed}: {sm['measure_text']}, lost {sm['life_lost']}, {'PASS' if sm['passed'] else 'fail'}")
            assert sm["passed"], (seed, sm)
        # 4. sensible play on dig_down: the descend unit, 10 tiles
        for seed in (1, 2, 3):
            _quiet(cmd_new, "dig_down", seed)
            _quiet(cmd_run, 40, "dig 10 tiles straight down", "10 down at about 0.9 tiles/s", task=("descend", {"tiles": 10, "item": "pick"}))
            _quiet(cmd_judge, "hit", "scripted"); sm = _summary(_load()); W = _load()["W"]
            exp = 1 / (2 * world.DIG_S)                      # the L1 model: both tiles under my feet, DIG_S each, a tile at a time
            report.append(f"dig_down seed {seed}: {sm['measure_text']} (L1 model's own limit {exp:.2f}: 2 blocks of {world.DIG_S} s a tile), {'PASS' if sm['passed'] else 'fail'}")
            assert sm["finished"] and not sm["stop_broken"] and abs(sm["measure"] - exp) <= .15 * exp, sm
            assert sm["passed"] == (exp >= .9 + .02) or abs(exp - .9) < .05, ("the pass follows the L1 dig time", sm, exp)
        # 5. bad play (stand still, doing nothing) fails or dies in shaft_at_dusk and hit_in_the_dark
        for name, until in (("shaft_at_dusk", 185.0), ("hit_in_the_dark", 60.0)):
            for seed in (1, 2):
                _quiet(cmd_new, name, seed)
                for _ in range(40):
                    W = _load()["W"]
                    if W.t >= until or W.stop_t is not None or W.life <= 0 or W.finish_t is not None and name != "shaft_at_dusk": break
                    _quiet(cmd_run, 30, "stand still", "nothing reaches me"); _quiet(cmd_judge, "miss", "scripted bad play")
                sm = _summary(_load()); report.append(f"{name} seed {seed} standing still: {sm['measure_text']}, lost {sm['life_lost']}, stop {sm['stop_why']}, {'PASS' if sm['passed'] else 'fail'}")
                assert not sm["passed"], (name, seed, sm)
        # 6. the look hides an enemy outside the light; shows it inside
        W = b_hit_in_the_dark(1); z = W.add_zombie(W.mx + 12.0, -9.0)
        txt = look_text(W, mark=False); assert "z" not in "".join(txt.split("\n")[4:]) and "zombie #" not in txt, txt
        assert "?" in txt
        z.x = W.mx + 3.0; txt = look_text(W, mark=False); assert "zombie #" in txt and "z" in "".join(txt.split("\n")[4:]), txt
        W.item = "sword"; txt = look_text(W, mark=False); assert "zombie #" not in txt, "a sword in hand: no torch light, 3 tiles is dark"
        W2 = b_slime_in_the_way(1); txt = look_text(W2, mark=False); assert "slime #" in txt and "?" not in "".join(txt.split("\n")[4:]), "day surface: all seen"
        # 6b. placing (holds.Place in this world)
        W = b_shaft_at_dusk(1); W.frozen = False; W.t_off = DAY_S + 10.0                       # night at the shaft's bottom: dark round me
        W.solid[int(X0C) + 1 - world.X0, int(W.my) - world.Y0: int(W.my) + 3 - world.Y0] = True  # (the shaft's own wall: east of me)
        assert W.light()[1] < holds.LIT and W.carry["torch"] == 10
        ev, seen = _phase(W, ("place", {"item": "torch", "at": "beside", "back": "sword"}))
        assert ev == "done" and W.item == "sword" and W.carry["torch"] == 9 and len(W.torches) == 1, (ev, seen, W.place_log)
        txt = look_text(W, mark=False); assert "lit round me: yes" in txt and "in hand: sword" in txt and "9 torches" in txt, txt[:400]
        report.append(f"place torch beside, night: {ev} ({seen})")
        W = b_slime_in_the_way(1); W.frozen = False; W.t_off = DAY_S + 10.0; W.mx += 0.0       # open flat ground: no wall in reach
        ev, seen = _phase(W, ("place", {"item": "torch", "at": "beside", "back": "sword"}))
        assert ev != "done" and not W.torches and W.carry["torch"] == 10 and all(not p["ok"] for p in W.place_log), (ev, seen, W.place_log)
        report.append(f"place torch, no wall in reach: {ev} ({seen}); world: {W.place_log[-1]['why'] if W.place_log else 'no tap'}")
        W = b_shaft_at_dusk(1); W.frozen = False; k0 = W.napply
        ev, seen = _phase(W, ("place", {"item": "dirt", "at": "roof"}))
        assert ev == "no outcome" and "not on the bar" in seen and not W.place_log and W.napply - k0 <= 2, (ev, seen)
        report.append(f"place dirt with no blocks: {ev} ({seen})")
        for roof in (False, True):                                                               # a zombie at the shaft's lip falls in, or not
            W = b_shaft_roofed(1); W.frozen = False; W.spawn = {}
            if roof:
                ev, seen = _phase(W, ("place", {"item": "dirt", "at": "roof"}))
                assert ev == "done" and W.carry["dirt"] == 4 and W.s(X0C - 1, int(W.my) + 3) and W.s(X0C, int(W.my) + 3), (ev, seen, W.place_log)
            W.add_zombie(float(X0C) + 6.0, 0.0); y_top = W.my + 3
            _drive(W, 15.0, orders=KEEP_ON)
            z = W.zombies[-1]; fell = z.y < y_top - .5
            assert fell != roof and (len(W.hit_log) == 0) == roof, (roof, z.y, y_top, W.hit_log)
            report.append(f"zombie at the shaft's lip, {'roof of 2' if roof else 'no roof'}: {'fell in' if fell else 'stays on the roof'}, {len(W.hit_log)} hits on me")
        # 7. state survives two process calls
        env = dict(os.environ, SCENARIO_DIR=tmp); py = sys.executable; me = os.path.abspath(__file__)
        a = subprocess.run([py, "-X", "utf8", me, "new", "cave_walk", "5"], capture_output=True, text=True, env=env, timeout=120)
        b = subprocess.run([py, "-X", "utf8", me, "run", "3", "--purpose", "a first look east", "--expect", "3 s pass, no hit", "--task", "go", '{"way": "east", "tiles": 30}'], capture_output=True, text=True, env=env, timeout=120)
        c = subprocess.run([py, "-X", "utf8", me, "look"], capture_output=True, text=True, env=env, timeout=120)
        assert a.returncode == 0 and b.returncode == 0 and c.returncode == 0, (a.stderr, b.stderr, c.stderr)
        tline = [l for l in c.stdout.splitlines() if l.startswith("t ")][0]
        assert abs(float(tline.split()[1]) - 3.0) < .2, tline
        d = subprocess.run([py, "-X", "utf8", me, "run", "1", "--purpose", "p", "--expect", "e"], capture_output=True, text=True, env=env, timeout=120)
        assert d.returncode != 0 and "judge" in d.stdout + d.stderr, (d.stdout, d.stderr)
        # 8. ledger and score add up
        rows = _rows(); t = score_table()
        assert sum(r["runs"] for r in t) == len(rows) and sum(r["judged"] for r in t) == sum(1 for r in rows if r["verdict"]), "runs and verdicts"
        for r in t:
            rs = [x for x in rows if x["game"] == r["game"]]
            assert r["key_changes"] == sum(x["key_changes"] for x in rs) and r["runs"] == len(rs)
            if r["judged"]: assert abs(r["hit_rate"] - sum(x["verdict"] == "hit" for x in rs) / r["judged"]) < 1e-9
        _, out = _quiet(cmd_score); assert "slime_in_the_way" in out and "PASS" in out
    finally:
        if old is None: os.environ.pop("SCENARIO_DIR", None)
        else: os.environ["SCENARIO_DIR"] = old
    for l in report: print("  " + l)
    print(f"scenario selftest: ALL OK ({time.time() - T0:.0f} s; placeholders here {len(PLACEHOLDERS)}, in foes.py {len(foes.Numbers().placeholders)})")


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv) or ["list"]
    try:
        if a[0] == "list": cmd_list()
        elif a[0] == "new": cmd_new(a[1], int(a[2]) if len(a) > 2 else 0)
        elif a[0] == "look": cmd_look()
        elif a[0] == "run":
            p = argparse.ArgumentParser(prog="scenario.py run"); p.add_argument("seconds", type=float); p.add_argument("--purpose"); p.add_argument("--expect")
            p.add_argument("--task", nargs=2, metavar=("NAME", "JSON")); p.add_argument("--stances"); p.add_argument("--orders")
            o = p.parse_args(a[1:]); cmd_run(o.seconds, o.purpose, o.expect, task=o.task, stances=o.stances, orders=o.orders)
        elif a[0] == "judge": cmd_judge(a[1] if len(a) > 1 else "", " ".join(a[2:]))
        elif a[0] == "score": cmd_score()
        elif a[0] == "selftest": selftest()
        elif a[0] == "compare" and len(a) > 1 and a[1] == "night": cmd_compare_night(int(a[2]) if len(a) > 2 else 20)
        elif a[0] == "compare": cmd_compare(a[1] if len(a) > 1 else "shaft", int(a[2]) if len(a) > 2 else 30, a[3] if len(a) > 3 else "abcdef")
        else: raise Refused(f"unknown command '{a[0]}'")
    except Refused as r:
        print(f"REFUSED: {r}"); sys.exit(2)


if __name__ == "__main__":
    import scenario                                  # one module name for the pickled classes, however I am started
    scenario.main()
