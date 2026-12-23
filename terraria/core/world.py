"""core/world.py   Levels L0 (body alone) and L1 (tools on land) of the levelled simulation (docs/sim_levels_2026-12-20.md).

A side-on tile world in which the REAL loop.Loop and holds units run unchanged at 10 ticks a second. No enemies, no pictures,
no light: light() always says lit (a gap by construction: every live miss caused by a reader, e.g. the smart cursor's box not
found in the dark, cannot appear here).

Units: tiles and seconds. A tile is 16 px on the 1920x1080 pictures (game config Zoom 1.0; a tree trunk is 16 px; my body about
45 px for 3 tiles): units.TILE is right, so the body's reading (player.Feel) counts true tiles and x(), y() are given in them.
The note "60 read was about 40 by landmarks" (validation doc) stays UNEXPLAINED. Run, jump height and length: world_calib.json (since 21 Dec
from the player's true-speed film, player_true.py: 11.48 t/s, 6.13 high, 10.24 long; before, 7.72 / 5.0 / 8.83 in my recorder-slowed time).
Timing of the keys (world_calib.json, tune rows only): the first key goes down START_LAG s after the first task of a loop is set
(the body's first sweep), and the game answers a legs key RESPONSE s later.

Grid: column c spans [c, c+1) in x; row r spans [r, r+1) up. My body is 2 wide by 3 high, its centre x: it stands on columns
floor(x-1) and floor(x-1)+1, i.e. at x=0 on columns -1 (west foot) and 0 (east foot).
Smart cursor (L1, observed rules, cases.md 11, validation doc part 2): `down` = the HIGHER of the two tiles under my feet, so
holding it takes both columns in turn and I sink a whole tile across my width (20 Dec night, drill pictures d1 and d2, looked at
by me: one tile down across two columns, twice; which foot first is unchecked: the box sat under the west foot once and the east
once, here the west). Until then the rule here was "the east foot's column only, no sink", which those pictures contradict.
down_west = the west foot's column, down_east = the column east of me; at most 3 deep below my feet; a tile with a
tree trunk standing on it gives no box; only air in reach gives no box. up_east/up_west: the nearest solid tile in the 3 columns
that way, rows from my feet to 4 above.

    World(terrain=dict(profile=[25+ heights from col -12 east], trees=[cols], blocks=[(c, r)], air=[(c, r0, r1)]), cal=None)
    python -X utf8 world.py selftest
"""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
import holds
from loop import Loop
from spine import Board

TILE = holds.TILE
DT, SUB = .1, 6
CAL = json.load(open(os.path.join(HERE, "world_calib.json"), encoding="utf8"))


def v(k): return float(CAL[k]["value"])


RUN = v("run_speed")                             # tiles/s
T_FULL = v("time_to_full_speed")
JH = v("jump_height")
JL = v("jump_length")
START_LAG, RESPONSE = v("start_lag"), v("legs_response")
AIR = JL / RUN                                   # s in the air on a full jump at full speed
G = 8 * JH / AIR ** 2; V0 = 4 * JH / AIR
FALL_FREE, FALL_PER = v("fall_free_tiles"), v("fall_damage_per_tile")
DIG_S, SEL_S, SMART_S, REACH_DOWN = v("dig_seconds_dirt"), v("select_seconds"), v("smart_confirm_seconds"), int(v("reach_down"))
X0, X1, Y0, Y1 = -80, 200, -120, 40              # the grid (21 Dec night: 120 deep, for 80-tile shafts)
UNSEEN_DEPTH = int(v("unseen_depth"))            # a shaft whose floor was not in the picture: its floor this deep (assumption)
WAYC = {"down": 0, "down_west": -1, "down_east": 1}


# ---- light and water (21 Dec night, the smallest that lets the dark guard, descend's own light and the breath meter run here).
# NOT CALIBRATED: every number below is a guess, marked; the live gap is not measured.
TORCH_R = 12.0          # tiles: a placed torch's light reaches this far, fading to nothing (guess; the wiki gives no radius in tiles)
TORCH_LIT = .5          # the bright share round me right at a torch (the user's cave play with a torch in hand: 30-68 % brighter than 24)
SKY_LIT = dict(day=.6, night=.3)   # on the surface (night: the moon; my night looks read dark < .5)
SKY_FALL = 4.0          # tiles under the surface over which the sky's light fades to nothing (guess)
BREATH_S = 23.0         # s of breath, 10 bubbles (guess: the wiki's 200 breath, one lost every 7 ticks at 60 ticks/s)
DROWN = 10.0            # life a second once the breath is gone (guess)
SWIM_UP, SWIM_FALL, SWIM_X = 4.0, 2.0, .5    # tiles/s up with jump held, sinking at most, share of the run speed (guesses; the film says otherwise:)
FILM_WATER = False           # True: water as measured below. Off by default: with it the ocean plan is stuck in deep steep ponds (chain_test 2), a choice to make
# 23 Dec (film claude_87, the pond of death 91, my height tracked by the land's slide; a held jump does NOT swim up):
# in water a FRESH press while standing on the floor is one jump, 8.1 tiles up in .95 s held, about 6 with .3 s; then I sink about 9
# tiles/s, jump held or not, and a held key does nothing more (40 s at one wall). Sideways 6.8-7.2 tiles/s seen; .5 kept.
# The numbers are the game's own as I know them (jump speed 6.01 px a tick for at most 30 ticks, gravity .2, fall at most 5, all halved as
# movement while in water). FILM_OUT, the gain in speed on leaving the water, is set so that 6.6 deep gives the film's 8.1.
FILM_UP, FILM_HOLD, FILM_G, FILM_FALL, FILM_OUT = 11.27, .5, 22.5, 9.4, 1.5      # tiles/s, s the push lasts at most, tiles/s2, tiles/s, times the speed
# 21 Dec night, for holds.Explore (the player's way: the torch in hand while moving in the dark, Smart Select held). GUESSES, marked:
HELD_LAG = .25          # s from the Smart Select key down to the torch's light on me (LightPulse note: .1-.45 s on film; guess)
HELD_SHARE = .9         # a held torch's reach as a share of a placed one's (guess: the same item, my hand a little off my middle)
SEEN_L = .05            # a tile with at least this light is drawn (seen) in the world's view (guess; sight.SEEN is raw 2 of 255)
VIEW_SPAN = 9           # columns ahead each way the view reads (scene.SPAN)
VIEW_EVERY, VIEW_AGE = .3, .1   # the live view (sight.py, ~100 ms a picture) is read at most this often; its picture is this old
DROP_MAX = 6            # a drop deeper than this is a pit (scene.step_ahead)
scene_JUMP = 5          # tiles my jump clears (scene.JUMP)
FLOW = 20.0             # tiles of water a second through an opening (GUESS: live 23 Dec 19:01 a tunnel under a pond flooded, its rate not measured)
RISE_MAX, DEEP_MAX = 12, 12     # the view reads heights from my feet up to these (scene.TOP 8 / BOTTOM 9 rows live)


