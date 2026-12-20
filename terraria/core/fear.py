"""core/fear.py   Fear of the unknown: a number from NOT KNOWING, with no list of threats, so it holds for attackers never met.

Why (20 Dec, deaths 70-71, runs/live_check_2026-12-20.md): I entered at night and never looked round, a dig held the pick 34 s and
mined nothing and was simply run again, a zombie hit me three times unseen, and I did not know I had died. The user: "the biggest
problem is information", "how do you program fear from unknown into the system?", and, correcting fear = chance x damage of a named
threat: "fear for the unknown". So nothing here names a creature. Fear rises when I do not know, and falls only when I find out.

Every reading fear uses carries value, age and seen/unseen (Reading). "No enemy seen" where I cannot see is unknown, not clear.
Fear is fed each look (State, the Intent just sent, the clock) and gives a number 0..1 and its parts, each with reasons in words:
  unseen    share of the space within 12 tiles I do not see: land tiles the reader marks dark or did not read, and at night the
            space beyond my own light, where a thing would not be shown. Nearer counts more. An old ground reading counts as unseen.
  surprise  before each act an expectation is registered (walk -> x advances; pick held -> I sink; nothing near -> life holds;
            a light -> I see more; a thing -> I see it before it is on me). A failed one raises fear AT ONCE. It falls on evidence
            (the same expectation coming true, or the unknown looked at), and only slowly with quiet time.
  novelty   ground never visited this session, things seen too briefly to know, a verb with no success here today (`proven`).
  self      age of my life reading and of my ground reading; live also "recorder not running".
Combined as a noisy OR: fear = 1 - prod(1 - weight x part). No threat model, no enemy table.

What fear does (agent.walk, the chooser `go` below, live.py):
  each verb tolerates a fear (TOLERATE); above it the chooser picks the information act that should lower fear most per second
  (INFO, a table like means.MEANS; light is one row, done through means.py); my top speed follows fear (`top_speed`);
  `safe_to_stop` lets a run end only when fear is low, else "NOT SAFE TO LEAVE" with the reasons.
It must not paralyse ("a ship isn't built to stay in the harbour"): at most INFO_MAX information acts in a row that do not lower
fear, then the verb goes on, slowed. Their seconds are counted (`info_seconds`) so the cost of fear stands beside what it saves.

    fear.py selftest        plain asserts (unknown is not clear, a failed expectation, evidence, quiet time, safe_to_stop)
"""
import json, math, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "limbs")); sys.path.insert(0, HERE)
from world import Intent, EMPTY, SOLID, PLATFORM, WATER, DARK, WHIP, TORCH, PICK
import means

