"""core/dark_cut_eval.py   Is my dark limit too dark? Numbers only: gamepad.py is not changed here.

    dark_cut_eval.py read [NAME ...]   key frames (~1 a second) of the films -> raw brightness counts per frame (any cut can be tried)
    dark_cut_eval.py table             blind share per cut pair: the player's films, my failed dark runs, tonight's 14 blind looks
    dark_cut_eval.py show              tonight's blind looks brightened ((p/255) ** .35) into the scratch folder, to judge by eye

gamepad.blind = dark >= DARK_SHARE (.5) and lit < LIT_SHARE (.10), where dark = share of the 20 x 14 tiles round me with every channel
under DARK_CUT and lit = share of the 6 x 6 tiles round my body brighter than LIT_CUT (gamepad.light_reading). Here the brightest
channel of each pixel is counted in bins 0..63 (+ one bin for 64 and over) for both boxes, so the shares at any cut are exact.
Films: the player's player_08, player_09 (never player_04) and my failed dark runs claude_01, claude_02 (as in dark_guard_test.py).
"""
import glob, json, os, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE); sys.path[:0] = [UP, os.path.join(UP, "limbs")]

V = "E:/Claude Play Games/videos/"
USER = ["player_08", "player_09"]
MINE = ["claude_01", "claude_02"]
TILE = {"player": (1280 / 120, 720 / 75), "claude": (1280 / 120, 720 / 67.5)}
CACHE = os.path.join(tempfile.gettempdir(), "dark_cut_cache"); os.makedirs(CACHE, exist_ok=True)
PAIRS = [(18, 24), (10, 14), (6, 8), (2, 4)]
NB = 65
LOOKS = os.path.join(HERE, "runs")
READABLE = ["230347", "230423", "230839", "230932", "231157", "231239"]   # the brief: readable once brightened (two in the pool)


def counts(a, tw, th):
    """(outer, inner) histograms of the brightest channel, bins 0..63 and >=64, same boxes as gamepad.light_reading."""
    H, W = a.shape[:2]; cx, cy = W / 2, H / 2
    m = a[..., :3].max(2)
    box = lambda nx, ny: m[max(0, int(cy - ny * th)):int(cy + ny * th), max(0, int(cx - nx * tw)):int(cx + nx * tw)]
    h = lambda z: np.bincount(np.minimum(z.ravel(), NB - 1), minlength=NB)
    return h(box(10, 7)), h(box(3, 3))


def shares(o, i, dc, lc):
    """dark, lit at cuts dc, lc from the histograms (rows = frames)."""
    o = np.atleast_2d(o); i = np.atleast_2d(i)
    return o[:, :dc].sum(1) / o.sum(1), i[:, lc + 1:].sum(1) / i.sum(1)


def blind(o, i, dc, lc):
    d, l = shares(o, i, dc, lc); return (d >= .5) & (l < .10)


def read(name):
    import av
    tw, th = TILE[name.split("_")[0]]; dst = os.path.join(CACHE, name + ".npz")
    c = av.open(V + name + ".mkv"); s = c.streams.video[0]; s.codec_context.skip_frame = "NONKEY"; s.thread_type = "AUTO"
    T, O, I = [], [], []
    for fr in c.decode(s):
        a = fr.to_ndarray(format="rgb24"); o, i = counts(a, tw, th)
        T.append(float(fr.pts * s.time_base)); O.append(o); I.append(i)
        if len(T) % 600 == 0: print(name, len(T), round(T[-1]), flush=True)
    np.savez(dst, t=np.array(T), o=np.array(O, np.int32), i=np.array(I, np.int32)); print(name, "done", len(T), flush=True)


def looks():
    from PIL import Image
    out = {}
    for f in sorted(glob.glob(os.path.join(LOOKS, "20261221_2[23]*_look.png"))):
        k = os.path.basename(f)[9:15]
        if not ("221900" <= k <= "231500"): continue
        a = np.asarray(Image.open(f).convert("RGB")); out[k] = counts(a, 16, 16)
    return out


