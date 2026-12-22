"""Freeze and unfreeze the game by changing which window is in front.

Needs Terraria's "Pause When Unfocused" setting on. Escape is never pressed: while Claude
controls the screen, Escape is the emergency stop for Claude itself.
"""
import threading, time
import win32api, win32con, win32gui
import terra_io as t


def bring_to_front(hwnd):
    """Raise a window. Windows only allows this right after a key event, hence the Alt tap."""
    # 23 Dec: the game was found minimised after a park (a click then went nowhere and the dark guard could not see): restore first
    if win32gui.IsIconic(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE); time.sleep(0.8)
    for _ in range(3):
        if win32gui.GetForegroundWindow() == hwnd:
            return True
        win32api.keybd_event(win32con.VK_MENU, 0, 0, 0)
        win32api.keybd_event(win32con.VK_MENU, 0, win32con.KEYEVENTF_KEYUP, 0)
        try:
            win32gui.SetForegroundWindow(hwnd)
        except win32gui.error:
            pass
        time.sleep(0.15)
    return win32gui.GetForegroundWindow() == hwnd


def park():
    """Leave the desktop in front, so the game stays frozen after our own window is gone. If the player works in another
    window, the game is frozen already: leave that window alone."""
    now = win32gui.GetForegroundWindow()
    if now and "Terraria" not in win32gui.GetWindowText(now):
        _keep_shown(); return True
    ok = bring_to_front(win32gui.FindWindow("Progman", None)); time.sleep(0.3); _keep_shown()
    return ok


def _keep_shown():
    """23 Dec: a fullscreen game minimises itself when parked; put its picture back without focus (terra_io.show_unfocused)."""
    try:
        h = t.find_terraria() if hasattr(t, "find_terraria") else None
        if h is None:
            import gamepad; h = gamepad.hwnd()
        t.show_unfocused(h)
    except Exception: pass


class PauseWindow(threading.Thread):
    """A small label over the game. Putting it in front freezes the game."""
    def __init__(self, game):
        super().__init__(daemon=True)
        self.game, self.hwnd, self.made = game, None, threading.Event()
        self.start()
        self.made.wait(3)

    def run(self):
        x, y, w, _ = t.client_rect(self.game)
        self.hwnd = win32gui.CreateWindowEx(
            win32con.WS_EX_TOPMOST | win32con.WS_EX_TOOLWINDOW, "STATIC", "Paused by Claude",
            win32con.WS_POPUP | win32con.WS_BORDER | win32con.SS_CENTER,
            x + w // 2 - 110, y + 70, 220, 26, 0, 0, 0, None)
        self.made.set()
        win32gui.PumpMessages()

    def freeze(self):
        """True when the game is no longer in front."""
        if t.is_foreground(self.game):
            win32gui.ShowWindow(self.hwnd, win32con.SW_SHOWNA)
            bring_to_front(self.hwnd)
        return not t.is_foreground(self.game)

    def unfreeze(self):
        ok = bring_to_front(self.game)
        win32gui.ShowWindow(self.hwnd, win32con.SW_HIDE)
        return ok


def polite(quiet=5, most=90):
    """Wait until nobody has typed or moved the mouse for a while: never pull the game over somebody's sentence."""
    end = time.time() + most
    while time.time() < end and (win32api.GetTickCount() - win32api.GetLastInputInfo()) / 1000 < quiet:
        time.sleep(.3)
