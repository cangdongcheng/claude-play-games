"""heart_reader.py   The life hearts at the top right (Terraria's "Fancy" hearts), read by their SHAPE, not by red pixels in a box.

    read(g) -> dict(life, max, fills) or None        g: the pixels of little_hands.HEARTS (reference box 1225,8 - 1425,54) at any size
    heart_reader.py selftest

Why (21 Dec, the human's films player_10-12): the old reader (red pixels, then boxes of red or dark red) counted crimson tiles and
brown cave walls as hearts, cut a second row short and merged rows: 121 of 220 moments read more than 5 % wrong (docs/life_reader_2026-12-21.md).
What a heart slot is here: a gold frame (ring) around a heart-shaped inside that is all heart red, bright (filled) or dark (empty).
The game draws a partly filled heart as a SMALLER bright heart in the middle of the dark one (its scale = the fill of that heart),
so fill = sqrt(bright area / bright area of a full heart).
Geometry: the slot grid as seen on a 1280-wide picture of a 1920-wide game (pitch 16 px, rows about 20 px apart), scaled by the
picture width the crop came from (found from the crop's width); the exact offset of row 1 and the distance to row 2 are searched
on the picture itself (a squeezed film or another height moves them a few pixels).
Rules that make a wrong number "unknown" instead: at least 5 slots (the game never has fewer than 100 life), the slots are a prefix
of the row (no slot after a missing one), the fills run full..., at most one partial, empty... (the game draws nothing else)."""
import numpy as np

# the slot patch (film pixels of a 1280-wide picture of a 1920-wide game; origin = slot's top-left (1082 + 16 c, 8 + 20 r)),
# measured on 6 pictures (claude_18, player_10/11/12), 69 slots full and empty: I = inside (heart red in 95 %), o = gold frame (75 %)
PATCH = ("....................",
         "....................",
         "....................",
         "....oo......oo.o....",
         "oooooo..oo.ooooooooo",
         "oo.oo.IIIIo.II.ooo.o",
         ".ooo.IIIIIIIII.Ioooo",
         ".oo.IIIIIIIIII.I.oo.",
         ".oo.IIIIIIIIIIIIIoo.",
         "..o.IIIIIIIIIIIII.o.",
         "..o.IIIIIIIIIIIII.o.",
         "..o.IIIIIIIIIIII.oo.",
         ".oo..IIIIIIIII...o..",
         "o.oo..IIIIIIII..oo.o",
         "....oo.IIIIIII.oo...",
         "....oo..IIII..oo....",
         "......o......o......",
         "......oo....oo......",
         "........oo.o........",
         "........oooo........")
X0, Y0, PITCH, ROW = 1082, 8, 16, 20          # film px: slot (0, 0) patch origin, column pitch, row pitch (row 2 is searched: ROWS)
ROWS = range(16, 26)                          # film px: where row 2 may sit below row 1
SHIFT = range(-4, 5)                          # film px: search of row 1's offset (x and y)
REF = (1225.0, 8.0, 1425.0, 54.0)             # little_hands.HEARTS
REF_W, REF_H, FILM_W = 1456.0, 819.0, 1280.0
F_FULL = .88                                  # share of the inside that is bright in a full heart (69 slots: .83-.91)
RING_OK, INSIDE_OK = .5, .7                   # a slot is there: frame and inside both hold
NONE_BRIGHT = .045                            # bright share under which a heart is empty: compression specks, and the last few points
                                              # (fill under ~.22, 4 points): player_11 700.9-701.5, the lava death, showed a centred
                                              # speck (.038) for 0.7 s after the death; a heart that small is read as empty (dead)
FULL = .9                                     # fills at or over FULL count as 1 (a full last heart pulses smaller)
MIN_SLOTS = 5                                 # max life is never under 100

_I = np.array([(r, c) for r, s in enumerate(PATCH) for c, ch in enumerate(s) if ch == "I"], float)
_O = np.array([(r, c) for r, s in enumerate(PATCH) for c, ch in enumerate(s) if ch == "o"], float)
_cache = {}


def classes(g):
    """bright heart red, dark heart red, gold: three boolean pictures."""
    g = g.astype(np.int16); R, G, B = g[..., 0], g[..., 1], g[..., 2]
    bright = (R >= 140) & (R - G >= 60) & (R - B >= 40)
    dark = (R >= 30) & (R < 140) & (G * 100 < 45 * R) & (B * 100 < 55 * R)
    gold = (R >= 80) & (G * 100 >= 45 * R) & (B * 100 <= 85 * R) & (G <= R)
    return bright, dark, gold


