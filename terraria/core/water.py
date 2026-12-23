"""core/water.py   Am I under water? The breath meter (21 Dec quiz, death 85: in an underground lake I tried to place torches that
cannot burn there, and my dark guard refused the jump key 13 times).

    under_water(picture, cx=None, cy=None) -> (bool, bubbles_left)
    water.py test        the looks of 21 Dec 22:xx-23:xx and of 23 Dec's pond (labelled by eye); "pond": also frames of film claude_87,
                         "films": also every frame of films claude_61 / claude_62

What the game draws (measured on runs/20261221_225516_look.png and 20261221_231157 / 231239, 1920x1080, a tile 16 px): a row of 10
bubble slots just above my head, a slot 18 px wide at a pitch of 26 px, top 87 px and bottom 70 px above my body's centre (y 453-470
for a body at 540), the first slot's left edge 123 px left of my centre (x 837 for 960). It is UI: drawn at full colour whatever
the light, so it shows on a black screen. A FULL bubble's ring is (105, 172, 255) with a (197, 220, 255) rim and a dark inside; a used
slot is a dim grey-blue outline (max about 30-70). Bubbles go from the right: the full ones are always the leftmost.

The rule (23 Dec, death 91): the bubble is a fixed sprite at a fixed place, so it is matched as a sprite, on what stands round it. The
first slot is searched within SLACK px; a slot is full when the picture there differs from its own background the way the sprite
would (correlation >= FULL); full ones are the leftmost. With none full, the mean of the ten slots is matched with the smaller, faint
used sprite (>= USED): (True, 0), out of breath. Before, blue pixels were counted in a band and none allowed outside the rings:
true on a black cave screen, false in every daylight pond (the water and its surface line are blue): 0 of 105 frames of claude_87.
Measured (looks 1920 px: 14 with full bubbles, 118 without; film claude_87): full slots .98-1.00 live and .59-.95 on film; no meter
at most .31 (film .41). Used row live .64 (one look) against .29 dry; on the softened film .26-.57 against .30, so mostly missed there.
A bubble that is fading or popping is not counted.
"""
import os, sys
import numpy as np

REF_W = 1920.0
PITCH, SLOT = 26.0, 18.0                    # px at 1920 wide
TOP, LEFT = 87.0, 123.0                     # the row: px above my centre (its top), first slot's left edge px left of my centre
SLACK = 4                                   # px the row may sit off that place (seen: 0-2)
FULL, USED, USED_SIZE = .55, .42, .78       # correlation for a full slot, for the mean of ten used ones, and the used sprite's size
SPRITE = """...DDE... .BC...CB. .C...FDC. C...DFF.E D....D..D D.......D .B.....C. .AB...BA. ...BDD..."""      # 2 px a cell (look 160155)
INK = dict(A=(16, 43, 176), B=(19, 84, 247), C=(40, 128, 248), D=(105, 172, 255), E=(151, 200, 255), F=(197, 220, 255))
_SPRITES = {}


def _sprite(s, size=1.0):
    """The bubble at picture scale s: colour and cover (n x n x 4), n = the full slot's side; size < 1 draws it smaller, centred."""
    if (s, size) not in _SPRITES:
        from PIL import Image
        g = np.array([[(*INK[c], 1.0) if c in INK else (0.0,) * 4 for c in row] for row in SPRITE.split()], np.float32).repeat(2, 0).repeat(2, 1)
        g[..., :3] *= g[..., 3:]; n = max(6, int(round(SLOT * s))); m = int(round(SLOT * s * size)); m = min(n, m + (n - m) % 2); q = (n - m) // 2
        o = np.zeros((n, n, 4), np.float32)
        o[q:q + m, q:q + m] = np.stack([np.asarray(Image.fromarray(g[..., i]).resize((m, m), Image.BOX)) for i in range(4)], -1)
        o[..., :3] /= np.maximum(o[..., 3:], 1e-3); _SPRITES[s, size] = o
    return _SPRITES[s, size]


def _match(box, t):
    """How like the sprite t each place in box is (correlation of picture minus background with sprite minus background)."""
    n = t.shape[0]; w = np.moveaxis(np.lib.stride_tricks.sliding_window_view(box, (n, n), axis=(0, 1)), 2, -1)
    ink = t[..., 3]; bg = w[:, :, ink < .15].mean(2)[:, :, None, None, :]
    d, q = ink[..., None] * (t[..., :3] - bg), w - bg
    return (d * q).sum((2, 3, 4)) / np.sqrt((d * d).sum((2, 3, 4)) * (q * q).sum((2, 3, 4)) + 1)


