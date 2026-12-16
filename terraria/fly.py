"""Fly through a list of places, braking before each: fly.py WEST HEIGHT [WEST HEIGHT ...]. Says where it got stuck."""
import sys, time
import autoplay as a, empress as e, windows


def fly(f, gx, gy, seconds=5, near=5):
    past, end = [], time.time() + seconds
    while time.time() < end:
        f.look(); now = time.time()
        if f.x is None or f.up is None:
            continue
        past = [q for q in past if now - q[0] < .25] + [(now, f.x, f.up)]
        dt = now - past[0][0]
        vx, vy = ((f.x - past[0][1]) / dt, (f.up - past[0][2]) / dt) if dt > .08 else (0, 0)
        if abs(gx - f.x) < near and abs(gy - f.up) < near:
            return True
        left, rise = gx - (f.x + vx * .4), gy - (f.up + vy * .4)
        f.steer(("A" if left > 2 else "D" if left < -2 else "") + ("W" if rise > 2 else "S" if rise < -2 else ""))
    return False


if __name__ == "__main__":
    v = list(map(float, sys.argv[1:]))
    a.front(); f = e.Flyer(); f.hand.aim(728, 200)
    try:
        for gx, gy in zip(v[::2], v[1::2]):
            print(gx, gy, fly(f, gx, gy), f.x, f.up, flush=True)
    finally:
        f.let_go(); windows.park()
