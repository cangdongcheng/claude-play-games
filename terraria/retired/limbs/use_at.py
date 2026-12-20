"""use_at.py SLOT [a|d SECONDS] X,Y[:HOLD] ...   pick a hotbar slot by the wheel (checked lit), optionally walk, then hold use at frame points.
For chopping and mining by hand. The game runs on afterwards (no freeze): call freeze.py when needed."""
import os, sys, time, win32api, win32con
sys.path.insert(0, ".."); sys.path.insert(0, ".")
import gamepad, little_hands as h, windows as w, probe_hunter as p
args = sys.argv[1:]; want = int(args.pop(0)); w.bring_to_front(gamepad.hwnd()); time.sleep(.15); c = p.Controls(gamepad.hwnd(), False)
if args and args[0] in ("a", "d"):
    k = ord(args[0].upper()); win32api.keybd_event(k, 0, 0, 0); time.sleep(float(args[1])); win32api.keybd_event(k, 0, 2, 0); args = args[2:]; time.sleep(.25)
for _ in range(14):
    s = h.lit()
    if s == want: break
    win32api.mouse_event(0x0800, 0, 0, -120 if (want - (s or 1)) % 10 <= 5 else 120); time.sleep(.22)
print("lit", h.lit())
if h.lit() == want:
    for a in args:
        pt, _, hold = a.partition(":"); x, y = map(int, pt.split(",")); c.aim(x, y); time.sleep(.05)
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0); time.sleep(float(hold or 1.5)); win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0)
