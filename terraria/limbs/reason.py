"""reason.py   how I decide what is going on and what to do, from what my senses report. Used by scenarios.py; meant to run live.

Old: how I reasoned on 19 Dec (quiz 3), written down honestly so the simulator can show where it fails.
New: the design of docs/control_reflection_2026-12-19.md:
  - keep the doubt: a life drop alone is a CLAIM; a red number or a push is the second sense that makes it a hit;
  - senses disagree (hit, but no foe seen) = I am in the dark: gather information first, by the cheapest move that also lowers
    the danger: pull out (distance shows a foe hidden on me), light (shows what is in the dark), look at the stalled tool;
  - act on what is then seen, aiming past its newest place; never count a kill while still being hit;
  - planner rules before the task: a tunnel joined to the surface at night is a road (sealed, also when I do not KNOW it is
    closed); too many at once = shelter first.
Every step sets self.belief (a diagnosis from a fixed list) and self.why (in words), so a trace can be checked by a person.

Observation keys (scenarios.World.obs): t, life, number, knock (+1 pushed east, -1 west, 0 no push, None not sensed), seen
[(id, dx, dy, kind|"unknown")], light_near 0..1, place, night, linked (True/False/None), entrance (-1/+1), torch_n, walls
{-1: tiles to the west wall, +1: east}, task, progress, fault_seen, busy.
Actions: ("task",) ("wait",) ("move", dir) ("swing", dx, dy, past) ("torch",) ("seal", side) ("dig_in",) ("inspect",) ("fix",) ("tweak",)
"""
import math

HARMLESS = {"bunny"}
HOSTILE = {"slime", "zombie", "eye", "bat", "archer"}          # named kinds known to attack; anything else must SHOW it (comes at me, hurts me)
TASK_DIR = 1                         # the task goes east in every scenario; I came from the west


def sgn(x): return 1 if x > 0 else -1


class Old:
    """19 Dec, as I actually reasoned: the life reader is believed, the eyes are believed, a target that vanishes is dead."""
    def __init__(self):
        self.belief, self.why = "none", ""; self.base = None; self.mode = "task"; self.quiet = None; self.bar_t = None
        self.side = -1; self.manual_t = None; self.last_prog = 0.0; self.stall_t = None; self.fight_t = None

    def step(self, o):
        t, L = o["t"], o["life"]
        if o["busy"]: return ("wait",)
        self.base = L if self.base is None else max(self.base, L)
        hit = L < self.base * .92
        cand = [f for f in o["seen"] if math.hypot(f[1], f[2]) * 12.14 > 8 and abs(f[1]) < 10]      # duel.py: 8 points < d < FAR
        if self.mode == "task":
            if hit or cand:
                self.mode = "duel"; self.quiet = t; self.fight_t = t
                self.belief = "seen foe" if cand else "hit, nothing seen"; self.why = "life reader fell" if hit else "something moves"
            else:
                return self.do_task(o, t)
        if self.mode == "duel":
            if L < self.base * .75:
                self.mode = "manual"; self.manual_t = t; self.why = "losing: stop, swing by hand at a fixed spot"
            elif cand:
                f = min(cand, key=lambda f: abs(f[1])); self.side = sgn(f[1]); self.quiet = t
                if t - self.fight_t > 1: self.bar_t = t                                  # its bar shows after the first hits
                self.belief = "seen foe"; self.why = f"{f[3]} at {f[1]:+.1f}"
                if abs(f[1]) > 2: return ("move", sgn(f[1]))
                return ("swing", f[1], f[2], False)                                       # aims AT it: the pointer hides it
            else:
                if self.bar_t is not None and t - self.bar_t < 2:
                    self.mode = "task"; self.bar_t = None; self.belief = "killed"; self.why = "target gone after its bar showed"
                    return self.do_task(o, t)
                if t - self.quiet > 2.5:
                    self.mode = "task"; self.belief = "none"; self.why = "nothing near now"
                    return self.do_task(o, t)
                return ("wait",)
        if self.mode == "manual":                                                          # tool calls a few seconds apart
            if L < 30 and o["place"] != "surface":
                self.mode = "sealing"; self.why = "life low: wall now"; return ("seal", self.side)
            dx = 4 * self.side if t - self.manual_t < 3 else 2 * self.side
            return ("swing", dx, 0, False)
        return ("wait",)

    def do_task(self, o, t):
        if o["task"] in (None, "none"): return ("wait",)
        if o["progress"] > self.last_prog: self.last_prog = o["progress"]; self.stall_t = None
        else:
            self.stall_t = self.stall_t or t
            if t - self.stall_t > 3:
                self.stall_t = None; self.belief = "guess: retry"; self.why = "no outcome: change the timing and try again"
                return ("tweak",)
        return ("task",)


