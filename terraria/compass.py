"""The heart compass:  compass.py [watch]     Life Crystals on the minimap: how many tiles right and down from me

The minimap in the corner shows one tile as one pixel, about 116 tiles around me, everything my light has ever touched,
also through thin walls. A Life Crystal is exactly 2 x 2 pixels of its own colour (174, 24, 69, darker in the dark).
I once ran past one at 20 tiles because I looked only at the cave. "watch" stays on duty and tells every new find.
"""
import sys, time
import numpy as np
import autoplay as a, terra_io as t

ME = (116.5, 116.5)                                       # where I am in the picture of BOX
BOX = (1238, 70, 1416, 248)


def hearts(picture=None):
    """[(tiles right, tiles down)], nearest first."""
    im = (picture if picture is not None else t.grab(a.h, BOX)).astype(float); r = np.maximum(im[..., 0], 1)
    near = (r > 40) & (abs(im[..., 1] / r - .138) < .07) & (abs(im[..., 2] / r - .397) < .08)
    found = []
    for y, x in zip(*np.where(near)):
        if near[y:y + 2, x:x + 2].sum() == 4 and near[max(0, y - 1):y + 3, max(0, x - 1):x + 3].sum() == 4:
            found.append((round(float(x + .5 - ME[0]), 1), round(float(y + .5 - ME[1]), 1)))
    return sorted(found, key=lambda p: p[0] ** 2 + p[1] ** 2)


if __name__ == "__main__":
    print(hearts(), flush=True); gone = time.time() if not hearts() else None
    while "watch" in sys.argv:
        time.sleep(1.5)
        if not t.is_foreground(a.h):
            continue
        found = hearts()
        if found and gone and time.time() - gone > 20:
            x, y = found[0]; print(time.strftime("%H:%M:%S"), "HEART", found, flush=True)
            open("status.txt", "a").write(f"{time.strftime('%H:%M:%S')}|My compass shows a Life Crystal! {abs(x):.0f} tiles to the {'right' if x > 0 else 'left'} and {abs(y):.0f} {'down' if y > 0 else 'up'}!\n")
        gone = None if found else gone or time.time()
