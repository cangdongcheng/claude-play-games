"""core/melee_test.py   A small simulated lane for the guard's MELEE AT THE WEAPON'S REACH (holds.Guard, 22 Dec night), against the old
guard (the 22 Dec evening code, kept below as OldGuard, verbatim) on the same seeds. Offline: no game, no key, no file written.

    melee_test.py              all cases, 200 seeds each (about 2 minutes), the marks old vs new, the checks
    melee_test.py N            N seeds a case
    melee_test.py one CASE SEED [old]   one run with its events

The lane (1-D ground, flyers have a height; physics at 60 steps a second, the real loop.Loop ticking at .1 s on top):
  me        run speed travel.json run_speed (wiki 11.36 t/s); a held move key adds A t/s each s, let go on the ground I slow by D:
            A, D fitted to the step table of 21 Dec (memory body-step-table: .1 s .2 tiles, .2 .45, .3 1.4, .4 2.6; coast 3 from a run),
            printed with every run of this file. A hit: thrown away at 17.4 t/s (wiki Knockback: 23 mph) falling to 0 over THROWN_S
            (chosen: about 3 tiles, not measured), my keys count for nothing then; 0.67 s no further hit (wiki Invincibility_frames).
  weapon    one use = swing_s of the store (Wooden Sword 20/60 s, wiki); the side of a use is my FACING when it starts; a move key
            down while no use runs faces me that way (my reading of the frames, holds.Guard's turn note). Hits a creature once a use
            within [-BEHIND, reach] tiles on that side and 2.6 up (sim.SWORD, from memory). Damage: weapon damage - defense/2, x .85-1.15
            (the wiki's damage variance; my films say 5 a zombie hit, the formula 4). Knockback on it: kb x (1-resist)^2 px/tick (wiki
            Knockback, a weak hit), cancelled by its own walk at FIGHTER_ACC (GUESS: my memory of the fighter AI, 0.07 px/tick^2).
  walkers   knowledge/creatures/melee.json: speed, damage, life, defense, kb_resist; contact within CONTACT tiles (data: hit at 0-2.0,
            rescaled from 0-1.5: the film is 10.67 px a tile, not 14.07).
  flyers    the same store; flight toward me at sim.FLYER's numbers (from memory, unchecked: 22 t/s^2, 15 t/s across, 5.6 up).
  dark      by night a creature is in the "enemy" reading only within OWN_R of me or TORCH_R of a placed torch (scenario.py's
            placeholders 1.5 and 6); by day within 25. The bright share round me (body.light) .3 with a torch within 4, else 0.
  reading   the "enemy" reading as the upgraded reader would give it: nearest first, {side, tiles, up, east, name}; a test flag
            drops the name (today's reader names nothing).
Marks per case and guard: hits taken a minute, deaths, kills, time to the first kill, share of time the nearest harm stood inside the
weapon's band, the walk resumed (walk cases: 5 tiles gained after the last harm was gone). Every behaviour is a case that the old
guard fails first (its check printed with both numbers)."""
import math, os, random, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
import holds, loop
from loop import Stance, Loop
from spine import Board
from holds import enemy_side, scene_side, last_hit_side, OPP, TILE, _store, _facts

PHYS = 60                           # physics steps a second (the game's ticks)
TICK = .1                           # the loop's tick
STEP_TABLE = [(.1, .2), (.2, .45), (.3, 1.4), (.4, 2.6)]   # memory body-step-table (21 Dec stills)
RUN = holds.travel("run_speed", 11.36)
COAST = 3.0                         # tiles coasted from a run (memory body-step-table)
THROWN_V, THROWN_S = 17.4, .35      # wiki Knockback (23 mph away); duration chosen (about 3 tiles)
IMMUNE = 0.67                       # wiki Invincibility_frames
BEHIND, HIGH = .8, 2.6              # sim.SWORD (from memory)
FIGHTER_ACC = .07 * 3600 / 16       # GUESS: 0.07 px/tick^2 in t/s^2 (my memory of the fighter AI, not read)
CONTACT = 2.0                       # tiles: melee_spec_data summary 2 (hit at 0-1.5 read at 14.07 px a tile; x 1.32 for the film's 10.67)
FLY = dict(acc=22.0, top=15.0, up=5.6)   # sim.FLYER (from memory, unchecked)
OWN_R, TORCH_R, DAY_R = 1.5, 6.0, 25.0   # scenario.py placeholders; day: my view's half width
PXT = 60 / 16                       # 1 px/tick in tiles/s


