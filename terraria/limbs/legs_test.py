"""legs_test.py    do the rules of the practice world give what the wiki says? Run with GEAR=... """
import numpy as np, exam
from world import *; from gear import NOW
k = np.full((300, 120), EMPTY, np.int8); k[:, 100:] = SOLID; k[:3] = k[-3:] = SOLID
w = World(k, np.zeros(k.shape, bool), (20, 100), 1, 0); i = Intent(); w.act = lambda i: setattr(w, "keys", i)
def run(n, i):
    for _ in range(n): w.act(i); w.step()
run(30, Intent()); y = w.y; low = [y]
for n in range(90): w.act(Intent(up=n < 20 or (NOW.again and 26 < n < 60))); w.step(); low.append(w.y)
print(NOW.names or "nothing", f"| jump {(y - min(low)) / 16:.1f} tiles (planned {NOW.upmost})", end=" | ")
run(60, Intent()); x = w.x; run(60, Intent(side=1)); a = w.x; run(240, Intent(side=1)); print(f"1st second {(a - x) / 16:.1f} tiles, after 5 s {w.vx * 3.75:.1f} tiles/s")
