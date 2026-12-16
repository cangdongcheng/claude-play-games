"""Train the gap dance in an empty sky: imaginary sword walls, real flying. Prints how far from the middle of the gap
we are when the swords would arrive. Anything below 20 is safe, 30 is a hit.   gap_training.py ROUNDS"""
import random, sys, time
import autoplay as a, empress as e, windows

a.front()
f, dance, errors = e.Flyer(), e.Dancer(), []
f.hand.aim(728, 200)
try:
    t0 = time.time()
    while f.x is None or f.up is None or not 430 < f.up < 500:             # climb into the arena
        f.look(); f.steer("W" if (f.up or 0) <= 430 else "S")
        if time.time() - t0 > 8:
            raise a.Over(f"not in the arena: {f.x} {f.up}")
    for _ in range(int(sys.argv[1])):
        walls, start = e.Walls(), time.time()
        first = random.random() * 114
        plan = [(0, first), (1.55, (first + 57) % 114)]                    # second wave half a step off
        due = [(1.75, first), (3.35, (first + 57) % 114)]
        while (now := time.time()) - start < 3.5:
            f.look(e.Sight)
            for q in list(plan):
                if now - start >= q[0]:
                    walls.waves.append([now, now, q[1]]); plan.remove(q)
            keys = dance.keys(now, f.x, f.up, None)
            gap = walls.lift(now, f.up, [])
            f.steer(keys.replace("W", "").replace("S", "") + (gap or ""))
            for q in list(due):
                if now - start >= q[0]:
                    off = (q[1] + 57 - f.up * 6.07 + 57) % 114 - 57
                    errors.append(round(off)); due.remove(q)
        f.steer(""); time.sleep(.3)
finally:
    f.let_go(); windows.park()
print(errors, "at", f.x, f.up)
