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
  22 Dec afternoon (self-consistency, debugging; a simulator cannot test seeing):
    rehearse.py new SEED --goal "what=... why=... limit=... measure=... predict=..." [--sheet FILE] [--world surface]
                                         the goal and its sheet exactly as `live.py goal set ... sheet=FILE` (goalrec), attached to each
                                         step's loop as live.py run_loop attaches it (goalrec.attach / first_check / pilot_remark)
    rehearse.py new SEED --swarm         that seed's swarm world, goal and sheet, to replay it alone step by step
    rehearse.py goal ARGS                `live.py goal ARGS` on the rehearsal's record and clock (judge, sheet, show ...)
    rehearse.py plan FILE                a whole plan without me in between; the self-consistency report; exit 1 on a refusal or idle
    rehearse.py swarm [N] [--seed0 K] [--verbose]   N seeded day walks east 200 with surprises; endings counted, failing seeds named
    rehearse.py calib [TILES]            one go on flat open ground (the flight: 45 tiles in 6.8 s)
  22 Dec night (the ocean quiz, claude_67):
    rehearse.py ocean FILE SEED0 N [--start day|night] [--verbose]   N seeds of the 20-minute ocean quiz played by a plan
                                         (plans/quiz_ocean.json): 3,000 tiles of surface with ponds, trunks, dips, chasms; the scene
                                         reading and Demon Eyes on; tiles gained, deaths, time by line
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
LIT tiles (no picture is read: sight.py's own misreadings are NOT rehearsed), things lit and on screen (a plain name within NUMBERS "named",
else "something"), my place, what I carry, and runs/rehearse_last.png (16 px tiles, unlit black). Lines marked "(truth, not shown live)"
are for the score only. Not modelled: chests, rope climbing, background walls (a torch "beside" uses world.py's floor rule), Demon Eyes,
other creatures, life regeneration, ore, the map and minimap, sound, the game's names other than the few here, my own pointer."""
import time
import heapq, io, json, math, os, pickle, random, re, shlex, sys, time, contextlib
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
import scenario, foes, holds, goalrec, readers, kills, types
from loop import Loop
from spine import Board
# 22 Dec: breath and drowning by the wiki (terraria.wiki.gg Breath_meter, Drowning; read 22 Dec): 200 breath, 1 lost every 7 ticks =
# 23.33 s; refilled 3 a tick = 1.11 s from empty; at 0 breath 2 life every 7 ticks = 17.14 a second. world.py's own guesses (23 s,
# refill 3 s, 10 a second) stay for its other users; the rehearsal's world uses these (set before any World, as X0..Y1 above).
world.BREATH_S, world.DROWN = 200 * 7 / 60.0, 2 * 60 / 7.0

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
    # 24 Dec: was one number for everything ("close": 8, a guess about my eye). A thing the look's reader knows by its own picture (known.py,
    # knowledge/known_things.json) is named wherever it is lit and in the frame
    "named":        ({"Life Crystal": 70.0, "Pot": 0.0, "*": 8.0}, "measured film (Life Crystal: 17 finds first seen at a median of 17 tiles, up to about 59, the frame's corner is 69 off; marked down to brightness 2 of 255); GUESS (*: my eye in a 16 px picture)",
                     "tiles within which a lit thing on the screen is named in a look; beyond it, or 0: 'something'"),
    "shaft_fall":   (12.0, "GUESS", "tiles down an OPEN shaft (sky over it) the sky's light reaches; world.SKY_FALL (4) under rock"),
    "throw_v":      (8.0, "GUESS", "tiles/s a thrown torch leaves my hand sideways"),
    "torches":      ((15, 40), "GUESS", "torches carried at the start (seeded)"),
    "graveyard":    (2.0, "GUESS", "night start: zombie rate times this, cap times 1.5 (scenario.py's placeholders 1/8 s, 6)"),
    "day_slime_cap": (2, "GUESS", "surface slimes near me by day (scenario.py has 3, a placeholder)"),
    "pot_loot":     ("torches 3-8 40%, rope 10-20 20%, potion 20%, nothing 20%", "GUESS", "what a pot gives"),
    "breath_s":     (200 * 7 / 60.0, "wiki", "Breath_meter: 200 breath, 1 lost every 7 ticks = 23.33 s"),
    "refill_s":     (1.11, "wiki", "Breath_meter: 3 breath a tick back, 1.11 s from empty to full"),
    "drown_hp_s":   (2 * 60 / 7.0, "wiki", "Drowning: 2 life every 7 ticks = 17.14 a second at 0 breath"),
    "waist_row":    (1.0, "GUESS", "the `wet` reading (minimap, waist deep or more): water in my body's second row (feet + 1); body 3 rows"),
    "lake_w":       ((4, 60), "the brief", "surface lake width, tiles (the task: 4 to 60)"),
    "lake_d":       ((2, 12), "GUESS", "surface lake depth, tiles; the flight's desert lake looked 6-8 deep (film claude_65, by eye)"),
    "pit_d":        ((2, 6), "the brief", "surface pit depth (swarm); 2 wide"),
    "wall_h":       ((3, 10), "GUESS", "a surface wall's height, 2 wide; a jump is 6.13 high (world_calib.json)"),
    # 22 Dec evening (rehearsal of the slime quiz, plans/quiz_T3_*.json): the loop counts pickups from body.text_events(); this world
    # had none, so `count.Gel` never moved. A slime killed by my sword = one pickup event of 1-2 Gel, picked up at once.
    # 23 Dec (knowledge/abilities.json rules_found_live 6 and 9; deaths 92-94)
    "roof_seen":    (1 / 3.0, "measured n=3 (few)", "deaths.md 94: 'the roof warning held once in three approaches' to one hill: the share of cave mouths the ahead sense sees"),
    "fault_per_s":  (1 / 120.0, "GUESS", "sense faults a second of play where a world has faults on; live 23 Dec: several in about an hour of play, not counted"),
    "fault_s":      ((3.0, 5.0), "measured n=1", "how long a fault lasts: death 94, a reading stalled 3-5 s with a key held"),
    "gel_per_kill": ((1, 2), "GUESS", "Gel a slime drops (my memory of the wiki's Green Slime: 1-2, NOT read 22 Dec); picked up at once (GUESS: the sword kills within its reach)"),
}
N = {k: v[0] for k, v in NUMBERS.items()}
# 22 Dec night (the ocean quiz): the Demon Eye of the ocean worlds (RehearseWorld._eyes). px/tick x 60 / 16 = tiles/s.
EYE = {
    "dmg":     (18.0, "wiki", "terraria.wiki.gg/wiki/Demon_Eye (read 22 Dec): damage 18 pre-Hardmode Classic"),
    "hits":    (12, "derived", "wiki life 60 / my Wooden Sword's 5 a hit (zombie_calib, n 9)"),
    "vx":      (4 * 60 / 16.0, "GUESS", "15 t/s top speed sideways: my memory of the game's Demon Eye AI (4 px/tick), NOT read; the player: faster than I run"),
    "vy":      (1.5 * 60 / 16.0, "GUESS", "5.6 t/s up/down: memory of the AI (1.5 px/tick), not read"),
    "ax":      (.1 * 3600 / 16.0, "GUESS", "22.5 t/s^2: memory of the AI (.1 px/tick^2), not read"),
    "ay":      (.04 * 3600 / 16.0, "GUESS", "9 t/s^2: memory of the AI (.04 px/tick^2), not read"),
    "w":       (1.6, "GUESS", "box width in tiles"), "h": (1.4, "GUESS", "box height in tiles"),
    "throw_v": (10.0, "GUESS", "t/s it is thrown back by my sword"),
    "per_s":   (1 / 25.0, "GUESS", "arrivals a second at night near me (not counted)"),
    "cap":     (2, "GUESS", "eyes alive near me at most"),
}
# 23 Dec night: the day's slimes as the films show them (knowledge/slime_hunt_live.json; the sections `supply`, `kills`, `sim_should_use`), only in a
# world that asks for them (film_slimes(W): the hunt families). The general placeholder (day_slime_per_s, day_slime_cap) stays elsewhere.
FILM = {
    "per_min":   (dict(new=2.49, patrol=1.64, stand=1.28), "measured n=10, 8, 18 film", "slimes coming into view a minute by day: walking over new ground / back and forth on one patch / standing"),
    "first":     (dict(new=[39, -13, -28, 47, 31, 60, 34, 43.6, 51], patrol=[58, 24, 59.5, 51, 52, 46, 48, 52],
                       stand=[55, 52, 21, 48, 57, 54, 43, 50, 60, 50, 45, 51.5, 56, 57, 57.6, 43.6, 45, 43.6]), "measured n=9, 8, 18 film",
                  "tiles away when first seen. new: + ahead of my walk, - behind it (my way from the films' key logs: 2 of 9 behind); the tenth, 4 tiles, left out: 'slime far below'. patrol, stand: either side"),
    "in_view":   (3, "measured film", "at most this many in view at once"),
    "asleep":    (62.0, "GUESS", "tiles: a slime farther than the view's edge (60) does not move; within it, it follows (film: 20 tiles behind after 2.6 s, out of view by 12 s)"),
    "gone":      (100.0, "GUESS", "tiles: farther than this the game has taken it away (the game's own rule not read)"),
    "plain":     (3 / 11.0, "measured n=11 film", "share of the plain green ones, killed by 1-2 hits"),
    "life":      (dict(plain=(14, 14), other=(22, 25)), "wiki (Green Slime 14); measured film (22-25, by the sum of the damage numbers)", "life points"),
    "my_dmg":    (dict(sword=(5, 8), shortsword=(3, 5)), "measured film", "my damage a hit: Wooden Sword / Copper Shortsword (its thrust is not modelled: the sword's swing is used)"),
    "dmg":       ([5, 6, 7, 7, 8, 9], "measured n=16 film (median 7, 5-9)", "life a touch takes from me"),
    "rest":      ((2.0, 2.5), "measured film", "seconds on the ground between hops"),
    "toward":    (24 / 25.0, "measured n=25 film", "share of hops toward me (foes.py). The wiki says a green or blue slime is passive by day until hurt; the films do not show that"),
    "still":     ((10.0, 10.0), "GUESS", "under this many tiles gained in this many seconds I stand; new ground: a column of this run reached for the first time in that time"),
    # what the kill counter is given (marks reader, text reader): computed 23 Dec night over kills_test.windows() without the 'cam' ones: 32 kills,
    # 556 s of weapon in use, 233 signs = 7.3 a kill; the windows with no kill (162 s in use) give the signs of nothing
    "mark_false": (25 / 161.7, "measured film", "a second of use: a bar tracked that is no kill's (a creature still alive, or nothing), lost again"),
    "mark_reads": ([4, 6, 3, 3, 4, 1, 1, 1, 1, 3, 1, 4, 1, 1, 1, 1, 3, 6, 2, 3, 2, 1, 1, 5, 1, 9, 3, 14, 7, 9], "measured n=30 film", "readings such a track lasts"),
    "mark_miss":  (.13, "GUESS", "a reading in which a hurt creature's bar is lost and found again as another: set so that a kill's own marks lost come to about the film's 2.1"),
    "text_false": (dict(damage_dealt=38 / 556.0, coin=18 / 556.0), "measured film", "a second of use: a damage number with no mark beside it / a coin line"),
    "drop_read":  (16 / 19.0, "measured n=19 film", "a slime's kill whose Gel line is read"),
    "hit_read":   (.9, "GUESS", "a damage number of mine read"),
}
# My life coming back by itself (terraria.wiki.gg/wiki/Health_regeneration, read 23 Dec; wiki, not measured): seconds since the last damage ->
# life a second standing still / moving, for a maximum of 100 life and nothing worn. Using an item is not moving.
REGEN = ((60, 2, 1), (50, 2, .5), (40, 1.5, .5), (30, 1.5, .5), (25, 1, .5), (20, 1, .5), (15, .5, .5), (10, .5, 0))
# The zombie of the ocean worlds walks at the measured median 3.73 t/s (zombie_calib.json, n 4, a lower bound in game seconds);
# scenario.V keeps its 3.0 for every older test: OCEAN_ZOMBIE is set only while an ocean run plays (ocean_run).
OCEAN_ZOMBIE = 3.73
THINK_S, FOUND_S, RESPAWN_S = N["think_s"], N["found_s"], N["respawn_s"]
TO_TASK = 2.4        # step.py (measured 21 Dec): loop started -> first task; the game runs meanwhile
SKY = world.SKY_LIT
VIEW_C, VIEW_R = 60, 34          # a 1920 x 1080 screen at 16 px: 120 x 67.5 tiles, me in the middle
KIND = dict(travel="travel", go="travel", ladder="travel", bridge="travel", explore="travel", ride="travel", mount="travel", descend="digging", dig="digging", tunnel="digging",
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
        self._nbroken = 0; self._nplace = 0; self.dmg = []; self.mouths = []; self.faults = None; self.xoff = 0.0

    # ---- the bar: what I carry (the game's names are not modelled: a word per slot)
    def bar(self):
        c = getattr(self, "carry", {}); b = {"1": "sword", "2": "pick", "3": "axe"}
        if c.get("torch", 0) > 0: b["4"] = "torch"
        if c.get("dirt", 0) > 0: b["5"] = "dirt"
        if c.get("platform", 0) > 0: b["6"] = "wood platform"
        it = getattr(self, "items", {})
        if it.get("rope"): b["9" if "6" in b else "6"] = "rope"
        if it.get("potion"): b["7"] = "Lesser Healing Potion"
        if it.get("crystal"): b["8"] = "Life Crystal"
        return b

    # ---- sense faults (off unless add_faults): one at a time, seeded. stall: the tick waits, the world runs on under the last keys; slide:
    # the land's slide reads zero, so the tiles walked meanwhile are never counted; blank: every named reading unknown, the view the old one
    def x(self): return self._slid if self.fault("slide") else (self.mx - self.xoff) * world.TILE
    def fault(self, kind): f = getattr(self, "faults", None); return bool(f and f["kind"] == kind and self.t < f["until"])
    def _fault_tick(self, c):
        f = self.faults
        if self.t < f["until"] or self._smart_busy: return
        if f["kind"] == "slide": self.xoff = self.mx - self._slid / world.TILE
        f["kind"] = None
        if f["rng"].random() >= f["per_s"] * world.DT: return
        n, k = f["rng"].uniform(*N["fault_s"]), f["rng"].choice(("stall", "slide", "blank"))
        self._slid = self.x(); f.update(kind=k, until=self.t + n); f["log"].append((round(self.t, 1), k, round(n, 1)))
        while self.fault("stall") and self.life > 0: self.apply(c)

    # ---- the told readings (readers.FRESH), the loop's needs
    def need(self, names):
        out = []
        for n in names:
            # 23 Dec: as the live body (bodies.need): names stay known while this run holds a bar map from an earlier telling. Here
            # they went stale 120 s into a loop, which only a loop longer than that can meet: the first sheet-driven walk lost its
            # pick at a trunk 150 s in.
            if n == "names": ok = self._fresh("names", 1e9) is not None
            elif n == "sight":
                ok = (not self.is_night()) or self._fresh("blind", 5.0) is False
                b = self.told.get("blind")
                if not ok and b is not None and b[1] >= getattr(self, "loop_t0", 1e18):      # a telling of this loop holds while the light does (bodies.sight_kept)
                    import bodies
                    ok, why = bodies.sight_kept(b[0], getattr(self, "told_lit", None), *bodies.lit_best(getattr(self, "lits", []), self.light()))
                    if not ok: out.append((n, "night: " + why)); continue
            elif n == "enemy": ok = self._fresh("enemy", 2.0) is not None
            # 22 Dec: a reading with no fast reader live (readers.LOOK_ONLY: ground, position, ...) is known only when a look told it
            # within readers.FRESH; here it was always "known", so `walk` (units.Walk needs ground) could never be refused as live.
            elif n in readers.LOOK_ONLY: ok = self._fresh(n, readers.FRESH.get(n, readers.FRESH_DEFAULT)) is not None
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
        if self.is_night():                     # night_dim [(from column, to column, light)]: how dark the open surface is there by night
            s = next((v for a, b, v in getattr(self, "night_dim", ()) if a <= c <= b), s)
        if y >= p: return s
        if y >= self.top_of(c): return s * max(0.0, 1.0 - (p - y) / N["shaft_fall"])
        r = int(math.floor(y)); best = max(0.0, 1.0 - (p - y) / world.SKY_FALL)                 # in at a cave's mouth too, as far as down a shaft
        for k in (1, -1):
            for d in range(1, int(N["shaft_fall"])):
                if self.s(c + k * d, r): break
                if r >= self.top_of(c + k * d): best = max(best, 1.0 - d / N["shaft_fall"]); break
        return s * best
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

    def roofed(self): return not self.on_surface()

    # ---- water: the `wet` reading (live: the minimap beside my icon, waist deep or more) from the world's truth; breath by the wiki
    def waist_wet(self):
        a, b = self.feet(self.mx); r = int(math.floor(self.my + N["waist_row"]))
        return any(world.X0 <= c < world.X1 and world.Y0 <= r < world.Y1 and self.wet[c - world.X0, r - world.Y0] for c in (a, b))
    def reading(self, name):
        if self.fault("blank"): return world.Reading(False, None, "no reading (a sense fault)")
        if name == "wet":
            w = bool(self.waist_wet()); return world.Reading(True, {"wet": w, "depth": ("head" if self.head_under() else "waist") if w else None})
        if name == "in_sight": return world.Reading(True, [dict(what=n, dx=dx, dy=dy) for n, dx, dy, truth, _ in things_seen(self) if truth[0] == "crystal" and n != "something"])      # the known things of a look (knowledge/known_things.json), as `named` gives them; live: nobody tells it yet
        if name == "scene" and getattr(self, "scene_on", False): return world.Reading(True, self.scene_truth())
        return super().reading(name)

    # 22 Dec night (the ocean quiz, docs: holds.Go): live, the remembered scene (scene.read) reads ground heights round me; the sim had
    # no "scene" reading, so no walk here ever met Go's wall / pit marks or a drop read from the picture. scene_on (the ocean worlds
    # only; every older test keeps its world) gives it from the truth, as scene.read's codes: + a rise (9 = a wall above my jump), - a
    # drop whose floor is LIT within scene.BOTTOM (9) rows, -9 = lit at my level, no lit floor under it (live: "a pit as deep as I can
    # see"), None = my level not lit.
    def scene_truth(self):
        import scene
        a, b = self.feet(self.mx); ft = int(round(self.floor(self.mx, self.my + .01))); g = {}      # from the ground under me (a jump's height is not a drop)
        for dx in range(-scene.SPAN, scene.SPAN + 1):
            c = (b if dx >= 0 else a) + dx
            if not (world.X0 <= c < world.X1) or not self.seen_tile(c, ft + 1): g[dx] = None; continue
            if self.s(c, ft):
                k = 0
                while self.s(c, ft + k) and k <= scene.JUMP + 1: k += 1
                g[dx] = 9 if k > scene.JUMP else k; continue
            h = -9
            for k in range(1, scene.BOTTOM + 1):
                if self.holds_me(c, ft - k) or (self.wet[c - world.X0, ft - k - world.Y0] if world.Y0 <= ft - k < world.Y1 else False):
                    h = -(k - 1) if self.seen_tile(c, ft - k + 1) or self.seen_tile(c, ft - k) else -9; break
            g[dx] = 0 if dx == 0 and h is not None and abs(h) <= 1 else h
        return dict(ground=g, things=[])

    # Demon Eyes (wiki terraria.wiki.gg/wiki/Demon_Eye, read 22 Dec: life 60, damage 18 Classic, "follows the player, and bounces off
    # blocks", surface at night). Its speed is NOT on the wiki: EYE (below) holds my memory of the game's code (not read) and the
    # player's word (holds.py: "the eyes are faster than I am"). Simulated only where eyes_on is set (the ocean worlds).
    def enemies(self): return super().enemies() + [e for e in getattr(self, "eyes", []) if e.alive]

    def _foes(self, dt):
        super()._foes(dt)
        if getattr(self, "eyes_on", False): self._eyes(dt)

    def _eyes(self, dt):
        E = {k: v[0] for k, v in EYE.items()}; t = self.t; eyes = self.eyes = getattr(self, "eyes", [])
        for e in eyes:
            if e.alive and abs(e.x - self.mx) > 110: e.alive = False
        if self.is_night() and self.near_surface() and self.life > 0 and sum(e.alive for e in eyes) < E["cap"] and self.srng.random() < E["per_s"] * world.DT:
            x = self.mx + self.srng.choice((-1, 1)) * self.srng.uniform(32.0, 40.0); c = int(math.floor(x))
            if world.X0 + 6 <= c < world.X1 - 6:
                z = scenario.Zombie(x, self.surface_y(c) + self.srng.uniform(8, 14), self.next_uid, E["w"], E["h"], int(E["hits"]))
                z.kind = "demon eye"; self.next_uid += 1; eyes.append(z)
        cx, cy = self.mx, self.my + 1.5
        for e in eyes:
            if not e.alive: continue
            if t >= e.stun_until:
                ex, ey = e.x, e.y + e.h / 2
                e.vx = max(-E["vx"], min(E["vx"], e.vx + math.copysign(E["ax"], cx - ex) * dt))
                e.vy = max(-E["vy"], min(E["vy"], e.vy + math.copysign(E["ay"], cy - ey) * dt))
            nx, ny = e.x + e.vx * dt, e.y + e.vy * dt
            if not self.sfree(nx, e.y, e.w, e.h): e.vx = -e.vx * .5; nx = e.x                 # bounces off blocks
            if not self.sfree(e.x, ny, e.w, e.h) or self.wet_at(e.x, ny): e.vy = -e.vy * .5; ny = e.y   # cannot enter water (wiki)
            e.x, e.y = nx, ny
        bl = self._blade()
        if bl:
            key, side, meets = bl
            for e in eyes:
                if e.alive and e.hit_by != key and meets(e.box()):
                    e.hit_by = key; e.hits += 1; self.sword_hits.append((round(t, 2), "e%d" % e.uid, 5))
                    if e.hits >= e.hpk: e.alive = False; self.kills.append((round(t, 2), "e%d" % e.uid)); continue
                    e.vx = side * E["throw_v"]; e.stun_until = t + .3
        if t >= self.imm_until and self.life > 0:
            for e in eyes:
                if e.alive and foes.overlap(self.mebox(), e.box()):
                    self.life -= E["dmg"]; self.imm_until = t + self.N.immune
                    self.kb_dir = 1 if self.mx > e.x else (-1 if self.mx < e.x else self.rng.choice((-1, 1)))
                    self.kb_v = self.N.draw(self.N.kb, self.rng) / self.N.kb_s; self.kb_until = t + self.N.kb_s
                    self.knocks.append((t, "east" if self.kb_dir > 0 else "west"))
                    self.hit_log.append(dict(t=round(t, 2), uid=e.uid, kind="demon eye", d=E["dmg"], unseen=True))
                    e.vx = -e.vx; break

    def wet_at(self, x, y):
        c, r = int(math.floor(x)), int(math.floor(y))
        return world.X0 <= c < world.X1 and world.Y0 <= r < world.Y1 and bool(self.wet[c - world.X0, r - world.Y0])
    # 22 Dec night (travel_test E): the view had no minimap witness ("mm", view.water_ahead), so no walk in the rehearsal ever saw
    # water ahead and every lake was met by walking in. Live, the minimap is the game's tile data, lit or not: here the world's
    # truth for the columns from where the view was read, "water" where water lies within 3 rows of my feet's row, else 0;
    # the first column is my icon (blind). Sight's water bodies ("wet") stay absent: the sim's sight is not modelled for water.
    MM_SPAN = 40
    def seen_tile(self, c, r): return bool(self.film) and r >= self.prof.get(c, 0) and not self.is_night() or super().seen_tile(c, r)      # open land by day: lit
    DIRS, SHIFTS = {"up_west": (-1, 1), "up_east": (1, 1), "up": (0, 1)}, 3
    def undiggable(self, c, r): return self.rooted(c, r)
    def target(self, way):
        """In the hunt's worlds a stair's box is shaft_test's: live it rose about 1 tile for each tile on (film claude_66); world's own took the riser away."""
        if self.film and way in self.DIRS: import shaft_test; return shaft_test.StairWorld.target(self, way)
        return super().target(way)
    def _still_top(self):
        """groundline.from_world's `top` for a land that does not change (the films' slimes' worlds: nothing is dug or laid there)."""
        k = (len(self.broken), len(self.plat))
        if getattr(self, "_nb", (None,))[0] != k:
            S = self.solid | self.wet; self._nb = k, np.maximum.accumulate(np.where(S, np.arange(S.shape[1]), -1), axis=1).tolist()
        nb, X0, Y0 = self._nb[1], world.X0, world.Y0; return lambda c, r: nb[c - X0][r - Y0] + Y0
    def view(self):
        if self.fault("blank"): return getattr(self, "_seen", None)
        v = self._seen = super().view()
        if v is None or "mm" in v: return v
        x = v["mx"]; a, b = self.feet(x); ft = int(round(self.y0 - v["y"]))
        def code(c):
            # from the top down, the first tile that is something (23 Dec, live: three blocks laid over the lake's edge read as ground on
            # the minimap, its water began three columns further on: 45 -> 42 wide, runs/20261223_013403_loop, 013552_look)
            for r in range(ft + 1, ft - 4, -1):
                if not (world.X0 <= c < world.X1 and world.Y0 <= r < world.Y1): continue
                if self.holds_me(c, r): return 0
                if self.wet[c - world.X0, r - world.Y0]: return "water"
            return 0
        import opensky                              # am I under the open sky (23 Dec), from the world's tiles
        v["sky"] = opensky.from_world(self.s, self.sky, a, b, ft, x0=world.X0, x1=world.X1, day=not self.is_night())
        for w, s in (("west", -1), ("east", 1)):     # a cave mouth this world's draw left unseen ahead (roof_seen)
            h = v["sky"]["ahead"][w]
            if h and any(not seen and abs(x + s * h["d"] - m) < 6 for m, seen in self.mouths): v["sky"]["ahead"][w] = None
        import groundline                           # the far ground line, as the live view carries it (23 Dec)
        v["far"] = groundline.from_world(lambda c, r: self.s(c, r) or r < ft and (c, r) in self.plat, lambda c, r: self.is_wet(c, r) and (c, r) not in self.plat, a, b, ft, self.seen_tile, x0=world.X0, x1=world.X1, top=self._still_top() if self.film else None)
        v["mm"] = {"E": ["icon"] + [code(b + d) for d in range(2, self.MM_SPAN + 1)], "W": ["icon"] + [code(a - d) for d in range(2, self.MM_SPAN + 1)]}
        return v
    def _water(self, dt):
        if not self.wet.any(): return
        if self.head_under():
            self.head_under_t += dt; self.breath -= dt
            if self.breath <= 0: self.life -= N["drown_hp_s"] * dt; self.drowned += dt
        else: self.breath = min(N["breath_s"], self.breath + dt * N["breath_s"] / N["refill_s"])
        self.breath_min = min(self.breath_min, self.breath)
    def lit_round_me(self): return self.light()[1] >= holds.LIT
    def blind(self):
        d, l = self.light(); return bool(gamepad.blind(d, l))

    # 23 Dec (holds.Bridge): the reach for BLOCKS where a world sets it (block_reach = (tiles sideways, tiles up or down) from my centre);
    # None keeps scenario.py's placeholder. terraria.wiki.gg/wiki/Journey_Mode: "from 10x7 tiles to 37x33 tiles" (the power, on by
    # default there): (5, 3.5) and (18.5, 16.5). The rule that a block touches a block: terraria.wiki.gg/wiki/Placement; in liquid it can
    # be placed (same page). fail_place(world, cell) -> True: a click the game did not take (tests).
    block_reach = None; fail_place = None
    def _place_cell(self, item, c, r):
        if item == "torch": return super()._place_cell(item, c, r)
        if self.fail_place and self.fail_place(self, (c, r)): return "the click was not taken (a test)"
        if not self.block_reach: return super()._place_cell(item, c, r)
        cx, cy = self.centre()
        if abs(c + .5 - cx) > self.block_reach[0] or abs(r + .5 - cy) > self.block_reach[1]: return f"out of reach {self.block_reach}"
        keep = scenario.V["place_reach"]; scenario.V["place_reach"] = 1e9
        try: return super()._place_cell(item, c, r)
        finally: scenario.V["place_reach"] = keep
    def tile_patch(self, dx, dy):
        """The picture of the tile the pointer's "at" names (the same rule as _place): solid, water, air each their own brightness; unlit 0."""
        c, r = int(math.floor(self.mx + dx + 1e-9)), int(math.floor(self.my + dy + 1e-6))
        v = 0 if not (world.X0 <= c < world.X1 and world.Y0 <= r < world.Y1) or not self.seen_cell(c, r) else 200 if self.s(c, r) or (c, r) in self.plat else 60 if self.wet[c - world.X0, r - world.Y0] else 130
        return np.full((2, 2, 3), v, "int16")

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
        if self.is_night(): import scene; d, l = self.light(); self.lits = [q for q in getattr(self, "lits", []) if self.t - q[0] <= scene.KEEP] + [(self.t, l, d)]
        self._ptr_at = (c.get("pointer") or {}).get("at") is not None and not (c.get("pointer") or {}).get("ask")   # an ask's pointer (core/ask.py) places nothing
        life0, nf, nh = self.life, len(self.falls), len(self.hit_log)
        super().apply(c)
        if (c.get("hand") or {}).get("press") == "QuickHeal": self.quick_heal()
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
        if self.faults: self._fault_tick(c)

    def quick_heal(self):
        """The Quick Heal key: a potion carried and no sickness -> life up, else nothing."""
        if self.items["potion"] <= 0 or self.t < self.sick_until or self.life <= 0 or self.life >= self.life_max: return False
        self.life = min(self.life_max, self.life + N["potion_heal"]); self.items["potion"] -= 1; self.sick_until = self.t + 60; return True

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

    film = None                                                                            # film_slimes(W): the day's slimes by the films
    def _foes(self, dt):
        far = FILM["asleep"][0] if self.film else 45
        for s in self.slimes:                                                              # far slimes sleep (the game despawns or idles them)
            if s.alive and not s.air and abs(s.x - self.mx) > far: s.wait = max(s.wait, .5)
        if self.film: self._film_tick(dt)
        super()._foes(dt)

    def _film_tick(self, dt):
        """The sword keeps the side my body faced when the use began, whatever the pointer does (weapons.json: turn next_use; live 21 Dec); my life
        comes back by itself (REGEN)."""
        F = self.film; self.mx = min(max(self.mx, world.X0 + 40.0), world.X1 - 40.0)      # the game stops me at the world's end (three runs fell off this one)
        if self._use:
            k = (self.use_t0, int((self.t - self.use_t0) // self.N.swing))
            if F.get("use") != k: F["use"], F["side"] = k, "east" if self.facing > 0 else "west"
            self._side = F["side"]
        if self.life < F["life"] - 1e-9: F["hurt_t"] = self.t
        if 0 < self.life < self.life_max:
            q = self.t - F["hurt_t"]; still = abs(self.vx) < .1 and not self.air
            self.life = min(self.life_max, self.life + dt * next((s if still else m for a, s, m in REGEN if q >= a), 0.0))
        F["life"] = self.life

    def _arrivals(self):
        """A slime comes into my view: how often by what I do, how far away and on which side of my walk, at most in_view at once."""
        F = self.film; V_ = {k: v[0] for k, v in FILM.items()}; r = self.srng; still, span = V_["still"]; x, t = self.mx, self.t
        F["trail"] = [q for q in F["trail"] if t - q[0] <= span] + [(t, x)]
        if x > F["hi"] or x < F["lo"]: F["new_t"] = t; F["lo"], F["hi"] = min(F["lo"], x), max(F["hi"], x)
        way = x - F["trail"][0][1]; mode = "stand" if abs(way) < still else "new" if t - F["new_t"] < span / 2 else "patrol"
        F["mode_s"][mode] = F["mode_s"].get(mode, 0.0) + world.DT
        for s in self.slimes:
            if s.alive and abs(s.x - x) > V_["gone"]: s.alive = False
        if self.is_night() or not self.near_surface() or self.life <= 0 or sum(s.alive and abs(s.x - x) <= 60 for s in self.slimes) >= V_["in_view"]: return
        if r.random() >= F["per_min"][mode] / 60 * world.DT / (1 + F["pair"]): return
        d = r.choice(V_["first"][mode]); at = x + (d * math.copysign(1, way) if mode == "new" else d * r.choice((-1, 1))); c = int(math.floor(at))
        if world.X0 + 6 <= c < world.X1 - 6: two = 1 + bool(F["pair"] and r.random() < F["pair"]); [self.film_slime(at + 2 * k) for k in range(two)]; F["came"][mode] = F["came"].get(mode, 0) + two

    def film_slime(self, x):
        plain = self.srng.random() < FILM["plain"][0]; s = self.add_slime(x, "green slime" if plain else "blue slime")
        s.hp = self.srng.randint(*FILM["life"][0]["plain" if plain else "other"]); s.plain = "Green Slime" if plain else "slime"
        s.silent = self.srng.random() < self.film["silent"]; return s

    def near_surface(self): return self.my >= self.prof.get(int(math.floor(self.mx)), 0) - 12

    def _spawn(self):
        if self.film: return self._arrivals()
        r = self.srng
        for z in self.zombies:
            if z.alive and abs(z.x - self.mx) > 110: z.alive = False                          # far enemies go (the game despawns them)
        if not self.near_surface() or self.life <= 0 or not self.spawn.get("night_zombies" if self.is_night() else "day_slimes"): return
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

    def text_events(self):
        """22 Dec evening: the game's pickup text, as loop.py reads it (bodies.py live): a new slime kill by my sword = Gel 1-2
        (gel_per_kill). Zombie kills ("z<uid>") drop nothing here. Added for the slime quiz's rehearsal (count.Gel)."""
        n = getattr(self, "_ngel", 0); out = []
        for t, who in self.kills[n:]:
            if not str(who).startswith("z"):
                out.append(dict(kind="pickup", item="Gel", count=random.Random(hash((self.seed if hasattr(self, "seed") else 0, n, t)) & 0xffff).randint(*N["gel_per_kill"])))
            n += 1
        self._ngel = n; self.gel_events = getattr(self, "gel_events", 0) + len(out)
        return out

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
    s["slope"] = {}
    for way, sg, c0 in (("W", -1, a - 1), ("E", 1, b + 1)):
        n, prev = 0, 0
        for d in range(VIEW_C - 1):
            k = W._column(c0 + sg * d, ft)
            if not isinstance(k, int) or k - prev > 5 or k - prev < -6: break
            prev = k; n += 1
            # The near end of the visible walkable floor, not terrain in darkness.
            if n <= 12:
                s["slope"][way] = k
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
    """[(text, dx, dy_down, truth)] for what is lit and on screen: a plain name within the thing's own `named` tiles, else 'something'."""
    out = []; mid = W.my + 1.5
    def add(name, x, y, truth):
        dx, dy = x - W.mx, mid - y; d = math.hypot(dx, dy)
        out.append((name if d <= N["named"].get(name, N["named"]["*"]) else "something", round(dx, 1), round(dy, 1), truth, d))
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


def new(seed, task="find a cave, find a heart", minutes=60.0, start=None, say=print, W=None, goal=None, sheet=None, goal_on=None):
    """goal: "what=... why=... limit=... measure=... predict=..." as `live.py goal set` takes it (and sheet: a FILE, as its sheet=);
    with a goal the rehearsal runs under the goal record as live does (goalrec.Tracker on the rehearsal's clock; no goal = a remark)."""
    W = W if W is not None else gen(int(seed), start)
    S = dict(seed=int(seed), task=task, minutes=float(minutes), W=W, steps=0, over=0.0, missed=[], orders={}, deaths=[], refusals={},
             kinds={}, notsent=0, log=[], last=None, used=None, ended=False, goal_on=bool(goal) if goal_on is None else goal_on)
    if os.path.exists(goal_path()): os.remove(goal_path())                 # a goal belongs to one rehearsal
    if goal:
        rc = goalrec.cli_goal(["set"] + shlex.split(goal) + ([f"sheet={sheet}"] if sheet else []), goal_path(), None, clock=lambda: wall(S), say=say, extra=False)
        if rc: raise SystemExit(f"--goal not set (exit {rc}): see above")
        if sheet and not goalrec.active_sheet(goalrec.load(goal_path())): raise SystemExit("--sheet not set: see above")      # live the goal runs without it; a rehearsal is there to find it
    elif sheet: raise SystemExit("--sheet needs --goal (a sheet is one goal's, as live)")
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


LOOP_TASKS = ("go", "travel", "bridge", "ladder", "explore", "descend", "place", "select", "dig", "tunnel", "ride")
SIM_UNITS = ("use", "throw", "mount", "name", "heal", "wait", "found", "open", "walk")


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
                 water=int(bool(W.head_under() or W.in_water())), wet=int(bool(W.waist_wet() or W.head_under() or W.in_water())), wet_deep=int(bool(W.waist_wet())))      # the wet reading at any depth (the minimap's "feet" too) or the breath meter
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


def _tick_loop(W, L, seconds, until=None, acc=None):
    """acc (a dict, optional): the seconds the loop stood idle (no task, nothing held, not frozen) are added to acc["idle"] as
    [t0, t1, what the loop said] runs, for the plan's self-consistency report."""
    t0 = W.t
    while W.t - t0 < seconds - 1e-6 and not L.frozen and W.life > 0:
        if W.frozen: break                # 22 Dec (selftest hung on seed 7): the game parked while the loop is not frozen = no time passes
        n = W.napply; ta = W.t; L.tick()
        if W.napply == n and not L.frozen: W.apply(W.last_cmd or {})
        if acc is not None and not L.frozen and L.task is None and not L.held and W.t > ta:
            r = acc.setdefault("idle", [])
            if r and abs(r[-1][1] - ta) < 1e-6: r[-1][1] = W.t
            else: r.append([ta, W.t, "no task and nothing held" + (f" (holding '{L.holding['means']}': {L.holding.get('state')})" if L.holding else "")])
        if until and until(): return True
    if W.life <= 0 and not L.frozen: L.tick()
    return False


def _stand(W, seconds, L=None, stances=False, acc=None):
    if L is not None and stances: return _tick_loop(W, L, seconds, acc=acc)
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
    try:                                                   # 22 Dec: what a `live.py do` unit needs is units.py's own declaration
        import units
        needs.update({u.name: tuple(u.needs) for u in units.UNITS if u.name in ("use", "throw", "mount", "open", "walk")})
    except Exception: pass
    if name in S["missed_units"] and name not in ("found", "wait", "name"):
        return "refused", f"'{name}' missed before and no found(why) since [lock: missed before]", 0.0
    un = W.need(needs.get(name, ()))
    if un:
        import loop as _loop
        return "refused", f"{_loop.needs_said(un)} [lock: needs a look]", 0.0
    if name == "walk":                                     # `live.py walk WAY --tiles N` (units.Walk): its needs above, then the loop's go walks it
        way = str(kv.get("way", "east")); n = float(kv.get("tiles", kv.get("n", 3)))
        e = L.set_task("go", way=way, tiles=n)
        if e["event"] == "refused": return "refused", e.get("why", ""), 0.0
        n0 = len(L.events)
        _tick_loop(W, L, 8 + n / 2, until=lambda: any(x["event"] in ("done", "no outcome", "frozen") for x in L.events[n0:]), acc=S.get("acc"))
        x = next((x for x in L.events[n0:] if x["event"] in ("done", "no outcome", "frozen")), None)
        return ("done" if x and x["event"] == "done" else "no outcome"), "walk (by the loop's go here; units.Walk live): " + str((x or {}).get("seen") or (x or {}).get("why") or "no end"), W.t - t0
    if name == "wait":
        # 22 Dec: as step.py live, a wait is a sleep WHILE THE LOOP RUNS (it ticks, its idle rule and goal checks act), held stances or not
        s = float(kv.get("seconds", kv.get("s", 5))); hit = _stand(W, s, L, True, acc=S.get("acc"))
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
        if W.s(c, r) and word.startswith("pick") and not W.rooted(c, r):
            _stand(W, min(sec, world.DIG_S)); W.solid[c - world.X0, r - world.Y0] = False; W.broken.append((round(W.t, 2), (c, r))); W._top = None; W.carry["dirt"] += 1
            return "done", f"use pick: the tile at ({dx:+g}, {dy:+g}) mined", W.t - t0
        _stand(W, sec)
        return "no outcome", f"use {word} at ({dx:+g}, {dy:+g}): nothing changed there (simulated by rehearse)", W.t - t0
    _stand(W, 1.0)
    return "no outcome", f"{name}: not simulated; 1 s spent", W.t - t0


def goal_path(): return _p("rehearse_goal.json")


def wall(S):
    """The rehearsal's wall clock (the goal's limit and checkpoints run on it): game seconds + my thinking (THINK_S a step)."""
    return S["W"].t + S["over"]


def tracker(S):
    """goalrec.Tracker on the rehearsal's goal file and clock, as live.py's goal_tracker (None when no goal was given here)."""
    if not S.get("goal_on"): return None
    return goalrec.Tracker(goal_path(), wall=lambda: wall(S), status=None)


def open_loop(S, first, say=print):
    """The loop of one step, built as live.py run_loop builds it: holds.make(), the goal attached (goalrec.attach), a checkpoint that
    passed while I thought judged before the first commands (goalrec.first_check), every --first command in order with the goal's
    remark on stances and tasks (goalrec.pilot_remark, as live.dispatch). -> L."""
    W = S["W"]
    st, ts = holds.make(); L = Loop(W, st, ts, mode="practice", board=Board(None), clock=lambda: W.t, orders=dict(S["orders"]))
    goalrec.attach(L, tracker(S))
    if S.get("places"):                                    # (world name, folder): the memory of places as live.py run_loop attaches it
        import places; L.places = places.attach(*S["places"])
    L.missed = set(S["missed"])
    if W.film: L.killc = StandKills(W)
    W.loop_t0 = W.t; W.frozen = False; W.lag = W.t + world.START_LAG; W.legq = []; W._prev_cmd = None
    goalrec.first_check(L, W.t)
    # 22 Dec (seed 101): every command of --first, in order, as live.dispatch does at the first tick. Before this, set_stance /
    # drop_stance / set_task lines were dropped silently: the guard of runs/q3.jsonl was never held and no sword swung.
    for c in first:
        cmd = c.get("cmd")
        goalrec.pilot_remark(L, c)
        if cmd == "set_orders": L.set_orders(c["orders"]); S["orders"] = dict(c["orders"])
        elif cmd == "tell":
            W.told[c["name"]] = (c.get("value"), W.t)
            if c["name"] == "blind": W.told_lit = W.light()[1]
        elif cmd == "found": L.found(c.get("why", "")); S["missed_units"] = []
        elif cmd == "safe": L.mark_safe(c.get("why") or "a look called it safe")
        elif cmd == "set_stance":
            e = L.set_stance(c["name"], **dict(c.get("p", {})))
            if e["event"] == "refused": say(f"--first set_stance {c['name']}: REFUSED {e.get('why', '')}")
        elif cmd == "drop_stance": L.drop_stance(c["name"])
        elif cmd == "set_task": L.set_task(c["name"], **dict(c.get("p", {})))
        elif cmd == "stop": break
        else: say(f"--first: unknown command {cmd} (live would emit 'command refused')")
    _tick_loop(W, L, TO_TASK, acc=S.get("acc"))                          # loop started -> first task: the game runs AND the loop ticks (held stances act)
    return L


HARD_S = 600.0                  # s of game: no task's own deadline is waited past this in one step (never reached in the rehearsal)


def step(tasks, first=None, budget=20.0, anyway=False, say=print, S=None, think=None, stop=None):
    """stop(W, L), optional: asked after every tick of a task; True ends the step (a test's own finish line, or its measuring)."""
    S = S or load(); W = S["W"]
    if S.get("ended"): say("the rehearsal has ended: `rehearse.py new SEED`"); return S
    if W.t + S["over"] >= S["minutes"] * 60: say("TIME IS UP: `rehearse.py end`"); return S
    t_real = time.time(); S["steps"] += 1; S["over"] += THINK_S if think is None else float(think); W.over = S["over"]
    S.setdefault("missed_units", []); S["acc"] = {}; S["last_res"] = []; S["last_events"] = []
    first = read_first(first) if isinstance(first, str) else (first or [])
    parsed = [parse(t) for t in tasks]
    # ---- the goal (live: step.before reads it, step.run sends a found first, `live.py loop` passes goalrec.gate)
    if S.get("goal_on"):
        G = goalrec.load(goal_path())
        fw = next((kv.get("why", "found") for k, n, kv in parsed if n == "found"), None)
        if G and G.get("miss") and fw: goalrec.found(G, str(fw), wall(S)); goalrec.save(G, goal_path(), None); say(f"found (goal miss): {fw}")
        goalrec.gate("loop", path=goal_path(), status=None, clock=lambda: wall(S), say=say, emit=S["last_events"].append)
    # ---- preflight and rules (step.before)
    go = True; cleared = False; walked = {}
    for i, (kind, name, kv) in enumerate(parsed):
        if name == "go" and kv.get("way"): kv["_before"] = walked.get(kv["way"], 0); walked[kv["way"]] = walked.get(kv["way"], 0) + float(kv.get("tiles", 0) or 0)
        elif name in ("travel", "explore", "descend", "tunnel", "ride", "dig", "bridge", "ladder"): walked = {"east": 999.0, "west": 999.0}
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
            if not anyway: S["last_res"].append((f"{name}", dict(event="NOT SENT", why=f"preflight {F['verdict']} by '{F['lock']}': {F['why']}"), 0.0))
    if not go and not anyway:
        say("NOT SENT: preflight predicts a refusal (above). Clear it first, or --anyway with the reason.")
        S["notsent"] += 1; L = look(S); S["last"] = L["text"]; say(L["text"]); save(S); return S
    # ---- the loop (step.run), against the world
    L = open_loop(S, first, say)
    t_step = W.t; life0 = W.life; nsw, nkill = len(W.sword_hits), len(W.kills); nref = len(W.refusals); nunlit = W.unlit_steps; ntorch = W.carry.get("torch", 0)
    res = []; held = bool(L.held); frozen_note = None
    for (kind, name, kv), t in zip(parsed, tasks):
        g0 = W.t
        if W.life <= 0: res.append((t, dict(event="dead"), 0.0)); break
        if kind == "stance":
            goalrec.pilot_remark(L, dict(cmd="set_stance", name=name))
            e = L.set_stance(name, **kv); held = held or e["event"] != "refused"
            res.append((t, e if e["event"] == "refused" else "STANCE", 0.0)); S["kinds"][KIND.get(name, "other")] = S["kinds"].get(KIND.get(name, "other"), 0.0)
            if e["event"] == "refused": break
            continue
        if name in SIM_UNITS or name not in LOOP_TASKS:
            if name not in ("wait", "found", "name"): goalrec.pilot_remark(L, dict(cmd="set_task", name=name))      # live: `live.py do` passes goal_gate
            ev, seen, secs = sim_unit(S, L, name, kv, held, say)
            if ev == "no outcome" and name not in ("name", "wait", "found", "open"): S["missed_units"] = sorted(set(S["missed_units"]) | {name})
            res.append((t, dict(event=ev, seen=seen), round(W.t - g0, 1)))
            k = "heart" if name == "use" and "Crystal" in seen else KIND.get(name, "other"); S["kinds"][k] = S["kinds"].get(k, 0.0) + (W.t - g0)
            if ev == "refused": _count_lock(S, seen)
            if ev in ("refused", "no outcome") or W.life <= 0: break
            continue
        if W.frozen and L.frozen: res.append((t, dict(event="refused", why="frozen" + (f" ({L.alarm})" if L.alarm else "")), 0.0)); break
        goalrec.pilot_remark(L, dict(cmd="set_task", name=name))
        e = L.set_task(name, **kv)
        if e["event"] == "refused":
            res.append((t, e, 0.0)); _count_lock(S, e.get("why", "")); break
        end = None; n0 = len(L.events); names = {name, "hold"}
        def ended():
            nonlocal end
            if stop and stop(W, L): end = dict(event="done", unit=name, seen="the caller's finish line"); return True
            for x in L.events[n0:]:
                if x["event"] == "task set" and x.get("unit"): names.add(x["unit"])       # 23 Dec, as step.follow: what replaced mine is followed
                if x.get("then"): continue                                                # the sheet answers this ending: the loop goes on
                # 22 Dec: a sheet line or the holding state replaces the task (no end event of its own): the hold's end, `held`,
                # or a freeze ends the wait too
                if (x["event"] in ("done", "no outcome", "refused") and x.get("unit") in names) or x["event"] in ("frozen", "held"):
                    end = x; return True
            return False
        _tick_loop(W, L, budget, until=ended, acc=S["acc"])
        # 22 Dec evening (rehearsal fault 4), as step.py: the wait follows the task's own deadline (a hit lengthens go's), which the
        # loop always ends the task by (its budget or its stall check). The step's budget is the least wait. HARD: a guard only.
        while end is None and W.life > 0 and not L.frozen and not W.frozen and L.task is not None and W.t - g0 < HARD_S:
            k = L.task; left = k["t0"] + float(L.T[k["name"]].budget) - W.t
            _tick_loop(W, L, max(.5, left + 1.0), until=ended, acc=S["acc"])
        if end is None and W.life <= 0: end = dict(event="dead")
        res.append((t, end, round(W.t - g0, 1)))
        S["kinds"][KIND.get(name, "other")] = S["kinds"].get(KIND.get(name, "other"), 0.0) + (W.t - g0)
        if end is None or end["event"] in ("frozen", "no outcome", "refused", "dead", "held"): break
    if L.places is not None: L.places.close(L)
    if not L.frozen and W.life > 0: L.stop()                               # step.py: send stop (no order for it = the freeze, as live)
    L._emit("loop ended")                                                  # live's one end (loop._emit): the last rows and every count still owed, dead or not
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
        if r["event"] == "remark" and r.get("unit") != "goal": say(f"  t {r['t']:.1f} REMARK {r.get('unit')}: {str(r.get('why') or '')[:500]}")      # as step.py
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
    S["last_res"] = S["last_res"] + [(t, e if isinstance(e, dict) else dict(event="stance set") if e == "STANCE" else dict(event="no end event"), s_) for t, e, s_ in res]
    S["last_events"] = S["last_events"] + [dict(x) for x in L.events]; S["last_frozen"] = L.alarm if L.frozen else None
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
        named = [t for t in Lk["things"] if t[0] == "Life Crystal" and t[4] <= N["named"]["*"]]      # this player only picks: a far heart is no order of its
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


# ======================================================================== a surface world, surprises, a plan, a swarm (22 Dec, evening)
# The player: simulations "can still be used to verify for self consistency, its like asking yourself first for rehearsal, and its
# cheap", and for debugging code. A simulator cannot test seeing; it CAN catch a plan of mine contradicting my own system (a lock that
# refuses what the plan needs, a goal checkpoint that stops a loop, a sheet that cannot hold), and a seed makes a bug repeatable.
def surface_world(seed, start="day", flat=False):
    """The surface alone: gen()'s hills (+-8, steps of one tile every 3-9 columns) and trees, no openings, no caves, no water. -> W."""
    rng = random.Random(seed * 2003 + 11)
    lo, hi = N["torches"]; W = RehearseWorld(seed, rng.randint(lo, hi))
    X0, X1, Y0 = world.X0, world.X1, world.Y0
    prof = {}
    for side in (1, -1):
        cur, nxt = 0, 6
        for k in range(X1 - X0):
            c = k if side > 0 else -1 - k
            if not (X0 <= c < X1): break
            if k >= nxt and not flat: cur = max(-8, min(8, cur + rng.choice((-1, 1)))); nxt = k + rng.randint(3, 9)
            prof[c] = cur
    for c in list(range(X0, X0 + 4)) + list(range(X1 - 4, X1)): prof[c] = 45
    W.prof = prof; W.solid[:] = False
    for c in range(X0, X1): W.solid[c - X0, : prof[c] - Y0] = True
    W.surface = dict(prof); W._top = None
    if not flat:
        c = -330
        while c < 330:
            c += rng.randint(4, 14)
            if abs(c) > 3 and c in prof and W.s(c, prof[c] - 1) and not W.s(c, prof[c]): W.tree.add(c)
    W.corrs, W.openings, W.links, W.waters = [], [], [], []; W.sync_things()
    W.mx = W.spawn_x = 0.0; W.my = W.floor(0.0, 30.0); W.y0 = W.top_y = W.my; W.x0 = 0.0; W.vx = W.vy = 0.0; W.air = False
    W.last_change = (0.0, W.mx, W.my, 0); W.start = start
    W.t_off = rng.uniform(60.0, 300.0) if start == "day" else scenario.DAY_S - 240.0 if start == "dusk" else scenario.DAY_S + 60.0
    W.spawn = dict(day_slimes=True, night_zombies=True)
    return W


def film_slimes(W, silent=0.0, weapon="sword", new=None, pair=0.0):
    """The day's slimes by the films (FILM), my life's own return (REGEN) and the sword's locked side in this world. silent: the share of slimes
    whose death gives the kill counter no sign at all (no bar, no number, no drop line). new: slimes a minute over new ground in place of FILM's.
    pair: the share of arrivals that bring a second slime (the slimes a minute stay the same). -> W"""
    N_ = W.N; lo, hi = FILM["my_dmg"][0][weapon]; N_.sword_dmg = dict(values=list(range(lo, hi + 1)) * 2, min=lo, max=hi)
    d = FILM["dmg"][0]; N_.dmg = dict(values=d, min=min(d), max=max(d)); a, b = FILM["rest"][0]; N_.ground = dict(min=a, max=b); N_.toward = FILM["toward"][0]
    W.film = dict(per_min=dict(FILM["per_min"][0], **({} if new is None else dict(new=new))), pair=pair, silent=silent, rng=random.Random(W.seed * 31 + 7 if hasattr(W, "seed") else 7), trail=[], lo=W.mx, hi=W.mx, new_t=-1e9, hurt_t=-1e9, life=W.life, mode_s={}, came={}, bars={}, bar_n=0, signs=0)
    W.spawn = dict(day_slimes=True, night_zombies=False); return W


class StandKills(kills.LoopKills):
    """The loop's kill counter (kills.LoopKills, unchanged) with readers as loose as the real ones: what the marks reader and the text reader
    would have given for this world's truth, at the films' rates (FILM). Its rows go to the goal's ledger without pictures."""
    RING_DIR = None

    def __init__(self, W):
        super().__init__(proc=False); self.W = W; self.M = self; self.RING_DIR = _p("kills"); self.r = W.film["rng"]; self.false = {}; self.dir = "%.1f" % W.t
        self.nh, self.nk = len(W.sword_hits), len(W.kills)
        for s in W.slimes: s.bar = None                                       # a new loop's marks reader knows no track
    def _ring_add(self, c, now): pass
    def ring_write(self, why="", keep=None, row=None):
        if row is not None:
            os.makedirs(self.RING_DIR, exist_ok=True); row.update(dir=self.dir, pics=[])
            with open(kills.ledger_path(self.gid, self.RING_DIR), "a", encoding="utf8") as f: f.write(json.dumps(row) + "\n")
        return 0
    def close(self, wait=False): self.M = None; super().close(wait)

    def feed(self, c, now):
        """marks.Marks.feed's answer: the bars over the creatures I hurt (none over one never hurt), and the ones lost"""
        W, r, out, live = self.W, self.r, [], []
        def track(dx, dy, fill): W.film["bar_n"] += 1; return dict(id=W.film["bar_n"], dx=dx, dy=dy, fill=fill, colour="green")
        def gone(b, kill): out.append(dict(t=now, kind="creature_gone", id=b["id"], dx=b["dx"], dy=b["dy"], fill=b["fill"], kill=kill, why="stand-in", last_seen=now - self.EVERY))
        for s in W.slimes:
            b = getattr(s, "bar", None); dx, dy = s.x - W.mx, s.y - W.my; seen = s.alive and getattr(s, "hurt", 0) and not s.silent and abs(dx) <= 16 and -4 <= dy <= 8
            if b and (not seen or r.random() < FILM["mark_miss"][0]): gone(b, not s.alive); b = s.bar = None
            elif seen:
                fill = max(0.0, 1 - s.hurt / s.hp); b = s.bar = dict(b, dx=dx, dy=dy, fill=fill) if b else track(dx, dy, fill)
            if b: live.append(dict(b))
        if W._use and r.random() < FILM["mark_false"][0] * self.EVERY: b = track(r.uniform(-14, 14), r.uniform(-2.2, 4), 1.0); self.false[b["id"]] = [b, r.choice(FILM["mark_reads"][0])]
        for i, q in list(self.false.items()):
            q[1] -= 1
            if q[1] < 0: gone(self.false.pop(i)[0], False)
            else: live.append(dict(q[0]))
        if live: out.append(dict(t=now, kind="creature_at", bars=live))
        return out

    def tick(self, L, now):
        W, r, txt = self.W, self.r, []; say = lambda k, **kw: txt.append(dict(kind=k, t=now, **kw))
        for t, i, d in W.sword_hits[self.nh:]:
            if not W.slimes[i].silent and r.random() < FILM["hit_read"][0]: say("damage_dealt", value=d)
        for t, i in W.kills[self.nk:]:
            if not W.slimes[i].silent and r.random() < FILM["drop_read"][0]: say("pickup", item="Gel", count=r.randint(*N["gel_per_kill"]))
        self.nh, self.nk = len(W.sword_hits), len(W.kills)
        if W._use:
            q = FILM["text_false"][0]
            if r.random() < q["damage_dealt"] * world.DT: say("damage_dealt", value=5)
            if r.random() < q["coin"] * world.DT: say("pickup", item="Copper Coin", count=1)
        W._text_new, W.a, keep = txt, BLANK, L.doing; L.doing = types.SimpleNamespace(swing=dict(active=bool(W._use), side=W.facing, reach=W.N.ph["sword_reach_side"]))
        try: return super().tick(L, now)
        finally: W.a, L.doing = None, keep; del W._text_new
BLANK = np.broadcast_to(np.uint8(0), (1080, 1920, 3))


def _clear_trees(W, a, b): W.tree -= set(range(a - 1, b + 2))


def add_lake(W, x, w, d):
    """A lake on the surface: columns x..x+w-1, water d deep, its top level with the ground at x (the banks raised to it)."""
    X0, Y0 = world.X0, world.Y0; s = W.prof[x]
    for c in range(x, x + w):
        W.solid[c - X0, s - d - Y0:] = False; W.wet[c - X0, s - d - Y0:s - Y0] = True; W.prof[c] = W.surface[c] = s
    for c in (x - 1, x + w):
        if W.prof[c] < s: W.solid[c - X0, :s - Y0] = True; W.prof[c] = W.surface[c] = s
    _clear_trees(W, x, x + w); W._top = None; W.waters.append((x, x + w - 1, s, "lake"))
    return f"lake at +{x}, {w} wide, {d} deep"


def add_pit(W, x, d, w=2):
    X0, Y0 = world.X0, world.Y0
    for c in range(x, x + w): W.solid[c - X0, W.prof[c] - d - Y0:W.prof[c] - Y0] = False
    _clear_trees(W, x, x + w); W._top = None
    return f"pit at +{x}, {w} wide, {d} deep"


def add_wall(W, x, h, w=2):
    X0, Y0 = world.X0, world.Y0
    for c in range(x, x + w): W.solid[c - X0, W.prof[c] - Y0:W.prof[c] + h - Y0] = True; W.prof[c] += h; W.surface[c] = W.prof[c]
    _clear_trees(W, x, x + w); W._top = None
    return f"wall at +{x}, {w} wide, {h} high"


def add_enemies(W, xs, night):
    for x in xs:
        if night: W.add_zombie(x + .5, W.prof[int(x)] + 1)
        else: W.add_slime_at(x + .5, W.prof[int(x)] + 1, "Green Slime")
    return f"{len(xs)} {'zombie' if night else 'slime'}(s) at " + ", ".join(f"+{x:.0f}" for x in xs)


def add_dusk(W, s):
    W.t_off = scenario.DAY_S - s; return f"dusk {s:.0f} s into the run"


def surprise(W, d):
    """One surprise from a plan's world list: {"kind": lake|pit|wall|enemies|dusk, ...}."""
    k = d["kind"]
    if k == "lake": return add_lake(W, int(d["x"]), int(d.get("w", 20)), int(d.get("d", 6)))
    if k == "pit": return add_pit(W, int(d["x"]), int(d.get("d", 3)), int(d.get("w", 2)))
    if k == "wall": return add_wall(W, int(d["x"]), int(d.get("h", 6)), int(d.get("w", 2)))
    if k == "enemies": return add_enemies(W, [float(x) for x in d["xs"]], bool(d.get("night")))
    if k == "dusk": return add_dusk(W, float(d.get("s", 10)))
    raise ValueError(f"surprise kind {k}")


def draw_surprises(seed, W, tiles=200):
    """The swarm's surprises for a seed (its own random stream: the same seed, the same world). -> [text]."""
    r = random.Random(seed * 7919 + 13); out = []; used = []
    def spot(w):
        for _ in range(200):
            x = r.randint(12, tiles - 10)
            if all(x + w + 6 < a or x > b + 6 for a, b in used): used.append((x, x + w)); return x
        return None
    if r.random() < .4:
        w = r.randint(*N["lake_w"]); x = spot(w)
        if x is not None: out.append(add_lake(W, x, w, r.randint(*N["lake_d"])))
    if r.random() < .35:
        x = spot(2)
        if x is not None: out.append(add_pit(W, x, r.randint(*N["pit_d"])))
    if r.random() < .3:
        x = spot(2)
        if x is not None: out.append(add_wall(W, x, r.randint(*N["wall_h"])))
    dusk = r.random() < .25
    if dusk: out.append(add_dusk(W, r.uniform(4.0, 16.0)))
    if r.random() < .4:
        xs = sorted(r.uniform(15, tiles) for _ in range(r.randint(1, 4)))
        xs = [x for x in xs if not any(a - 1 <= x <= b + 1 for a, b in used)]
        if xs: out.append(add_enemies(W, xs, dusk))
    return out


SWARM_SHEET = {"hold": "back", "safe": "start", "lines": [
    {"when": "wet", "do": "hold", "why": "water is not ground: back to where the look called it safe"},
    {"when": "hit", "do": "stance guard", "why": "something reaches me: the sword up, keep the walk"}]}
SWARM_GOAL = ('what="walk east 200 tiles" why="the swarm: does my own system let the walk through?" limit=none:asked '
              'measure="by look: 200 tiles east of the start" predict="one go of 200 at the run speed"')
SWARM_FIRST = [{"cmd": "tell", "name": "names", "value": {"1": "Iron Shortsword", "2": "Iron Pickaxe", "3": "Iron Axe", "4": "Torch"}},
               {"cmd": "tell", "name": "blind", "value": False}]


def _sink(*a, **k): pass


# ======================================================================== the ocean quiz (22 Dec 21:23-21:41, live: claude_67)
# "Find the ocean in 20 minutes": spawn mid-world, the ocean about 2,900 tiles east. Live I made 360 tiles in 4 minutes, then lost the
# rest to a living tree's trunk across the way, a pond (about 20 wide and 6 deep, its far bank in view: runs/20261222_212719_look.png),
# a harmless slope that the walk read as a drop, and the night's zombies and Demon Eyes. Each is drawn here, with a rate per 1000 tiles
# that is a GUESS from that one run (360 tiles met one of each but the eyes).
OCEAN_X = 2900
OCEAN = {
    "pond_per_k":  (2.5, "GUESS", "ponds per 1000 tiles (one in the quiz's first 360)"),
    "pond_w":      ((8, 30), "GUESS", "pond width; the quiz's about 20 by the picture"),
    "pond_d":      ((3, 7), "GUESS", "pond depth; the quiz's about 6 by the picture"),
    "trunk_per_k": (1.5, "GUESS", "living-tree trunks across the way per 1000 tiles (one in the quiz)"),
    "trunk_w":     ((3, 5), "GUESS", "trunk width at its base, tiles"),
    "trunk_h":     (30, "GUESS", "trunk height: far above my jump (6.13, world_calib)"),
    "dip_per_k":   (2.0, "GUESS", "a drop of 7-8 whose floor is in the picture by day, then a slope back up (the quiz's 'DROP' that was walkable)"),
    "dip_d":       ((7, 8), "GUESS", "deeper than scene.step_ahead's pit (6), within the picture (scene.BOTTOM 9) and far under the wiki's 25 free"),
    "gap_per_k":   (0.7, "GUESS", "a narrow chasm with no floor in the picture (a real stop, or a jump at a run)"),
    "gap_w":       ((2, 4), "GUESS", "chasm width; the jump at full speed is 10.24 tiles long (world_calib)"),
    # 23 Dec (runs/ocean/speed_question.md): in walk 2 of claude_67 the body stopped dead twice against a rise in 165 tiles, the run
    # key held, and jumped only after it was blocked. A step of one tile the game walks up by itself; 2 or more needs a jump.
    "rise_per_k":  (12.0, "measured n=2", "rises of 2+ that blocked me: 2 in walk 2's 165 tiles (claude_67 160.3 s, 167.3 s)"),
    "rise_h":      ((2, 4), "GUESS", "a rise's height; under my jump (6.12, knowledge/travel.json)"),
    # 23 Dec: the desert lake that stopped the long walk (42 wide by the picture, 45 by the minimap: runs/20261223_013403_loop.png), too
    # wide to walk (cross_max_w 40). Only where a plan says "wide_lakes" (older plans keep their worlds), with blocks on the bar.
    "wide_per_k":  (0.5, "GUESS", "lakes too wide to walk per 1000 tiles (one met on 23 Dec's walk)"),
    "wide_w":      ((41, 90), "GUESS", "their width; 42-45 the one seen; my sight ahead is 40 here: most have no far bank in view"),
    "wide_d":      ((8, 14), "GUESS", "their depth; the one seen about 10 by the picture"),
    "blocks":      (329, "read on screen", "blocks I carry: Dirt Block 329 on Claude 5's bar (runs/20261223_013403_loop.png)"),
    "hill_per_k":  (3.0, "measured n=3 (few)", "cave mouths in a hillside: 23 Dec, 75 W and 220 E of one spawn and about 600 E in the Journey world: 3 in about 900 tiles"),
    "rise_w":      ((8, 30), "GUESS", "how long the raised ground lasts before it slopes back down, one tile every 3 columns"),
}
O = {k: v[0] for k, v in OCEAN.items()}


def add_dip(W, x, d):
    """A cliff d tiles down at x, then the ground rises back one tile every 3 columns."""
    X0, Y0 = world.X0, world.Y0
    for c in range(x, x + 3 * d + 1):
        dd = max(0, d - (c - x) // 3)
        if dd: W.solid[c - X0, W.prof[c] - dd - Y0:W.prof[c] - Y0] = False; W.prof[c] -= dd; W.surface[c] = W.prof[c]
    _clear_trees(W, x, x + 3 * d); W._top = None
    return f"dip at +{x}, {d} down"


def add_ledge(W, x, h, w):
    """Ground raised h tiles from x for w columns (a rise of h to meet), then back down one tile every 3 columns."""
    X0, Y0 = world.X0, world.Y0
    for c in range(x, x + w + 3 * h + 1):
        dh = h if c < x + w else max(0, h - (c - x - w) // 3)
        if dh: W.solid[c - X0, W.prof[c] - Y0:W.prof[c] + dh - Y0] = True; W.prof[c] += dh; W.surface[c] = W.prof[c]
    _clear_trees(W, x, x + w + 3 * h); W._top = None
    return f"rise at +{x}, {h} up"


def add_cave_hill(W, x, lip, h, level, down, pool, gap, shaft, seen=True):
    """A hill whose cave mouth lies level with the ground at x (live 23 Dec, 75 tiles west of spawn; three more that day): the face over the
    mouth rises to `lip`, then 1 a column to h; inside: `level` tiles flat, a ramp 1 down in 2 to `down`, a pool (width, depth), a shaft
    `gap` wide and `shaft` deep, its end. seen: does the ahead sense see this mouth. -> text; the hill's length W.hill_len."""
    X0, Y0 = world.X0, world.Y0; base = W.prof[x]; inside = level + 2 * down + pool[0] + gap + 6
    n = max(2 * (h - lip) + 8, inside + (h - lip) + 6); _clear_trees(W, x, x + n)
    for c in range(x, x + n):
        top = base + max(1, min(lip + c - x, h, x + n - c)); W.solid[c - X0, :top - Y0] = True; W.prof[c] = W.surface[c] = top
    for k in range(inside - 1):
        f = base - min(down, max(0, k - level + 1) // 2); _air(W, x + k, f, f + 4)
        p = k - (level + 2 * down + 1)
        if 0 <= p < pool[0]: W.solid[x + k - X0, f - pool[1] - Y0:f - Y0] = False; W.wet[x + k - X0, f - pool[1] - Y0:f - Y0] = True
        elif pool[0] + 1 <= p <= pool[0] + gap: _air(W, x + k, f - shaft, f)
    W.mouths = W.mouths + [(x, bool(seen))]; W._top = None; W.hill_len = n
    return f"cave hill at +{x}, {n} long, {h} high, lip {lip}, shaft {shaft} deep {level + 2 * down + pool[0] + 2} in, mouth {'seen' if seen else 'NOT seen'} ahead"


def draw_cave_hill(W, x, r):
    """add_cave_hill with HILL's ranges."""
    q = lambda k: r.randint(*HILL[k][0]); lip = q("lip")
    return add_cave_hill(W, x, lip, lip + q("over"), q("level"), q("down"), (q("pool_w"), q("pool_d")), q("gap"), q("shaft"), r.random() < N["roof_seen"])


HILL = {   # the hill of deaths 92-94 is in the middle of each range (deaths.md; causes.jsonl 23 Dec 16:59-18:48)
    "lip": ((5, 9), "live 7: a ladder 7 up stood beside the roof lip"), "over": ((4, 12), "GUESS: up the face and over the peak in 7 s"),
    "level": ((2, 8), "GUESS"), "down": ((9, 13), "live: 13 below the mouth, 28 tiles in"), "pool_w": ((3, 5), "GUESS: 'a pool'"), "pool_d": ((2, 4), "GUESS"),
    "gap": ((2, 4), "GUESS: the shaft's width"), "shaft": ((42, 50), "live: a fall of about 48 cost 230"),
}


def add_faults(W, seed, per_s=None):
    """Sense faults from now on (RehearseWorld._fault_tick), their own random stream."""
    W.faults = dict(kind=None, until=-9.0, per_s=N["fault_per_s"] if per_s is None else per_s, rng=random.Random(seed * 9173 + 41), log=[]); return "sense faults on"


def ocean_world(seed, start="day", wide=False):
    """The surface 3,000 tiles east of spawn, the quiz's surprises seeded along it, the ocean from OCEAN_X. The grid is widened for
    the whole process (world.X0/X1): call it only from the ocean commands. -> (W, [surprises])."""
    world.X0, world.X1 = -60, OCEAN_X + 90
    W = surface_world(seed, start); W.scene_on = W.eyes_on = True; W.eyes = []
    r = random.Random(seed * 4241 + 7); out = []; x = 40
    rates = [(k, O[k + "_per_k"] / 1000.0) for k in ("pond", "trunk", "dip", "gap")]; tot = sum(v for _, v in rates)
    rr = random.Random(seed * 6151 + 3); x2 = 40; rises = []                       # the rises: their own stream (older seeds keep their other features)
    while True:
        x2 += max(12, int(rr.expovariate(O["rise_per_k"] / 1000.0)))
        if x2 > OCEAN_X - 120: break
        rises.append((x2, rr.randint(*O["rise_h"]), rr.randint(*O["rise_w"])))
    while True:
        x += max(30, int(r.expovariate(tot)))
        if x > OCEAN_X - 80: break
        k = r.choices([k for k, _ in rates], [v for _, v in rates])[0]
        if k == "pond": w = r.randint(*O["pond_w"]); out.append(add_lake(W, x, w, r.randint(*O["pond_d"]))); x += w
        elif k == "trunk": w = r.randint(*O["trunk_w"]); out.append(add_wall(W, x, O["trunk_h"], w).replace("wall", "trunk")); x += w
        elif k == "dip": d = r.randint(*O["dip_d"]); out.append(add_dip(W, x, d)); x += 3 * d
        else: w = r.randint(*O["gap_w"]); out.append(add_pit(W, x, 30, w).replace("pit", "chasm")); x += w
    used = [(int(t.split("+")[1].split(",")[0]), int(t.split("+")[1].split(",")[0]) + 40) for t in out]
    if wide:                                                                      # their own stream; laid before the rises, which keep off them
        rw = random.Random(seed * 3571 + 19); x3 = 40; W.carry["dirt"] = O["blocks"]; W.block_reach = (5, 3.5)
        while True:
            x3 += max(60, int(rw.expovariate(O["wide_per_k"] / 1000.0))); w = rw.randint(*O["wide_w"])
            while any(x3 < b + 6 and x3 + w + 6 > a for a, b in used): x3 += 10
            if x3 + w > OCEAN_X - 80: break
            out.append(add_lake(W, x3, w, rw.randint(*O["wide_d"])).replace("lake", "WIDE lake")); used.append((x3, x3 + w)); x3 += w
    rh = random.Random(seed * 2741 + 5); x4 = 60                                  # hills with a cave mouth at ground level: their own stream too
    while True:
        x4 += max(60, int(rh.expovariate(O["hill_per_k"] / 1000.0)))
        while any(x4 < b + 8 and x4 + 90 > a for a, b in used): x4 += 10
        if x4 + 90 > OCEAN_X - 60: break
        out.append(draw_cave_hill(W, x4, rh)); used.append((x4, x4 + W.hill_len)); x4 += W.hill_len
    for x2, h, w in rises:                                                       # not on top of another feature (40 tiles after its start)
        if all(x2 + w + 3 * h + 6 < a or x2 > b + 6 for a, b in used): out.append(add_ledge(W, x2, h, w)); used.append((x2, x2 + w + 3 * h))
    add_lake(W, OCEAN_X, world.X1 - 6 - OCEAN_X, 25)
    return W, out


def _plan_tasks(P, txt, night, has_cross):
    """The plan's next step from the last outcome text: the first line whose `if` words are all in it (a line that needs `cross=`
    is skipped where holds.Go has no such parameter: the code before 22 Dec night), else the plan's `step`."""
    dark = ' dark="' + P.get("dark", "open surface") + '"'          # as the quiz's walks: preflight refuses a walk past the lit floor without it, day or night
    for ln in P.get("lines", []):
        if ln.get("needs") == "cross" and not has_cross: continue
        if all(w.lower() in txt.lower() for w in ln["if"]): return [t.replace("{dark}", dark) for t in ln["then"]], ln.get("name", ln["if"][0])
    st = [t.replace("{dark}", dark) for t in P["step"]]
    if not has_cross: st = [re.sub(r' cross="[^"]*"', "", t) for t in st]       # the code before 22 Dec night has no cross=
    return st, "step"


def ocean_run(seed, P, start="day", minutes=20.0, say=_sink):
    """One 20-minute ocean quiz played by the plan P (plans/quiz_ocean.json) with the REAL loop and holds. -> dict(x, best, deaths, ...)."""
    import inspect
    has_cross = "cross" in inspect.signature(holds.Go.before).parameters
    zs = scenario.V["zombie_speed"]; scenario.V["zombie_speed"] = OCEAN_ZOMBIE
    try:
        W, sur = ocean_world(seed, start, bool(P.get("wide_lakes")))
        if P.get("dim"): W.night_dim = [(-60, 30, .5), (31, 10 ** 6, 0.0)]      # --dim: the open country by night as black as the slope of 23 Dec 10:06 (light on me 0 %), spawn among its torches
        sp = _p("ocean_sheet.json"); json.dump(P["sheet"], open(sp, "w", encoding="utf-8"))
        S = new(seed, "find the ocean", minutes, start, say=_sink, W=W, goal=P["goal"], sheet=sp)
        first = [{"cmd": "tell", "name": "names", "value": dict(W.bar())}, {"cmd": "tell", "name": "blind", "value": False}] + P.get("first", [])
        txt, best, kinds, rows = "", 0.0, {}, []
        while wall(S) < minutes * 60 and S["steps"] < 150 and not S.get("ended"):
            tasks, why = _plan_tasks(P, txt, W.is_night(), has_cross)
            if S.get("missed_units") or S.get("missed"): tasks = ['found why="the plan: the next line"'] + tasks
            g0, c0, x0 = W.t, wall(S), W.mx; buf = []
            S = step(tasks, first=first, budget=float(P.get("budget", 140)), anyway=bool(P.get("anyway")), say=buf.append, S=S)
            res = S.get("last_res") or []; e = res[-1][1] if res else {}
            txt = f"{e.get('event')} {e.get('seen') or e.get('why') or ''}"
            best = max([best] + [p[1] for p in W.path])
            kinds[why] = kinds.get(why, 0.0) + (W.t - g0); kinds["think"] = kinds.get("think", 0.0) + (wall(S) - c0) - (W.t - g0)
            rows.append(dict(step=S["steps"], line=why, tasks=tasks, clock=round(wall(S)), gain=round(W.mx - x0, 1), x=round(W.mx), out=txt[:160]))
            say(f"  [{_mmss(wall(S))}] {why}: {' | '.join(tasks)[:90]} -> {W.mx - x0:+.0f} (x {W.mx:.0f}) {txt[:140]}")
            if W.mx >= OCEAN_X - 12: break
        return dict(seed=seed, start=start, x=round(W.mx), best=round(min(best, OCEAN_X)), deaths=len(S["deaths"]), steps=S["steps"],
                    reached=best >= OCEAN_X - 12, clock=round(wall(S)), kinds={k: round(v) for k, v in kinds.items()}, surprises=sur, rows=rows,
                    death_causes=[d["cause"] for d in S["deaths"]], cross=has_cross)
    finally: scenario.V["zombie_speed"] = zs


def ocean(path, seeds, start="day", say=print, verbose=False, wide=False, dim=False):
    """rehearse.py ocean FILE SEED0 N [--start day|night] [--wide] [--dim] [--verbose]: N seeds of the 20-minute ocean quiz. -> rows (and a summary)."""
    os.environ["REHEARSE_DIR"] = os.environ.get("REHEARSE_DIR") or os.path.join(HERE, "runs", "rehearse_ocean"); os.makedirs(_dir(), exist_ok=True)
    P = json.load(open(path, encoding="utf-8")); rows = []
    if dim: P["dim"] = True
    if wide: P["wide_lakes"] = True              # --wide: lakes too wide to walk along the way, and blocks on the bar (OCEAN "wide_*", "blocks")
    for sd in seeds:
        t0 = time.time(); R = ocean_run(sd, P, start, float(P.get("minutes", 20)), say=say if verbose else _sink); R["real_s"] = round(time.time() - t0)
        rows.append(R)
        wd = [t for t in R["surprises"] if "WIDE" in t]
        if P.get("wide_lakes"): say(f"seed {sd}: " + ("; ".join(wd) or "no wide lake") + f"; last: {(R['rows'] or [{}])[-1].get('out', '')[:110]}")
        say(f"seed {sd} {start}: best +{R['best']} (end +{R['x']}){' OCEAN' if R['reached'] else ''}, deaths {R['deaths']} {R['death_causes']}, steps {R['steps']}, "
            f"time {R['kinds']}, {R['real_s']} s real")
    K = {}
    for R in rows:
        for k, v in R["kinds"].items(): K[k] = K.get(k, 0) + v
    b = sorted(R["best"] for R in rows)
    mins = sorted(R["clock"] / 60.0 for R in rows if R["reached"])
    reach_min = (" in " + ", ".join(f"{m:.1f}" for m in mins) + " min") if mins else ""
    say(f"OCEAN {start} seeds {seeds[0]}..{seeds[-1]} (Go has cross=: {rows[0]['cross'] if rows else '?'}): tiles in {P.get('minutes', 20)} min median {b[len(b) // 2]}, "
        f"mean {sum(b) / len(b):.0f}, min {b[0]}, max {b[-1]}; reached {sum(R['reached'] for R in rows)}/{len(rows)}"
        f"{reach_min}; deaths {sum(R['deaths'] for R in rows)}; "
        f"time by line (s, all seeds) {dict(sorted(K.items(), key=lambda x: -x[1]))}")
    with open(_p(f"ocean_{start}_{seeds[0]}_{len(seeds)}{'_cross' if rows and rows[0]['cross'] else ''}.jsonl"), "w", encoding="utf-8") as f:
        for R in rows: f.write(json.dumps(R, default=str) + "\n")
    return rows


CONTACT = .5         # tiles: an enemy box this near my box (2 x 3) counts as in contact (a hop or a step closes it at once)


def safe_truth(W):
    """22 Dec afternoon: is the body REALLY safe now, by the simulator's truth (never shown to the loop)? -> list of what is wrong (empty =
    safe): in water (waist, head or feet), not on ground (in the air, or the floor not under my feet), an enemy in contact."""
    bad = []
    if W.waist_wet() or W.head_under() or W.in_water(): bad.append("in water")
    if W.air or abs(W.floor(W.mx, W.my + .01) - W.my) > .05: bad.append("not on ground")
    m = W.mebox(); g = (m[0] - CONTACT, m[1] + CONTACT, m[2] - CONTACT, m[3] + CONTACT)
    near = [e for e in W.enemies() if foes.overlap(g, e.box(None))]
    if near: bad.append(f"{len(near)} enemy(ies) in contact ({', '.join(getattr(e, 'kind', 'slime') for e in near)})")
    return bad


def walk_run(seed, W, tiles=200, sheet=SWARM_SHEET, goal=SWARM_GOAL, first=SWARM_FIRST, cap_s=120.0, cap_wall=20.0, say=_sink, setup=None, each=None):
    """One run: the goal and the sheet set as `live.py goal set ... sheet=FILE`, the loop opened as a step opens it, `go way=east
    tiles=N` set as a pilot's task, ticks until an ending. -> dict(end, why, x, t, wall, events).
    setup(L, W) after the loop opens, each(L, W) after every tick (22 Dec night, core/ask_sim.py; None: as before)."""
    S = dict(seed=seed, task="walk east", minutes=60.0, W=W, steps=1, over=0.0, missed=[], orders={}, deaths=[], refusals={}, kinds={},
             notsent=0, log=[], last=None, used=None, ended=False, goal_on=bool(goal), missed_units=[], acc={})
    if os.path.exists(goal_path()): os.remove(goal_path())
    if goal:
        sp = None
        if sheet is not None: sp = _p("swarm_sheet.json"); json.dump(sheet, open(sp, "w", encoding="utf-8"))
        rc = goalrec.cli_goal(["set"] + shlex.split(goal) + ([f"sheet={sp}"] if sp else []), goal_path(), None, clock=lambda: wall(S), say=say, extra=False)
        if rc: raise SystemExit(f"goal not set ({rc})")
    t_real = time.time(); x0 = W.mx; t0 = W.t
    L = open_loop(S, first, say)
    if setup: setup(L, W)
    goalrec.pilot_remark(L, dict(cmd="set_task", name="go"))
    e = L.set_task("go", way="east", tiles=tiles)
    if e["event"] == "refused": return dict(end="refused", why=e.get("why"), x=0.0, t=0.0, wall=0.0, events=L.events)
    end = why = None; k = 0
    while end is None:
        n = W.napply; L.tick()
        if W.napply == n and not L.frozen and not W.frozen: W.apply(W.last_cmd or {})
        if each: each(L, W)
        for x in L.events[k:]:
            if x["event"] == "held": end, why = "held safe", f"hold '{x.get('unit')}' after {(L.holding or {}).get('event', '?')}: {x.get('seen', '')}"
            elif x["event"] == "done" and x.get("unit") == "go" and W.mx - x0 >= tiles - 2: end, why = "reached", x.get("seen", "")
        k = len(L.events)
        if end == "held safe":
            bad = safe_truth(W)
            if bad: end, why = "held UNSAFE", f"by the world's truth: {'; '.join(bad)} | the loop said: {why}"
        if end: break
        if W.life <= 0: end, why = ("drowned" if W.cause == "drowning" else "dead"), str(W.cause)
        elif L.frozen or W.frozen:
            fz = [x for x in L.events if x["event"] == "frozen"]
            end, why = "frozen", f"{L.alarm}: " + (str(fz[-1].get("why")) if fz else "")
        elif W.t - t0 > cap_s: end, why = "stuck", f"sim cap {cap_s:g} s; last: " + "; ".join(f"{x['event']} {x.get('unit') or ''} {str(x.get('seen') or x.get('why') or '')[:60]}" for x in L.events[-2:])
        elif time.time() - t_real > cap_wall: end, why = "stuck", f"wall cap {cap_wall:g} s at sim {W.t - t0:.0f} s"
    return dict(end=end, why=why, x=round(W.mx - x0, 1), t=round(W.t - t0, 1), wall=round(time.time() - t_real, 2), events=L.events, hold=(L.holding or {}).get("means"), trigger=(L.holding or {}).get("event"))


def swarm(n, seed0=0, verbose=False, say=print, tiles=200):
    """N seeded day runs of walk_run with draw_surprises, in ONE process. -> the rows."""
    os.environ["REHEARSE_DIR"] = os.environ.get("REHEARSE_DIR") or os.path.join(HERE, "runs", "rehearse_swarm"); os.makedirs(_dir(), exist_ok=True)
    rows = []; T = time.time()
    for seed in range(seed0, seed0 + n):
        W = surface_world(seed, "day"); sur = draw_surprises(seed, W, tiles)
        r = walk_run(seed, W, tiles); r["seed"] = seed; r["surprises"] = sur; rows.append(r)
        if verbose:
            say(f"seed {seed}: {'; '.join(sur) or 'no surprise'} -> {r['end']} ({r['why']}) at +{r['x']} in {r['t']} s sim, {r['wall']} s wall")
            for x in r["events"]: say(f"   t {x['t']:6.1f} {x['event']} {x.get('unit') or ''} {str(x.get('seen') or x.get('why') or '')[:140]}")
    cnt = {}
    for r in rows:
        k = r["end"] + (f" ({r.get('hold')} after {r.get('trigger')})" if r["end"] in ("held safe", "held UNSAFE") else
                        f" ({r['why'].split(':')[0][:40]}{', after ' + str(r.get('trigger')) if r.get('trigger') else ''}"
                        f"{', nearest mark out of reach' if 'more than the' in r['why'] else ', hurt again while holding' if 'hit again while holding' in r['why'] else ', a new event while holding' if 'while holding' in r['why'] else ''})" if r["end"] == "frozen" else "")
        cnt[k] = cnt.get(k, 0) + 1
    say(f"SWARM {n} runs (seeds {seed0}..{seed0 + n - 1}), walk east {tiles}, sheet [wet -> hold, hit -> stance guard], hold=back, safe=start; "
        f"{time.time() - T:.0f} s wall, slowest run {max(r['wall'] for r in rows):.1f} s")
    for k, v in sorted(cnt.items(), key=lambda x: -x[1]): say(f"  {v:4d}  {k}")
    bad = [r for r in rows if r["end"] not in ("reached", "held safe")]
    for r in bad: say(f"  seed {r['seed']}: {r['end']}{' after ' + str(r.get('trigger')) if r.get('trigger') else ''}: {r['why'][:170]} | {'; '.join(r['surprises']) or 'no surprise'} | at +{r['x']}, {r['t']} s")
    p = _p("swarm_rows.jsonl")
    with open(p, "w", encoding="utf-8") as f:
        for r in rows: f.write(json.dumps({k: v for k, v in r.items() if k != "events"}, default=str) + "\n")
    say(f"  rows: {p}; replay one: rehearse.py swarm 1 --seed0 SEED --verbose")
    return rows


# ---------------------------------------------------------------- a plan run without me in between
def _outcome(S, extra=None):
    if extra: return extra
    r = S.get("last_res") or []
    if not r: return dict(event="nothing ran")
    t, e, s = r[-1]; return dict(e, task=t, s=s)


def _match(expect, out):
    if not expect: return True
    ev, _, sub = str(expect).partition(":")
    if ev.strip().lower() != str(out.get("event", "")).lower(): return False
    txt = str(out.get("seen") or "") + " " + str(out.get("why") or "")
    return not sub.strip() or sub.strip().lower() in txt.lower()


def plan(path, say=print):
    """rehearse.py plan FILE: a whole plan, no look of mine in between. FILE: a JSON list of steps, or {"seed", "start", "world":
    "surface"|"gen", "flat", "surprises": [...], "first": FILE, "steps": [...]}. A step: {"think": S (clock before it, default THINK_S),
    "goal": "what=... limit=... measure=... predict=...", "sheet": FILE or {...}, "judge": "on|behind TEXT", "tasks": [lines as
    step.py takes them], "first": FILE, "budget": S, "anyway": bool, "expect": "EVENT[: text in its seen/why]"}.
    Under a plan the goal rule is live's: no goal = a remark. -> exit code (1: anything refused or idle)."""
    P = json.load(open(path, encoding="utf-8"))
    if isinstance(P, list): P = dict(steps=P)
    os.environ["REHEARSE_DIR"] = os.environ.get("REHEARSE_DIR") or os.path.join(HERE, "runs", "rehearse_plan"); os.makedirs(_dir(), exist_ok=True)
    seed = int(P.get("seed", 0)); start = P.get("start", "day")
    W = surface_world(seed, start, flat=bool(P.get("flat"))) if P.get("world", "surface") == "surface" else gen(seed, start)
    sur = [surprise(W, d) for d in P.get("surprises", ())]
    log = []; S = new(seed, "plan " + os.path.basename(path), 60.0, start, say=log.append, W=W, goal_on=True)
    trace = _p(time.strftime("plan_%Y%m%d_%H%M%S.jsonl")); tf = open(trace, "w", encoding="utf-8")
    refusals, idles, frozen, wrong, startup = [], [], [], [], []
    say(f"PLAN {path}: seed {seed}, {start}, world {P.get('world', 'surface')}" + (f"; {'; '.join(sur)}" if sur else ""))
    for i, st in enumerate(P["steps"], 1):
        S["over"] += float(st.get("think", THINK_S)); extra = None; buf = []
        wl = lambda: wall(S)
        if st.get("goal"):
            sh = st.get("sheet")
            if isinstance(sh, dict): sp = _p(f"plan_sheet_{i}.json"); json.dump(sh, open(sp, "w", encoding="utf-8")); sh = sp
            rc = goalrec.cli_goal(["set"] + shlex.split(st["goal"]) + ([f"sheet={sh}"] if sh else []), goal_path(), None, clock=wl, say=buf.append, extra=False)
            extra = dict(event="goal set" if rc == 0 else "goal NOT set", seen=" | ".join(buf)[:300])
            if rc: refusals.append((i, "goal set", buf[-1] if buf else "?"))
            elif sh and not goalrec.active_sheet(goalrec.load(goal_path())): refusals.append((i, "sheet", next((l for l in buf if "sheet NOT set" in l), "?")))
        elif st.get("sheet"):
            sh = st["sheet"]
            if isinstance(sh, dict): sp = _p(f"plan_sheet_{i}.json"); json.dump(sh, open(sp, "w", encoding="utf-8")); sh = sp
            rc = goalrec.cli_goal(["sheet", sh], goal_path(), None, clock=wl, say=buf.append, extra=False); extra = dict(event="sheet set" if rc == 0 else "sheet NOT set", seen=" | ".join(buf)[:300])
        if st.get("judge"):
            v, _, txt = st["judge"].partition(" "); rc = goalrec.cli_goal(["judge", v, txt], goal_path(), None, clock=wl, say=buf.append, extra=False)
            extra = dict(event="judged" if rc == 0 else "judge refused", seen=" | ".join(buf)[:300])
        if st.get("tasks"):
            extra = None; S = step(st["tasks"], first=st.get("first", P.get("first")), budget=float(st.get("budget", 25.0)), anyway=bool(st.get("anyway")),
                                   say=buf.append, S=S, think=0.0)
        out = _outcome(S, extra) if st.get("tasks") else (extra or dict(event="nothing"))
        evs = (S.get("last_events") or []) if st.get("tasks") else []
        fz = [e for e in evs if e.get("event") == "frozen" and e.get("why") != "stop"]
        if fz and out.get("event") not in ("NOT SENT", "refused"): out = dict(event="frozen", why=str(fz[0].get("why")), after=out.get("event"))   # the loop froze in the step: that is its outcome
        seen_why = set()
        for e in evs:
            if e.get("event") == "refused": refusals.append((i, e.get("unit") or "?", str(e.get("why")))); seen_why.add(str(e.get("why")))
        for e in fz: frozen.append((i, str(e.get("why"))))
        if st.get("tasks"):
            for t, e, s in S.get("last_res") or []:
                if e.get("event") in ("NOT SENT", "refused") and str(e.get("why") or e.get("seen")) not in seen_why:
                    refusals.append((i, t, str(e.get("why") or e.get("seen"))))
            t_open = None
            for a, b, why in (S.get("acc") or {}).get("idle", []):
                if b - a < 1.0: continue
                # the gap between the loop's start and the first task (step.py's measured 2.4 s, TO_TASK): live it is there too
                if t_open is None and abs((b - a) - TO_TASK) < .05: startup.append((i, round(b - a, 1))); t_open = a; continue
                idles.append((i, round(a, 1), round(b - a, 1), why))
        ok = _match(st.get("expect"), out)
        if not ok: wrong.append((i, st.get("expect"), out))
        Wn = S["W"]
        say(f"step {i} [{_mmss(wall(S))}] {' | '.join(st.get('tasks') or []) or ('goal set' if st.get('goal') else 'judge' if st.get('judge') else 'sheet')}: "
            f"{out.get('event')} {str(out.get('seen') or out.get('why') or '')[:150]}  (expected: {st.get('expect') or '-'}{'' if ok else '  <-- NOT AS EXPECTED'}) "
            f"me +{Wn.mx - Wn.spawn_x:.1f}, life {max(0, Wn.life):.0f}")
        tf.write(json.dumps(dict(step=i, clock=round(wall(S), 1), tasks=st.get("tasks"), expect=st.get("expect"), outcome=out, ok=ok, said=buf,
                                 events=evs, idle=(S.get("acc") or {}).get("idle", []), x=round(Wn.mx - Wn.spawn_x, 1), y=round(Wn.my, 1)), default=str) + "\n")
        tf.flush()
    tf.close()
    say("SELF-CONSISTENCY")
    say(f"  refusals: {len(refusals)}"); [say(f"    step {i} {u}: {w[:200]}") for i, u, w in refusals]
    say(f"  idle (no task, nothing held, not frozen, 1 s or more): {sum(d for _, _, d, _ in idles):.1f} s"); [say(f"    step {i} from game {a} s for {d} s: {w}") for i, a, d, w in idles]
    say(f"  start-up gaps (loop started -> first task, nothing held, {TO_TASK:g} s as measured live; not counted as idle): {len(startup)} steps, {sum(d for _, d in startup):.1f} s")
    say(f"  frozen: {len(frozen)}"); [say(f"    step {i}: {w[:200]}") for i, w in frozen]
    say(f"  not as expected: {len(wrong)}"); [say(f"    step {i}: expected {e}, got {o.get('event')} {str(o.get('seen') or o.get('why') or '')[:120]}") for i, e, o in wrong]
    say(f"  trace: {trace}")
    return 1 if (refusals or idles) else 0


def lakes(n, sheet=True, x0=8, x1=14, seed0=0, say=print, verbose=False):
    """R2: N day walks east 200 into one lake (x in x0..x1 tiles from the start, width and depth by the swarm's ranges), with the
    swarm's sheet or with none (the goal alone). -> rows."""
    os.environ["REHEARSE_DIR"] = os.environ.get("REHEARSE_DIR") or os.path.join(HERE, "runs", "rehearse_swarm"); os.makedirs(_dir(), exist_ok=True)
    rows = []
    for seed in range(seed0, seed0 + n):
        r = random.Random(seed * 31 + 5); W = surface_world(seed, "day")
        sur = add_lake(W, r.randint(x0, x1), r.randint(*N["lake_w"]), r.randint(*N["lake_d"]))
        R = walk_run(seed, W, 200, sheet=SWARM_SHEET if sheet else None); R["seed"] = seed; R["lake"] = sur; rows.append(R)
        say(f"  seed {seed}: {sur}: {R['end']} at +{R['x']} ({str(R['why'])[:150]}), life {max(0, W.life):.0f}, breath min {W.breath_min:.1f} s")
        if verbose:
            for x in R["events"]: say(f"     t {x['t']:6.1f} {x['event']} {x.get('unit') or ''} {str(x.get('seen') or x.get('why') or '')[:140]}")
    cnt = {}
    for R in rows: cnt[R["end"]] = cnt.get(R["end"], 0) + 1
    say(f"LAKES {n} ({'with the sheet' if sheet else 'NO sheet'}, lake {x0}-{x1} tiles east): " + ", ".join(f"{k} {v}" for k, v in cnt.items()))
    return rows


def calib_walk(tiles=45, say=print):
    """R4: one `go` of N tiles on flat open ground by day, task set -> done, in game seconds (the flight: 6.8 s for 45)."""
    os.environ["REHEARSE_DIR"] = os.environ.get("REHEARSE_DIR") or os.path.join(HERE, "runs", "rehearse_swarm"); os.makedirs(_dir(), exist_ok=True)
    W = surface_world(0, "day", flat=True); r = walk_run(0, W, tiles, sheet=None, goal=None)
    d = next((x for x in r["events"] if x["event"] == "done" and x.get("unit") == "go"), None)
    say(f"calibration: go {tiles} on flat ground: {r['end']}, +{r['x']} tiles; the go's own seconds {d and d.get('seconds')}; ticks from set to done {r['t']} s sim")
    return d and d.get("seconds")


# ======================================================================== command line
def main(argv):
    if not argv or argv[0] in ("-h", "--help"): print(__doc__); return
    cmd = argv[0]
    if cmd == "new":
        a = [x for x in argv[1:] if x != "--swarm"]; seed = a[0] if a else "0"; o = dict(zip(a[1::2], a[2::2]))
        W = None; goal, sheet = o.get("--goal"), o.get("--sheet")
        if "--swarm" in argv:                  # the swarm's world, surprises, goal and sheet for this seed: replay one alone, step by step
            W = surface_world(int(seed), "day"); print("swarm world: " + ("; ".join(draw_surprises(int(seed), W)) or "no surprise"))
            if not goal:
                goal = SWARM_GOAL; sheet = _p("swarm_sheet.json"); json.dump(SWARM_SHEET, open(sheet, "w", encoding="utf-8"))
            print("first lines as the swarm's: " + _p("swarm_first.jsonl")); open(_p("swarm_first.jsonl"), "w", encoding="utf-8").write("".join(json.dumps(c) + "\n" for c in SWARM_FIRST))
        elif o.get("--world") == "surface": W = surface_world(int(seed), o.get("--start") or "day")
        new(seed, o.get("--task", "find a cave, find a heart"), float(o.get("--minutes", 60)), o.get("--start"), W=W, goal=goal, sheet=sheet); return
    if cmd == "goal":                          # live.py goal ... on the rehearsal's record and clock (set, sheet, judge, add, end, show)
        S = load(); sys.exit(goalrec.cli_goal(argv[1:], goal_path(), None, clock=lambda: wall(S), extra=False))
    if cmd == "plan": sys.exit(plan(argv[1]))
    if cmd == "swarm":
        a = argv[1:]; n = int(a[0]) if a and not a[0].startswith("--") else 200
        s0 = int(a[a.index("--seed0") + 1]) if "--seed0" in a else 0
        swarm(n, s0, verbose="--verbose" in a); return
    if cmd == "lakes":
        a = argv[1:]; n = int(a[0]) if a and not a[0].startswith("--") else 20
        g = lambda k, d: int(a[a.index(k) + 1]) if k in a else d
        lakes(n, "--nosheet" not in a, g("--x0", 8), g("--x1", 14), g("--seed0", 0), verbose="--verbose" in a); return
    if cmd == "calib": calib_walk(int(argv[1]) if len(argv) > 1 else 45); return
    if cmd == "ocean":
        a = argv[1:]; s0, n = int(a[1]), int(a[2])
        ocean(a[0], list(range(s0, s0 + n)), a[a.index("--start") + 1] if "--start" in a else "day", verbose="--verbose" in a, wide="--wide" in a, dim="--dim" in a); return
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
