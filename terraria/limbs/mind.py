"""mind.py   the middle layer: the troubleshooting loop (troubleshoot.Loop) inside the body, between the reflexes (0.04 s) and me (10-60 s).

    fall  >  breath  >  life  >  fight  >  MIND  >  the skill                      (body.py, with MIND=1)

The player, 19 Dec: "say for troubleshooting, you need to decide where to go next but actually you are in the dark or have some other
problems, how does that problem mechanistically gets routed to your brain?" Before this, it did not: the body stabbed blindly for 1.2 s
and went on, and I heard of it only when the order ended ("danger: dead"), as one line.

What the mind does each tick:
1. Reads the world in the brains' language (game_obs.Seer: State -> percept.Obs) and lets the loop keep its belief and its open causes.
2. Acts on what its causes cover, with the body's own hands: light it (the body places the torch: lamp()), step out so my body stops hiding
   the attacker, back to the light, back onto ground I crossed, keep away from a shooter. Seen creatures stay the fight reflex's.
3. Keeps a budget for trouble (the player's rule: no result in time means something is wrong). Trouble = a cause other than "a creature
   I can see" or "nothing". It ASKS me when the trouble outlasts BUDGET seconds, costs more than LOSS of my life, or needs an act the
   body cannot do alone (wall off a side, dig in). The question goes up as a file (decider.py: q_N.json) and the body does NOT stop:
   the reflexes and the mind go on while I think.
4. My answer (a_N.json, decider.py next ASK N LETTER why...):
     A  carry on: the trouble gets a new budget
     B  back: walk back over ground I crossed, toward where this order began, until the trouble is gone
     C  dig in / D  stop: the order ends with that answer as its reason, and I give the next order
   No answer within PATIENCE seconds: the order ends with "call: could not explain: ..." (the old way, but with the whole picture).
"""
import dataclasses, json, os, time
from decider import put
from game_obs import Seer
from troubleshoot import Loop
from world import Intent, TORCH

ASK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ask")     # where questions go up and answers come back
BUDGET, LOSS, PATIENCE, CALM, LEVEL = 8.0, .25, 60.0, 3.0, 4.0                       # s of trouble; share of full life; s to wait for me; s of quiet = trouble over; rows apart that still count as my level
EASY = ("none", "seen foe", "harmless", "false reading")                  # beliefs the reflexes handle (a false reading: carry on)
OWN = ("torch", "move", "hold_torch")                                     # acts the mind does with the body's hands; the rest need a skill or me


class Mind:
    def __init__(self, weapon=None, ask_dir=None, say=print, clock=time.time):
        self.see = Seer(weapon=weapon, mode="hold"); self.loop = Loop(); self.dir, self.say, self.clock = ask_dir or ASK, say, clock
        self.trouble = None; self.quiet_t = None; self.q = None; self.n = 0; self.call = None; self.back = False
        self.asked = self.answered = 0; self.log = []; self.need = None

    # ---- one tick ---------------------------------------------------------------------------------------------------------
    def step(self, s, body):
        """-> an Intent for this tick, or None (the skill goes on)."""
        o = self.see.obs(s); o = dataclasses.replace(o, seen=[f for f in o.seen if abs(f.dy) < LEVEL])     # the loop's world is one line: a creature far above or below is not on it
        a = self.loop.step(o); belief = self.loop.belief
        self.track(o, a, belief, s)
        self.listen(body)
        if self.back and body.home_x is not None:
            if abs(s.x - body.home_x) > 1.0 and self.trouble:
                return Intent(side=1 if body.home_x > s.x else -1)
            self.back = False
        if a.name == "torch":                                                    # the body knows where a torch holds: lamp() places it now
            body.next = min(body.next, s.t); body.close_torch = s.t + 3; body.keep = TORCH
            return None
        if a.name in ("move", "hold_torch") and belief not in EASY:
            return self.see.intent(a)
        return None

    def track(self, o, a, belief, s):
        bad = belief not in EASY or a.name not in OWN + ("swing", "wait", "task")
        if bad:
            if self.trouble is None:
                self.trouble = dict(t=o.t, life=o.life, belief=belief, tried={}); self.say(f"mind: {belief}: {self.loop.why}")
            self.trouble["belief"] = belief; self.quiet_t = None
            tr = self.trouble["tried"]; tr[a.name] = tr.get(a.name, 0) + 1
        elif self.trouble is not None:
            self.quiet_t = self.quiet_t if self.quiet_t is not None else o.t
            if o.t - self.quiet_t > CALM:
                self.log.append(("solved", round(o.t - self.trouble["t"], 1), self.trouble["belief"])); self.trouble = None; self.quiet_t = None
        need = a.name not in OWN + ("swing", "wait", "task")
        self.need = (self.need if self.need and self.need[0] == a.name else (a.name, o.t)) if need and self.trouble else None
        if self.trouble is not None and self.q is None and self.call is None:
            T = self.trouble; why = None
            if o.t - T["t"] > BUDGET: why = f"not solved in {BUDGET:.0f} s"
            elif T["life"] - o.life > LOSS * s.full: why = f"cost {T['life'] - o.life:.0f} life"
            elif self.need and o.t - self.need[1] > 2.0: why = f"I need to {self.need[0]} for 2 s now, which the body cannot do alone"
            if why: self.ask(o, why)

    # ---- up and down ------------------------------------------------------------------------------------------------------
    def ask(self, o, why):
        belief, causes = self.loop.explain(o); T = self.trouble
        seen = ", ".join(f"{f.name} at {f.dx:+.1f},{f.dy:+.1f}" for f in o.seen) or "nothing"
        text = (f"TROUBLE ({why}). Belief: {belief}. Causes: " + "; ".join(f"{k}: {v[0]} ({v[1]})" for k, v in causes.items())
                + f". Tried: {T['tried']}. Life {T['life']:.0f} -> {o.life:.0f} in {o.t - T['t']:.0f} s. Light near me {o.light_near:.1f}, torches {o.torch_n}."
                + f" Seen: {seen}. Walls {o.walls[-1]:.0f} W / {o.walls[1]:.0f} E. Drops: {[(round(h[0]), round(h[1])) for h in o.hazards] or 'none'}."
                + " Answer A carry on, B back over crossed ground, C dig in (ends the order), D stop (ends the order).")
        self.n += 1; os.makedirs(self.dir, exist_ok=True); name = f"{int(self.clock() * 1000)}_{self.n}"
        put(os.path.join(self.dir, f"q_{name}.json"), text); self.q = dict(name=name, t=self.clock()); self.asked += 1
        self.say(f"mind asks: {text}")

    def listen(self, body):
        if self.q is None: return
        f = os.path.join(self.dir, f"a_{self.q['name']}.json")
        try:
            ans = json.load(open(f, encoding="utf8"))
        except (OSError, ValueError):
            if self.clock() - self.q["t"] > PATIENCE:
                self.call = f"call: could not explain: {self.trouble['belief'] if self.trouble else 'trouble'} (no answer in {PATIENCE:.0f} s)"; self.q = None
            return
        self.q = None; self.answered += 1; pick = ans.get("pick", "D")[:1]; self.say(f"mind heard: {pick} {ans.get('why', '')}")
        if pick == "A" and self.trouble: self.trouble.update(t=body.s.t, life=body.s.life)
        elif pick == "B": self.back = True; self.trouble and self.trouble.update(t=body.s.t, life=body.s.life)
        elif pick == "C": self.call = f"call: brain says dig in ({ans.get('why', '')})"
        else: self.call = f"call: brain says stop ({ans.get('why', '')})"
