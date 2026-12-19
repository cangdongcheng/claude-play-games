"""The third eye:  eye.py     looks at the whole picture every second and writes down what is worth a visit

Sampling and caching: it looks often and cheaply, knows only a few colours, and speaks (one line) only about something
new. seen.txt is the place book: time, what, where on the screen (reference pixels), and where that is on the world
as far as my own measured steps tell (tiles from where the eye was started). Places get old: caves change.
"""
import os, time
import numpy as np
import autoplay as a, copilot as c, terra_io as t
from go import ground, slide

HERE = os.path.dirname(os.path.abspath(__file__)); BOOK = os.path.join(HERE, "seen.txt")
view = c.View(a.h); X = Y = 0.0; known = []; last = None; turn = 0


def lumps(mask, k, least, most):
    """Middles of the blobs on a grid of 12-pixel cells: (x, y, filled pixels) in reference pixels."""
    s = int(12 * k); h, w = mask.shape; g = mask[:h // s * s, :w // s * s].reshape(h // s, s, -1, s).mean((1, 3))
    s9 = np.pad(g, 1); s9 = sum(s9[1 + j:s9.shape[0] - 1 + j, 1 + i:s9.shape[1] - 1 + i] for j in (-1, 0, 1) for i in (-1, 0, 1))
    out = []
    while s9.max() > least and len(out) < 6:
        y, x = np.unravel_index(int(s9.argmax()), s9.shape)
        if s9[y, x] < most:
            out.append((x * 12 + 6, y * 12 + 6))
        s9[max(0, y - 3):y + 4, max(0, x - 3):x + 4] = 0
    return out


def note(what, x, y):
    wx, wy = X + (x - 728) / 12.14, Y + (y - 409) / 12.14
    if any(w == what and abs(wx - u) < 7 and abs(wy - v) < 7 for w, u, v in known):
        return
    known.append((what, wx, wy)); line = f"{time.strftime('%H:%M:%S')} {what} at {x:.0f},{y:.0f} (world {wx:.0f},{wy:.0f})"
    print(line, flush=True); open(BOOK, "a", encoding="utf8").write(line + "\n")


while True:
    time.sleep(.2); turn += 1
    if not t.is_foreground(a.h) or view.inventory_open():
        last = None; continue
    new, _ = ground()
    if last is not None:
        dx, dy = slide(last, new)
        if abs(dx) < 80 and abs(dy) < 110:
            X += dx / 12.14; Y += dy / 12.14
    last = new
    if turn % 5:
        continue
    g = t.grab(a.h, (0, 0, 1456, 819)).astype(int); k = g.shape[1] / 1456; R, G, B = g[:, :, 0], g[:, :, 1], g[:, :, 2]
    free = np.ones(R.shape, bool); b = lambda x0, y0, x1, y1: free.__setitem__((slice(int(y0 * k), int(y1 * k)), slice(int(x0 * k), int(x1 * k))), False)
    b(0, 0, 400, 100); b(1200, 0, 1456, 270); b(690, 375, 766, 435); b(0, 740, 560, 819)      # the displays and I myself
    for q in lumps((R > 150) & (G < 75) & (B > 45) & (B < 130) & (R - B > 90) & free, k, .9, 6.5):
        note("RED like a Life Crystal", *q)
    for q in lumps((R > 165) & (G > 140) & (B < 70) & (abs(R - G) < 45) & free, k, 1.6, 9):
        note("gold or yellow", *q)