def fit_steps():
    """A (t/s^2 while a key is held) and D (t/s^2 slowing when let go, from the coast of a run) closest to the step table."""
    D = RUN * RUN / (2 * COAST); best = None
    for A in [a / 2 for a in range(10, 101)]:
        err = 0.0
        for p, want in STEP_TABLE:
            v = min(RUN, A * p); tf = min(p, RUN / A); d = A * tf * tf / 2 + RUN * (p - tf) + v * v / (2 * D)
            err += (d - want) ** 2
        if best is None or err < best[0]: best = (err, A)
    A = best[1]
    rows = []
    for p, want in STEP_TABLE:
        v = min(RUN, A * p); tf = min(p, RUN / A); rows.append((p, want, round(A * tf * tf / 2 + RUN * (p - tf) + v * v / (2 * D), 2)))
    return A, D, rows


A_RUN, D_RUN, FIT_ROWS = fit_steps()


class Reading:
    def __init__(self, known, value=None, why=""): self.known, self.value, self.why = known, value, why


class Foe:
    def __init__(self, name, x, y=0.0, facts=None):
        self.name, self.x, self.y = name, float(x), float(y); f = facts or _facts(_store(os.path.join("creatures", "melee.json")), name)[0]
        self.speed, self.dmg, self.life = float(f.get("speed") or 3.73), float(f.get("damage") or 14), float(f.get("life") or 45)
        self.max_life, self.defense, self.resist, self.fly = self.life, float(f.get("defense") or 0), float(f.get("kb_resist") or 0), bool(f.get("flying"))
        self.vx = self.vy = 0.0; self.alive = True; self.hit_use = -1; self.dead_t = None


