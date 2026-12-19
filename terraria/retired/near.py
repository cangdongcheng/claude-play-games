"""Fly straight to a spot seen on butterfly.png and swing the net there, then freeze and take a new picture.

near.py X Y [noswing]        X, Y on the 1456 wide picture. Brakes in time, and swings once it is within 14 feet.
"""
import math, sys, time
import autoplay as a, empress as e, windows

PX = 6.07


def reach(x, y, swing=True, seconds=4):
    f = e.Flyer()
    px, pup = e.picture_place()
    bx, by = px - (x - 728) / PX, pup - (y - 400) / PX       # where it is in the world
    past, caught, arrived, gone = [], "", None, 0
    e.take_net()
    f.hand.aim(728, 310)
    end = time.time() + seconds
    try:
        while (now := time.time()) < end:
            v = f.look()
            gone = gone + 1 if v.rare_width() < 100 else 0
            if gone > 6:
                caught = "its name is gone"; break
            if f.x is None or f.up is None:
                continue
            past = [q for q in past if now - q[0] < .25] + [(now, f.x, f.up)]
            dt = now - past[0][0]
            vx, vy = ((f.x - past[0][1]) / dt, (f.up - past[0][2]) / dt) if dt > .08 else (0, 0)
            left, rise = bx - (f.x + vx * .45), by - (f.up + vy * .45)        # feet still to go after braking
            f.steer(("A" if left > 3 else "D" if left < -3 else "") + ("W" if rise > 3 else "S" if rise < -3 else ""))
            dx, dy = (f.x - bx) * PX, (f.up - by) * PX
            far = math.hypot(dx, dy)
            if far < 85 and swing:
                arrived = arrived or now
                f.hand.aim(728 + dx / max(far, 1) * 80, 400 + dy / max(far, 1) * 80)
                f.hand.press() if int(now * 8) % 2 else f.hand.release()
            if arrived and now - arrived > .9 or not swing and far < 60:
                break
        return f"{caught} at {f.x} {f.up}, wanted {bx:.0f} {by:.0f}"
    finally:
        f.let_go(); e.picture(); windows.park()


if __name__ == "__main__":
    a.front()
    print(reach(float(sys.argv[1]), float(sys.argv[2]), "noswing" not in sys.argv))
    print("name width", round(e.Glance().rare_width()))
