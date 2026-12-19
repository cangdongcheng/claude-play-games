"""swing.py SECONDS   blind fighter for nights: sword (slot 1) swinging, facing the side the life loss came from.
Swings left and right in turns; when life drops it jumps and keeps swinging; below 30% it runs right with jumps for 3 s."""
import os, sys, time, win32api, win32con
sys.path.insert(0, ".."); sys.path.insert(0, ".")
import gamepad, little_hands as h, windows as w, probe_hunter as p
UP = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FULL = int(open(os.path.join(UP, "full.txt")).read())
c = p.Controls(gamepad.hwnd(), False); w.bring_to_front(gamepad.hwnd()); time.sleep(.15)
for _ in range(14):
    s = h.lit()
    if s == 1: break
    win32api.mouse_event(0x0800, 0, 0, -120 if (1 - s) % 10 <= 5 else 120); time.sleep(.22)
def key(k, t=.12): win32api.keybd_event(k, 0, 0, 0); time.sleep(t); win32api.keybd_event(k, 0, 2, 0)
end = time.time() + float(sys.argv[1]); last = h.red(); side = 1; shown = 0
while time.time() < end:
    c.aim(728 + 45 * side, 405); win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0); time.sleep(.6)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0); r = h.red()
    if r < .3 * FULL:
        print(time.strftime("%H:%M:%S"), "low life: running", r, flush=True); win32api.keybd_event(0x44, 0, 0, 0)
        for _ in range(7): key(0x20, .15); time.sleep(.3)
        win32api.keybd_event(0x44, 0, 2, 0)
    elif r < last:
        key(0x20, .15)
    else:
        side = -side
    last = r
    if time.time() > shown + 10: shown = time.time(); print(time.strftime("%H:%M:%S"), "life", round(100 * r / FULL), "%", flush=True)
