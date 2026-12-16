"""Reforge the item in the goblin's slot until its label shows enough bonus lines.

    reforge.py ROLLS [LINES]     at most ROLLS tries; stop at LINES bonus lines (default 4)

For summon staffs the best modifier is Fabled: 4 lines (damage, armor penetration, tag damage, knockback).
Only Loyal has as many, so every other kind is passed. now.png shows all names rolled and the final label.
"""
import os, sys, time
from PIL import Image
import terra_io as t, copilot as c, probe_hunter as p, windows

h = t.find_terraria(); hand = p.Controls(h, False)
SLOT, HAMMER, SAFE = (54, 221), (93, 231), (700, 600)
FIRST, LINE = 354, 22                        # bottom of a label with one bonus line; height of a line


def ready():
    if not (t.is_foreground(h) and c.View(h).inventory_open()):
        raise SystemExit("the reforge window is not open in front")
    if hand.user_moved():
        raise SystemExit("the player moved the mouse")


def lines():
    """Bonus lines of the label: how far down its dark blue box reaches."""
    hand.aim(*SLOT); time.sleep(.4)
    n = 0
    while n < 7:
        y = FIRST + LINE * n - 8
        r, g, b = t.grab(h, (364, y - 2, 370, y + 2)).reshape(-1, 3).mean(0)
        if not (b > 55 and b > 2 * r):
            break
        n += 1
    return n


windows.bring_to_front(h); time.sleep(.4)
rolls, want = int(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 4
names, n = [], 0
try:
    ready(); found = lines()
    while n < rolls and (n == 0 or found < want):       # the first roll is always made
        ready()
        hand.aim(*HAMMER); time.sleep(.2); hand.press(); time.sleep(.12); hand.release(); time.sleep(.3)
        n += 1; found = lines()
        names.append(Image.fromarray(t.grab(h, (74, 240, 374, 262))).resize((500, 37)))
    print("rolls", n, "bonus lines", found)
finally:
    hand.release()
    tip = Image.fromarray(t.grab(h, (0, 185, 440, 440)))
    hand.aim(*SAFE); time.sleep(.4)
    off = Image.fromarray(t.grab(h, (0, 185, 440, 260)))
    s = Image.new("RGB", (1380, max(760, 37 * len(names)))); s.paste(tip.resize((880, 510)), (0, 0)); s.paste(off.resize((880, 150)), (0, 520))
    for k, x in enumerate(names):
        s.paste(x, (880, 37 * k))
    s.save(os.path.join(c.HERE, "now.png"))
