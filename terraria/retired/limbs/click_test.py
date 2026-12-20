"""click_test.py   find why my mouse clicks are sometimes ignored (analysis_2026-12-18.md, section 5). RUN ONLY BY DAY, IN A SAFE PLACE,
with the pickaxe on the bar, standing on dirt or stone with nothing near (radar 0). It digs a few tiles beside and under me.

Each variant mines one tile and measures whether the tile changed (pixels of that tile before and after):
  A  aim once, hold 1.2 s                         (what dig_down and use_at do)
  B  re-aim every 50 ms while holding 1.2 s       (what the body does)
  C  as A, right after freeze.py go (park, then bring to front)
  D  as A, after a fresh press-and-release of the left button somewhere harmless
Prints one line per variant: "A changed 41 %" etc. A variant that changes under 10 % failed."""
import os, subprocess, sys, time, win32api, win32con
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE); sys.path.insert(0, UP); sys.path.insert(0, HERE)
from dig_down import c, pick, CX, FEET
import gamepad, terra_io as t, windows as w
import numpy as np
import radar_line

TILES = {"A": (CX - 24, FEET + 6), "B": (CX + 24, FEET + 6), "C": (CX - 24, FEET + 18), "D": (CX + 24, FEET + 18)}


def tile(x, y):
    return t.grab(gamepad.hwnd(), (x - 5, y - 5, x + 5, y + 5)).astype(float)


def mine(x, y, reaim=False, sec=1.2):
    c.aim(x, y); time.sleep(.05); win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0); end = time.time() + sec
    while time.time() < end:
        if reaim: c.aim(x, y)
        time.sleep(.05)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0); time.sleep(.3)


def run():
    if radar_line.count(gamepad.hwnd()) != 0:
        print("not safe: enemies on the radar, no test"); return
    w.bring_to_front(gamepad.hwnd()); time.sleep(.2)
    if not pick(2): print("pickaxe not selected, no test"); return
    for k, (x, y) in TILES.items():
        if k == "C":
            subprocess.run([sys.executable, "-X", "utf8", os.path.join(UP, "freeze.py")]); time.sleep(1)
            subprocess.run([sys.executable, "-X", "utf8", os.path.join(UP, "freeze.py"), "go"]); time.sleep(.3)
        if k == "D":
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0); time.sleep(.05); win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0); time.sleep(.4)
        before = tile(x, y); mine(x, y, reaim=(k == "B")); after = tile(x, y)
        ch = float((np.abs(after - before).sum(2) > 40).mean())
        print(f"{k} changed {ch:.0%}" + ("" if ch >= .1 else "  FAILED"), flush=True)


if __name__ == "__main__":
    run()
