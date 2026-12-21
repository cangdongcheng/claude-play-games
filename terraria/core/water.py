"""core/water.py   Am I under water? The breath meter (21 Dec quiz, death 85: in an underground lake I tried to place torches that
cannot burn there, and my dark guard refused the jump key 13 times).

    under_water(picture, cx=None, cy=None) -> (bool, bubbles_left)
    water.py test        the looks of 21 Dec 22:xx-23:xx (labelled by eye) and frames of films claude_61 / claude_62

What the game draws (measured on runs/20261221_225516_look.png and 20261221_231157 / 231239, 1920x1080, a tile 16 px): a row of 10
bubble slots just above my head, a slot 18 px wide at a pitch of 26 px, top 87 px and bottom 70 px above my body's centre (y 453-470
for a body at 540), the first slot's left edge 123 px left of my centre (x 837 for 960). It is UI: drawn at full colour whatever
the light, so it shows on a black screen. A FULL bubble's ring is (105, 172, 255) with a (197, 220, 255) rim and a dark inside; a used
slot is a dim grey-blue outline (max about 30-70). Bubbles go from the right: the full ones are always the leftmost.

The rule: in a band round where the row belongs, pixels of the full ring colour (blue >= B, blue - red >= BR, green - red >= GR); they
must fall into slots of the pitch above (one slot per 26 px from the leftmost), each slot a RING (its middle nearly free of ring
colour, unlike sky), with almost nothing of that colour outside the slots. bubbles_left = the slots holding a ring.
Weak: with NO full bubble left (the last second before drowning) the row is only dim outlines: read as (False, 0). A blue thing of
the same colour in the band (a sapphire, a blue torch flame) of the slot pitch could fool it; none seen on the looks of 21 Dec.
"""
import os, sys
import numpy as np

REF_W = 1920.0
PITCH, SLOT = 26.0, 18.0                    # px at 1920 wide
TOP, BOTTOM, LEFT = 87.0, 70.0, 123.0       # the row: px above my centre (top, bottom), first slot's left edge px left of my centre
B, BR, GR = 150, 60, 25                     # ring colour: 105,172,255 exact on screenshots; on the 1280x720 films softened (median 133,172,251, 10th pct 42,78,170)
MIN_RING = .12                              # share of a slot's pixels in ring colour for a full bubble (screenshots .30, film .17-.20, used slot 0-.05)
SLACK = 40.0                                # px the row may sit off the expected place (camera at a world edge, my body's bob)


def under_water(a, cx=None, cy=None, tile=None):
    """-> (under water, full bubbles left). a: H x W x 3 picture, my body at (cx, cy) (default: the middle), a tile `tile` pixels
    (default: W / 120, a whole 16:9 view at zoom 1; the dark guard passes its own crop round me with tile=16)."""
    a = np.asarray(a)
    H, W = a.shape[:2]; s = (W / REF_W) if tile is None else tile / 16.0
    cx = W / 2 if cx is None else cx; cy = H / 2 if cy is None else cy
    y0, y1 = int(max(0, cy - (TOP + SLACK) * s)), int(max(0, cy - (BOTTOM - SLACK) * s))
    x0, x1 = int(max(0, cx - (LEFT + SLACK) * s)), int(min(W, cx + (LEFT + 2 * SLACK) * s))
    band = a[y0:y1, x0:x1, :3].astype(np.int16)
    if band.size == 0: return False, 0
    r, g, b = band[..., 0], band[..., 1], band[..., 2]
    m = (b >= B) & (b - r >= BR) & (g - r >= GR)
    n = int(m.sum())
    if n < 6: return False, 0
    ys, xs = np.nonzero(m)
    top = int(np.percentile(ys, 2)); left = int(xs.min())
    p, w = PITCH * s, SLOT * s
    hits, inside = 0, 0
    for k in range(10):
        sx = left + k * p; box = m[top:int(top + w + 1), int(sx):int(sx + w + 1)]
        if box.size == 0: break
        c = int(box.sum()); inside += c
        mid = box[int(w * .35):int(w * .65) + 1, int(w * .35):int(w * .65) + 1]
        if c >= MIN_RING * box.size and mid.mean() < .5:
            if hits == k: hits += 1                           # full bubbles are the leftmost, without a gap
        elif hits == k: break
    if hits == 0 or inside < .85 * n: return False, 0         # ring colour outside the slots: not the meter (sky, a lit blue thing)
    row_mid_x = x0 + left + 5 * p - (p - w) / 2               # the row's middle should be over me
    if abs(row_mid_x - cx) > SLACK * s: return False, 0
    return True, hits


# ---------------------------------------------------------------- the test on 21 Dec's pictures
RUNS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runs")
V = "E:/Claude Play Games/videos/"
# labelled by eye (Read, enlarged crops), 21 Dec night: the breath row is shown on these looks; every other look of 22:xx-23:xx is not
# Films (1280x720, every 1 s where the recorder has frames): claude_61 all 764 frames, claude_62 all 333 (water.py films).
POS = {"225144", "225341", "225414", "225516", "225557", "225634", "231157", "231239"}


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
        ok = a[1] == a[2] == 0 and (b is None or b[1] == b[2] == 0)
        if b is not None and ok:                                      # the score readers.py holds the reader to (readers.WATER_SCORE)
            import json
            good, n = a[0] + a[3] + b[0] + b[3], sum(a) + sum(b)
            json.dump({"water": [good, n], "by": "water.py test films", "positives": a[0] + a[1] + b[0] + b[1]},
                      open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "water_score.json"), "w"), indent=1)
        print("water test:", "ALL OK" if ok else "MISSES", f"(looks {a[0]}+{a[3]} right" + (f"; films {b[0]} hit, {b[3]} right" if b else "") + ")")
    elif what == "film":
        name, t0, t1 = sys.argv[2], float(sys.argv[3]), float(sys.argv[4]); step = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
        r = test_film(name, t0, t1, step)
        on = [x for x in r if x[1]]
        print(f"{name} {t0:.0f}-{t1:.0f} s every {step} s: {len(r)} frames, under water {len(on)}")
        for x in r: print("  ", x)
