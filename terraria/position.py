"""Read the Shellphone's position lines: feet from the world's centre, and height.

East or west is not read: everything the scripts visit here is on the west side.

Needs the "Position" and depth readouts on, as the 6th and 7th lines of the panel. The font never
changes size, so fixed digit pictures (digits.npz) are matched from left to right, touching or not.
Run directly to print the position.
"""
import os
import numpy as np
import terra_io as t

HERE = os.path.dirname(os.path.abspath(__file__))
BOX = (1258, 347, 1330, 381)          # both lines; sampled at the window's own size
SPLIT = 22                            # pixel row between the two lines


def ink(line):
    """Brightness of the text from 0 to 1. The text is pure grey, so colour counts against a pixel:
    that removes sky and leaves in daylight. It also fades in and out, so scale by its own peak."""
    f = line.astype(float)
    lo = np.clip(f.min(2) - 1.5 * (f.max(2) - f.min(2)), 0, None)
    return np.clip((lo - 25) / max(np.percentile(lo, 98.5) - 25, 60), 0, 1)


def number(line, known):
    """Digits from the left up to the foot mark. Returns (value, end column), or None without that mark:
    a number cut short ("1" for 150) once flew us off to a sky island."""
    a, text, whole = ink(line), "", False
    cols = np.nonzero(a.max(0) > 0.5)[0]
    if not len(cols):
        return None, 0
    x = int(cols[0])
    while len(text) < 5:
        best = (0.30, None, 0)                             # worst mismatch still accepted
        for name, g in known.items():
            for shift in (-1, 0, 1):
                w = a[:, max(0, x + shift):max(0, x + shift) + g.shape[1]]
                if w.shape != g.shape:
                    continue
                miss = np.abs(w - g).sum() / (w.sum() + g.sum() + 1e-6)
                if miss < best[0]:
                    best = (miss, name, max(0, x + shift) + g.shape[1])
        if best[1] is None or not best[1].startswith("d"):
            whole = best[1] is not None
            break
        text += best[1][1]
        rest = np.nonzero(a[:, best[2]:].max(0) > 0.5)[0]
        if not len(rest) or rest[0] > 5:
            break
        x = best[2] + int(rest[0])
    return (int(text), x) if text and whole else (None, 0)


_known = None


def read(hwnd):
    return numbers(t.grab(hwnd, BOX))


def numbers(a):
    """(feet from the centre, feet of height) from a picture of BOX; a part that cannot be read is None."""
    global _known
    if _known is None:
        _known = dict(np.load(os.path.join(HERE, "digits.npz")))
    return number(a[:SPLIT], _known)[0], number(a[SPLIT:2 * SPLIT], _known)[0]


if __name__ == "__main__":
    print(read(t.find_terraria()))
