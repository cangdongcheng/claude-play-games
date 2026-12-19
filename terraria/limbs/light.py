"""light.py   how much of the view I can actually read, and a stretched picture of it.   python light.py [PICTURE_OUT]

Why (19 Dec, quiz 3): in the dark every absolute colour test failed (the smart cursor box was (45, 45, 15); the life reader
took sky for a hit), and 45 tiles of shaft showed no ore because almost none of the dug rock was ever lit. The player: "lighting
is a big problem". So the body must know WHERE it can see: a pixel brighter than 7 of 255 can be read (the ground reader is
95 % right there, analysis_2026-12-18); darker is UNKNOWN, never "nothing there".

readable(s)          share of the world view (UI cut out) that can be read, 0..1
rings(s)             readable share near me (within 4 tiles), middle (4-10) and far (10+): light in hand helps near only
stretch(s, path)     the view with dark values lifted (gamma .38) so I can look at it; unreadable stays black
"""
import sys, time
import numpy as np
from PIL import Image
from day import ME, TILE

SEE = 7                                                     # brightest channel at or above this = readable


def view(s):
    g = s.crop(0, (0, 0, 1456, 819)); q = g.shape[1] / 1456
    m = g.max(2) >= SEE
    m[:int(95 * q), :int(470 * q)] = False                  # item bar
    m[:int(345 * q), int(1220 * q):] = False                # hearts and minimap
    return g, m, q


def readable(s):
    g, m, q = view(s); return float(m.mean())


def rings(s):
    g, m, q = view(s); H, W = m.shape
    yy, xx = np.mgrid[0:H, 0:W]; d = np.hypot(xx / q - ME[0], yy / q - ME[1]) / TILE
    return tuple(round(float(m[(d >= a) & (d < b)].mean()), 3) for a, b in ((0, 4), (4, 10), (10, 99)))


def stretch(s, path):
    g, m, q = view(s)
    out = (255 * (g.astype(float) / 255) ** .38).clip(0, 255).astype(np.uint8); out[~m] = 0
    Image.fromarray(out).save(path); return path


if __name__ == "__main__":
    import player as pl
    s = pl.Screen(); s.look()
    print("readable", round(readable(s), 3), "near/middle/far", rings(s))
    if len(sys.argv) > 1: print(stretch(s, sys.argv[1]))