class Lane:
    """The body the loop drives: the methods holds.Guard, holds.Go and loop.Loop call."""
    def __init__(self, seed, night=False, lit_amb=False, weapon=("Wooden Sword", None), foes=(), face="east", named=True, reader=True):
        self.rng = random.Random(seed); self.t = 0.0; self.mx = 0.0; self.vx = 0.0; self.life = 100.0; self.face = face
        self.night, self.lit_amb, self.named, self.reader = night, lit_amb, named, reader
        wname, true = weapon; self.wname = wname
        f = _facts(_store("weapons.json"), wname)[0]; T = true or {}
        self.reach = float(T.get("reach") or (f.get("band") or [1.5, 2.0])[1]); self.swing = float(T.get("swing_s") or f.get("swing_s") or .5)
        self.wdmg, self.wkb = float(T.get("damage") or f.get("damage") or 7), float(T.get("knockback") or f.get("knockback") or 5)
        self.band = tuple(T.get("band") or (f.get("band") or [1.5, 2.0])[:2])
        self.bar = {"1": wname, "2": "Torch", "3": "Copper Pickaxe"}; self.item = "sword"; self.item_at = -9; self.want_item = "sword"
        self.use_left = 0.0; self.use_n = 0; self.use_face = face; self.thrown_till = -9.0; self.thrown_v = 0.0; self.imm_till = -9.0
        self.foes = list(foes); self.torches = []; self.last_cmd = {}; self.refusals = []; self.hist = []; self.hits = []; self.kills = []
        self.frozen = False; self.look_was = False; self.band_t = 0.0; self.near_t = 0.0; self.placed_at = []

    # ---- what the loop and the holds read
    def clock(self): return self.t
    def vitals(self): return dict(life=max(0.0, self.life), slain=self.life <= 0, night=self.night)
    def need(self, names): return []
    def freeze(self, why=""): self.frozen = True
    def let_go(self): pass
    def x(self): return self.mx * TILE
    def y(self): return 0.0
    def allow_dark(self, s, why=""): pass
    def view(self): return None
    def patch(self, way, half=40): return None
    def slot_for(self, word):
        hits = sorted(int(k) for k, v in self.bar.items() if word.lower() in str(v).lower() or (word == "sword" and k == "1"))
        return hits[0] if hits else None
    def lit_is(self, word): return self.item == word
    def light(self):
        if not self.night or self.lit_amb: return 0.0, .5
        return (1.0, .3) if any(abs(t - self.mx) <= 4 for t in self.torches) else (1.0, 0.0)
    def knock(self, t, span=.4):
        xs = [x for (tt, x) in self.hist if t - span <= tt <= t + span]
        if len(xs) < 2 or abs(xs[-1] - xs[0]) < 6: return None
        return "east" if xs[-1] > xs[0] else "west"
    def seen(self, f):
        if not self.night or self.lit_amb: return abs(f.x - self.mx) <= DAY_R
        return abs(f.x - self.mx) <= OWN_R or any(abs(f.x - t) <= TORCH_R for t in self.torches)
    def reading(self, name):
        if name == "night": return Reading(True, self.night)
        if name == "life": return Reading(True, self.life)
        if name == "names": return Reading(True, dict(self.bar))
        if name == "lit": return Reading(True, 1 if self.item == "sword" else None)
        if name == "enemy":
            if not self.reader: return Reading(False, None, "no enemy reader holds (today's: 3 of 19 hits of the quiz)")
            v = sorted((f for f in self.foes if f.alive and self.seen(f)), key=lambda f: math.hypot(f.x - self.mx, f.y))
            out = [dict(side="east" if f.x >= self.mx else "west", tiles=round(math.hypot(f.x - self.mx, f.y), 1), up=round(f.y, 1),
                        east=round(f.x - self.mx, 1), **({"name": f.name} if self.named else {})) for f in v]
            if out: return Reading(True, out)
            # nothing seen: by day "none near" is known; by night in the dark it is not (unknown is not clear)
            return Reading(True, []) if (not self.night or self.lit_amb) else Reading(False, None, "dark: nothing lit to read")
        return Reading(False, None, f"'{name}' not in the lane")

    # ---- the world under the loop's commands
    def apply(self, c):
        if self.frozen or self.life <= 0: return
        self.last_cmd = dict(c); legs, hand, ptr = c.get("legs") or {}, c.get("hand") or {}, c.get("pointer") or {}
        look = bool(hand.get("look"))
        if look: self.item = "torch"
        elif hand.get("item"):
            w_ = "pick" if "pick" in str(hand["item"]).lower() else "sword"
            if self.item != w_: self.item, self.item_at = w_, self.t              # the look let go / another slot: that item
        use = bool(hand.get("use"))
        if look and use and not self.look_was:                           # Smart Select + use: a torch placed beside me toward the pointer
            s = 1 if str(ptr.get("toward", "east")).endswith("east") else -1; self.torches.append(self.mx + s); self.placed_at.append(self.t)
        self.look_was = look and use
        way = {"east": 1, "west": -1}.get(legs.get("move"), 0)
        for _ in range(int(round(TICK * PHYS))): self._step(1 / PHYS, way, use and self.item == "sword" and self.t - self.item_at >= .1)
        self.hist = (self.hist + [(round(self.t, 3), self.x())])[-60:]

    def _step(self, dt, way, use):
        t = self.t
        if self.use_left <= 0 and way: self.face = "east" if way > 0 else "west"   # no use running: the key faces me
        if self.use_left <= 0 and use: self.use_left, self.use_n, self.use_face = self.swing, self.use_n + 1, self.face
        if t < self.thrown_till: self.vx = self.thrown_v * (self.thrown_till - t) / THROWN_S
        elif way: self.vx = max(-RUN, min(RUN, self.vx + way * A_RUN * dt)) if self.vx * way >= 0 else self.vx + way * (A_RUN + D_RUN) * dt
        else: self.vx -= math.copysign(min(abs(self.vx), D_RUN * dt), self.vx)
        self.mx += self.vx * dt
        if self.use_left > 0:
            s = 1 if self.use_face == "east" else -1
            for f in self.foes:
                if not f.alive or f.hit_use == self.use_n: continue
                d = (f.x - self.mx) * s
                if -BEHIND <= d <= self.reach and abs(f.y) <= HIGH:
                    f.hit_use = self.use_n; dmg = max(1.0, (self.wdmg - f.defense / 2) * self.rng.uniform(.85, 1.15)); f.life -= dmg
                    kb = self.wkb * (1 - f.resist) * (1 - f.resist) * PXT
                    f.vx = kb * (1 if f.x >= self.mx else -1)
                    if f.fly: f.vy = kb * .5
                    if f.life <= 0: f.alive = False; f.dead_t = self.t; self.kills.append(self.t)
            self.use_left -= dt
        for f in self.foes:
            if not f.alive: continue
            dx = self.mx - f.x; s = 1 if dx > 0 else -1
            if f.fly:
                dy = 0.5 - f.y; n = math.hypot(dx, dy) or 1.0
                f.vx = max(-FLY["top"], min(FLY["top"], f.vx + FLY["acc"] * dx / n * dt)); f.vy = max(-FLY["up"], min(FLY["up"], f.vy + FLY["acc"] * dy / n * dt))
                f.x += f.vx * dt; f.y += f.vy * dt
            else:
                if f.vx * s < f.speed: f.vx = min(f.speed, f.vx * s + FIGHTER_ACC * dt) * s
                f.x += f.vx * dt
            if abs(f.x - self.mx) < CONTACT and abs(f.y) < 1.6 and t >= self.imm_till and self.life > 0:
                self.life -= f.dmg; self.imm_till = t + IMMUNE; self.hits.append(t)
                self.thrown_v = THROWN_V * (1 if self.mx >= f.x else -1); self.thrown_till = t + THROWN_S
                if f.fly: f.vx, f.vy = -f.vx, abs(f.vy)                    # an eye bounces off
        # marks: the nearest live harm inside the weapon's true band
        live = [f for f in self.foes if f.alive and abs(f.x - self.mx) <= 12]
        if live:
            n = min(live, key=lambda f: abs(f.x - self.mx)); self.near_t += dt
            if self.band[0] <= abs(n.x - self.mx) <= self.band[1]: self.band_t += dt
        self.t = round(t + dt, 6)