class New:
    def __init__(self):
        self.belief, self.why = "none", ""; self.prev = None; self.hurt = -9.0; self.push = 0; self.suspect = None
        self.pull_dir = 0; self.pulled = 0.0; self.unseen_hits = 0; self.sealed = set(); self.seen_t = -9.0; self.lit_t = -9.0
        self.last_side = 0; self.last_prog = 0.0; self.stall_t = None; self.avoid = False; self.done_pull = False

    def say(self, belief, why, action):
        self.belief, self.why = belief, why; return action

    def step(self, o):
        t, L = o["t"], o["life"]
        if o["busy"]: return ("wait",)
        real = o["number"]                                      # the red number is the second sense: a hit, not a reading
        drop = self.prev is not None and L < self.prev - 3
        self.prev = L
        if real:
            self.hurt = t
            if o["knock"]: self.push = o["knock"]
        if drop and not real: self.suspect = t
        foes = [f for f in o["seen"] if f[3] not in HARMLESS]
        if foes: self.seen_t = t; self.unseen_hits = 0; self.done_pull = False; self.pull_dir = 0
        elif real: self.unseen_hits += 1

        # 1. planner rules, before anything else
        side = o["entrance"]
        if o["night"] and o["place"] != "surface" and o["linked"] is not False and side and side not in self.sealed:
            if not any(f[1] * side > 0 and abs(f[1]) < 1.6 for f in foes):
                self.sealed.add(side)
                return self.say("road from surface", "night, and this tunnel joins the surface" + (" (never checked: treat as open)" if o["linked"] is None else ""), ("seal", side))

        # 2. something hostile in sight
        near = [f for f in foes if abs(f[1]) < 12]
        if near:
            f = min(near, key=lambda f: math.hypot(f[1], f[2])); dx, dy = f[1], f[2]; self.last_side = sgn(dx)
            many = len(near) >= 2 or L < 55
            if many and o["place"] == "surface" and min(abs(g[1]) for g in near) > 5:
                return self.say("too many: shelter", f"{len(near)} coming, nearest {min(abs(g[1]) for g in near):.0f} tiles: dig in before they arrive", ("dig_in",))
            if (many or f[3] == "archer") and o["place"] != "surface":
                for g in sorted(near, key=lambda g: abs(g[1])):
                    s = sgn(g[1])
                    if s not in self.sealed and abs(g[1]) > 1.6:
                        self.sealed.add(s); return self.say("too many: shelter", f"{len(near)} in sight: wall the {'east' if s > 0 else 'west'} side first", ("seal", s))
            if abs(dx) > 2.0: return self.say("seen foe", f"{f[3]} at {dx:+.1f}: close in on its newest place", ("move", sgn(dx)))
            return self.say("seen foe", f"{f[3]} at {dx:+.1f}, {dy:+.1f}: swing past it", ("swing", dx, dy, True))

        # 3. hurt and nothing seen: my picture of the world is wrong
        if t - self.hurt < 2.0 or self.pull_dir:
            if real and o["knock"] == 0:                         # a hit with no push: no creature did it
                self.avoid = True; self.pull_dir = -TASK_DIR; self.pulled = 0.0
                return self.say("environment", "hit, no push, nothing seen: the ground or air hurts; back the way I came", ("move", -TASK_DIR))
            if o["light_near"] < .5 and o["torch_n"] > 0 and t - self.lit_t > 3:
                self.lit_t = t
                return self.say("unseen in the dark", "hit in the dark: light first, to see what it is", ("torch",))
            if self.done_pull and real and o["light_near"] >= .5:
                s = -self.push if self.push else (self.last_side or -TASK_DIR)
                if o["place"] != "surface" and s not in self.sealed:
                    self.sealed.add(s)
                    return self.say("remote shooter", "still hit after pulling out, lit and nothing near: it is far; wall that side", ("seal", s))
                return self.say("remote shooter", "still hit from afar: leave its line", ("move", -s))
            if not self.pull_dir and not self.done_pull:
                d = self.push or (-self.last_side if self.last_side else -TASK_DIR)
                if o["light_near"] < .5: d = -TASK_DIR                 # in the dark, pull back toward where I came from (lit, known)
                if o["walls"][d] < 1.4: d = -d
                if o["walls"][d] < 1.4:                                # boxed in: hit back at the side it came from
                    s = -self.push if self.push else (self.last_side or -TASK_DIR)
                    return self.say("on me / hidden near", "hit, nothing seen, no room to pull out: swing at its side", ("swing", 1.5 * s, 0, True))
                self.pull_dir, self.pulled = d, 0.0
                why = "hit in the dark, no torch: back toward the light I came from" if o["light_near"] < .5 else "hit, lit, nothing seen: it is on me or hidden; pull out and look"
                return self.say("unseen in the dark" if o["light_near"] < .5 else "on me / hidden near", why, ("move", d))
            if self.pull_dir:
                if self.pulled < 2.5 and o["walls"][self.pull_dir] > .8:
                    self.pulled += .3; return self.say(self.belief, self.why, ("move", self.pull_dir))
                self.pull_dir = 0; self.done_pull = True
                return self.say(self.belief, "pulled out: look", ("wait",))
            return self.say(self.belief, "watching", ("wait",))

        # 4. a life drop with no number and no push: the reading, not the world
        if self.suspect is not None and t - self.suspect < 3 and t - self.hurt > 2:
            self.belief, self.why = "false reading", "life reading fell, but no red number and no push: the reader, not a hit"

        # 5. the task, with light and with an eye on its outcome
        self.done_pull = False
        if self.avoid: return self.say("environment", "the way ahead burns: plan another way", ("wait",))
        if o["task"] in (None, "none"):
            harmless = [f for f in o["seen"] if f[3] in HARMLESS]
            return self.say("harmless" if harmless else ("false reading" if self.belief == "false reading" else "none"), "nothing hostile", ("wait",))
        if o["place"] != "surface" and o["light_near"] < .3 and o["torch_n"] > 2 and t - self.lit_t > 3:
            self.lit_t = t; return self.say("none", "dark here: light to see whether it is safe", ("torch",))
        if o["progress"] > self.last_prog: self.last_prog = o["progress"]; self.stall_t = None
        else:
            self.stall_t = self.stall_t if self.stall_t is not None else t
            if t - self.stall_t > 1.5:
                self.stall_t = None
                if o["fault_seen"]: return self.say("tool fault", "I saw why it gives nothing: fix that", ("fix",))
                return self.say("tool fault", "task gives nothing: look at the tool and the spot before any theory", ("inspect",))
        return self.say(self.belief if self.belief == "false reading" else "none", self.why if self.belief == "false reading" else "working", ("task",))