# ---------------------------------------------------------------- every constant, in one place. (measured) or (guess)
C = dict(
    near=12,              # (task) tiles around me that count for 'unseen'
    things_dark=3.5,      # (measured in the practice world only: overworld hard night) tiles within which a thing shows with no light
    things_light=8.0,     # (guess) tiles a light at brightness 1.0 shows a thing at night (the sim's torch reaches ~24; live I saw ~4-8)
    grid_old=1.0,         # (measured: live reader answers ~2/s) a ground reading older than this starts to count as unseen
    grid_gone=3.0,        # (guess) seconds after which an old ground reading counts as wholly unseen
    life_old=.6,          # (guess) seconds without a life reading before it counts as unknown; fully unknown at +2.5 s
    w_unseen=.7,  w_surprise=.85, w_novel=.35, w_self=.8,      # (guess) weights of the parts in the noisy OR
    jump=.6,              # (guess) a failed expectation adds this to its kind's surprise at once
    evidence=.5,          # (guess) the same kind of expectation coming true multiplies its surprise by this
    looked=.75,           # (guess) each second the near space is mostly seen (unseen < looked_at), surprise x this
    looked_at=.3,         # (guess) 'mostly seen'
    quiet=.012,           # (guess) surprise falls by this a second with quiet time alone: 1.0 -> 0 in ~80 s
    walk_by=1.5,          # (guess; walk() jumps a bump after .25 s) walk key held: x advances .8 tile within this
    dig_by=2.5,           # (task) pick held: I sink .7 tile (or an item) within this
    light_by=2.0,         # (means.CHECK_SECONDS) a light switched on: unseen falls .08 within this
    hit_life=4.0,         # (measured: practice hits 6-18, live 13-15) life fall that is a hit
    hit_near=6.0,         # (guess) a hit with no thing seen within this many tiles is unexplained
    came=4.0,             # (guess) a thing first seen this near: it came unseen
    cell=4,               # (guess) ground cells of 4 x 4 tiles for 'visited'
    remember=5.0,         # (guess) seconds a thing out of sight is still the same thing when it shows again near its last place
    known_after=1.5,      # (guess) seconds a thing must be seen before it is no longer new
    vmax=11.0, vmin=2.5,  sight_cap=.6, cap_from=.5,      # (guess) all unseen near me: top speed 40 % of a run; no cap while under half is unseen (a cap broke the run-up of pit jumps: trial 20 Dec)  # (measured: run speed 11 tiles/s) top speed at fear 0; the least top speed
    low=.35,              # (guess) fear under this: a place to step back to, and safe to stop
    info_max=3,           # (guess) information acts in a row that do not lower fear by .03, then the verb goes on anyway
    useful=.03,           # (guess) an information act whose last two results lowered fear by less than this is not chosen again
    brave=10.0,           # (guess) seconds a verb that went on afraid is not stopped by fear again (it is still slowed)
)
TOLERATE = {               # (guess) the fear a verb tolerates. Commitments need it low; information acts work at any fear
    "walk": .62, "cross": .45, "dig": .45, "bag": .3, "jump into unseen": .4,
    "hide": .45, "chop": .55, "fight": .85,          # the old day.py scripts through live.py: digging in commits like a long dig; a fight is itself the answer to a threat
    "stop and sense": 1.0, "light": 1.0, "look both ways": 1.0, "step back": 1.0, "wait": 1.0,
}
# information acts: what each is expected to lower (share of that part), and its time (guess). Light is one row (via means.py).
INFO = [
    dict(name="stop and sense", seconds=.6, lowers=dict(self=.9, surprise=.15), needs=None),
    dict(name="light", seconds=.8, lowers=dict(unseen=.6, surprise=.2), needs="a means for 'enemies near' (means.choose)"),
    dict(name="look both ways", seconds=1.2, lowers=dict(unseen=.25, surprise=.2, self=.5), needs="a hand light"),
    dict(name="step back", seconds=3.0, lowers=dict(novelty=.6, surprise=.3, unseen=.2), needs="a place where fear was low"),
    dict(name="wait", seconds=.5, lowers=dict(self=.6), needs=None),
]
PROVEN = os.path.join(HERE, "runs", "proven_today.json")


class Reading:
    """A value with its age and whether it was seen at all. Never read without its age."""
    def __init__(self): self.value, self.t, self.seen = None, None, False

    def put(self, v, t): self.value, self.t, self.seen = v, t, True

    def age(self, now): return math.inf if self.t is None else now - self.t


def disk(r):
    """Offsets within r tiles around my middle (1 row over my feet) and their weights: nearer counts more."""
    o = [(dc, dr) for dc in range(-r, r + 1) for dr in range(-r, r + 1) if dc * dc + dr * dr <= r * r]
    w = np.array([1.0 - math.hypot(dc, dr) / (r + 1) for dc, dr in o]); return np.array(o), w


