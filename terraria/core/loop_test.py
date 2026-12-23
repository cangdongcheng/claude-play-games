"""core/loop_test.py   The running loop offline: no game, no key.

    loop_test.py stand                 (a) the loop body on a stand-in: held keys let go when a channel is dropped; the item chosen
                                       across ticks (a digit held one tick, use only once the slot is lit); freeze lets go of all;
                                       the look refused when the auto-select key cannot be read; the dark guard refuses, never forced;
                                       and run_loop: commands from an inbox, events up, the stop order on exit, nothing left down.
    loop_test.py film NAME default|player [--hz 10]
                                       (b) the loop on my film NAME (claude_01, claude_02) in mode film; writes a result json
    loop_test.py table                 the short table from the result jsons: each hit, its owner, what each order commanded
    loop_test.py replay                (c) the first live run (claude_14, deaths 73-74) through the live path at 10 ticks a second:
                                       the hit and the death raised within 1 s of the film showing them, nothing sent after it;
                                       claude_20 (death 77): "dead" within 1 s of the hearts going dark, none at low life before
    loop_test.py replay18              (e) death 76 (claude_18): at each hit, where `guard side=auto` would point, and what the
                                       enemy reader saw (a report: the reading does not hold yet)
    loop_test.py timing                (d) one tick (look + vitals + stances + task) on stored live pictures (1920 x 1080): at most .1 s"""
import json, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(os.path.dirname(HERE), "limbs"), os.path.dirname(HERE)) if p not in sys.path]
import bodies, readers
VIDEOS = "E:/Claude Play Games/videos"
OUT = os.path.join(tempfile.gettempdir(), "loop_film")
KEYS = {"Left": 0x41, "Right": 0x44, "Jump": 0x20, "MouseLeft": "L", "SmartSelect": 0xA0, "QuickHeal": 0x48, "_path": "stand-in"}


class Eyes:
    film = True
    def __init__(self): self.t = 0.0
    def now(self): return self.t
    def frame(self):
        import numpy as np; return np.zeros((819, 1456, 3), np.uint8)
    def advance(self, dt): self.t += dt


class Stand(bodies.LoopBody):
    """LoopBody with its readings told by the test: lit follows the digit keys held (profile digit -> slot), life by hand."""
    def __init__(self, keys=KEYS, profile=None, km=None, **kw):
        self.e = Eyes(); super().__init__(self.e, bodies.PaperHands(self.e.now), keys=keys, keymap=km, names={"1": "Wooden Sword", "2": "Copper Pickaxe", "7": "Torch"})
        self.lit, self.life, self.night, self.bright = 1, 100.0, True, .05
        self.profile = profile or {d: d or 10 for d in range(10)}
        self.hands.down = self._down(self.hands.down); real_wheel = self.hands.wheel
        def wheel(n): real_wheel(n); self.lit = (self.lit - 1 - n) % 10 + 1          # as units.StandIn: +1 = the slot before
        self.hands.wheel = wheel
    def _down(self, real):
        def down(k, on):
            real(k, on)
            if on and isinstance(k, int) and 0x30 <= k <= 0x39: self.lit = self.profile[k - 0x30]
        return down
    def look(self): self.fast = {}; self.t_fast = self.now(); self.hist.append((self.now(), 0.0)); return self.fast
    def reading(self, name):
        if name == "lit": return readers.Reading(name, self.lit, True, "stand-in", 0.0, None)     # known, may be None (nothing lit)
        if name == "enemy": return readers.Reading(name, self.enemy, self.enemy is not None, "stand-in", 0.0, None)   # None: unknown
        v = {"lit": self.lit, "life": self.life, "slain": False, "menu": False, "night": self.night}.get(name)
        return readers.Reading(name, v, v is not None, "stand-in", 0.0, None)
    def need(self, names): return self.unbound(names)              # every reading known here; a missing binding is not
    enemy = None                                                               # the reading "enemy" (None: unknown)
    rise = .3                                                                  # what the look adds round me (0: it shows nothing)
    def light(self): return 1 - self.bright, self.bright + (self.rise if 0xA0 in self.held else 0.0)
    def x(self): return 0.0


