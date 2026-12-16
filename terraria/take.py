"""Take N of a stack in an open chest and put them in a free bag slot: take.py X Y N BAGX BAGY [more fives]"""
import sys, time
import win32api, win32con
import terra_io as t, probe_hunter as p, windows
h = t.find_terraria()
if not t.is_foreground(h):
    windows.bring_to_front(h); time.sleep(.4)
c = p.Controls(h, False)
v = list(map(float, sys.argv[1:]))
for i in range(0, len(v), 5):
    x, y, n, bx, by = v[i:i + 5]
    c.aim(x, y); time.sleep(.25)
    for _ in range(int(n)):
        win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN, 0, 0); time.sleep(.07)
        win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP, 0, 0); time.sleep(.2)
    c.aim(bx, by); time.sleep(.25)
    c.press(); time.sleep(.1); c.release(); time.sleep(.25)
