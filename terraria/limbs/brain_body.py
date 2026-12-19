"""brain_body.py [SEEDS] [SECONDS]   (FOES=20)   the brains drive the body: fighter.Fighter and troubleshoot.Loop, through game_obs.Seer, in the
tile practice world (world.py: its own physics, light and creatures, MELEE: a fresh character with a sword) beside standing still.
The brains were built in two other simulators (fightsim.py, scenarios.py); this is the first time they meet the body's own State and
Intent, so a failure here is a gap between the simulators or in the seam, not a tuning question.
"""
import os, sys
os.environ.setdefault("MELEE", "1")
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import exam, fightsim, fighter, troubleshoot
from world import Intent
from game_obs import Seer

FOES = float(os.environ.get("FOES", 20))           # creatures a minute that may come (exam.py uses 2: too few reach me in a minute)
SWORD = dict(fightsim.WEAPONS["broadsword"])         # the practice world's sword: an arc, reach about 2.4 (world.SWORD)


def drive(seed, seconds, who, foes=FOES):
    w, _ = exam.world(seed, "made", foes); io = exam.Practice(w)
    brain = {"fighter": lambda: fighter.Fighter(weapon=SWORD, mode="hold"), "loop": troubleshoot.Loop, "still": None}[who]
    brain = brain() if brain else None; see = Seer(weapon=SWORD, mode="hold"); acts = {}; longer = 0
    life0 = w.life; t = 0.0
    while t < seconds and w.life > 0:
        st = io.sense(); o = see.obs(st)
        if brain:
            a = brain.step(o); acts[a.name] = acts.get(a.name, 0) + 1; i = see.intent(a)
            if i is None: longer += 1; i = Intent()                         # a longer act: the skills would do it; here I stand
        else: i = Intent()
        io.act(i); io.wait(.05); t += .05
    return dict(died=w.life <= 0, lost=round(life0 - max(w.life, 0), 1), kills=getattr(w, "kills", 0), acts=acts, longer=longer)


if __name__ == "__main__":
    seeds = int(sys.argv[1]) if len(sys.argv) > 1 else 6; seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 60
    for who in ("still", "fighter", "loop"):
        rs = [drive(s, seconds, who) for s in range(1, seeds + 1)]; acts = {}
        for r in rs:
            for k, v in r["acts"].items(): acts[k] = acts.get(k, 0) + v
        n = len(rs); top = ", ".join(f"{k} {v}" for k, v in sorted(acts.items(), key=lambda kv: -kv[1])[:5])
        print(f"practice world, {who:7s}: died {sum(r['died'] for r in rs)}/{n}, lost {sum(r['lost'] for r in rs) / n:5.1f}, kills {sum(r['kills'] for r in rs) / n:4.1f}"
              f"{', left to skills ' + str(sum(r['longer'] for r in rs)) if who != 'still' else ''}   {top}")
