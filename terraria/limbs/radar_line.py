"""radar_line.py   read the radar line under the minimap: "No enemies nearby", "1 enemy nearby!", "4 enemies nearby!".
Every one of deaths 47-61 had 1 to 6 enemies on this line when I died, and nothing of mine read it (the player, 18 Dec:
"you dont actively go look for information"). count() returns 0, 1..9, or -1 when the line cannot be read.

The first word decides: a digit is one narrow glyph, "No" is two. Digits are matched to templates cut from my own death
pictures (radar_digits.npz, made by `radar_line.py learn`); a digit never seen yet reads as 9, which is still "many".
Pictures are in physical pixels (1920 x 1080 client), as terra_io.grab returns them."""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BOX_REF = (1244, 262, 1441, 283)                 # reference coordinates (1456 x 819) for terra_io.grab
BOX_PX = (1640, 345, 1900, 373)                  # the same box in a full 1920 x 1080 picture
TPL = os.path.join(HERE, "radar_digits.npz")
LABELS = {47: 4, 48: 6, 49: 4, 50: 3, 52: 5, 53: 3, 54: 4, 55: 3, 56: 3, 57: 1, 58: 5, 59: 4, 60: 4, 61: 2}   # read by eye


def white(a):
    a = a.astype(int)
    return (a.min(2) > 165) & (a.max(2) - a.min(2) < 70)


def words(m):
    """Column runs of text, split where 4 or more empty columns lie between."""
    cols = np.flatnonzero(m.any(0)); runs = []
    for c in cols:
        if runs and c - runs[-1][1] <= 4: runs[-1][1] = c
        else: runs.append([c, c])
    return runs


def first_word(a):
    m = white(a)
    tall = lambda r: np.ptp(np.flatnonzero(m[:, r[0]:r[1] + 1].any(1))) >= 8      # the icon's specks are short
    runs = [r for r in words(m) if tall(r)]
    if len(runs) < 2: return None, runs
    x0, x1 = runs[0]; rows = np.flatnonzero(m[:, x0:x1 + 1].any(1))
    return m[rows[0]:rows[-1] + 1, x0:x1 + 1], runs


def shape(g):
    from PIL import Image
    return np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((8, 14))) / 255.0


def read(a):
    g, runs = first_word(a)
    if g is None: return -1
    if g.shape[1] > 15: return 0                 # "No": two glyphs
    if not os.path.exists(TPL): return 9
    t = np.load(TPL); d = {int(k): np.abs(shape(g) - t[k]).mean() for k in t.files}
    k = min(d, key=d.get)
    return k if d[k] < .22 else 9


def count(hwnd=None):
    import terra_io as t
    if hwnd is None:
        import gamepad; hwnd = gamepad.hwnd()
    return read(t.grab(hwnd, BOX_REF))


def learn():
    from PIL import Image
    shapes = {}
    for n, k in LABELS.items():
        p = os.path.join(HERE, "..", "deaths", f"{n}.png")
        g, runs = first_word(np.asarray(Image.open(p).convert("RGB").crop(BOX_PX)))
        print(n, k, None if g is None else g.shape, len(runs))
        if g is not None: shapes.setdefault(k, []).append(shape(g))
    np.savez(TPL, **{str(k): np.mean(v, 0) for k, v in shapes.items()})
    for n, k in LABELS.items():
        got = read(np.asarray(Image.open(os.path.join(HERE, "..", "deaths", f"{n}.png")).convert("RGB").crop(BOX_PX)))
        print("check", n, "is", k, "read", got, "" if got == k else "WRONG")


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(HERE))
    learn() if "learn" in sys.argv else print(count())
