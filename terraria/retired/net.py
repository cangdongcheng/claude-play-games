"""Sweep the ground with the bug net (slot 9): net.py "D4 A8 D4" walks right 4 s, left 8 s, right 4 s."""
import sys, time
import win32api, win32con
import position, probe_hunter as p, terra_io as t, windows

h = t.find_terraria()
windows.bring_to_front(h); time.sleep(.4)
c = p.Controls(h, False)
tap = lambda k, s=.1: (win32api.keybd_event(ord(k), 0, 0, 0), time.sleep(s), win32api.keybd_event(ord(k), 0, 2, 0))


def slot_lit(n):
    """Is hotbar slot n the selected, yellow one?"""
    x = 16 + (n - 1) * 31.9
    r, g, b = t.grab(h, (x + 2, 22, x + 8, 46)).reshape(-1, 3).mean(0)
    return r > 180 and g > 150 and b < 110


def gold_name():
    """A gold critter's name in gold letters on the rare creatures line."""
    a = t.grab(h, t.LINES["rare"]).astype(int)
    return int(((a[:, :, 0] > 150) & (a[:, :, 0] - a[:, :, 2] > 90)).sum()) > 60


tap("8"); time.sleep(.3)                               # key 9 is not bound here: one wheel notch on
win32api.mouse_event(win32con.MOUSEEVENTF_WHEEL, 0, 0, -120, 0); time.sleep(.4)
if not slot_lit(9):
    sys.exit("the net is not selected")
held, why, seen = None, "done", []
start = time.time()
try:
    for leg in sys.argv[1].split():
        side, end = leg[0], time.time() + float(leg[1:])
        c.aim(728 + (55 if side == "D" else -55), 425)
        was, moved = None, time.time()
        while time.time() < end:
            if not t.is_foreground(h) or c.user_moved():
                why = "the player took over"; raise SystemExit
            if not p.heart_full(h, 12):
                why = "health low"; raise SystemExit
            if held != side:
                if held:
                    win32api.keybd_event(ord(held), 0, 2, 0)
                win32api.keybd_event(ord(side), 0, 0, 0); held = side
            c.press(); time.sleep(.12); c.release(); time.sleep(.1)
            seen.append((round(time.time() - start, 1), gold_name()))
            x = position.read(h)[0]
            if x is not None and x != was:
                was, moved = x, time.time()
            elif time.time() - moved > .6:
                tap(" ", .25); moved = time.time()             # a step in the way: jump
finally:
    if held:
        win32api.keybd_event(ord(held), 0, 2, 0)
    c.release()
    print(why, position.read(h), "gold name seen at", [a for a, b in seen if b])