def stand():
    ok = True
    def check(good, what):
        nonlocal ok; ok = ok and bool(good); print(("ok   " if good else "BAD  ") + what)
    km = os.path.join(tempfile.mkdtemp(), "keymap.json")
    B = Stand(km=km); B.apply({"legs": {"move": "east", "jump": True}}); B.e.advance(.1)
    check(B.held == {0x44, 0x20}, f"legs east + jump: the bound Right and Jump keys held ({B.held})")
    B.apply({"legs": {"move": "west"}}); B.e.advance(.1)
    check(B.held == {0x41} and (0.1, "up", 0x20) in B.hands.log and (0.1, "up", 0x44) in B.hands.log, "legs west: Right and Jump let go, Left held")
    B.apply({}); check(not B.held, "the legs channel dropped: everything it held let go")
    # item selection across ticks: digit 7 held one tick, lit becomes 7, then use
    ticks = []
    for _ in range(6):
        B.apply({"hand": {"item": "torch", "use": True}}); ticks.append(sorted(B.held, key=str)); B.e.advance(.1)
    check(ticks[0] == [0x37] and "L" not in ticks[0], f"tick 1: digit 7 held (a tap), no use before the slot is lit ({ticks[0]})")
    check(B.lit == 7 and any(t == ["L"] for t in ticks[1:]), f"later ticks: digit let go, slot 7 lit, use held ({ticks})")
    check(B.km.key_for(7) == 7, f"the digit's effect is learned in the keymap ({B.km.d})")
    B2 = Stand(profile={1: 10, 2: 9, 3: 3, 4: 4, 5: 5, 6: 6, 7: 2, 8: 8, 9: 7, 0: 1}, km=None); seq = []
    for _ in range(40):
        B2.apply({"hand": {"item": "torch", "use": True}}); seq.append(B2.lit); B2.e.advance(.1)
        if "L" in B2.held: break
    wheels = sum(1 for x in B2.hands.log if x[1] == "wheel")
    check("L" in B2.held and B2.lit == 7, f"a profile where digit 7 lights slot 2: the digit tried once, then the wheel, one step per tick, until 7 is lit ({wheels} notches; lit {seq[:8]}...)")
    B.apply({"hand": {"item": "sword", "use": True}, "legs": {"move": "east"}, "pointer": {"toward": "west", "far": True}})
    B.e.advance(.2); B.apply({"hand": {"item": "sword", "use": True}, "legs": {"move": "east"}, "pointer": {"toward": "west", "far": True}})
    pts = [x for x in B.hands.log if x[1] == "point"]
    check(pts and pts[-1][2][0] <= 728 - .25 * 1456 + 1, f"pointer far west: at least a quarter of the picture from me ({pts[-1][2]})")
    Bn = Stand(); Bn.lit = None; Bn.apply({"hand": {"item": "torch", "use": True}})
    check(not Bn.held and "no slot lit" in Bn.refusals[-1]["why"], "no slot lit (bag open, film claude_02): refused, no key, no crash")
    B.freeze("test"); check(not B.held and B.hands.log[-1][1] == "park", "freeze: every key let go, then parked")
    B3 = Stand(keys={k: v for k, v in KEYS.items() if k != "SmartSelect"}); B3.apply({"hand": {"look": True}})
    check(not B3.held and B3.refusals and "SmartSelect" in B3.refusals[-1]["why"], f"look with no readable auto-select key: refused, said ({B3.refusals[-1]['why'][:60]})")
    B4 = Stand(); B4.hands.dark = lambda k: k in (0x41, 0x44); B4.apply({"legs": {"move": "east"}, "hand": {"look": True}})
    check(B4.held == {0xA0} and "dark guard" in B4.refusals[-1]["why"] and any(x[1] == "allow look" for x in B4.hands.log),
          "the dark guard refuses the legs (said, not forced); the look passes as getting light (logged)")
    # run_loop: commands down from an inbox, events up, the stop order on exit
    import live, spine
    d = tempfile.mkdtemp(); inbox = os.path.join(d, "inbox.jsonl"); open(inbox, "w").close(); ev = []
    B5 = Stand(); B5.picture = lambda tag="": None
    lines = [dict(cmd="set_stance", name="light_pulse", p={"lasts": .4, "every": 1.0}), dict(cmd="set_stance", name="guard", p={"item": "sword"}),
             dict(cmd="set_task", name="go", p={"way": "east", "tiles": 5})]
    hit_at = [12]; n = [0]
    real_look = B5.look
    def look():
        n[0] += 1
        if n[0] == 3:
            with open(inbox, "a") as f: f.write("".join(json.dumps(x) + "\n" for x in lines))
        if n[0] == hit_at[0]: B5.life -= 15
        if n[0] == 30:
            with open(inbox, "a") as f: f.write(json.dumps(dict(cmd="stop")) + "\n")
        return real_look()
    B5.look = look
    L = live.run_loop(B5, mode="practice", hz=10, inbox=inbox, orders={}, emit=ev.append, board=spine.Board(os.path.join(d, "b.json")), keep=True)
    names = [e["event"] for e in ev]
    check("stance set" in names and "task set" in names, f"inbox commands reached the loop: {[e.get('unit') for e in ev if e['event'] in ('stance set', 'task set')]}")
    h = [e for e in ev if e["event"] == "hit"]
    check(h and h[0]["owner"] == "guard", f"a hit while guard held: guard owns it ({h[:1]})")
    check(any("look" in (c.get("hand") or {}) for _, c in L.cmds) and any((c.get("hand") or {}).get("item") == "sword" for _, c in L.cmds), "the pulse borrowed the hand, guard had it otherwise")
    check(names[-1] == "loop ended" and not B5.held and any(x[1] == "park" for x in B5.hands.log), f"stop: the stop order (default freeze) applied, nothing down ({names[-4:]})")
    # an error inside a tick: the stop order still runs, nothing left down
    B6 = Stand(); B6.picture = lambda tag="": None; B6.apply({"legs": {"move": "east"}})
    def boom(): raise RuntimeError("a reader broke")
    B6.look = boom; ev6 = []
    live.run_loop(B6, mode="practice", inbox=inbox + ".none", orders={}, emit=ev6.append, board=spine.Board(os.path.join(d, "b6.json")))
    # 20 Dec night: the smart cursor's box cannot be seen in a dark shaft. What was seen is kept across runs (gamepad), and a dig
    # that gets no outcome with it taken as on makes the body forget it (the unit's own miss is the check).
    import gamepad as _gp, holds as _h
    kept = _gp._SMART_KEPT; _gp._SMART_KEPT = os.path.join(d, "smart_state.json"); said = []
    try:
        _gp._smart["on"] = False; _gp._smart_keep("test"); _gp._smart["on"] = False
        check(_gp.smart_on(0, 1, grab=lambda box: (_ for _ in ()).throw(RuntimeError("no look in this test")), say=said.append) is True and "taken as on" in said[-1],
              f"a smart cursor seen on in an earlier run is taken as on without a look ({said[-1][:60]})")
        _gp.smart_forget("test"); check(_gp._smart_kept() is None and not _gp._smart["on"], "smart_forget: nothing kept, nothing believed")
        json.dump({"on": True, "at": time.time() - 4000, "how": "old"}, open(_gp._SMART_KEPT, "w")); check(_gp._smart_kept() is None, "a state kept over 30 minutes ago is not believed")
        class _B:
            forgot = None
            def smart_forget(self, why): _B.forgot = why
        class _L: body = _B()
        tk = _h.Dig(); tk.smart = True; _h.Dig.on_miss(tk, _L); check(_B.forgot and "dig" in _B.forgot, f"a dig's miss with the smart cursor believed on forgets it ({_B.forgot})")
        _B.forgot = None; tk.smart = False; _h.Dig.on_miss(tk, _L); check(_B.forgot is None, "a dig refused for the smart cursor forgets nothing")
        check(all(getattr(c, "on_miss", None) for c in (_h.Dig, _h.Descend, _h.Tunnel)), "dig, descend and tunnel all reflect on a miss")
    finally: _gp._SMART_KEPT = kept
    # 20 Dec: a hit in the gap before a run's first tick was never reported (film claude_45: 66 -> 59 at .1 s). The run is told the
    # life the last run ended with; a lower first reading is a hit at the first tick; the life at its end is kept for the next run.
    ll = os.path.join(d, "last_life.json"); json.dump({"life": 66.0, "at": time.time()}, open(ll, "w")); B7 = Stand(km=km); B7.life = 59.0; ev7 = []
    live.run_loop(B7, mode="practice", hz=10, seconds=.5, inbox=inbox + ".none", orders={"hit": {"drop": []}}, emit=ev7.append, board=spine.Board(os.path.join(d, "b7.json")), last_life=ll)
    h7 = [e for e in ev7 if e.get("event") == "hit"]
    check(len(h7) == 1 and "66 -> 59" in h7[0]["seen"] and json.load(open(ll))["life"] == 59.0, f"a hit before the first tick is reported against the last run's life, and the life is kept for the next ({[e.get('seen') for e in h7]})")
    json.dump({"life": 66.0, "at": time.time() - 3600}, open(ll, "w")); B8 = Stand(km=km); B8.life = 59.0; ev8 = []
    live.run_loop(B8, mode="practice", hz=10, seconds=.3, inbox=inbox + ".none", orders={"hit": {"drop": []}}, emit=ev8.append, board=spine.Board(os.path.join(d, "b8.json")), last_life=ll)
    check(not [e for e in ev8 if e.get("event") == "hit"], "a life kept an hour ago is not a baseline: no hit said")
    check(not B6.held and ev6[-1]["event"] == "loop ended" and "a reader broke" in ev6[-1]["why"], f"an exception: frozen, nothing down ({ev6[-1]['why']})")
    # the dark allowance: information makes it allowed. Night, dark round me; the dark guard (paper) blocks every key but the look
    import loop, holds
    def night_run(pulse, rise):
        B = Stand(); B.rise = rise; B.picture = lambda tag="": None; B.hands.dark = lambda k: k != 0xA0
        L = loop.Loop(B, *holds.make(), mode="practice", clock=B.now, board=spine.Board(os.path.join(d, "n.json")))
        if pulse: L.set_stance("light_pulse", every=1.0, lasts=.4)
        L.set_stance("guard", item="sword"); L.set_task("go", way="east", tiles=50); downs = []
        for _ in range(35):
            B.look(); L.tick(); downs.append(set(B.held)); B.e.advance(.1)
        return B, L, downs
    B, L, downs = night_run(True, .3); allows = [x for x in B.hands.log if x[1] == "allow dark"]
    check(len(allows) == 4 and all(x[2] == 1.4 for x in allows) and any({"L", 0x44} <= h for h in downs) and not any(e["event"] == "stance broken" for e in L.events),
          f"a look that showed the ground: allowance renewed once per pulse ({len(allows)} pulses judged in 3.5 s, {allows[0][2]} s each), then sword and legs act in the dark")
    B, L, downs = night_run(True, 0.0)
    al = [x for x in B.hands.log if x[1] == "allow dark"]; br = [e for e in L.events if e["event"] == "stance broken" and e["unit"] == "light_pulse"]
    check(al and all(x[2] == 1.5 for x in al) and br and "twice in a row" in br[0]["seen"] and any("dark guard" in r["why"] for r in B.refusals),
          f"a look that showed nothing: looked again at once and longer (1.5 s for the legs, {len(al)} time(s)); the second miss in a row is 'stance broken: light_pulse' and the guard blocks again")
    B, L, downs = night_run(False, .3)
    check(not any(x[1] == "allow dark" for x in B.hands.log) and not any(0x44 in h for h in downs) and any("dark guard" in r["why"] and "68" in r["why"] for r in B.refusals),
          "no light_pulse held at night: no allowance, the legs stay blocked (23 Dec: the guard's swing alone passes, as defence)")
    # the game's own slot bindings first (20 Dec, the player's profile: slot 1 = mouse side button X2, digit 1 = slot 10)
    class Bound(Stand):
        def __init__(self, **kw):
            super().__init__(keys=dict(KEYS, Hotbar1="X2", Hotbar10=0x31), profile={d: (10 if d == 1 else d or 10) for d in range(10)}, **kw)
            real = self.hands.down
            def down(k, on):
                real(k, on)
                if on and k == "X2": self.lit = 1
            self.hands.down = down
    Bb = Bound(); Bb.lit = 7; held = []
    for _ in range(5):
        Bb.apply({"hand": {"item": "sword", "use": True}}); held.append(sorted(Bb.held, key=str)); Bb.e.advance(.1)
    check(held[0] == ["X2"] and Bb.lit == 1 and any("L" in h for h in held[1:]) and not any(0x31 in h for h in held),
          f"slot 1 by its binding (side button X2), never digit 1 (bound to slot 10 here): {held}")
    Bf = Bound(); Bf.lit = 7; Bf.hands.down = lambda k, on, real=bodies.PaperHands.down.__get__(Bf.hands): real(k, on)   # the button does nothing
    for _ in range(12): Bf.apply({"hand": {"item": "sword", "use": True}}); Bf.e.advance(.1)
    check(1 in Bf.bound_failed and any("did not light slot 1" in r["why"] for r in Bf.refusals) and any(x[1] == "wheel" or x[2] == 0x31 for x in Bf.hands.log),
          "a binding seen not to light its slot: said, then the keymap and the wheel (the closed loop on lit decides)")
    # guard side=auto: the nearest enemy when the reading is known; unknown = today's rule (the side given before, or east)
    import holds
    class L_: pass
    L_.body, L_.events = Stand(), []; g = holds.Guard()
    p0 = g.want(L_, 0, side="auto")["pointer"]["toward"]
    L_.body.enemy = [{"side": "west", "tiles": 4.0, "up": 0.0, "moving": "toward"}, {"side": "east", "tiles": 9.0, "up": 1.0, "moving": "still"}]
    p1 = g.want(L_, 0)["pointer"]["toward"]; p2 = g.want(L_, 0, side="east")["pointer"]["toward"]
    L_.body.enemy = None; p3 = g.want(L_, 0)["pointer"]["toward"]
    check((p0, p1, p2, p3) == ("east", "west", "east", "east"), f"guard side=auto: unknown -> east, known nearest west -> west, side=east given -> east, unknown again -> keeps the last side (east): {(p0, p1, p2, p3)}")
    # heal (death 77): the game's Quick Heal key by the profile, one tick; the guard's hand back the tick after
    import loop
    def heal_run(keys=KEYS, gain=20.0):
        B = Stand(keys=keys); B.life = 20.0; B.lit = 1; B.picture = lambda tag="": None
        real = B.hands.down
        def down(k, on, real=real):
            real(k, on)
            if on and k == 0x48: B.life += gain
        B.hands.down = down
        L = loop.Loop(B, *holds.make(), mode="practice", clock=B.now, board=spine.Board(os.path.join(d, "h.json")))
        L.set_stance("guard", item="sword", side="east")
        for _ in range(4): B.look(); L.tick(); B.e.advance(.1)      # the guard first faces its side (walk key tap, use let go), then swings
        r = L.set_task("heal"); cmds = []
        for _ in range(17):
            B.look(); c = L.tick(); cmds.append((sorted(B.held, key=str), c)); B.e.advance(.1)       # (keys held after the tick, its commands)
        return B, L, r, cmds
    B, L, r, cmds = heal_run()
    done = [e for e in L.events if e["event"] == "done" and e["unit"] == "heal"]
    check(r["event"] == "task set" and cmds[0][1].get("hand", {}).get("press") == "QuickHeal" and cmds[0][1]["hand"].get("for") == "defence" and cmds[0][0] == [0x48],
          f"heal: the profile's QuickHeal key down on the first tick ({cmds[0]})")
    check((cmds[1][1].get("hand") or {}).get("item") == "sword" and cmds[1][0] == ["L"] and done and "20 -> 40" in done[0]["seen"],
          f"the next tick: the key up, the guard's hand command back ({cmds[1][1].get('hand')}); done: {done[0]['seen'] if done else None}")
    B, L, r, cmds = heal_run(gain=0.0)
    miss = [e for e in L.events if e["event"] == "no outcome" and e["unit"] == "heal"]
    check(miss and "cooldown" in miss[0]["seen"] and "bag" in miss[0]["seen"] and miss[0]["seconds"] <= 1.6, f"no rise: no outcome by 1.5 s, the causes named, none guessed ({miss[0]['seen'] if miss else None})")
    B, L, r, cmds = heal_run(keys={k: v for k, v in KEYS.items() if k != "QuickHeal"})
    check(r["event"] == "refused" and "QuickHeal" in r["why"] and not any(x[2] == 0x48 for x in B.hands.log if x[1] == "down"), f"no QuickHeal bound: refused, said ({r['why'][:90]})")
    # descend (rewritten 20 Dec night, the player's notes): footing read first, then STRAIGHT DOWN and still; sides only on a stall
    # 21 Dec night: descend now makes its own light when the light on me is low (the stand-in's default is dark: .05). These cases
    # test the digging itself, so they run lit (bright .5); the dark cases follow them.
    def descend_run(sink, hit_at=None, ticks=140, feet=None, bright=.5, torch_lights=None, water_at=None):
        B = Stand(); B.picture = lambda tag="": None; B.yy = 0.0; B.y = lambda: B.yy; B.feet = list(feet or []); B.asked = 0
        B.bright = bright; B.wet = False
        if torch_lights is not None:                                 # a use tap with the Torch (slot 7) lit: the light round me rises
            down0 = B.hands.down
            def down(k, on):
                down0(k, on)
                if on and k == "L" and B.lit == 7: B.bright = torch_lights; B.taps_torch = getattr(B, "taps_torch", 0) + 1
            B.hands.down = down
        read0 = B.reading
        B.reading = lambda name: readers.Reading(name, {"under": B.wet, "bubbles": 7 if B.wet else 0}, True, "stand-in", 0.0, None) if name == "water" else read0(name)
        def footing():
            B.asked += 1; return B.feet.pop(0) if B.feet else None
        B.footing = footing
        L = loop.Loop(B, *holds.make(), mode="practice", clock=B.now, board=spine.Board(os.path.join(d, "d.json")))
        if hit_at is not None: L.set_orders({"hit": {"stances": [["guard", {"side": "east"}]]}})     # an order with no task of its own
        r = L.set_task("descend", tiles=4); ptrs = []; legs = []
        for i in range(ticks):
            B.look(); c = L.tick(); B.e.advance(.1)
            if c.get("legs"): legs.append((i, c["legs"].get("move"), bool((c.get("hand") or {}).get("use"))))
            if (c.get("hand") or {}).get("use"): ptrs.append(c["pointer"]["toward"]); B.yy += sink
            if hit_at is not None and i == hit_at: B.life -= 15
            if water_at is not None and B.yy >= water_at: B.wet = True
            if not L.task: break
        return B, L, r, ptrs, legs
    two = {"tiles": 2, "edges": [3.0], "margin": 3.0, "nudge": None, "need": 0.0}; three = {"tiles": 3, "edges": [-8.0, 8.0], "margin": 2.0, "nudge": "east", "need": 2.0}
    B, L, r, ptrs, legs = descend_run(.1, feet=[two])
    done = [e for e in L.events if e["event"] == "done" and e["unit"] == "descend"]
    check(r["event"] == "task set" and done and ptrs and set(ptrs) == {"down"} and not legs and B.asked == 1 and "2 tiles" in done[0]["seen"] and any(x[1] == "smart cursor confirm" for x in B.hands.log),
          f"descend on two tiles, sinking: the pointer straight down all the way, legs still, done on the drop ({done[0]['seen'] if done else L.events[-1]}; pointers {sorted(set(ptrs))}, legs {legs})")
    B, L, r, ptrs, legs = descend_run(.1, feet=[three, two])
    done = [e for e in L.events if e["event"] == "done" and e["unit"] == "descend"]
    check(done and len(legs) == 2 and all(w == "east" and not use for _, w, use in legs) and B.asked == 2 and set(ptrs) == {"down"} and "3 tiles" in done[0]["seen"] and "1 step" in done[0]["seen"],
          f"descend on three tiles: one .2 s step the short way (east), nothing dug meanwhile, read again (two), then straight down ({done[0]['seen'] if done else L.events[-1]}; legs {legs})")
    B, L, r, ptrs, legs = descend_run(.1, feet=[three, three, three])
    done = [e for e in L.events if e["event"] == "done" and e["unit"] == "descend"]
    check(done and len(legs) == 4 and B.asked == 3 and "2 step" in done[0]["seen"], f"still on three after two steps: no third step, it digs as it stands ({done[0]['seen'] if done else L.events[-1]}; legs {len(legs)} ticks)")
    B, L, r, ptrs, legs = descend_run(.1)
    done = [e for e in L.events if e["event"] == "done" and e["unit"] == "descend"]
    check(done and not legs and set(ptrs) == {"down"} and "box not seen" in done[0]["seen"], f"the box not seen (dark): no step, straight down, said ({done[0]['seen'] if done else L.events[-1]})")
    B, L, r, ptrs, legs = descend_run(0.0, feet=[two])
    miss = [e for e in L.events if e["event"] == "no outcome" and e["unit"] == "descend"]
    first_side = next((i for i, p in enumerate(ptrs) if p != "down"), None)
    check(miss and all(k in miss[0]["seen"] for k in holds.Descend.DIRS) and "nothing changed" in miss[0]["seen"] and miss[0]["seconds"] < 6 and set(ptrs) == set(holds.Descend.DIRS) and first_side is not None and first_side >= 24,
          f"descend, never sinking: straight down for {holds.Descend.STALL} s first (the first side at use-tick {first_side}), then each side once, no outcome naming them ({miss[0]['seen'][:150] if miss else L.events[-1]}, {miss[0]['seconds'] if miss else None} s)")
    # 21 Dec night, the quiz's five stalls: in the dark descend makes its own light first (the torch to hand, one use tap beside me,
    # the pick back), then digs; never stuck for lack of a torch while one is on the bar
    B, L, r, ptrs, legs = descend_run(.1, feet=[two], bright=.05, torch_lights=.5, ticks=200)
    done = [e for e in L.events if e["event"] == "done" and e["unit"] == "descend"]
    downs = [x for x in B.hands.log if x[1] == "down"]
    check(done and getattr(B, "taps_torch", 0) == 1 and "lights made 1" in done[0]["seen"] and ("down", 0x37) in [(x[1], x[2]) for x in downs],
          f"descend in the dark: one torch placed first (slot 7 lit, one use tap), then dug to the end ({done[0]['seen'] if done else L.events[-1]})")
    B, L, r, ptrs, legs = descend_run(.1, feet=[two], bright=.05, torch_lights=.05, ticks=260)
    ev = [e for e in L.events if e.get("unit") == "descend" and e["event"] in ("done", "no outcome")]
    check(ev and getattr(B, "taps_torch", 0) <= holds.Descend.GIVE_UP and "lights made 0" in ev[0]["seen"],
          f"descend in the dark where a torch raises nothing: tried at most {holds.Descend.GIVE_UP} times, said, dug on ({ev[0]['seen'][:200] if ev else L.events[-1]})")
    B, L, r, ptrs, legs = descend_run(.1, feet=[two], water_at=1.5)
    miss = [e for e in L.events if e["event"] == "no outcome" and e["unit"] == "descend"]
    check(miss and "under water" in miss[0]["seen"] and "stopped at" in miss[0]["seen"] and B.yy < 2.0,
          f"descend into water (the breath meter shows): stops at once, says so ({miss[0]['seen'][:120] if miss else L.events[-1]})")
    B, L, r, ptrs, legs = descend_run(.02, hit_at=20, feet=[two])
    miss = [e for e in L.events if e["event"] == "no outcome" and e["unit"] == "descend"]
    check(miss and "a hit" in miss[0]["seen"] and miss[0]["seconds"] < 2.5 and (B.last_cmd.get("hand") or {}).get("item") == "sword", f"descend, a hit: lets go at once, the order's guard has the hand ({miss[0]['seen'] if miss else L.events[-2:]})")
    # the footing reader on made pictures (1920 x 1080; the box is the tile + 2 px each side; my body 20 px wide in the middle)
    import numpy as _np, units as _u
    def _pic(tile_left):
        a = _np.full((1080, 1920, 3), (60, 40, 30), _np.uint8); a[540 + 19:540 + 39, 960 + tile_left - 2:960 + tile_left + 18] = (230, 190, 60); return a
    got = {tl: _u.footing(_pic(tl)) for tl in (-13, -16, -8, -9, -7, -10, -6)}
    check([got[k]["tiles"] for k in (-13, -16, -10, -6)] == [2, 2, 2, 2] and [got[k]["tiles"] for k in (-8, -9, -7)] == [3, 3, 3],
          f"footing: two tiles unless my centre is within 2 px of a tile's middle ({ {k: v['tiles'] for k, v in got.items()} })")
    check((got[-9]["nudge"], got[-9]["need"], got[-7]["nudge"], got[-7]["need"]) == ("east", 1.0, "west", 1.0), f"footing on three: the step goes the short way ({got[-9]['nudge']} {got[-9]['need']} px, {got[-7]['nudge']} {got[-7]['need']} px)")
    check(_u.footing(_np.full((1080, 1920, 3), (60, 40, 30), _np.uint8)) is None, "footing with no box in the picture: None, not a guess")
    # 20 Dec, deaths 76 and 78: the guard of a body on the move points the way it goes; a hit while moving backs off, then hops
    class LL: pass
    Lx = LL(); G, Gg = holds.Go(), holds.Guard(); Lx.T = {"go": G}; Lx.task = {"name": "go"}; Lx.clock = lambda: 0.0
    class Bx:
        px = py = 0.0                 # my place: points east, tiles down (set by the tunnel walks below)
        def x(self): return self.px
        def y(self): return self.py
        def reading(self, n): return type("R", (), {"known": False, "value": None})()
        def knock(self, t, span=.4): return "west"           # thrown back west: the blow came from ahead (22 Dec night: only then the stand)
    Lx.body = Bx(); Lx.events = []; Lx.held = {}
    G.before(Lx, way="east", tiles=30)
    try: side = Gg.want(Lx, 0.0, item="sword")["pointer"]["toward"]
    except Exception as e: side = f"{type(e).__name__}: {e}"
    check(side == "east", f"guard with no side and no reading points the way the task goes ({side})")
    Lx.events = [{"event": "hit", "t": 2.0}]
    G.want(Lx, 1.0, G.before(Lx, way="east", tiles=30)); G.on_hit(Lx, 2.0)
    b = G.want(Lx, 2.1, dict(x=0.0, best=0.0)); m = G.want(Lx, 2.8, dict(x=0.0, best=0.0)); m2 = G.want(Lx, 5.2, dict(x=0.0, best=0.0)); a = G.want(Lx, 2.0 + G.BACK + G.FIGHT + .2, dict(x=0.0, best=0.0))
    check(m2 == {}, f"go after a hit: still standing 3 s after it (the stand is {G.FIGHT:g} s since 22 Dec, was 2.5) ({m2})")
    check(b["legs"]["move"] == "west" and m == {} and a["legs"]["move"] == "east" and a["legs"]["jump"], f"go after a hit: backs off ({b['legs']}), stands to fight ({m}), then on with a hop ({a['legs']})")
    Lx.events = []
    try: G.want(Lx, 6.0, G.before(Lx, way="east", tiles=2, jump="never", fight=0), way="east", tiles=2, jump="never", fight=0); G.seen(Lx, dict(x=0.0, best=0.0), way="east", tiles=2, jump="never", fight=0); okp = True
    except TypeError as e: okp = str(e)
    check(okp is True, f"go takes every one of its settings in before, want and seen ({okp})")      # 20 Dec: 'fight' crashed want live
    G.before(Lx, way="east", tiles=30)
    H = holds.Heal(); Lx.clock = lambda: 10.0; hb = H.before(Lx) if False else None
    H.t0, H.t1 = 10.0, None; pr = [bool(H.want(Lx, 10.0 + .12 * i, None)) for i in range(1, 6)]
    check(pr[0] and pr[1] and not pr[-1], f"heal presses its key in the first ticks even when the first tick comes late ({pr})")
    Tn = holds.Tunnel(); Bx.lit_is = lambda self, item: True; Bx.smart = lambda self, way: True; Lx.clock = lambda: 20.0
    p = dict(way="east", tiles=5, aim="up_east"); b0 = Tn.before(Lx, **p); w1 = Tn.want(Lx, 20.1, b0, **p); w2 = Tn.want(Lx, 20.2, b0, **p)
    check(w2.get("hand", {}).get("use") is True and w2.get("pointer") == {"toward": "up_east", "far": True} and w2.get("legs", {}).get("move") == "east",
          f"tunnel walks east while digging the way it points ({w2})")
    # 23 Dec, deaths 93 and 94: the legs of a stair walked into the dark with no pick at work
    hand = [None]; Bx.lit_is = lambda self, item: hand[0]
    gone = [(hand.__setitem__(0, v), Tn.want(Lx, 20.3 + i / 10, b0, **p))[1] for i, v in enumerate((None, False, True))]
    check(all("legs" not in w and w["hand"]["item"] == "pick" for w in gone[:2]) and gone[2].get("legs"), f"a digger's legs stop while its tool is out of its hand (slot unread, another slot), and go on with it ({gone})")
    Bx.lit_is = lambda self, item: True
    Bk = Stand(km=None); Bk.hands.paper = False; Bk.apply({"legs": {"move": "east", "jump": True}, "hand": {"item": "Sword", "use": True}}); h0 = set(Bk.held); time.sleep(Bk.LEGS_BLIND + .35); h1 = set(Bk.held)
    Bk.apply({"legs": {"move": "east"}}); h2 = set(Bk.held)
    check(len(h0) == 3 and h1 == {KEYS["MouseLeft"]} and h2 == {KEYS["Right"]} and any("no tick for" in r["why"] for r in Bk.refusals),
          f"a tick held up for {Bk.LEGS_BLIND:g} s lets the leg keys go, not the hand; the next tick presses again ({h0} -> {h1} -> {h2})")
    Bk.let_go()
    try: okt = Tn.seen(Lx, b0, **p)[0] is False
    except Exception as e: okt = f"{type(e).__name__}: {e}"
    check(okt is True, f"tunnel that gained nothing is not done ({okt})")
    # 21 Dec, Journey window: "done" three times, none a tunnel (two walks over open ground, one flight on the wings out of a shaft)
    def tunnel_walk(place, aim=None, tiles=4, secs=8.0):
        """place(t) -> (tiles east, tiles down) at t seconds after the start; -> (done, seen text, any jump asked)."""
        T2 = holds.Tunnel(); q = dict(way="east", tiles=tiles, **({"aim": aim} if aim else {})); Lx.clock = lambda: 30.0
        Bx.px = Bx.py = 0.0; bb = T2.before(Lx, **q); jumped = False; t = 0.0
        while t <= secs:
            Bx.px, Bx.py = place(t)[0] * holds.TILE, place(t)[1]
            w = T2.want(Lx, 30.0 + t, bb, **q); jumped = jumped or bool(w.get("legs", {}).get("jump"))
            r = T2.seen(Lx, bb, **q)
            if r[0] or T2.budget == 0.0: break
            t += .1
        Bx.px = Bx.py = 0.0; return r[0], r[1], jumped
    dug = lambda t: (int(t / .8) * 1.0, 0.0)                       # a column breaks every .8 s: stand, then one tile on
    okd, sawd, jd = tunnel_walk(dug)
    check(okd is True and not jd, f"a tunnel dug level (stood, then through, 4 times) is done, and it never jumps while it stands digging ({sawd}; jump {jd})")
    okw, saww, _ = tunnel_walk(lambda t: (5.0 * t, 0.0))
    check(okw is False and "NOT a tunnel" in saww, f"walking 4 tiles over open ground with the pick out is not a tunnel ({saww})")
    okf, sawf, _ = tunnel_walk(lambda t: (int(t / .8) * 1.0, -6.0 if t > 1.0 else 0.0))
    check(okf is False and "depth" in sawf and "NOT a tunnel" in sawf, f"leaving my depth (6 tiles up: the wings) is not a level tunnel ({sawf})")
    oku, sawu, _ = tunnel_walk(lambda t: (int(t / .8) * 1.0, -int(t / .8) * 1.0), aim="up_east")
    check(oku is True, f"a stair dug up_east that rises as far as it goes is done ({sawu})")
    okd, sawd, _ = tunnel_walk(lambda t: (1.0 * t, 1.5 * t), aim="up_east", tiles=30)
    check(okd is False and "WENT DOWN on aim 'up_east'" in sawd and "nothing solid was in reach" in sawd,
          f"an up aim walked down through open space (23 Dec, a cave slope, +23 tiles) ends at once and says so ({sawd})")
    # 23 Dec 15:09 (film claude_85): a stair sent east got 2.3 s of its 5 on the asked aim (the smart cursor's check, 2.9 s, counted as
    # digging), its one tap of the toggle came only after every aim, and the third aim walked 41 tiles west
    def stair_try(on_after=None, idle=()):
        """A wall that breaks only with the toggle tapped `on_after` times (None: never); use not down in the `idle` (from, to) seconds.
        -> (done, seen text, [(what, seconds dug on the asked aim before it)], move keys asked, taps)."""
        class Bs(Bx):
            last_cmd = {}; taps = 0; keys = {"MouseLeft": "L"}; held = set(); lit = False
            def lit_is(self, item): return True
            def smart(self, way): clk[0] += 2.9; return False                 # blocks, box not confirmed
            def smart_tap(self, why=""): self.taps += 1; turns.append(("tap", round(dug[0], 1))); return True
            def smart_proved(self, how=""): pass
        class Ls: pass
        clk, turns, dug, moves = [60.0], [], [0.0], set(); Ly = Ls(); Ly.body = B3 = Bs(); Ly.T, Ly.task, Ly.events, Ly.held = {}, {"name": "tunnel"}, [], {}
        Ly.clock = lambda: clk[0]; Ly._emit = lambda ev, **k: turns.append((k["why"].split("-> ")[-1], round(dug[0], 1))) if ev == "tunnel turned" else None
        T3 = holds.Tunnel(); q = dict(way="east", tiles=4, aim="up_east"); bb = T3.before(Ly, **q); t0 = clk[0]; n = 0.0
        while clk[0] - t0 < T3.budget and clk[0] - t0 < 60:
            w = T3.want(Ly, clk[0], bb, **q); B3.last_cmd = w; moves.add((w.get("legs") or {}).get("move"))
            use = bool((w.get("hand") or {}).get("use")) and not any(a <= clk[0] - t0 < b for a, b in idle); B3.held = {"L"} if use else set()
            r = T3.seen(Ly, bb, **q)
            if r[0] or T3.budget == 0.0: break
            clk[0] += .1
            if use and w["pointer"]["toward"] == "up_east": dug[0] += .1
            if use and on_after is not None and B3.taps == on_after: n += .1; B3.px, B3.py = int(n / .8) * holds.TILE, -int(n / .8) * 1.0
        return r[0], r[1], turns, moves - {None}, B3.taps
    okn, sawn, tn_, mv, tp = stair_try()
    check(okn is False and mv == {"east"} and "up_west" not in sawn and "nothing changed where I dug" in sawn and "tiles east" in sawn and tp % 2 == 0,
          f"a stair sent east where nothing breaks never walks west: it ends, says what it tried and where, the toggle as found ({tp} taps; keys {mv}; {sawn[-420:]})")
    check(tn_[0][0] == "tap" and abs(tn_[0][1] - 5.0) <= .25 and [d for w_, d in tn_ if w_ == "up"] and abs([d for w_, d in tn_ if w_ == "up"][0] - 10.0) <= .4,
          f"the asked aim gets its 5 s of digging (the cursor's check does not count), the toggle's tap and 5 s more, before straight up ({tn_})")
    tn2 = stair_try(idle=((4.0, 7.0),))[2]
    check(tn2[0][0] == "tap" and abs(tn2[0][1] - 5.0) <= .3, f"3 s with the button not down do not count as digging ({tn2[:1]})")
    okt3, sawt3, tn3, _, _ = stair_try(on_after=1)
    check(okt3 is True and "found OFF" in sawt3 and not [1 for w_, _d in tn3 if w_ == "up"], f"the smart cursor off, box not confirmed: the tap comes on the asked aim and the stair is dug there ({sawt3[-200:]})")
    Gj = holds.Go(); Lx.clock = lambda: 40.0; bj = Gj.before(Lx, way="east", tiles=8)
    for i in range(30): Bx.px = (0.0 if i < 15 else (i - 15) * .5 * holds.TILE); Gj.want(Lx, 40.0 + i * .1, bj, way="east", tiles=8)
    sj = Gj.seen(Lx, bj, way="east", tiles=8)[1]; Bx.px = 0.0
    check(Gj.jumped >= 1 and f"{Gj.jumped} jumps" in sj, f"go reports every jump it started, also after it got on again ({sj})")
    # 21 Dec: asked 6 tiles I went 11.4-12.4 (stills). A body that runs 12 tiles/s, obeys a tick late and coasts 3 tiles: where do I stand?
    def go_run(tiles):
        Gs = holds.Go(); Lx.clock = lambda: 50.0; Bx.px = 0.0; bs = Gs.before(Lx, way="east", tiles=tiles); v = 0.0; x = 0.0; t = 0.0; keys = []
        while t < 8.0:
            Bx.px = x * holds.TILE; w = Gs.want(Lx, 50.0 + t, bs, way="east", tiles=tiles); keys.append(bool(w.get("legs", {}).get("move")))
            if Gs.seen(Lx, bs, way="east", tiles=tiles)[0]: break
            held = keys[-2] if len(keys) > 1 else False                       # the key acts a tick late
            v = min(12.0, v + 4.0) if held else max(0.0, v - 4.0); x += v * .1; t += .1
        Bx.px = 0.0; return x, Gs.seen(Lx, bs, way="east", tiles=tiles)[1] if False else (Gs.stopped, Gs.presses, round(t, 1))
    ends = {n: go_run(n) for n in (1, 3, 6, 12)}
    check(all(n <= x <= n + 3.0 and st[0] for n, (x, st) in ends.items()),
          "go on a body that runs 12 tiles/s and coasts: ends standing, at or up to 3 tiles past what was asked (a crude body: the live stills are the measure) (" + ", ".join(f"{n}: {x:.1f} after {st[2]} s, {st[1]} press(es)" for n, (x, st) in ends.items()) + ")")
    Gg.turned = False; Gg.on_hit(Lx, 2.0); check(Gg.turned is False, "guard on the move does not turn round on a hit")
    Lx.task = None; Gg.on_hit(Lx, 2.0); check(Gg.turned is True, "guard standing turns round on a hit")
    # 22 Dec night (holds.Guard, the turn as the frames show it: player_10 1806 s, player_12 856 and 858 s): no use running, one tick of
    # the walk key with use up faces me; with a use running, use stays held and the walk key is held across that use's end
    Gf = holds.Guard(); seq = {}
    def tick_g(t, **kw):
        w = Gf.want(Lx, t, item="sword", **kw); Lx.body.last_cmd = w; seq[round(t, 1)] = w; return w
    f0 = tick_g(20.0, side="east"); f1 = tick_g(20.1, side="east"); f2 = tick_g(20.2, side="east")
    check(f0["hand"]["use"] is False and (f0.get("legs") or {}).get("move") == "east" and f0["legs"].get("jump") is False and f0["legs"].get("for") == "defence" and f1["hand"]["use"] is True and "legs" not in f1
          and f2["hand"]["use"] is True and "legs" not in f2,
          "guard, first swing of a hold (no use running): one tick of the walk key toward the side with use up, then the swing; no walk key after (" + str((f0.get("legs"), f1["hand"]["use"], f2["hand"]["use"])) + ")")
    for t in (20.3, 20.4, 20.5, 20.6, 20.7, 20.8, 20.9): tick_g(t, side="east")
    Gf.on_hit(Lx, 21.0); T = [tick_g(21.0 + i / 10, side="east") for i in range(8)]
    legs_ = [w.get("legs", {}).get("move") for w in T]
    k = legs_.index(None) if None in legs_ else len(legs_)
    check(all(w["hand"]["use"] is True for w in T) and all(w["pointer"]["toward"] == "west" for w in T) and k >= 1 and set(legs_[:k]) == {"west"}
          and legs_.count("east") <= 1 and legs_[-1] is None,
          "guard turned round by a hit: use kept held (no release), pointer west, the walk key west across the running use's end, then one tick away (east: away after the hit), then none (" + str(legs_) + ")")
    w1 = Gg.want(Lx, 9.0, item="sword", side="east"); w2 = Gg.want(Lx, 9.1, item="sword", side="east", sure=True)
    check(w1["pointer"]["toward"] == "west" and w2["pointer"]["toward"] == "east",
          "after a hit a named side is turned round, unless the caller is sure of it (a wall at my back): then it stays (" + w1["pointer"]["toward"] + ", " + w2["pointer"]["toward"] + ")")
    # the short memory of the last lit look (core/scene.py): kept from the brightest picture, shifted as I move, gone after KEEP s
    import scene, numpy as np
    class Sc(Stand):
        held_scene = True                                                     # the stand-in's "scene" reader holds (the real one does not yet)
        def reading(self, name):
            if name == "scene":
                v = self.mem.now(self.now(), self.xx) if getattr(self, "mem", None) else None
                return readers.Reading(name, v, v is not None and self.held_scene, "stand-in", None, None)
            return super().reading(name)
        xx = 0.0
        def x(self): return self.xx
    def ground(h):                                                            # a lit picture: level ground, a rise of h at dx 2..4
        a = np.zeros((720, 1280, 3), np.uint8); tw, th, cx, fy = scene.geometry(a); a[int(fy):, :] = 90
        if h: a[int(fy - h * th):, int(cx + 1.5 * tw):int(cx + 4.5 * tw)] = 90
        return a
    def go_run(h, keep_known=True, wait=0.0, speed=4.0):
        B = Sc(); B.held_scene = keep_known; B.picture = lambda tag="": None; B.mem = scene.Memory(); B.mem.take(ground(h), 0.0, 0.0)
        B.e.advance(wait); L = loop.Loop(B, *holds.make(), mode="practice", clock=B.now, board=spine.Board(os.path.join(d, "s.json")))
        L.set_task("go", way="east", tiles=20); jumps = []
        for i in range(12):
            B.look(); L.tick(); jumps.append((round(B.xx / holds.TILE, 2), 0x20 in B.held)); B.e.advance(.1)
            if not L.task: break
            B.xx += speed * holds.TILE * .1
        return B, L, jumps
    B, L, j = go_run(2)
    first = next((x for x, up in j if up), None)
    check(first is not None and first < 1.0, f"a remembered step of 2 tiles at dx 2: jumped at {first} tiles, before contact (before 1.5 tiles), not after being stopped ({j[:5]})")
    B, L, j = go_run(2, keep_known=False)
    check(not any(up for x, up in j[:6]), f"the same step with the reading unknown (reader not proven): as today, no early jump ({j[:5]})")
    B, L, j = go_run(2, wait=scene.KEEP + .5)
    check(not any(up for x, up in j[:6]) and B.reading("scene").value is None, f"a memory older than KEEP ({scene.KEEP} s): unknown, no early jump")
    B, L, j = go_run(8)
    ev = [e for e in L.events if e["event"] == "no outcome" and e["unit"] == "go"]
    check(ev and "wall of +" in ev[0]["seen"] and ev[0]["seconds"] <= .2, f"a wall above my jump ahead: go ends with no outcome that names it ({ev[0]['seen'][:80] if ev else L.events[-2:]})")
    a = ground(2); a[:, int(640 + 2.5 * 1280 / 120):int(640 + 3.5 * 1280 / 120)] = 0
    s = scene.read(a)
    check(s["ground"][3] is None and scene.step_ahead(s, 1, 6) == ("step", 2, 2), f"an unlit column is unknown, never flat (dx 3: {s['ground'][3]})")
    s2 = scene.read(np.zeros((720, 1280, 3), np.uint8)); check(s2["lit"] is None and scene.step_ahead(s2, 1) is None, "nothing lit: no ground, no step")
    # light_pulse hands the brightest picture of each judged look to the body's memory (a reference, no copy)
    Bl = Sc(); Bl.rise = .3; Bl.picture = lambda tag="": None; got = []
    Bl.remember = lambda a, t, x: got.append((id(a), round(t, 2)))
    pics = {}
    def frame_at():
        a = np.full((4, 4, 3), int(Bl.now() * 10) % 255, np.uint8); pics[id(a)] = a; return a
    Bl.e.frame = frame_at
    real_look = Bl.look
    def look2(): real_look(); Bl.a = Bl.e.frame(); return Bl.fast
    Bl.look = look2
    Ll = loop.Loop(Bl, *holds.make(), mode="practice", clock=Bl.now, board=spine.Board(os.path.join(d, "p.json")))
    Ll.set_stance("light_pulse", every=1.0, lasts=.4)
    for _ in range(25): Bl.look(); Ll.tick(); Bl.e.advance(.1)
    check(len(got) >= 2 and all(i in pics for i, _ in got), f"light_pulse: one picture per judged look handed to the memory ({len(got)} looks in 2.5 s, times {[t for _, t in got]})")
    # explore (21 Dec night): walks only on the lit floor ahead (body.view), the torch in hand in the dark, a torch tap every trail
    # tiles, ends standing with the reason. A stand-in that runs 4 tiles/s while the walk key is held, its view told by the test.
    class Ex(Stand):
        def __init__(self, codes, **kw):
            super().__init__(**kw); self.xx = 0.0; self.codes = codes; self.wet = False; self.views = True; self.bright = .5
        def x(self): return self.xx
        def y(self): return 0.0
        def view(self):
            if not self.views: return None
            k = int(self.xx / holds.TILE); h0 = self.codes(k) if isinstance(self.codes(k), int) else 0     # heights from my feet
            E = [(c - h0 if isinstance(c, int) else c) for c in (self.codes(k + d) for d in range(1, 10))]
            return dict(t=self.now(), x=self.xx, y=0.0, E=E, W=["dark"] * 9, things=[])
        mm = None                    # the minimap's witness (holds.wet_now): None = the reading unknown; else f(body) -> True/False/None
        def reading(self, name):
            if name == "water": return readers.Reading(name, {"under": self.wet, "bubbles": 6 if self.wet else 0}, True, "stand-in", 0.0, None)
            if name == "wet" and self.mm is not None:
                v = self.mm(self); return readers.Reading(name, {"wet": v, "depth": "waist" if v else None, "why": "stand-in"}, True, "stand-in", 0.0, None)
            return super().reading(name)
    def ex_run(codes, ticks=150, wet_at=None, dark=False, views=True, **target):
        B = Ex(codes); B.picture = lambda tag="": None; B.views = views
        if dark: B.bright = .05
        L = loop.Loop(B, *holds.make(), mode="practice", clock=B.now, board=spine.Board(os.path.join(d, "x.json")))
        r = L.set_task("explore", way="east", **target); keys = []
        for i in range(ticks):
            B.look(); L.tick(); keys.append(sorted(B.held, key=str)); B.e.advance(.1)
            if 0x44 in B.held: B.xx += .4 * holds.TILE
            if 0x41 in B.held: B.xx -= .2 * holds.TILE
            if wet_at is not None and B.xx / holds.TILE >= wet_at and 0x41 not in B.held: B.wet = True
            if wet_at is not None and B.wet and 0x41 in B.held and 0x20 in B.held: B.wet = False
            if not L.task: break
        end = [e for e in L.events if e["event"] in ("done", "no outcome") and e["unit"] == "explore"]
        return B, L, r, keys, (end[0] if end else None)
    B, L, r, keys, e = ex_run(lambda k: 0, tiles=12)
    check(e and e["event"] == "done" and "12 tiles done" in e["seen"] and e["seen"].startswith("explore east: +1") and not any(0xA0 in k for k in keys),
          f"explore on lit level ground: done at 12 tiles, no torch out where it is lit ({e and e['seen']})")
    B, L, r, keys, e = ex_run(lambda k: 0 if k < 20 else "water", tiles=60)
    check(e and e["event"] == "done" and "water ahead at" in e["seen"] and B.xx / holds.TILE < 20 and not B.wet,
          f"explore: water in the lit view ends it, standing before it ({e and e['seen']}; at {B.xx / holds.TILE:.1f}, the water at 20)")
    B, L, r, keys, e = ex_run(lambda k: 0 if k < 15 else "deep", tiles=60)
    check(e and e["event"] == "done" and "pit deeper than 6" in e["seen"] and B.xx / holds.TILE < 15, f"explore: a pit deeper than 6 ends it before the lip ({e and e['seen']})")
    B, L, r, keys, e = ex_run(lambda k: 0 if k < 15 else 8, tiles=60)
    check(e and e["event"] == "done" and "wall above my jump" in e["seen"], f"explore: a rise of 8 is a wall ({e and e['seen']})")
    B, L, r, keys, e = ex_run(lambda k: min(12, max(0, (k - 10) // 2 * 1)) if k < 40 else 12, tiles=30)
    check(e and "wall" not in e["seen"], f"explore: a stair of 1s up to 12 is not a wall, each column judged against the one before ({e and e['seen']})")
    lit = {"to": 6}
    def moving_light(k): return 0 if k < lit["to"] else "dark"
    B, L, r, keys, e = ex_run(moving_light, tiles=40, dark=True, ticks=60)
    check(any(0xA0 in k for k in keys) and B.xx / holds.TILE < lit["to"], f"explore: the light ahead ends: Smart Select held (the torch out), no step into the dark (at {B.xx / holds.TILE:.1f}, lit to {lit['to']})")
    check(e and "stays unlit with the torch in hand" in e["seen"], f"explore: still dark with the torch out: ends, 'unknown is not floor' ({e and e['seen']})")
    Bm = Ex(lambda k: 0); Bm.bright = .05; Bm.picture = lambda tag="": None
    def follow(k): return 0 if k < int(Bm.xx / holds.TILE) + 6 else "dark"          # the torch in hand lights 6 ahead wherever I am
    Bm.codes = follow; Lm = loop.Loop(Bm, *holds.make(), mode="practice", clock=Bm.now, board=spine.Board(os.path.join(d, "x2.json")))
    Lm.set_task("explore", way="east", tiles=40, trail=13); km = []
    for i in range(200):
        Bm.look(); Lm.tick(); km.append(sorted(Bm.held, key=str)); Bm.e.advance(.1)
        if 0x44 in Bm.held: Bm.xx += .4 * holds.TILE
        if not Lm.task: break
    taps = sum(1 for a, b in zip(km, km[1:]) if "L" in b and "L" not in a)
    em = [x for x in Lm.events if x["event"] == "done" and x["unit"] == "explore"]
    check(em and "40 tiles done" in em[0]["seen"] and taps >= 2 and all(0xA0 in k for k in km if "L" in k),
          f"explore in the dark with the torch in hand: 40 tiles, a torch tap (use with Smart Select held) every 13 ({taps} taps; {em and em[0]['seen']})")
    B, L, r, keys, e = ex_run(lambda k: 0 if k < 30 else "dark", tiles=60, wet_at=5)
    check(e and e["event"] == "no outcome" and "fell into water" in e["seen"] and any(0x41 in k and 0x20 in k for k in keys),
          f"explore: under water (the breath meter): swims back the way it came with jump held, then no outcome that says so ({e and e['seen']})")
    B, L, r, keys, e = ex_run(lambda k: 0, tiles=60, views=False, ticks=40)
    check(e and e["event"] == "no outcome" and "unreadable" in e["seen"] and not any(0x44 in k for k in keys),
          f"explore: no view at all: not a step, no outcome after {holds.Explore.VIEW_WAIT} s ({e and e['seen']})")
    # ride (21 Dec night): the way held while mounted; ends on no gain and on the breath meter
    def ride_run(per_tick, wet_at=None, ticks=60, tiles=40):
        B = Ex(lambda k: 0); B.picture = lambda tag="": None
        L = loop.Loop(B, *holds.make(), mode="practice", clock=B.now, board=spine.Board(os.path.join(d, "r.json")))
        L.set_task("ride", way="east", tiles=tiles); keys = []
        for i in range(ticks):
            B.look(); L.tick(); keys.append(sorted(B.held, key=str)); B.e.advance(.1)
            if 0x44 in B.held: B.xx += per_tick * holds.TILE
            if wet_at is not None and i >= wet_at: B.wet = True
            if not L.task: break
        end = [x for x in L.events if x["event"] in ("done", "no outcome") and x["unit"] == "ride"]
        return keys, (end[0] if end else None)
    keys, e = ride_run(3.0)
    check(e and e["event"] == "done" and not any(0x20 in k for k in keys), f"ride at 30 tiles/s: done at 40, the way held, never a jump ({e and e['seen']})")
    keys, e = ride_run(0.0)
    check(e and e["event"] == "no outcome" and "no gain" in e["seen"] and e["seconds"] <= 2.0, f"ride with no gain (off the track): ends within 2 s, says so ({e and e['seen']})")
    keys, e = ride_run(1.0, wet_at=5)
    check(e and e["event"] == "no outcome" and "under water" in e["seen"], f"ride: the breath meter ends it ({e and e['seen']})")
    # T1, 22 Dec (claude_65: 4 walks into the desert lake, two STARTED in it; god mode hides the breath meter): the minimap's "wet"
    # (waist deep or more) in go / explore / ride. A body that runs .4 tiles a tick on the way key, backs .2 a tick on the other.
    def wet_run(unit, mm, ticks=120, breath=None, **target):
        B = Ex(lambda k: 0); B.picture = lambda tag="": None; B.mm = mm; rows = []
        L = loop.Loop(B, *holds.make(), mode="practice", clock=B.now, board=spine.Board(os.path.join(d, "w.json")), trace=rows.append)
        L.set_task(unit, **target); keys = []; reads = []
        for i in range(ticks):
            B.look(); L.tick(); keys.append(sorted(B.held, key=str)); B.e.advance(.1); reads.append(mm(B) if mm else None)
            if 0x44 in B.held: B.xx += .4 * holds.TILE
            if 0x41 in B.held: B.xx -= .2 * holds.TILE
            if breath is not None: B.wet = breath(B)
            if not L.task: break
        end = [x for x in L.events if x["event"] in ("done", "no outcome") and x["unit"] == unit]
        return B, keys, reads, (end[0] if end else None), rows
    tx = lambda B: B.xx / holds.TILE
    for unit, tg in (("go", dict(way="east", tiles=20)), ("explore", dict(way="east", tiles=20)), ("ride", dict(way="east", tiles=20))):
        B, keys, reads, e, rows = wet_run(unit, lambda B: True, **tg)
        check(e and e["event"] == "no outcome" and "in water: waist deep" in e["seen"] and "not started" in e["seen"] and len(keys) <= 3
              and not any(0x44 in k or 0x41 in k for k in keys), f"T1 {unit}: a start while wet (2 reads) is refused at once, no key ({len(keys)} ticks; {e and e['seen'][:110]})")
    B, keys, reads, e, rows = wet_run("go", lambda B: True if B.e.t < .05 else False, way="east", tiles=8)
    check(e and e["event"] == "done" and len(keys) > 3, f"T1 go: ONE wet read at the start holds one tick, then the walk goes on ({e and e['seen'][:90]})")
    B, keys, reads, e, rows = wet_run("go", lambda B: tx(B) >= 5.0, way="east", tiles=20)
    k1 = next(i for i, r in enumerate(reads) if r)
    stop = next((i for i in range(k1, len(keys)) if 0x44 not in keys[i]), None)
    check(stop is not None and stop - k1 <= 2 and any(0x41 in k and 0x20 in k for k in keys[k1:]) and e and e["event"] == "no outcome"
          and "walked into water (waist deep by the minimap)" in e["seen"] and "back out west" in e["seen"] and tx(B) < 5.0,
          f"T1 go: wet on the way stops within 2 ticks ({stop - k1 if stop is not None else None}), backs out the way it came with jump, ends out of it ({tx(B):.1f}; {e and e['seen'][:120]})")
    check(all(r["vitals"].get("wet") is not None for r in rows) and any((r["vitals"]["wet"] or [None])[0] is True for r in rows),
          f"T1 the trace row of every tick carries the wet reading ({[r['vitals'].get('wet') for r in rows[k1:k1 + 2]]})")
    B, keys, reads, e, rows = wet_run("go", lambda B: True if 3.0 <= tx(B) < 3.4 else False, way="east", tiles=20)
    check(e and e["event"] == "done" and e["seen"].startswith("+2"), f"T1 go: one wet read mid-walk (a flicker) does not stop it ({e and e['seen'][:90]})")
    B, keys, reads, e, rows = wet_run("explore", lambda B: tx(B) >= 5.0, way="east", tiles=20)
    k1 = next(i for i, r in enumerate(reads) if r); stop = next((i for i in range(k1, len(keys)) if 0x44 not in keys[i]), None)
    check(stop is not None and stop - k1 <= 2 and e and e["event"] == "no outcome" and "fell into water (waist deep by the minimap)" in e["seen"] and tx(B) < 5.0,
          f"T1 explore: wet on the way: stops within 2 ticks, swims back, says so ({e and e['seen'][:120]})")
    B, keys, reads, e, rows = wet_run("ride", lambda B: tx(B) >= 5.0, way="east", tiles=20)
    check(e and e["event"] == "no outcome" and "in water: waist deep" in e["seen"], f"T1 ride: wet on the way ends it ({e and e['seen'][:90]})")
    # the breath meter's swim-out still ends: head under from 5 tiles on (and the minimap wet there too, or unknown)
    for mm, say in ((lambda B: tx(B) >= 5.0, "minimap wet there too"), (None, "minimap unknown")):
        B, keys, reads, e, rows = wet_run("go", mm, breath=lambda B: tx(B) >= 5.0, way="east", tiles=20)
        check(e and e["event"] == "no outcome" and "walked into water" in e["seen"] and tx(B) < 5.0 and len(keys) < 120,
              f"T1 go: the breath meter's swim-out still ends ({say}; {len(keys)} ticks; {e and e['seen'][:100]})")
    # None changes nothing: a reader that always says "cannot tell" gives the same keys and outcome as no reading at all
    r0 = wet_run("go", None, way="east", tiles=20); r1 = wet_run("go", lambda B: None, way="east", tiles=20)
    r2 = wet_run("go", None, breath=lambda B: tx(B) >= 5.0, way="east", tiles=20); r3 = wet_run("go", lambda B: None, breath=lambda B: tx(B) >= 5.0, way="east", tiles=20)
    check(r0[1] == r1[1] and r0[3]["seen"] == r1[3]["seen"] and r2[1] == r3[1] and r2[3]["seen"] == r3[3]["seen"],
          f"T1 go: wet None (cannot tell) changes nothing, dry and in the breath meter's water ({r1[3]['seen'][:60]} | {r3[3]['seen'][:60]})")
    # never "done" or "standing" while wet: a finished walk read again with the minimap wet
    Bw = Ex(lambda k: 0); Bw.picture = lambda tag="": None
    class Lw: body = Bw; clock = staticmethod(Bw.now); places = None
    g = holds.Go(); bw = g.before(Lw, way="east", tiles=1); Bw.xx = 2.0 * holds.TILE; g.stopped = True
    ok0 = g.seen(Lw, bw, way="east", tiles=1); Bw.mm = lambda B: True; ok1 = g.seen(Lw, bw, way="east", tiles=1)
    check(ok0[0] is True and "standing" in ok0[1] and ok1[0] is False and "standing" not in ok1[1] and "IN WATER" in ok1[1],
          f"T1 go: never 'done' or 'standing' while wet ({ok0[1][:50]} -> {ok1[1][:90]})")
    Bt = Stand(); Bt.apply({"hand": {"look": True, "use": True}}); h1 = set(Bt.held); Bt.e.advance(.1); Bt.apply({"hand": {"look": True, "use": True}}); h2 = set(Bt.held)
    check(h1 == {0xA0} and h2 == {0xA0, "L"}, f"hand look+use: Smart Select first, the use (left button) only once it is down ({h1}, {h2})")
    print("loop_test stand: ALL OK" if ok else "loop_test stand: SOMETHING IS WRONG"); return ok


FILM14 = os.path.join(VIDEOS, "claude_14.mkv")
SHOWN14 = dict(hits=(1.2,), dead=8.85)             # film seconds where claude_14 shows them. By eye (20 Dec night): the hearts all go dark at
                                                    # 8.83 (the death; "You were slain" only readable from about 11.9, the old reader's time)
FILM20, DEAD20 = os.path.join(VIDEOS, "claude_20.mkv"), 21.2   # death 77: every heart dark from 21.20 by eye, the text fades in after
FIRST14 = [dict(cmd="tell", name="names", value={"1": "Hurtful Wooden Sword", "2": "Heavy Candy Cane Pickaxe", "7": "Torch"}),
           dict(cmd="set_stance", name="light_pulse", p={}), dict(cmd="set_stance", name="guard", p={"item": "sword", "side": "east"}),
           dict(cmd="set_task", name="go", p={"way": "west", "tiles": 30})]


def replay():
    """claude_14 (the first live run, deaths 73-74) through run_loop with the live run's first commands and orders, 10 ticks a
    second, keys on paper. Live, the loop felt nothing (it read preflight's one picture). Here it must feel what the film shows."""
    import live, spine, holds
    ok = True
    def check(good, what):
        nonlocal ok; ok = ok and bool(good); print(("ok   " if good else "BAD  ") + what)
    d = tempfile.mkdtemp(); ev = []
    body = bodies.loop_body(film=FILM14, start=0.0, keys=bodies.bindings() or KEYS)
    body.picture = lambda tag="": f"(film at {body.now():.1f} s)"
    readers_told = dict(readers._told)
    try: L = live.run_loop(body, mode="film", hz=10, seconds=20, inbox=os.path.join(d, "none"), orders=dict(holds.PLAYER_ORDER, **{"stance failed": {"drop": []}}), emit=ev.append,   # a film never answers my keys: a failed stance must not end the replay
                          
                           board=spine.Board(os.path.join(d, "b.json")), keep=True, first=FIRST14)
    finally: readers._told.clear(); readers._told.update(readers_told)
    rate = len(L.cmds) / 20.0                       # the film's own frame times jitter (.067 / .133 s, a dropped frame): count ticks
    check(9.5 <= rate <= 10.5, f"{len(L.cmds)} ticks in 20 s of film: {rate:.1f} a second")
    hits = [e["t"] for e in ev if e["event"] == "hit"]; dead = [e["t"] for e in ev if e["event"] == "dead"]
    for h in SHOWN14["hits"]:
        check(any(abs(t - h) <= 1.0 for t in hits), f"the hit the film shows at {h} s raised within 1 s (hits at {hits})")
    check(dead and abs(dead[0] - SHOWN14["dead"]) <= 1.0, f"the death the film shows at {SHOWN14['dead']} s raised within 1 s ({dead})")
    after = [x for x in body.hands.log if dead and x[0] > dead[0] and x[1] in ("down", "point", "wheel", "allow dark", "smart cursor confirm")]
    check(dead and not after, f"nothing sent after the death ({after[:3]})")
    check(not [e for e in ev if e["event"] in ("senses lost", "too slow")], "the film's senses and speed were enough (no 'senses lost', no 'too slow')")
    # the live fault itself: the eyes return one picture (preflight's, 20 Dec) while the film runs on. The loop must stop acting.
    body2 = bodies.loop_body(film=FILM14, start=0.0, keys=bodies.bindings() or KEYS); body2.picture = lambda tag="": "(stale)"
    one = body2.eyes.frame().copy(); body2.eyes.frame = lambda: one; ev2 = []
    try: live.run_loop(body2, mode="film", hz=10, seconds=4, inbox=os.path.join(d, "none"), orders=holds.PLAYER_ORDER, emit=ev2.append,
                       board=spine.Board(os.path.join(d, "b2.json")), first=FIRST14)
    finally: readers._told.clear(); readers._told.update(readers_told)
    lost = [e for e in ev2 if e["event"] == "senses lost"]
    check(lost and lost[0]["t"] <= 2.0 and "has not changed" in lost[0].get("why", ""), f"one picture for ever (the live fault): 'senses lost' by 2 s ({lost[:1]})")
    # death 77 (claude_20): 21 s alive at 5 life (one heart, the reader's lowest), then the death. "dead" within 1 s, none before it
    body3 = bodies.loop_body(film=FILM20, start=0.0, keys=bodies.bindings() or KEYS); body3.picture = lambda tag="": "(film)"; ev3 = []
    try: live.run_loop(body3, mode="film", hz=10, seconds=24, inbox=os.path.join(d, "none"), orders={}, emit=ev3.append,
                       board=spine.Board(os.path.join(d, "b3.json")))
    finally: readers._told.clear(); readers._told.update(readers_told)
    dead3 = [e["t"] for e in ev3 if e["event"] == "dead"]
    check(dead3 and DEAD20 <= dead3[0] <= DEAD20 + 1.0, f"claude_20: the death the film shows at {DEAD20} s raised within 1 s ({dead3}); none in the 21 s at low life before it")
    print("loop_test replay: ALL OK" if ok else "loop_test replay: SOMETHING IS WRONG"); return ok


FILM18 = os.path.join(VIDEOS, "claude_18.mkv")


def replay18(seconds=40.0):
    """Death 76 (claude_18): after the respawn I ran east into a group with the sword pointed WEST (my guess from the picture before).
    The film through the loop body at 10 ticks a second (nothing sent); at each hit the film shows: the side `guard side=auto` would
    point (the reading "enemy" when known, else the old rule: the last hit's side / the side given), what the enemy reader saw
    (its hint while it does not hold), and the side I pointed live (west)."""
    import holds, enemy
    body = bodies.loop_body(film=FILM18, start=0.0, keys=bodies.bindings() or KEYS); body.picture = lambda tag="": "(film)"
    class L: pass
    L.body, L.events = body, []; g = holds.Guard(); g.side = "west"; last = None; rows = []
    while body.now() < seconds:
        try: body.look()
        except EOFError: break
        v = body.vitals(); life = v.get("life"); t = body.now()
        if life is not None and last is not None and life <= last - 3 and not v.get("slain"):
            L.events.append(dict(event="hit", t=t))
            r = body.reading("enemy"); hint = body.fast.get("enemy")
            auto = g.want(L, t, item="sword", side="auto")["pointer"]["toward"]
            rows.append((t, last, life, auto, "known" if r.known else "unknown", enemy.line(hint)[7:] if hint is not None else "no pictures"))
        if life is not None: last = life
        body.eyes.advance(.1) if hasattr(body.eyes, "advance") else None
    print("claude_18 (death 76): at each hit, the guard's side with side=auto; live I pointed west")
    for t, a, b, auto, k, h in rows:
        print(f"  {t:5.1f} s  life {a:.0f} -> {b:.0f}  auto: {auto:5s} (reading {k})  reader saw: {h}")
    print(f"loop_test replay18: {len(rows)} hits shown (a report, not a pass mark: the reading does not hold yet)" if rows else "loop_test replay18: no hit found")
    return bool(rows)


LIVE_PICS = ("20261220_173912_look.png", "20261220_174147_loop.png", "20261220_174256_look.png")   # 1920 x 1080, the live game of 20 Dec


def timing(limit=.1, n=30):
    """Ticks (look + the loop's tick: vitals, stances, task) on stored live pictures, after 3 warm-up ticks: each at most `limit` s.
    The live grab itself (GDI, about 16-30 ms) is not in it: offline it cannot be measured."""
    import time, loop, holds, spine
    import numpy as np
    from PIL import Image
    pics = [np.asarray(Image.open(os.path.join(HERE, "runs", p)).convert("RGB")) for p in LIVE_PICS]
    class Pics(Eyes):
        def frame(self): return pics[int(round(self.t * 10)) % len(pics)]
    e = Pics(); B = bodies.LoopBody(e, bodies.PaperHands(e.now), keys=KEYS, keymap=None, names={"1": "Hurtful Wooden Sword", "7": "Torch"})
    B.picture = lambda tag="": "(timing)"
    L = loop.Loop(B, *holds.make(), mode="practice", clock=B.now, board=spine.Board(os.path.join(tempfile.mkdtemp(), "b.json")), max_dt=.3)
    L.set_stance("light_pulse"); L.set_stance("guard", item="sword", side="east"); L.set_task("go", way="west", tiles=30)
    import scene; scene.OUT = os.path.join(tempfile.mkdtemp(), "last_lit.jpg")      # never the real runs/last_lit.jpg from a test
    took, sc = [], []
    for i in range(n + 3):
        t0 = time.perf_counter(); B.look(); L.tick(); took.append(time.perf_counter() - t0); e.advance(.1)
        if "scene" in B.cost: sc.append(B.cost.pop("scene"))
    took = took[3:]; worst = max(took)
    # the stored pictures change life from one to the next: the loop feels a hit and freezes (no order), so light_pulse is rarely
    # judged here. The look's own cost is measured directly: body.remember on each stored live picture, as light_pulse calls it.
    B.eyes.film = False                                              # the write is part of a live look
    for i, p in enumerate(pics * 3):
        B.cost.pop("scene", None); B.remember(p, float(i), 0.0); sc.append(B.cost["scene"])
    ws = max(sc); good_sc = worst + ws <= limit
    print(("ok   " if good_sc else "BAD  ") + f"a look's scene (read + runs/last_lit.jpg): {1000 * sum(sc) / len(sc):.0f} ms each, worst {1000 * ws:.0f}, "
          f"once per look; the worst tick with it {1000 * (worst + ws):.0f} ms (at most {1000 * limit:.0f})")
    good = worst <= limit and good_sc
    print(("ok   " if worst <= limit else "BAD  ") + f"a tick on stored live pictures: median {1000 * sorted(took)[len(took) // 2]:.0f} ms, worst {1000 * worst:.0f} ms (at most {1000 * limit:.0f}); last parts {dict((k, round(1000 * v, 1)) for k, v in B.cost.items())} ms")
    print("loop_test timing: ALL OK" if good else "loop_test timing: SOMETHING IS WRONG"); return good


def film(name, which, hz=10.0):
    """The loop over a whole film, in mode film (PaperHands: nothing sent). which: default ({} = freeze on a hit) or player
    (holds.PLAYER_ORDER). After a freeze the harness (as the pilot) says found() only once its cause is over: the next tick for a
    hit, the respawn for a death; the loop itself never un-freezes. The bar's names are
    given as a pilot told them in the live check (sword 1, pick 2, torch 7)."""
    import live, spine, holds
    os.makedirs(OUT, exist_ok=True); d = tempfile.mkdtemp()
    body = bodies.loop_body(film=os.path.join(VIDEOS, name + ".mkv"), start=0.0, keys=bodies.bindings() or KEYS,
                            names={"1": "Wooden Sword", "2": "Pickaxe", "7": "Torch"})   # the bar as a pilot told it (live check, 20 Dec)
    body.picture = lambda tag="": f"(film {name} at {body.now():.1f} s)"
    orders = {} if which == "default" else holds.PLAYER_ORDER; ev = []
    pending = []                     # the harness plays the pilot: after a freeze it says found only once the cause is over
    def emit(e):
        ev.append(e)
        if e["event"] == "frozen": pending[:] = [e["why"]]
    real_look = body.look
    def look():
        f = real_look()
        if pending and L_[0] is not None:
            v = body.vitals()
            if pending[0] != "dead" or (not v["slain"] and v["life"]):          # dead: only after the respawn (no death text, life read)
                L_[0].found(f"film harness: {pending[0]} over, watching on (paper)"); pending.clear()
        return f
    body.look = look
    L_ = [None]
    import loop as loopmod
    real = loopmod.Loop.__init__
    def init(self, *a, **k): real(self, *a, **k); L_[0] = self
    loopmod.Loop.__init__ = init
    try: L = live.run_loop(body, mode="film", hz=hz, inbox=os.path.join(d, "none"), orders=orders, emit=emit, board=spine.Board(os.path.join(d, "b.json")), keep=True)
    finally: loopmod.Loop.__init__ = real
    res = dict(film=name, which=which, events=ev, cmds=[(t, c) for t, c in L.cmds], sent=body.hands.log[-3000:])
    json.dump(res, open(os.path.join(OUT, f"{name}_{which}.json"), "w"), default=str); print(f"{name} {which}: {len(ev)} events, {len(L.cmds)} ticks -> {OUT}")


def short(c):
    """One tick's merged commands in a few words."""
    out = []
    if c.get("legs"): out.append(f"legs {c['legs'].get('move')}" + (" jump" if c["legs"].get("jump") else ""))
    h = c.get("hand") or {}
    if h.get("look"): out.append("look")
    elif h: out.append(f"{h.get('item')}" + (" use" if h.get("use") else ""))
    if c.get("pointer"): out.append(f"point {c['pointer'].get('toward')}" + (" far" if c["pointer"].get("far") else ""))
    return ", ".join(out) or "nothing"


def table():
    import collections
    for name in ("claude_01", "claude_02"):
        try: D, P = (json.load(open(os.path.join(OUT, f"{name}_{w}.json"))) for w in ("default", "player"))
        except OSError: print(f"{name}: no results (run film first)"); continue
        hd = [e for e in D["events"] if e["event"] in ("hit", "dead")]; hp = [e for e in P["events"] if e["event"] in ("hit", "dead")]
        print(f"{name}: {len(hd)} hits/deaths raised (default), {len(hp)} (player's order)")
        for e in hp:
            t = e["t"]; win = [c for tt, c in P["cmds"] if t < tt <= t + 2.0]
            cnt = collections.Counter(short(c) for c in win).most_common(3)
            after = [x for x in P["events"] if t <= x["t"] <= t + 3.0 and x["event"] in ("order applied", "refused", "task set", "no outcome", "done", "stance broken", "body refused")]
            print(f"  t {t:6.1f}  {e['event']} {e.get('seen', '')}  owner {e.get('owner')}  | default: freeze  | player: "
                  + "; ".join(f"{k} x{n}" for k, n in cnt) + "  | " + "; ".join(f"{x['event']} {x.get('unit', '')} {(x.get('why') or x.get('seen') or '')}"[:70] for x in after[:4]))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["stand"]: sys.exit(0 if stand() else 1)
    elif a[:1] == ["film"]: film(a[1], a[2], float(a[a.index("--hz") + 1]) if "--hz" in a else 10.0)
    elif a[:1] == ["table"]: table()
    elif a[:1] == ["replay"]: sys.exit(0 if replay() else 1)
    elif a[:1] == ["timing"]: sys.exit(0 if timing() else 1)
    elif a[:1] == ["replay18"]: sys.exit(0 if replay18() else 1)
    else: print(__doc__)
