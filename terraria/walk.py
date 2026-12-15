"""Walk to X feet east of the centre (town side of the world): walk.py 64"""
import sys, time
import win32api
import autoplay as a, copilot as c, position, probe_hunter as p, terra_io as t

goal = float(sys.argv[1])
a.front()
if c.View(a.h).inventory_open():
    sys.exit("the inventory is open")
a.key(p.SAFE_SLOT)
hand = p.Controls(a.h, False); hand.aim(728, 620)
held, end, was, moved = None, time.time() + 20, None, time.time()
try:
    while time.time() < end and t.is_foreground(a.h) and not hand.user_moved():
        x = position.read(a.h)[0]
        if x is None:
            time.sleep(.02); continue
        if abs(x - goal) < 4:
            break
        side = "A" if x > goal else "D"
        if side != held:
            if held:
                win32api.keybd_event(ord(held), 0, 2, 0)
            win32api.keybd_event(ord(side), 0, 0, 0); held = side
        if abs(x - goal) < 22:                          # close: short steps, or it overshoots
            time.sleep(.05); win32api.keybd_event(ord(side), 0, 2, 0); held = None; time.sleep(.15)
        if x != was:
            was, moved = x, time.time()
        elif time.time() - moved > .5:
            a.key(" ", .25); moved = time.time()
finally:
    if held:
        win32api.keybd_event(ord(held), 0, 2, 0)
time.sleep(.4); print("at", position.read(a.h))
