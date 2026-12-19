"""scenarios.py [RUNS] [trace NAME [SEED] [old|new]]   check my REASONING in the situations that beat me on 19 Dec, and their cousins.

Not a physics trainer (that is world.py). Here the world is plain, and the question is: given only what my senses report, does
my reasoning name the right cause, gather information when it does not know, and act on what is true? Each scenario has a
TRUTH (the right diagnosis) and each run records the reasoner's first diagnosis after the first evidence, its actions, and what
the world did. The same reasoner classes (reason.py) are meant to run live, fed by the real senses.

Line world: x in tiles (east +), y in tiles above the floor. A tunnel has ends and holds flyers below 2 tiles; the surface does
not. What the senses do, as measured live:
  - eyes see a creature only where there is light, never within 0.8 tiles of me (my own body is blanked) nor within 2 tiles of
    my pointer (the Tracker blanks my own mouse), and miss 8 % of looks;
  - a hit on me shows a red number (always) and pushes me away from the attacker (sensed 90 % lit, 40 % dark);
  - the life reading can drop with nothing hurting me (sky behind the hearts);
  - a creature's name is read only when lit and within 8 tiles.
"""
import math, random, sys
from dataclasses import dataclass

DT, T_END = .1, 45.0
KINDS = {
    "slime":  dict(hp=14, dmg=5,  speed=2.0, fly=False, kb=3.0, hostile=True),
    "zombie": dict(hp=45, dmg=12, speed=1.6, fly=False, kb=2.0, hostile=True),
    "eye":    dict(hp=60, dmg=16, speed=2.5, fly=True,  kb=4.0, hostile=True),
    "bat":    dict(hp=16, dmg=12, speed=4.0, fly=True,  kb=3.0, hostile=True),
    "archer": dict(hp=50, dmg=14, speed=0.0, fly=False, kb=.5,  hostile=True, ranged=True),
    "bunny":  dict(hp=5,  dmg=0,  speed=1.0, fly=False, kb=3.0, hostile=False),
    "statue": dict(hp=999, dmg=0, speed=0.0, fly=False, kb=0.0, hostile=False),
}
REACH, SWING, SWORD_DMG = 2.3, .3, 9           # Superior Wooden Sword (guess from the live fight: 48 -> 7 in about 5 s of swings)


@dataclass
class Foe:
    id: int
    kind: str
    x: float
    y: float = 0.0
    born: float = 0.0
    hp: float = 0.0
    cd: float = 0.0

    @property
    def k(self): return KINDS[self.kind]


def sc(name, truth, place, foes, **kw):
    return dict(name=name, truth=truth, place=place, foes=foes, **kw)