class Fear:
    def __init__(self, live=False, proven=None, recorder=None):
        self.live, self.recorder = live, recorder
        self.life, self.ground = Reading(), Reading(); self.grid = None; self.at = (0, 0)
        self.offs, self.wts = disk(C["near"])
        self.surprise = {}                  # kind -> 0..1
        self.why = {}                       # kind -> words of the last failure
        self.pending = []                   # expectations: dict(kind, by, test, words)
        self.visited = set(); self.things = []      # things: [x, y, first seen, last seen]
        self.proven = dict(proven or {}); self.verb = None
        self.lamps = []                     # lights I placed: (x, y, brightness)
        self.hand_light = 0.0               # brightness of a light on me now (a held torch 1.0; set from the slot and the walk's lamp)
        self.life_seen = None; self.drop = 0; self.t = None; self.last = None
        self.value = 0.0; self.parts = {}; self.log = []; self.safe_at = None; self.info_seconds = 0.0; self.raised = []; self.brave_till = -1.0; self.went_afraid = 0; self.measured = {}

    # ---- readings
    def feed(self, s, intent=None, now=None, verb=None):
        now = s.t if now is None else now; dt = 0.0 if self.t is None else max(0.0, now - self.t); self.t = now
        if verb: self.verb = verb
        if getattr(s, "life_known", True) and s.life > 0: self.life.put(s.life, now)
        if s.grid is not None: self.grid, self.at = s.grid, s.at; self.ground.put(True, now)
        hold_torch = s.slot == TORCH and getattr(s, "torches", 1) > 0
        light = max(1.0 if hold_torch else 0.0, self.hand_light)
        # --- what I see near me
        unseen, uwhy = self.unseen(s, now, light)
        # --- things: new ones, and ones that came unseen
        foes = list(s.foes); keep = []
        for fx, fy, *_ in foes:
            m = next((q for q in self.things if abs(q[0] - fx) < 3 and abs(q[1] - fy) < 3), None)
            if m is None:
                m = [fx, fy, now, now]
                if math.hypot(fx - s.x, fy - s.y) < C["came"] and self.last is not None: self.fail("came unseen", f"a thing first seen {math.hypot(fx - s.x, fy - s.y):.1f} tiles from me")
            m[0], m[1], m[3] = fx, fy, now; keep.append(m)
        self.things = keep + [q for q in self.things if not any(q is k for k in keep) and now - q[3] < C["remember"]]
        near_thing = min((math.hypot(fx - s.x, fy - s.y) for fx, fy, *_ in foes), default=99)
        # --- life holds when nothing is near (no list of what could hurt me: only that it fell and I saw no cause)
        if self.life_seen is not None and getattr(s, "life_known", True) and 0 < s.life <= self.life_seen - C["hit_life"]: self.drop += 1
        else: self.drop = 0
        if self.drop == 2:                                                         # two looks agree: one odd look is the reader
            if near_thing > C["hit_near"]: self.fail("unexplained hit", f"life {self.life_seen:.0f} -> {s.life:.0f} and nothing seen within {C['hit_near']:.0f} tiles")
            # a hit by a thing I saw near is not unknown: no surprise (fear of the unknown, not of the known; the verbs fight it)
        if getattr(s, "life_known", True) and s.life > 0 and self.drop != 1: self.life_seen = s.life
        if s.life <= 0 and getattr(s, "life_known", True) and self.surprise.get("life gone", 0) < .9: self.fail("life gone", "life reads 0: dead, or the hearts misread")
        # --- expectations from the act just sent
        if intent is not None: self.expect_from(s, intent, now)
        self.settle(s, now)
        # --- evidence lowers surprise; quiet time lowers it slowly
        for k in list(self.surprise):
            v = self.surprise[k]
            if unseen < C["looked_at"] and k not in ("life gone",): v *= C["looked"] ** dt
            if k == "unexplained hit" and near_thing < C["hit_near"]: v *= C["evidence"] ** dt       # the cause is seen now
            v = max(0.0, v - C["quiet"] * dt); self.surprise[k] = v
        sur = 1 - np.prod([1 - v for v in self.surprise.values()]) if self.surprise else 0.0
        # --- novelty
        cell = (int(s.x // C["cell"]), int(s.y // C["cell"])); new_ground = cell not in self.visited; self.visited.add(cell)
        fresh = sum(1 for q in self.things if now - q[2] < C["known_after"] and now - q[3] < .5 and math.hypot(q[0] - s.x, q[1] - s.y) < 10)
        untried = self.verb in TOLERATE and TOLERATE[self.verb] < 1 and not self.proven.get(self.verb)
        nothing = not any(self.proven.values())                                    # nothing at all proven here today
        nov = 1 - (1 - (.6 if new_ground else 0)) * (1 - min(1.0, .5 * fresh)) * (1 - (.7 if untried else 0)) * (1 - (.5 if nothing else 0))
        # --- my own state
        la = self.life.age(now); ga = self.ground.age(now)
        me = max(min(1.0, max(0.0, la - C["life_old"]) / 2.5), min(1.0, max(0.0, ga - C["grid_old"]) / (C["grid_gone"] - C["grid_old"])), .5 if self.live and self.recorder is False else 0.0)
        self.parts = dict(
            unseen=(unseen, uwhy),
            surprise=(sur, "; ".join(f"{k} {v:.2f} ({self.why.get(k, '')})" for k, v in self.surprise.items() if v > .02) or "every expectation met"),
            novelty=(nov, ", ".join(w for w, b in (("ground never visited", new_ground), (f"{fresh} thing(s) not yet known", fresh), (f"'{self.verb}' not proven today", untried), ("nothing proven today", nothing)) if b) or "known ground, known things, proven verb"),
            self=(me, f"life reading {la:.1f} s old, ground reading {ga:.1f} s old" + (", recorder NOT running" if self.live and self.recorder is False else "")))
        W = dict(unseen=C["w_unseen"], surprise=C["w_surprise"], novelty=C["w_novel"], self=C["w_self"])
        self.value = float(1 - np.prod([1 - W[k] * p for k, (p, _) in self.parts.items()]))
        if self.value < C["low"]: self.safe_at = (s.x, s.y, now)
        self.last = s; self.log.append((round(now, 2), round(self.value, 3), *(round(p, 3) for p, _ in self.parts.values()))); return self

    def unseen(self, s, now, light):
        """Weighted share of the space near me that I do not see: dark/unread land, or (at night) beyond my light for things."""
        cx, cy = int(math.floor(s.x)), int(round(s.y)) - 1
        land = np.ones(len(self.offs), bool)
        if self.grid is not None:
            g = np.asarray(self.grid); j = cx + self.offs[:, 0] - self.at[0]; i = cy + self.offs[:, 1] - self.at[1]
            ok = (i >= 0) & (i < g.shape[0]) & (j >= 0) & (j < g.shape[1]); land[ok] = g[i[ok], j[ok]] == DARK
        d = np.hypot(self.offs[:, 0], self.offs[:, 1]); things = np.zeros(len(self.offs), bool)
        if getattr(s, "night", False):                                             # at night a thing shows only near or in light
            reach = C["things_dark"] + C["things_light"] * light; see = d < reach
            for lx, ly, b in self.lamps: see |= np.hypot(cx + self.offs[:, 0] - lx, cy + self.offs[:, 1] - ly) < C["things_light"] * b
            things = ~see
        share_land = float((self.wts * land).sum() / self.wts.sum()); share = float((self.wts * (land | things)).sum() / self.wts.sum())
        age = self.ground.age(now); old = min(1.0, max(0.0, age - C["grid_old"]) / (C["grid_gone"] - C["grid_old"]))
        u = share + (1 - share) * old
        return u, f"{share_land:.0%} of the land within {C['near']} unseen" + (f", {share:.0%} with things beyond my light (night, light {light:.1f})" if getattr(s, 'night', False) else "") + (f", ground reading {age:.1f} s old" if old > 0 else "")

    # ---- expectations
    def expect(self, kind, by, test, words):
        if any(e["kind"] == kind for e in self.pending): return
        self.pending.append(dict(kind=kind, by=by, test=test, words=words))

    def expect_from(self, s, i, now):
        x0, y0 = s.x, s.y
        if i.side and not i.use: self.expect("walk", now + C["walk_by"], lambda q: abs(q.x - x0) >= .8, f"walk key held: x to move .8 tile within {C['walk_by']} s")
        else: self.pending = [e for e in self.pending if e["kind"] != "walk"]
        if i.use and (i.slot == PICK or getattr(i, "dig", False)): self.expect("dig", now + C["dig_by"], lambda q: q.y - y0 >= .7 or getattr(q, "picked", False), f"pick held: sink .7 tile or pick up within {C['dig_by']} s")
        elif not i.use: self.pending = [e for e in self.pending if e["kind"] != "dig"]
        if getattr(i, "item", None) or getattr(i, "light", False):
            u0 = self.parts.get("unseen", (1.0, ""))[0]
            self.expect("light", now + C["light_by"], lambda q: self.parts["unseen"][0] <= u0 - .08 or self.parts["unseen"][0] < C["looked_at"], "a light switched on: see more within 2 s")

    def settle(self, s, now):
        for e in self.pending[:]:
            if e["test"](s): self.pending.remove(e); self.ok(e["kind"])
            elif now > e["by"]: self.pending.remove(e); self.fail(e["kind"], e["words"] + ": it did not happen")

    def fail(self, kind, words):
        self.surprise[kind] = min(1.0, self.surprise.get(kind, 0.0) + C["jump"]); self.why[kind] = words
        self.raised.append((round(self.t or 0, 2), kind, words))

    def ok(self, kind):
        if kind in self.surprise: self.surprise[kind] *= C["evidence"]
        if self.verb and kind in ("walk", "dig"): self.proven[kind] = self.proven.get(kind, 0) + 1

    def succeed(self, verb):
        """A verb reached what it meant: proven here today."""
        self.proven[verb] = self.proven.get(verb, 0) + 1

    # ---- what fear allows
    def allows(self, verb): return self.value <= TOLERATE.get(verb, .5)

    def top_speed(self):
        """Capped by sight: what I do not see near me, not by surprise (slowing for a surprise on open ground only lets things catch me)."""
        u = self.parts.get("unseen", (0, ""))[0]; return max(C["vmin"], C["vmax"] * (1 - C["sight_cap"] * max(0.0, u - C["cap_from"]) / (1 - C["cap_from"])))

    def reasons(self, most=4):
        return [f"{k} {p:.2f}: {w}" for k, (p, w) in sorted(self.parts.items(), key=lambda q: -q[1][0]) if p > .05][:most]

    def safe_to_stop(self):
        """May a run end here? Only with fear low and nothing unexplained left."""
        bad = [k for k, v in self.surprise.items() if v > .2]
        if self.value < C["low"] and not bad: return True, []
        return False, [f"fear {self.value:.2f}"] + self.reasons() + [f"unexplained: {k}" for k in bad]

    def choose_info(self, owned=(), s=None, tried=()):
        """-> the information act that should lower fear most per second, with its expected drop. owned: means.py names."""
        W = dict(unseen=C["w_unseen"], surprise=C["w_surprise"], novelty=C["w_novel"], self=C["w_self"]); best = None
        for a in INFO:
            if tried.count(a["name"]) >= 2: continue
            done = self.measured.get(a["name"], [])
            if done and max(done[-2:]) < C["useful"]: continue                     # measured here: it did not lower fear. Looking that gave nothing is not repeated
            if a["name"] == "light" and means.choose("enemies near", list(owned), dict(moving=False))[0] != "use": continue
            if a["name"] == "look both ways" and not any(means.row(o) and means.row(o)["kind"] in (means.HAND, means.WORN) for o in owned): continue
            if a["name"] == "step back" and (self.safe_at is None or s is None or abs(self.safe_at[0] - s.x) < 1.5 or abs(self.safe_at[0] - s.x) > 30): continue
            gain = sum(W[k] * self.parts.get(k, (0, ""))[0] * sh for k, sh in a["lowers"].items())
            if done: gain = min(gain, sum(done[-3:]) / len(done[-3:]))                 # what it did here, not what the table hopes
            secs = a["seconds"] if a["name"] != "step back" else max(1.0, abs(self.safe_at[0] - s.x) / 5)
            if best is None or gain / secs > best[1] / best[2]: best = (a["name"], gain, secs)
        return best


# ---------------------------------------------------------------- the io: every look of every verb feeds fear
class FearIO:
    def __init__(self, io, fear): self.io, self.fear, self.i = io, fear, None

    def sense(self):
        s = self.io.sense(); self.fear.feed(s, self.i); return s

    def act(self, i): self.i = i; self.io.act(i)

    def __getattr__(self, k): return getattr(self.io, k)


# ---------------------------------------------------------------- information acts: verbs like agent's (generators of Intents)
def _strike(s, i):
    """A thing in reach that comes at me or shows a bar: strike it (the walker's own evidence rule, agent.evidence)."""
    import agent
    for k, f in enumerate(s.foes):
        if abs(f[0] - s.x) < agent.REACH + .8 and abs(f[1] - s.y) < 3 and agent.evidence(s, k, False, []):
            if s.slot == WHIP: i.use = True; i.aim = (9.0 if f[0] >= s.x else -9.0, -1.0)
            i.slot = WHIP; return True
    return False


def hold_still(secs, slot=WHIP):
    s = yield Intent(slot=slot); t0 = s.t
    while s.t - t0 < secs:
        if s.life <= 0: return False, "dead"
        i = Intent(slot=slot); _strike(s, i); s = yield i
    return True, "sensed"


def light_act(fear, owned, side=1, lamp=None):
    """Light through means.py: a light I carry is switched on for the verbs to come (lamp.owned); standing, a torch is placed."""
    s = yield Intent(slot=WHIP)
    what, r = means.choose("enemies near", list(owned), dict(moving=False))
    if what != "use": return False, what
    if lamp is not None and r["kind"] in (means.HAND, means.WORN) and r["name"] not in lamp.owned: lamp.owned.append(r["name"])
    if r["kind"] == means.WORN: i = Intent(slot=WHIP); i.item = r["name"]; i.light = True; s = yield i; fear.hand_light = r["light"]; return True, "worn"
    t0 = s.t; n0 = getattr(s, "torches", 0)                                         # a torch: in hand (the reader sees by it), and one placed at my feet
    while s.t - t0 < 1.2:
        i = Intent(slot=TORCH); i.light = True
        if s.slot == TORCH: i.use = True; i.aim = (.6 * side, -.5)
        s = yield i
        if getattr(s, "torches", 0) < n0: fear.lamps.append((s.x, s.y - 1, 1.0)); return True, "placed"
    return s.slot == TORCH, "in hand" if s.slot == TORCH else "no light"


def look_both(side=1):
    s = yield Intent(slot=TORCH); t0 = s.t
    while s.t - t0 < 1.2:
        k = s.t - t0; i = Intent(slot=TORCH, side=(-side if .3 < k < .4 else side if .8 < k < .9 else 0))
        if _strike(s, i): i.side = 0
        s = yield i
    return True, "looked"


def step_back(to_x, budget=5.0):
    s = yield Intent(slot=WHIP); t0 = s.t; last = s.x; still = 0.0; up = -1.0
    while abs(s.x - to_x) > 1.0:
        if s.life <= 0: return False, "dead"
        if s.t - t0 > budget: return False, "over budget"
        i = Intent(slot=WHIP, side=1 if to_x > s.x else -1)
        if _strike(s, i): i.side = 0
        still = still + .05 if abs(s.x - last) < .03 else 0.0; last = s.x
        if still > .25: up = s.t + .4; still = 0.0
        i.up = s.t < up; s = yield i
    return True, "back"


def info_verb(name, fear, owned, s, side, lamp=None):
    if name == "stop and sense": return hold_still(.6)
    if name == "wait": return hold_still(.5, slot=WHIP)
    if name == "light": return light_act(fear, owned, side, lamp)
    if name == "look both ways": return look_both(side)
    if name == "step back": return step_back(fear.safe_at[0])
    raise ValueError(name)


def go(run, fear, verb, meant, make, owned=(), side=1, lamp=None, most=12):
    """The chooser over one verb: while fear is over what the verb tolerates, the best information act; then the verb.
    A verb that ends 'afraid' comes back here. At most info_max acts in a row that do not lower fear: then the verb goes anyway
    (slowed by fear). -> the verb's last row, and the rows of the information acts."""
    infos = []; row = None; useless = 0
    for _ in range(most):
        s = fear.last if fear.last is not None else run.io.sense(); fear.verb = verb; tried = []      # no extra look: a look takes the world's dice too (fear on and off would see different worlds)
        while not fear.allows(verb) and useless < C["info_max"]:
            pick = fear.choose_info(owned, s, tried)
            if pick is None: break
            before = fear.value; tried.append(pick[0])
            r = run.do(pick[0], f"fear {before:.2f} down ({verb})", info_verb(pick[0], fear, owned, s, side, lamp)); infos.append(r); fear.info_seconds += r.seconds
            if r.got == "dead": return r, infos
            fear.measured.setdefault(pick[0], []).append(before - fear.value)
            useless = useless + 1 if fear.value > before - C["useful"] else 0; s = fear.last
        if not fear.allows(verb):                                                  # looking did not help: go anyway, slowed, and do not stop again for a while
            fear.brave_till = s.t + C["brave"]; fear.went_afraid += 1; useless = 0
        row = run.do(verb, meant, make())
        if row.hit: fear.succeed(verb)
        if row.got != "afraid": break
    return row, infos


# ---------------------------------------------------------------- persistence of 'proven here today' (live)
def load_proven():
    try:
        d = json.load(open(PROVEN)); return d.get(time.strftime("%Y-%m-%d"), {})
    except Exception:
        return {}


def save_proven(p):
    try: d = json.load(open(PROVEN))
    except Exception: d = {}
    d[time.strftime("%Y-%m-%d")] = p; json.dump(d, open(PROVEN, "w"), indent=1)


def words(f):
    return f"fear {f.value:.2f} (" + ", ".join(f"{k} {p:.2f}" for k, (p, _) in f.parts.items()) + ")\n" + "\n".join("  " + r for r in f.reasons())


# ---------------------------------------------------------------- the film replay (fear_film.py)
def replay_film(npz, keylog, every=1):
    """Fear over today's live film, fed the live senses' States and the keys of the log as the Intent just sent."""
    from world import State
    z = np.load(npz); L = z["look"]; G = z["grid"]; at = z["at"]; gi = list(z["gi"]); foes = json.loads(str(z["foes"]))
    rows = [json.loads(l) for l in open(keylog)]; kt = np.array([r["t"] for r in rows])
    f = Fear(live=True, recorder=True); gpos = {int(k): n for n, k in enumerate(gi)}; out = []
    red = L[:, 10]; full = float(np.percentile(red[red > 14], 90)) if (red > 14).any() else 1.0      # full life: the red count of the hearts, unhurt (the 90th percentile)
    print(f"hearts: full = {full:.0f} red points (the live heart reader's count on this 1280 x 720 film)")
    for n, (t, x, y, vx, vy, life, known, nf, night, ft, rd) in enumerate(L):
        life = min(1.0, rd / full) * 100 if rd > 14 else 0.0
        if rd <= 14 and n and out and out[-1][6] > 0: life = out[-1][6]; known = 0            # hearts hidden (menu, map): live.Live keeps the last life, unknown
        j = int(np.clip(np.searchsorted(kt, t, "right") - 1, 0, len(kt) - 1)); k = rows[j]["keys"]; mx, my = rows[j]["mouse"]
        i = Intent(side=("right" in k) - ("left" in k), use="use" in k, slot=WHIP)
        if i.use and not i.side and abs(mx) < .1 and abs(my) < .1:
            i.dig = True                                                           # the key log has no slot: use held at my own feet with no walk = the pick (day.py hide)
        s = State(t=t, x=x, y=y, vx=vx, vy=vy, life=life, full=100, slot=WHIP, foes=[(x + a, y + b, 0, 0) for a, b in foes[n]])
        s.life_known = bool(known); s.night = bool(night)
        if n in gpos: s.grid, s.at = G[gpos[n]], tuple(at[gpos[n]])
        f.feed(s, i, verb="dig" if getattr(i, "dig", False) else "walk" if i.side else "stop and sense")
        out.append((t, f.value, *(p for p, _ in f.parts.values()), life, nf, "dig" if getattr(i, "dig", False) else "+".join(k) or "-"))
    print("fear over claude_01 (live 20 Dec), every look summarised per 5 s; parts: unseen surprise novelty self")
    print(f"{'t s':>6} {'fear':>5} {'max':>5}  {'uns':>4} {'sur':>4} {'nov':>4} {'self':>4}  {'life':>4} things  keys")
    for a in range(0, int(out[-1][0]) + 1, 5):
        w = [q for q in out if a <= q[0] < a + 5]
        if not w: continue
        m = lambda c: np.mean([q[c] for q in w]); keys = sorted({q[-1] for q in w} - {"-"})
        print(f"{a:>6} {m(1):>5.2f} {max(q[1] for q in w):>5.2f}  {m(2):>4.2f} {m(3):>4.2f} {m(4):>4.2f} {m(5):>4.2f}  {min(q[6] for q in w):>4.0f} {max(q[7] for q in w):>6}  {','.join(keys)}")
    print("\nfear rose on (failed expectations):")
    for t, kind, w in f.raised: print(f"  {t:>7.1f} s  {kind}: {w}")
    ok, why = f.safe_to_stop(); print("\nend of film:", "safe to stop" if ok else "NOT SAFE TO LEAVE: " + "; ".join(why))
    return out, f


# ---------------------------------------------------------------- selftest
def selftest():
    from world import State
    g_dark = np.full((66, 120), DARK, np.int8); g_lit = np.full((66, 120), EMPTY, np.int8); g_lit[40:] = SOLID
    st = lambda t, **k: State(t=t, x=60.0, y=40.0, life=k.pop("life", 100), full=100, slot=k.pop("slot", WHIP), grid=k.pop("grid", None), at=(0, 0), foes=k.pop("foes", []), **k)
    def night(s, v=True): s.night = v; return s
    # 1. unknown is not clear: no reading, nothing seen -> fear high; the same with the land lit and the day -> low
    f = Fear(proven={"walk": 1}); f.feed(night(st(0.0, grid=g_dark)), None, verb="walk")
    assert f.parts["unseen"][0] > .9 and f.value > TOLERATE["walk"], ("dark, nothing seen: unknown, not clear", words(f))
    d = Fear(proven={"walk": 1})
    for t in np.arange(0, 3, .1): d.feed(night(st(t, grid=g_lit), False), None, verb="walk")
    assert d.parts["unseen"][0] < .1 and d.value < C["low"], ("by day, all seen: low", words(d))
    n = Fear(proven={"walk": 1})
    for t in np.arange(0, 3, .1): n.feed(night(st(t, grid=g_lit)), None, verb="walk")
    assert n.value > d.value + .2, ("night with nothing seen is not clear even when the land reads", n.value, d.value)
    assert not Fear().feed(night(st(0.0)), None).safe_to_stop()[0]
    # 2. a failed expectation raises fear at once: the pick held, I do not sink
    f = Fear(proven={"dig": 1, "walk": 1}); i = Intent(slot=PICK, use=True)
    for t in np.arange(0, 3, .1): f.feed(night(st(t, grid=g_lit), False), i, verb="dig")
    assert f.parts["surprise"][0] > .5 and f.value > TOLERATE["dig"], ("the pick held 3 s and nothing mined", words(f))
    # 3. evidence lowers it: the dig works (I sink), and the unknown looked at
    hi = f.parts["surprise"][0]; y = 40.0
    for t in np.arange(3, 6, .1):
        y += .05; s = night(st(t, grid=g_lit), False); s.y = y; f.feed(s, i, verb="dig")
    assert f.parts["surprise"][0] < hi * .6, ("the same kind of expectation came true", hi, f.parts["surprise"])
    # 4. quiet time alone lowers it only slowly: an unexplained hit in the dark, then 10 s of nothing, still dark
    f = Fear(proven={"walk": 1}); f.feed(night(st(0.0, grid=g_dark)), None, verb="walk"); f.feed(night(st(.1, grid=g_dark)), None)
    f.feed(night(st(.2, life=85, grid=g_dark)), None); f.feed(night(st(.3, life=85, grid=g_dark)), None)
    s0 = f.surprise.get("unexplained hit", 0); assert s0 >= C["jump"] - .01, ("a hit with nothing seen near", f.surprise)
    for t in np.arange(.4, 10.4, .1): f.feed(night(st(t, life=85, grid=g_dark)), None)
    assert f.surprise["unexplained hit"] > s0 - .15, ("10 s of quiet alone: only slowly", s0, f.surprise)
    # 5. safe_to_stop refuses in the dark with something unexplained, and says why
    ok, why = f.safe_to_stop(); assert not ok and any("unexplained hit" in w for w in why), why
    # ... and with the land seen, light in hand, and the cause seen: it falls fast
    for t in np.arange(10.4, 14.4, .1): f.feed(night(st(t, life=85, grid=g_lit, slot=TORCH, foes=[(63.0, 40.0, 0, 0)])), None)
    assert f.surprise["unexplained hit"] < .2, f.surprise
    # 6. the chooser: in the dark with a torch owned, light first; with nothing owned, not light
    f = Fear(proven={"walk": 1}); f.feed(night(st(0.0, grid=g_lit)), None, verb="walk")
    assert f.choose_info(["Torch"], st(0.0))[0] == "light", f.choose_info(["Torch"], st(0.0))
    assert f.choose_info([], st(0.0))[0] != "light"
    # 7. speed follows fear; a verb's tolerance
    assert Fear().top_speed() == C["vmax"] and f.top_speed() < C["vmax"] * .7, f.top_speed()
    # 8. a new verb is novel; proven, it is not
    a = Fear(); a.feed(st(0.0, grid=g_lit), None, verb="cross"); b = Fear(proven={"cross": 2}); b.feed(st(0.0, grid=g_lit), None, verb="cross")
    assert a.parts["novelty"][0] > b.parts["novelty"][0]
    print("fear selftest: ALL OK"); return True


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]: sys.exit(0 if selftest() else 1)
    print(__doc__)
