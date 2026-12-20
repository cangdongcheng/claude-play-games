"""core/enemy2.py   The second attempt at the reading "enemy": what the GAME draws to mark a creature, not motion.

    enemy2.bars(frame, tile) -> [(east, up) tiles from me, ...] of the small life bars the game draws under a hurt creature
    enemy2.read(frames, tile) -> same shape as enemy.read: [{"side","tiles","up","east","moving"}] nearest first, or []

General (no creature's picture, colour or name): a life bar is a thin flat strip of strongly saturated colour (green full, yellow, red
low: blue near zero against the larger of red and green), about half a tile high and up to about 2.3 tiles wide, with nothing of the
kind just above or below it (a thin strip, not a patch). It is drawn under ANY creature that has been hurt and has not healed, so it
marks a creature in a fight; it does not mark one that nobody has hit yet (that is its limit: see play_labels / enemy2_test).
Scale: the picture is sampled to the film's grid (tile = 10.67 x 9.6 pixels), so the same numbers serve 1280 x 720 films and the live
1920 x 1080 view (tile 16 x 16). The bar band at the top (TOP share) and my own body box are excluded (my own bars do not exist, but
the smart cursor's gold box sits beside me: it is square, not thin, and is refused by shape).
Score (enemy2_test.py, 20 Dec night, on the player's own labels): does NOT hold. Held-out player_09: side 10 of 13 bow shots (but some of
those "shots" are clicks in the open inventory: the label is wrong there), false alarms 3 of 7 quiet moments (red crimson grass,
sparks of burning arrows, hurt crabs' bars count as creatures). 12 ms a picture at 1920 x 1080."""
import numpy as np

FT = (1280 / 120, 16 * 720 / 1200)        # the film's tile, pixels across and down: the grid the strip is measured on
TOP = .14
SAT = .22                                 # blue under this share of max(red, green)
BRIGHT = 45                               # max(red, green) at least this (dimmed by the dark, still above the night)
REACH = 25.0
XS = 2                                    # film pixels per grid column across (a bar is 14-24 film pixels wide)


def _grid(f, tile):
    sy, sx = tile[1] / FT[1], XS * tile[0] / FT[0]; y0 = int(TOP * f.shape[0])             # the top band is never read
    f = f[y0::int(round(sy))] if abs(sy - round(sy)) < .05 else f[np.arange(y0, f.shape[0], sy).astype(int)]
    return f[:, ::int(round(sx))] if abs(sx - round(sx)) < .05 else f[:, np.arange(0, f.shape[1], sx).astype(int)]


def strips(f, tile=FT):
    """Centres (x, y) in film-grid pixels of thin saturated strips."""
    g = _grid(f, tile); mx = np.maximum(g[..., 0], g[..., 1])
    m = (mx >= BRIGHT) & (g[..., 2].astype(np.uint16) * 100 <= (SAT * 100) * mx.astype(np.uint16))
    m = m.view(np.uint8); h4 = np.zeros_like(m); h4[:, 2:-2] = m[:, :-4] + m[:, 1:-3] + m[:, 2:-2] + m[:, 3:-1]   # 4 columns from x-2
    v3 = np.zeros_like(m); v3[1:-1] = h4[:-2] + h4[1:-1] + h4[2:]
    ys, xs = np.nonzero(v3 >= 11)                                      # 3 rows x 4 columns (8 film pixels) all but full
    if not len(ys): return []
    H = m.shape[0]; rows = lambda y0, y1: sum(h4[np.clip(ys + k, 0, H - 1), xs].astype(np.int32) for k in range(y0, y1))
    ok = (rows(-7, -4) <= 2) & (rows(5, 8) <= 2)                       # clear 4-6 rows above and below: a thin strip
    ys, xs = ys[ok], xs[ok]; out = []
    if len(ys) > 200: return []                                       # a whole field of colour (a menu, a sunset): no bars read
    for y, x in sorted(set(zip((ys // 3 * 3).tolist(), (xs // 4 * 4).tolist()))):   # one point per strip (merge within 2.6 tiles across)
        if not any(abs(x - X) < 28 / XS and abs(y - Y) < 6 for X, Y in out): out.append((int(x), int(y)))
    return [(x, y) for x, y in out]


def bars(f, tile=FT):
    """Life bars as (east, up) tiles from the middle (me), nearest first. The creature stands just above its bar."""
    h, w = f.shape[0] * FT[1] / tile[1], f.shape[1] * FT[0] / tile[0]        # the picture's size on the film's grid
    out = []
    for x, y in strips(f, tile):
        e, u = (x * XS - w / 2) / FT[0], (h / 2 - y - TOP * h) / FT[1] + 1.0           # +1: the creature's middle is about a tile above its bar
        if abs(e) <= 1.2 and -2.5 <= u <= 2.5: continue                    # under my own feet: my mount, pet or the cursor box
        out.append((round(float(e), 1), round(float(u), 1)))
    out.sort(key=lambda p: p[0] ** 2 + p[1] ** 2); return [p for p in out if (p[0] ** 2 + p[1] ** 2) ** .5 <= REACH]


def read(frames, tile=(16, 16)):
    """The reading's value from the newest picture's bars (and the one before, so a bar that blinks out for a picture still counts)."""
    seen = []
    for f in frames[-2:]:
        for e, u in bars(f, tile):
            if not any(abs(e - a) < 1.5 and abs(u - b) < 1.5 for a, b in seen): seen.append((e, u))
    seen.sort(key=lambda p: p[0] ** 2 + p[1] ** 2)
    return [{"side": "east" if e >= 0 else "west", "tiles": round((e * e + u * u) ** .5, 1), "up": u, "east": e, "moving": "still"} for e, u in seen]


def selftest():
    f = np.full((720, 1280, 3), 30, np.uint8)
    f[400:405, 700:722] = (120, 200, 10)                              # a green bar 6 tiles east, 4 below the middle
    f[300:312, 600:612] = (200, 170, 0)                               # a gold square near me: not thin, refused
    v = read([f, f], FT); assert len(v) == 1 and v[0]["side"] == "east" and 5 < v[0]["east"] < 8, v
    big = np.repeat(np.repeat(f, 3, 0), 3, 1)[:, :, :]                # the same scene three times larger: same reading in tiles
    v2 = read([big, big], (FT[0] * 3, FT[1] * 3)); assert v2 and abs(v2[0]["east"] - v[0]["east"]) < .5, (v, v2)
    assert read([np.full((720, 1280, 3), 30, np.uint8)] * 2, FT) == []
    print("enemy2 selftest: ALL OK")


if __name__ == "__main__":
    selftest()
