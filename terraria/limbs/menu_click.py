"""menu_click.py X,Y [X,Y ...]   held left clicks (0.15 s) at 1456x819 frame points, 0.8 s apart: for the game's menus."""
import sys, time, win32api, win32con
sys.path.insert(0, ".."); sys.path.insert(0, ".")
import gamepad, windows as w, probe_hunter as p
w.bring_to_front(gamepad.hwnd()); time.sleep(.2); c = p.Controls(gamepad.hwnd(), False)
for a in sys.argv[1:]:
    x, y = map(int, a.split(",")[:2]); hold = float(a.split(",")[2]) if a.count(",") > 1 else .15       # X,Y or X,Y,HOLD seconds
    c.aim(x - 6, y - 4); time.sleep(.15); c.aim(x, y); time.sleep(.25)                                    # arrive by moving: the game sees a hover first
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0); time.sleep(hold); win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0); time.sleep(.8)
