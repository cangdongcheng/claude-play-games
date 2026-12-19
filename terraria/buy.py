"""With a shop open: hold the right button on a ware, it buys faster and faster (1 s about 10, 2 s about 60, 6 s 3765 arrows!):  buy.py X Y SECONDS SLOT_X SLOT_Y"""
import sys, time
import win32api, win32con
import gamepad, probe_hunter as p, windows

x, y, s, sx, sy = map(float, sys.argv[1:6])
gamepad.front(); hand = p.Controls(gamepad.hwnd(), False); hand.aim(x, y); time.sleep(.3)
win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, 0)
try:
    time.sleep(s)
finally:
    win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0)
time.sleep(.3); hand.aim(sx, sy); time.sleep(.3); hand.press(); time.sleep(.12); hand.release(); time.sleep(.3); windows.park()
