"""core/known.py   A known thing in the picture: find a named tile picture anywhere on the screen, at any light.

    find_known(picture, names=None, tile_px=None, least=None)
        -> [{name, dx, dy, score, bright, box}], best first
        dx, dy   tiles from the picture's MIDDLE to the thing's middle, dx east +, dy DOWN +
        score    0-1, how well the pattern agrees; bright: its mean brightness 0-255; box: x0, y0, x1, y1 in the picture's pixels
    tile_px      one tile in the picture's pixels, a number or (wide, high); default: width / 120, the game at zoom 100 %
    line(mark)   one line for a look
    known.py PICTURE [NAME ...] [--tile W[,H]] [--least S]

What things there are, their tile ids, sizes and pictures: knowledge/known_things.json. The pictures themselves come from the installed
game (gamefiles.tile_sheet, cached outside git). Adding a thing is an entry there.

How: every picture is first brought to ONE working scale (a tile = WORK px: the films' own scale, 1280 wide), so films, live looks and
other window sizes run the same code with the same threshold. Then the thing's picture is laid on every place (by FFT) and compared
inside its outline, each colour with its own mean taken away: what is left is the pattern, and light, bright or dim or tinted, is only a
factor on it. The best places are compared again more finely (every animation picture, part-of-a-pixel
shifts, sparkles in front of the thing cut).
The interface's parts of the screen are not the world: marks.ui_mask, the mask the other readers use.
Weak: a thing half hidden, under STRONGLY uneven light, or flashing white; a thing with no fixed outline (ores: not tried)."""
import json, os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
THINGS = os.path.join(HERE, "..", "knowledge", "known_things.json")
SHEET = 16                       # px a tile has in the game's sheets (each cell 16 px + 2 px gap)
WORK = 32 / 3                    # px a tile has while comparing
COARSE = 3                       # pictures of a thing laid on every place; the rest only where these came near
NEAR = .20                       # how far under `least` a place may score in the coarse pass and still be compared finely
PLACES = 20                      # places compared finely, at most, per thing
SPARK = 2.0                      # pixels more than this many deviations brighter than the place's mean are cut to it: sparkles in front
FLOOR = 1.5                      # grey levels: patterns fainter than this are noise and score low
_ready = {}


def things(path=THINGS):
    return {k: v for k, v in json.load(open(path, encoding="utf-8")).items() if not k.startswith("_")}


def pictures(e):
    """the thing's pictures from the sheet, gaps between the cells taken out: [(h, w, 4) uint8]"""
    import gamefiles
    s = gamefiles.tile_sheet(e["tile"]); w, h = e["size"]; out = []
    for i in range(e.get("count", 1)):
        x, y = (e["at"][k] + i * e.get("step", [0, 0])[k] for k in (0, 1))
        out.append(np.vstack([np.hstack([s[y + r * 18:y + r * 18 + 16, x + c * 18:x + c * 18 + 16] for c in range(w)]) for r in range(h)]))
    return out


def _shape(pic, sx, sy):
    """a picture at the working scale, shifted by sx, sy sheet pixels -> (rgb, inside)"""
    up = lambda n: int(np.ceil((n + 2) * WORK / SHEET))
    H, W = up(pic.shape[0]), up(pic.shape[1]); big = np.zeros((int(H * SHEET / WORK), int(W * SHEET / WORK), 4), np.uint8)
    big[sy:sy + pic.shape[0], sx:sx + pic.shape[1]] = pic
    a = np.asarray(Image.fromarray(big, "RGBA").resize((W, H), Image.BOX)).astype(np.float32)
    return a[..., :3], (a[..., 3] > 250).astype(np.float32)


def _norm(rgb, m):
    q = (rgb - (rgb * m[..., None]).sum((0, 1)) / m.sum()) * m[..., None]
    return q / np.sqrt((q ** 2).sum())


def _prepare(name, e):
    if name not in _ready:
        pics = pictures(e); shifts = [(x, y) for y in range(3) for x in range(3)]      # 3 sheet px = 2 working px: 9 shifts are all there are
        S = [(sx, sy, m, np.stack([_norm(_shape(p, sx, sy)[0], m) for p in pics]))
             for sx, sy in shifts for m in [np.min([_shape(p, sx, sy)[1] for p in pics], 0)]]
        _ready[name] = S
    return _ready[name]


def _good(n):
    """the next size with only 2, 3, 5 in it (fast FFT)"""
    while True:
        m = n
        for p in (2, 3, 5):
            while m % p == 0: m //= p
        if m == 1: return n
        n += 1


def _coarse(F, F2, shape, m, Q):
    """the best pattern score of the pictures Q at every place (top left corner)"""
    fft = lambda x: np.conj(np.fft.rfft2(x.astype(np.float32), shape)); inv = lambda X: np.fft.irfft2(X, shape)
    M = fft(m); var = inv(F2 * M)
    for f in F: var -= inv(f * M) ** 2 / m.sum()
    sd = np.sqrt(np.maximum(var, 3 * m.sum() * FLOOR ** 2))
    return np.max([inv(sum(f * fft(q[..., c]) for c, f in enumerate(F))) for q in Q], 0) / sd