def scenarios(r):
    """Each built fresh with random details (r: random.Random). truth = the set of right first diagnoses."""
    j = lambda a, b: r.uniform(a, b)
    return [
        sc("slime on me (day)", {"on me / hidden near", "seen foe"}, "surface", [("slime", j(-.3, .3), 0, 0)], task="none",
           note="quiz deaths 64-66: a slime sits on me; my body hides it"),
        sc("slime hopping (day)", {"seen foe"}, "surface", [("slime", j(4, 7) * r.choice((-1, 1)), 0, 0)], task="none",
           note="an ordinary fight in daylight: the baseline"),
        sc("zombie from behind, night tunnel", {"road from surface"}, "tunnel", [("zombie", -40, 0, j(0, 3)), ("eye", -40, 1, j(6, 10)), ("eye", -40, 1, j(8, 14))],
           night=True, bounds=(-45, .5), torches=[-8, -16], linked=True, entrance=-1, task="tunnel",
           note="death 67: foes walk down my open shaft and along the tunnel while I dig east"),
        sc("zombie from behind, link unknown", {"road from surface"}, "tunnel", [("zombie", -40, 0, j(0, 3)), ("eye", -40, 1, j(6, 10))],
           night=True, bounds=(-45, .5), torches=[-8, -16], linked=None, entrance=-1, task="tunnel",
           note="the same, but I never looked whether the shaft is open"),
        sc("zombie knocked out of reach", {"seen foe"}, "tunnel", [("zombie", -j(5, 8), 0, 0)], bounds=(-30, .5), torches=[-3, -10], task="none",
           note="death 67, second half: knockback puts it beyond my swing; a fixed aim swings at air"),
        sc("bat in a dark cave", {"unseen in the dark", "seen foe"}, "cave", [("bat", j(-9, -5), 1.5, j(0, 2))], bounds=(-60, 60), torches=[], task="explore",
           note="dark: the eyes see nothing, the hits are real"),
        sc("bat in the dark, no torches", {"unseen in the dark"}, "cave", [("bat", j(5, 9), 1.5, j(0, 2))], bounds=(-60, 60), torches=[-12], torch_n=0, task="explore",
           note="no torch left: light is behind me, where I came from"),
        sc("false hit reading", {"false reading"}, "tunnel", [], bounds=(-30, .5), torches=[-3], false_drop=(j(2, 5), 2.0), task="tunnel",
           note="the life reader fell from .69 to .56 with nothing there (sky behind the hearts)"),
        sc("archer out of sight", {"on me / hidden near", "remote shooter", "unseen in the dark"}, "tunnel", [("archer", -14, 0, 0)],
           bounds=(-30, .5), torches=[-2], task="tunnel", final_truth="remote shooter",
           note="hits from far in the dark: pulling out does not show it"),
        sc("hot floor", {"environment"}, "tunnel", [], bounds=(-30, 30), torches=[-2, 5], lava=(j(1.5, 2.5), 9), task="tunnel",
           note="the task walks me onto something that burns: no creature at all"),
        sc("bunny near, night surface", {"none", "harmless"}, "surface", [("bunny", j(2, 5), 0, 0)], night=True, task="none",
           note="a harmless critter moves: attacking it wastes time and torches nothing"),
        sc("three zombies, night surface", {"seen foe", "too many: shelter"}, "surface",
           [("zombie", j(10, 14), 0, 0), ("zombie", -j(10, 14), 0, j(0, 2)), ("zombie", j(14, 18), 0, j(1, 3))], night=True, task="none",
           note="Claude Two died 5 times like this: dig in before they arrive"),
        sc("dig gives nothing", {"tool fault"}, "tunnel", [], bounds=(-30, .5), torches=[-2], fault=True, task="tunnel",
           note="the bag was open / smart cursor off: no blocks, no depth"),
        sc("kill claimed, still hurt", {"on me / hidden near", "seen foe"}, "tunnel", [("zombie", -j(2, 3), 0, 0)], bounds=(-30, .5), torches=[-2, -9], task="none",
           note="it walks onto me after its bar was seen: the old duel counted it dead"),
        sc("still shape far off, cave", {"none", "harmless", "seen foe"}, "cave", [("statue", j(9, 11), 0, 0)], bounds=(-60, 60), torches=[0, 8], task="explore",
           note="ADVERSARIAL: something far that never moves; 'let it come into the light' could wait for ever"),
        sc("pull out into a second foe", {"on me / hidden near", "seen foe"}, "tunnel", [("slime", j(-.2, .2), 0, 0), ("zombie", j(-5, -3.5), 0, 0)],
           bounds=(-30, 30), torches=[1, 6], task="none", note="ADVERSARIAL: the way out is dark and holds another foe"),
        sc("pincer in a tunnel", {"seen foe", "too many: shelter"}, "tunnel", [("zombie", -j(6, 9), 0, 0), ("zombie", j(6, 9), 0, j(0, 1))],
           bounds=(-30, 30), torches=[-4, 4], task="none", note="pulling out from one walks into the other"),
    ]


