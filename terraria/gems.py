"""The gem reflex:  gems.py SECONDS [blue|purple|green|red|yellow]  [look]     pickaxe in slot 2

Sees gem coloured speckles in rock within reach, digs the nearest one, looks again. No planner needed. "look" only lists them.
"""
import sys, time
import numpy as np
import autoplay as a, little_hands as l, probe_hunter as p, terra_io as t

TILE = 12.14; REACH = 62
colour = "blue"


def mask(g, colour):
    r, gr, b = (g[:, :, i].astype(int) for i in range(3)); top = np.maximum(np.maximum(r, gr), b); low = np.minimum(np.minimum(r, gr), b)
    vivid = (top > 45) & (top > 2.1 * low)                       # brightness falls with the torch light, the ratio does not
    return vivid & {"blue": (b == top) & (b > 1.45 * gr), "purple": (b > 1.6 * gr) & (r > 1.3 * gr), "green": (gr == top) & (gr > 1.4 * b) & (gr > 1.4 * r),
                    "red": (r > 2 * gr) & (r > 1.8 * b), "yellow": (r > 2 * b) & (gr > 1.6 * b)}[colour]


def sparkle(box):
    """How many pixels shine like a gem near a torch. A puddle is blue too, but dull (below 80)."""
    g = t.grab(a.h, box).astype(int); return int((mask(g, colour) & (g.max(2) > 95)).sum())


def gems(box):
    """Places of gem tiles in screen coordinates, nearest to the player first."""
    g = t.grab(a.h, box); k = g.shape[1] / (box[2] - box[0]); m = mask(g, colour); s = max(2, round(6 * k))
    h, w = m.shape[0] // s, m.shape[1] // s
    few = m[:h * s, :w * s].reshape(h, s, w, s).mean((1, 3)); out = []
    for y, x in zip(*np.where((few > .12) & (few < .8))):        # speckles, not a whole blue area
        X, Y = box[0] + (x + .5) * s / k, box[1] + (y + .5) * s / k
        if X < 360 and Y < 80 or X > 1225 and Y < 260 or abs(X - 728) < 11 and abs(Y - 405) < 22:
            continue                                             # item bar, map, and my own clothes
        out.append((np.hypot(X - 728, Y - 409), X, Y))
    return sorted(out)


if __name__ == "__main__":
    seconds = float(sys.argv[1]); colour = next((w for w in sys.argv[2:] if w != "look"), "blue"); look = "look" in sys.argv
    a.front(); time.sleep(.2)
    if look:
        for d, X, Y in gems((0, 0, 1456, 819))[:40]:
            print(f"{X:.0f},{Y:.0f}: {(X - 728) / TILE:+.0f} sideways, {(Y - 409) / TILE:+.0f} down")
        sys.exit()
    l.busy(); l.slot(2); hand = p.Controls(a.h, False); start = l.red(); end = time.time() + seconds; dug = 0; none = 0; why = "time"
    try:
        while time.time() < end:
            l.busy()
            if not t.is_foreground(a.h) or hand.user_moved():
                why = "the player took over"; break
            if l.red() < start - 45:
                why = "wounded"; break
            near = [g for g in gems((660, 340, 796, 478)) if g[0] < REACH]
            if not near:
                none += 1
                if none > 4:
                    why = "no more gems in reach"; break
                time.sleep(.15); continue
            none = 0; hand.aim(near[0][1], near[0][2]); hand.press(); time.sleep(.45); dug += 1
    finally:
        hand.release(); l.slot(8); print(why, "| swings at", dug, "places, hearts", l.red())
