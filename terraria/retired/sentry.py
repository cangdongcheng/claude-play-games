"""sentry.py MINUTES   a fast guard beside my hand moves (18 Dec, deaths 44 and 46: slimes hit me for minutes between my slow moves).
Ten times a second it reads the hearts. When life drops, it stabs with the sword (slot 1) to both sides for a moment and hops,
then gives the slot back. It does nothing else, so my own moves keep the keys the rest of the time. Below 25 % it says so on stdout.
Stops by itself after MINUTES, or when the file sentry.stop exists. Runs only while Terraria is in front."""
import os, sys, time
import win32api, win32con, win32gui
import gamepad, little_hands as h, probe_hunter as p

HERE = os.path.dirname(os.path.abspath(__file__)); STOP = os.path.join(HERE, "sentry.stop")
FULL = int(open(os.path.join(HERE, "full.txt")).read())


def wheel_to(slot):
    for _ in range(12):
        s = h.lit()
        if s == slot or not s: return s
        win32api.mouse_event(0x0800, 0, 0, -120 if (slot - s) % 10 <= 5 else 120); time.sleep(.12)
    return h.lit()


def main(minutes):
    if os.path.exists(STOP): os.remove(STOP)
    c = p.Controls(gamepad.hwnd(), False); end = time.time() + minutes * 60; last = h.red(); fights = 0
    while time.time() < end and not os.path.exists(STOP):
        time.sleep(.1)
        if win32gui.GetForegroundWindow() != gamepad.hwnd():
            continue
        r = h.red()
        if r == 0 or r > last:                                  # dead, or healed / respawned
            last = r; continue
        if r < last - 8:
            fights += 1; before = h.lit(); pos = win32api.GetCursorPos(); wheel_to(1)
            for ax, ay in ((768, 405), (688, 405), (728, 360), (768, 380)):   # right, left, over the head (death 47: a slime on my head)
                c.aim(ax, ay); win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0); time.sleep(.3)
                win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0)
            win32api.keybd_event(0x20, 0, 0, 0); time.sleep(.12); win32api.keybd_event(0x20, 0, 2, 0)
            if before and before != 1: wheel_to(before)
            win32api.SetCursorPos(pos)
            print(time.strftime("%H:%M:%S"), "hit: fought back", fights, "life", round(100 * h.red() / FULL), "%", flush=True)
            r = h.red()
        last = r


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 60)
