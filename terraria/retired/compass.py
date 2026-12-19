"""The heart compass:  compass.py [watch|map]     Life Crystals on the minimap: how many tiles right and down from me

The minimap in the corner shows one tile as one pixel, about 116 tiles around me, everything my light has ever touched,
also through thin walls. A Life Crystal is exactly 2 x 2 pixels of its own colour (174, 24, 69, darker in the dark).
I once ran past one at 20 tiles because I looked only at the cave. "watch" stays on duty and tells every new find. "map" reads the open big map (M) as it
opens, two screen dots for one tile, and so checks every place I have ever lit.
"""
import sys, time
import numpy as np
import autoplay as a, terra_io as t

ME = (116.5, 116.5)                                       # where I am in the picture of BOX
BOX = (1238, 70, 1416, 248)


def hearts(picture=None):
    """[(tiles right, tiles down)], nearest first."""
    im = (picture if picture is not None else t.grab(a.h, BOX)).astype(float); r = np.maximum(im[..., 0], 1)
    loose = 1.2 / r                                        # in the dark the whole numbers are coarse: (11, 1, 4) is a heart too
    near = (r > 7) & (abs(im[..., 1] / r - .138) < .03 + loose) & (abs(im[..., 2] / r - .397) < .04 + loose)
    found = []
    for y, x in zip(*np.where(near)):
        if near[y:y + 2, x:x + 2].sum() == 4 and near[max(0, y - 1):y + 3, max(0, x - 1):x + 3].sum() == 4:
            found.append((round(float(x + .5 - ME[0]), 1), round(float(y + .5 - ME[1]), 1)))
    return sorted(found, key=lambda p: p[0] ** 2 + p[1] ** 2)


def on_map(picture=None, dot=2):
    """[(x, y in the 1456 wide picture, colour)] of all hearts on the open big map; dot = screen dots for one tile."""
    im = (picture if picture is not None else t.grab(a.h, (0, 0, 1456, 819))).astype(float); r = np.maximum(im[..., 0], 1); n = 2 * dot
    loose = 1.2 / r; near = (r > 7) & (abs(im[..., 1] / r - .138) < .03 + loose) & (abs(im[..., 2] / r - .397) < .04 + loose)
    full = np.pad(near.astype(int).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    count = lambda y0, y1, x0, x1: full[y1, x1] - full[y0, x1] - full[y1, x0] + full[y0, x0]; found = []
    for y, x in zip(*np.where(near)):
        if 1 < y < near.shape[0] - n - 1 and 1 < x < near.shape[1] - n - 1 and count(y, y + n, x, x + n) == n * n == count(y - 1, y + n + 1, x - 1, x + n + 1):
            found.append((round((x + dot) * 1456 / near.shape[1]), round((y + dot) * 1456 / near.shape[1]), im[y, x].astype(int).tolist()))
    return found


if __name__ == "__main__":
    if "map" in sys.argv:
        sys.exit(print(on_map()))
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
