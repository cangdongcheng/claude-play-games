"""The game's own speed number, read off the screen (the player switched the timer on, 21 Dec 2026: "35fps 60ups (4) (11%)",
bottom left). ups = game updates a second: 60 is full speed, and ups / 60 is the game's speed at that moment. It is there every
moment, where my sword's swing (speed_probe.py, game_speed.py) is a clock only while I swing.

    read(frame)      frame: the whole game picture, RGB, 1920 x 1080 -> {"fps": n, "ups": n} or None (timer off, another size, unreadable)
    ups.py selftest  15 corners copied from the screen while the player played, the numbers read by me by eye
    ups.py log MINUTES OUT.jsonl   one reading a second from the screen, with the clock, while anyone plays (no input; one
                     small corner copied, about 5 ms a second). For comparing with a film's other clocks afterwards.

How: the text is near-white with a dark rim, at any brightness (it pulses): pixels whose darkest channel is high and whose
channels agree. Cut into characters at empty columns, into words at gaps of more than 6 px; in the first two words ("53fps",
"53ups") the last two shapes are letters ("f" + "ps", "u" + "ps": p and s touch), what comes before is digits; two digits that
touch are cut at the thinnest column. Each digit is matched to a shape learned from 240 digits of that night; "1" is the narrow one.
Not read: the two bracketed numbers. Unreadable is None, never a guess."""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SHAPES = os.path.join(HERE, "ups_digits.npz")            # "shapes": (10, 14, 10) mean shapes, "labels": their digits
FIXTURE = os.path.join(HERE, "ups_fixture.npz")
BOX = (0, 1040, 330, 1080)                               # the text's corner in a 1920 x 1080 picture
_s = {}


def _shapes():
    if not _s:
        z = np.load(SHAPES); _s["shapes"] = z["shapes"] > .5; _s["labels"] = [str(x) for x in z["labels"]]
    return _s["shapes"], _s["labels"]


def _mask(a):
    a = a.astype(int); mn, mx = a.min(axis=2), a.max(axis=2); top = np.percentile(mn, 99.7)
    return (mn > max(90, .62 * top)) & (mx - mn < 45)


def _spans(m):
    cols = m.sum(axis=0) > 0; out = []; x = 0; W = m.shape[1]
    while x < W:
        if cols[x]:
            x1 = x
            while x1 < W and cols[x1]: x1 += 1
            if m[:, x:x1].sum() >= 6: out.append((x, x1))
            x = x1
        else: x += 1
    return out


def _words(g, gap=6):
    T, cur = [], []
    for k in g:
        if cur and k[0] - cur[-1][1] > gap: T.append(cur); cur = []
        cur.append(k)
    if cur: T.append(cur)
    return T


def _norm(b):
    from PIL import Image
    return np.asarray(Image.fromarray((b * 255).astype("uint8")).resize((10, 14), Image.BILINEAR)) > 100


LETTERS = {"f": (6, 15, 1), "u": (8, 15, 3)}           # after the digits: the letter's width, "ps" as one shape, the gap between (60 of 60 samples)


def _number(m, word, letter):
    shapes, labels = _shapes(); out = ""
    if len(word) < 3: return None                        # at least one digit and the two letter shapes
    w1, w2, gap = LETTERS[letter]; (a1, b1), (a2, b2) = word[-2], word[-1]
    if abs((b1 - a1) - w1) > 1 or abs((b2 - a2) - w2) > 1 or abs((a2 - b1) - gap) > 1: return None      # not "...fps" / "...ups": covered or something else
    for x0, x1 in word[:-2]:
        if x1 - x0 > 12:
            mid = (x0 + x1) // 2; c = min(range(mid - 2, mid + 3), key=lambda x: m[:, x].sum()); parts = [(x0, c), (c, x1)]
        else: parts = [(x0, x1)]
        for a, b in parts:
            if b - a <= 4: out += "1"; continue
            rows = np.nonzero(m[:, a:b].sum(axis=1))[0]
            if not len(rows): return None
            n = _norm(m[rows.min():rows.max() + 1, a:b]); d = [(s ^ n).mean() for s in shapes]; k = int(np.argmin(d))
            if d[k] > .22: return None
            out += labels[k]
    return int(out) if out and len(out) <= 3 else None


def read_corner(corner):
    """corner: the BOX of a 1920 x 1080 picture (40 x 330, RGB)."""
    m = _mask(np.asarray(corner)[..., :3]); W = _words(_spans(m))
    if len(W) < 2 or W[0][0][0] > 9: return None         # the text starts at the left edge (x 6 in 60 of 60 samples; "1" sits a little in)
    f, u = _number(m, W[0], "f"), _number(m, W[1], "u")
    if f is None or u is None or not (1 <= u <= 65) or not (1 <= f <= 400): return None
    return {"fps": f, "ups": u}


def read(frame):
    a = np.asarray(frame)
    if a.shape[:2] != (1080, 1920): return None
    return read_corner(a[BOX[1]:BOX[3], BOX[0]:BOX[2]])


def selftest():
    ok = True
    def check(c, what):
        nonlocal ok; ok &= bool(c); print("ok  " if c else "BAD ", what)
    z = np.load(FIXTURE); pics, truth = z["pics"], [int(x) for x in z["truth"]]
    got = [read_corner(p) for p in pics]
    check([g and g["ups"] for g in got] == truth and [g and g["fps"] for g in got] == truth, f"15 corners read by eye, three of them 61 (fps = ups in all of them): {truth} -> {[g and (g['fps'], g['ups']) for g in got]}")
    frame = np.zeros((1080, 1920, 3), np.uint8); check(read(frame) is None, "the timer off (a black corner): None")
    frame[BOX[1]:BOX[3], BOX[0]:BOX[2]] = pics[0]; check(read(frame) == {"fps": truth[0], "ups": truth[0]}, "from a whole 1920 x 1080 picture")
    check(read(np.zeros((720, 1280, 3), np.uint8)) is None, "another picture size: None, not a guess")
    bad = 0
    for x0 in range(0, 110, 6):                                              # something drawn over part of the text, at every place
        noisy = pics[3].copy(); noisy[:, x0:x0 + 20] = (40, 160, 40); g = read_corner(noisy); bad += g is not None and (g["ups"], g["fps"]) != (truth[3], truth[3])
    check(bad == 0, f"a patch over any part of the text: the right numbers or None, never a wrong number ({bad} wrong of 19)")
    print("ups selftest:", "ALL OK" if ok else "FAILED"); return ok


def log(minutes, out):
    import json, time, win32gui
    sys.path.insert(0, os.path.dirname(HERE)); import terra_io as io
    h = io.find_terraria(); end = time.time() + minutes * 60; sx, sy = io.REF_W / 1920, io.REF_H / 1080
    box = (BOX[0] * sx, BOX[1] * sy, BOX[2] * sx, BOX[3] * sy)
    with open(out, "a", encoding="utf-8") as f:
        while time.time() < end and win32gui.IsWindow(h):
            t = time.time(); front = win32gui.GetForegroundWindow() == h
            try: g = read_corner(io.grab(h, box, own=True)) if front else None
            except Exception: g = None
            f.write(json.dumps(dict(t=round(t, 2), front=front, **(g or {}))) + "\n"); f.flush(); time.sleep(max(0.0, 1.0 - (time.time() - t)))


if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]: sys.exit(0 if selftest() else 1)
    if len(sys.argv) == 4 and sys.argv[1] == "log": log(float(sys.argv[2]), sys.argv[3]); sys.exit(0)
    raise SystemExit(__doc__)