def _fine(a, x, y, S):
    """-> (score, brightness, x, y of the thing's corner) at the best of the places round x, y"""
    best = (-1.0, 0.0, x, y)
    for sx, sy, m, Q in S:
        h, w = m.shape; P, at = [], []
        for yy in range(max(0, y - 1), min(a.shape[0] - h, y + 1) + 1):
            for xx in range(max(0, x - 1), min(a.shape[1] - w, x + 1) + 1): P.append(a[yy:yy + h, xx:xx + w]); at.append((xx, yy))
        if not P: continue
        P = np.stack(P)
        def level(): mu = (P * m[..., None]).sum((1, 2)) / m.sum(); return mu, (P - mu[:, None, None]) * m[..., None]
        mu, d = level(); P = np.minimum(P, (mu + SPARK * np.sqrt((d ** 2).sum((1, 2)) / m.sum()))[:, None, None]); mu, d = level()
        sd = np.sqrt(np.maximum((d ** 2).sum((1, 2, 3)), 3 * m.sum() * FLOOR ** 2))
        z = (Q.reshape(len(Q), -1) @ d.reshape(len(d), -1).T).max(0) / sd; i = int(z.argmax())
        if z[i] > best[0]: best = (float(z[i]), float(mu[i].mean()), at[i][0] + sx * WORK / SHEET, at[i][1] + sy * WORK / SHEET)
    return best


def find_known(picture, names=None, tile_px=None, least=None):
    import marks
    know = things(); H, W = picture.shape[:2]
    tw, th = (W / 120.0,) * 2 if tile_px is None else tile_px if isinstance(tile_px, (tuple, list)) else (tile_px, tile_px)
    size = (round(W * WORK / tw), round(H * WORK / th)); a = np.ascontiguousarray(picture[..., :3])
    if size != (W, H): a = np.asarray(Image.fromarray(a).resize(size, Image.BOX if size[0] < W else Image.BILINEAR))
    a = a.astype(np.float32); kx, ky = size[0] / W, size[1] / H; shape = (_good(size[1]), _good(size[0]))
    F = [np.fft.rfft2(a[..., c], shape) for c in range(3)]; F2 = np.fft.rfft2((a ** 2).sum(2), shape); out = []
    own = [(x0 * kx, y0 * ky, x1 * kx, y1 * ky) for x0, y0, x1, y1 in marks.ui_mask(picture.shape)]
    for name in names or know:
        e = know[name]; S = _prepare(name, e); sx, sy, m, Q = S[0]; lo = e["least"] if least is None else least
        z = _coarse(F, F2, shape, m, Q[::max(1, -(-len(Q) // COARSE))])[:size[1] - m.shape[0] + 1, :size[0] - m.shape[1] + 1]
        w, h = (n * WORK for n in e["size"])
        for x0, y0, x1, y1 in own: z[max(0, int(y0 - h / 2)):int(y1 - h / 2), max(0, int(x0 - w / 2)):int(x1 - w / 2)] = 0    # its middle in the interface
        for _ in range(PLACES):
            y, x = np.unravel_index(int(z.argmax()), z.shape)
            if z[y, x] < lo - NEAR: break
            z[max(0, y - int(h / 2)):y + int(h / 2) + 1, max(0, x - int(w / 2)):x + int(w / 2) + 1] = 0
            v, light, x, y = _fine(a, x, y, S)
            if v < lo: continue
            box = [x / kx, y / ky, (x + w) / kx, (y + h) / ky]
            out.append(dict(name=name, dx=round(((box[0] + box[2]) - W) / 2 / tw, 1), dy=round(((box[1] + box[3]) - H) / 2 / th, 1), score=round(v, 3), bright=round(light, 1), box=[round(b) for b in box]))
    return sorted(out, key=lambda q: -q["score"])


def line(q):
    side = f"{abs(q['dx']):.0f} tiles {'east' if q['dx'] > 0 else 'west'}, {abs(q['dy']):.0f} {'down' if q['dy'] > 0 else 'up'}"
    return f"known:    {q['name']} {side} of the picture's middle (score {q['score']:.2f}, brightness {q['bright']:.0f} of 255; box {q['box']})"


if __name__ == "__main__":
    if len(sys.argv) < 2: print(__doc__); sys.exit(2)
    opt = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else None
    t, l = opt("--tile"), opt("--least"); rest = [w for i, w in enumerate(sys.argv[1:], 1) if not w.startswith("--") and not sys.argv[i - 1].startswith("--")]
    t = None if t is None else tuple(float(v) for v in t.split(",")) if "," in t else float(t)
    got = find_known(np.asarray(Image.open(rest[0]).convert("RGB")), rest[1:] or None, t, None if l is None else float(l))
    for q in got: print(line(q))
    if not got: print("known:    nothing I know by its picture")
