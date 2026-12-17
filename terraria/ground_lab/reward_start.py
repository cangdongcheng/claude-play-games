"""Once, 17 Dec: what I had seen before the score existed becomes old ground (0 points); then today's player.log is scored.   reward_start.py [dry]

Points only where the log proves a place; the straight line between two proofs is old ground without points, so that nothing pays later."""
import os, re, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); os.chdir(sys.path[0])
import numpy as np
import place, reward
from reward import CELL, Reward, midnight, read_log
dry = "dry" in sys.argv
if not dry and os.path.exists("rewards.txt"):
    sys.exit("rewards.txt exists already")
r = Reward(rows=[], save=False); day = midnight(); z = np.load("place.npz"); (ax, ay), v = z["at"], z["votes"] > 0; old = set()
for y in range(0, v.shape[0], 5):
    for x in range(0, v.shape[1], 5):
        if v[y, x]:
            old.add(f"{(x + ax - place.WEST) // CELL},{(y + ay - place.UP) // CELL}")
r.give(day - 60, "death", "24", 0)                        # the day began with 24
for c in sorted(old):
    r.seen.add(c); r.give(day - 60, "ground", c, 0)
print(len(old), "cells known from my map memory")
sure = False; last = None
def walk(t, x, y):
    global last
    if last and t - last[0] < 62:
        for k in np.linspace(0, 1, 60):
            c = f"{int((last[1] + (x - last[1]) * k) // CELL)},{int((last[2] + (y - last[2]) * k) // CELL)}"; between.add(c)
    last = t, x, y; r.at(t, x, y)
between = set()
for t, q in read_log(open("player.log", encoding="utf8", errors="replace").read(), day):
    if q == "on duty":
        sure, last = False, None
    if m := re.match(r"place: I am at x (-?\d+) y (-?\d+)", q):
        sure = True; last = None; walk(t, int(m[1]), int(m[2]))
    elif m := re.match(r"place: no landmark; I was at x (-?\d+) y (-?\d+)", q):
        sure = True; last = None
    elif sure and (m := re.search(r"map (\d+), x (-?\d+) y (-?\d+), hearts", q)):
        walk(t, int(m[2]), int(m[3]))
    if q.startswith(("I died", "home by mirror")):
        last = None
    r.event(t, q)
r.diary(time.time())
for c in sorted(between - r.seen):
    r.give(time.time(), "ground", c, 0)
reward.report(r.rows, time.time())
gain = [day + 14 * 3600] + sorted(x[0] for x in r.rows if x[2] > 0); gaps = [(b - a, a) for a, b in zip(gain, gain[1:] + [day + 16.8 * 3600])]
print("without a point for more than 10 min:", "; ".join(f"{time.strftime('%H:%M', time.localtime(a))} for {g / 60:.0f} min" for g, a in gaps if g > 600))
if not dry:
    open("rewards.txt", "w", encoding="utf8").write("".join(f"{a:.0f}|{b}|{c}|{d}\n" for a, b, c, d in sorted(r.rows, key=lambda x: x[0])))
