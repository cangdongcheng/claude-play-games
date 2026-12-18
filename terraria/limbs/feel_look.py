"""feel_look.py SECONDS    no keys: prints what my sense of movement says, 5 times a second. To find out why my place stays at 0 live."""
import sys, time
from game import Game
g = Game(dry=True); t = time.time(); k = 0
while time.time() < t + float(sys.argv[1]):
    s = g.sense(); k += 1
    if k % 6 == 0: print(f"{time.time() - t:5.1f} s  place {s.x:7.2f} {s.y:7.2f}  feel x {g.feel.x:8.1f} y {g.feel.y:8.1f} vx {g.feel.vx:6.1f}  shift {tuple(round(v, 1) for v in g.feel.shift)}  cx {g.cx}", flush=True)
