"""goals.py   the planner's goals as CONDITIONS, re-judged, with sources that are dropped when they cost more than they give.

    goals.py test        replays the player's Eye of Cthulhu run (docs/player_eye_run_2026-12-19.md) through the planner

Learnt from the player's run (19 Dec 2026, no deaths, 2 h 11 min):
- A goal is a few conditions that decide it, measured on my state: "15 hearts, a bow, good arrows, a platform" -> 95 % sure.
  Everything else (defence, hook, boots, potions) is WANTED, not needed: worth a try, never a reason to wait.
- Readiness is re-judged as the state changes ("given the time, I evaluated my situation again"): the goal starts when the
  NEEDED conditions hold, not when the wish list is complete.
- Each condition has sources (chests, fishing, crafting, a shop). A source that used up its time budget without delivering is
  dropped and the next one is tried (chests gave no mobility -> fishing); a wanted condition with no source left is dropped
  (hook: "too troublesome to look for more gems"); a needed one with no source left is a call to me.
- A NEEDED source over its time is not dropped by rule: it is escalated to me with the causes to tell apart (the player: "you could
  have been looking at the wrong places, or very bad luck, or your goal is somewhat wrong and needs readjustment"). I answer with
  resolve(): place (drop it, try another), luck (go on, budget extended once), estimate (a new time), goal (rethink the condition).
  Wanted sources are still dropped by budget, as the player dropped boots and the hook.
- A goal has a deadline. Past it, if a try is affordable and the means to start are there, TRY it, whatever is still unmet: "even if
  I have failed in 2 hours, it gives me real data to reflect upon" (they tried at the 2-hour mark and were more than prepared).
  The try is also how a wrong readiness model gets corrected: the fight measures readiness, my conditions only guess it.
"""
import sys
from dataclasses import dataclass, field


@dataclass
class Source:
    name: str
    minutes: float                      # what I expect it to take
    budget: float = None                # when I give up on it (default 2x the expectation)
    used: float = 0.0
    dropped: bool = False
    overdue: bool = False               # a needed source over its time, waiting for my verdict

    def __post_init__(self):
        self.budget = self.budget or 2 * self.minutes


@dataclass
class Cond:
    name: str
    test: object                        # state -> bool
    needed: bool = True                 # False: wanted (worth a try, never waited for)
    sources: list = field(default_factory=list)
    dropped: bool = False
    start: bool = False                 # without it there is nothing to try (the summon)

    def open_sources(self): return [s for s in self.sources if not s.dropped]


class Goal:
    def __init__(self, name, conds, deadline=None, try_ok=None):
        self.name, self.conds = name, conds; self.log = []; self.working = None
        self.deadline, self.try_ok = deadline, try_ok or (lambda s: True)       # minutes; state -> a failed try costs little enough

    def ready(self, state):
        return all(c.test(state) for c in self.conds if c.needed)

    def next(self, state, t):
        """-> (what to do, why). Called whenever the state changes, and at least every few minutes."""
        if self.ready(state):
            missing = [c.name for c in self.conds if not c.needed and not c.dropped and not c.test(state)]
            return "GO: " + self.name, "needed conditions hold" + (f"; not waiting for {', '.join(missing)}" if missing else "")
        if self.deadline is not None and t >= self.deadline and self.try_ok(state) and all(c.test(state) for c in self.conds if c.start):
            missing = [c.name for c in self.conds if c.needed and not c.test(state)]
            return "TRY: " + self.name, f"past the {self.deadline:.0f}-minute deadline; a try is real data (unmet: {', '.join(missing)})"
        todo = [c for c in self.conds if c.needed and not c.test(state)] + [c for c in self.conds if not c.needed and not c.dropped and not c.test(state)]
        for c in todo:
            late = [s for s in c.open_sources() if s.overdue]
            if late:
                s = late[0]
                return f"CHECK: {c.name} <- {s.name}", (f"{s.used:.0f} min against {s.minutes:.0f} expected. Wrong place (searched where it is rare?), "
                        "bad luck (searched enough ground at the expected rate?), wrong estimate, or the goal needs readjusting? resolve() with a verdict")
            srcs = c.open_sources()
            if not srcs:
                if c.needed:
                    return "CALL", f"{c.name}: every source tried and dropped, and the goal needs it"
                c.dropped = True; self.log.append((t, f"dropped the wish '{c.name}': no source left")); continue
            s = min(srcs, key=lambda s: s.minutes - s.used)
            return f"{c.name} <- {s.name}", f"{'needed' if c.needed else 'wanted'}; {s.budget - s.used:.0f} of {s.budget:.0f} min left on this source"
        return "WAIT", "nothing open"

    def spend(self, state, cond_name, source_name, minutes, t):
        """Minutes spent on a source; a source over its budget that has not delivered is dropped."""
        c = next(c for c in self.conds if c.name == cond_name); s = next(s for s in c.sources if s.name == source_name)
        s.used += minutes
        if s.used >= s.budget and not c.test(state) and not s.overdue:
            if c.needed:
                s.overdue = True; self.log.append((t, f"escalated '{s.name}' for '{c.name}' after {s.used:.0f} min"))
            else:
                s.dropped = True; self.log.append((t, f"dropped the source '{s.name}' for '{c.name}' after {s.used:.0f} min"))

    def resolve(self, cond_name, source_name, verdict, t, minutes=None):
        """My verdict on an escalated source: 'place' (drop it), 'luck' (go on, once more its budget), 'estimate' (new expected minutes),
        'goal' (the condition was wrong: it stops being needed, and I rethink the goal)."""
        c = next(c for c in self.conds if c.name == cond_name); s = next(s for s in c.sources if s.name == source_name); s.overdue = False
        if verdict == "place": s.dropped = True
        elif verdict == "luck": s.budget = s.used + s.budget / 2
        elif verdict == "estimate": s.minutes = minutes; s.budget = s.used + 2 * minutes
        elif verdict == "goal": c.needed = False
        self.log.append((t, f"verdict on '{s.name}' for '{c.name}': {verdict}"))


