"""Build a long platform while walking on it:  deck.py A|D TILES SLOT      (about two tiles a second)

I stand on the first pieces (or on a roof at the same height). Holding the button just in front of my feet lays one piece after
the other; I step on as soon as the next ones lie there. Stops when the pieces run out, when I fall, or at a wall.
"""
import sys, time
import numpy as np
import gamepad, little_hands as l, probe_hunter as p, terra_io as t
from go import TILE, ground, key, slide

way, tiles, n = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]); side = 1 if way == "D" else -1; vk = ord(way)
l.busy(); gamepad.front(); time.sleep(.2); l.slot(n); hand = p.Controls(gamepad.hwnd(), False)
last = ground()[0]; x = y = 0; still = 0; why = "done"
FEET = 433                                                # the row of tiles under my feet
try:
    hand.aim(728 + side * (6 + TILE), FEET); hand.press()      # held all the time: a held button lays a piece on every empty tile it passes (17 Dec: one click per piece took 50 s for 12 tiles)
    while side * x < tiles * TILE:
        key(vk, True)
        for far in (1, 2, 3, 4, 1, 2, 3, 4, 5):           # walk during the first half, lay ahead all the time
            hand.aim(728 + side * (6 + TILE * far), FEET); time.sleep(.045)
            if far == 4:
                key(vk, False)
            if hand.user_moved() or not t.is_foreground(gamepad.hwnd()):
                raise SystemExit("the player took over")
        new = ground()[0]; dx, dy = slide(last, new); last = new; x += dx; y += dy
        still = still + 1 if abs(dx) < 3 else 0
        if dy < -6:
            why = "climbed over a block in the way: dig it out, go back, lay again"; break
        if dy > 14:
            why = "I fell"; break
        if still > 4:
            why = "a wall, or no pieces left"; break
finally:
    key(vk, False); hand.release(); print(f"{why}: {x / TILE:.0f} tiles, {y / TILE:.0f} down, hearts {l.red()}")
