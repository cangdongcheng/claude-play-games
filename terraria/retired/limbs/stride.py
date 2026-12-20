"""stride.py mirror | stride.py a|d SECONDS   the brain travels: mirror home, or walk one way with a jump every 0.4 s
(over steps and small foes). Stops early below about 35% of the red count (the count reads low by day). Freezes the game at the end and prints life."""
import sys, time, win32api, win32con
sys.path.insert(0, ".."); sys.path.insert(0, ".")
import gamepad, little_hands as h, windows as w
full = int(open("full.txt" if __import__("os").path.exists("full.txt") else "../full.txt").read())
def key(k, d): win32api.keybd_event(k, 0, 0, 0); time.sleep(d); win32api.keybd_event(k, 0, 2, 0)
w.bring_to_front(gamepad.hwnd()); time.sleep(.15)
if sys.argv[1] == "mirror":
    for _ in range(12):
        s = h.lit()
        if s == 7: break
        win32api.mouse_event(0x0800, 0, 0, -120 if (7 - s) % 10 <= 5 else 120); time.sleep(.25)
    if h.lit() == 7:
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0); time.sleep(1.8); win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0); time.sleep(.5)
    print("lit", h.lit())
else:
    k = ord(sys.argv[1].upper()); end = time.time() + float(sys.argv[2]); win32api.keybd_event(k, 0, 0, 0)
    try:
        while time.time() < end and h.red() > full * .35:
            key(0x20, .25); time.sleep(.15)
    finally:
        win32api.keybd_event(k, 0, 2, 0)
print("life", round(h.red() / full * 110), "frozen", w.park() if "-run" not in sys.argv else "no")
