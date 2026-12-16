"""Walk or fly along the town to a place EAST feet from the centre: east.py 200"""
import sys, time
import autoplay as a, empress as e
goal = float(sys.argv[1]); a.front(); f = e.Flyer(); end = time.time() + 14
f.hand.aim(728, 250)
try:
    a.key(" ", .25)
    past = []
    while time.time() < end:
        f.look(); now = time.time()
        if f.x is None: continue
        past = [q for q in past if now - q[0] < .25] + [(now, f.x)]
        dt = now - past[0][0]; v = (f.x - past[0][1]) / dt if dt > .08 else 0
        left = goal - (f.x + v * .45)
        if abs(goal - f.x) < 3 and abs(v) < 4: break
        f.steer("D" if left > 1.5 else "A" if left < -1.5 else "")
        if abs(v) < 1.5 and dt > .2 and abs(left) > 6:
            f.steer(""); a.key(" ", .3); past = []
finally:
    f.let_go()
print(f.x, f.up)
