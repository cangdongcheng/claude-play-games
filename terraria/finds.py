"""What is worth something in this picture?  look(picture) -> [(value, what, x, y)], best first

x, y in screen coordinates (1456x819). Works with ratios of the colours, because brightness only says how near a torch is.
"""
import numpy as np

TILE = 12.14


def cells(mask, k, size):
    s = max(2, round(size * k)); h, w = mask.shape[0] // s, mask.shape[1] // s
    return mask[:h * s, :w * s].reshape(h, s, w, s).mean((1, 3)), s


def look(g):
    k = g.shape[1] / 1456; r, gr, b = (g[:, :, i].astype(float) + 2 for i in range(3)); out = []
    heart = (r > 30) & (r > 1.75 * gr) & (b > .78 * gr)                          # torch light takes the blue; brown earth has much less of it
    share, s = cells(heart, k, TILE)
    two = share[:-1, :-1] + share[1:, :-1] + share[:-1, 1:] + share[1:, 1:]             # a Life Crystal is two tiles wide and high
    wide = np.pad(share, 3); H, W = share.shape
    for y, x in zip(*np.where(two > 1.7)):
        around = wide[y:y + 8, x:x + 8].sum() - wide[y + 2:y + 6, x + 2:x + 6].sum()    # sunrise and candy walls are pink all around
        if around > 3:
            continue
        out.append((100, "heart", (x + 1) * s / k, (y + 1) * s / k))
    best = []
    for v, what, X, Y in sorted(out, key=lambda o: -o[0]):
        if Y < 45 or X > 1225 and Y < 260 or X < 360 and Y < 90 or abs(X - 728) < 30 and abs(Y - 400) < 36:
            continue                                                                    # hearts bar, map, item bar, my own pink hair
        if all(abs(X - q[2]) + abs(Y - q[3]) > 30 for q in best):
            best.append((v, what, X, Y))
    return best


if __name__ == "__main__":
    import sys
    from PIL import Image
    for f in sys.argv[1:]:
        g = np.asarray(Image.open(f).convert("RGB")); g = g[:, :round(g.shape[0] * 1456 / 819)]
        print(f[-10:], [(o[1], round(o[2]), round(o[3])) for o in look(g)])
