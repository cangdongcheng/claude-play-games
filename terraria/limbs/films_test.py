"""films_test.py FILM FROM SECONDS    my new eyes on an old film: does the map I build agree with itself and with my feet? Presses nothing."""
import sys, time, types
import numpy as np
from game import *
from atlas import Atlas
from body import Body, Book
import body
f, start, n = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); g = Game(source=Film(f, start)); b = Body(g, Book()); rows = []; t0 = time.time(); idle = iter(lambda: None, 1)
def nothing():
    while True: yield Intent()
agree = []; where = []; feet = []; b.begun = False; gen = nothing(); jumps = 0; last = None
old = b.atlas.see
def see(s):
    global agree
    if s.grid is not None:
        G = np.asarray(s.grid).T; c, r = s.at[0] + 2600, s.at[1] + 1300; k = b.atlas.kind[c:c + G.shape[0], r:r + G.shape[1]]; m = (G != DARK) & (k != DARK)
        if m.sum() > 200: agree.append((s.t, ((G == 1) == (k == 1))[m].mean(), int(m.sum())))
    old(s)
b.atlas.see = see
try:
    while b.s.t < start + n:
        b.tick(gen); s = b.s
        if b.calm == 14: feet.append((b.under(s), round(s.y - round(s.y), 2)))
        if last and abs(s.x - last[0]) + abs(s.y - last[1]) > 6: jumps += 1; where.append((round(s.t,1), [round(v) for v in last], [round(s.x), round(s.y)]))
        last = s.x, s.y
except EOFError: pass
a = np.array([q[1] for q in agree]); print(f"{len(a)} readings, agree with my map: median {np.median(a):.1%}, worst tenth {np.percentile(a, 10):.1%}; calm {len(feet)} times, floor known under my feet {np.mean([q[0] for q in feet]) if feet else 0:.0%}, heights {[q[1] for q in feet][:14]}; jumps of my place {jumps}; hearts {[(round(h[0]), round(h[1]), h[2]) for h in b.hearts]}; {time.time() - t0:.0f} s")
if "more" in sys.argv: print("jumps at", where)
