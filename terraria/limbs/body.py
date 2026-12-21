"""The spinal cord: the only program that moves me.

A skill is a generator: it is given a State and yields an Intent, 25 times a second, and ends with "done", "blocked: ..." or "danger: ...".
It cannot press a key, so two skills can never fight over one (8 of my 30 deaths). What is urgent is decided here, every time anew:

    fall  >  breath  >  life  >  fight  >  (mind, MIND=1: mind.py)  >  the skill

The eyes and the keys belong to io: limbs/world.py (practice) or limbs/game.py (the real game). Same State, same Intent.
Every try of every skill is written into the book: that is how a limb learns whether it gets better.
"""
import json, math, os, time
from gear import NOW
from world import BOW, DARK, EMPTY, MIRROR, SAFE, SOLID, STRAND, TORCH, WHIP, Intent
from atlas import Atlas, MID
HITS_LEFT, PRIOR_HIT = 3, 20         # I go home when my life holds fewer than 3 of the biggest creature blows of the last minute (the player: "take a hit;
                                     # if it is not so painful, neglect it"); 20 = the blow I expect before I have felt one (practice creatures 13-22)
DEEP_LOOK = 12
CREEP, CREEP_OFF, CREEP_PUSH, CREEP_LOOK = not os.environ.get("NOCREEP"), .25, .08, .17     # see the edge guard                       # a way down this deep (tiles) is looked at first even when the radar is quiet (the player: "very important to get information")
PATCHMAX = 30                        # a patch I never stood on this big counts as a real floor (forward.patch)
# The switches of 18-19 Dec are gone (22 of them): what was kept is the code now (PATCH WALL JUMPS UP FLOW, the evening's dark-fight fixes,
# clear-first, hits-left), what was rejected is deleted (REST FELT MOVE SPARE NEW_REFLEX and the OLD_ ways back). Evidence: docs/experiments.md;
# the old code: git (f4e43ea is the body before the evening of 19 Dec).

MIND = bool(os.environ.get("MIND"))                      # 1: the troubleshooting loop inside the body, asking me when it cannot explain (mind.py, 19 Dec)
TICK, SIGHT = .04, 13                                     # seconds per decision; how near (tiles) something may come before I shoot


class Book:
    """skill, how it ended, seconds, life lost. A skill may be trusted in the live game at 9 of 10."""
    def __init__(self, file=None, where="practice"):
        self.rows = []; self.file = file; self.where = where

    def note(self, skill, end, seconds, lost, **more):
        row = dict(where=self.where, skill=skill, end=end, s=round(seconds, 1), lost=round(lost), **more); self.rows.append(row)
        if self.file:
            with open(self.file, "a", encoding="utf8") as f:
                f.write(json.dumps(dict(when=round(time.time()), **row)) + "\n")

    def table(self):
        out = {}
        for q in self.rows:
            a = out.setdefault(q["skill"], [0, 0, 0.0, 0, {}]); a[0] += 1; a[1] += q["end"] == "done"; a[2] += q["s"]; a[3] += q["lost"]
            if q["end"] != "done":
                a[4][q["end"]] = a[4].get(q["end"], 0) + 1
        return out


def far_aim(io, aim, far=9.0):
    """With smart cursor on (live, set by play.preflight) point far along the way to the tile: the game finds the tile itself.
    Torches: about 9 tiles out (the player, 20 Dec: "you can place further down instead of placing the cursor so close to you and it
    gives you error"). Digging: dig_aim, a quarter screen. Practice has no smart cursor: exact."""
    if not getattr(io, "smart", False): return aim
    n = math.hypot(*aim)
    if n < .1: return aim
    k = far / n
    if aim[1]: k = min(k, 17.0 / abs(aim[1]))                              # inside the screen: 17 tiles up or down is a quarter of it
    return aim[0] * k, aim[1] * k


def dig_aim(io, aim):
    """Digging with smart cursor: point at least a quarter screen away in that direction (the player, 20 Dec: "I typically at least point
    1/4 screen away"): 30 tiles across, 17 up or down."""
    return far_aim(io, aim, 30.0)