def eye():
    """The Eye of Cthulhu as the player put it: 15 hearts, a bow, good arrows, a platform (needed); defence, hook, mobility, potions (wanted)."""
    return Goal("Eye of Cthulhu", [
        Cond("15 hearts", lambda s: s.get("hearts", 5) >= 15, True, [Source("caves: Life Crystals", 60)]),
        Cond("a bow", lambda s: s.get("bow", False), True, [Source("craft from wood or ore", 10), Source("chests", 30)]),
        Cond("good arrows", lambda s: s.get("arrows", 0) >= 200, True, [Source("chests and craft", 20), Source("shop", 10)]),
        Cond("an arena", lambda s: s.get("arena", False), True, [Source("platforms over the base", 5)]),
        Cond("the summon", lambda s: s.get("summon", False) or s.get("night_natural", False), True, [Source("6 lenses + an altar", 40)], start=True),
        Cond("defence 10", lambda s: s.get("defence", 0) >= 10, False, [Source("ore armour", 30)]),
        Cond("a hook", lambda s: s.get("hook", False), False, [Source("gems", 20)]),
        Cond("mobility", lambda s: s.get("mobility", False), False, [Source("chests", 30), Source("fishing", 20)]),
        Cond("potions", lambda s: s.get("potions", 0) >= 5, False, [Source("chests", 20)]),
    ], deadline=120, try_ok=lambda s: s.get("hearts", 5) >= 10)              # their 2 hours; an early boss lost costs little, but with 5 hearts the try teaches nothing


# what the film shows of the player's state over time (minutes -> changes); see docs/player_eye_run_2026-12-19.md
RUN = [(4, dict(hearts=5)), (10, dict(arrows=32)), (13, dict(hearts=7)), (27, dict(hearts=12)), (31, dict(hearts=17)), (36, dict(hearts=18)),
       (46, dict(arena=True)), (49, dict(mobility=True)), (70, dict(bow=True, defence=9, arrows=1279)), (81, dict(hearts=20)),
       (85, dict(potions=18)), (115, dict(summon=True)), (131, dict(defence=13))]


def test():
    g = eye(); st = {}; said = None
    for t in range(0, 132):
        for m, ch in RUN:
            if m == t: st.update(ch)
        do, why = g.next(st, t)
        if (do, why) != said:
            print(f"{t:4} min  {do:34} {why}"); said = (do, why)
        if do.startswith("GO"):
            print(f"\nready at minute {t}: the player summoned at about 129 (they say: 'I could have done it in 1 hour' had they optimized)"); break
    print("log:", g.log)
    g = eye(); st = dict(hearts=16, bow=True, arrows=300, arena=True)                 # dropping: the hook's gems and both mobility sources run out
    g.spend(st, "mobility", "chests", 60, 50); g.spend(st, "mobility", "fishing", 40, 60); g.spend(st, "a hook", "gems", 40, 60)
    print("after the budgets:", g.next(st, 60), g.log)
    g.spend(st, "the summon", "6 lenses + an altar", 80, 90); print("summon over its time:", g.next(st, 90))
    g.resolve("the summon", "6 lenses + an altar", "place", 91); print("after 'place':", g.next(st, 91))
    g = eye(); st = dict(hearts=16, arena=True, summon=True, arrows=40)                 # the deadline: no bow yet at 2 hours, a summon in hand
    print("minute 119:", g.next(st, 119)); print("minute 120:", g.next(st, 120))


if __name__ == "__main__":
    test() if sys.argv[1:] == ["test"] else print(__doc__)
