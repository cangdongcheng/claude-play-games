"""Watch for things a player would stop for, and say so at once: lookout.py MINUTES

- a gold critter's name, in gold letters, on the rare creatures line (catch it with the net, slot 9)
- a blue message at the bottom left: a traveling merchant or a new villager arriving or leaving
Prints one line per event, adds it to status.txt, and saves a picture of it as event.png.
"""
import os, sys, time
import numpy as np
from PIL import Image
import terra_io as t, probe_hunter as p, copilot as c

MESSAGES = (60, 590, 700, 800)


def gold_name(hwnd):
    a = t.grab(hwnd, (1256, 316, 1430, 333)).astype(int)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    m = (r > 120) & (g > 0.6 * r) & (b < 0.55 * r)
    m[m.mean(1) > 0.5] = False                          # a platform behind the panel is a full row
    # Letters are thin strokes along the whole line; scenery behind the panel is a solid patch.
    return m.sum() > 60 and m.mean() < 0.35 and (m.any(0).reshape(1, -1)[:, :m.shape[1] // 3]).mean() > 0.45


def blue_message(hwnd):
    a = t.grab(hwnd, MESSAGES).astype(int)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    m = (b > 170) & (r < 0.45 * b) & (g > 0.35 * b) & (g < 0.65 * b)
    rows = m.sum(1)
    return 150 < m.sum() < 4000 and np.sort(rows)[-12:].sum() > 0.4 * m.sum()


if __name__ == "__main__":
    h, end, last, streak = t.find_terraria(), time.time() + 60 * float(sys.argv[1]), {}, {}
    checks = {"GOLD CRITTER on the Shellphone! Net is slot 9": gold_name,
              "A blue message appeared: merchant or villager news": blue_message}
    while time.time() < end:
        if t.is_foreground(h) and not c.View(h).inventory_open():
            for text, check in checks.items():
                streak[text] = streak.get(text, 0) + 1 if check(h) else 0
                if streak[text] == 2 and time.time() - last.get(text, 0) > 60:
                    last[text] = time.time()
                    Image.fromarray(t.grab(h, (0, 0, t.REF_W, t.REF_H))).save(os.path.join(c.HERE, "event.png"))
                    p.tell(text + ".")
                    print(text, flush=True)
        time.sleep(.4)
