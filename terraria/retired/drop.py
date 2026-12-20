"""Get through a narrow hole or platform in the floor:  drop.py A|D [seconds down]

Hold S (down) and walk to that side: on the platform we fall through by ourselves. Then only S, down the rope.
(The old way, 14 little steps with a look after each, took a minute. A human does it without thinking.)
"""
import sys, time
import numpy as np
import gamepad, little_hands as l, terra_io as t
from go import key

side = ord(sys.argv[1].upper()); down = float(sys.argv[2]) if len(sys.argv) > 2 else 3
ground = lambda: t.grab(gamepad.hwnd(), (600, 470, 856, 700))[::4, ::4].astype(int)
l.busy(); gamepad.front(); time.sleep(.15); before = ground(); end = time.time() + 5; through = False
key(0x53, True); key(side, True)
try:
    while time.time() < end:
        time.sleep(.12); now = ground()
        shift = [np.abs(now[:-s] - before[s:]).mean() for s in range(2, 24, 2)]       # falling: the ground moves up
        if min(shift) < np.abs(now - before).mean() * .6:
            through = True; break
        before = now
    key(side, False)
    if through:
        time.sleep(down)
finally:
    key(side, False); key(0x53, False)
print("through" if through else "no hole found")
