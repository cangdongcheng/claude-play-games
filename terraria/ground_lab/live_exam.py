"""live_exam.py [DRAW.png]    checks what live.py read against a copy of the world: whole-tile place by best agreement near home, the grid is its own"""
import os, sys; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import glob, numpy as np, ground as G
from PIL import Image, ImageDraw
from fine import D, SOLID, k, w
wet = w["wet"]; W = np.zeros(k.shape, np.uint8); W[(wet > 120) & (k < 0)] = G.WATER; W[(k >= 0) & SOLID[np.maximum(k, 0)]] = G.SOLID; W[np.isin(k, (19, 427, 435, 436, 437, 438, 439))] = G.PLATFORM
X0, X1, Y0, Y1 = 1700, 2600, 150, 900; S = (W == 1)[X0:X1, Y0:Y1].T.astype(np.float32); H, N = S.shape; F = np.conj(np.fft.rfft2(S - .5)); tot = 0; worst = []
eye = G.Ground()
for f in sorted(glob.glob(D + f"live/{sys.argv[2] if len(sys.argv) > 2 else ''}*.png")):
    g, _ = eye.read(G.live(np.asarray(Image.open(f[:-4] + ".png")))); np.savez_compressed(f[:-4] + ".npz", g=g, at=eye.at); seen = g != G.DARK; t = np.where(seen, (g == 1) - .5, 0).astype(np.float32); c = np.fft.irfft2(np.conj(np.fft.rfft2(t, (H, N)) * F), (H, N))[:H - g.shape[0], :N - g.shape[1]]
    j, i = np.unravel_index(int(c.argmax()), c.shape); y = W[X0 + i:X0 + i + g.shape[1], Y0 + j:Y0 + j + g.shape[0]].T; q = np.bincount(y[seen] * 5 + g[seen], minlength=20).reshape(4, 5); tot = tot + q
    good = np.trace(q) / q.sum(); worst.append((good, f, y, g)); print(os.path.basename(f)[:-4], "place", X0 + i + 60, Y0 + j + g.shape[0] // 2, "seen", f"{seen.mean():.2f}", "right", f"{good:.4f}", "grid", (np.array(eye.at) * 16).round(1))
print("all", f"{np.trace(tot) / tot.sum():.4f}", "of", tot.sum()); print(tot[:, :4]); print("found", (tot.diagonal() / np.maximum(1, tot.sum(1))).round(3), "right when said", (tot.diagonal() / np.maximum(1, tot[:, :4].sum(0))).round(3))
if len(sys.argv) > 1:
    good, f, y, g = min(worst, key=lambda a: a[0]); at = np.load(f[:-4] + ".npz")["at"]; im = Image.open(f[:-4] + ".png"); s = im.size[0] / G.ACROSS; d = ImageDraw.Draw(im)
    for r, c in zip(*np.nonzero((g != y) & (g != 4))):
        q = ((c + at[0]) * s, (r + at[1]) * s); d.rectangle((*q, q[0] + s, q[1] + s), outline={1: (255, 40, 40), 0: (255, 255, 0), 2: (255, 0, 255), 3: (0, 255, 255)}[int(g[r, c])], width=2)
    im.resize((1440, int(1440 * im.size[1] / im.size[0]))).save(sys.argv[1]); print("worst", f)
