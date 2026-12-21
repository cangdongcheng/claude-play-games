"""menu_click.py X,Y [X,Y ...]   held left clicks (0.15 s) at 1456x819 frame points, 0.8 s apart: for the game's menus."""
import sys, time, win32api, win32con
sys.path.insert(0, ".."); sys.path.insert(0, ".")
import gamepad, windows as w, probe_hunter as p
w.bring_to_front(gamepad.hwnd()); time.sleep(.2); c = p.Controls(gamepad.hwnd(), False)
def tap(vk, shift=False):
    assert vk != 27, "Escape is never pressed"
    if shift: win32api.keybd_event(0x10, 0, 0, 0); time.sleep(.03)
    win32api.keybd_event(vk, 0, 0, 0); time.sleep(.1); win32api.keybd_event(vk, 0, win32con.KEYEVENTF_KEYUP, 0); time.sleep(.05)
    if shift: win32api.keybd_event(0x10, 0, win32con.KEYEVENTF_KEYUP, 0); time.sleep(.03)
for a in sys.argv[1:]:
    # 21 Dec: also key:NAME (a binding by its name, read from the game's own file; never Escape), key:Enter, text:WORDS (a name box)
    if a.startswith("key:"):
        sys.path.insert(0, "core"); sys.path.insert(0, "../core"); import bodies
        vk = 13 if a[4:] == "Enter" else bodies.bindings()[a[4:]]; assert isinstance(vk, int), f"{a}: not a keyboard key"
        tap(vk); time.sleep(.6); continue
    if a.startswith("text:"):
        for ch in a[5:]: tap(0x20 if ch == " " else ord(ch.upper()), shift=ch.isupper()); 
        time.sleep(.4); continue
    x, y = map(int, a.split(",")[:2]); hold = float(a.split(",")[2]) if a.count(",") > 1 else .15       # X,Y or X,Y,HOLD seconds
    c.aim(x - 6, y - 4); time.sleep(.15); c.aim(x, y); time.sleep(.25)                                    # arrive by moving: the game sees a hover first
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0); time.sleep(hold); win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0); time.sleep(.8)
