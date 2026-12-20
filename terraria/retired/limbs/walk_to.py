"""walk_to.py X: walk to real-pixel X of the last picture (a place in the world, followed with Feel), jumping when stuck.
One objective: getting there. Budget 1 s per 6 tiles + 2 s, no movement for 2 s = blocked (skill.walk). A hit stops it: the
planner decides fight or flight. Exit 0 there, 3 not. Logged in skills.log."""
import sys, time
a = sys.argv[1:]; sys.argv = ["x"]
import day, gamepad, windows as w, player as pl, skill as k
from day import ME

w.bring_to_front(gamepad.hwnd()); time.sleep(.1); h = day.Hands(); s = pl.Screen(); f = pl.Feel(); s.look(); f.look(s)
why = k.walk(h, s, f, f.x + float(a[0]) / 1.3187 - ME[0], .5, "walk")
h.free(); print("walk: there" if why is None else f"walk: stopped ({why})"); sys.exit(0 if why is None else 3)
