"""plan_check.py: the planner's clock (the player, 19 Dec: "you need to improve planner also with time constraint").
Prints the time of day and the real seconds of daylight or night left, then how long each skill really took (skills.log),
so a plan is checked against time before it starts, and a step that runs past its estimate is seen as a wrong plan or estimate."""
import sys; sys.argv = ["x"]
import day, player as pl, skill as k
s = pl.Screen(); s.look(); d = k.daytime(s)
print("time:", "unknown (no sun or moon in sight)" if d is None else f"{d[0]:.1f} h, {d[1]}, {d[2]} real s of {d[1]} left")
for name, (runs, done, med) in k.times().items():
    print(f"  {name:14s} {done}/{runs} done" + (f", median {med:.1f} s" if med else ""))
