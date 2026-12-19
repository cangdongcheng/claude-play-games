"""Place things on tiles with the selected slot: build.py SLOT X0,Y0 COL,ROW [COL,ROW ...]

X0,Y0 is the centre of tile 0,0 on the screen; columns count to the right and rows UP. Ranges work: -9:-2,0:4.
Stay still while it runs. Reach is about five tiles from the player. Ends with now.png.
"""
import sys, time
import gamepad, copilot as c, little_hands as l, probe_hunter as p, shot_small

TILE = 12.14


def span(s):
    lo, _, hi = s.partition(":")
    return range(int(lo), int(hi or lo) + 1)


l.busy(); gamepad.front(); time.sleep(.5)
if c.View(gamepad.hwnd()).inventory_open():
    raise SystemExit("the bag is open")
hand = p.Controls(gamepad.hwnd(), False); l.slot(int(sys.argv[1]))
x0, y0 = map(float, sys.argv[2].split(","))
try:
    for job in sys.argv[3:]:
        cols, rows = map(span, job.split(","))
        for row in rows:
            for col in cols:
                if hand.user_moved():
                    raise SystemExit("the player moved the mouse")
                hand.aim(x0 + TILE * col, y0 - TILE * row); time.sleep(.12)
                hand.press(); time.sleep(.3); hand.release(); time.sleep(.1)
finally:
    hand.release(); time.sleep(.2); shot_small.save()
