"""The eye for health bars:  bars.py [PICTURE]     where are wounded monsters?

A wounded monster carries a bar of 20x5 pixels under its feet, green to yellow to red, dimmer in the dark. It moves with the
monster and cannot be confused with much: too wide for a torch, too low for the yellow square of the smart cursor.
Dirt has green = .69 of red, so it lies just between a yellow bar and a red one (measured).
Found in my own film, after a skeleton in a dark lake took 900 of 950 from me and the turret had not fired once.
"""
import sys
import numpy as np
from PIL import Image

BOX = (378, 130, 1078, 640)


def bars(g, x0=0, y0=0):
    """Middle points of the monsters (above their bars) in a picture at reference size, nearest first."""
    g = g.astype(int); top = g[:, :, :2].max(2)
    m = (top > 38) & (g[:, :, 2] < top * .42) & ((g[:, :, 1] > g[:, :, 0] * .72) | (g[:, :, 1] < g[:, :, 0] * .55)); found = []
    long = np.zeros(m.shape, int); run = np.zeros(m.shape[0], int)
    for x in range(m.shape[1]):                           # length of the run of bar colour that ends here
        run = (run + 1) * m[:, x]; long[:, x] = run
    ends = (long >= 10) & (long <= 34) & (np.pad(long, ((0, 0), (0, 1)))[:, 1:] == 0)
    for y, x in zip(*np.nonzero(ends)):
        w = long[y, x]; mid = x - w // 2
        if found and any(abs(mid - fx) < 14 and 0 <= y - fy < 15 for fx, fy, _, _ in found):
            i = next(i for i, f in enumerate(found) if abs(mid - f[0]) < 14 and 0 <= y - f[1] < 15)
            found[i][2] = y - found[i][1] + 1; found[i][3] = max(found[i][3], w)
        else:
            found.append([mid, y, 1, w])
    good = [(int(x + x0), int(y + y0 - 26)) for x, y, rows, w in found if 3 <= rows <= 8 and w >= 12]
    return sorted(good, key=lambda p: np.hypot(p[0] - 728, p[1] - 409))


def look():
    import autoplay as a, terra_io as t
    g = t.grab(a.h, BOX)[:, :, :3]
    return bars(np.asarray(Image.fromarray(g).resize((BOX[2] - BOX[0], BOX[3] - BOX[1]), Image.BOX)), BOX[0], BOX[1])


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for f in sys.argv[1:]:
            print(f, bars(np.asarray(Image.open(f).convert("RGB").crop(BOX)), BOX[0], BOX[1]))
    else:
        import time
        look(); b = time.time(); print(look(), f"{time.time() - b:.3f} s")
