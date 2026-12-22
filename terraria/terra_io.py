"""Read-only helpers: find the Terraria window and grab small regions of it.

Coordinates are fractions of the game's client area, so they do not depend on
which monitor the game is on.
"""
import time
import os
import ctypes

import numpy as np
import win32con
import win32gui
import win32process
import win32ui

# Use physical pixels on every monitor.
ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))

# Layout measured on a 1456x819 screenshot of the game.
REF_W, REF_H = 1456.0, 819.0
LINES = {  # info-accessory text lines: x0, y0, x1, y1
    "treasure": (1258, 300, 1425, 315),
    "rare": (1258, 317, 1425, 332),
    "enemies": (1258, 333, 1425, 348),
    "altitude": (1258, 350, 1425, 365),
}


def find_terraria():
    """Return the hwnd of the visible window owned by Terraria.exe, or None."""
    hits = []

    def cb(hwnd, _):
        if win32gui.IsWindowVisible(hwnd) and win32gui.GetWindowText(hwnd).startswith("Terraria"):
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
            if h:
                buf = ctypes.create_unicode_buffer(1024)
                size = ctypes.c_ulong(1024)
                ctypes.windll.kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size))
                ctypes.windll.kernel32.CloseHandle(h)
                if buf.value.lower().endswith("\\terraria.exe"):
                    hits.append(hwnd)
        return True

    win32gui.EnumWindows(cb, None)
    return hits[0] if hits else None


def client_rect(hwnd):
    """Client area in physical screen pixels: x, y, w, h."""
    _, _, w, h = win32gui.GetClientRect(hwnd)
    x, y = win32gui.ClientToScreen(hwnd, (0, 0))
    return x, y, w, h


SHARED = {"use": os.environ.get("CPG_NO_SHARED_FRAME") != "1", "given": 0, "own": 0}


def show_unfocused(hwnd, wait=0.7):
    """23 Dec: with the game's Fullscreen setting on, it MINIMISES whenever another window comes in front (my park): a picture of
    it is then a 199 x 34 strip (sight 0, 'no floor lit'), and the recorder's screen copy ends. Shown again WITHOUT focus it stays
    on its screen, frozen as parked (measured: 0 pixels changed in 1.5 s, still not in front after 3 s). -> True when it had to."""
    if not hwnd or not win32gui.IsIconic(hwnd): return False
    win32gui.ShowWindow(hwnd, win32con.SW_SHOWNOACTIVATE); time.sleep(wait)
    return True


def grab(hwnd, box, own=False):
    """Grab a box given in reference coordinates; returns an HxWx3 RGB array. own=True: always my own copy of the screen
    (a clock that counts pictures, core/speed_probe.py, must not get the recorder's 15 a second).
    While my recorder films (watch_player light=True) the picture is ITS newest one (shared_frame: fresh within 0.15 s, the same
    pixels, checked), so the screen is copied once for the film and the loop; otherwise, or when that one is old, my own copy."""
    show_unfocused(hwnd)                                                       # a minimised game has no picture: put it back, unfocused
    cx, cy, cw, ch = client_rect(hwnd)
    x0, y0 = int(box[0] / REF_W * cw), int(box[1] / REF_H * ch)
    x1, y1 = int(box[2] / REF_W * cw), int(box[3] / REF_H * ch)
    w, h = x1 - x0, y1 - y0
    if SHARED["use"] and not own:
        try:
            import shared_frame
            a = shared_frame.read((x0, y0, x1, y1), (cw, ch))
        except Exception: a = None
        if a is not None: SHARED["given"] += 1; return a
    SHARED["own"] += 1
    screen = win32gui.GetDC(0)
    src = win32ui.CreateDCFromHandle(screen)
    mem = src.CreateCompatibleDC()
    bmp = win32ui.CreateBitmap()
    bmp.CreateCompatibleBitmap(src, w, h)
    mem.SelectObject(bmp)
    mem.BitBlt((0, 0), (w, h), src, (cx + x0, cy + y0), win32con.SRCCOPY)
    arr = np.frombuffer(bmp.GetBitmapBits(True), np.uint8).reshape(h, w, 4)[:, :, 2::-1].copy()
    win32gui.DeleteObject(bmp.GetHandle())
    mem.DeleteDC()
    src.DeleteDC()
    win32gui.ReleaseDC(0, screen)
    return arr


screen_grab = grab      # the screen itself, always: game.Game and player.py replace `grab` with a crop of their own picture
                        # (20 Dec: the live loop saw preflight's one picture for 60 s and felt neither hit nor death)


def is_foreground(hwnd):
    return win32gui.GetForegroundWindow() == hwnd


# The dark guard (gamepad.py) wraps win32api's key and button calls; importing it here puts it in every process that sees the game.
try:
    import gamepad as _gamepad
except Exception as _e:                      # loud, never silent
    import sys as _sys; print(f"DARK GUARD NOT INSTALLED: {type(_e).__name__}: {_e}", file=_sys.stderr)
