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
X0, X1, Y0, Y1 = -80, 200, -60, 40               # the grid
UNSEEN_DEPTH = int(v("unseen_depth"))            # a shaft whose floor was not in the picture: its floor this deep (assumption)
WAYC = {"down": 0, "down_west": -1, "down_east": 1}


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

    # ---- tiles
    def s(self, c, r):
        if not (X0 <= c < X1 and Y0 <= r < Y1): return r < Y0
        return bool(self.solid[c - X0, r - Y0])
    def feet(self, x): a = math.floor(x - 1 + 1e-6); return (a, a + 1)
    def floor(self, x, y):
        """The highest top of a solid tile under my two feet columns at or below height y."""
        best = Y0
        for c in self.feet(x):
            r = int(math.floor(y + 1e-6)) - 1
            while r >= Y0 and not self.s(c, r): r -= 1
            best = max(best, r + 1)
        return float(best)
    def free(self, x, y):
        for c in self.feet(x):
            for r in range(int(math.floor(y + 1e-6)), int(math.floor(y + 3 - 1e-6)) + 1):
                if self.s(c, r): return False
        return True

    # ---- the body interface
    def vitals(self): return dict(life=max(0.0, self.life), slain=self.life <= 0, night=False)
    def need(self, names): return []
    def freeze(self): self.frozen = True
    def picture(self): return None
    def x(self): return self.mx * TILE
    def y(self): return self.y0 - self.my
    def light(self): return 0.0, .3
    def allow_dark(self, seconds, why=""): pass
    def lit_is(self, word): return self.item == word
    def knock(self, t, span=.4): return None
    def reading(self, name):
        if name == "night": return Reading(True, False)
        if name == "life": return Reading(True, max(0.0, self.life))
        return Reading(False, None, f"'{name}' is not simulated at L0/L1")

    def target(self, way):
        """The tile the smart cursor's box would sit on pointing `way`, or None (no box)."""
        a, b = self.feet(self.mx); ft = int(round(self.my))
        if way in WAYC:
            def top(c):
                for r in range(ft - 1, ft - 1 - REACH_DOWN, -1):
                    if self.s(c, r): return None if (c in self.tree and not self.s(c, r + 1)) else (c, r)
                return None
            if way == "down":                                                  # the higher tile under either foot; level: the west one
                both = [t for t in (top(a), top(b)) if t]; return max(both, key=lambda t: (t[1], -t[0])) if both else None
            return top({"down_west": a, "down_east": b + 1}[way])
        if way in ("up_east", "up_west", "east", "west"):
            side = 1 if way.endswith("east") else -1; cols = [b + 1, b + 2, b + 3] if side > 0 else [a - 1, a - 2, a - 3]
            hi = 5 if way.startswith("up") else 3
            for k, c in enumerate(cols):
                for r in range(ft, ft + hi):
                    if self.s(c, r) and not (c in self.tree and not self.s(c, r + 1) and r == ft - 1): return (c, r)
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
    def patch(self, way, half=40):
        a, b = self.feet(self.mx); ft = int(round(self.my)); dx = {"down": 0, "down_west": -1, "down_east": 1}.get(way, 2 if "east" in way else -2)
        cx = b + (dx if dx >= 0 else dx + 1) if way in WAYC else (b + 1 if "east" in way else a - 1)
        rr = range(ft - 3, ft) if way in WAYC else range(ft, ft + 4)
        return np.array([[255.0 * self.s(c, r) for c in range(cx - 1, cx + 2)] for r in rr])

    def apply(self, c):
        if self.frozen or self.life <= 0: return
        self.last_cmd = dict(c)
        if self.t < self.lag - 1e-9: c = {}                                    # the body's first sweep: no key down yet
        legs, hand, ptr = c.get("legs") or {}, c.get("hand") or {}, c.get("pointer") or {}
        self.legq.append((self.t, legs))
        want = hand.get("item")
        if want and want != self.want_item: self.want_item, self.item_at = want, self.t
        if self.want_item != self.item and self.t - self.item_at >= SEL_S: self.item = self.want_item
        dig = bool(hand.get("use")) and self.item in ("pick", "pickaxe") and ptr.get("toward")
        for _ in range(SUB):                                                    # the game answers a legs key RESPONSE s late
            while len(self.legq) > 1 and self.legq[1][0] <= self.t - RESPONSE + 1e-9: self.legq.pop(0)
            lg = self.legq[0][1] if self.legq[0][0] <= self.t - RESPONSE + 1e-9 else {}
            way = {"east": 1, "west": -1}.get(lg.get("move"), 0); jump = bool(lg.get("jump"))
            self._step(DT / SUB, way, jump, ptr.get("toward") if dig else None)
        self.hist = (self.hist + [(round(self.t, 3), self.x())])[-100:]; self.applied = getattr(self, "applied", 0) + 1

    def _step(self, dt, way, jump, dig):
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
        self.t = round(self.t + dt, 6)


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
