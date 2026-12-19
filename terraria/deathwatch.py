"""deathwatch.py [MINUTES]   counts deaths by itself, so the stream's counter never waits for me (the player, 18 Dec: "this is serious and cheating").
Once a second: is "You were slain" (pink text, middle of the game) on the screen? Then a new row goes into deaths.md at once, numbered
after the last one, with the time; a picture of the screen is kept in deaths/. The cause is mine to add after looking at that picture."""
import os, re, sys, time
import numpy as np
from PIL import Image
import gamepad, terra_io as t, win32gui, little_hands
# 18 Dec: pink afternoon mountains passed the text test twice (false 47 and 49). A death also needs empty hearts.

HERE = os.path.dirname(os.path.abspath(__file__)); DEATHS = os.path.join(HERE, "deaths.md"); PICS = os.path.join(HERE, "deaths")


def slain(g):
    H, W = g.shape[:2]; box = g[int(H * .42):int(H * .5), int(W * .38):int(W * .62)].astype(int)
    return ((box[..., 0] > 200) & (box[..., 1] > 90) & (box[..., 1] < 180) & (box[..., 2] > 90) & (box[..., 2] < 180)).mean() > .02


def last_number():
    nums = [int(m.group(1)) for m in (re.match(r"\| *(\d+) *\|", s) for s in open(DEATHS, encoding="utf-8").read().splitlines()) if m]
    return max(nums, default=0)


def main(minutes):
    os.makedirs(PICS, exist_ok=True); end = time.time() + minutes * 60; was = 0; alive = True   # a new death needs living hearts seen since the last (a frozen death screen was counted twice)
    while time.time() < end:
        time.sleep(1)
        if win32gui.GetForegroundWindow() != gamepad.hwnd():
            continue
        g = np.asarray(t.grab(gamepad.hwnd(), (0, 0, 1456, 819))); life = little_hands.red()
        if life > 300: alive = True
        if alive and slain(g) and time.time() - was > 20 and life < 40:
            was = time.time(); alive = False; n = last_number() + 1; stamp = time.strftime("%H:%M:%S")
            Image.fromarray(g).save(os.path.join(PICS, f"{n}.png"))
            with open(DEATHS, "a", encoding="utf-8") as f:
                f.write(f"| {n} | Claude Two, {time.strftime('%d %b')} {stamp} (counted by deathwatch.py; picture deaths/{n}.png) | cause: to be written | |\n")
            print(stamp, "death", n, flush=True)


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 180)