class Body:
    def __init__(self, io, book=None, say=None):
        self.io = io; self.book = book or Book(); self.atlas = Atlas(); self.say = say or (lambda *q: None); self.s = io.sense(); self.want = Intent(); self.free = True      # free: the skill can be interrupted now
        self.log = []; self.deep = 0; self.top = self.s.y; self.fought = self.ticks = 0; self.fleeing = None; self.potion = 0; self.lost = self.s.life; self.stuck = 0; self.brakes = 0; self.hush = 0; self.calm = 0; self.hooked = 0; self.rope = False; self.line = None; self.falls = 0; self.clung = False; self.fails = 0; self.hearts = []; self.deepest = None; self.hop = 0; self.lit = None; self.next = 0; self.keep = TORCH; self.sent = []; self.s.px, self.s.pv = self.s.x, 0
        from forward import Forward
        self.fwd = Forward(getattr(io, 'late', (.14, .045))); self.hurt_t = -9
        self.home_x = self.s.x; self.mind = None                         # where this order began: "back over crossed ground" goes there
        if MIND:
            from mind import Mind
            self.mind = Mind(say=self.say, clock=lambda: self.s.t)

    # ---- one decision
    def tick(self, skill):
        """False when the skill has ended; its answer is in self.end"""
        s = self.s = self.io.sense(); self.ticks += 1
        if getattr(self.io, "jumped", False):                                                   # my place was corrected: everything I know lies elsewhere
            self.io.jumped = False; self.fwd.m = None; self.atlas = Atlas(); self.hearts = []; self.rope = False; self.line = None; self.say("I know now where I am: a new map")
        if not hasattr(self.io, "w"):                            # the game does not tell: I count what I used
            s.ropes = self.io.ropes - self.atlas.hung; s.torches = self.io.torches - len(self.atlas.torches)
        self.calm = self.calm + 1 if abs(s.vy) < 2.5 else 0; s.ground = not self.hooked and not self.clung and (self.calm > 2 or self.calm > 1 and self.under(s)); self.atlas.see(s); self.look(s); self.atlas.feel(s, self.line if self.hangs(s) else None)
        if s.life < getattr(self, 'life_was', s.life) - .5:
            self.hurt_t = s.t
            if getattr(self, 'life_was', s.life) - s.life > 3 and s.t - getattr(self, 'foe_mem', (-9,))[0] < 1.5: self.blows = [b for b in getattr(self, 'blows', []) if s.t - b[0] < 60] + [(s.t, getattr(self, 'life_was', s.life) - s.life)]
        self.life_was = s.life; self.fwd.see(s.t, s.x, s.y, self.atlas, free=not (self.rope or self.hooked or self.want.climb or self.want.hook or s.t - self.hurt_t < .8))
        near = [f for f in s.foes if math.hypot(f[0] - s.x, f[1] - s.y) < 7]
        if near: f = min(near, key=lambda f: math.hypot(f[0] - s.x, f[1] - s.y)); self.foe_mem = (s.t, f[0], f[1])
        if s.slot == TORCH: self.peek_at = (s.t, s.x, s.y)
        s.px, s.pv = self.ahead(s)                                                              # (before the reflexes: the fight's torch needs where I will be)
        i = self.reflex(s)
        if i is None and self.mind is not None: i = self.mind.step(s, self)
        if i is None:
            try:
                if self.begun and self.vetoed(s) and getattr(self, 'stepping', False):
                    from skills import Vetoed
                    i = skill.throw(Vetoed())                                     # the guard braked: whatever move runs ends now (19 Dec: carving and bridging pushed on for seconds)
                else:
                    i = skill.send(s) if self.begun else next(skill)
                self.begun = True
            except StopIteration as e:
                self.end = e.value or "done"; self.io.act(Intent()); return False
            i = i or Intent(); self.want = i; hands = i.use or i.hook or i.slot
            if not hands:
                self.shoot(s, i); i.slot = i.slot or self.keep            # idle hands hold the light, or already the tool for the next obstacle
                if not self.has(BOW) and any(math.hypot(f[0] - s.x, f[1] - s.y) < 10 for f in s.foes):
                    i.slot = WHIP                                        # something comes: the sword in hand before it arrives (19 Dec: hit 11 times holding the bow slot or the torch)
                else: self.lamp(s, i)
        i = self.edge(s, i)
        i = self.rope_down(s, i)
        if s.t < getattr(self, "peek_want", -9) and not i.use and not i.hook and not i.up and not i.climb and i.slot != STRAND: i.slot = TORCH      # the look the edge asked for: the hands only (the edge brakes the legs: zeroing them let me slide off, 55 tiles), and never the rope a climb needs (caves 104, 112: a rise without its rope, two deadly falls)
        self.sent = [q for q in self.sent if s.t - q[0] < .5] + [(s.t, i.side)]; self.fwd.send(s.t, i.side, bool(i.up), i.climb > 0); self.io.act(i); return True

    def edge(self, s, i):
        """Look before I fall (the player, 18 Dec: "your jump without knowing what is below is too bold, as you never know it will cost your life";
        "if you are at a good place, try not to die"). My model of my legs runs these keys ahead. If I am about to leave the ground (within .45 s)
        and the fall ends nowhere I know, or costs more life than I can spare, I brake now: the last moment braking still keeps me on the ground.
        The skill sees self.veto and gives up the step; the planner then chooses another way."""
        if self.hooked or i.hook:
            return i
        if s.t - self.hurt_t < .7 and not s.ground and not self.rope:                    # thrown by a blow: steer back if that lands me better (the player does it without thinking)
            if not hasattr(self, "thrown") or self.thrown[0] != self.hurt_t:
                m = self.fwd.now(s.t, self.atlas); away = (1 if m[1] > 0 else -1) if m else 0
                if away:
                    let, back = self.fwd.look(s.t, self.atlas, 0, False, False), self.fwd.look(s.t, self.atlas, -away, False, False)
                    self.thrown = (self.hurt_t, -away if self.cost(back, s) < self.cost(let, s) else 0)
                else: self.thrown = (self.hurt_t, 0)
            if self.thrown[1]:
                self.recovers = getattr(self, "recovers", 0) + 1; i.side = self.thrown[1]; i.up = False; return i
        near = [f for f in s.foes if math.hypot(f[0] - s.x, f[1] - s.y) < 5] if s.ground and not self.rope else []
        if near:                                                                        # a foe near: would its blow throw me over an edge?
            f = min(near, key=lambda f: abs(f[0] - s.x)); fs = 1 if f[0] > s.x else -1
            if self.cost(self.fwd.look(s.t, self.atlas, fs, False, False, knock=-fs), s) > 0 and abs(f[0] - s.x) > 1.0:
                self.braced = getattr(self, "braced", 0) + 1; i.side = fs; i.climb = 0; i.deep = False; return i      # the edge must not be at my back: step toward it
        now = self.fwd.now(s.t, self.atlas); on = s.ground or bool(now and now[4].feet)        # my model knows I stand before my eyes do (19 Dec: 7258, 7279 walked off unchecked)
        if on and i.up and not self.rope and s.t - getattr(self, "jump_ok", -9) > .5:
            out = self.fwd.look(s.t, self.atlas, i.side, True, False, backup=True); self.jump_ok = s.t      # once at the take-off: the arc itself is the jump skill's
            blind = out is not None and self.cost(out, s) >= 1 and not NOW.soft                      # a jump toward nothing I know below, or a deadly fall: walking there is stopped, so is jumping (cave 114: 297 life)
            if out and (blind or out["land"] is not None and not out["sure"] and self.cost(out.get("backup"), s) >= 1 and self.cost(out, s) < 1):
                self.veto = s.t; self.vetoes = getattr(self, "vetoes", 0) + 1; self.vetolog = getattr(self, "vetolog", []) + [(round(s.t, 2), round(s.x, 1), round(s.y, 1), i.side, "jump", "a ledge I never stood on, over a deep fall")]
                self.next = min(self.next, s.t); self.close_torch = s.t + 3; self.keep = TORCH         # 19 Dec: 7 of 25 fall deaths began with a jump to a misread ledge
                i.up = False; i.side = 0; return i
        if not on and not self.rope and i.side and s.t - self.hurt_t > .7:           # in the air, steering: not onto a misread ledge over a shaft (7264: a vertical jump, then a step onto one tile)
            out = self.fwd.look(s.t, self.atlas, i.side, bool(i.up), False, backup=True)
            if out and out["land"] is not None and not out["sure"] and self.cost(out.get("backup"), s) >= 1:
                for alt in (0, -i.side):
                    o2 = self.fwd.look(s.t, self.atlas, alt, bool(i.up), False, backup=True)
                    if o2 and o2["land"] is not None and self.cost(o2, s) < 1 and (o2["sure"] or self.cost(o2.get("backup"), s) < 1):
                        self.airsteer = getattr(self, "airsteer", 0) + 1; i.side = alt; self.veto = s.t; break
        if not on or self.rope or i.up or i.climb < 0 or not (i.side or i.climb > 0):
            return i
        out = self.fwd.look(s.t, self.atlas, i.side, False, i.climb > 0, backup=True)
        if out is not None and out["off"] is None and i.side and not i.climb:
            alt = self.fwd.wall_backup(s.t, self.atlas, i.side, s.x, s.y)            # 19 Dec, 7264: a misread wall at the edge "held" me in my model; the real one let me walk off, 40 tiles
            if alt is not None and alt["off"] is not None and alt["off"] <= .45 and self.cost(alt, s) >= 1:
                out = alt
        if out is None or out["off"] is None or out["off"] > .45:
            return i
        why = None
        if self.cost(out, s) >= 1:
            why = "nothing I know below" if out["land"] is None else "a fall of %d tiles" % out["fall"]
        elif out["land"] is not None and not out["sure"] and (out["fall"] > 2 or out.get("patch", 999) < PATCHMAX) and self.cost(out.get("backup"), s) >= 1:
            why = "a floor I never stood on, over a deep fall"                              # if my eyes misread it, the fall behind it kills (7254)
        elif out["land"] is not None and out["fall"] > 2:
            why = self.below(s, out)
        if why is None:
            return i
        if CREEP and why == "nothing I know below" and out["off"] > CREEP_OFF and not i.climb:      # only unknown ahead, and the floor holds me
            if s.t < getattr(self, "creep_go", -9): return i                                    # a while yet: creep. Push, stop and let my light
            if s.t >= getattr(self, "creep_stop", -9):                                          # show the floor, push again. Live 20 Dec: the torch in
                self.creep_go, self.creep_stop = s.t + CREEP_PUSH, s.t + CREEP_PUSH + CREEP_LOOK   # hand lights 2 tiles, the model looks 3-4 ahead, so
                self.creeps = getattr(self, "creeps", 0) + 1; return i                        # underground every step was refused, 5 times, then banned
            i.side = 0; i.climb = 0; i.deep = False; return i
        for side in (0, -i.side):                                                       # let go, or push back: whichever keeps me up there
            if side and not i.side: continue
            if self.fwd.look(s.t, self.atlas, side, False, False, .6)["off"] is None:
                self.veto = s.t; self.vetoes = getattr(self, "vetoes", 0) + 1; self.vetolog = getattr(self, "vetolog", []) + [(round(s.t, 2), round(s.x, 1), round(s.y, 1), i.side, i.climb > 0, why)]
                if s.t - getattr(self, "said_edge", -9) > 3: self.said_edge = s.t; self.say(f"I stop at the edge: {why}")
                if why[0] != "a" or "floor" in why: self.next = min(self.next, s.t); self.close_torch = s.t + 3       # unknown or unsure below: light it (the player: clear the uncertainty)
                self.keep = TORCH; ox = (out["off_at"][0] if out.get("off_at") else s.x) + i.side * .95
                self.edge_at = (int(math.floor(ox)), int(round(s.y)), why)                        # where the floor ends: follow() puts a soft wall there
                i.side = side; i.climb = 0; i.deep = False; return i
        return i                                                                        # too late to stop: the fall reflexes take over

    def rope_down(self, s, i):
        """Down a rope with the torch in hand, and back up from a creature below (practice cave 4: I saw a zombie 7.7 tiles under me and climbed down onto it)."""
        if not self.rope or i.climb <= 0 and s.t > getattr(self, "rope_back", -9):
            return i
        below = [f for f in s.foes if abs(f[0] - s.x) < 3 and 0 < f[1] - s.y < 15] or (self.danger(s, (s.x, s.y), 2) if i.climb > 0 else [])   # in my way down, or coming at me on the rope (a bat knocks me off)
        if below:
            if s.t > getattr(self, "rope_back", -9): self.say(f"something {below[0][1] - s.y:.0f} tiles under my rope: back up")
            self.rope_back = s.t + 1.5; self.veto = s.t
        if s.t < getattr(self, "rope_back", -9):
            i.climb = -1; i.side = 0
        if not i.use and i.slot in (0, TORCH) and s.torches > 0: i.slot = TORCH          # what waits below shows only in a light (never instead of the skill's tool: a rope half laid is a fall, 41 tiles in practice)
        return i

    def below(self, s, out):
        """Before a way down (fall > 2 tiles): one question about creatures, one about information. None = go."""
        lx, ly = out["land"][:2]; T = 1 + out["fall"] / 13                                     # seconds until I am down
        if self.danger(s, (lx, ly), T + 1.5, near=4):
            return "enemies where I would land"                                                # one is enough: practice cave 1, a zombie in the dark under my drop
        if out["fall"] > 6 and self.danger(s, (s.x, s.y), T):
            return "creatures that would reach me on the way down: clear them first"           # the player: "clear all the monsters before I go down ... the bats could have knocked me off"
        if s.torches > 0 and not self.peeked(s) and (s.radar < 0 or s.radar > len(s.foes) or out["fall"] >= DEEP_LOOK):
            self.peek_want = s.t + .4                                                           # a look must be able to tell me something: creatures the radar counts and I have not
            return "a look first"                                                               # located, or a deep way down ("very important to get information"). In calm caves a look
        return None                                                                             # at every edge was a stop, and the stops pushed the skills into riskier ways down

    def danger(self, s, at, T, near=2.5):
        """The creatures that would get to the place `at` within T seconds, judged from how each moves (the player: ignore what can't
        hurt you or would take long to come). Within `near` tiles counts whatever it does."""
        out = []
        for f in s.foes:
            dx, dy = at[0] - f[0], at[1] - f[1]; d = math.hypot(dx, dy) or .1
            if d < near: out.append(f); continue
            if dy < -3 and f[3] > -1: continue                                                  # well below that place and not rising: a walker or hopper can't come up
            closing = (f[2] * dx + f[3] * dy) / d                                               # tiles a second toward it
            if closing > .5 and d / closing < T: out.append(f)
        return out

    def big_hit(self, s):
        """The biggest blow of the last minute, or what I expect before any (a blow felt twice in one tick counts once: the regen is slow)."""
        b = [x[1] for x in getattr(self, "blows", []) if s.t - x[0] < 60]
        return max(b) if b else PRIOR_HIT

    def peeked(self, s):
        """Did I hold the light here just now? Then what waits below would be in my foe list."""
        p = getattr(self, "peek_at", None)
        return p is not None and s.t - p[0] < 2 and abs(p[1] - s.x) < 2 and abs(p[2] - s.y) < 1.5

    def cost(self, out, s):
        """What a fall the model foresees costs: 0 is harmless; a landing on no floor I know counts as deadly."""
        if out is None or out["off"] is None: return 0
        harm = 0 if NOW.soft else 1e9 if out["land"] is None else max(0, out["fall"] - SAFE) * 10
        return harm if harm >= s.life - 15 or harm > 0 and s.life < .5 * s.full else harm * .01

    def vetoed(self, s):
        return s.t - getattr(self, "veto", -9) < .3

    def look(self, s):
        """Remembers every heart my eyes found: [x, y, how often]. Once is a guess, three times is a heart."""
        for h in s.hearts:
            old = next((q for q in self.hearts if abs(q[0] - h[0]) + abs(q[1] - h[1]) < 4), None)
            if old:
                old[2] += 1; old[0] += .3 * (h[0] - old[0]); old[1] += .3 * (h[1] - old[1])
            else:
                self.hearts.append([h[0], h[1], 1])

    def ahead(self, s):
        """My eyes are late, and so are my keys. But I know what I pressed since: so I can tell where I shall be when the next key arrives. (game's own numbers)"""
        if self.rope:
            return s.x, 0.0
        view, keys = self.io.late; x, v, t = s.x, s.vx, s.t - view; brake = 45 if s.ground else 22
        while t < s.t + keys:
            side = next((q[1] for q in reversed(self.sent) if q[0] + keys <= t), 0)
            if side:
                v += (18 if v * side >= 0 else 63) * side / 60; v = max(-NOW.fast, min(NOW.fast, v))
            else:
                v = max(0, abs(v) - brake / 60) * (1 if v > 0 else -1)
            x += v / 60; t += 1 / 60
        return x, v

    def run(self, skill, seconds=1e9):
        """Runs until the skill ends, I am dead or at home, or the time is over."""
        self.begun = False; self.end = None; end = self.s.t + seconds
        while self.tick(skill):
            if self.s.t > end:
                self.end = "blocked: time"; break
            if self.s.moved or self.s.life <= 0:
                self.end = "danger: home" if self.s.life > 0 else "danger: dead"; break
            self.io.wait(TICK)
        skill.close(); self.io.act(Intent()); return self.end

    def under(self, s):
        """Do I know a floor right at my feet?"""
        return abs(s.y - round(s.y)) < .25 and any(self.atlas.at(s.x + d, round(s.y)) in (SOLID, 2) for d in (-.5, .5))

    def hangs(self, s):
        """Do I hang on a rope? I know which rope I reached for (line). I held W or S there, I do not fall, and no floor is under me."""
        near = self.line is not None and abs(s.x - self.line - .5) < .8; floor = self.under(s); climbing = self.want.climb != 0
        self.falls = self.falls + 1 if s.vy > 8 and not climbing else 0                                # my eyes are late: after letting S go I still seem to sink for a moment
        if near and not self.hooked and not floor and (climbing and self.calm > 4 or self.calm > 12):
            self.rope = True
        elif not near or self.falls > 9 or floor and not climbing:
            self.rope = False
        return self.rope

    # ---- what does not ask
    def reflex(self, s):
        self.top = min(self.top, s.y) if s.vy > 2 else s.y; fall = s.y - self.top
        if NOW.soft:
            fall = 0
        if NOW.again and not self.hooked and (fall > (18 if self.want.deep else 12) and s.vy > 15 or s.t < self.hop):      # the second jump ends the fall; the hook stays for the next one
            if s.t >= self.hop:
                self.hop = s.t + .2; self.top = s.y
            return Intent(up=self.hop - s.t < .16, side=self.want.side, deep=self.want.deep)                              # (first let go: the key may still be down)
        if NOW.hook and fall > (21 if self.want.deep else 12) and s.vy > 15:                     # the hook, beside me and a little down; it needs a wall
            if not self.hooked:
                self.brakes += 1; self.hooked = s.t; self.hold = self.wall(s)
            if s.t - self.hooked > .8:
                self.hooked = s.t; self.hold = self.wall(s)                                      # it did not hold: another wall
            return Intent(aim=self.hold, hook=s.t - self.hooked < .2)
        if self.hooked and s.t - self.hooked > .25:                                              # caught. Let go: the fall counts from zero now, and nobody else would do it
            if self.calm < 8 and s.t - self.hooked < 2:
                return Intent()
            self.letgo = getattr(self, "letgo", 0) + 1
            if self.letgo > 5:
                free = self.calm < 5 or self.under(s) and self.letgo > 14
                if free or self.letgo > 60:
                    self.hooked = self.letgo = 0; self.top = s.y
            return Intent(up=self.letgo % 16 < 4)
        if self.fleeing is not None:
            return self.flee(s)
        if s.life < s.full * .6 and s.t > self.potion:
            self.potion = s.t + 61 if self.io.potion() else s.t + 5
        if s.life < HITS_LEFT * self.big_hit(s) and s.t < self.potion - 1 or s.air < 2.5:
            self.say(f"home: life {s.life:.0f}, air {s.air:.0f}"); self.fleeing = s.t; return self.flee(s)
        if s.air < 8 and self.hush < s.t:                                                        # up for air; the skill plans anew afterwards
            return Intent(up=self.ticks % 12 < 9, side=self.want.side)
        near = [f for f in s.foes if math.hypot(f[0] - s.x, f[1] - s.y) < 7 and self.atlas.clear(s.x, s.y - 1.5, f[0], f[1] - .6)] or self.remembered(s) or []
        close = not self.has(BOW) and any(math.hypot(f[0] - s.x, f[1] - s.y) < 3 for f in near)
        if near and (self.free or close) and s.ground and (self.fought < 200 or close):             # close: no time limit (19 Dec: after 8 s of a shortsword fight I stopped swinging and was eaten)                   # close: a move I am in the middle of waits (19 Dec: zombies ate me while I carved and built, 7261, 7297)                                # something bites: the skill waits, at most 8 s
            self.fought += 1; f = min(near, key=lambda f: math.hypot(f[0] - s.x, f[1] - s.y))
            if not self.has(BOW):
                return self.hold(s, near)
            i = Intent(); self.shoot(s, i); dx = f[0] - s.x; away = -1 if dx > 0 else 1
            if abs(dx) < 4 and self.floor(s, away):
                i.side = away
            elif abs(dx) < 3 and s.ground and self.ticks % 8 < 5:
                i.up = True
            return i
        self.fought = max(0, self.fought - 1) if not near else self.fought

    def hold(self, s, near):
        """The player's sword (19 Dec, film player_06/07): "I'm just auto swinging and waiting for them to bump into my attack".
        Stand, face the nearest, keep the blade going (auto swing) from before it arrives, let the knockback hold it off. No hops (a hop is
        a hit: it lifts me into what I fight). Small steps only to bring something above or below into the arc ("a very small difference
        in position can make a big difference"), and only where I know the floor."""
        f = min(near, key=lambda f: math.hypot(f[0] - s.x, f[1] - s.y)); dx, dy = f[0] - s.x, f[1] - .7 - s.y; face = 1 if dx >= 0 else -1
        if s.torches > 0 and math.hypot(dx, dy) > 2.5 and not any(abs(q[0] - s.x) + abs(q[1] - s.y) < 5 for q in self.atlas.torches) \
                and (s.t - getattr(self, "fight_lamp", -9) < .8 or s.t - getattr(self, "fight_lamp", -9) > 6):
            if s.t - getattr(self, "fight_lamp", -9) > 6: self.fight_lamp = s.t; self.next = min(self.next, s.t); self.close_torch = s.t + 3
            i = Intent(slot=TORCH); self.lamp(s, i)                                                # it is still coming: a torch at my feet first (sword or sight, not both, in the dark)
            if i.use or s.slot != TORCH: return i
        i = Intent(slot=WHIP, use=s.slot == WHIP and abs(dx) < 4.5, aim=(face * max(abs(dx), 1.0), max(-2.0, min(2.0, dy))))
        if abs(dy) > 2.2 and abs(dx) < 1.6 and self.floor(s, -face):
            i.side = -face                                                                        # it is over or under me: one step back puts it in front
        return i

    def remembered(self, s):
        """A foe seen near me less than a second ago and not now: it left my light (I took the sword), it did not leave."""
        m = getattr(self, "foe_mem", None)
        if m is None or s.t - m[0] > 1.0 or s.t - m[0] < .05 or math.hypot(m[1] - s.x, m[2] - s.y) > 4:
            return None
        return [(m[1], m[2], 0, 0)]

    def has(self, role):
        """Is this role on the bar? In practice (no bar reader) everything is."""
        roles = getattr(self.io, "roles", None)
        return roles is None or getattr(self.io, "film", False) or role in roles

    def floor(self, s, side):
        """May I step back blindly? Only where I know the floor."""
        return all(any(self.atlas.at(s.x + side * d, round(s.y) + j) in (SOLID, 2) for j in (-1, 0, 1)) for d in (1, 2, 3))

    def wall(self, s):
        for d in range(1, 20):
            for side in (1, -1):
                for j in (0, 2, 4):
                    if self.atlas.at(s.x + side * d, s.y - 1 + j) == SOLID:
                        return side * (d + .5), -.5 + j
        return (6 if self.ticks % 16 < 8 else -6), 2.0

    def shoot(self, s, i):
        if not self.has(BOW): return                                                             # no bow on the bar, no arrow (19 Dec: the practice world let me shoot one I do not have)
        best = min((f for f in s.foes if math.hypot(f[0] - s.x, f[1] - s.y) < SIGHT and self.atlas.clear(s.x, s.y - 1.5, f[0], f[1] - .6)), key=lambda f: math.hypot(f[0] - s.x, f[1] - s.y), default=None)
        if best is not None:
            x, y, vx, vy = best; d = math.hypot(x - s.x, y - s.y); lead = .12 + d / 36; i.slot = BOW; i.use = s.slot == BOW; i.aim = x + vx * lead - s.x, y - .7 + vy * lead - s.y - .18 * max(0, d / 36 - .25) ** 2 * 100

    def surface(self, s):
        """On the surface (the minimap shows sky above me), read once a second; False where I cannot tell (practice)."""
        if s.t - getattr(self, "sky_t", -9) > 1:
            sky = getattr(self.io, "sky", None); self.sky_t = s.t
            try: self.on_sky = bool(sky and sky())
            except Exception: self.on_sky = False
        return getattr(self, "on_sky", False)

    def lamp(self, s, i):
        """A torch on the floor I walk over, without stopping (the player: one every 5 to 7 tiles, feet never still). Earth below always holds it.
        Never on the surface: the dark earth under the grass is no darkness to clear (the player, 20 Dec: "it's daytime, why torches all over")."""
        if self.lit is None and self.surface(s):
            return
        if self.lit is None:
            if i.use or i.slot != TORCH or s.slot != TORCH or i.climb or self.rope or s.torches < 1 or s.t < self.next:
                return
            got = self.spot(s)
            if got is None: return
            self.lit = got[0], got[1] + 1, s.t + .2; self.torches_was = s.torches
        c, y, end = self.lit
        if s.t > end or i.slot != TORCH:
            self.lit = None; self.next = s.t + 1.2
            if s.t > end: self.atlas.torches.append((c + .5, y))                         # (a torch that did not stick still blocks the spot: no second try there)
            return
        i.use = True; i.aim = far_aim(self.io, (c + .5 - s.px, y - .5 - s.y))

    def spot(self, s):
        """Where a torch tells me most (the player: torches in bursts while moving; "you take out torches but fail to place them").
        Any empty tile in reach the game accepts (earth left, right or below), far enough from my other torches, scored by how many unknown
        tiles lie within 8 of it: light is for clearing what I do not know, not for where I already see."""
        a = self.atlas; k = a.kind; X, Y = int(math.floor(s.px)), int(round(s.y)); close = s.t < getattr(self, "close_torch", 0)
        best, score = None, 24
        for dc in range(-4, 5):
            for dr in range(-4, 2):
                c, r = X + dc, Y - 1 + dr
                if a.at(c, r) != EMPTY or not (a.at(c - 1, r) == SOLID or a.at(c + 1, r) == SOLID or a.at(c, r + 1) == SOLID):
                    continue
                if any(abs(q[0] - c - .5) + abs(q[1] - r - 1) < (3 if close else 7) for q in a.torches):
                    continue
                C, R = c + MID[0], r + MID[1]; dark = int((k[C - 8:C + 9, R - 8:R + 9] == DARK).sum()); v = dark - 3 * (abs(dc) + abs(dr))
                if v > score: best, score = (c, r), v
        return best

    def flee(self, s):
        """The mirror needs 1.5 s of standing still: first out of reach."""
        near = [f[0] - s.x for f in s.foes if math.hypot(f[0] - s.x, f[1] - s.y) < 6]
        if near and s.t - self.fleeing < 1.2:
            away = -1 if sum(near) > 0 else 1
            if self.floor(s, away):
                return Intent(side=away, up=self.ticks % 14 < 6)
        if not self.has(MIRROR):                                                                  # no mirror (Claude Two): fight what is near, else stand and heal
            near = [f for f in s.foes if math.hypot(f[0] - s.x, f[1] - s.y) < 4]
            if near:
                f = min(near, key=lambda f: abs(f[0] - s.x)); dx, dy = f[0] - s.x, f[1] - .7 - s.y
                return Intent(slot=WHIP, use=s.slot == WHIP, aim=(dx, dy), up=self.ticks % 14 < 5)
            m = self.remembered(s)                                                                # nowhere to go (practice caves 1 and 4: I stood still holding the sword in the dark, 68 life eaten)
            if m: return self.hold(s, m)
            if s.t - self.hurt_t < 1.2:                                                           # a blow from the dark: it came from the side it pushed me away from
                return Intent(slot=WHIP, use=s.slot == WHIP, aim=((-1 if s.vx > 0 else 1) * 1.5, -.4))
            return Intent(slot=TORCH if s.torches > 0 else WHIP)                                  # else the light in hand: what comes is seen before it bites
        return Intent(slot=MIRROR, use=s.slot == MIRROR, aim=(0, -6))
