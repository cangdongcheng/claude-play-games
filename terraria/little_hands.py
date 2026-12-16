"""Choosing a hotbar slot."""
import time
import win32api, win32con
import autoplay as a, terra_io as t


def lit():
    """The selected hotbar slot, 1-10: its square is yellow."""
    for n in range(10):
        r, g, b = t.grab(a.h, (19 + 32.3 * n, 18, 27 + 32.3 * n, 23)).reshape(-1, 3).mean(0)
        if r > 170 and g > 140 and b < 130:
            return n + 1


def slot(n):
    """By the mouse wheel: some number keys are bound to other things in this game."""
    for _ in range(14):
        now = lit()
        if now == n:
            return
        back = now is None or (now - n) % 10 <= 5
        win32api.mouse_event(win32con.MOUSEEVENTF_WHEEL, 0, 0, 120 if back else -120); time.sleep(.09)
    raise SystemExit(f"slot {n} not reached, at {lit()}")
