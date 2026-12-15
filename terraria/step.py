"""Do a few plain key presses in the game, then save a picture. Usage: step.py "R.1 D.8 W4" (key + seconds)"""
import sys, time
import win32api
import terra_io as t, probe_hunter as p, windows

h = t.find_terraria()
windows.bring_to_front(h); time.sleep(.3)
hand = p.Controls(h, False)
hand.aim(728, 250)
for x in sys.argv[1].split():
    win32api.keybd_event(ord(x[0]), 0, 0, 0)
    end = time.time() + float(x[1:])
    while time.time() < end and t.is_foreground(h) and not hand.user_moved():
        time.sleep(.02)
    win32api.keybd_event(ord(x[0]), 0, 2, 0)
    time.sleep(.35)
import shot