class _Clock:
    """gamepad's `time` while the real dark guard runs inside a World: its clock is the world's (and sleep does nothing)."""
    def __init__(self, W): self.W = W
    def time(self): return 1e6 + self.W.t
    def sleep(self, s): pass
    def strftime(self, *a): import time as _t; return _t.strftime(*a)
    def localtime(self, *a): import time as _t; return _t.localtime(*a)


def old_guard_refuses(W, k):
    """The dark guard as it was on 21 Dec (gamepad before the quiz): blind = every key-down refused but slot keys, map, Alt, and a
    left click with a torch lit; no water, no self-opening. For the comparison in sim only."""
    if W.t < W.override_until or not W.blind(): return False
    return not (k == "L" and W.item == "torch")


class Reading:
    def __init__(self, known, value=None, why=""): self.known, self.value, self.why = known, value, why


class World:
    def __init__(self, terrain=None, life=100.0, item="sword", first=True, smart_cached=False):
        t = terrain or {}; prof = t.get("profile") or [0] * 25
        self.solid = np.zeros((X1 - X0, Y1 - Y0), bool); self.tree = set(t.get("trees", ()))
        for c in range(X0, X1):
            i = min(len(prof) - 1, max(0, c + 12)); h = prof[i]          # cols -12.. east (a profile may be read further east)
            h = -UNSEEN_DEPTH if h in ("S", None) else int(h)
            self.solid[c - X0, : h - Y0] = True
        for c, r0, r1 in t.get("air", ()): self.solid[c - X0, r0 - Y0: r1 - Y0] = False
        for c, r in t.get("blocks", ()): self.solid[c - X0, r - Y0] = True
        self.mx, self.my = float(t.get("x", 0.0)), 0.0; self.my = self.floor(self.mx, 5.0)
        self.vx = self.vy = 0.0; self.air = False; self.top_y = self.my; self.jump_held = False
        self.life, self.t, self.frozen = float(life), 0.0, False
        self.item, self.want_item, self.item_at = item, item, 0.0
        self.hist, self.last_cmd, self.refusals, self.falls, self.broken = [], {}, [], [], []
        self.dig_on, self.dig_t = None, 0.0; self.y0 = self.my
        self.smart_cached = smart_cached                 # gamepad.smart_on: once seen on, later calls in the same loop return at once
        self.lag = START_LAG if first else 0.0; self.legq = []                   # keys not yet down; legs commands in flight
        # light and water (21 Dec night): off unless the terrain asks for them, so every older world reads as before
        self.wet = np.zeros_like(self.solid)
        for c, r0, r1 in t.get("water", ()): self.wet[c - X0, r0 - Y0: r1 - Y0] = True; self.solid[c - X0, r0 - Y0: r1 - Y0] = False
        self.lighting = bool(t.get("light")); self.night = bool(t.get("night")); self.underground = bool(t.get("underground"))
        self.torch_r = float(t.get("torch_r", TORCH_R)); self.lamps = []; self.torches_used = 0; self.torch_fails = 0
        self.surface = {c: (prof[min(len(prof) - 1, max(0, c + 12))]) for c in range(X0, X1)}
        self.breath = float(t.get("breath", BREATH_S)); self.breath_min = self.breath; self.head_under_t = 0.0; self.drowned = 0.0
        self.bag = dict(t.get("bag") or {"1": "sword", "2": "pick", "3": "torch"})
        self.override_until = -9.0; self.kheld = set(); self.guard = t.get("guard"); self._wuse = False
        self.look_since = None; self.item_back = None                       # Smart Select held since (the torch in hand after HELD_LAG)
        self.things = [tuple(x) for x in t.get("things", ())]               # (col, row, what): things that stand out when lit
        self._views = []; self._view_t = -9.0                                # views read, (available at, view)
        self.front_col = None; self.unlit_run = 0; self.unlit_max = 0; self.unlit_steps = 0; self._litcols = None   # truth for the sims
        if self.guard == "new": self._real_guard()

    # ---- tiles
    plat = frozenset()               # platforms (holds.Ladder, Bridge): stood on from above, passed from below and the side (floor() alone knows them)
    def s(self, c, r):
        if not (X0 <= c < X1 and Y0 <= r < Y1): return r < Y0
        return bool(self.solid[c - X0, r - Y0])
    def rooted(self, c, r):
        """The tile a tree stands on: the top tile of its column. It cannot be dug, from any side (knowledge/blocks.md; the user, 20-21 Dec)."""
        return c in self.tree and self.s(c, r) and not self.solid[c - X0, r + 1 - Y0:].any()
    def holds_me(self, c, r): return self.s(c, r) or (c, r) in self.plat          # stood on from above: a block or a platform
    def is_wet(self, c, r): return X0 <= c < X1 and Y0 <= r < Y1 and bool(self.wet[c - X0, r - Y0])
    def feet(self, x): a = math.floor(x - 1 + 1e-6); return (a, a + 1)
    def floor(self, x, y):
        """The highest top of a solid tile under my two feet columns at or below height y."""
        best = Y0
        for c in self.feet(x):
            r = int(math.floor(y + 1e-6)) - 1
            while r >= Y0 and not self.s(c, r) and (c, r) not in self.plat: r -= 1
            best = max(best, r + 1)
        return float(best)
    def free(self, x, y):
        for c in self.feet(x):
            for r in range(int(math.floor(y + 1e-6)), int(math.floor(y + 3 - 1e-6)) + 1):
                if self.s(c, r): return False
        return True

    # ---- the body interface
    def vitals(self): return dict(life=max(0.0, self.life), slain=self.life <= 0, night=self.night)
    def need(self, names): return []
    def freeze(self): self.frozen = True
    def picture(self): return None
    def x(self): return self.mx * TILE
    def y(self): return self.y0 - self.my
    def light(self):
        """(dark, lit) round me. Without terrain light: always lit (as before). With it: the sky on and just under the surface, and
        placed lights within torch_r tiles, fading with distance, and (21 Dec night) the torch in my hand while Smart Select is held."""
        if not self.lighting: return 0.0, .3
        lit = self.light_at(self.mx, self.my + 1.5, sky_y=self.my + 3.0)
        return round(max(0.0, min(1.0, 1.0 - 2.5 * lit)), 3), round(lit, 3)
    def holding_torch(self):
        """The torch in my hand: Smart Select held at least HELD_LAG s and a torch in the bag (the game brings it out), or the torch's own
        slot selected (live 23 Dec: `select item=Torch` lit my surroundings at once)."""
        if self.item == "torch" and self.slot_for("torch") is not None: return True
        return self.look_since is not None and self.t - self.look_since >= HELD_LAG - 1e-9 and self.slot_for("torch") is not None
    def light_at(self, x, y, sky_y=None):
        """Light at the point (x, y): placed torches, the torch in my hand, the sky (on and just under the surface). No shadows
        (a guess: light here goes through blocks, as the pictures of 21 Dec show it going several tiles into solid near a torch)."""
        lit = 0.0
        for lx, ly in self.lamps: lit = max(lit, TORCH_LIT * max(0.0, 1.0 - math.hypot(lx - x, ly - y) / self.torch_r))
        if self.holding_torch():
            lit = max(lit, TORCH_LIT * max(0.0, 1.0 - math.hypot(self.mx - x, self.my + 1.5 - y) / (self.torch_r * HELD_SHARE)))
        if not self.underground:
            sh = self.surface.get(math.floor(x), 0); sh = -UNSEEN_DEPTH if sh in ("S", None) else int(sh)
            depth = sh - (y if sky_y is None else sky_y)
            lit = max(lit, SKY_LIT["night" if self.night else "day"] * max(0.0, min(1.0, 1.0 - depth / SKY_FALL)))
        return lit
    def seen_tile(self, c, r): return (not self.lighting) or self.light_at(c + .5, r + .5) >= SEEN_L

    # ---- the view (21 Dec night, holds.Explore): what a lit look shows ahead, per column, as the live view.py gives it
    def _column(self, c, ft):
        """One column ahead, from my feet's row: an int (the ground's height there: + a rise, - a drop; its top and the air over it
        lit), "wall" (solid lit from my feet to above my jump and on past RISE_MAX), "deep" (lit air down past DEEP_MAX), "drop" (a lit
        lip, the floor below not lit), "water" (lit water at my feet's row or under it), "dark" (not lit). Heights are from MY feet:
        holds.Explore judges each column against the one before it (a stair of 3s is not a wall)."""
        sn = self.seen_tile
        wet = lambda r: X0 <= c < X1 and Y0 <= r < Y1 and self.wet[c - X0, r - Y0]
        if not (sn(c, ft) and sn(c, ft + 1)): return "dark"
        if wet(ft) or (wet(ft - 1) and (c, ft - 1) not in self.plat): return "water"
        if self.s(c, ft):                                            # a rise: how high, lit up to its top
            k = 0
            while self.s(c, ft + k) and k <= RISE_MAX: k += 1
            if k > RISE_MAX: return "wall" if all(sn(c, ft + j) for j in range(scene_JUMP + 1)) else "dark"
            return k if sn(c, ft + k) else "dark"
        k = 0                                                        # a drop: lit all the way to its floor
        while k <= DEEP_MAX:
            r = ft - 1 - k
            if not sn(c, r): return "drop" if k >= 1 else "dark"
            if (c, r) in self.plat: return -k
            if wet(r): return "water"
            if self.s(c, r): return -k
            k += 1
        return "deep"
    def view(self):
        """The newest view that a live reader would have by now (read every VIEW_EVERY s, VIEW_AGE s late): dict(t, x (points),
        E=[...], W=[...] column codes from the first column ahead of my body outward, things=[dict(dx, dy, what)])."""
        if self.t - self._view_t >= VIEW_EVERY - 1e-9:
            self._view_t = self.t; a, b = self.feet(self.mx); ft = int(round(self.my))
            v = dict(t=self.t, x=self.x(), y=self.y(), mx=self.mx, E=[self._column(b + d, ft) for d in range(1, VIEW_SPAN + 1)],
                     W=[self._column(a - d, ft) for d in range(1, VIEW_SPAN + 1)], src="world")
            v["things"] = [dict(dx=round(c + .5 - self.mx, 1), dy=round(r + .5 - self.my, 1), what=w) for c, r, w in self.things
                           if abs(c + .5 - self.mx) <= VIEW_SPAN + 1 and self.seen_tile(c, r)]
            self._views.append((self.t + VIEW_AGE, v)); self._views = self._views[-4:]
        ready = [v for at, v in self._views if at <= self.t + 1e-9]
        return ready[-1] if ready else None
    def _truth_step(self):
        """For the sims: each new column my front foot enters, was its floor lit (seen) when I stepped? The longest run of unlit ones."""
        if not self.lighting: return
        a, b = self.feet(self.mx); ft = int(round(self.my))
        col = b if self.vx >= 0 else a
        if self.front_col is not None and col != self.front_col and self._litcols is not None:
            lit = self._litcols.get(col, False)
            self.unlit_run = 0 if lit else self.unlit_run + 1; self.unlit_steps += 0 if lit else 1
            self.unlit_max = max(self.unlit_max, self.unlit_run)
        self.front_col = col
        self._litcols = {c: self.seen_tile(c, ft) and self.seen_tile(c, ft - 1) for c in range(col - 3, col + 4)}
    def blind(self):
        import gamepad
        d, l = self.light(); return bool(gamepad.blind(d, l))
    def head_under(self):
        a, b = self.feet(self.mx); r = int(math.floor(self.my + 2.5))
        return self.wet[a - X0, r - Y0] if X0 <= a < X1 and Y0 <= r < Y1 else False
    def in_water(self):
        a, b = self.feet(self.mx); r = int(math.floor(self.my + .5))
        return any(X0 <= c < X1 and Y0 <= r < Y1 and self.wet[c - X0, r - Y0] for c in (a, b))
    def water_below(self):
        """Water in the 2 tiles under either foot (as units.water_below's patch), seen through open tiles only and only where it is
        lit (the picture shows black water as nothing)."""
        if self.light()[1] < .10: return False
        a, b = self.feet(self.mx); r = int(round(self.my)) - 1
        for c in (a, b):
            for rr in (r, r - 1):
                if not (X0 <= c < X1 and Y0 <= rr < Y1) or self.solid[c - X0, rr - Y0]: break
                if self.wet[c - X0, rr - Y0]: return True
        return False
    def allow_dark(self, seconds, why=""):
        self.override_until = max(self.override_until, self.t + min(5.0, float(seconds)))
        if self.guard == "new":
            import gamepad; gamepad.allow_dark(why or "sim", seconds)
    def lit_is(self, word):
        # 22 Dec rehearsal: with the guard of runs/q3.jsonl (item "Sword") place waited for the hand to come back to 'Sword', which this
        # world never had (its items are lower-case kinds): "no outcome" on a torch that WAS placed, and the next task dropped.
        w_ = str(word).lower(); return self.item == next((k for k in ("pick", "sword", "axe", "torch") if k in w_), w_)
    def slot_for(self, word):
        k = [int(n) for n, v in self.bag.items() if word.lower() in v.lower()]; return min(k) if k else None
    def knock(self, t, span=.4): return None
    def reading(self, name):
        if name == "night": return Reading(True, self.night)
        if name == "life": return Reading(True, max(0.0, self.life))
        if name == "names": return Reading(True, dict(self.bar() if callable(getattr(self, "bar", None)) else self.bag))
        if name == "water":                                                 # the breath meter: shown while my head is under
            u = bool(self.head_under()); return Reading(True, {"under": u, "bubbles": int(math.ceil(10 * max(0.0, self.breath) / BREATH_S)) if u else 0})
        return Reading(False, None, f"'{name}' is not simulated at L0/L1")

    # ---- the dark guard in the world: the REAL gamepad.check (guard="new") with win32api's calls replaced by nothing, its clock
    # the world's and its view the world's light and breath meter; or the old rule (guard="old", old_guard_refuses)
    def _real_guard(self):
        import gamepad, tempfile
        gamepad._orig["kb"] = lambda *a: None; gamepad._orig["me"] = lambda *a: None
        gamepad.time = _Clock(self)
        gamepad.look_now = lambda: dict(blind=self.blind(), dark=self.light()[0], lit=self.light()[1], water=bool(self.head_under()))
        gamepad.lit_slot_is_torch = lambda: self.item == "torch"
        gamepad.GUARD_LOG = os.path.join(tempfile.gettempdir(), "world_guard.log"); gamepad.OVERRIDES = os.path.join(tempfile.gettempdir(), "world_overrides.log")
        gamepad._refused.clear(); gamepad._tried.update(t=-1e9, what=""); gamepad._override.update(until=0.0, reason="")
        gamepad._torch.update(t=-1e9, v=False); gamepad._downs.clear(); gamepad._wet["on"] = False
        fk = gamepad.free_keys(); self.VK = dict(Right=0x44, Left=0x41, Jump=fk.get("jump", 0x20), SmartSelect=fk.get("select", 0xA0))

    VK = dict(Right=0x44, Left=0x41, Jump=0x20, SmartSelect=0xA0)

    def _guarded(self, c):
        """The command as the keys that got down: a key the guard refuses is not held (and asked again next tick, as LoopBody does)."""
        if not self.guard: return c
        import gamepad, win32con
        legs, hand = dict(c.get("legs") or {}), dict(c.get("hand") or {})
        # as bodies.LoopBody.apply (23 Dec): keys that are defence pass the guard by the same rule (gamepad.Defence), and are let go when it ends
        D = self.known = getattr(self, "known", None) or gamepad.Defence(); mine_was = getattr(self, "defended", set())
        D.walked(self.mx, self.y(), blind=self.blind(), by_me=bool({self.VK["Left"], self.VK["Right"]} & self.kheld - mine_was))
        vw = self._views[-1][1] if self._views and legs.get("for") else None; seen = (vw or {}).get("E" if legs.get("move") == "east" else "W") or ()
        why_l, why_h = D.why(c, "legs", seen), D.why(c, "hand")
        mine = {self.VK[k]: why_l for k in ("Right", "Left", "Jump")} if why_l else {}
        if why_h: mine["L"] = why_h
        want = set()
        if legs.get("move") in ("east", "west"): want.add(self.VK["Right" if legs["move"] == "east" else "Left"])
        if legs.get("jump"): want.add(self.VK["Jump"])
        if hand.get("look"): want.add(self.VK["SmartSelect"])
        if hand.get("use"): want.add("L")
        self.defended = {k for k in mine_was if k in want and k in mine}
        for k in sorted((self.kheld - want) | (mine_was & self.kheld & want) - set(mine), key=str):
            if self.guard == "new": gamepad._me(win32con.MOUSEEVENTF_LEFTUP) if k == "L" else gamepad._kb(k, 0, win32con.KEYEVENTF_KEYUP, 0)
            self.kheld.discard(k)
        for k in sorted(want - self.kheld, key=str):
            try:
                if self.guard == "new":
                    with gamepad.defending(mine.get(k)):
                        gamepad._me(win32con.MOUSEEVENTF_LEFTDOWN) if k == "L" else gamepad._kb(k, 0, 0, 0)
                    if k in mine: self.defended.add(k)
                elif old_guard_refuses(self, k): raise gamepad.Dark("old guard")
                self.kheld.add(k)
            except gamepad.Dark as e:
                self.refusals.append(dict(t=round(self.t, 2), channel="hand" if k in ("L", self.VK["SmartSelect"]) else "legs", why=f"key {k}: Dark"))
        if legs:
            mv = legs.get("move"); key = self.VK["Right"] if mv == "east" else self.VK["Left"] if mv == "west" else None
            legs = dict(legs, move=mv if key in self.kheld else None, jump=bool(legs.get("jump")) and self.VK["Jump"] in self.kheld)
        if hand: hand = dict(hand, use=bool(hand.get("use")) and "L" in self.kheld)
        out = dict(c)
        if c.get("legs") is not None: out["legs"] = legs
        if c.get("hand") is not None: out["hand"] = hand
        return out

    def target(self, way):
        """The tile the smart cursor's box would sit on pointing `way`, or None (no box)."""
        a, b = self.feet(self.mx); ft = int(round(self.my))
        if way in WAYC:
            def top(c):
                for r in range(ft - 1, ft - 1 - REACH_DOWN, -1):
                    if self.s(c, r): return None if self.rooted(c, r) else (c, r)
                return None
            if way == "down":                                                  # the higher tile under either foot; level: the west one
                both = [t for t in (top(a), top(b)) if t]; return max(both, key=lambda t: (t[1], -t[0])) if both else None
            return top({"down_west": a, "down_east": b + 1}[way])
        if way in ("up_east", "up_west", "east", "west"):
            side = 1 if way.endswith("east") else -1; cols = [b + 1, b + 2, b + 3] if side > 0 else [a - 1, a - 2, a - 3]
            hi = 5 if way.startswith("up") else 3
            for k, c in enumerate(cols):
                for r in range(ft, ft + hi):
                    if self.s(c, r) and not self.rooted(c, r): return (c, r)
            return None
        return None

    def footing(self):
        """units.footing as this world can give it: my body here is exactly two columns wide, so always two tiles (the three-tile
        case, my 20 px body near a 16 px tile's middle, is NOT simulated at L1)."""
        return {"tiles": 2, "edges": [0.0], "margin": 6.0, "nudge": None, "need": 0.0} if self.target("down") else None

    def smart(self, way):
        """As the game: a box exists or not. Live the confirmation blocks about SMART_S s while the world runs: so here."""
        if not self.smart_cached:
            for _ in range(int(round(SMART_S / DT))): self.apply({})
        ok = self.target(way) is not None; self.smart_cached = self.smart_cached or ok; return ok
    # 22 Dec (rehearse.py): holds.Descend/Dig/Tunnel call these on the body (bodies.LoopBody has them). Here the smart cursor has no
    # toggle state to tap or to prove: smart() above is the box itself.
    def smart_tap(self, why=""): return False
    def smart_proved(self, how=""): return None
    def smart_forget(self, why=""): return None
    def patch(self, way, half=40):
        a, b = self.feet(self.mx); ft = int(round(self.my)); dx = {"down": 0, "down_west": -1, "down_east": 1}.get(way, 2 if "east" in way else -2)
        cx = b + (dx if dx >= 0 else dx + 1) if way in WAYC else (b + 1 if "east" in way else a - 1)
        rr = range(ft - 3, ft) if way in WAYC else range(ft, ft + 4)
        return np.array([[255.0 * self.s(c, r) for c in range(cx - 1, cx + 2)] for r in rr])

    def apply(self, c):
        if self.frozen or self.life <= 0: return
        self.last_cmd = dict(c)
        if self.t < self.lag - 1e-9: c = {}                                    # the body's first sweep: no key down yet
        c = self._guarded(c)
        legs, hand, ptr = c.get("legs") or {}, c.get("hand") or {}, c.get("pointer") or {}
        self.legq.append((self.t, legs))
        want = hand.get("item")
        # 22 Dec (rehearse seed 101): the guard of runs/q3.jsonl names "Sword" (live it is matched against the bar's names); here the
        # item is a lower-case kind, and "Sword" != "sword" switched the blade off in foes/scenario: every swing hit nothing.
        if want: w_ = str(want).lower(); want = next((k for k in ("pick", "sword", "axe", "torch") if k in w_), w_)
        if want and want != self.want_item: self.want_item, self.item_at = want, self.t
        # Smart Select held (the look): after HELD_LAG the torch is in my hand (its light on me, a use tap places it); let go: the old slot
        look = (self.VK["SmartSelect"] in self.kheld) if self.guard else bool(hand.get("look"))
        if look:
            if self.look_since is None: self.look_since = self.t
            if self.holding_torch() and self.item != "torch": self.item_back, self.item = self.item, "torch"
        else:
            if self.look_since is not None and self.item_back is not None: self.item = self.item_back
            self.look_since = None; self.item_back = None
        if not look and self.want_item != self.item and self.t - self.item_at >= SEL_S: self.item = self.want_item
        use = bool(hand.get("use"))
        if use and not self._wuse and self.item == "torch" and self.lighting: self._place_torch()
        self._wuse = use
        dig = bool(hand.get("use")) and self.item in ("pick", "pickaxe") and ptr.get("toward")
        for _ in range(SUB):                                                    # the game answers a legs key RESPONSE s late
            while len(self.legq) > 1 and self.legq[1][0] <= self.t - RESPONSE + 1e-9: self.legq.pop(0)
            lg = self.legq[0][1] if self.legq[0][0] <= self.t - RESPONSE + 1e-9 else {}
            way = {"east": 1, "west": -1}.get(lg.get("move"), 0); jump = bool(lg.get("jump"))
            self._step(DT / SUB, way, jump, ptr.get("toward") if dig else None)
        self._spread()
        self.hist = (self.hist + [(round(self.t, 3), self.x())])[-100:]; self.applied = getattr(self, "applied", 0) + 1

    def _place_torch(self):
        """One use tap with the torch: it goes beside me at head height when a block is next to that spot and no water is there."""
        a, b = self.feet(self.mx); hr = int(math.floor(self.my + 1.5))
        wall = any(self.s(cc, rr) for cc in (a - 1, b + 1) for rr in (hr - 1, hr, hr + 1)) or self.s(a, hr - 2) or self.s(b, hr - 2)
        if self.wet[a - X0, hr - Y0] or self.in_water() or not wall: self.torch_fails += 1; return
        self.lamps.append((self.mx, self.my + 1.5)); self.torches_used += 1

    def _water(self, dt):
        if not self.wet.any(): return
        if self.head_under():
            self.head_under_t += dt; self.breath -= dt
            if self.breath <= 0: self.life -= DROWN * dt; self.drowned += dt
        else: self.breath = min(BREATH_S, self.breath + dt * BREATH_S / 3.0)
        self.breath_min = min(self.breath_min, self.breath)

    def _spread(self):
        """Water runs into an opening dug beside or under it: down and sideways, never up, FLOW tiles a second, each tile taken from the top
        row of the water it came from (so a pond drains into my tunnel). Started by a broken tile next to water, over when nothing lower is open."""
        new = self.broken[getattr(self, "_nspread", 0):]; self._nspread = len(self.broken); side = ((0, 1), (-1, 0), (1, 0))
        ops = (getattr(self, "_flow", None) or []) + [q for _, q in new if any(self.is_wet(q[0] + i, q[1] + j) for i, j in side)]
        if not ops: return
        def reach(todo, ok, ways, cap=4000):
            got = set()
            while todo and len(got) < cap:
                q = todo.pop()
                if q in got or not ok(*q): continue
                got.add(q); todo += [(q[0] + i, q[1] + j) for i, j in ways]
            return got
        air = lambda c, r: X0 <= c < X1 and r >= Y0 and not self.s(c, r)
        src = reach([(c + i, r + j) for c, r in ops for i, j in side], self.is_wet, side + ((0, -1),))       # the water in touch with the openings
        low = sorted((r, c) for c, r in reach(list(ops), air, side[1:] + ((0, -1),)) if not self.is_wet(c, r))      # where it can run to
        self._flown = min(4.0, getattr(self, "_flown", 0.0) + FLOW * DT); top = sorted(src, key=lambda q: q[1])
        while low and top and low[0][0] < top[-1][1]:
            if self._flown < 1.0: self._flow = ops; return
            (r, c), (a, b) = low.pop(0), top.pop(); self._flown -= 1.0
            self.wet[a - X0, b - Y0] = False; self.wet[c - X0, r - Y0] = True
        self._flow = None

    def _step(self, dt, way, jump, dig):
        self._water(dt)
        if self.in_water(): return self._swim(dt, way, jump, dig)
        self._out_jump = False
        acc = RUN / max(.05, T_FULL)
        if way: self.vx = max(-RUN, min(RUN, self.vx + way * acc * dt))
        elif not self.air: self.vx -= math.copysign(min(abs(self.vx), acc * 1.5 * dt), self.vx)
        if jump and not self.jump_held and not self.air: self.vy = V0; self.air = True; self.top_y = self.my
        self.jump_held = jump
        nx = self.mx + self.vx * dt
        if self.vx and not self.free(nx, self.my):
            if not self.air and self.free(nx, self.my + 1) and self.free(self.mx, self.my + 1): self.my += 1.0   # auto-step of one tile
            else: nx = self.mx; self.vx = 0.0
        self.mx = nx
        f = self.floor(self.mx, self.my)
        if self.air or self.my > f + 1e-6:
            if not self.air: self.air = True; self.vy = 0.0; self.top_y = self.my
            self.vy -= G * dt; ny = self.my + self.vy * dt
            if self.vy > 0 and not self.free(self.mx, ny): self.vy = 0.0; ny = self.my                       # head on a ceiling
            self.top_y = max(self.top_y, ny)
            if ny <= f:
                ny = f; self.air = False; self.vy = 0.0; drop = self.top_y - f
                if drop > FALL_FREE: d = round((drop - FALL_FREE) * FALL_PER); self.life -= d; self.falls.append((round(self.t, 2), round(drop, 1), d))
            self.my = ny
        if dig:
            tgt = self.target(dig)
            if tgt != self.dig_on: self.dig_on, self.dig_t = tgt, 0.0
            elif tgt is not None:
                self.dig_t += dt
                if self.dig_t >= DIG_S:
                    self.solid[tgt[0] - X0, tgt[1] - Y0] = False; self.broken.append((round(self.t, 2), tgt)); self.dig_on = None
        else: self.dig_on = None
        self._truth_step()
        self.t = round(self.t + dt, 6)


