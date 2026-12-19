"""The parachute reflex: runs all the time and throws the hook when I fall too deep.  parachute.py [dry]

Death 17: I fell 75 tiles down a shaft I knew by heart, because I was looking at a picture. Falling hurts from 25 tiles
on; a hook in the wall starts the count from zero. The world moves up on the screen while I fall, so the shift between
two looks (20 a second) is my speed. After TILES of real falling: hook to the right, if that does not hold to the left.
If a script has the hands I let go again (the fall counts from zero), else I hang there and can think in peace.
"dry" only writes down what it would do.
"""
import os, sys, time
import numpy as np
import win32api, win32con
import gamepad, probe_hunter as p, terra_io as t
from little_hands import is_busy

DRY = "dry" in sys.argv
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "parachute.pid"), "w").write(str(os.getpid()))
TILES = 13
BOX = (600, 250, 856, 570)                                # around me; my own columns are cut out
UP = win32con.KEYEVENTF_KEYUP


def tap(vk, s):
    win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), 0, 0); time.sleep(s)
    win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), UP, 0)


def look():
    g = t.grab(gamepad.hwnd(), BOX)[::2, ::7].astype(np.int16).sum(2); w = g.shape[1]
    return np.hstack([g[:, : int(w * .4)], g[:, int(w * .62):]]), time.time()


def shift(old, new):
    """How many rows the world went up between two looks; 0 when it did not."""
    still = np.abs(new - old).mean(); n = 46
    d = [np.abs(new[:-s] - old[s:]).mean() for s in range(2, n)]; s = int(np.argmin(d))
    return s + 2 if d[s] < still * .6 and still > 4 else 0


def say(text):
    print(time.strftime("%H:%M:%S"), text, flush=True)


def brake():
    hand = p.Controls(gamepad.hwnd(), False)
    for side in (1, -1, 1, -1):
        hand.aim(728 + 74 * side, 445); time.sleep(.03); tap(0x45, .05); time.sleep(.12)
        one, _ = look(); two, _ = look()
        if shift(one, two) < 4:
            return side
    return 0


scale = 2 / (t.client_rect(gamepad.hwnd())[3] / 819) / 12.14          # rows of my small picture -> tiles
old, then = look(); deep = fast = 0; say("on duty" + (" (dry)" if DRY else ""))
while True:
    if not t.is_foreground(gamepad.hwnd()):
        time.sleep(.3); old, then = look(); deep = 0; continue
    new, now = look(); s = shift(old, new) * scale; speed = s / max(.02, now - then); old, then = new, now
    if speed < 9:                                         # tiles a second; full speed is about 37
        if deep > 8:
            say(f"fell {deep:.0f} tiles, top speed {fast:.0f}")
        deep = fast = 0; continue
    deep += s; fast = max(fast, speed)
    if deep >= TILES and speed > 20 and not DRY:
        busy = is_busy(); side = brake()
        say(f"brake after {deep:.0f} tiles at {speed:.0f}: " + {1: "right", -1: "left", 0: "no hold"}[side]); deep = fast = 0
        if side and busy:
            time.sleep(.1); tap(0x20, .22)
        old, then = look()
