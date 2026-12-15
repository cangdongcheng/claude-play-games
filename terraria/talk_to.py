"""Right-click at X Y (reference coordinates): talk to a villager or open a chest, within reach.

The game misses the instant right-clicks of the screen-control tools, so this one is held longer.
"""
import sys, time
import win32api, win32con
import terra_io as t, probe_hunter as p, windows

h = t.find_terraria()
windows.bring_to_front(h); time.sleep(.4)
c = p.Controls(h, False)
c.aim(float(sys.argv[1]), float(sys.argv[2])); time.sleep(.35)
if t.is_foreground(h) and not c.user_moved():
    win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN, 0, 0); time.sleep(.15)
    win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP, 0, 0); time.sleep(.5)