def _swim(self, dt, way, jump, dig):
    """In water (guesses, SWIM_*): slow sideways, slow sinking, jump held swims up; the head out with jump held gives one jump
    out of the water (onto a bank up to a jump high). FILM_WATER: one jump for each fresh press from the floor, sinking otherwise."""
    acc = RUN / max(.05, T_FULL); top = RUN * SWIM_X
    if way: self.vx = max(-top, min(top, self.vx + way * acc * dt))
    else: self.vx -= math.copysign(min(abs(self.vx), acc * dt), self.vx)
    self.vx = max(-top, min(top, self.vx))
    if not FILM_WATER:
        if jump and not self.head_under() and not getattr(self, "_out_jump", False): self.vy = V0; self._out_jump = True; self.air = True
        elif jump and self.head_under(): self.vy = max(self.vy, SWIM_UP) if self.vy < SWIM_UP else self.vy
        else: self.vy = max(-SWIM_FALL, self.vy - G * .25 * dt)
    elif jump and not self.jump_held and self.my <= self.floor(self.mx, self.my) + 1e-6: self._push = 0.0; self.vy = FILM_UP
    push = getattr(self, "_push", 9.0); self._push = push + dt if jump and push < FILM_HOLD else 9.0
    if FILM_WATER and self._push >= 9.0: self.vy = max(-FILM_FALL, self.vy - FILM_G * dt)
    self.jump_held = jump
    nx = self.mx + self.vx * dt
    if self.vx and not self.free(nx, self.my):
        if self.free(nx, self.my + 1) and self.free(self.mx, self.my + 1): self.my += 1.0
        else: nx = self.mx; self.vx = 0.0
    self.mx = nx
    ny = self.my + self.vy * dt; f = self.floor(self.mx, self.my)
    if self.vy > 0 and not self.free(self.mx, ny): self.vy = 0.0; self._push = 9.0; ny = self.my
    if ny <= f: ny = f; self.vy = 0.0; self.air = False
    else: self.air = True
    self.my = ny; self.top_y = self.my                                      # no fall damage in water
    if FILM_WATER and self.air and self.vy > 0 and not self.in_water(): self.vy *= FILM_OUT; self._push = 9.0
    if dig:
        tgt = self.target(dig)
        if tgt != self.dig_on: self.dig_on, self.dig_t = tgt, 0.0
        elif tgt is not None:
            self.dig_t += dt
            if self.dig_t >= DIG_S: self.solid[tgt[0] - X0, tgt[1] - Y0] = False; self.broken.append((round(self.t, 2), tgt)); self.dig_on = None
    else: self.dig_on = None
    self.t = round(self.t + dt, 6)


