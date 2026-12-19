"""Right-click the merchant wherever he stands near me: find his white beard and yellow hat in the picture.  frank.py"""
import subprocess, sys, time
import numpy as np
import gamepad, terra_io as t

BOX = (630, 340, 826, 500)


def find():
    g = t.grab(gamepad.hwnd(), BOX).astype(int); r, gr, b = g[:, :, 0], g[:, :, 1], g[:, :, 2]; k = (BOX[2] - BOX[0]) / g.shape[1]
    coat = (r > 120) & (gr > 70) & (gr < r * .75) & (b < 70); beard = (g.min(2) > 130) & (g.max(2) - g.min(2) < 40)
    best = None
    for y in range(0, g.shape[0] - 40, 3):
        for x in range(0, g.shape[1] - 28, 3):
            n = min(coat[y:y + 40, x:x + 28].sum(), 3 * beard[y:y + 40, x:x + 28].sum())
            if abs(BOX[0] + (x + 14) * k - 728) > 26 or abs(BOX[1] + (y + 20) * k - 409) > 34:
                best = max(best or (0,), (n, BOX[0] + (x + 14) * k, BOX[1] + (y + 20) * k))
    return best


def still():
    g = t.grab(gamepad.hwnd(), (300, 100, 1100, 440)).astype(int); time.sleep(.5); return abs(g - t.grab(gamepad.hwnd(), (300, 100, 1100, 440)).astype(int)).mean() < .02


if __name__ == "__main__":
    for _ in range(5):
        n, x, y = find(); print("at", round(x), round(y), "sure", n)
        subprocess.run([sys.executable, "talk_to.py", str(x), str(y)], capture_output=True); time.sleep(.3)
        if still():
            print("talking"); break
