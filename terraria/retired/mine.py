"""Mine chosen tiles from where I stand:  mine.py X0,Y0 COL,ROW [COL,ROW ...]     pickaxe in slot 2

X0,Y0 = centre of tile 0,0 in the 1456 wide picture; columns to the right, rows UP, ranges like -5:-1,-3:0 (as in build.py).
Holds the pickaxe 1.3 s on each tile. Keeps the order given: far ones first, my own floor last.
Stops when wounded. Stay in reach: five tiles.
"""
import sys, time
import numpy as np
import autoplay as a, little_hands as l, probe_hunter as p, shot_small, terra_io as t

TILE = 12.14; HOLD = 1.3                               # lead ore with my lead pickaxe; my own swinging arm fools any quicker test


def span(s):
    lo, _, hi = s.partition(":"); return range(int(lo), int(hi or lo) + 1)


x0, y0 = map(float, sys.argv[1].split(",")); spots = []
for w in sys.argv[2:]:
    c, r = w.split(","); spots += [(i, j) for j in reversed(span(r)) for i in span(c)]
l.busy(); a.front(); l.slot(2); hand = p.Controls(a.h, False); start = l.red(); done = 0
look = lambda x, y: t.grab(a.h, (round(x - 4), round(y - 4), round(x + 4), round(y + 4))).astype(float).mean((0, 1))
try:
    for c, r in spots:
        x, y = x0 + c * TILE, y0 - r * TILE; hand.aim(x, y); time.sleep(.05); before = look(x, y); hand.press(); time.sleep(HOLD); done += np.abs(look(x, y) - before).max() > 10
        if l.red() < start - 160:
            print("wounded"); break
        if not t.is_foreground(a.h) or hand.user_moved():
            print("the player took over"); break
finally:
    hand.release()
print(f"{done} of {len(spots)} seemed to break, hearts {l.red()} of {start}"); shot_small.save()