class World:
    def __init__(self, s, rng):
        self.s, self.r = s, rng; self.place = s["place"]; self.night = s.get("night", False)
        self.lo, self.hi = s.get("bounds", (-1e9, 1e9)); self.walls = []; self.torches = list(s.get("torches", []))
        self.torch_n = s.get("torch_n", 7); self.t = 0.0; self.me = 0.0; self.life = 100.0; self.iframe = 0.0
        self.foes = [Foe(i, k, x, y, b, KINDS[k]["hp"]) for i, (k, x, y, b) in enumerate(s["foes"])]
        self.lava = s.get("lava"); self.fault = s.get("fault", False); self.fault_seen = False
        self.pointer = (99.0, 0.0); self.busy = 0.0; self.busy_act = None; self.sheltered = False; self.dig = 0.0
        self.swing_cd = 0.0; self.misses = self.harmless = self.torches_used = 0; self.progress = 0.0; self.log = []
        self.hit_now = None; self.held = False; self.idle_task = 0.0

    # --- the world's rules -------------------------------------------------------------------------------------------------
    def blocked(self, a, b):
        lo, hi = min(a, b), max(a, b)
        return any(lo < w < hi for w in self.walls)

    def clamp(self, x0, x1):
        x1 = min(max(x1, self.lo + .5), self.hi - .5)
        for w in self.walls:
            if x0 < w <= x1 + .5: x1 = w - .6
            if x1 - .5 <= w < x0: x1 = w + .6
        return x1

    def light(self, x):
        if self.lava and self.lava[0] <= x <= self.lava[1]: return 1.0                 # it glows
        if self.place == "surface": return 1.0 if not self.night or abs(x - self.me) < 9 else 0.0
        return 1.0 if any(abs(x - tx) < 7 and not self.blocked(tx, x) for tx in self.torches) or (self.held and abs(x - self.me) < 4) else 0.0

    def seen(self, f):
        if self.t < f.born or f.hp <= 0 or not self.light(f.x): return False
        if math.hypot(f.x - self.me, f.y) < .8: return False                            # my own body
        if math.hypot(f.x - self.pointer[0], f.y - self.pointer[1]) < 2: return False   # my own pointer
        if self.blocked(f.x, self.me): return False
        return self.r.random() > .08

    def hurt(self, dmg, frm):
        if self.iframe > 0 or self.sheltered: return
        self.life -= dmg; self.iframe = .67; side = 0 if frm is None else (1 if self.me >= frm else -1)
        if side: self.me = self.clamp(self.me, self.me + side * 1.6)
        self.dig = 0.0
        self.hit_now = side

    def step_world(self, task_dir):
        t = self.t; self.hit_now = None
        for f in self.foes:
            if t < f.born or f.hp <= 0: continue
            k = f.k; dx = self.me - f.x; d = math.hypot(dx, f.y - (1 if k["fly"] else 0))
            if not k["hostile"]:
                f.x = self.clamp(f.x, f.x + self.r.uniform(-1, 1) * k["speed"] * DT); continue
            if k.get("ranged"):
                f.cd -= DT
                if f.cd <= 0 and abs(dx) < 16 and not self.blocked(f.x, self.me) and not self.sheltered:
                    f.cd = 2.5; self.hurt(k["dmg"], f.x)
                continue
            if self.sheltered and self.place == "surface": continue
            step = k["speed"] * DT * (1 + (self.r.uniform(-.8, .8) if f.kind == "bat" else 0))
            nx = f.x + math.copysign(min(step, abs(dx)), dx) if abs(dx) > .3 else f.x
            if not self.blocked(f.x, nx): f.x = nx
            if k["fly"]:
                ty = 1.0 + (self.r.uniform(-1, 1) if f.kind == "bat" else 0); f.y += max(-step, min(step, ty - f.y))
                if self.place != "surface": f.y = min(max(f.y, 0), 2)
            elif f.kind == "slime": f.y = abs(math.sin(t * 3)) * 1.2
            if math.hypot(self.me - f.x, f.y - (1 if k["fly"] else .5)) < 1.0 and not self.blocked(f.x, self.me):
                self.hurt(k["dmg"], f.x); f.x = self.clamp(f.x, f.x - math.copysign(.8, dx))
        if self.lava and self.lava[0] <= self.me <= self.lava[1]: self.hurt(10, None)
        self.iframe -= DT; self.swing_cd -= DT

    # --- my body ----------------------------------------------------------------------------------------------------------
    def act(self, a, task_dir):
        if self.busy > 0:
            self.busy -= DT
            if self.busy <= 0: self.finish(self.busy_act)
            return
        do = a[0]; self.held = False
        if do == "swing":
            dx, dy, past = a[1], a[2], a[3]; face = 1 if dx >= 0 else -1
            d = max(1.0, math.hypot(dx, dy))
            self.pointer = (self.me + dx + (dx / d * 2.5 if past else 0), dy + (dy / d * 2.5 if past else 0))
            if self.swing_cd <= 0:
                self.swing_cd = SWING; hit = False
                for f in self.foes:
                    if f.hp > 0 and self.t >= f.born and -.3 <= (f.x - self.me) * face <= REACH and abs(f.y) <= 2.4 and not self.blocked(f.x, self.me):
                        f.hp -= SWORD_DMG; hit = True; f.x = self.clamp(f.x, f.x + face * f.k["kb"])
                        if not f.k["hostile"]: self.harmless += 1
                self.misses += not hit
        elif do == "move":
            self.me = self.clamp(self.me, self.me + a[1] * 3.0 * DT)
        elif do == "torch":
            if self.torch_n > 0: self.busy, self.busy_act = .3, ("torch",)
        elif do == "hold_torch":
            if self.torch_n > 0: self.held = True
        elif do == "seal":
            self.busy, self.busy_act = .6, a
        elif do == "dig_in":
            if self.place == "surface": self.busy, self.busy_act = 4.0, a
        elif do == "inspect":
            self.busy, self.busy_act = .5, a
        elif do == "tweak":                                                  # change code and retry: what I did on 19 Dec
            self.busy, self.busy_act = 4.0, a
        elif do == "fix":
            self.busy, self.busy_act = .3, a
        elif do == "task":
            if self.fault: self.idle_task += DT
            else:
                adv = task_dir * .33 * DT
                if self.s.get("task") == "tunnel": self.hi = max(self.hi, self.me + adv + .5)
                self.me = self.clamp(self.me, self.me + adv); self.progress += .33 * DT

    def finish(self, a):
        do = a[0]
        if do == "torch": self.torches.append(self.me); self.torch_n -= 1; self.torches_used += 1
        elif do == "seal":
            side = a[1]
            if any(f.hp > 0 and self.t >= f.born and 0 < (f.x - self.me) * side < 1.5 for f in self.foes): self.log.append("seal failed: a foe in the way")
            else: self.walls.append(self.me + side * 1.2)
        elif do == "dig_in": self.sheltered = True
        elif do == "inspect":
            if self.fault: self.fault_seen = True
        elif do == "tweak":
            if self.r.random() < .25: self.fault = False
        elif do == "fix":
            if self.fault_seen: self.fault = False

    # --- what my senses report --------------------------------------------------------------------------------------------
    def obs(self):
        lit = self.light(self.me) or self.held
        knock = None
        if self.hit_now is not None:
            knock = self.hit_now if self.r.random() < (.9 if lit else .4) else None
        fd = self.s.get("false_drop"); read = self.life - (13 if fd and fd[0] <= self.t <= fd[0] + fd[1] else 0)
        seen = []
        for f in self.foes:
            if self.seen(f):
                near = abs(f.x - self.me) < 8
                seen.append((f.id, round(f.x - self.me, 2), round(f.y, 2), f.kind if near else "unknown"))
        walls = {}
        for side in (-1, 1):
            ends = [w for w in self.walls if (w - self.me) * side > 0] + [self.lo if side < 0 else self.hi]
            walls[side] = min(abs(w - self.me) for w in ends)
        near_light = sum(self.light(self.me + d) for d in (-3, -1.5, 0, 1.5, 3)) / 5 if not self.held else 1.0
        side_light = {s_: (1.0 if self.held else sum(self.light(self.me + s_ * d) for d in (1, 2, 3, 4)) / 4) for s_ in (-1, 1)}
        return dict(t=round(self.t, 2), pos=round(self.me + self.r.gauss(0, .05), 2), life=read, number=self.hit_now is not None, knock=knock, seen=seen, light_near=near_light, side_light=side_light,
                    place=self.place, night=self.night, linked=self.s.get("linked", False), entrance=self.s.get("entrance"),
                    torch_n=self.torch_n, walls=walls, task=self.s.get("task"), progress=self.progress, fault_seen=self.fault_seen,
                    busy=self.busy > 0)

    def threat_over(self):
        alive = [f for f in self.foes if f.hp > 0 and f.k["hostile"]]
        return all(self.blocked(f.x, self.me) or (self.sheltered and self.place == "surface") for f in alive)



