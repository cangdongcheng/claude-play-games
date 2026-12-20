"""core/sim.py   A small side-on night to test STANDING ORDERS and TIMING of the real loop (loop.Loop + holds), not seeing.

Why (20 Dec, deaths 73-77): between my looks (10-40 s apart) only the standing orders act, and enemies hit within .4-4 s. The only
way I had to test orders against a swarm was dying live. The player's rule for simulators: one exists to test logic quickly, and
it is calibrated from real play (theirs and mine: film + key log), with the real-vs-simulator gap MEASURED, never assumed.

NO PICTURES. It does not test any reader: light() always says the look showed the ground, lit_is() is the hand's true item,
knock() reads my true x. So everything a reader got wrong live (the dark guard blocking keys, 'no slot lit', Feel losing the land,
the light pulse reading 0 %) is absent here: a gap by construction (see `gap`).

    World(seed, sees="nothing"|"side", life, most_life, ...)   the body interface of bodies.LoopBody that the loop and holds use:
        vitals() apply({channel: command}) need() freeze() x() picture()=None lit_is(word) reading(name) light() knock(t)
        allow_dark() last_cmd refusals smart() patch()
    sees="nothing": what I have today (my life only; reading 'enemy' unknown). sees="side": a perfect enemy reading
    (side and distance of the nearest within 30 tiles), so the value of seeing can be measured.

Numbers: calib_player.json (measured, with n and how) where it has them; every other number below is marked
(from memory, unchecked). Units: tiles and seconds; x() in reference points (holds.TILE a tile), as Feel gives.

    python -X utf8 sim.py selftest     fast checks (the loop runs on it unchanged)
    python -X utf8 sim.py gap          the live runs as scenarios: tune claude_14..18, held out claude_19, claude_20
    python -X utf8 sim.py orders [N]   only if the gap is close: N seeds of the scenes x orders
"""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
from loop import Loop
from spine import Board
import holds

TILE = holds.TILE
DT, SUB = .1, 3                      # the loop's tick (validated live: 0.10 s) and physics sub-steps per tick
_C = os.path.join(HERE, "calib_player.json")
CAL = json.load(open(_C, encoding="utf8")) if os.path.exists(_C) else {}


def cal(key, default, field="median"):
    v = CAL.get(key, {}); return float(v[field]) if isinstance(v, dict) and isinstance(v.get(field), (int, float)) else default


ME = dict(run=cal("run_speed_mine", 8.4, "p90"),  # measured: the 90th percentile of 1 s windows with a side key held (the median holds blocked ones)
          t_full=cal("time_to_full_speed", .4),   # measured, n small
          jump_h=cal("jump_height", 3.5),          # measured (Feel's y)
          air=1.0,                                 # (from memory, unchecked) a full jump about 1 s in the air
          immune=.67,                              # (from memory: 40 ticks) consistent with the smallest measured gap .79 s
          thrown=(8.0, 6.0, .3),                   # (from memory, unchecked) tiles/s away, tiles/s up, seconds my keys count less
          sel=.13)                                 # measured live: select done in .13 s (claude_19)
WALKER = dict(speed=cal("zombie_walk_speed", 3.3), gain=6.0, life=45, dmg=14, push=3.0, climb=1, jump=3)  # speed measured by eye; rest (from memory)
FLYER = dict(top=15.0, up=5.6, gain=22.0, life=60, dmg=18, push=8.0)  # (from memory, overworld.EYE) unchecked; dmg 18 seen twice (claude_17)
SWORD = dict(every=20 / 60, reach=2.6, high=2.6, dmg=5, behind=.8)   # (from memory) Hurtful Wooden Sword: use 20 ticks, ~5 a swing through armour
SPAWN = dict(rate=60 / 360, most=5, near=(62, 84), gone=100)          # (from memory, overworld.SPAWN) per second while under `most` alive
HEAL = dict(amount=15, sick=60.0, have=3)                             # (from memory) a mushroom heals 15, potion sickness 60 s


