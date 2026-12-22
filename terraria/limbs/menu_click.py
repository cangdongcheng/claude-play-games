"""menu_click.py X,Y [X,Y ...]   held left clicks (0.15 s) at 1456x819 frame points, 0.8 s apart: for the game's menus."""
import sys, time, win32api, win32con
sys.path.insert(0, ".."); sys.path.insert(0, ".")
import gamepad, windows as w, probe_hunter as p
w.bring_to_front(gamepad.hwnd()); time.sleep(.2); c = p.Controls(gamepad.hwnd(), False)
def tap(vk, shift=False, hold=.1):
    assert vk != 27, "Escape is never pressed"
    if shift: win32api.keybd_event(0x10, 0, 0, 0); time.sleep(.03)
    win32api.keybd_event(vk, 0, 0, 0); time.sleep(hold); win32api.keybd_event(vk, 0, win32con.KEYEVENTF_KEYUP, 0); time.sleep(.05)
    if shift: win32api.keybd_event(0x10, 0, win32con.KEYEVENTF_KEYUP, 0); time.sleep(.03)
for a in sys.argv[1:]:
    # 21 Dec quiz: dark:WHY = the logged 5 s emergency allowance (gamepad.allow_dark), so a menu exit can be sent from a dark place
    if a.startswith("dark:"): gamepad.allow_dark(a[5:], 5); continue
    # 21 Dec: also key:NAME (a binding by its name, read from the game's own file; never Escape), key:Enter, text:WORDS (a name box)
    if a.startswith("key:"):
        sys.path.insert(0, "core"); sys.path.insert(0, "../core"); import bodies
        # key:NAME:SECONDS holds it that long (21 Dec: the step table, how far a press of a given length moves me)
        nm, _, hs = a[4:].partition(":")
        vk = 13 if nm == "Enter" else bodies.bindings()[nm]; assert isinstance(vk, int), f"{a}: not a keyboard key"
        tap(vk, hold=float(hs) if hs else .1); time.sleep(.6); continue
    # 23 Dec: fixed:NAME = a key the game fixes itself (knowledge/menus/fixed_keys.json, from the wiki): the fps/ups counter
    if a.startswith("fixed:"):
        import json, os
        K = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "knowledge", "menus", "fixed_keys.json"), encoding="utf-8"))["keys"]
        tap(int(K[a[6:]]["vk"])); time.sleep(.6); continue
    if a.startswith("text:"):
        for ch in a[5:]: tap(0x20 if ch == " " else ord(ch.upper()), shift=ch.isupper()); 
        time.sleep(.4); continue
    # 21 Dec evening: h:X,Y = move there and stay (a tooltip to read), r:X,Y = a held RIGHT click (open a Present in the bag)
    if a[:2] in ("h:", "r:"):
        x, y = map(int, a[2:].split(",")[:2]); c.aim(x - 6, y - 4); time.sleep(.15); c.aim(x, y); time.sleep(.3)
        if a[0] == "r":
            win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN, 0, 0); time.sleep(.2); win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP, 0, 0); time.sleep(.8)
        continue
    x, y = map(int, a.split(",")[:2]); hold = float(a.split(",")[2]) if a.count(",") > 1 else .15       # X,Y or X,Y,HOLD seconds
    c.aim(x - 6, y - 4); time.sleep(.15); c.aim(x, y); time.sleep(.25)                                    # arrive by moving: the game sees a hover first
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0); time.sleep(hold); win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0); time.sleep(.8)