def _geometry(shape):
    """Crop pixels per film pixel and the crop's origin in film pixels, from the crop's size alone (the picture width is
    the crop width x 1456 / 200, rounded to 16; the crop starts where terra_io.grab / Frame.crop start it: int(1225 * W / 1456))."""
    h, w = shape[:2]
    W = max(16.0, round(w * REF_W / (REF[2] - REF[0]) / 16.0) * 16.0); H = round(W * REF_H / REF_W)
    s = W / FILM_W
    return s, int(REF[0] * W / REF_W), int(REF[1] * H / REF_H)


def _index(shape):
    """For this crop size (cached): crop row indices of the ring and inside points for every film-y offset of a slot's top
    (row 1 shifts and row 2 distances), and column indices for every x shift and column; valid = inside the crop."""
    if shape[:2] in _cache: return _cache[shape[:2]]
    h, w = shape[:2]; s, ox, oy = _geometry(shape)
    tops = np.arange(Y0 + SHIFT[0], Y0 + SHIFT[-1] + ROWS[-1] + 1)                       # film y of a slot's top
    dxs = np.array(list(SHIFT)); cols = np.arange(10)
    out = {}
    for name, pts in (("o", _O), ("i", _I)):
        ys = ((tops[:, None] + pts[None, :, 0] + .5) * s - oy).astype(int)                 # (tops, n)
        xs = ((X0 + dxs[:, None, None] + PITCH * cols[None, :, None] + pts[None, None, :, 1] + .5) * s - ox).astype(int)   # (dx, col, n)
        out[name] = (np.clip(ys, 0, h - 1), (ys >= 0) & (ys < h), np.clip(xs, 0, w - 1), (xs >= 0) & (xs < w))
    _cache[shape[:2]] = (tops[0], out); return _cache[shape[:2]]


def _slots(maps, shape, top, dxi, cols):
    """(ring, inside, bright) shares, each an array over cols, for slots whose patch top is film y `top` and x shift index dxi.
    A slot partly outside the crop gives zeros."""
    bright, dark, gold = maps; t0, ix = _index(shape); k = top - t0
    oy, oyv, ox, oxv = ix["o"]; iy, iyv, jx, jxv = ix["i"]
    vo = oyv[k][None, :] & oxv[dxi][cols]; vi = iyv[k][None, :] & jxv[dxi][cols]
    ring = gold[oy[k][None, :], ox[dxi][cols]]; b = bright[iy[k][None, :], jx[dxi][cols]]; ins = b | dark[iy[k][None, :], jx[dxi][cols]]
    ok = (vo.mean(1) >= .9) & (vi.mean(1) >= .9)
    return np.where(ok, ring.mean(1), 0.0), np.where(ok, ins.mean(1), 0.0), np.where(ok, b.mean(1), 0.0)


def _row(maps, shape, top, dxi):
    return list(zip(*_slots(maps, shape, top, dxi, np.arange(10))))


def _there(v): return v[0] >= RING_OK and v[1] >= INSIDE_OK


def _fill(bshare):
    """Continuous in the bright share (no step under LOSS = 5 points: the game pulses the last heart's size, 21 Dec: a cut-off at
    4 points made that pulse a "hit" 40 times on player_10), 0 under NONE_BRIGHT, 1 from FULL."""
    f = min(1.0, max(0.0, (bshare - NONE_BRIGHT) / (F_FULL - NONE_BRIGHT)) ** .5)
    return 1.0 if f >= FULL else f