# ---------------------------------------------------------------- the old guard (holds.py at commit 52c78f3), verbatim, renamed
class OldGuard(Stance):
    name, channels, priority, guards, needs, parts = "guard", ("hand", "pointer", "legs"), 1, True, ("names",), ("select",)
    holds = "the named weapon is in hand with use held, pointed at the side named (or the side of the last hit); nothing reaches me unanswered"
    weak = ("'in hand' is the lit slot against the bar's names, kept from one telling for the run (the player may move things); "
            "sure=True is the caller's word, not checked: wrong, and I swing at a wall while the thing is behind me; "
            "the side of the last hit is read from the land's slide, which my own walking also makes")
    GRACE = 1.0                      # seconds the hand may take to bring the weapon out (the key loop is one step per tick)
    RELEASE = .25                    # seconds use is let go before the swing starts on a new side (3 ticks; not tuned)
    SWING_END = .35                  # seconds of let-go after which a swing has surely ended (one swing .33 s on film, n 4)
    FACE = .12                       # seconds of walk key that way while use is let go: turns the body (about a third of a tile; not tuned)
    TURN_GAP = 3.0                   # seconds after a turn in which further hits do not turn me again (one bout; not tuned)

    def __init__(self): self.off = None; self.said = False

    def want(self, L, now, item="sword", side=None, sure=False):
        if side in (None, "auto"):                                   # auto (the default): the nearest enemy, when the reading is known
            side = enemy_side(L) or scene_side(L)                  # else the nearest thing the last lit look showed within 8 tiles
        # 20 Dec, films claude_18 and claude_23 (deaths 76, 78), the frame before each of 14 hits: 11 times the thing was AHEAD of
        # me, in touch, while I held the move key into it and pointed the sword behind (walkers behind are slower than I am). With no
        # reading, the guard of a body on the move points the way it goes: side="ahead", and the default when a task has a way.
        k = getattr(L, "task", None); way = getattr(getattr(L, "T", {}).get(k["name"]), "way", None) if k else None
        if side in (None, "ahead"): side = way if way in OPP else (None if side == "ahead" else side)
        side = side or last_hit_side(L) or getattr(self, "side", None) or "east"
        # 20 Dec, death 78: told "west", I was hit 5 times in 7 s from the other side and kept pointing west. A hit while I guard one
        # side says the thing is not there: each hit turns the guard round (until the caller names a side again or a reading knows).
        # 21 Dec, film claude_59 1430-1444 s and death 82 (claude_60 305 s), the pointer in the key log: named "east" under a lean-to
        # whose only opening is east, the first hit (0.3 s into the loop) turned the pointer west and it stayed west 13 s; a zombie
        # walked in at the opening and hit me. A hit says "maybe behind me" only where a behind exists. sure=True (the caller KNOWS
        # the other side is closed: a wall at my back, or the thing was seen on that side and nothing else is near): never turned.
        if getattr(self, "turned", False) and enemy_side(L) is None and not sure: side = OPP[side]
        self.side = side
        # 21 Dec, the player, watching two holds fail (film claude_53): "just pointing the mouse east will not help you attack east,
        # if you were auto swinging attach west before that. game mechanics. at least for wooden sword". While use is held the swing
        # keeps the side it started on: my "turn round on a hit" moved the pointer only. A new side = let go, THEN press again
        # (split test live, 21 Dec 12:10: pointer east with use held = damage numbers still west, 2 hits on me from the east; let go
        # and pressed pointing east = the sword drawn east, that zombie dead in about a second, no hit after).
        # 21 Dec 22:00, film strips of 9 hits that came from the side my pointer was on (docs/through_the_swing_2026-12-21.md, and my
        # own eyes on runs/through_swing_back_claude59_1398.jpg): in 6 of them I FACED THE OTHER WAY the whole time. Letting go and
        # pressing with the pointer on the new side did not turn me (pointer west since 1386 s, body and blade east at 1398 s). The
        # pointer does not choose the side of a sword swing; in 3 of the 6 a walk key had been the last thing to face me. So a new
        # side, and the first swing of a hold (I do not know which way I stand), = let go, TAP THE WALK KEY that way for FACE s, then
        # press. Not on the move: a task with a way has the legs and faces me its way. NOT YET SEEN LIVE: the tap's turn is my reading
        # of the films and of how I was left facing after walks; the first safe minute of the next run checks it on film.
        # A swing in progress may hold my facing until it ends (one swing measured .33 s, n 4): after a swing the tap comes AFTER
        # SWING_END s of let-go; before the first swing of a hold nothing is in progress and the tap comes at once.
        if getattr(self, "swing", None) != side and getattr(self, "let_go", None) is None:
            self.wait = self.SWING_END if getattr(self, "swing", None) else 0.0; self.swing, self.let_go = None, now
        if getattr(self, "let_go", None) is not None and now - self.let_go < self.wait + self.RELEASE:
            w = {"hand": {"item": item, "use": False}, "pointer": {"toward": side, "far": False}}
            if way not in OPP and self.wait <= now - self.let_go < self.wait + self.FACE: w["legs"] = {"move": side, "jump": False}
            return w
        self.swing, self.let_go = side, None
        return {"hand": {"item": item, "use": True}, "pointer": {"toward": side, "far": False}}

    def on_hit(self, L, now):
        # standing: the thing may be behind me, so each hit turns me round. On the move it is ahead (film claude_32, 3 hits of 3:
        # the turn pointed the sword BEHIND while I walked into a slime): no turn while a task has a way.
        k = getattr(L, "task", None); way = getattr(getattr(L, "T", {}).get(k["name"]), "way", None) if k else None
        # 21 Dec, film claude_53, the hold with the real turn: ONE zombie stood on me and I turned on each of its 3 hits in 1.5 s.
        # On me, my sword reached it facing either way (6 facing east, then 5 and 7 facing west), and each turn cost about .3 s
        # with no swing. So: one turn for a bout of hits (it got past my swing, it may be behind me), then keep swinging; the
        # next turn only after TURN_GAP without one. No sense tells me its side there: body.knock read nothing at all 10 hits
        # of that film (underground, dark: the land's slide is not seen).
        if way not in OPP and now - getattr(self, "turn_at", -1e9) >= self.TURN_GAP:
            self.turned = not getattr(self, "turned", False); self.turn_at = now

    def broken(self, L, now, item="sword", side=None, sure=False):
        mine = (L.body.last_cmd.get("hand") or {}).get("item") == item          # the hand was mine last tick (not lent to the pulse)
        ok = L.body.lit_is(item)
        if not mine or ok is not False: self.off = None; self.said = False; return None
        self.off = self.off if self.off is not None else now
        if now - self.off >= self.GRACE and not self.said:
            self.said = True
            why = next((r["why"] for r in reversed(L.body.refusals) if r["channel"] == "hand"), "")
            return f"'{item}' not in hand {now - self.off:.1f} s after asking" + (f" ({why})" if why else "")
        return None