class Revised(New):
    """New, revised after the simulator (19 Dec): its failures were all missing MEMORY.
      - archer: pulled out, nothing followed, went back to work, shot again: six times the same wrong diagnosis. A tested and
        refuted hypothesis must stay refuted, and unexplained hits from one side must add up.
      - night surface: a foe that flickers out of sight for one look became 'nothing hostile'; three zombies seen one at a time
        never made 'too many'; I walked toward unknown shapes at night. Object permanence (seen < 2 s ago = still there),
        the context prior (night surface: more are coming), and never chase what I cannot name.
      - pointer: aiming 2.5 tiles past the target put my pointer where the knockback throws it, and my own pointer blanked it.
        The swing only needs the right side: point below the floor on that side, where nothing can hide."""
    MEMORY = 2.0

    def __init__(self):
        super().__init__(); self.tracks = {}; self.unexplained = []; self.refuted = {}; self.tested_pull_t = None; self.first = {}

    def remembered(self, o, t):
        """Seen in the last 2 s, and a threat: a hostile kind, or unnamed, or something that came at me by its OWN motion (world
        place = my place + offset; my own walking must not look like it coming)."""
        for f in o["seen"]:
            wx = o["pos"] + f[1]; t0, x0 = self.first.setdefault(f[0], (t, wx))
            came = abs(wx - o["pos"]) < abs(x0 - o["pos"]) - 1.0 and abs(wx - x0) > 1.0
            if f[3] in HOSTILE or came or f[3] == "unknown": self.tracks[f[0]] = (f[1], f[2], f[3], t)
            else: self.tracks.pop(f[0], None)
        for k in [k for k, v in self.tracks.items() if t - v[3] > self.MEMORY]: del self.tracks[k]
        return [(k, v[0], v[1], v[2], round(t - v[3], 1)) for k, v in self.tracks.items() if v[2] not in HARMLESS]

    def swing(self, side): return ("swing", 1.0 * side, -3.0, False)        # below the floor on that side: never on the foe

    def step(self, o):
        t, L = o["t"], o["life"]
        if o["busy"]: return ("wait",)
        real = o["number"]; drop = self.prev is not None and L < self.prev - 3; self.prev = L
        if real:
            self.hurt = t
            if o["knock"]: self.push = o["knock"]
        if drop and not real: self.suspect = t
        mem = self.remembered(o, t)                                          # (id, dx, dy, kind, age)
        near = [m for m in mem if abs(m[1]) < 12]
        if real and not [m for m in near if math.hypot(m[1], m[2]) < 2.5]:
            self.unexplained.append((t, o["knock"]))
        self.unexplained = [u for u in self.unexplained if t - u[0] < 12]

        # 1. planner rules (context first)
        side = o["entrance"]
        if o["night"] and o["place"] != "surface" and o["linked"] is not False and side and side not in self.sealed:
            if not any(m[1] * side > 0 and abs(m[1]) < 1.6 for m in near):
                self.sealed.add(side)
                return self.say("road from surface", "night, and this tunnel joins the surface" + (" (never checked: treat as open)" if o["linked"] is None else ""), ("seal", side))
        if o["night"] and o["place"] == "surface" and near and "dug" not in self.sealed:
            d = min(abs(m[1]) for m in near)
            if d > 3.5:
                self.sealed.add("dug")
                return self.say("too many: shelter", f"night on the surface and something {d:.0f} tiles off: more will come; dig in now", ("dig_in",))

        # 2. something hostile there (seen now or in the last 2 s)
        if near:
            m = min(near, key=lambda m: math.hypot(m[1], m[2])); dx, dy, kind, age = m[1], m[2], m[3], m[4]; s = sgn(dx); self.last_side = s
            sides = {sgn(g[1]) for g in near}
            many = len(near) >= 2 or L < 55
            if (many or kind == "archer") and o["place"] != "surface":
                for g in sorted(near, key=lambda g: abs(g[1])):
                    gs = sgn(g[1])
                    if gs not in self.sealed and abs(g[1]) > 3.0:          # it walks ~1 tile while I build, and walks THROUGH me: closer is useless
                        self.sealed.add(gs); return self.say("too many: shelter", f"{len(near)} about, {'both sides' if len(sides) > 1 else 'one side'}: wall the {'east' if gs > 0 else 'west'} first", ("seal", gs))
            if kind == "unknown" and abs(dx) > 2.5:
                t0, x0 = self.first[m[0]]
                if t - t0 > 2.5 and abs(o["pos"] + dx - x0) < 1.0:            # a budget for "it is coming": 2.5 s and it has not moved
                    near = [g for g in near if g is not m]
                    if not near: return super().step(dict(o, seen=[]))
                    m = min(near, key=lambda g: math.hypot(g[1], g[2])); dx, dy, kind, age = m[1], m[2], m[3], m[4]; s = sgn(dx)
                else:
                    return self.say("seen foe", f"something unnamed at {dx:+.1f}: let it come into the light, do not walk into the dark", ("wait",))
            if abs(dx) > 2.0 and age < .3: return self.say("seen foe", f"{kind} at {dx:+.1f}: close in", ("move", s))
            how = "seen now" if age < .15 else f"seen {age:.1f} s ago, still there"
            return self.say("seen foe", f"{kind} at {dx:+.1f} ({how}): swing on its side", self.swing(s))

        # 3. hurt with nothing there: test hypotheses in order of cost, and remember the answers
        if t - self.hurt < 3.0 or self.pull_dir or (self.unexplained and t - self.unexplained[-1][0] < 4):
            n = len(self.unexplained); push = self.push
            same_side = n >= 2 and len({u[1] for u in self.unexplained if u[1]}) == 1
            if real and o["knock"] == 0:
                self.avoid = True; self.pull_dir, self.pulled = -TASK_DIR, 0.0
                return self.say("environment", "hit, no push, nothing there: the ground hurts; back the way I came", ("move", -TASK_DIR))
            if o["light_near"] < .5 and o["torch_n"] > 0 and t - self.lit_t > 3 and "dark" not in self.refuted:
                self.lit_t = t; self.refuted["dark"] = t + 20                  # one light answers the question
                return self.say("unseen in the dark", "hit in the dark: light first, to see what it is", ("torch",))
            remote = "on me" in self.refuted or (same_side and n >= 3)
            if remote:
                s = -push if push else (self.last_side or -TASK_DIR)
                if o["place"] != "surface" and s not in self.sealed:
                    self.sealed.add(s)
                    return self.say("remote shooter", f"{n} hits from the {'east' if s > 0 else 'west'}, pulled out and nothing followed: it is far; wall that side", ("seal", s))
                return self.say("remote shooter", "hits from afar: leave its line", ("move", -s))
            if self.pull_dir:
                if self.pulled < 2.5 and o["walls"][self.pull_dir] > .8:
                    self.pulled += .3; return self.say(self.belief, self.why, ("move", self.pull_dir))
                self.pull_dir = 0; self.tested_pull_t = t
                return self.say(self.belief, "pulled out: look whether anything follows", ("wait",))
            if self.tested_pull_t is not None:
                src = -o["knock"] if o["knock"] else 0
                if real and (not src or o["side_light"][src] < .75):      # hit again, but from a dark side: the test proves nothing
                    self.tested_pull_t = None; self.pull_dir, self.pulled = (-TASK_DIR if o["walls"][-TASK_DIR] > 1.4 else TASK_DIR), 0.0
                    return self.say("unseen in the dark", "hit again from a dark side: it may be close; keep pulling toward light", ("move", self.pull_dir))
                if real:                                                   # hit again after the test, from a lit side, still nothing there
                    self.refuted["on me"] = t + 20; self.tested_pull_t = None
                    return self.say("remote shooter", "hit again after pulling out, nothing followed: not on me; something far", ("wait",))
                return self.say(self.belief, "pulled out: watching", ("wait",))
            d = push or (-self.last_side if self.last_side else -TASK_DIR)
            if o["light_near"] < .5: d = -TASK_DIR
            if o["walls"][d] < 1.4: d = -d
            if o["walls"][d] < 1.4:
                s = -push if push else (self.last_side or -TASK_DIR)
                return self.say("on me / hidden near", "hit, nothing there, no room to pull out: swing on its side", self.swing(s))
            self.pull_dir, self.pulled = d, 0.0
            dark = o["light_near"] < .5
            return self.say("unseen in the dark" if dark else "on me / hidden near",
                            "hit in the dark, no torch: back toward the light I came from" if dark else "hit, lit, nothing there: on me or hidden; pull out and see if it follows", ("move", d))

        # 4./5. as New: a lone life drop is the reader; then the task, lit, with an eye on its outcome
        self.tested_pull_t = None
        ids = {k for k in self.tracks}
        return super().step(dict(o, seen=[f for f in o["seen"] if f[0] in ids or f[3] in HARMLESS]))


