"""Skim the ground and pick up what lies there, without falling into holes: pickup.py WEST [WEST ...]

Uses the ground line of radar.py, which bridges shafts. Stops if it ends up underground.
"""
import sys, time
import autoplay as a, empress as e, probe_hunter as p, radar, windows


def skim(f, goal, above=7, seconds=25):
    """Fly to GOAL feet west, ABOVE feet over the ground."""
    end, best, moved, over, dark = time.time() + seconds, None, time.time(), 0, 0
    while time.time() < end:
        v = f.look()
        if v.hearts() < 6:
            raise a.Over("health is low")
        if f.x is None:
            time.sleep(.02); continue
        gap = f.x - goal
        if abs(gap) < 8:
            return True
        side = "A" if gap < 0 else "D"
        ahead = 1 if side == "D" else -1
        m = radar.live(e.h)
        dark = dark + 1 if radar.underground(m) else 0
        if dark > 12:
            raise a.Over("I am underground")
        depth = [d for d in (radar.surface(m, ahead * n) for n in (0, 8, 16)) if d is not None]
        now = time.time()
        if best is None or abs(gap) < best - 3:
            best, moved = abs(gap), now
        elif now - moved > .8:                               # something in the way that the map does not show
            over, moved = now + .7, now
        wish = min(depth) - above if depth else 0            # the highest ground in front counts
        lift = "W" if now < over or depth and wish < -3 else "S" if wish > 4 or not depth else ""
        f.steer(("" if depth and wish < -12 else side) + lift)
    return False


if __name__ == "__main__":
    a.front()
    f = e.Flyer()
    f.hand.aim(728, 200)
    try:
        a.key(p.SAFE_SLOT)
        for x in map(int, sys.argv[1:]):
            print(x, skim(f, x), f.x, f.up, flush=True)
    except a.Over as err:
        print("OVER", err)
    finally:
        f.let_go(); windows.park()
