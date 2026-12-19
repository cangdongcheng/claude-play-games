"""gamepad.py   the one place that touches the game's window, keys and mouse (system review, 19 Dec: about 12 key helpers, and 25
files importing the Martian-era autoplay.py only to learn the window handle, which also loaded the whole old stack).

Nothing happens on import: the window is found on first use, and found again if it went away.
    hwnd()                  the game window, or None
    key(vk, down)           one key down or up (with its scan code: what day.py and game.py sent)
    tap(vk, s=.1)           press and let go (tap about 0.1 s: shorter presses are often missed, CLAUDE.md)
    mouse(down)             the left button
    point(x, y)             the pointer to (x, y) in reference points of the 1456 x 819 picture; returns the screen place
    wheel(notches)          turn the wheel (120 per notch)
    front() / park()        raise the game (it runs) / leave the desktop in front (it stays frozen)
    playing()               the game is in front
    Held(dry)               holds a SET of keys and the mouse, and sends only changes (as game.Keys and day.Hands did)
Escape is never pressed: while Claude controls the screen it is Claude's own emergency stop (CLAUDE.md).
"""
import os, time
import win32api, win32con, win32gui
import terra_io as t, windows

ESC = 0x1B
_hwnd = None


def hwnd():
    global _hwnd
    if not _hwnd or not win32gui.IsWindow(_hwnd): _hwnd = t.find_terraria()
    return _hwnd


_FLAG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sentinel.flag")


def _wait_for_sentinel():
    """While the sentinel fights (limbs/sentinel.py), every other script's keys and clicks wait (at most 20 s), and are let go first."""
    if os.environ.get("SENTINEL_CHILD") or not os.path.exists(_FLAG):
        return
    end = time.time() + 20
    while os.path.exists(_FLAG) and time.time() < end:
        time.sleep(.05)


def key(vk, down):
    if vk == ESC: raise ValueError("never press Escape from a script")
    if down: _wait_for_sentinel()
    win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), 0 if down else win32con.KEYEVENTF_KEYUP, 0)


def tap(vk, s=.1):
    key(vk, True); time.sleep(s); key(vk, False)


def mouse(down):
    if down: _wait_for_sentinel()
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN if down else win32con.MOUSEEVENTF_LEFTUP, 0, 0)


def point(x, y):
    _wait_for_sentinel()
    l, u, w, h = t.client_rect(hwnd())
    at = int(l + x / t.REF_W * w), int(u + y / t.REF_H * h)
    win32api.SetCursorPos(at)
    return at


def wheel(notches):
    win32api.mouse_event(0x0800, 0, 0, int(120 * notches))


def front():
    """Raise the game (it runs), hide the old co-pilot's "Paused by Claude" label if it shows, and give the game a moment (as autoplay.front did)."""
    ok = windows.bring_to_front(hwnd())
    label = win32gui.FindWindow("Static", "Paused by Claude")
    if label: win32gui.ShowWindow(label, win32con.SW_HIDE)
    time.sleep(.3)
    return ok


def park():
    return windows.park()


def playing():
    return bool(hwnd()) and t.is_foreground(hwnd())


class Held:
    """What is held down now; only changes are sent. dry: send nothing (practice, films). log: the last 400 changes."""
    def __init__(self, dry=False):
        self.dry, self.down, self.log = dry, set(), []

    def send(self, what, on):
        self.log = self.log[-400:] + [(time.time(), what, on)]
        if self.dry: return
        if what == "mouse": mouse(on)
        else: key(what, on)

    def hold(self, wanted):
        wanted = set(wanted)
        for k in self.down - wanted: self.send(k, False)
        for k in wanted - self.down: self.send(k, True)
        self.down = wanted

    def free(self):
        self.hold(set())