class HandTask(loop.Task):
    """A task that needs the hand and the pointer (as tunnel, dig, place do): done after 1 s with its item in hand."""
    name, channels, priority, expect, budget = "hand_task", ("hand", "pointer"), 0, "the pick in hand 1 s", 4.0
    def before(self, L): self.t_in = None; return {}
    def want(self, L, now, before): return {"hand": {"item": "pick", "use": False}, "pointer": {"toward": "east", "far": False}}
    def seen(self, L, before):
        if L.body.item != "pick": self.t_in = None; return False, f"hand: {L.body.item}"
        self.t_in = self.t_in if self.t_in is not None else L.clock()
        return L.clock() - self.t_in >= 1.0, f"pick in hand {L.clock() - self.t_in:.1f} s"


# ---------------------------------------------------------------- the cases
PLAYER_RATE = 7.5                   # hits taken a minute in the player's fights, pooled 5 in 40 s (melee_spec_data summary 8)
UNLISTED = ("Unlisted Blade", dict(band=(2.0, 2.6), reach=2.6, swing_s=.4, damage=8, knockback=4))   # a name no store lists (test data)
CASES = {
    #  name           night, ambient lit, walk tiles, the weapon, what it shows
    "day_ahead":     "one walker ahead by day, standing",
    "day_behind":    "one walker from behind by day, standing (facing away)",
    "three_row":     "three walkers in a row from one side, standing",
    "both_sides":    "one walker from each side, standing",
    "walk_ahead":    "a walker ahead while `go east 60` runs",
    "walk_behind":   "a walker behind a walk (slower than my run)",
    "night_dark":    "one walker at night, no light: hidden until lit or in touch",
    "flyer":         "a flying eye at night by house light (lit)",
    "unknown_weapon": "one walker ahead by day with a weapon no store lists (its true reach shorter)",
    "behind_unread": "one walker from behind by day, the enemy reading unknown (today's reader)",
    "outmatched":    "a walker the sword does not hold off (test data: no knockback, 500 life)",
    "yield_hand":    "rehearse ocean seed 202: the guard raised by a hit, no harm after; 5 s later a task needs the hand",
}
BRUTE = dict(speed=3.0, damage=14, life=500, defense=0, kb_resist=1.0, flying=False)   # test data, no creature of the game


