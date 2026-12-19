"""troubleshoot.py   one general control loop for when things do not go as expected. Second version (19 Dec evening), rebuilt
from how the player handled the 17 situations (docs/player_plays_2026-12-19.md). No rule names a situation.

The first version held "a creature I see" and "something unseen in the dark" as rival causes, so a torch that showed the bat did
not make it fight. This version keeps a MODEL OF THE WORLD instead: the creatures I have seen (tracks, kept for a while after they
vanish), and the attackers I have only felt (a hit with nothing seen makes a hidden source on the side the push came from). The
explanations the page shows are read off that model.

Each step, in this order (the first level that has something to do acts; goal work is the default):
  1. REFLEX: a hostile thing within reach, seen or remembered -> strike it.
  2. HIDDEN ATTACKER (hit, nothing seen): get information first. Dark on its side and a torch -> light. Lit and nothing seen ->
     step out with the push, so my body and pointer stop hiding it. Out of torches in the dark -> go back to the light I came from.
     Hit again after stepping out, the source side lit and empty -> it shoots from far: wall that side (underground) or keep away.
  3. NOT A CREATURE: a hit with no push and nothing near -> the ground: step back onto ground already crossed. A life drop with
     no red number -> the reading: carry on. Working without progress -> look at the tool, fix what is seen.
  4. TIME TO CONTACT: creatures that close in by their own motion are threats; each gets a time to reach me from distance and
     closing speed. Far: carry on and watch. Near enough to matter: reduce the fronts (wall the side it comes from while it is
     still more than 3 tiles away; two sides -> wall the farther, fight the nearer); on the open surface at night with two or
     more coming and time for it, dig in.
  5. SHORT OF INFORMATION for the goal: exploring in the dark -> light (if torches), else do not go on blind.
  6. GOAL: carry on. Things that do not act (a reading, a still shape, a harmless critter) do not stop the goal.
"""

HOSTILE = {"slime", "zombie", "eye", "bat", "archer"}
HARMLESS = {"bunny"}
CAUSES = ["seen foe", "on me / hidden near", "unseen in the dark", "remote shooter", "environment", "false reading", "tool fault"]
TASK_DIR = 1                    # the goal lies east; I came from the west (ground already crossed, usually lit)
REACH = 2.3                     # my sword
MEMORY = 30.0                   # seconds an unexplained attack from one side is remembered
KEEP = 4.0                      # seconds a creature is remembered after it vanishes from sight
WALL_MIN = 3.0                  # a wall closer than this to a creature may shut it in with me
PREPARE_D, PREPARE_T = 10.0, 5.0   # a threat matters once it is this near, or this many seconds away
DIG_TIME = 4.0                  # digging in takes this long


def sgn(x): return 1 if x > 0 else -1