class Doubt:
    """The explanations that still fit what my senses reported, each with the evidence for or against it.
    Kept beside the decision, never collapsed into one label: an action is chosen to stay safe AND to split what is open
    (pull out: on me vs from afar; light: dark vs nothing; look at the tool: fault vs not). Status: fits / weak / out."""
    RECENT = 6.0

    def __init__(self):
        self.hits = []; self.drops = []; self.prev = None; self.seen_t = {}; self.harmless_t = -9; self.unknown_t = -9
        self.prog = None; self.prog_t = 0.0; self.pulled_test = None; self.t = 0.0; self.o = None

    def update(self, o, last_act=None):
        t = self.t = o["t"]; self.o = o
        host = [f for f in o["seen"] if f[3] not in HARMLESS and f[3] != "unknown"]
        for f in host: self.seen_t[f[0]] = (t, f[1], f[3])
        if any(f[3] in HARMLESS for f in o["seen"]): self.harmless_t = t
        if any(f[3] == "unknown" for f in o["seen"]): self.unknown_t = t
        if o["number"]:
            near = any(t - v[0] < 1.0 and abs(v[1]) < 3 for v in self.seen_t.values())     # seen near in the last second
            src = -o["knock"] if o["knock"] else 0
            h = dict(t=t, knock=o["knock"], ln=o["light_near"], near=near, pos=o["pos"], src_lit=o["side_light"][src] >= .75 if src else False)
            for p in reversed(self.hits):                              # the pull-out test: I moved away, nothing came, still hit
                if t - p["t"] < 8 and not p["near"] and not near and abs(o["pos"] - p["pos"]) > 2.8 and p["knock"] and h["src_lit"]:
                    self.pulled_test = t; break
            self.hits.append(h)
        elif self.prev is not None and o["life"] < self.prev - 3: self.drops.append(t)
        self.prev = o["life"]
        if o["task"] not in (None, "none"):
            if self.prog is None or o["progress"] > self.prog: self.prog, self.prog_t, self.stall = o["progress"], t, False
            elif last_act != "task" or o["busy"]: self.prog_t = t if not getattr(self, "stall", False) else self.prog_t
            elif t - self.prog_t > 1.5: self.stall = True
        return self.status()

    def status(self):
        o, t = self.o, self.t
        hits = [h for h in self.hits if t - h["t"] < self.RECENT]; hit = bool(hits)
        pushed = [h for h in hits if h["knock"]]; nopush = [h for h in hits if h["knock"] == 0]
        unseen = [h for h in hits if not h["near"]]
        dark = (hits[-1]["ln"] if hits else o["light_near"]) < .5
        seen = {k: v for k, v in self.seen_t.items() if t - v[0] < 2}
        drop = any(t - d < self.RECENT for d in self.drops)
        stalled = getattr(self, "stall", False)
        tested = self.pulled_test is not None and t - self.pulled_test < 12
        lit_side = [h for h in unseen if h["knock"] and h["src_lit"]]
        if len(lit_side) >= 3 and len({h["knock"] for h in lit_side}) == 1: tested = True    # 3 lit hits from one side, nothing near
        S = {}
        S["none"] = ("out", "something happened: " + ", ".join(x for x, c in (("a hit", hit), ("a drop", drop), ("a stall", stalled), ("a creature", bool(seen))) if c)) \
            if (hit or drop or stalled or seen) else ("fits", "no hit, no drop, nothing hostile in sight")
        S["false reading"] = ("fits", "life fell with no red number and no push") if drop and not hit else \
            ("out", "a red number came: a real hit") if hit else ("out", "no drop to explain")
        if seen:
            v = min(seen.values(), key=lambda v: abs(v[1])); S["seen foe"] = ("fits", f"{v[2]} at {v[1]:+.1f}")
        else:
            S["seen foe"] = ("weak", "something unnamed in sight") if t - self.unknown_t < 2 else ("out", "nothing hostile in sight")
        if not hit: S["on me / hidden near"] = ("out", "no hit")
        elif tested: S["on me / hidden near"] = ("weak", "hits keep coming from one side with nothing near, also after moving")
        elif unseen and pushed: S["on me / hidden near"] = ("fits", "hit and pushed, nothing seen near: my body or the dark may hide it")
        elif nopush and not pushed: S["on me / hidden near"] = ("weak", "no push: a body usually pushes")
        else: S["on me / hidden near"] = ("weak", "something seen near may be what hit")
        S["unseen in the dark"] = ("fits", "dark around me: anything could be there") if (hit or t - self.unknown_t < 2) and dark else \
            ("out", "lit around me") if hit else ("out", "no hit, nothing unnamed")
        if not hit: S["remote shooter"] = ("out", "no hit")
        elif tested: S["remote shooter"] = ("fits", "hits keep coming from one side, lit, nothing near, also after moving")
        elif unseen and pushed and not any(h["src_lit"] for h in unseen): S["remote shooter"] = ("weak", "possible, but the side it came from is dark: anything could be close there")
        elif unseen and pushed: S["remote shooter"] = ("weak", "possible; pulling out splits it from 'on me'")
        else: S["remote shooter"] = ("out", "something near explains it")
        S["environment"] = ("fits", "hit with no push") if nopush else ("weak", "push not sensed") if hit and not pushed else \
            ("out", "pushed: a body hit me") if hit else ("out", "no hit")
        S["tool fault"] = ("fits", "working gave no progress, and nothing has moved it since") if stalled else \
            ("out", "the task is moving") if self.prog is not None else ("out", "no task running")
        if o["night"] and o["place"] != "surface" and o["linked"] is not False and o["entrance"]:
            S["road from surface"] = ("fits", "night, and this tunnel joins the surface" + (" (never checked)" if o["linked"] is None else ""))
        else:
            S["road from surface"] = ("out", "day" if not o["night"] else "on the surface" if o["place"] == "surface" else "closed tunnel")
        n = len(seen)
        S["too many: shelter"] = ("fits", f"{n} in sight") if n >= 2 else ("weak", "night on the surface: more come") if o["night"] and o["place"] == "surface" and (n or t - self.unknown_t < 2) \
            else ("out", "one or none in sight")
        S["harmless"] = ("fits", "a creature known not to attack") if t - self.harmless_t < 2 else \
            ("weak", "unnamed and not coming: cannot tell yet") if t - self.unknown_t < 2 and not hit else ("out", "nothing harmless in sight")
        return S


_RevStep = Revised.step


def _rev_step(self, o):
    if not hasattr(self, "doubt"): self.doubt = Doubt()
    self.open = self.doubt.update(o, getattr(self, "_last", None))
    a = _RevStep(self, o); self._last = a[0]
    return a


Revised.step = _rev_step
