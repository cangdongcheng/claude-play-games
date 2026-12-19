"""With the big map open: drag it by DX DY, zoom by CLICKS, point at X Y, save map.png.

Usage: map_drag.py DX DY CLICKS X Y      (pointing at a pylon or a chest shows its name)
"""
import sys, time
from PIL import Image
import win32api, win32con
import terra_io as t, gamepad, probe_hunter as p, windows

dx, dy, n, x, y = map(int, sys.argv[1:])
gamepad.front()
hand = p.Controls(gamepad.hwnd(), False)
try:
    if dx or dy:
        hand.aim(728 - dx / 2, 410 - dy / 2); time.sleep(.2); hand.press()
        for i in range(1, 21):
            hand.aim(728 - dx / 2 + dx * i / 20, 410 - dy / 2 + dy * i / 20); time.sleep(.02)
        time.sleep(.1)
finally:
    hand.release()
time.sleep(.2)
for _ in range(abs(n)):
    win32api.mouse_event(win32con.MOUSEEVENTF_WHEEL, 0, 0, 120 if n > 0 else -120, 0); time.sleep(.08)
hand.aim(x, y); time.sleep(.6)
Image.fromarray(t.grab(gamepad.hwnd(), (0, 0, 1456, 819))).save("map.png")
windows.park()