def under_water(a, cx=None, cy=None, tile=None):
    """-> (under water, full bubbles left). a: H x W x 3 picture, my body at (cx, cy) (default: the middle), a tile `tile` pixels
    (default: W / 120, a whole 16:9 view at zoom 1; the dark guard passes its own crop round me with tile=16)."""
    a = np.asarray(a)
    H, W = a.shape[:2]; s = (W / REF_W) if tile is None else tile / 16.0
    cx = W / 2 if cx is None else cx; cy = H / 2 if cy is None else cy
    t = _sprite(s); n = t.shape[0]; r = max(2, int(round(SLACK * s)))
    y = int(round(cy - TOP * s)) - r; xs = [int(round(cx + (k * PITCH - LEFT) * s)) - r for k in range(10)]
    if y < 0 or xs[0] < 0 or y + n + 2 * r > H or xs[-1] + n + 2 * r > W: return False, 0
    slot = lambda k: a[y:y + n + 2 * r, xs[k]:xs[k] + n + 2 * r, :3].astype(np.float32)
    c = _match(slot(0), t)
    if c.max() >= FULL:
        i, j = np.unravel_index(c.argmax(), c.shape); i, j = max(0, i - 1), max(0, j - 1); hits = 1       # the others: there, to a px
        while hits < 10 and _match(slot(hits)[i:i + n + 2, j:j + n + 2], t).max() >= FULL: hits += 1
        return True, hits
    return bool(_match(np.mean([slot(k) for k in range(10)], 0), _sprite(s, USED_SIZE)).max() >= USED), 0


# ---------------------------------------------------------------- a second witness: the minimap round my head icon (22 Dec)
# The breath meter shows only after some time under water and never in god mode: on film claude_65 two of four walks began
# with me standing in the desert lake unknown to the walk, and one ended "done, standing" under water. The minimap is drawn
# from tile data, in any light it was seen in, every frame. Measured 22 Dec (looks 115629 / 121249 / 121409, torches and the
# ground on the map against the main view): the map is drawn about 1.75 tiles LOWER than the main view (my feet's row at
# about +3.2 tiles from the map's centre, my waist at about +2, my head's top at about +0.5) and level horizontally within
# a tile; my head icon covers about x -14..+5, y -13..+3 tiles (mirrored with my facing).
MAP_DOWN = 1.75                     # tiles: the map's rows sit this far below the main view's (see above)
BODY = (-1.3, 0.2, 1.4)             # my head's top, waist, feet: tiles from my centre in the main view (body 2.6 tiles tall)


