"""The forager:  forage.py SECONDS [A|D] [gems] [deep] [known]     explores a natural cave downwards without the planner

Walks until it falls, lands, leaves a torch, looks for something valuable, goes on. A wall turns it round; walls on both
sides: hook up and over. It wakes the planner (ends) only for: a heart in sight, gems in reach, a dead end, real danger, home.
"known": the red thing in sight was judged already (an altar, a cherry tree): the heart eye sleeps for a screen's width.
Monsters that wound it are answered by turret.py; bubbles and bad wounds stay the job of guard.py.
"""
import os, subprocess, sys, time
import numpy as np
import autoplay as a, down, finds, gems, ground as reader, little_hands as l, shot_small, terra_io as t
from go import TILE, key

seconds = float(sys.argv[1]); way = "A" if "A" in sys.argv else "D"; end = time.time() + seconds
hand = down.hand; tried = set(); depth = side = hooks = fights = swims = 0; light = -9; why = "time"; full = l.red(); known = "known" in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__)); home = os.path.getsize("guard.log")


def click(x, y, hold=.15):
    hand.aim(x, y); time.sleep(.06); hand.press(); time.sleep(hold); hand.release()


EYE = reader.Ground()


def pond(way, reach=22):
    """Open water on that side, from my knees to 9 tiles below? Death 23: piranhas live in ponds as deep as my knees."""
    g, _ = EYE.read(reader.live(t.grab(a.h, (0, 0, 1456, 819)))); fx, fy = EYE.at; x, y = int(728 / TILE - fx), int(409 / TILE - fy)
    side = g[y:y + 10, x:x + reach] if way == "D" else g[y:y + 10, x - reach:x + 1]
    return int((side == reader.WATER).sum()) > 14


def swing(way):
    """Throw the hook up to that side, fly there, let go upwards."""
    hand.aim(728 + (150 if way == "D" else -150), 290); time.sleep(.05); key(0x45, True); time.sleep(.1); key(0x45, False); time.sleep(1.1)
    key(0x20, True); key(ord(way), True); time.sleep(.45); key(0x20, False); time.sleep(.3); key(ord(way), False); time.sleep(.5)


l.busy(); a.front(); time.sleep(.2); l.slot(8)
while time.time() < end:
    l.busy()
    if not t.is_foreground(a.h) or hand.user_moved():
        why = "the player took over"; break
    if "going home" in open("guard.log").read()[home:]:
        why = "the guard took me home"; break
    things = finds.look(t.grab(a.h, (0, 0, 1456, 819))[::2, ::2])
    if abs(depth) + abs(side) > 45:
        known = False                                         # the thing I judged before is out of sight
    if things and not known and (depth > 45 or "deep" in sys.argv):
        why = "FOUND " + ", ".join(f"{w} {(x - 728) / TILE:+.0f} sideways {(y - 409) / TILE:+.0f} down" for _, w, x, y in things); break
    if l.air() is not None:                                   # in the water: up and on
        key(0x20, True); key(ord(way), True); time.sleep(1.3); key(0x20, False); key(ord(way), False); swims += 1; print("swam", way, flush=True)
        if swims % 2 == 0:                                    # no shore on this side: try the other one, and not down into this lake again
            way = "A" if way == "D" else "D"
            if swims % 4 == 0:
                swing(way)
        continue
    if "gems" in sys.argv and sum(g[0] < 90 for g in gems.gems((640, 320, 816, 498))) > 2 and gems.sparkle((640, 320, 816, 498)) > 8:
        why = "gems in reach"; break
    if depth < 5 and time.time() > end - seconds + 20 and "deep" not in sys.argv:
        why = "no way down here: still at the surface"; break
    health = l.red()
    if pond(way) and way not in tried:
        print("a pond on the side of", way, flush=True); tried.add(way); way = "A" if way == "D" else "D"; continue
    x, y, what = down.leg(way, 40); x, y = x / TILE, y / TILE; depth += y; side += x
    print(f"{way}: {what}, {x:.0f} sideways, {y:.0f} down, hearts {l.red()}", flush=True)
    if l.red() < health - 45:
        if pond("D", 3) or pond("A", 3):                      # bitten in the water: out first, the way I came
            back = "A" if way == "D" else "D"; key(ord(back), True); key(0x20, True); time.sleep(.5); key(0x20, False); time.sleep(1.2); key(ord(back), False)
        fights += 1; subprocess.run([sys.executable, "turret.py", "4"], cwd=HERE, capture_output=True); l.busy(); l.slot(8); hand.aim(718, 396)
        if l.red() < full * .4 or fights > 6:
            why = "too dangerous"; break
    if y > 2.5:
        tried.clear()
    if abs(x) + abs(y) > 8:
        swims = 0
    if abs(x) + abs(y) > 5 and depth + abs(side) - light > 9:
        l.slot(8); click(728 - 10, 396); light = depth + abs(side)
    if y < 2.5 and (what in ("wall", "time", "walked") or abs(x) < 2):     # hopping at a wall lands too, but gets nowhere
        tried.add(way); way = "A" if way == "D" else "D"
        if len(tried) == 2:
            hooks += 1; tried.clear()
            if hooks > 4:
                why = "dead end"; break
            if hooks % 2 == 0:                                # the hook did not help: through the wall
                print("dig", way, flush=True); subprocess.run([sys.executable, "dig.py", {"A": "left", "D": "right"}[way], "6"], cwd=HERE, capture_output=True)
                l.busy(); l.slot(8); hand.aim(718, 396); continue
            print("hook", way, flush=True); swing(way)
if l.air() is not None and "guard" not in why and "player" not in why:
    swing(way)                                                # never wait for the planner in the water: that cost me 900 of 950 once
key(0x41, False); key(0x44, False); key(0x20, False); time.sleep(.2); shot_small.save()
print(f"{why} | {depth:.0f} tiles down, {side:+.0f} sideways, {seconds - end + time.time():.0f} s, hearts {l.red()}")
