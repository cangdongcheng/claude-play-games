"""fighter.py   a general fighter for fightsim.py (and later the body). It knows its own weapon (reach, timing, shape, push) and
nothing about the creatures: their speed, reach, toughness and way of attacking are read from what it sees and feels.

Each step:
  1. SENSE: tracks of what I see (place, speed, closing in or not), harm felt (from whom: a creature near, a shot, nothing seen,
     the ground), my own knockback measured from my own hits (starts at a guess, learns), light remembered tile by tile.
  2. DODGE: a shot seen coming at body height is jumped over when it is about to arrive.
  3. SEE FIRST: harm from something I cannot see, or a foe that went into the dark near me = I am blind. Then, in this order:
     back off (away from where it came from, on safe ground) until nothing has touched me for a moment; then light (a torch here)
     or, with no torch, go to the nearest light and let it come to me there; then fight.
  4. WHERE TO STAND: candidate places a few tiles either way are scored: my knockback from each threat must not land me in lava
     or on a second foe; I want to see each threat coming from beyond my reach; two foes should arrive at different times, not
     together; and the mode (hold: stay near home; pass: get on; hunt: get to the ones that will not come to me).
  5. ACTIVE OR PASSIVE, per threat, from its behaviour: one that comes to me is met where I stand (passive: strike as it enters
     my reach, timed by where it will be when the blow lands); one that hurts me from afar, or keeps away while I hunt, is gone
     after (active), with a bow by shooting, with a melee weapon by closing in.
  6. STRIKE when the predicted place at the moment of the blow is inside the weapon's shape, aiming past the foe so my own
     pointer does not hide it.
"""
import math
from percept import Act

KNOWN_HARMLESS = {"bunny"}        # experience: the only creature seen not to attack


def sgn(x): return 1 if x > 0 else -1


