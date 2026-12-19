"""Walk along a platform and dig away what hangs one to ROWS tiles under it:  undeck.py A|D TILES ROWS   (pickaxe in slot 2)"""
import sys, time
import autoplay as a, little_hands as l, probe_hunter as p, terra_io as t
from go import TILE, ground, key, slide

way, tiles, rows = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]); side = 1 if way == "D" else -1; vk = ord(way)
l.busy(); a.front(); time.sleep(.2); l.slot(2); hand = p.Controls(a.h, False); last = ground()[0]; x = 0
try:
    while side * x < tiles * TILE:
        for row in range(1, rows + 1):
            for far in (0, 1, 2):
                hand.aim(728 + side * TILE * far, 432 + TILE * row); time.sleep(.02); hand.press(); time.sleep(.3)
                if hand.user_moved() or not t.is_foreground(a.h):
                    raise SystemExit("the player took over")
        hand.release(); key(vk, True); time.sleep(.2); key(vk, False); time.sleep(.2)
        new = ground()[0]; dx, dy = slide(last, new); last = new; x += dx
        if dy > 14:
            print("I fell"); break
finally:
    key(vk, False); hand.release(); print(f"{x / TILE:.0f} tiles")
