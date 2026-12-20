"""core/agent.py   One agent: one intention at a time, every one judged by its outcome.

The player, 20 Dec: "keep walking towards either end until you find a very big cave. Then just go inside ... If there's any
obstacles like slime or whatever, just kill it or just ignore it and jump over it." "You have too many unnecessary movements."
"Calculate from your own actions your hit and miss rate ... in terms of your intended outcome." "Penalize unnecessary actions."

A VERB is a generator: it gets a State each look, gives an Intent, and ends with (hit, why). `Run.do` runs one verb at a time,
counts the key changes it makes, and writes one ledger row: verb, meant, got, hit, seconds, keys, life lost. Nothing else may
press a key. The same code runs on the practice world (overworld.py), on a film, and on the game (limbs/game.py gives the State).

Units: tiles and seconds, y down; State.grid[row, col] is tile (at[0] + col, at[1] + row).
"""
import json, math, os, sys, time
from dataclasses import dataclass, asdict
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "limbs"))
from world import Intent, EMPTY, SOLID, PLATFORM, WATER, DARK, WHIP, TORCH
sys.path.insert(0, HERE); import means

LOW_LIFE = .4                                   # below this share of life a verb ends: the agent decides, not the verb
REACH = 2.6                                     # tiles my sword covers ahead (Wooden Sword)
JUMP = 5.5, 9.0                                 # tiles a jump covers from a stand and at a run (practice legs, measured: 9.0 long, 6.2 high, .8 s)
LAG = .25                                       # seconds from what I see to my key working: the picture is late, the key too
SAFE_DROP = 6                                   # rows one column may lie below the one before it and I run on; a deeper step down is a pit to me (a slope never has one)
PIT = 99                                        # Floor.drop: air seen going down and no floor
PIT_AIR = 5                                     # rows of seen air over the dark that make a pit; less is only something unknown
AHEAD = 20                                      # tiles I look ahead: the ground reading is up to a second old, and I run 11 tiles a second


@dataclass
class Row:
    verb: str; meant: str; got: str; hit: bool; seconds: float; keys: int; life_lost: float; where: str = "practice"


class Ledger:
    """Every verb call. Hit rate by verb, and keys spent per hit: unnecessary actions show here and cost in every comparison."""
    def __init__(self, path=None, where="practice"):
        self.rows, self.path, self.where = [], path, where

    def add(self, row):
        row.where = self.where; self.rows.append(row)
        if self.path:
            with open(self.path, "a", encoding="utf-8") as f: f.write(json.dumps({"t": time.strftime("%Y-%m-%d %H:%M:%S"), **asdict(row)}) + "\n")

    def table(self):
        out = {}
        for r in self.rows:
            a = out.setdefault(r.verb, dict(n=0, hit=0, seconds=0.0, keys=0)); a["n"] += 1; a["hit"] += r.hit; a["seconds"] += r.seconds; a["keys"] += r.keys
        return out


class Floor:
    """What the ground reader last told me, kept between its readings (it answers about twice a second)."""
    def __init__(self): self.grid = None; self.at = (0, 0); self.t = None

    def look(self, s):
        if s.grid is not None: self.grid, self.at, self.t = s.grid, s.at, s.t
        elif self.t is None: self.t = s.t

    def thin(self, c, r, void=6):
        """Is the floor at (c, r) one tile thick over a void? Live, an open shaft under the sky reads exactly so: its top row
        "solid", air below (ground.py `doubtful`: 62 of 62 pictures). Thin earth over a cave reads so too, seven times in eight."""
        return self.tile(c, r) in (SOLID, PLATFORM) and all(self.tile(c, r + k) == EMPTY for k in range(1, void + 1))

    def tile(self, c, r):
        if self.grid is None: return DARK
        j, i = c - self.at[0], r - self.at[1]
        return int(self.grid[i, j]) if 0 <= i < self.grid.shape[0] and 0 <= j < self.grid.shape[1] else DARK

    def drop(self, c, feet, down=13):
        """Column c from my feet: rows down to its floor (negative: a wall that high), PIT (air seen all the way, no floor),
        or None (not known). Unknown is not a pit: by day most unknown tiles are plants and things (the player's film, validate.py)."""
        if self.tile(c, feet - 1) in (SOLID, PLATFORM):                           # a wall in front of my legs is for the jump, never a hole
            r = feet - 1
            while r > feet - 14 and self.tile(c, r - 1) in (SOLID, PLATFORM): r -= 1
            return r - feet
        for r in range(feet, feet + down):
            t = self.tile(c, r)
            if t in (SOLID, PLATFORM): return r - feet
            if t == DARK: return PIT if r - feet >= PIT_AIR else None
        return PIT

    def roof(self, c, feet, rows=12):
        """Is there ground over my head within `rows`? (Inside a cave: yes. Under the sky: no.)"""
        return any(self.tile(c, r) == SOLID for r in range(feet - rows, feet - 3))

    def water(self, c, feet):
        return any(self.tile(c, r) == WATER for r in range(feet - 2, feet + 3))