def build(case, seed):
    r = random.Random(1000 * seed + sum(map(ord, case)))
    j = lambda a, b: r.uniform(a, b)
    walk, night, lit, weapon, face = None, False, False, ("Wooden Sword", None), "east"
    if case == "day_ahead": foes = [Foe("Zombie", j(8, 14))]
    elif case == "day_behind": foes = [Foe("Zombie", -j(8, 14))]
    elif case == "three_row": d = j(6, 9); foes = [Foe("Zombie", d), Foe("Zombie", d + j(2, 3)), Foe("Zombie", d + j(4.5, 6.5))]
    elif case == "both_sides": foes = [Foe("Zombie", j(6, 12)), Foe("Zombie", -j(6, 12))]
    elif case == "walk_ahead": foes = [Foe("Zombie", j(15, 25))]; walk = 60
    elif case == "walk_behind": foes = [Foe("Zombie", -j(3, 6))]; walk = 60
    elif case == "night_dark": foes = [Foe("Zombie", r.choice((1, -1)) * j(8, 14))]; night = True
    elif case == "flyer": foes = [Foe("Demon Eye", r.choice((1, -1)) * j(8, 12), j(5, 8))]; night, lit = True, True
    elif case == "unknown_weapon": foes = [Foe("Zombie", j(8, 14))]; weapon = UNLISTED
    elif case == "behind_unread": foes = [Foe("Zombie", -j(8, 14))]; return Lane(seed, foes=foes, face=face, reader=False), None
    elif case == "outmatched": foes = [Foe("Unlisted Brute", j(6, 10), facts=BRUTE)]
    elif case == "yield_hand": foes = []
    else: raise KeyError(case)
    for f in foes: f.speed *= j(.9, 1.1)
    return Lane(seed, night=night, lit_amb=lit, weapon=weapon, foes=foes, face=face), walk


