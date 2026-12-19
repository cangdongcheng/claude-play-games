"""What did I walk past?  ores.py [PICTURE]     hearts and ore on the big map (key m, dragged down, not zoomed: 2 points = 1 tile)

Every kind of tile has its own map colour, dimmer where my light was weak. Found on 17 Dec 2026: a Life Crystal on the
floor of the mushroom hall that I had walked past days before. Prints: kind, tiles counted, place in the 1456 wide picture.
Stone is neutral grey, tin olive: silver counts only when brighter than stone can be.
"""
import sys
import numpy as np

KINDS = dict(heart=lambda r, g, b, s: (r > 60) & (g < .25 * r) & (b > .3 * r) & (b < .5 * r),
             gold=lambda r, g, b, s: (s > 60) & (r > 1.05 * g) & (r < 1.3 * g) & (b < .25 * r) & (r < 200),           # brighter yellow is a torch
             tungsten=lambda r, g, b, s: (s > 50) & (g > 1.1 * r) & (g > 1.12 * b) & (b > .8 * r) & (b < 1.1 * r),
             silver=lambda r, g, b, s: (r > 140) & (b > 1.0 * r) & (b < 1.15 * r) & (abs(g - r) < 20),
             lead=lambda r, g, b, s: (s > 50) & (b > 1.25 * g) & (b < 1.6 * g) & (g > 1.2 * r) & (g < 1.5 * r))


def look(im, least=2):
    """[(kind, tiles, x, y)], most first"""
    A = np.asarray(im).astype(int); k = A.shape[1] / 1456; r, g, b = A[..., 0], A[..., 1], A[..., 2]; s = A.max(2); out = []; h = 12
    for kind, test in KINDS.items():
        m = test(r, g, b, s); H, W = m.shape[0] // h, m.shape[1] // h; q = m[:H * h, :W * h].reshape(H, h, W, h).sum((1, 3)) / (2 * k) ** 2
        out += [(kind, round(float(q[y, x]), 1), round((x + .5) * h / k), round((y + .5) * h / k)) for y, x in zip(*np.where(q > least))]
    return sorted(out, key=lambda o: (list(KINDS).index(o[0]), -o[1]))


if __name__ == "__main__":
    from PIL import Image
    if len(sys.argv) > 1:
        im = Image.open(sys.argv[1]).convert("RGB")
    else:
        import gamepad, terra_io as t
        im = Image.fromarray(t.grab(gamepad.hwnd(), (0, 0, 1456, 819)).copy()); im.save("map_now.png")
    for o in look(im):
        print(*o)