class Fighter:
    def __init__(self, weapon, mode):
        self.w, self.mode = weapon, mode
        self.ranged = weapon["shape"] == "shot"
        self.reach = weapon.get("reach", 8.0)
        self.tracks = {}; self.lit = {}; self.hazards = []
        self.push_est, self.push_meas = 2.0, None
        self.felt = None; self.last_hit_t = -9.0; self.prev_life = None; self.home = None
        self.why, self.stance = "", ""
        self.backoff_until = -9.0; self.max_hit = 10.0; self.outrun = 0

    # ---- senses ---------------------------------------------------------------------------------------------------------
    def sense(self, o):
        t, pos = o.t, o.pos
        if self.home is None: self.home = pos; self.prev_life = o.life
        for d in range(-12, 13): self.lit[round(pos + d)] = o.lit(d)
        if o.hazards:                                                                    # what I see now replaces what overlaps it; the rest is remembered
            new = [(pos + a, pos + b, k) for a, b, k in o.hazards]
            self.hazards = new + [h for h in self.hazards if not any(h[0] <= n[1] and n[0] <= h[1] for n in new)]
        for fid, dx, y, name in o.seen:
            x = pos + dx
            tr = self.tracks.setdefault(fid, dict(hist=[], name="unknown", hostile=False, shooter=False, approach=0.0, calm=0.0, vmax=0.0, id=fid))
            if name != "unknown": tr["name"] = name
            tr["hist"] = [h for h in tr["hist"] if t - h[0] < .6] + [(t, x, y)]
            tr.update(x=x, y=y, t=t)
        for k in [k for k, tr in self.tracks.items() if t - tr["t"] > 5.0]: del self.tracks[k]
        for tr in self.tracks.values():
            h = tr["hist"]
            if len(h) >= 2 and h[-1][0] - h[0][0] >= .15:
                span = h[-1][0] - h[0][0]; tr["vx"] = (h[-1][1] - h[0][1]) / span; tr["vy"] = (h[-1][2] - h[0][2]) / span
            else: tr["vx"] = tr.get("vx", 0.0) if t - tr["t"] < .3 else 0.0; tr["vy"] = 0.0
            if t - tr["t"] > .1:                                            # unseen: it went on as it was going (for a second at most)
                tr["x"] = tr["hist"][-1][1] + tr["vx"] * min(t - tr["t"], 1.0)
            tr["d"] = abs(tr["x"] - pos); tr["side"] = sgn(tr["x"] - pos)
            tr["closing"] = -tr["vx"] * tr["side"]
            if t - tr["t"] < .1:
                tr["approach"] = tr["approach"] + .05 if tr["closing"] > .4 else max(0.0, tr["approach"] - .02)
                tr["calm"] = tr["calm"] + .05 if abs(tr["vx"]) < .3 else 0.0
            tr["vmax"] = max(tr["vmax"] * .995, tr["closing"])
            if tr["name"] in KNOWN_HARMLESS and not tr.get("hurt_me"): tr["hostile"] = False
            elif tr["approach"] > .4 or tr["shooter"] or tr.get("hurt_me"): tr["hostile"] = True
        # shots: who threw them
        for dx, y, vx in o.shots:
            if sgn(vx) == -sgn(dx):
                src = [tr for tr in self.tracks.values() if tr["side"] == sgn(dx) and tr["d"] >= abs(dx) - 1.0]
                if src:
                    s = min(src, key=lambda tr: tr["d"]); s["shooter"] = True; s["hostile"] = True
                    born = t - max(0.0, (s["d"] - abs(dx))) / max(abs(vx), .1)              # when it let go
                    if not s.get("shots") or born - s["shots"][-1] > .5: s.setdefault("shots", []).append(born)
                else: self.felt = dict(t=t, side=sgn(dx), pos=pos, ranged=True)
        # harm
        if o.hit:
            if self.stance == "back off" and t - self.last_hit_t < 1.5: self.outrun += 1         # hit again while backing off: it is faster than me
            self.last_hit_t = t; k = o.knock; self.max_hit = max(self.max_hit, self.prev_life - o.life)
            on_lava = any(a - .5 <= pos <= b + .5 for a, b, _ in self.hazards)
            near = [tr for tr in self.tracks.values() if t - tr["t"] < .6 and tr["d"] < 2.6]
            if k == 0 or (k is None and on_lava and not near): pass                       # the ground burns
            elif near:
                n = min(near, key=lambda tr: tr["d"]); n["hurt_me"] = n.get("hurt_me", 0) + 1; n["hostile"] = True; self.felt = None
            else:
                shooter = [tr for tr in self.tracks.values() if tr["shooter"] and t - tr["t"] < 3.0 and (k is None or tr["side"] == -k)]
                if len(shooter) == 1:
                    s = shooter[0]; born = t - s["d"] / 15.0
                    if not s.get("shots") or born - s["shots"][-1] > .5: s.setdefault("shots", []).append(born)
                if not shooter:
                    side = -k if k else (self.felt or {}).get("side")
                    self.felt = dict(t=t, side=side, pos=pos, ranged=False)
            if k: self.push_meas = (t, pos, k)
        if self.push_meas and t - self.push_meas[0] >= .3:
            disp = abs(pos - self.push_meas[1])
            if .5 < disp < 5: self.push_est = .6 * self.push_est + .4 * disp
            self.push_meas = None
        if self.felt and any(tr["hostile"] and t - tr["t"] < .2 and tr["d"] < 5 for tr in self.tracks.values()): self.felt = None   # it showed itself
        if self.felt and t - self.felt["t"] > 2.5: self.felt = None
        if self.felt is None and t - self.last_hit_t > 4: self.outrun = 0
        self.prev_life = o.life

    # ---- helpers --------------------------------------------------------------------------------------------------------
    def lit_at(self, x): return self.lit.get(round(x), False)

    def margin(self, p, side):
        for d in range(0, 13):
            if not self.lit_at(p + side * d): return d
        return 13

    def on_lava(self, a, b, pad=.5):
        """Does the way from a to b touch ground that hurts (lava, a drop)?"""
        lo, hi = min(a, b), max(a, b)
        return any(not (hi < h0 - pad or lo > h1 + pad) for h0, h1, _ in self.hazards)

    def threats(self, o):
        t = o.t; out = []
        for tr in self.tracks.values():
            if not tr["hostile"] or t - tr["t"] > 2.5: continue
            v = max(tr["closing"], .6 * tr["vmax"])
            tr["ttc"] = max(0.0, tr["d"] - 1.0) / v if v > .1 else 99.0
            out.append(tr)
        return out

    # ---- where to stand -------------------------------------------------------------------------------------------------
    def place(self, o, th, active):
        pos = o.pos; need = min(5.0, self.reach + 2.0)
        ground = [tr for tr in th if tr["y"] < 1.0 and tr["d"] > .8]
        best, bs = pos, -1e9
        for k in range(-8, 9):
            p = pos + k * .5
            if k and abs(p - pos) > o.walls[sgn(p - pos)] - .6: continue                                          # not through a wall
            if any((tr["x"] - pos) * (p - pos) > 0 and abs(p - pos) > tr["d"] - .8 for tr in ground): continue     # not through a foe
            s = -.3 * abs(p - pos)
            if self.on_lava(pos, p): s -= 100
            if not self.lit_at(p) and active is None and any(abs(tr["x"] - p) < 6 for tr in th): s -= 3          # fighting where I cannot see
            sides = {}
            for tr in th:
                dp = abs(tr["x"] - p); sd = sgn(tr["x"] - p); soon = tr["ttc"] < 5 or dp < 8
                land = p - sd * (self.push_est + .6)
                if self.on_lava(p, land, .3): s -= 40 if soon else 10
                if any(o2 is not tr and abs(o2["x"] - land) < 1.2 for o2 in th): s -= 6
                m = self.margin(p, sd)
                if m < need and soon and tr is not active: s -= (need - m) * 1.2
                if dp < 1.0 and not tr is active: s -= 3
                v = max(tr["closing"], .6 * tr["vmax"], .3)
                sides.setdefault(sd, []).append(max(0.0, dp - 1.0) / v)
                if self.ranged and dp < 6 and not tr["shooter"]: s -= (6 - dp) * .8
            if len(sides) == 2:
                gap = abs(min(sides[1]) - min(sides[-1])); s -= 5 * math.exp(-gap / 1.5)
            if active is not None:
                want = 8.0 if self.ranged else max(.8, self.reach * .7)
                s -= .8 * abs(abs(active["x"] - p) - want)
            if self.mode == "hold": s -= .5 * max(0.0, abs(p - self.home) - 2.0)
            if self.mode == "pass" and o.goal is not None and not any(tr["ttc"] < 1.5 for tr in th): s += .6 * (p - pos)
            if o.life < 35:                                                  # low: no contact; striking from beyond its reach is still fine
                keep = (self.reach if not self.ranged else 6.0) * .9
                s -= sum(max(0.0, keep - abs(tr["x"] - p)) for tr in th)
            if s > bs: best, bs = p, s
        return best

    # ---- striking -------------------------------------------------------------------------------------------------------
    def aim_at(self, tr, o, move):
        w = self.w; pos, hand = o.pos, o.y + 1.3
        tau = w["use"] * .35
        if self.ranged: tau += tr["d"] / w["speed"]
        px = tr["x"] + tr["vx"] * tau - move * 3.0 * w["use"] * .35
        py = (tr["y"] + tr.get("vy", 0.0) * tau) + (0 if tr["y"] > .9 else .5)
        dx, dy = px - pos, py - hand; face = sgn(dx) if abs(dx) > .05 else tr["side"]
        if w["shape"] == "arc":
            ok = -.3 <= dx * face <= w["reach"] + .4 and -1.8 <= dy <= w["high"]
            return ok, (face * 1.0, -o.y - 4.3)                      # 3 tiles under the floor, even in the air: the pointer must not hide it
        dist = math.hypot(dx, dy)
        ok = dist <= (w["reach"] + .4 if not self.ranged else w["range"] * .8)
        if dist < .3: dx, dy, dist = face * 1.0, 0.0, 1.0
        f = (dist + 2.5) / dist
        return ok, (dx * f, dy * f)

    # ---- the step -------------------------------------------------------------------------------------------------------
    def step(self, o):
        return Act(**self.feet(self.decide(o), o))

    def decide(self, o):
        self.sense(o)
        if o.busy or o.pushed: return {}
        t, pos = o.t, o.pos; th = self.threats(o); act = {"move": 0}
        # 2 dodge
        for dx, y, vx in o.shots:
            if sgn(vx) == -sgn(dx) and o.y <= 0 and y > -.2:
                tta = (abs(dx) - .5) / max(abs(vx), .1)
                if .15 < tta < .5: act["jump"] = True
        for tr in th:
            sh = tr.get("shots", [])
            if len(sh) >= 2 and o.y <= 0 and tr["d"] < 7:
                gaps = sorted(b - a for a, b in zip(sh, sh[1:]) if .6 < b - a < 6)
                if gaps:
                    period = gaps[len(gaps) // 2]; due = sh[-1] + period
                    while due < t - .3: due += period
                    if -.15 < due - t < .3: act["jump"] = True; self.why = f"{tr['name']} shoots every {period:.1f} s: in the air when it does"
        # 3 see first
        lost = [tr for tr in th if t - tr["t"] > .3 and tr["d"] < 7 and not self.lit_at(tr["x"])]
        blind_side = None
        if self.felt and not self.felt["ranged"]: blind_side = self.felt["side"] or 0
        elif lost: blind_side = min(lost, key=lambda tr: tr["d"])["side"]
        if blind_side is not None:
            need = min(5.0, self.reach + 2.0)
            sides = [blind_side] if blind_side else [-1, 1]
            if min(self.margin(pos, s) for s in sides) < need or not self.lit_at(pos):
                close = t - self.last_hit_t < .8 or any(tr["d"] < 2.5 for tr in lost)
                away = -blind_side if blind_side else self.toward_light(pos)
                light_to = self.nearest_light(pos, blind_side)
                if self.outrun and o.torch_n > 0 and not o.pushed:
                    act["use"] = "torch"; self.stance = "light"; self.why = "it catches me when I back off: light here, now"; return act
                if self.outrun and (light_to is None or abs(light_to - pos) > 4):
                    self.stance = "blind fight"; self.why = "it is faster than me and there is no light to reach: strike where it comes from"
                    side = blind_side or (self.felt or {}).get("side") or -sgn(self.home - pos if abs(self.home - pos) > .5 else 1)
                    if o.ready: act["use"] = (side * 3.0, -.3)
                    return act
                if close or t < self.backoff_until:
                    if close: self.backoff_until = t + .6
                    if self.on_lava(pos, pos + away * (self.push_est + 1.5)) or o.walls[away] < 1.0: away = -away if not self.on_lava(pos, pos - away * 2) else 0
                    act["move"] = away; self.stance = "back off"; self.why = "hit by something I cannot see: back off first"
                    return act
                if o.torch_n > 0:
                    act["use"] = "torch"; self.stance = "light"; self.why = "backed off, nothing on me: light the place"
                    return act
                target = self.nearest_light(pos, blind_side)
                if target is not None and abs(target - pos) > .3:
                    act["move"] = sgn(target - pos); self.stance = "to the light"; self.why = f"no torch: go to the light at {target - pos:+.0f} and let it come to me there"
                    return act
                self.stance = "blind fight"; self.why = "no light anywhere near: strike where it came from"
                if o.ready and blind_side: act["use"] = (blind_side * 3.0, -.3)
                return act
        # survival before the goal: low and still being hurt -> get out of reach, strike only what comes
        felt_far = self.felt is not None and self.felt.get("ranged") or (self.felt is not None and not th)
        if o.life < 30 and (th or felt_far) and t - self.last_hit_t < 4:
            near = min(th, key=lambda tr: tr["d"]) if th else dict(side=self.felt["side"] or 1, name="what shoots me")
            away = -near["side"]
            if self.mode == "pass" and o.goal is not None and sgn(o.goal) == away: pass
            if self.on_lava(pos, pos + away * 2.5) or o.walls[away] < 1.0: away = 0
            act["move"] = away; self.stance = "pull out"; self.why = f"life {o.life:.0f}: out of reach of {near['name']}"
            if away and o.walls[away] > 1.0 and self.on_lava(pos, pos + away * 2.5): act["move"] = 0
            if o.ready:
                for tr in th:
                    ok, aim = self.aim_at(tr, o, away)
                    if ok: act["use"] = aim; break
            return act
        # 5 active or passive: going after something costs hits on the way in; only with life to spare
        fit = o.life > max(40.0, 2.5 * self.max_hit)
        active = None
        for tr in sorted(th, key=lambda tr: tr["d"]):
            ranged_threat = tr["shooter"]
            keeps_off = tr["calm"] > 1.0 or (tr["closing"] < .2 and tr["d"] > self.reach + 1 and t - tr["t"] < .3 and tr.get("approach", 0) < .1)
            if self.mode == "pass" and o.goal is not None and (tr["x"] - pos) * sgn(o.goal) < 0: continue     # behind me: leave it
            if fit and (ranged_threat or (self.mode == "hunt" and keeps_off)):
                if not self.ranged or tr["d"] > self.w["range"] * .7: active = tr; break
        if self.felt and self.felt.get("ranged") and not fit and o.walls[-(self.felt["side"] or 1)] > 1.0:
            act["move"] = -(self.felt["side"] or 1); self.stance = "pull out"; self.why = "shot from afar with little life: away from it"; return act
        if self.felt and self.felt.get("ranged") and active is None and fit and (self.mode != "pass" or self.felt["side"] == sgn(o.goal or 1)):
            if self.margin(pos, self.felt["side"]) < 4 and o.torch_n > 0 and not any(tr["ttc"] < 1 for tr in th):
                act["use"] = "torch"; self.why = "shot from the dark: light toward it"; self.stance = "light"; return act
            act["move"] = self.felt["side"]; self.stance = "active"; self.why = "shot from beyond what I see: go to it"
            return act
        # 4 where to stand
        if active is not None and not self.ranged and active["d"] > self.reach + .3:
            sd = active["side"]
            if (t - active["t"] > .3 or not self.lit_at(active["x"] + sd)) and self.margin(pos, sd) < min(5.0, active["d"] + 1) \
                    and o.torch_n > 0 and not act.get("jump"):
                act["use"] = "torch"; self.stance = "active"; self.why = f"going after {active['name']}: light the way"; return act
            if t - active["t"] > .5:                                            # lost from sight: go where it was, not where I think it stands
                act["move"] = sd; self.stance = "active"; self.why = f"going after {active['name']}, last seen {active['x'] - pos:+.1f}"; return act
        p = self.place(o, th, active)
        if self.mode == "pass" and o.goal is not None and abs(p - pos) > .25 and sgn(p - pos) == sgn(o.goal) \
                and self.margin(pos, sgn(o.goal)) < 3 and o.torch_n > 0 and not any(tr["ttc"] < 2 for tr in th) and not act.get("jump"):
            act["use"] = "torch"; self.stance = "free"; self.why = "on to the goal: light the way ahead"; return act
        if abs(p - pos) > .25: act["move"] = sgn(p - pos)
        elif self.mode == "pass" and not th and o.goal: act["move"] = sgn(o.goal)
        self.stance = "active" if active is not None else "passive" if th else "free"
        if not th and self.mode != "pass" and not self.lit_at(pos) and o.torch_n > 0 and not act.get("jump"):
            act["use"] = "torch"; self.why = "nothing seen, standing in the dark: light it first"; return act
        # 6 strike
        if o.ready:
            for tr in sorted(th, key=lambda tr: tr["ttc"]):
                if t - tr["t"] > .8: continue
                ok, aim = self.aim_at(tr, o, act["move"])
                if ok: act["use"] = aim; break
        tgt = active or (min(th, key=lambda tr: tr["ttc"]) if th else None)
        self.why = (f"{self.stance}: {tgt['name']} at {tgt['x'] - pos:+.1f}, closing {tgt['closing']:+.1f}, stand {p - pos:+.1f}" if tgt else
                    "nothing to fight" + (": on to the goal" if self.mode == "pass" else ""))
        return act

    def feet(self, act, o):
        """Walking over ground that hurts: jump a strip I can clear (a jump carries me about 3 tiles), never step onto a wider one."""
        d = act.get("move", 0)
        if not d or not self.hazards or o.y > 0: return act
        pos = o.pos
        if any(h0 - .3 <= pos <= h1 + .3 for h0, h1, _ in self.hazards): return act    # already on it: get off, do not stop
        for h0, h1, _ in self.hazards:
            ahead = ((h0 if d > 0 else h1) - pos) * d; width = h1 - h0
            if 0 < ahead < .5:                                                       # take off at the edge: a jump carries 3.3 tiles
                land = pos + d * 3.3                                                 # ...and must come down on safe ground
                if width + ahead < 3.0 and not self.on_lava(land, land, 0): act["jump"] = True
                else: act["move"] = 0
                break
        return act

    def toward_light(self, pos):
        l = self.nearest_light(pos, None)
        return sgn(l - pos) if l is not None else sgn(self.home - pos) if abs(self.home - pos) > .5 else -1

    def nearest_light(self, pos, threat_side):
        """The nearest lit tile, preferring the side away from the threat, and a spot 2 tiles inside the light."""
        best, bd = None, 1e9
        for x, l in self.lit.items():
            if not l: continue
            d = abs(x - pos) + (6 if threat_side and sgn(x - pos) == threat_side else 0)
            if self.on_lava(pos, x): continue
            if d < bd: best, bd = x, d
        if best is None: return None
        side = sgn(best - pos) if abs(best - pos) > .5 else -(threat_side or 1)
        for k in range(0, 5):                                       # step deeper into the light, away from the dark edge
            if not self.lit_at(best + side * (k + 1)): break
        else: k = 4
        return best + side * min(k, 2)


class Naive:
    """What I had: go at the nearest thing I see and swing when it is in reach, aiming at it; hit in the dark: swing back."""
    def __init__(self, weapon, mode):
        self.w, self.mode = weapon, mode; self.why = ""; self.felt_side = None; self.felt_t = -9

    def step(self, o):
        return Act(**self.decide(o))

    def decide(self, o):
        act = {"move": 0}; pos = o.pos
        if o.busy or o.pushed: return act
        seen = sorted(o.seen, key=lambda f: abs(f[1]))
        reach = self.w.get("reach", self.w.get("range", 8) * .6)
        if o.hit and o.knock: self.felt_side, self.felt_t = -o.knock, o.t
        if seen:
            fid, dx, y, name = seen[0]
            if self.mode == "hunt" and abs(dx) > reach * .8: act["move"] = sgn(dx)
            if abs(dx) <= reach + .5 and o.ready: act["use"] = (dx, y + (0 if y > .9 else .5) - o.y - 1.3)
            self.why = f"go at {name} {dx:+.1f}"
        elif self.felt_side and o.t - self.felt_t < 2 and o.ready:
            act["use"] = (self.felt_side * 2.0, 0.0); self.why = "hit unseen: swing back"
        if self.mode == "pass" and o.goal and not (seen and abs(seen[0][1]) < reach + 1): act["move"] = 1
        return act