CARRY = {"stances": [["guard", {"item": "sword", "side": "auto"}]]}
ORDERS = {e: CARRY for e in ("hit", "hits", "low", "idle", "stance failed", "slow", "senses lost")}
_TMP = tempfile.mkdtemp(prefix="melee_test_")


def run(case, seed, which="new", seconds=None, say=None):
    lane, walk = build(case, seed)
    seconds = seconds or (20.0 if walk else 30.0)
    G = holds.Guard() if which == "new" else OldGuard()
    L = Loop(lane, [G], [holds.Go(), HandTask()], mode="practice", board=Board(os.path.join(_TMP, "b.json")), clock=lane.clock, orders=dict(ORDERS),
             emit=say)
    L.set_stance("guard", item="sword", side="auto")
    if walk: L.set_task("go", way="east", tiles=walk)
    gone_t = gone_x = None; xs = []; handed = None
    while lane.t < seconds and lane.life > 0 and not L.frozen:
        if case == "yield_hand" and handed is None and lane.t >= 5.0 - 1e-6: handed = L.set_task("hand_task")
        L.tick()
        if not getattr(lane, "_applied", False): pass
        xs.append((lane.t, lane.mx))
        if gone_t is None and not any(f.alive and abs(f.x - lane.mx) <= 12 for f in lane.foes): gone_t, gone_x = lane.t, lane.mx
    end = lane.t
    resumed = None
    if case == "yield_hand": resumed = any(e["event"] == "done" and e.get("unit") == "hand_task" for e in L.events)
    if walk:
        done = any(e["event"] == "done" and e.get("unit") == "go" for e in L.events)
        if gone_t is None: resumed = False
        else:
            later = [x for t, x in xs if t <= gone_t + 4.0]
            resumed = done or (later[-1] - gone_x >= 5.0)
    return dict(hits=len(lane.hits), mins=end / 60, dead=lane.life <= 0, kills=len(lane.kills), ttk=lane.kills[0] if lane.kills else None,
                band=(lane.band_t / lane.near_t) if lane.near_t else None, resumed=resumed, torches=len(lane.torches),
                frozen=L.frozen, events=L.events, outm=any(e["event"] == "outmatched" for e in L.events), said=[e for e in L.events if e["event"] in ("guard", "outmatched", "harm unknown", "no torch")])


