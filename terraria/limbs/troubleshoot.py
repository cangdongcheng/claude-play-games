"""troubleshoot.py   one general control loop for when things do not go as expected (the player, 19 Dec: the supervision should improve
the control system and its reasoning routing, not tune hard-coded rules).

The loop, the same at every level:
  1. EXPECT: every action has an expected outcome (working: progress; standing: no harm; moving: I move).
  2. NOTICE: an outcome that does not match opens an episode (harm, no progress, a creature, a reading that jumps).
  3. HOLD SEVERAL EXPLANATIONS, weighted, from one catalogue of causes. Each cause states how likely each kind of evidence is
     under it (LIKE) and what each action would show under it (PREDICT). Nothing is ever concluded from one sense alone.
  4. CHOOSE the action by score = - danger (weighted over the causes) + information (how well its outcome splits the causes)
     + progress toward the goal. Safety and information are traded explicitly; there is no "if situation X do Y".
  5. UPDATE the weights from what the action showed, and repeat. When the episode lasts and harm keeps coming, ESCALATE: the
     plan level weighs shelter (walls, digging in, going back) higher, because the lower level could not resolve it.
Knowledge lives in three tables (LIKE, PREDICT, DANGER) and in facts about my own senses (my body and pointer hide things;
light reaches a few tiles; where I came from is known ground). Those are the parts to correct when a test fails, never a rule
for one scenario. Interface as reason.py: step(obs) -> action, and .belief, .why, .open (cause -> (fits|weak|out, reason)).
"""
import math

HOSTILE = {"slime", "zombie", "eye", "bat", "archer"}
HARMLESS = {"bunny"}
CAUSES = ["seen foe", "on me / hidden near", "unseen in the dark", "remote shooter", "environment", "false reading", "tool fault"]
CONTEXT = ["road from surface", "too many: shelter"]
TASK_DIR = 1                    # the task goes east; I came from the west (known ground)


def sgn(x): return 1 if x > 0 else -1


# What each kind of evidence says about each cause: P(evidence | cause). Unlisted = 0.5 (says nothing).
LIKE = {
    "hit, pushed":              {"seen foe": .9, "on me / hidden near": .9, "unseen in the dark": .9, "remote shooter": .9, "environment": .1, "false reading": .01},
    "hit, no push":             {"seen foe": .1, "on me / hidden near": .15, "unseen in the dark": .15, "remote shooter": .15, "environment": .9, "false reading": .01},
    "hit, push not felt":       {"false reading": .01},
    "drop, no red number":      {"false reading": .9, "seen foe": .05, "on me / hidden near": .05, "unseen in the dark": .05, "remote shooter": .05, "environment": .05},
    "hit, foe seen near":       {"seen foe": .9, "on me / hidden near": .4, "unseen in the dark": .3, "remote shooter": .2, "environment": .2},
    "hit, nothing near, lit":   {"seen foe": .1, "on me / hidden near": .7, "unseen in the dark": .15, "remote shooter": .7, "environment": .7},
    "hit, nothing near, dark":  {"seen foe": .1, "on me / hidden near": .6, "unseen in the dark": .9, "remote shooter": .5, "environment": .5},
    # after I moved away from where the last hit came, and was hit again:
    "moved, hit again, source side lit, nothing near": {"on me / hidden near": .15, "unseen in the dark": .2, "remote shooter": .9, "environment": .15, "seen foe": .2},
    "moved, hit again, source side dark":              {"on me / hidden near": .6, "unseen in the dark": .9, "remote shooter": .6, "environment": .15},
    "moved, hits stopped":      {"environment": .9, "on me / hidden near": .4, "unseen in the dark": .4, "remote shooter": .4, "seen foe": .4},
    "lit up, nothing appeared": {"unseen in the dark": .2, "on me / hidden near": .6, "remote shooter": .6, "environment": .6},
    "a foe appeared near":      {"seen foe": .95, "on me / hidden near": .3, "unseen in the dark": .5, "remote shooter": .1, "environment": .05},
    "worked, no progress":      {"tool fault": .9, "false reading": .5},
    "looked: fault seen":       {"tool fault": 1.0},
    "looked: nothing wrong":    {"tool fault": .05},
}
# What each action would show under each cause: the action is informative when the causes with weight predict differently.
PREDICT = {
    "move away": {"seen foe": "it follows, visible", "on me / hidden near": "it follows into view", "unseen in the dark": "hit again, unseen",
                  "remote shooter": "hit again, nothing near", "environment": "hits stop", "false reading": "nothing", "tool fault": "nothing"},
    "torch":     {"unseen in the dark": "it appears", "seen foe": "nothing new", "on me / hidden near": "nothing new", "remote shooter": "nothing new",
                  "environment": "nothing new", "false reading": "nothing new", "tool fault": "nothing new"},
    "wait":      {"false reading": "no red number", "tool fault": "nothing", "environment": "hit again, no push"},
    "inspect":   {"tool fault": "fault seen"},
    "task":      {"tool fault": "no progress", "environment": "hit again, no push"},
    "seal":      {"remote shooter": "hits stop"},
    "swing":     {"seen foe": "it is knocked back"},
}
DEFAULT_PRED = "hit again"


