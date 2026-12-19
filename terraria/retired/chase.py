"""Catch a butterfly with the golden net: follow it many times a second and brake in time.

Usage: chase.py X Y [look]      X, Y: where it is on butterfly.png (1456 wide). "look" only marks it on chase.png.
"""
import math, sys, time
import numpy as np
from PIL import Image, ImageDraw
import autoplay as a, empress as e, terra_io as t, windows

ME = (728, 400)
PX = 6.07                                                    # screen units per foot
h = a.h


def blobs(img):
    """Small bright spots on the dark sky, as (x, y, size, colour) in pixels of IMG."""
    top = img.max(2).astype(int)
    floor = np.median(top) + 32                              # far from our light it is only a dim grey
    on = top > floor
    k = 4                                                    # coarse cells, so a spotted wing counts as one
    H, W = on.shape[0] // k, on.shape[1] // k
    cell = on[:H * k, :W * k].reshape(H, k, W, k).sum((1, 3)) >= 3
    seen, out = np.zeros_like(cell), []
    for y, x in zip(*np.nonzero(cell)):
        if seen[y, x]:
            continue
        todo, part = [(y, x)], []
        seen[y, x] = True
        while todo:
            cy, cx = todo.pop(); part.append((cy, cx))
            for ny in range(max(0, cy - 1), min(H, cy + 2)):
                for nx in range(max(0, cx - 1), min(W, cx + 2)):
                    if cell[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True; todo.append((ny, nx))
        ys, xs = np.array(part).T
        tall, wide = (np.ptp(ys) + 1) * k, (np.ptp(xs) + 1) * k
        if len(part) < 2 or max(tall, wide) > 48 or tall > 1.9 * wide:
            continue                                         # rain is tall and thin, trees and enemies are big
        box = img[ys.min() * k:(ys.max() + 1) * k, xs.min() * k:(xs.max() + 1) * k].reshape(-1, 3).astype(float)
        bright = box[box.max(1) > floor]
        out.append((xs.mean() * k + k / 2, ys.mean() * k + k / 2, len(bright), bright.mean(0)))
    return out


def find(near, reach, cursor=None, stars=(), spots=None):
    """The butterfly close to NEAR (screen units), or None. Pets and enemies are told apart by colour."""
    x0, y0 = max(0, near[0] - reach), max(60, near[1] - reach)
    x1, y1 = min(1225, near[0] + reach), min(815, near[1] + reach)
    if x1 - x0 < 20 or y1 - y0 < 20:
        return None
    img = t.grab(h, (x0, y0, x1, y1))
    k = img.shape[1] / (x1 - x0)
    best = None
    for bx, by, size, colour in blobs(img):
        x, y = x0 + bx / k, y0 + by / k
        if math.hypot(x - ME[0], y - ME[1]) < 48 or cursor and abs(x - cursor[0] - 8) < 24 and abs(y - cursor[1] - 8) < 24:
            continue
        if spots is not None:
            spots.append((x, y))
        if size < 30 or any(abs(x - sx) < 4 and abs(y - sy) < 4 for sx, sy in stars):
            continue                                         # a star: tiny, and it travels with the screen
        if size > 420 or colour[0] < .45 * colour.max() or colour.min() < .35 * colour.max():
            continue                                         # our pets, the yellow net, the red eyes, the pink jellies
        far = math.hypot(x - near[0], y - near[1])
        if far < reach and (best is None or far < best[0]):
            best = (far, x, y)
    return best and best[1:]


def mark(near):
    img = Image.fromarray(t.grab(h, (0, 0, t.REF_W, t.REF_H))).resize((1456, 819))
    d, hit = ImageDraw.Draw(img), find(near, 60)
    if hit:
        d.ellipse([hit[0] - 22, hit[1] - 22, hit[0] + 22, hit[1] + 22], outline="lime", width=2)
    img.save("chase.png")
    return hit


def chase(near, seconds=12):
    f, at, last, speed = e.Flyer(), list(near), time.time(), [0.0, 0.0]
    lost, gone, click, path, past = 0, 0, 0, [], []
    e.take_net()
    cursor, end = (728, 300), time.time() + seconds
    f.hand.aim(*cursor)
    while f.x is None or f.up is None:
        f.look()
    px, pup = e.picture_place()                              # we have drifted since the picture was taken
    at = [near[0] + (f.x - px) * PX, near[1] + (f.up - pup) * PX]
    try:
        while time.time() < end:
            v, now = f.look(), time.time()
            gone = 0 if v.line("rare") == "lit" and v.rare_width() > 100 else gone + 1
            if gone >= 8:
                return "its name is gone: caught, or too far"
            dt, last = now - last, now
            guess = (at[0] + speed[0] * dt, at[1] + speed[1] * dt)
            # spots that kept their place on the screen while we flew at least 4 feet are stars
            stars = [s for x, up, old in past if abs(x - f.x) + abs(up - f.up) >= 4 for s in old]
            spots = []
            hit = find(guess, 30 + 10 * min(lost, 8), cursor, stars, spots)
            past = (past + [(f.x, f.up, spots)])[-14:]
            if hit:
                new = [(hit[i] - at[i]) / dt for i in (0, 1)]
                speed = [.6 * speed[i] + .4 * max(-400, min(400, new[i])) for i in (0, 1)]
                at, lost = list(hit), 0
            else:
                at, lost = list(guess), lost + 1
                speed = [s * .9 for s in speed]
            if lost > 25:
                return "I lost sight of it"
            dx, dy = at[0] - ME[0], at[1] - ME[1]
            soon = (dx + speed[0] * .4, dy + speed[1] * .4)  # where it will be, seen from us: this brakes in time
            f.steer(("D" if soon[0] > 25 else "A" if soon[0] < -25 else "")
                    + ("S" if soon[1] > 25 else "W" if soon[1] < -25 else ""))
            far = math.hypot(dx, dy) or 1
            cursor = (ME[0] + dx / far * 110, ME[1] + dy / far * 110)
            f.hand.aim(*cursor)
            if far < 130 and now - click > .12:
                f.hand.press() if not f.hand.down else f.hand.release()
                click = now
            path.append((round(now - end + seconds, 2), round(dx), round(dy), lost, f.x, f.up))
        return "time is up"
    finally:
        f.let_go()
        e.picture()
        windows.park()
        for row in path[::6]:
            print(*row)


if __name__ == "__main__":
    near = (float(sys.argv[1]), float(sys.argv[2]))
    if "look" in sys.argv:
        print(mark(near))
    else:
        a.front()
        try:
            print(chase(near))
        except a.Over as err:
            print("OVER", err)
