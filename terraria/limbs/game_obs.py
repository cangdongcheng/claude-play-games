"""game_obs.py   the live game in the brains' language: Game.sense() State -> percept.Obs, and percept.Act -> world.Intent.
With it the troubleshooting loop (troubleshoot.Loop) and the fighter (fighter.Fighter), built and benched in scenarios.py and
fightsim.py, run on the real game, or on an old film, unchanged (system review, 19 Dec).

    see = Seer(weapon=fightsim.WEAPONS["shortsword"], mode="hunt")
    o = see.obs(state)            # each tick, after game.sense()
    i = see.intent(brain.step(o)) # None: a longer act (seal, dig_in, ...) for the skills of the body, see Act.do
    game.act(i)

What the live senses cannot give keeps the Obs default: no lava (ground.py does not tell it from water), no shots, no task progress.
State y grows DOWN (screen rows); Obs dy grows UP. Creatures get ids here, by the nearest one last tick (the tracker gives none).
"""
import math
import numpy as np
from percept import Obs, Seen, Act, STEP, REACH
from world import DARK, SOLID, WHIP, TORCH

NEAR = 8.0                                  # tiles within which a creature is near enough to read (as in the benches)
MATCH = 2.5                                 # tiles a creature may move between two looks and keep its id
HIT = 3.0                                   # a life drop bigger than this is a hit (the reader wobbles by 1-2)


class Seer:
    def __init__(self, weapon=None, mode="hunt", weapon_slot=WHIP, night=False, task=None):
        self.weapon, self.mode, self.slot, self.night, self.task = weapon, mode, weapon_slot, night, task
        self.prev_life = None; self.ids = {}; self.next_id = 0; self.light = []; self.walls = {-1: 99.0, 1: 99.0}; self.home = None

    # ---- State -> Obs -----------------------------------------------------------------------------------------------------
    def obs(self, st, surface=None, goal_x=None):
        hit = self.prev_life is not None and st.life < self.prev_life - HIT; self.prev_life = st.life
        knock = (1 if st.vx > 0 else -1) if hit and abs(st.vx) > 2.0 else None       # thrown sideways right after a hit
        if st.grid is not None:
            self.light, self.walls = self.read_grid(st)
        place = ("surface" if surface else "cave") if surface is not None else "cave"
        return Obs(t=st.t, pos=st.x, y=0.0 if st.ground else max(0.0, -st.vy * .1), life=st.life, hit=hit, knock=knock, seen=self.name(st),
                   light=self.light, walls=self.walls, torch_n=st.torches, weapon=self.weapon, place=place, night=self.night,
                   task=self.task, mode=self.mode, goal=None if goal_x is None else goal_x - st.x)

    def name(self, st):
        """Keep each creature's id from tick to tick by the nearest one last time."""
        out, ids = [], {}
        for (x, y, vx, vy) in st.foes:
            best = min(self.ids.items(), key=lambda kv: math.hypot(kv[1][0] - x, kv[1][1] - y), default=None)
            if best and math.hypot(best[1][0] - x, best[1][1] - y) < MATCH and best[0] not in ids: k = best[0]
            else: k = self.next_id; self.next_id += 1
            ids[k] = (x, y); dx, dy = x - st.x, st.y - y
            out.append(Seen(k, round(dx, 2), round(dy, 2), "creature" if abs(dx) < NEAR else "unknown"))     # the live eyes give no names yet
        self.ids = ids
        return out

    def read_grid(self, st):
        """Light: the share of readable (not DARK) tiles in each column from my head to my feet. Walls: the nearest solid column there."""
        g, (c0, r0) = st.grid, st.at; rows = [int(math.floor(st.y)) - k - r0 for k in range(3)]
        rows = [r for r in rows if 0 <= r < g.shape[0]]
        light = []
        for i in range(int(2 * REACH / STEP) + 1):
            c = int(math.floor(st.x + (-REACH + i * STEP))) - c0
            light.append(float(np.mean([g[r, c] != DARK for r in rows])) if rows and 0 <= c < g.shape[1] else 0.0)
        walls = {}
        for side in (-1, 1):
            d = 99.0
            for k in range(1, 13):
                c = int(math.floor(st.x)) + side * k - c0
                if not (0 <= c < g.shape[1]): break
                if rows and all(g[r, c] == SOLID for r in rows[:2]): d = k - .5; break
            walls[side] = d
        return light, walls

    # ---- Act -> Intent ----------------------------------------------------------------------------------------------------
    def intent(self, a):
        """What the body does this tick; None for a longer act the skills carry out (a.do: seal, dig_in, inspect, fix, ...)."""
        from world import Intent
        if a.do and a.do not in ("task", "wait"): return None
        i = Intent(side=0 if abs(a.move) < .2 else (1 if a.move > 0 else -1), up=bool(a.jump))
        if isinstance(a.use, tuple):
            i.slot, i.aim, i.use = self.slot, (a.use[0], -a.use[1]), True     # Obs dy up -> Intent dy down
        elif a.use == "torch":
            i.slot, i.aim, i.use = TORCH, (0.0, -1.0), True                   # the tile at my body: a torch stands where I stand
        elif a.use == "hold":
            i.slot = TORCH
        return i
