"""game_obs.py   the live game in the brains' language: Game.sense() State -> percept.Obs, and percept.Act -> world.Intent.
With it the troubleshooting loop (troubleshoot.Loop) and the fighter (fighter.Fighter), built and benched in scenarios.py and
fightsim.py, run on the real game, or on an old film, unchanged (system review, 19 Dec).

    see = Seer(weapon=fightsim.WEAPONS["shortsword"], mode="hunt")
    o = see.obs(state)            # each tick, after game.sense()
    i = see.intent(brain.step(o)) # None: a longer act (seal, dig_in, ...) for the skills of the body, see Act.do
    game.act(i)

What the live senses cannot give keeps the Obs default: no lava (ground.py does not tell it from water), no shots, no task progress.
Drops (where the ground ends) come from the tile grid: read_grid().
State y grows DOWN (screen rows); Obs dy grows UP. Creatures get ids here, by the nearest one last tick (the tracker gives none).
"""
import math
import numpy as np
from percept import Obs, Seen, Act, STEP, REACH
from world import DARK, SOLID, EMPTY, PLATFORM, WATER, WHIP, TORCH

NEAR = 8.0                                  # tiles within which a creature is near enough to read (as in the benches)
MATCH = 2.5                                 # tiles a creature may move between two looks and keep its id
DEEP = 5                                    # rows of nothing under a column: I could not jump back up (a jump climbs about 3)
HIT = 3.0                                   # a life drop bigger than this is a hit (the reader wobbles by 1-2)


class Seer:
    def __init__(self, weapon=None, mode="hunt", weapon_slot=WHIP, night=False, task=None):
        self.weapon, self.mode, self.slot, self.night, self.task = weapon, mode, weapon_slot, night, task
        self.prev_life = None; self.ids = {}; self.next_id = 0; self.light = []; self.walls = {-1: 99.0, 1: 99.0}; self.hazards = []; self.home = None

    # ---- State -> Obs -----------------------------------------------------------------------------------------------------
    def obs(self, st, surface=None, goal_x=None):
        hit = self.prev_life is not None and st.life < self.prev_life - HIT; self.prev_life = st.life
        knock = (1 if st.vx > 0 else -1) if hit and abs(st.vx) > 2.0 else None       # thrown sideways right after a hit
        if st.grid is not None:
            self.light, self.walls = self.read_grid(st)
        place = ("surface" if surface else "cave") if surface is not None else "cave"
        return Obs(t=st.t, pos=st.x, y=0.0 if st.ground else max(0.0, -st.vy * .1), life=st.life, hit=hit, knock=knock, seen=self.name(st),
                   light=self.light, walls=self.walls, hazards=self.hazards, torch_n=st.torches, weapon=self.weapon, place=place, night=self.night,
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
        """From the tiles I can read (grid[row, col] = tile (at[0] + col, at[1] + row); y down; my place is the middle of my feet,
        so the row I stand on is round(y) and my body is the rows above it):
          light    the share of readable (not DARK) tiles of my body's height in each column
          walls    the nearest column where my body does not fit (its two lowest rows solid)
          hazards  where the ground ends: a column with no floor for DEEP rows (a fall I could not jump back out of), seen to the
                   bottom of that depth (a DARK cell in the way = not known, so not reported: an edge is only seen where it is lit)"""
        g, (c0, r0) = st.grid, st.at; H, W = g.shape; fr = int(round(st.y)) - r0
        body = [r for r in (fr - 1, fr - 2, fr - 3) if 0 <= r < H]
        col = lambda dx: int(math.floor(st.x + dx)) - c0
        light = []
        for i in range(int(2 * REACH / STEP) + 1):
            c = col(-REACH + i * STEP)
            light.append(float(np.mean([g[r, c] != DARK for r in body])) if body and 0 <= c < W else 0.0)
        walls, hazards = {}, []
        for side in (-1, 1):
            walls[side] = 99.0; start = None
            for k in range(1, int(REACH) + 1):
                c = col(0) + side * k
                if not (0 <= c < W): break
                near = (c + c0) - st.x if side > 0 else st.x - (c + c0 + 1)          # tiles from me to this column's near side
                if len(body) >= 2 and g[body[0], c] == SOLID and g[body[1], c] == SOLID:
                    walls[side] = round(max(0.0, near), 2); break
                below = [g[r, c] for r in range(fr, fr + DEEP) if 0 <= r < H]
                if len(below) < DEEP or DARK in below: break                           # cannot see whether the ground goes on
                floor = any(v in (SOLID, PLATFORM) for v in below[:1])
                if start is None and all(v in (EMPTY, WATER) for v in below): start = near
                elif start is not None and floor:
                    end = near; hazards.append(tuple(sorted((side * start, side * end))) + ("drop",)); start = None; break
            if start is not None: hazards.append(tuple(sorted((side * start, side * 60.0))) + ("drop",))
        self.hazards = hazards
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