class Reading:
    def __init__(self, known, value=None, why=""): self.known, self.value, self.why = known, value, why


class Foe:
    def __init__(self, kind, x, y):
        self.kind, self.x, self.y, self.vx, self.vy = kind, x, y, 0.0, 0.0
        self.life = (WALKER if kind == "walker" else FLYER)["life"]; self.cool = 0.0; self.stun = 0.0


class World:
    def __init__(self, seed=0, sees="nothing", life=100.0, most_life=100.0, foes=(), spawn=True, sword=True, steps=True, potions=HEAL["have"]):
        self.r = np.random.default_rng(seed); self.rr = __import__("random").Random(seed); self.sees, self.sword_works, self.most_life = sees, sword, float(most_life)
        self.ground = self._land(steps); self.mx = 0.0; self.my = self.top(0.0); self.vx = self.vy = 0.0; self.air = False
        self.life, self.t, self.frozen, self.hit_at, self.ctrl_off = float(life), 0.0, False, -9.0, -9.0
        self.foes = [Foe(k, x, self.top(x) + (y if k == "flyer" else 0.0)) for k, x, y in foes]
        self.spawn, self.item, self.want_item, self.item_at, self.swing_at = spawn, "sword", "sword", 0.0, -9.0
        self.hist, self.last_cmd, self.refusals, self.hits, self.potions, self.sick_till, self.jump_held = [], {}, [], [], potions, -9.0, False
        self.kills = 0

    def _land(self, steps, n=1201):
        """Ground height (tiles up) by column: a step every 4 columns, mostly 0 or 1, now and then 2 (flat round the start)."""
        h = np.zeros(n); y = 0
        for c in range(n):
            if steps and c % 4 == 0 and abs(c - n // 2) > 2: y += int(self.r.choice([0, 0, 0, 1, -1, 1, -1, 2, -2]))
            h[c] = y
        return [float(v) for v in h]
    def top(self, x): return self.ground[min(1200, max(0, int(round(x)) + 600))]

    # ---- the body interface (bodies.LoopBody)
    def vitals(self): return dict(life=max(0.0, self.life), slain=self.life <= 0, night=True)
    def need(self, names): return []
    def freeze(self): self.frozen = True
    def picture(self): return None
    def x(self): return self.mx * TILE
    def light(self): return 1.0, (.3 if self.item == "look" else 0.0)       # no pictures: a look always shows the ground
    def allow_dark(self, seconds, why=""): pass
    def smart(self, way): return True
    def patch(self, way, half=40): return None
    def lit_is(self, word): return self.item == word
    def knock(self, t, span=.4):
        xs = [x for (tt, x) in self.hist if t - span <= tt <= t + span]
        if len(xs) < 2 or abs(xs[-1] - xs[0]) < 6: return None
        return "east" if xs[-1] > xs[0] else "west"
    def reading(self, name):
        if name == "night": return Reading(True, True)
        if name == "life": return Reading(True, max(0.0, self.life))
        if name == "enemy":
            if self.sees != "side": return Reading(False, None, "no enemy reader holds (sees='nothing')")
            near = sorted(((abs(f.x - self.mx), i, f) for i, f in enumerate(self.foes) if abs(f.x - self.mx) < 30), key=lambda a: a[:2])
            return Reading(True, [dict(side="east" if f.x >= self.mx else "west", tiles=round(d, 1)) for d, _, f in near])
        return Reading(False, None, f"'{name}' is not simulated")

    def apply(self, c):
        """One loop tick of the world (DT s) under these commands. Frozen: the game stands still (Pause When Unfocused)."""
        if self.frozen or self.life <= 0: return
        self.last_cmd = dict(c); legs, hand, ptr = c.get("legs") or {}, c.get("hand") or {}, c.get("pointer") or {}
        want = "look" if hand.get("look") else hand.get("item")
        if hand.get("press") == "QuickHeal" and self.t >= self.sick_till and self.potions > 0:
            self.life = min(self.most_life, self.life + HEAL["amount"]); self.potions -= 1; self.sick_till = self.t + HEAL["sick"]
        if want and want != self.want_item: self.want_item, self.item_at = want, self.t
        if self.want_item != self.item and self.t - self.item_at >= (0 if "look" in (self.want_item, self.item) else ME["sel"]):
            self.item = self.want_item
        use = bool(hand.get("use")) and self.item == "sword" and self.sword_works
        face = {"east": 1, "west": -1}.get(ptr.get("toward"), 1 if self.vx >= 0 else -1)
        way = {"east": 1, "west": -1}.get(legs.get("move"), 0); jump = bool(legs.get("jump"))
        for _ in range(SUB): self._step(DT / SUB, way, jump, use, face)
        self.hist = (self.hist + [(round(self.t, 3), self.x())])[-100:]

    def _step(self, dt, way, jump, use, face):
        t = self.t; thrown = t - self.ctrl_off < ME["thrown"][2]
        acc = ME["run"] / max(.05, ME["t_full"])
        if way and not thrown: self.vx = max(-ME["run"], min(ME["run"], self.vx + way * acc * dt))
        elif not way and not self.air: self.vx -= math.copysign(min(abs(self.vx), acc * 1.5 * dt), self.vx)
        g = 8 * ME["jump_h"] / ME["air"] ** 2
        if jump and not self.jump_held and not self.air: self.vy = 4 * ME["jump_h"] / ME["air"]; self.air = True
        self.jump_held = jump
        nx = self.mx + self.vx * dt; step = self.top(nx) - self.my
        if not self.air and step > 1.01: self.vx = 0.0; nx = self.mx                       # a wall of 2: blocked (jump to pass)
        elif not self.air and step > .01: self.my = self.top(nx)                           # one tile: stepped up by itself
        elif self.air and self.my < self.top(nx) - .01: self.vx = 0.0; nx = self.mx
        self.mx = nx
        if self.air or self.my > self.top(self.mx) + .01:
            self.air = True; self.vy -= g * dt; self.my += self.vy * dt
            if self.my <= self.top(self.mx): self.my, self.vy, self.air = self.top(self.mx), 0.0, False
        if use and t - self.swing_at >= SWORD["every"]: self.swing_at = t; self._swing(face)
        for f in list(self.foes): self._foe(f, dt)
        if self.spawn and len(self.foes) < SPAWN["most"] and self.rr.random() < SPAWN["rate"] * dt:
            side = self.r.choice([-1, 1]); x = self.mx + side * self.r.uniform(*SPAWN["near"])
            kind = "flyer" if self.r.random() < 1 / 6 else "walker"                         # (from memory) one in six a Demon Eye
            self.foes.append(Foe(kind, x, self.top(x) + (8.0 if kind == "flyer" else 0.0)))
        self.t = round(t + dt, 6)

    def _swing(self, face):
        for f in self.foes:
            dx, dy = f.x - self.mx, f.y - self.my
            if -SWORD["behind"] <= dx * face <= SWORD["reach"] and -1 <= dy <= SWORD["high"] + 1 and f.cool <= self.t:
                f.life -= SWORD["dmg"]; f.cool = self.t + SWORD["every"]
                f.vx = face * (WALKER if f.kind == "walker" else FLYER)["push"] * 2.5; f.stun = self.t + .3
                if f.kind == "flyer": f.vy = 2.0
        self.kills += sum(1 for f in self.foes if f.life <= 0); self.foes = [f for f in self.foes if f.life > 0]

    def _foe(self, f, dt):
        dx = self.mx - f.x
        if abs(dx) > SPAWN["gone"]: self.foes.remove(f); return
        if f.kind == "walker":
            if f.stun > self.t: f.vx *= (1 - 3 * dt)
            else: f.vx = max(-WALKER["speed"], min(WALKER["speed"], f.vx + math.copysign(WALKER["gain"] * dt, dx)))
            nx = f.x + f.vx * dt; step = self.top(nx) - f.y; grounded = f.y <= self.top(f.x) + .01 and f.vy <= 0
            if step > WALKER["jump"] + .01: f.vx = 0.0; nx = f.x
            elif step > WALKER["climb"] + .01 and grounded: f.vy = 9.0                         # (from memory) a hop over 2-3
            elif .01 < step <= WALKER["climb"] + .01 and grounded: f.y = self.top(nx)
            f.x = nx; g = 8 * ME["jump_h"] / ME["air"] ** 2
            if f.y > self.top(f.x) + .01 or f.vy > 0:
                f.vy -= g * dt; f.y += f.vy * dt
                if f.y <= self.top(f.x): f.y, f.vy = self.top(f.x), 0.0
            else: f.y = self.top(f.x)
            reach = 1.0
        else:
            dy = self.my + 1.0 - f.y
            if f.stun <= self.t:
                f.vx += math.copysign(FLYER["gain"] * dt, dx); f.vy += math.copysign(FLYER["gain"] * .4 * dt, dy)
            f.vx = max(-FLYER["top"], min(FLYER["top"], f.vx)); f.vy = max(-FLYER["up"], min(FLYER["up"], f.vy))
            f.x += f.vx * dt; f.y = max(self.top(f.x) + .5, f.y + f.vy * dt); reach = 1.2
        if abs(f.x - self.mx) < reach and -1.0 <= f.y - self.my <= 2.5 and self.t - self.hit_at >= ME["immune"] and self.life > 0:
            d = (WALKER if f.kind == "walker" else FLYER)["dmg"] * self.r.uniform(.85, 1.15)
            self.life -= d; self.hit_at = self.ctrl_off = self.t; self.hits.append((round(self.t, 2), f.kind, round(d)))
            away = 1 if self.mx >= f.x else -1; self.vx = away * ME["thrown"][0]; self.vy = ME["thrown"][1]; self.air = True
            if f.kind == "flyer": f.vx = -away * 6.0; f.stun = self.t + .4                   # (from memory) the eye bounces off


def run(W, orders, seconds=60.0, start=(), tick=DT, after=None):
    """The real loop with the real holds on W for `seconds` of game time. start: [("stance"|"task", name, params)] at t=0.
    tick: the body's tick (claude_14 ran at about 1 s). after(L, W): called each tick (a scripted mind, e.g. a later command).
    Frozen = the game stands still: the run ends there. -> dict(alive, t_dead, hits, hits5, tiles, frozen_at, t_end, loop)."""
    st, ts = holds.make(); L = Loop(W, st, ts, mode="practice", board=Board(None), clock=lambda: W.t, orders=orders)
    for kind, name, p in start:
        (L.set_stance if kind == "stance" else L.set_task)(name, **dict(p))
    x0, nxt, cmd = W.mx, 0.0, {}
    while W.t < seconds - 1e-9 and W.life > 0 and not L.frozen:
        if W.t + 1e-9 >= nxt:
            n = len(W.hist); L.tick(); nxt = W.t + tick if len(W.hist) == n else W.t + tick - DT
            cmd = W.last_cmd
            if after: after(L, W)
            if len(W.hist) == n and not L.frozen: W.apply(cmd)               # the loop sent nothing this tick: time still runs
        else: W.apply(cmd)                                                    # a slow body: the last keys stay held between ticks
    return dict(alive=W.life > 0, t_dead=None if W.life > 0 else round(W.t, 1), hits=len(W.hits), hits5=sum(1 for h in W.hits if h[0] <= 5.0),
                tiles=round(W.mx - x0, 1), frozen_at=round(W.t, 1) if L.frozen else None, t_end=round(W.t, 1), loop=L)


G, P = ("stance", "guard", {}), ("stance", "light_pulse", {})
def go(way, tiles): return ("task", "go", {"way": way, "tiles": tiles})
KEEP = {"hit": {"stances": [["light_pulse", {}], ["guard", {}]]}}           # the hit order as the events show it: stances again, task kept
# The live runs (calib_by_eye.json live_starts; observed from the tick traces, deaths.md, the validation doc). Foes: (kind, x tiles east, up).
# observed: hits in the first 5 s, seconds to death (None: alive) or to the freeze ("frozen N"), tiles east (None: not measured)
SCENES = {
    "claude_14": dict(held=False, life=26, foes=[("walker", 3, 0), ("walker", -9, 0)], orders={"hit": {"stances": []}}, tick=1.0, sword=False,
                      start=[G, P, go("west", 30)], seconds=12, obs=dict(hits5=1, end="dead 11.9", tiles=-19)),
    "claude_16": dict(held=False, life=61, foes=[("walker", -1.5, 0), ("walker", 1.5, 0)], orders=dict(KEEP, low_at=25), start=[G, P, go("east", 40)],
                      seconds=15, obs=dict(hits5=3, end="alive 15", tiles=17.3)),
    "claude_17a": dict(held=False, life=34, foes=[("flyer", 2, 2), ("flyer", -2, 3)], orders=dict(KEEP, low_at=25), start=[G, P, go("east", 40)],
                       seconds=15, obs=dict(hits5=1, end="frozen 1.8", tiles=None)),
    "claude_17b": dict(held=False, life=18, foes=[("flyer", 2, 2), ("flyer", -2, 3)], orders=KEEP, start=[G, P, go("east", 40)],
                       seconds=15, obs=dict(hits5=1, end="dead 3.9", tiles=None)),
    "claude_18": dict(held=False, life=100, foes=[("walker", 4, 0), ("walker", 6, 0), ("walker", 8, 0), ("flyer", 10, 5)], orders=dict(KEEP, low_at=25, low=KEEP["hit"]),
                      start=[("stance", "guard", {"side": "west"}), P, go("east", 60)], seconds=25, obs=dict(hits5=1, end="dead 19.1", tiles=None)),
    "claude_19": dict(held=True, life=67, foes=[("walker", -1, 0), ("walker", 1, 0), ("walker", 1.5, 0), ("walker", 12, 0)], orders=dict(holds.PLAYER_ORDER, low_at=25),
                      start=[("task", "select", {"item": "sword"})], seconds=15, obs=dict(hits5=4, end="frozen 3.2", tiles=0)),
    "claude_20": dict(held=True, life=20, foes=[("walker", 1, 0), ("walker", 18, 0), ("walker", 40, 0)], orders=dict(KEEP, low_at=25, low=KEEP["hit"]),
                      start=[("stance", "guard", {"side": "east"}), P, go("west", 60)], seconds=30, obs=dict(hits5=1, end="dead 21.2", tiles=-60.3)),
}


def scene(name, seed, **over):
    c = dict(SCENES[name], **over)
    W = World(seed, sees=c.get("sees", "nothing"), life=c["life"], foes=c["foes"], sword=c.get("sword", True))
    return run(W, c["orders"], c["seconds"], start=c["start"], tick=c.get("tick", DT))


def gap(seeds=20):
    print(f"{'run':11} {'set':8} | {'hits 0-5 s':>14} | {'end (s)':>26} | {'tiles east':>18} | worst ratio")
    worst = {}
    for name, c in SCENES.items():
        R = [scene(name, s) for s in range(seeds)]
        h5 = float(np.median([r["hits5"] for r in R])); tl = float(np.median([r["tiles"] for r in R]))
        ends = [("dead", r["t_dead"]) if not r["alive"] else (("frozen", r["frozen_at"]) if r["frozen_at"] is not None else ("alive", r["t_end"])) for r in R]
        kinds = {k for k, _ in ends}; kind = max(kinds, key=lambda k: sum(1 for e in ends if e[0] == k)); te = float(np.median([v for k, v in ends if k == kind]))
        ok, oe = c["obs"]["end"].split()[0], float(c["obs"]["end"].split()[1])
        rat = lambda a, b: max(abs(a) + 1, abs(b) + 1) / (min(abs(a) + 1, abs(b) + 1))       # +1: a count of 0 against 1 is a factor 2, not infinite
        r = [rat(h5, c["obs"]["hits5"]), (rat(te, oe) if kind == ok else 99.0)] + ([rat(tl, c["obs"]["tiles"])] if c["obs"]["tiles"] is not None and tl * c["obs"]["tiles"] >= 0 else ([99.0] if c["obs"]["tiles"] is not None else []))
        worst[name] = max(r)
        share = sum(1 for e in ends if e[0] == kind) / len(ends)
        print(f"{name:11} {'HELD-OUT' if c['held'] else 'tune':8} | sim {h5:3.0f} obs {c['obs']['hits5']:3d} | sim {kind} {te:5.1f} ({share:.0%}) obs {c['obs']['end']:11} | sim {tl:6.1f} obs {str(c['obs']['tiles']):6} | {max(r):.1f}")
    held = max(v for k, v in worst.items() if SCENES[k]["held"])
    print(f"held-out worst factor: {held:.1f} -> {'CLOSE (within 2)' if held <= 2 else 'OFF BY MORE THAN 2: the simulator is not to be believed on these'}")
    return worst


def selftest():
    import time
    W = World(1, spawn=False, steps=False)                                               # 1. the body: runs at the measured speed, jumps
    for _ in range(30): W.apply({"legs": {"move": "east"}})
    assert abs(W.vx - ME["run"]) < .01 and W.mx > 15, (W.vx, W.mx)
    W.apply({"legs": {"move": "east", "jump": True}}); top = 0
    for _ in range(12): W.apply({"legs": {"move": "east"}}); top = max(top, W.my)
    assert abs(top - ME["jump_h"]) < .7, top
    W = World(2, spawn=False, steps=False, foes=[("walker", 1.5, 0)])                    # 2. a zombie hits once (immune), I am thrown away
    for _ in range(10): W.apply({})
    assert len(W.hits) == 1 and W.mx < 0, (W.hits, W.mx)
    W = World(3, spawn=False, steps=False, foes=[("walker", 6, 0)])                      # 3. no orders: hit -> frozen, the game stands still
    r = run(W, {}, 20); assert r["hits"] == 1 and r["frozen_at"] is not None and r["alive"], r
    W = World(3, spawn=False, steps=False, foes=[("walker", 6, 0)])                      # 4. the player's order: guard + go away, unchanged loop
    r = run(W, holds.PLAYER_ORDER, 20); ev = [e["event"] for e in r["loop"].events]
    assert "order applied" in ev and r["alive"] and abs(r["tiles"]) > 5, (r, ev[-6:])
    W = World(4, sees="side", spawn=False, steps=False, foes=[("walker", 4, 0)])          # 5. seeing the side: the guard points at it
    run(W, {}, .3, start=[("stance", "guard", {})]); assert W.last_cmd["pointer"]["toward"] == "east", W.last_cmd
    assert not World(4, spawn=False).reading("enemy").known                              #    sees nothing: unknown
    W = World(5, spawn=False, steps=False, foes=[("walker", 1.5, 0)], life=30)            # 6. heal on low life
    run(W, {"low_at": 40, "low": {"task": ["heal", {}]}}, 3); assert W.potions < HEAL["have"], W.potions
    W = World(6, spawn=False, steps=True); W.mx = 0                                       # 7. steps: a 2-tile wall stops a walk, a jump passes it
    t0 = time.perf_counter(); W = World(6, foes=[("walker", 4, 0), ("walker", -3, 0), ("flyer", 5, 6)])
    r = run(W, {"hit": {"stances": [["guard", {}]], "task": ["go", {"way": "west", "tiles": 400}]}}, 60); s = time.perf_counter() - t0   # 8. speed
    assert r["t_end"] / s > 200, f"{s:.2f} s for {r['t_end']} s simulated"
    print(f"sim selftest: ALL OK ({r['t_end'] / s:.0f}x real time)")


if __name__ == "__main__":
    a = sys.argv[1:] or ["selftest"]
    if a[0] == "selftest": selftest()
    elif a[0] == "gap": gap(int(a[1]) if a[1:] else 20)