class Loop:
    def __init__(self):
        self.belief, self.why, self.open = "none", "", {}
        self.tracks = {}            # id -> x, t, kind, hist [(t, x)], hostile
        self.hidden = None          # felt, not seen: dict(side, t, n, dark, stepped, me_at)
        self.remote = None          # side a shooter was found on
        self.marks = {}             # side -> the last hidden attacker felt from there; kept MEMORY s, so a repeat is the same one
        self.ground = False         # the ground hurt me
        self.false_drop_t = -9; self.prev_life = None
        self.sealed = set(); self.dug = False; self.lit_t = -9.0
        self.prog = None; self.prog_t = None; self.stall = False; self.fault_known = False
        self.cur = None; self.left = 0; self.last_act = None; self.home = None

    # ---- the model ------------------------------------------------------------------------------------------------------
    def sense(self, o):
        t, pos = o["t"], o["pos"]; event = False
        if self.home is None: self.home = pos
        for f in o["seen"]:
            wx = pos + f[1]; tr = self.tracks.get(f[0])
            if tr is None:
                tr = self.tracks[f[0]] = dict(hist=[], kind="unknown", born=t); event = True
            if f[3] != "unknown": tr["kind"] = f[3]
            tr.update(x=wx, y=f[2], t=t); tr["hist"] = [h for h in tr["hist"] if t - h[0] < 1.5] + [(t, wx)]
        for k in [k for k, tr in self.tracks.items() if t - tr["t"] > KEEP]: del self.tracks[k]
        for tr in self.tracks.values():
            tr["closing"] = self.closing(tr, pos)
            tr["vmax"] = max(tr.get("vmax", 0.0), tr["closing"])            # the fastest it has come at me: knockback does not make it harmless
            moved_itself = len(tr["hist"]) > 3 and abs(tr["hist"][-1][1] - tr["hist"][0][1]) > .6
            tr["hostile"] = tr["kind"] in HOSTILE or (tr["kind"] not in HARMLESS and (tr.get("hostile") or (moved_itself and tr["closing"] > .3)))
            tr["d"] = abs(tr["x"] - pos); tr["side"] = sgn(tr["x"] - pos)
            tr["seen_now"] = t - tr["t"] < .15
        # harm
        drop = self.prev_life is not None and o["life"] < self.prev_life - 3; self.prev_life = o["life"]
        if o["number"]:
            event = True; k = o["knock"]
            near = [tr for tr in self.tracks.values() if tr["hostile"] and tr["d"] < 3.5 and t - tr["t"] < 1.5]
            if k == 0 and not near:                                          # no push, nothing near: the place hurts
                self.ground = True; self.hidden = None; self.hurt_at = min(getattr(self, "hurt_at", pos), pos)
            elif not near:
                h = self.hidden
                side = -k if k else (h or {}).get("side") or TASK_DIR
                if h is None or h["side"] != side:
                    m = self.marks.get(side); h = m if m and t - m["t"] < MEMORY else h    # push not felt: unknown side; stepping out then goes back over crossed ground
                cannot_step = o["walls"][-side] < 1.0
                if h and o["side_light"][side] >= .75 and ((h["stepped"] and abs(pos - h["me_at"]) > 2.0) or (h["n"] >= 1 and cannot_step)):
                    self.remote = side                                       # hit again from the same lit, empty side after stepping out (or with no room to)
                self.hidden = dict(side=side, t=t, n=(h["n"] + 1 if h else 1), dark=o["side_light"][side] < .5 and o["light_near"] < .8,
                                   stepped=bool(h and h["stepped"]), me_at=h["me_at"] if h and h["stepped"] else pos)
            else: self.hidden = None
        elif drop:
            self.false_drop_t = t; event = True
        if self.hidden: self.marks[self.hidden["side"]] = self.hidden
        if self.hidden and t - self.hidden["t"] > 3.0: self.hidden = None      # nothing for 3 s: stop reacting, but remember the side
        if self.hidden and any(tr["hostile"] and tr["seen_now"] and tr["d"] < 4 for tr in self.tracks.values()):
            self.hidden = None                                               # it showed itself
        # goal progress
        if o["task"] not in (None, "none"):
            if self.prog is None or o["progress"] > self.prog + 1e-6: self.prog, self.prog_t, self.stall = o["progress"], t, False
            elif self.last_act == "task" and not o["busy"] and t - self.prog_t > 1.5: self.stall = True
            elif self.last_act != "task" and not self.stall: self.prog_t = t
        if o["fault_seen"]: self.fault_known = True
        return event

    def closing(self, tr, pos):
        h = tr["hist"]
        if len(h) < 2 or h[-1][0] - h[0][0] < .3: return 0.0
        v = (h[-1][1] - h[0][1]) / (h[-1][0] - h[0][0])                     # its own speed in the world
        return -v * sgn(tr["x"] - pos)

    def threats(self, o):
        out = []
        for tr in self.tracks.values():
            if not tr["hostile"]: continue
            v = max(tr["closing"], tr["vmax"])
            ttc = tr["d"] / max(v, .3) if v > 0 else (99 if tr["d"] > 3 else 0)
            out.append((tr, ttc))
        return sorted(out, key=lambda x: x[0]["d"])

    # ---- the levels -----------------------------------------------------------------------------------------------------
    def decide(self, o):
        t, pos = o["t"], o["pos"]; th = self.threats(o); notes = []
        # 1 reflex
        close = [tr for tr, _ in th if tr["d"] <= REACH + .7 and t - tr["t"] < 1.5]
        if close:
            tr = close[0]; return ("swing", tr["side"]), f"{tr['kind']} at {tr['x'] - pos:+.1f}: strike"
        # 2 hidden attacker
        h = self.hidden
        if h:
            s = h["side"]
            if self.remote is not None:
                if o["place"] != "surface" and self.remote not in self.sealed: return ("seal", self.remote), "hit again after stepping out, its side lit and empty: wall it off"
                return ("move", -self.remote), "shot from far: keep away from that side"
            if h["dark"]:
                if o["torch_n"] > 0 and t - self.lit_t > 1.0: return ("torch",), "hit from the dark: light it to see"
                if o["torch_n"] == 0:
                    back = -TASK_DIR if o["side_light"][-TASK_DIR] >= o["side_light"][TASK_DIR] else TASK_DIR
                    return ("move", back), "hit in the dark, no torch: back to the light"
            if not h["stepped"] or abs(pos - h["me_at"]) < 2.5:
                h["stepped"] = True; return ("move", -s), "hit, nothing seen in the light: step out so my body stops hiding it"
            return ("swing", s), "still hidden: strike where the hits come from"
        # 3 not a creature
        if self.ground:
            if pos > self.hurt_at - 1.0 and o["walls"][-TASK_DIR] > .6: return ("move", -TASK_DIR), "hurt with no push and nothing near: the ground; back onto crossed ground"
            return ("wait",), "off the ground that hurt: goal blocked here"
        if self.stall:
            if self.fault_known: return ("fix",), "working without progress: fix what I saw"
            return ("inspect",), "working without progress: look at the tool and the spot"
        # 4 time to contact
        fronts = {}
        for tr, ttc in th:
            if tr["d"] < PREPARE_D or ttc < PREPARE_T: fronts.setdefault(tr["side"], []).append((tr, ttc))
        n_coming = sum(len(v) for v in fronts.values())
        if fronts:
            if o["place"] == "surface":
                soon = min(ttc for v in fronts.values() for _, ttc in v)
                if (n_coming >= 2 or o["night"]) and not self.dug and soon > DIG_TIME + .5: return ("dig_in",), f"{n_coming} coming on open ground, {soon:.0f} s away: dig in"
            else:
                open_sides = [s for s in fronts if s not in self.sealed and min(tr["d"] for tr, _ in fronts[s]) > WALL_MIN]
                if len(fronts) == 2 and open_sides:
                    far = max(open_sides, key=lambda s: min(tr["d"] for tr, _ in fronts[s]))
                    return ("seal", far), "two fronts: wall the farther, fight the nearer"
                if len(fronts) == 1 and open_sides and not (o["task"] in (None, "none") and n_coming == 1):
                    s = open_sides[0]; return ("seal", s), f"coming from the {'east' if s > 0 else 'west'}, {min(tr['d'] for tr, _ in fronts[s]):.0f} tiles: wall it off before it is here"
            tr, ttc = min(((tr, ttc) for v in fronts.values() for tr, ttc in v), key=lambda x: x[0]["d"])
            if ttc < 2.5 or o["task"] in (None, "none"): return ("swing", tr["side"]), f"{tr['kind']} coming: face it"
            notes.append(f"watching {tr['kind']} at {tr['x'] - pos:+.0f}")
        # 5 information for the goal
        if o["task"] == "explore" or (o["task"] == "tunnel" and o["light_near"] < .3):
            if o["light_near"] < .5:
                if o["torch_n"] > 0 and t - self.lit_t > 1.0: return ("torch",), "dark ahead: light before going on"
                if o["torch_n"] == 0: return ("wait",), "dark and no torch: not going on blind (would fetch torches)"
        # 6 goal
        far = [f"{tr['kind']} at {tr['x'] - pos:+.0f}" for tr, _ in th]
        if t - self.false_drop_t < 3: notes.append("life reading fell with no red number: the reading, carry on")
        if far and not notes: notes.append("watching " + ", ".join(far))
        return (("task",) if o["task"] not in (None, "none") else ("wait",)), "; ".join(notes) or "carry on"

    # ---- explanations, read off the model -------------------------------------------------------------------------------
    def explain(self, o):
        t = o["t"]; S = {}
        th = [tr for tr, _ in self.threats(o)]
        near = [tr for tr in th if tr["d"] < 6 and t - tr["t"] < 1.5]
        seen = [tr for tr in th if tr["d"] < PREPARE_D and t - tr["t"] < 1.5]
        if seen: S["seen foe"] = ("fits", f"{seen[0]['kind']} at {seen[0]['x'] - o['pos']:+.1f}")
        if self.remote is not None: S["remote shooter"] = ("fits", "hit again after stepping out, its side lit and empty")
        elif self.hidden:
            if self.hidden["dark"]: S["unseen in the dark"] = ("fits", "hit from a dark side, nothing seen"); S["on me / hidden near"] = ("weak", "could be close")
            else: S["on me / hidden near"] = ("fits", "hit in the light, nothing seen"); S["remote shooter"] = ("weak", "not tested yet")
        if self.ground: S["environment"] = ("fits", "hurt with no push and nothing near")
        if t - self.false_drop_t < 3: S["false reading"] = ("fits", "drop with no red number")
        if self.stall or self.fault_known: S["tool fault"] = ("fits" if self.fault_known else "weak", "fault seen" if self.fault_known else "no progress while working")
        if [tr for tr in th if tr not in near] and o["place"] != "surface" and o["night"]: S["road from surface"] = ("fits", "they come along the tunnel")
        if len(th) >= 2: S["too many: shelter"] = ("fits", "more than one coming")
        if any(tr["kind"] in HARMLESS for tr in self.tracks.values()) and not S: S["harmless"] = ("fits", "a creature known not to attack")
        order = ["seen foe", "remote shooter", "unseen in the dark", "on me / hidden near", "environment", "false reading", "tool fault",
                 "road from surface", "too many: shelter", "harmless"]
        top = next((c for c in order if S.get(c, ("",))[0] == "fits"), "none")
        return top, S

    # ---- the loop -------------------------------------------------------------------------------------------------------
    def step(self, o):
        if o["busy"]: return ("wait",)
        event = self.sense(o)
        if self.cur is not None and self.left > 0 and not event:
            self.left -= 1; return self.emit(self.cur, o)
        a, why = self.decide(o)
        self.cur, self.left = a, (0 if a[0] in ("seal", "torch", "dig_in", "inspect", "fix") else 2)
        if a[0] == "torch": self.lit_t = o["t"]
        if a[0] == "seal": self.sealed.add(a[1])
        if a[0] == "dig_in": self.dug = True
        if a[0] == "fix": self.stall = False; self.prog_t = o["t"]
        self.belief, self.open = self.explain(o)
        self.why = why
        return self.emit(a, o)

    def emit(self, a, o):
        self.last_act = a[0]
        if a[0] == "swing": return ("swing", 1.0 * a[1], -3.0, False)       # point below the floor on that side: my pointer must not hide it
        return a