class Loop:
    def __init__(self):
        self.belief, self.why, self.open = "none", "", {}
        self.w = {}; self.episode = None; self.tracks = {}; self.prev_life = None; self.last_hit = None; self.hits = []
        self.cur = None; self.left = 0; self.prog = None; self.prog_t = None; self.last_act = None; self.sealed = set()
        self.lit_t = -9.0; self.fault_known = False; self.moved_since_hit = 0.0; self.prev_pos = None; self.dug = False
        self.no_hit_since = 0.0; self.pending_look = None

    # ---- senses -> evidence -> weights --------------------------------------------------------------------------------------
    def start(self, o, kind):
        near = self.near_foes(o)
        self.episode = dict(t=o["t"], kind=kind, life=o["life"])
        if kind == "no progress":
            self.w = {"tool fault": .5, "false reading": .05, "on me / hidden near": .05}
        else:
            dark = o["light_near"] < .5
            self.w = {"seen foe": .4 if near else .05, "on me / hidden near": .3, "unseen in the dark": .3 if dark else .03,
                      "remote shooter": .15, "environment": .1, "false reading": .05, "tool fault": .01}
        self.norm()

    def evidence(self, key):
        lk = LIKE[key]
        for c in self.w: self.w[c] *= lk.get(c, .5)
        self.norm(); self.log_ev = key

    def norm(self):
        s = sum(self.w.values()) or 1.0
        for c in self.w: self.w[c] = max(self.w[c] / s, 1e-4)

    def near_foes(self, o, r=3.0):
        return [tr for tr in self.tracks.values() if tr["hostile"] and abs(tr["x"] - o["pos"]) < r and o["t"] - tr["t"] < 1.0]

    def sense(self, o):
        t, pos = o["t"], o["pos"]; new = False
        for f in o["seen"]:
            wx = pos + f[1]
            if f[0] not in self.tracks:
                self.tracks[f[0]] = dict(x0=wx, me0=pos, t0=t); new = True
            tr = self.tracks[f[0]]; tr.update(x=wx, y=f[2], t=t, kind=f[3] if f[3] != "unknown" or "kind" not in tr else tr["kind"])
            came = abs(tr["x0"] - tr["me0"]) - abs(wx - pos) > 1.0 and abs(wx - tr["x0"]) > 1.0     # it closed in by its own motion
            tr["hostile"] = tr["kind"] in HOSTILE or (tr["kind"] not in HARMLESS and came)
            tr["unknown"] = tr["kind"] == "unknown" and not came
        for k in [k for k, tr in self.tracks.items() if t - tr["t"] > 2.0]: del self.tracks[k]        # object permanence: 2 s
        if self.prev_pos is not None: self.moved_since_hit += abs(pos - self.prev_pos)
        self.prev_pos = pos
        drop = self.prev_life is not None and o["life"] < self.prev_life - 3; self.prev_life = o["life"]
        if o["number"]:
            if self.episode is None or self.episode["kind"] != "harm": self.start(o, "harm")
            k = o["knock"]
            self.evidence("hit, pushed" if k else "hit, no push" if k == 0 else "hit, push not felt")
            if self.near_foes(o): self.evidence("hit, foe seen near")
            else: self.evidence("hit, nothing near, lit" if o["light_near"] >= .5 else "hit, nothing near, dark")
            if self.last_hit is not None and self.moved_since_hit > 2.5 and t - self.last_hit["t"] < 8 and not self.near_foes(o):
                src = -(k or self.last_hit["knock"] or 0)
                self.evidence("moved, hit again, source side lit, nothing near" if src and o["side_light"][src] >= .75 else "moved, hit again, source side dark")
            self.last_hit = dict(t=t, knock=k or (self.last_hit or {}).get("knock"), pos=pos); self.moved_since_hit = 0.0; self.no_hit_since = t
        elif drop:
            if self.episode is None: self.start(o, "harm")
            self.evidence("drop, no red number")
        if self.episode and self.episode["kind"] == "harm" and not o["number"]:
            if self.last_hit and self.moved_since_hit > 2.5 and t - self.last_hit["t"] > 2.0 and not getattr(self, "_stop_noted", False):
                self.evidence("moved, hits stopped"); self._stop_noted = True
            if new and self.near_foes(o, 6): self.evidence("a foe appeared near")
            if self.pending_look and t - self.pending_look > .6:
                if not self.near_foes(o, 6) and o["light_near"] >= .5: self.evidence("lit up, nothing appeared")
                self.pending_look = None
        if o["number"]: self._stop_noted = False
        # no progress while working (skill level)
        if o["task"] not in (None, "none"):
            if self.prog is None or o["progress"] > self.prog + 1e-6:
                self.prog, self.prog_t = o["progress"], t
                if self.episode and self.episode["kind"] == "no progress": self.episode = None; self.w = {}
            elif self.last_act == "task" and not o["busy"] and t - self.prog_t > 1.5 and self.episode is None:
                self.start(o, "no progress"); self.evidence("worked, no progress")
            elif self.last_act != "task": self.prog_t = t
        if o["fault_seen"] and not self.fault_known:
            self.fault_known = True
            if self.episode and self.episode["kind"] == "no progress": self.evidence("looked: fault seen")
        # an episode of harm ends when nothing has hurt me for 3 s and no foe is near
        if self.episode and self.episode["kind"] == "harm" and t - max(self.no_hit_since, self.episode["t"]) > 3 and not self.near_foes(o, 4):
            self.settled = max(self.w, key=self.w.get); self.episode = None; self.w = {}
        return o["number"] or drop or new

    # ---- choose -----------------------------------------------------------------------------------------------------------
    def context(self, o):
        """Threats that have not happened yet: the plan level's priors."""
        c = {}
        ent = o["entrance"]
        if o["night"] and o["place"] != "surface" and o["linked"] is not False and ent and ent not in self.sealed:
            c["road from surface"] = .8 if o["linked"] else .5
        foes = [tr for tr in self.tracks.values() if tr["hostile"] or tr["unknown"]]
        if len([f for f in foes if f["hostile"]]) >= 2 or (o["night"] and o["place"] == "surface" and foes and not self.dug):
            c["too many: shelter"] = .8 if len(foes) >= 2 else .5
        return c

    def candidates(self, o):
        C = [("wait",)]
        if o["task"] not in (None, "none"): C.append(("task",))
        for d in (-1, 1):
            if o["walls"][d] > 1.0: C.append(("move", d))
        for tr in self.tracks.values():
            if tr["hostile"] and abs(tr["x"] - o["pos"]) < 3: C.append(("swing", sgn(tr["x"] - o["pos"])))
        if self.episode and self.episode["kind"] == "harm" and not self.near_foes(o):
            src = -(self.last_hit or {}).get("knock", 0) if self.last_hit and self.last_hit.get("knock") else None
            if src: C.append(("swing", src))
        if o["torch_n"] > 0 and o["light_near"] < .6 and o["t"] - self.lit_t > 2: C.append(("torch",))
        if o["place"] != "surface":
            for d in (-1, 1):
                if d not in self.sealed: C.append(("seal", d))
        elif not self.dug: C.append(("dig_in",))
        if self.episode and self.episode["kind"] == "no progress":
            C.append(("fix",) if self.fault_known else ("inspect",))
        return list(dict.fromkeys(C))

    def away(self, o):
        """Away from the danger: with the last push, else away from the nearest foe, else back over known ground."""
        if self.last_hit and self.last_hit.get("knock"): return self.last_hit["knock"]
        near = [tr for tr in self.tracks.values() if tr["hostile"]]
        if near: return -sgn(min(near, key=lambda tr: abs(tr["x"] - o["pos"]))["x"] - o["pos"])
        return -TASK_DIR

    def danger(self, a, o, w, ctx):
        """Expected harm under each cause if I do a (1 = keeps hurting me as now)."""
        kind = a[0]; away = self.away(o); src = -away
        near = self.near_foes(o)
        moving_away = kind == "move" and a[1] == away
        moving_back = kind == "move" and a[1] == -TASK_DIR
        f = {}
        f["seen foe"] = .3 if (kind == "swing" and near and a[1] == sgn(near[0]["x"] - o["pos"])) else .5 if moving_away else 1.0
        f["on me / hidden near"] = .4 if moving_away else .6 if (kind == "swing" and a[1] == src) else 1.0
        f["unseen in the dark"] = .5 if moving_away and o["side_light"][away] >= .5 else .7 if kind == "torch" else .8 if moving_away else 1.0
        f["remote shooter"] = .1 if (kind == "seal" and a[1] == src) else .7 if moving_away else 1.0
        f["environment"] = .1 if moving_back else 1.0 if kind in ("task", "wait", "torch", "inspect", "seal") else .6
        f["false reading"] = 0.0; f["tool fault"] = 0.0
        d = sum(w.get(c, 0) * f[c] for c in f)
        if "road from surface" in ctx: d += .3 * ctx["road from surface"] * (.1 if (kind == "seal" and a[1] == o["entrance"]) else 1.0)
        if "too many: shelter" in ctx:
            m = ctx["too many: shelter"]
            if o["place"] == "surface": d += .5 * m * (.1 if kind == "dig_in" else 1.0)
            else:
                foes = [tr for tr in self.tracks.values() if tr["hostile"]]
                sides = {sgn(tr["x"] - o["pos"]) for tr in foes if abs(tr["x"] - o["pos"]) > 3}
                d += .5 * m * (.4 if (kind == "seal" and a[1] in sides) else 1.0)
        if kind in ("seal", "dig_in", "torch", "inspect") and self.near_foes(o, 2.5): d += .3     # busy while it is on me
        return d

    def info(self, a, w):
        key = {"move": "move away", "swing": "swing", "seal": "seal", "torch": "torch", "wait": "wait", "inspect": "inspect", "task": "task"}.get(a[0])
        if key is None or not w: return 0.0
        p = PREDICT.get(key, {}); cs = [c for c in w if w[c] > .02]
        return sum(w[x] * w[y] for i, x in enumerate(cs) for y in cs[i + 1:] if p.get(x, DEFAULT_PRED) != p.get(y, DEFAULT_PRED)) * 2

    def gain(self, a, o, w):
        kind = a[0]; calm = (w.get("false reading", 0) if w else 0) + (0 if w else 1)
        if kind == "task": return .8 * calm if not (self.episode and self.episode["kind"] == "no progress") else -.5
        if kind == "fix": return 1.0
        if kind == "swing":
            near = self.near_foes(o)
            return .6 * w.get("seen foe", 0) if near else .3 * w.get("on me / hidden near", 0)
        if kind == "torch": return .2 if (o["place"] != "surface" and o["light_near"] < .3 and o["task"] not in (None, "none")) else 0
        return 0.0

    def choose(self, o):
        w, ctx = self.w, self.context(o)
        if self.episode and self.episode["kind"] == "harm" and o["life"] < self.episode["life"] - 30:
            ctx = dict(ctx); ctx["too many: shelter"] = max(ctx.get("too many: shelter", 0), .7)        # escalate: the reflex has not solved it
        best, bs, notes = None, -1e9, None
        for a in self.candidates(o):
            dg, inf, gn = self.danger(a, o, w, ctx), self.info(a, w), self.gain(a, o, w)
            cost = .15 if a[0] in ("seal", "torch", "dig_in", "inspect") else 0
            if a[0] == "move" and a[1] != self.away(o) and w: cost += .1
            s = -2.0 * dg + 1.0 * inf + gn - cost
            if s > bs: best, bs, notes = a, s, (dg, inf, gn)
        return best, notes, ctx

    # ---- the loop ---------------------------------------------------------------------------------------------------------
    def step(self, o):
        if o["busy"]: return ("wait",)
        event = self.sense(o)
        if self.cur is not None and self.left > 0 and not event:
            self.left -= 1; return self.emit(self.cur, o)
        a, (dg, inf, gn), ctx = self.choose(o)
        self.cur, self.left = a, (0 if a[0] in ("seal", "torch", "dig_in", "inspect", "fix") else 4)
        if a[0] == "torch": self.lit_t = o["t"]; self.pending_look = o["t"]
        if a[0] == "seal": self.sealed.add(a[1])
        if a[0] == "dig_in": self.dug = True
        top = sorted(self.w.items(), key=lambda kv: -kv[1])[:2]
        if self.w: self.belief = top[0][0]
        elif ctx: self.belief = max(ctx, key=ctx.get)
        elif any(tr["kind"] in HARMLESS for tr in self.tracks.values()): self.belief = "harmless"
        else: self.belief = "none"
        parts = []
        if self.w: parts.append("holding " + ", ".join(f"{c} {p:.0%}" for c, p in top))
        if ctx: parts.append("context: " + ", ".join(ctx))
        parts.append(f"danger {dg:.2f}, splits {inf:.2f}, goal {gn:.2f}")
        self.why = "; ".join(parts)
        return self.emit(a, o)

    def emit(self, a, o):
        self.last_act = a[0]
        S = {}
        for c in CAUSES:
            p = self.w.get(c)
            if p is None: S[c] = ("out", "no episode")
            else: S[c] = ("fits" if p >= .25 else "weak" if p >= .05 else "out", f"{p:.0%}")
        for c, p in self.context(o).items(): S[c] = ("fits" if p >= .5 else "weak", "context")
        if any(tr["kind"] in HARMLESS for tr in self.tracks.values()): S["harmless"] = ("fits", "a creature known not to attack")
        self.open = S
        kind = a[0]
        if kind == "swing":
            return ("swing", 1.0 * a[1], -3.0, False)          # point below the floor on that side: my pointer must not hide it
        if kind == "move": return ("move", a[1])
        if kind == "seal": return ("seal", a[1])
        return a