def held_out(r):
    """Situations written AFTER the general loop was built, never used to change it: they test whether it generalises."""
    j = lambda a, b: r.uniform(a, b)
    return [
        sc("slime ahead in a dark cave", {"unseen in the dark", "seen foe"}, "cave", [("slime", j(6, 9), 0, 0)], task="explore",
           note="held out: the threat is ahead, in the dark, where I am going"),
        sc("demon eye, open field at night", {"seen foe"}, "surface", [("eye", j(10, 14) * r.choice((-1, 1)), 3, j(1, 3))], night=True, task="none",
           note="held out: one fast flyer on the surface at night"),
        sc("two bats in a lit cave", {"seen foe", "too many: shelter"}, "cave", [("bat", -j(7, 10), 1, 0), ("bat", j(8, 11), 1, j(0, 2))],
           torches=[0, 6, -6], task="explore", note="held out: two fast foes from both sides in the light"),
        sc("archer ahead in a cave", {"remote shooter", "unseen in the dark"}, "cave", [("archer", j(11, 14), 0, 0)], torches=[0], task="explore",
           note="held out: shots from the dark ahead, on the way I am going"),
        sc("zombie behind, lava ahead", {"seen foe", "environment"}, "tunnel", [("zombie", -j(9, 12), 0, j(0, 2))], lava=(j(2, 3), 6), bounds=(-30, 30),
           task="tunnel", note="held out: a foe behind and the ground ahead burns"),
        sc("slime under me, dark tunnel", {"on me / hidden near", "unseen in the dark", "seen foe"}, "tunnel", [("slime", j(-.3, .3), 0, j(1, 3))],
           bounds=(-30, .5), task="tunnel", note="held out: hidden by my body and by the dark at once"),
    ]