def marks(case, seeds, which):
    R = [run(case, s, which) for s in seeds]
    n = len(R); mins = sum(r["mins"] for r in R)
    ttk = [r["ttk"] for r in R if r["ttk"] is not None]; band = [r["band"] for r in R if r["band"] is not None]
    res = [r["resumed"] for r in R if r["resumed"] is not None]
    return dict(rate=sum(r["hits"] for r in R) / mins, dead=sum(r["dead"] for r in R), kills=sum(r["kills"] for r in R) / n,
                ttk=sorted(ttk)[len(ttk) // 2] if ttk else None, killed=len(ttk) / n, band=sum(band) / len(band) if band else None,
                resumed=(sum(res) / len(res)) if res else None, torch=sum(r["torches"] > 0 for r in R) / n,
                frozen=sum(r["frozen"] for r in R), outm=sum(r["outm"] for r in R) / n, said=sum(any(e["event"] == "guard" and e.get("seen") == "weapon" and "default rule" in e.get("why", "") for e in r["said"]) for r in R) / n)


CHECKS = {   # what the behaviour must show on the marks (the player's pooled rate as the bar for hits taken)
    "day_ahead": ("faced, in band; hits/min <= the player's 7.5", lambda m: m["rate"] <= PLAYER_RATE),
    "day_behind": ("turned to it; hits/min <= 7.5", lambda m: m["rate"] <= PLAYER_RATE),
    "three_row": ("held the row off; hits/min <= 7.5", lambda m: m["rate"] <= PLAYER_RATE),
    "both_sides": ("turned between them; hits/min <= 2 x 7.5", lambda m: m["rate"] <= 2 * PLAYER_RATE),
    "walk_ahead": ("walk paused for it, then on: resumed >= 90% and hits/min <= 7.5", lambda m: (m["resumed"] or 0) >= .9 and m["rate"] <= PLAYER_RATE),
    "walk_behind": ("left behind: resumed >= 90%, no stand", lambda m: (m["resumed"] or 0) >= .9 and m["rate"] <= PLAYER_RATE),
    "night_dark": ("light first: a torch in >= 90% and hits/min <= 2 x 7.5", lambda m: m["torch"] >= .9 and m["rate"] <= 2 * PLAYER_RATE),
    "flyer": ("faced; hits/min <= 2 x 7.5 (no band: one fight of data)", lambda m: m["rate"] <= 2 * PLAYER_RATE),
    "unknown_weapon": ("the default rule said aloud in every run; hits/min <= 7.5", lambda m: m["said"] >= .99 and m["rate"] <= PLAYER_RATE),
    "behind_unread": ("turned by the hits alone; hits/min <= 2 x 7.5", lambda m: m["rate"] <= 2 * PLAYER_RATE),
    "outmatched": ("'outmatched' told in >= 90% of runs (the sheet's to choose a retreat)", lambda m: m["outm"] >= .9),
    "yield_hand": ("the task got the hand: done in >= 99%", lambda m: (m["resumed"] or 0) >= .99),
}


def fmt(m):
    f = lambda v, p="{:.2f}": "-" if v is None else p.format(v)
    return (f"hits/min {m['rate']:5.2f}  dead {m['dead']:3d}  kills {m['kills']:.2f}  killed {m['killed']:.0%}  ttk {f(m['ttk'], '{:.1f}')} s  "
            f"band {f(m['band'], '{:.0%}')}  resumed {f(m['resumed'], '{:.0%}')}  torch {m['torch']:.0%}  outmatched {m['outm']:.0%}  frozen {m['frozen']}")


def main(n=200):
    print(f"melee_test: the body fitted to the step table: A {A_RUN:g} t/s^2 held, D {D_RUN:.1f} t/s^2 let go "
          + ", ".join(f"{p:g} s: {w:g} (table) / {g:g} (lane)" for p, w, g in FIT_ROWS))
    seeds = range(n); fails_new = 0; old_failed_first = 0
    for case, what in CASES.items():
        mo, mn = marks(case, seeds, "old"), marks(case, seeds, "new")
        txt, ok = CHECKS[case]; po, pn = ok(mo), ok(mn)
        fails_new += not pn; old_failed_first += not po
        print(f"\n{case}: {what}\n  old  {fmt(mo)}\n  new  {fmt(mn)}\n  {'ok  ' if pn else 'FAIL'} {txt}: old {'passes' if po else 'fails'}, new {'passes' if pn else 'fails'}")
    print(f"\nmelee_test: {len(CASES) - fails_new} of {len(CASES)} behaviours hold on the new guard; the old guard failed {old_failed_first} of them first"
          + (" ALL OK" if not fails_new else ""))
    return not fails_new


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "one":
        case, seed, which = a[1], int(a[2]), (a[3] if len(a) > 3 else "new")
        r = run(case, seed, which, say=lambda e: print(f"  {e['t']:6.2f} {e['event']:12s} {e.get('unit', '')} {e.get('seen', '')} {e.get('why', '')}"[:220]))
        print({k: v for k, v in r.items() if k not in ("events", "said")})
    else:
        sys.exit(0 if main(int(a[0]) if a else 200) else 1)