def evidence(s, i, me_hit, harmless):
    """Is thing i an enemy by what I have seen? It shows a bar, it comes at me, or I was just hit. (20 Dec: the Guide was fought.)"""
    x, y, vx, vy = s.foes[i]
    if any(abs(x - hx) < 2.5 and abs(y - hy) < 3 for hx, hy, till in harmless if s.t < till): return False
    bar = bool(getattr(s, "bars", None) and s.bars[i]); coming = (s.x - x) * vx > 0 and abs(vx) > 1.2
    return bar or coming or me_hit


SAW = {}                                        # what the last 'sheer drop' was made of, for the ledger
STEP_UP = 2                                     # rows of step that need a jump: the game walks up one row by itself (wiki; the practice world does it too; to see live)
COUNT = dict(hops=0, bumps=0, pits=0, over=0, pools=0)           # this run: steps jumped ahead of time, walls I ran into first, pits jumped
BRAKE = 5.0                                     # tiles before a pit where the walk ends if I will not jump it (2.8 tiles of lag at a run, 1.4 to stop)


def ahead(floor, x, y, vx, side, vy=0.0):
    """What the ground ahead asks of me, from the last ground reading and where I am:
      'walk'        nothing: hold the walk key
      'hop' / 'hop high'   a step up is coming: jump now, before I run into it (the player, 20 Dec: "you can anticipate the block
                    and jump beforehand, so it doesn't break your momentum"); high = 3 rows and more, the jump key held long
      'jump'        a pit, now: jump and hold the walk key ('land jump': called while I fall off a step, for the moment I land)
      'sheer drop'  a pit I will not jump: the walk ends, 5 tiles before it
      'sea'         water as far as I see: the walk ends
      'back'        in the air and a pit where I come down: steer back
      'slow'        I see fewer than 6 tiles of ground ahead and I am running: let go until I am slow enough to stop inside what I see
    I jump a pit only when it is a clean one: flat ground for 4 tiles before it, the far side not a wall, and narrow enough for a
    running jump with the pit under its middle (my key lands 2.8 tiles late at a run: the middle leaves room both ways). Every
    other pit ends the walk: in practice the messy ones (a step at the lip, a wall behind) killed one walk in ten, and a stop
    costs a decision while a fall costs the life. No state: the same call judges a film frame (film_test.py) and a practice step."""
    if floor.grid is None: return "walk"
    feet = int(round(y)); col = int(math.floor(x)); base = floor.drop(col, feet, down=20); xp = x + side * abs(vx) * LAG      # where I am when my key works
    air = base not in (None, PIT) and 1 < base <= SAFE_DROP + 2                  # falling to a floor I see (off a step): I judge the ground from where I land,
    soon = True; land = 0.0                                                       # and my keys wait for the landing (the player, 20 Dec: "keep holding the walk key, after landing then jump")
    if air:
        v = max(0.0, vy); t = (-v + math.sqrt(v * v + 180.0 * base)) / 90.0; soon = t <= LAG - .02; land = abs(vx) * t      # 90 tiles/s2: the game's fall
    if base not in (None, PIT) and (base <= 1 or air):
        prof = []; thin = []; level = feet + base                                            # each column against the one before it: on a slope my own feet are no measure
        for k in range(1, AHEAD + 1):                                             # (20 Dec, practice: against my feet a cave mouth's slope read as a pit, the live stall again)
            d = floor.drop(col + side * k, level); d = PIT if d is not None and d > SAFE_DROP else d; prof.append(d)
            if d not in (None, PIT): level += d
            thin.append(d not in (None, PIT) and floor.thin(col + side * k, level))
        k = 0
        while k < AHEAD:                                                          # a thin floor at most 4 tiles wide, over a void: maybe a shaft my reader lidded.
            j = k                                                                 # I jump it: one jump against one life. A wide thin floor is a cave roof: walked.
            while j < AHEAD and thin[j]: j += 1
            if 0 < j - k <= 4: prof[k:j] = [PIT] * (j - k)
            k = max(j, k + 1)
        pit = next((k for k, d in enumerate(prof) if d == PIT), None)
        sight = next((k for k, d in enumerate(prof) if d is None), AHEAD)         # tiles of ground I see ahead. I do not outrun my eyes: at a run I need 6
        if not air and sight < 6 and (pit is None or pit > sight) and abs(vx) > 4.5: return "slow"      # (2.8 of lag, 1.4 to stop, and room to judge); in torch light I see about 4
        if sum(floor.water(col + side * k, feet + base) for k in range(1, 15)) >= 11: return "sea"
        step = next((k for k, d in enumerate(prof[:pit]) if d is not None and d <= -STEP_UP), None)
        if step is not None and (pit is None or pit - step > 10):                 # a step up, and no pit to land in behind it
            h = -prof[step]; gap = (col + side * (step + 1) + (0 if side > 0 else 1) - xp) * side
            if soon and h <= 5 and -.5 < gap <= .6 * h + 1.2 and abs(vx) > 3: return "hop" if h <= 2 else "hop high"      # I rise a row in .05 s and run .6 tiles meanwhile
        if pit is None:                                                           # a pool with its far bank in sight: over it at a run (the player, card V1). Short of the bank I only get wet
            wet = [floor.water(col + side * k, feet + base) for k in range(1, AHEAD + 1)]; a = next((k for k, v in enumerate(wet) if v), None)
            if a is not None and not air and abs(vx) >= 8:
                n = next((k for k in range(a, AHEAD) if not wet[k]), AHEAD) - a; gap = (col + side * (a + 1) + (0 if side > 0 else 1) - xp) * side
                if 3 <= n <= 8 and -.5 < gap <= max(.4, (JUMP[1] - n) / 2): return "pool"
            return "walk"
        edge = any(d is not None and d != PIT and d >= 2 for d in prof[max(0, pit - 4):pit])      # a step down right before it: no room to land and jump
        far = next((k for k in range(pit + 1, AHEAD) if prof[k] != PIT), None)
        gap = (col + side * (pit + 1) + (0 if side > 0 else 1) - xp) * side       # tiles to the pit when my key works
        flat = sum(abs(d) for d in prof[max(0, pit - 4):pit] if d is not None) <= 1          # one tile of the four may be off by one: my reader is that wrong
        wall = far is not None and min((d for d in prof[far:far + 2] if d is not None), default=0) <= -2
        clean = far is not None and flat and not wall and not edge and far - pit <= JUMP[1] - 3 and abs(vx) >= 8
        if air:                                                                   # I cannot stop in the air: land before it and jump, or steer back
            if clean and pit + 1 - land >= 1.0: return "land jump" if soon and gap <= (JUMP[1] - (far - pit)) / 2 else "walk"
            return "back" if pit + 1 - land < 3.0 else "walk"
        if clean:
            return "jump" if gap <= (JUMP[1] - (far - pit)) / 2 else "walk"
        if gap <= BRAKE:
            SAW.update(far=far, pit=pit, flat=flat, wall=wall, vx=round(float(vx), 1), prof=prof[:12]); return "sheer drop"
    elif base == PIT or (base is not None and base > 1):                         # in the air, high up or over a pit
        if PIT in [floor.drop(int(math.floor(xp)) + side * k, feet, down=24) for k in (-1, 0, 1, 2)]: return "back"
    return "walk"