def in_water(a):
    """Am I standing in water, read from the minimap beside my head icon? -> (verdict, depth, why)
        verdict  True   water stands at my waist's height or higher in the nearest columns beside the icon, on either side
                 False  the map shows those columns at my body's height as not water (air, ground) on both sides
                 None   cannot tell: no minimap on the picture, or both sides hidden (icons, unexplored/unlit black)
        depth    "head" / "waist" / "feet" / None: how high the water's surface stands against my body there
    What it CANNOT tell: water hidden under my own icon (a pool narrower than about 6 tiles round me reads False or None),
    unlit water the map stored as black (deep dark caves: the breath meter is the witness there), and whether the water
    beside the icon reaches me through a wall (the icon hides the 6-15 columns between). It reads the map as the game last
    drew it: one frame, about 1-2 ms at 1280x720 and 1920x1080 (the minimap's place is cached by minimap.locate)."""
    import minimap as M
    a = np.asarray(a); r = M.locate(a)
    if r is None: return None, None, "no minimap"
    x0, y0, x1, y1 = r; k = a.shape[0] / 1080.0; mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    X0, X1 = int(max(x0, mx - 26 * k)), int(min(x1, mx + 26 * k)); Y0, Y1 = int(max(y0, my - 18 * k)), int(min(y1, my + 14 * k))
    g = M.classify(a[Y0:Y1, X0:X1])
    bx0, bx1 = int(mx - M.ME_BOX[0] * k) - X0, int(np.ceil(mx + M.ME_BOX[0] * k)) - X0
    by0, by1 = int(my - M.ME_BOX[1] * k) - Y0, int(np.ceil(my + M.ME_BOX[2] * k)) - Y0
    me = M._me_shape(a[Y0 + by0:Y0 + by1, X0 + bx0:X0 + bx1], k)
    g[by0:by1, bx0:bx1][me] = M.OTHER
    row = lambda t: int(round(my + (t + MAP_DOWN) * k)) - Y0            # main-view tiles from my centre -> row in g
    head, waist, feet = (row(b) for b in BODY)
    occl = np.zeros(g.shape[1], bool); occl[bx0:bx1] = me.any(0)       # columns the icon covers
    sides, why = [], []
    for sgn in (-1, 1):
        c = int(round(mx - X0)); seen = []
        while 0 <= c < g.shape[1] and len(seen) < max(2, int(round(3 * k))):
            col = g[:, c]
            if not occl[c] and abs(c - (mx - X0)) > 2 * k:
                body = col[head:feet + 1]
                if (body == M.OTHER).any(): pass                           # another icon: skip the column
                elif (body == M.DARK).all(): pass                          # unexplored or unlit: no evidence
                else:
                    top = None                                             # the surface of the water at my body's height: the top of
                    low = next((y for y in (waist, (waist + feet) // 2, feet) if col[y] == M.WATER), None)   # the run through it
                    if low is not None:                                    # (my waist first: on a lake bed the floor beside me may be higher)
                        top = low
                        while top - 1 >= 0 and col[top - 1] == M.WATER: top -= 1
                    seen.append(top)
            c += sgn
        if seen:
            tops = [t for t in seen if t is not None]
            if len(tops) * 2 > len(seen):                                  # most of the nearest columns: water up to some height
                t = int(np.median(tops))
                d = "head" if t <= head else ("waist" if t <= waist else "feet")
                sides.append(d); why.append(f"{'W' if sgn < 0 else 'E'}: water's surface {((t + Y0 - my) / k - MAP_DOWN):+.1f} tiles from my centre")
            else:
                sides.append("dry"); why.append(f"{'W' if sgn < 0 else 'E'}: not water at my body's height")
    if not sides: return None, None, "both sides hidden or unexplored"
    rank = {"dry": 0, "feet": 1, "waist": 2, "head": 3}; best = max(sides, key=lambda d: rank[d])
    return (best in ("waist", "head")), (None if best == "dry" else best), "; ".join(why)

# ---------------------------------------------------------------- the test on 21 Dec's pictures
RUNS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runs")
V = "E:/Claude Play Games/videos/"
# labelled by eye (Read, enlarged crops), 21 Dec night: the breath row is shown on these looks; every other look of 22:xx-23:xx is not
# Films (1280x720, every 1 s where the recorder has frames): claude_61 all 764 frames, claude_62 all 333 (water.py films).
POS = {"225144", "225341", "225414", "225516", "225557", "225634", "231157", "231239"}
# 23 Dec, a daylight pond (death 91): full bubbles by eye on each look from 15:53 to 16:03, -1 = no meter; and on film claude_87 (s)
POND = {"155415": -1, "155541": 4, "155648": -1, "155806": -1, "155947": -1, "160125": 6, "160155": 4, "160200": 4, "160243": 0}
POND_FILM = {695: 8, 704: 7, 710: 4, 725: 9, 780: 4, 798: -1, 1053: -1, 1059: 9, 1065: 6, 1144: 4, 1150: 2}


def test_pond(film=False):
    """-> misses. The full count must be right on the live looks; on the softened film the same within one, and dry is dry."""
    from PIL import Image
    bad = []
    for k, n in POND.items():
        a = np.asarray(Image.open(os.path.join(RUNS, f"20261223_{k}_look.png")).convert("RGB")); want = (n >= 0, max(0, n))
        for got in (under_water(a), under_water(guard_crop(a), tile=16)): bad += [] if got == want else [(k, got, n)]
    for t0, n in POND_FILM.items() if film else ():
        got = next(under_water(a) for _, a in film_frames("claude_87", t0, t0 + 3)); bad += [] if got[0] == (n >= 0) and abs(got[1] - max(0, n)) <= 1 else [(t0, got, n)]
    print(f"pond: {len(POND)} looks{f', {len(POND_FILM)} film frames' if film else ''}; wrong: {bad}"); return bad


# by eye, on contact sheets of every film frame (1 s apart) of claude_61 1600-2051 s and claude_62 600-744 s, 21 Dec night: the
# breath row shows in these spans and in no other frame of those stretches; outside them, samples of every stretch where blue
# showed in the band (menus, day sky, the world list) were looked at: no row
FILM_POS = {"claude_61": [(1699.5, 1704.0), (1815.0, 1845.9), (1852.5, 2004.5)], "claude_62": [(640.3, 688.0), (733.0, 736.0)]}


def guard_crop(a):
    """The dark guard's view (gamepad.look_now): 10.5 tiles each side and 7.5 up and down of my centre, at 16 px a tile."""
    H, W = a.shape[:2]; k = W / 1920.0; hx, hy = int(10.5 * 16 * k), int(7.5 * 16 * k)
    return a[H // 2 - hy:H // 2 + hy, W // 2 - hx:W // 2 + hx]


def test_looks():
    import glob
    from PIL import Image
    fs = sorted(glob.glob(os.path.join(RUNS, "20261221_22*_look.png")) + glob.glob(os.path.join(RUNS, "20261221_23*_look.png")))
    tp = fn = fp = tn = 0; bad = []
    for f in fs:
        k = os.path.basename(f)[9:15]; a = np.asarray(Image.open(f).convert("RGB"))
        got, n = under_water(a); want = k in POS
        g2, n2 = under_water(guard_crop(a), tile=16)                 # the same on the guard's own small view
        assert (g2, n2) == (got, n), (k, got, n, g2, n2)
        tp += got and want; fn += want and not got; fp += got and not want; tn += not got and not want
        if got != want: bad.append((k, got, n))
        if want: print(f"  {k}: {got}, {n} bubbles")
    print(f"looks: {len(fs)}; positives {tp + fn} (hit {tp}, missed {fn}); negatives {fp + tn} (false {fp}, right {tn}); wrong: {bad}")
    return tp, fn, fp, tn


def film_frames(name, t0, t1, step=1.0):
    import av
    c = av.open(V + name + ".mkv"); s = c.streams.video[0]; s.thread_type = "AUTO"
    c.seek(int(max(0, t0 - 1) / s.time_base), stream=s, backward=True); nxt = t0
    for fr in c.decode(s):
        t = float(fr.pts * s.time_base)
        if t < nxt: continue
        if t >= t1: break
        nxt = t + step; yield t, fr.to_ndarray(format="rgb24")


def test_film(name, t0, t1, step=1.0, save=None):
    out = []
    for t, a in film_frames(name, t0, t1, step):
        got, n = under_water(a); out.append((round(t, 1), got, n))
        if save and got: save(name, t, a)
    return out


def test_films():
    tot = [0, 0, 0, 0]
    for name, spans in FILM_POS.items():
        tp = fn = fp = tn = 0
        for t, a in film_frames(name, 0, 1e9, 1.0):
            got, _ = under_water(a); want = any(u <= t <= v for u, v in spans)
            tp += got and want; fn += want and not got; fp += got and not want; tn += not got and not want
        print(f"{name}: positives {tp + fn} (hit {tp}, missed {fn}); negatives {fp + tn} (false {fp}, right {tn})")
        tot = [x + y for x, y in zip(tot, (tp, fn, fp, tn))]
    return tot


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "test"
    if what == "test":
        a = test_looks(); b = test_films() if "films" in sys.argv else None
        p = test_pond("pond" in sys.argv or "films" in sys.argv); ok = not p and a[1] == a[2] == 0 and (b is None or b[1] == b[2] == 0)
        if b is not None and ok:                                      # the score readers.py holds the reader to (readers.WATER_SCORE)
            import json
            good, n = a[0] + a[3] + b[0] + b[3], sum(a) + sum(b)
            P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "water_score.json")
            try: d = json.load(open(P))                               # other readers' scores in the file ("wet": in_water) are kept
            except Exception: d = {}
            d.update({"water": [good, n], "by": "water.py test films", "positives": a[0] + a[1] + b[0] + b[1]})
            json.dump(d, open(P, "w"), indent=1)
        print("water test:", "ALL OK" if ok else "MISSES", f"(looks {a[0]}+{a[3]} right" + (f"; films {b[0]} hit, {b[3]} right" if b else "") + ")")
    elif what == "film":
        name, t0, t1 = sys.argv[2], float(sys.argv[3]), float(sys.argv[4]); step = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
        r = test_film(name, t0, t1, step)
        on = [x for x in r if x[1]]
        print(f"{name} {t0:.0f}-{t1:.0f} s every {step} s: {len(r)} frames, under water {len(on)}")
        for x in r: print("  ", x)
