"""dig_at.py [a|d SECONDS] X,Y [X,Y ...]   walk a little (optional), then break what is at each frame point with the pickaxe.
For tombstones: they turn home into a graveyard (zombies, ravens, ghosts even by day). Freezes the game at the end."""
import sys, time, win32api, win32con
sys.path.insert(0, __file__.rsplit("\\", 2)[0] if "\\" in __file__ else ".."); sys.path.insert(0, "..")
import gamepad, little_hands as h, windows as w, probe_hunter as p
args = sys.argv[1:]; w.bring_to_front(gamepad.hwnd()); time.sleep(.15); c = p.Controls(gamepad.hwnd(), False)
if args and args[0] in ("a", "d"):
    k = ord(args[0].upper()); win32api.keybd_event(k, 0, 0, 0); time.sleep(float(args[1])); win32api.keybd_event(k, 0, 2, 0); args = args[2:]; time.sleep(.3)
for _ in range(12):
    s = h.lit()
    if s == 2: break
    win32api.mouse_event(0x0800, 0, 0, -120 if (2 - s) % 10 <= 5 else 120); time.sleep(.25)
print("lit", h.lit())
if h.lit() == 2:
    for a in args:
        x, y = map(int, a.split(",")); c.aim(x, y); time.sleep(.05)
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0); time.sleep(float(__import__("os").environ.get("HOLD", 1.6))); win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0)
print("red", h.red(), "frozen", w.park())