World._swim = _swim


def run(W, task, params, seconds=60.0):
    """The real loop, the real holds, one task. -> dict(outcome, seconds, got, seen, loop)."""
    st, ts = holds.make(); L = Loop(W, st, ts, mode="practice", board=Board(None), clock=lambda: W.t, orders={})
    L.set_task(task, **params); t0 = W.t; out = None
    while W.t - t0 < seconds and W.life > 0 and not L.frozen:
        # 21 Dec: this counted len(W.hist), which stops growing at 100: after 10 s every loop tick stepped the world TWICE (found by
        # the agent that built scenario.py), so the loop ran at 5 ticks a simulated second from there on (measured: a 150-tile walk took
        # 20.2 s before and 20.1 s after the fix: the world's own speed was not changed, the control was coarser). Counted by `applied` now.
        n = getattr(W, "applied", 0); L.tick()
        if getattr(W, "applied", 0) == n and not L.frozen: W.apply(W.last_cmd or {})
        ev = [e for e in L.events if e["event"] in ("done", "no outcome", "refused") and e.get("unit") == task]
        if ev: out = ev[-1]; break
    if out is None:
        return dict(outcome="dead" if W.life <= 0 else "cut by loop end", seconds=round(W.t - t0, 2), seen=None, loop=L)
    return dict(outcome=out["event"], seconds=out.get("seconds", round(W.t - t0, 2)), seen=out.get("seen"), loop=L)


