"""torch.py [SLOT]   place one torch where it lights the most dark, and SAY whether it worked.
UNTESTED live (written 18 Dec evening, no play allowed). Test by day first, in a cave, and watch it.

Why: the player saw me "taking out torch, but not able to place them". use_at.py aimed at one fixed tile beside my chest;
with no wall behind it and no block beside it a torch cannot stand there, and nothing checked. The player holds Left Shift
(smart cursor in their bindings, 26 % of their demo): with a torch in hand the game then snaps to a spot where it can stand.

Steps: measure the dark in a box left and right of me; aim into the darker side; hold Shift, click, let go; measure again.
Prints "placed: dark X% -> Y%" or "FAILED: no change" and exits 0 or 1. A torch is worth the dark it lights: if the box
is already light (under 25 % dark), it places nothing ("light enough") - the player: too many torches where there was light."""
import os, sys, time, win32api, win32con
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
from dig_down import c, pick, CX, FEET
import gamepad, terra_io as t
import numpy as np

SHIFT = 0xA0
SIDES = {"left": (CX - 150, FEET - 110, CX - 10, FEET + 30), "right": (CX + 10, FEET - 110, CX + 150, FEET + 30)}


def dark(box):
    return float((t.grab(gamepad.hwnd(), box).max(2) < 18).mean())


def place(slot=9):
    d = {k: dark(b) for k, b in SIDES.items()}
    side = max(d, key=d.get)
    if d[side] < .25:
        print(f"light enough: dark left {d['left']:.0%}, right {d['right']:.0%}"); return True
    if not pick(slot):
        print("FAILED: torch slot not selected"); return False
    x = CX - 40 if side == "left" else CX + 40
    c.aim(x, FEET - 12); time.sleep(.05)
    win32api.keybd_event(SHIFT, 0, 0, 0); time.sleep(.08)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0); time.sleep(.15); win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0)
    time.sleep(.08); win32api.keybd_event(SHIFT, 0, 2, 0); time.sleep(.35)
    after = dark(SIDES[side])
    ok = after < d[side] - .05
    print(("placed" if ok else "FAILED: no change") + f": dark {side} {d[side]:.0%} -> {after:.0%}")
    return ok


if __name__ == "__main__":
    sys.exit(0 if place(int(sys.argv[1]) if len(sys.argv) > 1 else 9) else 1)