def walk(side, policy="pass", until=None, budget=600.0, torch=True, light=None, fear=None):
    """Walk one way until `until(s, floor)` says I am there. One tool (the sword), the walk key held.
    A step is jumped ahead of time, an obstacle when I bump it; a creature in reach is struck in passing ('pass': I never stop
    for it) or fought to the end ('stand': the old way, kept to measure it).
    Light: the walk needs to see the 'ground ahead' (means.NEEDS); `light` (a means.Light: what I own) says how. Default: a torch
    when torch=True, nothing when False (the old behaviour).
    Fear (core/fear.py, fed by the io each look): my top speed follows it, and above what a walk tolerates, with no fight on, the
    walk ends 'afraid' so that the chooser (fear.go) can look before I go on.
    Ends: there / blocked / sheer drop / sea / life low / dead / blind / no weapon / over budget / afraid."""
    lamp = light if light is not None else means.Light(["Torch"] if torch else [])
    s = yield Intent(slot=WHIP)
    floor = Floor(); t0 = s.t; still = 0.0; jumps = 0; jump_till = -1.0; last = s; best = s.x; life = s.life; hit_t = -9.0; low = 0; gone = 0; drop = 0
    harmless = []; struck = {}; calm = s.t; hold_gap = -1.0; use_till = -1.0; aim = None; vxs = []; unarmed = None; again = None; afraid = 0.0
    COUNT.update(hops=0, bumps=0, pits=0, over=0, pools=0, slow=0); SAW.clear(); sword_till = -1.0; mem = []
    while True:
        floor.look(s); now = s.t; dt = max(1e-3, now - last.t); vxs = (vxs + [s.vx])[-5:]; vx = sorted(vxs)[len(vxs) // 2]      # my speed: the middle of five looks (live it jumps about)
        # --- my life: one odd look is the reader, not a hit and not my death (live: a menu or the map hides the hearts)
        gone = gone + 1 if s.life <= 0 else 0; drop = drop + 1 if 0 < s.life <= life - 4 else 0
        if drop >= 2: hit_t = now
        if drop >= 2 or s.life > life or drop == 0 and s.life > 0: life = s.life if drop != 1 else life
        low = low + 1 if 0 < s.life < LOW_LIFE * s.full else 0
        if gone >= 3: return False, "dead"
        if low >= 3: return False, "life low"
        if now - t0 > budget: return False, "over budget"
        if now - floor.t > 1.5: return False, "blind"                             # no ground reading for 1.5 s: I do not run on an old picture
        if until and until(s, floor): return True, "there"
        # --- what I saw a moment ago is still there: a thing that drops out of sight (the dark once the torch is put away, my own
        # pointer over it live) is carried on along its way for 2 s, unless I see it again
        seen = list(s.foes); bars = list(getattr(s, "bars", None) or [False] * len(seen)); keep = []
        for fx, fy, fvx, fvy, t, bar in mem:
            px, py = fx + fvx * (now - t), fy
            if now - t < 2.0 and not any(abs(px - q[0]) < 2.5 and abs(py - q[1]) < 3 for q in seen):
                keep.append((fx, fy, fvx, fvy, t, bar)); s.foes = s.foes + [(px, py, fvx, fvy)]; bars.append(bar)
        mem = keep + [(q[0], q[1], q[2], q[3], now, bars[k]) for k, q in enumerate(seen)]
        if getattr(s, "bars", None) is not None: s.bars = bars
        # --- what I hold: in the dark a torch, so that I see what comes (the player wrote "torch" on 5 of 18 cards); the sword when a
        # fight comes and for 3 s after it, so the bar is not switched back and forth (the player, 20 Dec, on switching all the time)
        dark = bool(getattr(s, "night", False)); threat = any(evidence(s, k, now - hit_t < 1.5, harmless) and abs(f[0] - s.x) < 9 for k, f in enumerate(s.foes))
        if threat or now - hit_t < 1.5: sword_till = now + 3.0
        want, item = lamp.step("ground ahead", dark, now, means.seen(floor.grid, floor.at, s.x, s.y, "ground ahead", side, DARK), TORCH, s.slot == TORCH)
        hand = TORCH if want == TORCH and now > sword_till else WHIP           # a hands-free light (helmet, potion, pet) leaves the sword in hand
        i = Intent(slot=hand, side=side)
        if item: i.item = item                                                    # switch a means on (equip, drink, summon): the world or the pilot does it
        # --- creatures: evidence first
        harmless = [h for h in harmless if now < h[2]]; struck = {k: v for k, v in struck.items() if now - v < 4.0}
        bars = getattr(s, "bars", None)
        foes = [(abs(f[0] - s.x), k) for k, f in enumerate(s.foes) if evidence(s, k, now - hit_t < 1.5, harmless) and abs(f[1] - s.y) < 4.5]
        near = min(foes, default=None)
        if near and near[0] < REACH + .8:
            fx, fy = s.foes[near[1]][:2]; use_till = now + .12; aim = (9.0 if fx >= s.x else -9.0, -1.0)      # the pointer far past it: near me it hides what I look at (live, death 65)
            if bars is not None and not bars[near[1]]:                            # struck and no bar after a moment: a friend, leave it. Only where bars are seen at all
                cell = (round(fx / 3), round(fy / 3)); first = struck.setdefault(cell, now)
                if now - first > 1.0 and not any(abs(fx - h[0]) < 2.5 and abs(fy - h[1]) < 3 for h in harmless): harmless.append((fx, fy, now + 120))
        elif now - hit_t < 1.0 and not near:                                      # hit, and nothing seen: it stands on me, where my eyes are blind (live). Strike the way I go
            use_till = now + .12; aim = (9.0 * side, -1.0)
        if now < use_till and s.slot == WHIP: i.use = True; i.aim = aim          # never a click with the torch in hand: it would place one
        unarmed = (unarmed or now) if now < use_till and hand == WHIP and s.slot != WHIP else None          # I mean to strike and the sword is not in my hand
        if unarmed and now - unarmed > 1.5: return False, "no weapon"
        # --- the ground ahead: a pit is jumped; one I cannot clear ends the walk; so does the sea. All else is walked.
        what = ahead(floor, s.x, s.y, vx, side, s.vy) if now > hold_gap else "walk"
        if what in ("sea", "sheer drop"): return False, what
        if policy == "stand":                                                     # the old way: stop for every enemy within 6 tiles, until 2 s calm
            if near and near[0] < 6: calm = now
            if now - calm < 2.0 and near:
                fx = s.foes[near[1]][0]; i.side = 0 if near[0] < REACH else (1 if fx > s.x else -1)
                if i.side and ahead(floor, s.x, s.y, vx, i.side, s.vy) in ("sea", "sheer drop", "jump"): i.side = 0      # never after it over an edge
                s2 = yield i; last, s = s, s2; continue
        if what in ("jump", "land jump"):                                         # 'land jump' was called in the air, for the moment I touch down: if the press came early the
            jump_till = now + .45; hold_gap = now + .9; COUNT["pits"] += 1; again = now + LAG + .1 if what == "land jump" else None      # game ignores it, so I check once I can see it

        if what == "pool": jump_till = now + .45; hold_gap = now + .9; COUNT["pools"] += 1
        if what == "walk" and policy == "pass" and now > jump_till + .3:          # something on the ground in my way: over it, at a run (the player, cards R3, R4, V4:
            for fx, fy, fvx, fvy in s.foes:                                       # "knock it down then jump", "jump over it"). Friend or foe, a jump costs nothing; only an enemy is struck
                gap = (fx - s.x) * side - (abs(vx) + max(0.0, -fvx * side)) * LAG
                if .3 < gap <= 2.8 and abs(fy - s.y) < 2.5 and abs(vx) > 5 and open_run(floor, s.x, s.y, side): jump_till = now + .45; COUNT["over"] += 1; break
        if what in ("hop", "hop high") and now > jump_till + .25: jump_till = now + (.15 if what == "hop" else .45); COUNT["hops"] += 1
        if what == "back" and i.side: i.side = -side
        if what == "slow": i.side = 0; COUNT["slow"] = COUNT.get("slow", 0) + 1
        if fear is not None:                                                      # fear: my speed is capped by it; too much of it and no fight on: stop and let the chooser look
            if what == "walk" and fear.top_speed() < means_vmax(fear) and abs(vx) > fear.top_speed() and now > jump_till: i.side = 0
            afraid = afraid + dt if not fear.allows("walk") and now > sword_till and not near and now > fear.brave_till else 0.0
            if afraid > .3 and now - t0 > .5: return False, "afraid"
        # --- blocked: jump; three jumps without ground gained end the walk
        moved = abs(s.x - last.x) / dt
        still = still + dt if moved < 1.0 and now > jump_till else 0.0
        if abs(s.x - best) > 1.5: best = s.x; jumps = 0
        if still > .25:
            if jumps >= 3: return False, "blocked"
            jump_till = now + .4; jumps += 1; still = 0.0; COUNT["bumps"] += 1
        i.up = now < jump_till
        if again and now >= again and now < jump_till:                            # pressed for a landing: if I stand and do not rise, the press came early. Let go one look, press again
            d = floor.drop(int(math.floor(s.x)), int(round(s.y)), down=4)
            if d is not None and d != PIT and d <= 1 and abs(s.vy) < 2: i.up = False; jump_till = now + .45
            again = None
        s2 = yield i; last, s = s, s2


def open_run(floor, x, y, side, n=12, most=SAFE_DROP):
    """Is the ground ahead seen and whole for n tiles? (Before a jump over something: I must know where I come down.)"""
    feet = int(round(y)); col = int(math.floor(x)); base = floor.drop(col, feet, down=8)
    if base in (None, PIT) or base > 1: return False
    level = feet + base
    for k in range(1, n + 1):
        d = floor.drop(col + side * k, level)
        if d is None or d == PIT or d > most or d < -3: return False
        level += d
    return True


CROSS_DEEP = 3                                  # standing at a lip I trust a seen floor only this far down: a misread patch can floor a deadly pit (practice, 20 Dec)


def find_pit(floor, x, y, side):
    """The first pit ahead, from where I stand -> dict(col: its first column, n: columns wide, level: the row of its lip,
    far: the far side against the lip (minus = higher), ups: [(column, rows)] steps up of 2 and more on the way), or None."""
    feet = int(round(y)); col = int(math.floor(x)); base = floor.drop(col, feet, down=8)
    if base in (None, PIT) or base > 1: return None
    deep = lambda c, level: (lambda d: d is not None and (d == PIT or d > CROSS_DEEP))(floor.drop(c, level))
    level = feet + base; ups = []
    for k in range(1, AHEAD + 1):
        c = col + side * k; d = floor.drop(c, level)
        if d is None: return None                                                 # ground I cannot see before any pit: no plan
        if deep(c, level):
            n = 1
            while n <= 6 and deep(c + side * n, level): n += 1
            return dict(col=c, n=n, level=level, far=floor.drop(c + side * n, level), ups=ups)
        if d <= -2: ups.append((c, -d))
        level += d
    return None


def cross(side, budget=30.0):
    """Cross a pit I stopped before, the careful way: creep to the lip in short pushes, stand, look again, and jump from standing.
    Nothing here depends on timing at speed: every key is pressed from a standstill, where my place is known and my lag costs
    nothing. A standing jump carries 5.5 tiles, so a pit up to 3 wide; a step up on the way is hopped from beside it.
    Ends: crossed / no pit after all (the ground was whole: go on) / ground unseen / too wide / far side unseen / far wall / lost the pit / fell / dead / over budget."""
    s = yield Intent(slot=WHIP)
    floor = Floor(); t0 = s.t; hops = 0; plan = None; crept = 0.0; stuck = 0
    def hold(i, secs):                                                            # one intent for a time, by the clock, not by looks
        nonlocal s
        t = s.t
        while s.t - t < secs: s = yield i; floor.look(s)
    def settle(most=1.5):                                                         # no key until I stand still
        nonlocal s
        t = s.t; calm = 0
        while s.t - t < most and calm < 3: s = yield Intent(slot=WHIP); floor.look(s); calm = calm + 1 if abs(s.vx) < .3 and abs(s.vy) < .5 else 0
    floor.look(s); yield from settle(2.5)
    while True:
        if s.life <= 0: return False, "dead"
        if s.t - t0 > budget: return False, "over budget"
        p = find_pit(floor, s.x, s.y, side)
        if p is None:                                                             # standing, I see no pit: what I saw at a run was a misreading, or a dark slope (the cave mouth
            if crept >= 8: return True, "no pit after all"                        # itself read so). I go on in short pushes, looking before each, and never onto ground I do not see
            if not open_run(floor, s.x, s.y, side, n=3, most=CROSS_DEEP): return False, "ground unseen"
            x1 = s.x; yield from hold(Intent(slot=WHIP, side=side), .225 * math.sqrt(2.0) * .8); yield from settle(); crept += abs(s.x - x1)
            if abs(s.x - x1) < .3:
                stuck += 1
                if stuck >= 3: return False, "blocked"
            continue
        if p["n"] > 3: return False, "too wide"
        if p["far"] is None: return False, "far side unseen"
        if p["far"] < -2: return False, "far wall"
        plan = p; edge = p["col"] + (0 if side > 0 else 1); goal = edge - side * .75; up = p["ups"][0] if p["ups"] else None
        if up: goal = up[0] + (0 if side > 0 else 1) - side * .75                # first to the foot of the step
        d = (goal - s.x) * side
        if abs(d) > .35:                                                          # a push sized to the way: .225 s for one tile from a standstill (the game's own .08 and .2)
            yield from hold(Intent(slot=WHIP, side=side if d > 0 else -side), max(.05, .225 * math.sqrt(abs(d)) * .8)); yield from settle(); continue
        if up:                                                                    # beside the step: up, and the walk key only until I am over its edge
            if hops >= 3: return False, "blocked"
            h = up[1]; y0 = s.y; hops += 1
            yield from hold(Intent(slot=WHIP, side=side, up=True), (3.2 * h + 7) / 60)
            yield from hold(Intent(slot=WHIP, up=True), max(0.0, ((16 * (h + .6) - 31) / 5 - 3.2 * h - 7) / 60)); yield from settle(2.5); continue
        x0 = s.x; life = s.life                                                   # at the lip, standing, the pit still there: jump
        yield from hold(Intent(slot=WHIP, side=side, up=True), .3); yield from hold(Intent(slot=WHIP, side=side), .5); yield from settle(2.5)
        over = (s.x - (edge + side * p["n"])) * side
        if over > .3 and floor.drop(int(math.floor(s.x)), int(round(s.y)), down=4) not in (None, PIT) and s.life > life - 30: return True, "crossed"
        if s.life <= 0: return False, "dead"
        if (s.x - x0) * side < .5: continue                                       # the jump did not happen: look again
        return False, "fell"


NEED_OF = {"far side unseen": "far side", "ground unseen": "pit bottom"}       # a verb's ending that is a question of light: what it needed to see


def light_far(side, need, lamp):
    """Light a far place I must see before going there (the far side of a pit, its bottom), with a light at a distance (flare,
    glowstick). The aim: down and ahead, where the pit is when cross() stopped. Ends: lit / no better / no means (-> the goal) ."""
    s = yield Intent(slot=WHIP)
    what, r = means.choose(need, lamp.owned, dict(failed=lamp.failed))
    if what != "use": return False, what + ": " + r
    floor = Floor(); t0 = s.t
    while s.grid is None and s.t - t0 < 1.0: s = yield Intent(slot=WHIP); floor.look(s)
    floor.look(s); count = lambda: means.seen(floor.grid, floor.at, s.x, s.y, need, side, DARK)
    chk = means.Check(r["name"], need, count(), s.t, r["on"]); i = Intent(slot=WHIP, aim=(side * 5.0, 6.0)); i.item = r["name"]
    s = yield i
    while True:
        floor.look(s); v = chk.look(s.t, count())
        if v != "wait":
            lamp.log.append((round(s.t, 1), r["name"], v))
            if v == "failed": lamp.failed.add(r["name"]); return False, "no better"
            return True, "lit"
        s = yield Intent(slot=WHIP)


def in_cave(tiles=8):
    """until: ground over my head for the last `tiles` I walked."""
    seen = {}
    def f(s, floor):
        c = int(math.floor(s.x)); seen[c] = floor.roof(c, int(round(s.y)))
        return sum(1 for k in range(c - tiles, c + tiles + 1) if seen.get(k)) >= tiles
    return f


class Run:
    """The single loop. io: sense() -> State, act(Intent); `tick()` advances the practice world or waits in the game."""
    def __init__(self, io, ledger=None, tick=None):
        self.io, self.ledger, self.tick = io, ledger or Ledger(), tick or (lambda: None); self.last = Intent(); self.keys = 0

    def count(self, i):
        a, b = self.last, i
        self.keys += (a.side != b.side) + (a.up != b.up) + (a.use != b.use) + (a.climb != b.climb); self.last = i

    def do(self, name, meant, gen):
        s = self.io.sense(); t0, k0, l0 = s.t, self.keys, s.life; hit, why = False, "broke"
        try:
            i = gen.send(None)
            while True:
                self.count(i); self.io.act(i); self.tick(); s = self.io.sense(); i = gen.send(s)
        except StopIteration as e:
            hit, why = e.value
        finally:                                                                  # whatever happens, no key stays down
            i = Intent(); self.count(i); self.io.act(i)
        row = Row(name, meant, why, bool(hit), round(s.t - t0, 1), self.keys - k0, round(max(0.0, l0 - max(0.0, s.life)), 1)); self.ledger.add(row); return row


def means_vmax(fear):
    """The uncapped top speed of fear.py: a cap only below it (a run reads above 11 tiles/s now and then: no cap by day)."""
    import fear as F
    return F.C["vmax"]