def selftest():
    W = World(); r = run(W, "go", dict(way="east", tiles=20))                                            # 1. flat walk arrives
    assert r["outcome"] == "done", r; t_flat = r["seconds"]
    W = World(dict(profile=[0] * 15 + [2] * 10)); r = run(W, "go", dict(way="east", tiles=10, jump="never"))   # 2. a 2-tile step
    assert r["outcome"] == "no outcome" and W.mx < 3, (r, W.mx)
    W = World(dict(profile=[0] * 15 + [2] * 10)); r = run(W, "go", dict(way="east", tiles=10))
    assert r["outcome"] == "done" and W.my >= 2, (r, W.my)                                               #    the jump passes it
    W = World(dict(profile=[0] * 15 + [1] * 10)); r = run(W, "go", dict(way="east", tiles=10, jump="never"))
    assert r["outcome"] == "done" and W.my == 1, (r, W.my)                                               #    one tile: auto-step
    W = World(dict(profile=["S"] * 25, blocks=[(-1, -1)])); assert W.my == 0.0 and not W.air             # 3. a one-tile ledge holds me
    for _ in range(10): W.apply({})
    assert W.my == 0.0 and W.life == 100, (W.my, W.life)
    W = World(dict(profile=[0] * 25)); W.item = "pick"; r = run(W, "dig", dict(way="down", item="pick"))   # 4. down: the tiles under BOTH feet in turn
    assert r["outcome"] == "done" and [x[1] for x in W.broken] == [(-1, -1)] and W.my == 0.0, (r, W.broken)   #    one tile gone: the other still holds me
    r = run(W, "dig", dict(way="down", item="pick")); [W.apply({}) for _ in range(10)]                    #    (the dig ends on the change: let me land)
    assert r["outcome"] == "done" and [x[1] for x in W.broken] == [(-1, -1), (0, -1)] and W.my == -1.0, (r, W.broken, W.my)   # both gone: I sink one tile (drill d1, d2)
    W = World(dict(profile=[0] * 25)); W.item = "pick"                                                   #    a side column: 3 deep, I do not sink, then out of reach
    for _ in range(3): assert run(W, "dig", dict(way="down_east", item="pick"))["outcome"] == "done"
    assert [x[1] for x in W.broken] == [(1, -1), (1, -2), (1, -3)] and W.my == 0.0, W.broken
    r = run(W, "dig", dict(way="down_east", item="pick")); assert r["outcome"] == "no outcome" and len(W.broken) == 3, r
    W = World(dict(profile=[0] * 25, trees=[-1, 0])); W.item = "pick"; r = run(W, "dig", dict(way="down", item="pick"))  # 5. trees on both tiles under me block
    assert r["outcome"] == "no outcome" and not W.broken, r
    W = World(dict(profile=[0] * 25, trees=[0])); W.item = "pick"; r = run(W, "dig", dict(way="down", item="pick")); [W.apply({}) for _ in range(10)]
    assert r["outcome"] == "done" and [x[1] for x in W.broken] == [(-1, -1)] and W.my == 0.0, (r, W.broken, W.my)   #    a tree on one: the other goes, the tree's tile holds me
    W = World(dict(profile=[0] * 25)); W.item = "pick"; r = run(W, "descend", dict(tiles=3))              #    descend: straight down all the way, the sides never used
    assert r["outcome"] == "done" and W.my <= -3.0 and {x[1][0] for x in W.broken} == {-1, 0} and "sides used 0" in r["seen"], (r, W.my, W.broken)
    drop = FALL_FREE + CAL["fall_damage_measured"]["value"] / FALL_PER                                    # 6. the measured fall: 40
    W = World(dict(profile=[-int(round(drop))] * 25, blocks=[(-1, -1), (0, -1)])); W.solid[-1 - X0, -1 - Y0] = W.solid[0 - X0, -1 - Y0] = False
    W.my = 0.0; [W.apply({}) for _ in range(40)]
    assert W.falls and abs(W.falls[0][2] - CAL["fall_damage_measured"]["value"]) <= 5, W.falls
    W = World(dict(profile=[0] * 25)); [W.apply({}) for _ in range(40)]; assert W.life == 100              #    no fall, no damage
    print(f"world selftest: ALL OK (flat 20 tiles in {t_flat} s; fall of {W and drop:.0f} tiles -> {CAL['fall_damage_measured']['value']})")


if __name__ == "__main__":
    a = sys.argv[1:] or ["selftest"]
    if a[0] == "selftest": selftest()