def read(g):
    """{"life", "max", "fills", "rows"} from the hearts picture g, or None when the hearts are not shown or not readable
    (covered, a menu, the map, cut off): unknown, never a guessed number."""
    if g is None or g.ndim != 3 or g.shape[0] < 8 or g.shape[1] < 40: return None
    maps = classes(g); shape = g.shape
    # row 1: its offset, by the first MIN_SLOTS slots (always there when hearts are shown)
    bright, dark, gold = maps; t0, ix = _index(shape); ks = np.array(list(SHIFT)) + Y0 - t0; five = slice(0, MIN_SLOTS)
    oy, oyv, ox, oxv = ix["o"]; iy, iyv, jx, jxv = ix["i"]
    ring = (gold[oy[ks][:, None, None, :], ox[:, five][None]] & oyv[ks][:, None, None, :] & oxv[:, five][None]).mean(3)   # (dy, dx, slot)
    ins = ((bright | dark)[iy[ks][:, None, None, :], jx[:, five][None]] & iyv[ks][:, None, None, :] & jxv[:, five][None]).mean(3)
    sc = (np.minimum(ring, .8) + ins).sum(2); k = int(np.argmax(sc)); dy, dxi = SHIFT[k // len(SHIFT)], k % len(SHIFT)
    row1 = _row(maps, shape, Y0 + dy, dxi)
    n1 = next((c for c, v in enumerate(row1) if not _there(v)), 10)
    if n1 < MIN_SLOTS or any(_there(v) for v in row1[n1:]): return None
    slots = row1[:n1]; rows = [n1]
    if n1 == 10:                                          # a second row may sit under it: where, searched
        k2 = np.array(list(ROWS)) + Y0 + dy - t0
        r2 = (gold[oy[k2], ox[dxi, 0][None]] & oyv[k2] & oxv[dxi, 0][None]).mean(1)
        i2 = ((bright | dark)[iy[k2], jx[dxi, 0][None]] & iyv[k2] & jxv[dxi, 0][None]).mean(1)
        cand = ROWS[int(np.argmax(r2 + i2))]
        row2 = _row(maps, shape, Y0 + dy + cand, dxi)
        n2 = next((c for c, v in enumerate(row2) if not _there(v)), 10)
        if any(_there(v) for v in row2[n2:]): return None
        if n2: slots += row2[:n2]; rows.append(n2)
    fills = [_fill(b) for _, _, b in slots]
    # the game draws full..., one partial, empty...: anything else is something over the hearts
    k = next((i for i, f in enumerate(fills) if f < 1.0), len(fills))
    if any(f > 0.0 for f in fills[k + 1:]): return None
    return dict(life=20.0 * sum(fills), max=20.0 * len(fills), fills=[round(f, 2) for f in fills], rows=rows)


def draw(a, fills):
    """Draw hearts (fills: 1 full, 0 empty, a fraction drawn smaller as the game does) into a whole picture a (any size of a
    1920-wide game's picture: 1280 x 720, 1920 x 1080), in place. For selftests and stand-in pictures elsewhere."""
    H, W = a.shape[:2]; scale = W / FILM_W; P = np.array([list(r) for r in PATCH])
    for i, f in enumerate(fills):
        r, c = divmod(i, 10)
        for (py, px), ch in np.ndenumerate(P):
            if ch == ".": continue
            y0 = int((Y0 + ROW * r + py) * scale); x0 = int((X0 + PITCH * c + px) * scale)
            y1 = max(y0 + 1, int((Y0 + ROW * r + py + 1) * scale)); x1 = max(x0 + 1, int((X0 + PITCH * c + px + 1) * scale))
            col = (190, 150, 70) if ch == "o" else (70, 10, 8)
            if ch == "I" and f > 0 and abs(py - 10.5) <= 6.5 * f and abs(px - 10.0) <= 6.5 * f: col = (235, 70, 70)
            a[y0:y1, x0:x1] = col
    return a


def _made(fills, scale=1.0, bg=(10, 10, 14), crimson=False):
    """The hearts crop (little_hands.HEARTS) of a made picture."""
    W = int(1280 * scale); H = int(720 * scale); a = np.zeros((H, W, 3), np.uint8); a[:] = bg
    if crimson: a[::5, :] = (230, 30, 90)
    draw(a, fills)
    kx, ky = W / REF_W, H / REF_H
    return a[int(REF[1] * ky):int(REF[3] * ky), int(REF[0] * kx):int(REF[2] * kx)]


def selftest():
    for scale in (1.0, 1.5):
        q = read(_made([1] * 5, scale)); assert q and q["max"] == 100 and q["life"] == 100, (scale, q)
        q = read(_made([1, 1, 0, 0, 0], scale)); assert q and q["life"] == 40 and q["max"] == 100, (scale, q)
        q = read(_made([1] * 12 + [.5, 0], scale)); assert q and q["max"] == 280 and 245 <= q["life"] <= 255, (scale, q)
        q = read(_made([0] * 7, scale)); assert q and q["life"] == 0 and q["max"] == 140, (scale, q)
        q = read(_made([1] * 8, scale, crimson=True)); assert q is None or (q["max"] == 160 and q["life"] == 160), (scale, q)
        assert read(_made([], scale)) is None                            # no hearts: unknown
        a = _made([1] * 8, scale).copy(); h, w = a.shape[:2]; a[:, int(w * .3):int(w * .45)] = (200, 200, 255)
        assert read(a) is None, ("covered in the middle", read(a))     # something over hearts 3-4: unknown, not 2 hearts
    print("heart_reader selftest: ALL OK")


if __name__ == "__main__":
    selftest()