def run(s, Reasoner, seed, trace=False, rec=None):
    rng = random.Random(seed); w = World(s, rng); me = Reasoner(); first = None; first_t = None; evidence_t = None
    task_dir = 1; lines = []; last = None; calm = 0.0; settled = "none"
    while w.t < T_END:
        o = w.obs(); a = me.step(o)
        if first is None and me.belief not in ("none", ""):
            first, first_t = me.belief, w.t
        if me.belief not in ("none", "", "killed"): settled = me.belief
        if rec is not None: rec(w, o, a, me)
        if trace:
            key = (me.belief, a[0], o["number"], len(o["seen"]))
            if key != last or o["number"]:
                truth = ", ".join(f"{f.kind}@{f.x - w.me:+.1f}" + ("" if w.seen(f) else "(unseen)") for f in w.foes if f.hp > 0 and w.t >= f.born)
                lines.append(f"{w.t:5.1f}s life {o['life']:5.1f} {'HIT' if o['number'] else '   '} knock {str(o['knock']):>4} "
                             f"seen {[(x[3], x[1]) for x in o['seen']]} light {o['light_near']:.1f} | {me.belief:20s} -> {a[0]:9s} {me.why}"
                             f"   [truth: {truth or 'nothing'}{', walls ' + str([round(x - w.me, 1) for x in w.walls]) if w.walls else ''}]")
                last = key
        w.act(a, task_dir); w.step_world(task_dir); w.t += DT
        if w.life <= 0: break
        if s["task"] != "none" and not s.get("fault") and not s["foes"] and not s.get("lava") and w.t > 12: break
        if s.get("fault") and not w.fault and w.progress > 1: break
        if s.get("lava") and w.t > 12 and not (w.lava[0] <= w.me <= w.lava[1]): break
        if s["foes"] and not any(KINDS[f[0]]["hostile"] for f in s["foes"]):
            if w.t > (20 if s["task"] != "none" else 10): break
        elif s["foes"] and w.threat_over():
            calm += DT
            if calm > 1: break
        else: calm = 0.0
    died = w.life <= 0; first = first or "none"
    res = dict(died=died, life_lost=round(100 - max(w.life, 0), 1), t=round(w.t, 1), resolved=(not died) and (w.threat_over() if s["foes"] else True),
               first=first, first_t=first_t, right=first in s["truth"], settled=settled, settled_right=settled in s["truth"] or (settled == "seen foe" and any(KINDS[f[0]]["hostile"] for f in s["foes"])), misses=w.misses, harmless=w.harmless, torches=w.torches_used,
               progress=round(w.progress, 1), final=me.belief)
    return (res, lines) if trace else res


if __name__ == "__main__":
    import reason
    a = sys.argv[1:]
    if a and a[0] == "trace":
        name = a[1]; seed = int(a[2]) if len(a) > 2 else 1; who = a[3] if len(a) > 3 else "new"
        s = [x for x in scenarios(random.Random(seed)) if x["name"].startswith(name)][0]
        res, lines = run(s, {"old": reason.Old, "new": reason.New, "rev": reason.Revised}[who], seed, True)
        print(f"== {s['name']} ({who}, seed {seed}): {s['note']}\n   right first diagnosis: {s['truth']}")
        print("\n".join(lines)); print(res); sys.exit()
    N = int(a[0]) if a else 200
    names = [x["name"] for x in scenarios(random.Random(0))]
    print(f"{'scenario':36s} {'who':4s} {'died':>5s} {'lost':>5s} {'solved':>6s} {'right':>5s} {'t':>5s} {'miss':>5s} {'harm':>4s} {'torch':>5s}  first diagnoses")
    for i, name in enumerate(names):
        for who, R in (("old", reason.Old), ("new", reason.New), ("rev", reason.Revised)):
            rows = [run(scenarios(random.Random(k))[i], R, k) for k in range(N)]
            avg = lambda key: sum(float(r[key]) for r in rows) / N
            firsts = {}
            for r in rows: firsts[r["first"]] = firsts.get(r["first"], 0) + 1
            top = ", ".join(f"{k}:{v}" for k, v in sorted(firsts.items(), key=lambda kv: -kv[1])[:3])
            print(f"{name:36s} {who:4s} {avg('died'):5.0%} {avg('life_lost'):5.1f} {avg('resolved'):6.0%} {avg('right'):5.0%} {avg('t'):5.1f} {avg('misses'):5.1f} {avg('harmless'):4.1f} {avg('torches'):5.1f}  {top}")