def table():
    L = looks(); keys = list(L); LO = np.array([L[k][0] for k in keys]); LI = np.array([L[k][1] for k in keys])
    b0 = blind(LO, LI, 18, 24); tonight = [k for k, b in zip(keys, b0) if b]
    print(f"tonight's looks 22:19-23:15: {len(keys)}, blind at (18,24): {len(tonight)}  {tonight}")
    data = {}
    for n in USER + MINE:
        p = os.path.join(CACHE, n + ".npz")
        if os.path.exists(p): data[n] = np.load(p)
        else: print(f"{n}: not read yet")
    print(f"\n{'cuts':9s} " + " ".join(f"{n:>11s}" for n in data) + "   tonight's 14: still blind (of them, the 6 readable)")
    for dc, lc in PAIRS:
        row = []
        for n, z in data.items(): row.append(f"{blind(z['o'], z['i'], dc, lc).mean():10.1%} ")
        sb = [k for k in tonight if blind(L[k][0], L[k][1], dc, lc)[0]]
        print(f"({dc:2d},{lc:2d})  " + " ".join(row) + f"   {len(sb):2d}  ({sum(k in READABLE for k in sb)} readable)  {sb}")
    for n, z in data.items():
        print(f"{n}: {len(z['t'])} key frames over {z['t'][-1]:.0f} s")


def show():
    from PIL import Image
    out = os.path.join(tempfile.gettempdir(), "dark_cut_show"); os.makedirs(out, exist_ok=True)
    L = looks()
    for k, (o, i) in L.items():
        if not blind(o, i, 18, 24)[0]: continue
        a = np.asarray(Image.open(os.path.join(LOOKS, f"20261221_{k}_look.png")).convert("RGB")).astype(np.float32)
        b = (255 * (a / 255) ** .35).astype(np.uint8)
        Image.fromarray(b[200:880, 480:1440]).save(os.path.join(out, f"{k}_bright.png"))
        d = {p: tuple(round(float(x[0]), 3) for x in shares(o, i, *p)) for p in PAIRS}
        print(k, d)
    print(out)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "table"
    if what == "read":
        for n in sys.argv[2:] or MINE + USER: read(n)
    elif what == "table": table()
    elif what == "show": show()


def live_all():
    """Every live picture of 20-21 Dec in runs/ (looks and loop pictures at 1920 x 1080, not the film_loop ones): blind per pair,
    and a brightened montage of those blind at (18,24) but not at (2,4), to judge by eye whether they could be read."""
    from PIL import Image, ImageDraw
    rows = []
    for f in sorted(glob.glob(os.path.join(LOOKS, "2026122[01]_*_*.png"))):
        b = os.path.basename(f)
        if "film" in b or not (b.endswith("_look.png") or b.endswith("_loop.png")): continue
        im = Image.open(f)
        if im.size != (1920, 1080): continue
        a = np.asarray(im.convert("RGB")); o, i = counts(a, 16, 16); rows.append((b, o, i))
    O = np.array([r[1] for r in rows]); I = np.array([r[2] for r in rows])
    B = {p: blind(O, I, *p) for p in PAIRS}
    print(f"live pictures 20-21 Dec: {len(rows)}; blind: " + ", ".join(f"{p} {int(B[p].sum())}" for p in PAIRS))
    for p in PAIRS[1:]:
        freed = [rows[k][0] for k in np.nonzero(B[(18, 24)] & ~B[p])[0]]
        print(f"  blind at (18,24), not at {p}: {len(freed)}")
    freed = [k for k in np.nonzero(B[(18, 24)] & ~B[(2, 4)])[0]]
    out = os.path.join(tempfile.gettempdir(), "dark_cut_show"); os.makedirs(out, exist_ok=True)
    for part in range(0, len(freed), 20):
        M = Image.new("RGB", (5 * 384, 4 * 270))
        for j, k in enumerate(freed[part:part + 20]):
            a = np.asarray(Image.open(os.path.join(LOOKS, rows[k][0])).convert("RGB")).astype(np.float32)
            g = Image.fromarray((255 * (a / 255) ** .35).astype(np.uint8)[180:900, 320:1600]).resize((384, 216 + 54))
            ImageDraw.Draw(g).text((4, 4), rows[k][0][:15] + " " + "".join("B" if B[p][k] else "." for p in PAIRS), fill=(255, 0, 255))
            M.paste(g, ((j % 5) * 384, (j // 5) * 270))
        M.save(os.path.join(out, f"freed_{part // 20}.png"))
    still = [rows[k][0] for k in np.nonzero(B[(2, 4)])[0]]
    print("  still blind at (2,4):", len(still)); print(out)


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "live": live_all()
