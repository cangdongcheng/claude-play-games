"""minimap_test.py - checks of minimap.py on real pictures only (looks of 21/22 Dec, films claude_63/64).

Run from terraria/core:  ../../.venv/Scripts/python.exe -X utf8 minimap_test.py
Pictures go to runs/minimap/.  Offline: reads files, sends nothing to any window.
"""
import glob
import os
import time

import av
import numpy as np
from PIL import Image, ImageDraw

import minimap as M

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(HERE, "runs")
OUT = os.path.join(RUNS, "minimap")
VID = "E:/Claude Play Games/videos"
os.makedirs(OUT, exist_ok=True)
COL = {M.SKY: (124, 153, 255), M.WATER: (0, 60, 200), M.DARK: (0, 0, 0), M.GROUND: (150, 100, 60),
       M.OTHER: (255, 0, 255), M.DECO: (255, 255, 0)}


def look(name):
    return np.array(Image.open(os.path.join(RUNS, name + "_look.png")).convert("RGB"))


def frames(path, times):
    """RGB frames at the given seconds (first frame at or after each time)."""
    c = av.open(path)
    s = c.streams.video[0]
    times = sorted(times)
    out, i = {}, 0
    c.seek(int(max(0, times[0] - 1) / s.time_base), stream=s)
    for f in c.decode(s):
        t = float(f.pts * s.time_base)
        while i < len(times) and t >= times[i] - 1e-3:
            out[times[i]] = f.to_ndarray(format="rgb24")
            i += 1
        if i >= len(times):
            break
    c.close()
    return out


def overlay(a, m, k=4, label=""):
    """Minimap enlarged k times: left raw, right the class grid, my columns and feet row marked."""
    x0, y0, x1, y1 = m["rect"]
    raw = Image.fromarray(a[y0:y1, x0:x1]).resize(((x1 - x0) * k, (y1 - y0) * k), Image.NEAREST)
    g = m["grid"]
    rgb = np.zeros(g.shape + (3,), np.uint8)
    for c, v in COL.items():
        rgb[g == c] = v
    rm, cm = m["me_tile"]
    g0 = m["g0"]
    rgb[g0, :] = (rgb[g0, :] * 0.5 + np.array([255, 0, 0]) * 0.5).astype(np.uint8)
    rgb[:, cm - 1:cm + 1] = (rgb[:, cm - 1:cm + 1] * 0.5 + np.array([255, 0, 0]) * 0.5).astype(np.uint8)
    cls = Image.fromarray(rgb).resize(raw.size, Image.NEAREST)
    im = Image.new("RGB", (raw.size[0] * 2 + 4, raw.size[1] + 30), (40, 40, 40))
    im.paste(raw, (0, 30))
    im.paste(cls, (raw.size[0] + 4, 30))
    ImageDraw.Draw(im).text((4, 4), label[:150], fill=(255, 255, 255))
    ImageDraw.Draw(im).text((4, 16), M.summary(m)[9:160], fill=(255, 255, 0))
    return im


def sheet(items, path, cols=2):
    w = max(i.size[0] for i in items)
    h = max(i.size[1] for i in items)
    rows = (len(items) + cols - 1) // cols
    s = Image.new("RGB", (w * cols, h * rows), (0, 0, 0))
    for n, im in enumerate(items):
        s.paste(im, ((n % cols) * w, (n // cols) * h))
    s.save(path)


def first(codes, pred):
    for i, c in enumerate(codes):
        if pred(c):
            return i + 1
    return None


def is_drop(c, d=M.DROP):
    return c == "deep" or (isinstance(c, int) and c < -d)


# ---------------------------------------------------------------- 1. scale
def phase(a, b):
    A = np.fft.fft2(a - a.mean())
    B = np.fft.fft2(b - b.mean())
    R = A * np.conj(B)
    R /= np.abs(R) + 1e-9
    r = np.real(np.fft.ifft2(R))
    y, x = np.unravel_index(np.argmax(r), r.shape)
    h, w = a.shape
    return (x - w if x > w // 2 else x), (y - h if y > h // 2 else y), r.max()


def surface_profile(a, rect):
    x0, y0, x1, y1 = rect
    sky = M.classify(a[y0:y1, x0:x1]) == M.SKY
    return np.where(sky.any(0), sky.shape[0] - 1 - np.argmax(sky[::-1], 0), -1).astype(float)


def check_scale():
    print("\n1. SCALE (screen px per tile)")
    vals = []
    # (a) static, look 082037: the lake in the main view (16 px per tile) and in the minimap
    a = look("20261222_082037")
    x0, y0, x1, y1 = M.locate(a)
    cl = M.classify(a[y0:y1, x0:x1])
    w = cl == M.WATER
    rows = np.where(w.sum(1) > 5)[0]
    r_top = rows.min()
    xs = np.where(w[r_top + 1])[0]
    mini_w = xs.max() - xs.min() + 1
    mini_d = rows.max() - r_top + 1
    row = a[380].astype(int)
    mw = np.where((row[:, 2] > row[:, 0] + 60) & (row[:, 2] > row[:, 1] + 20))[0]
    mw = mw[mw > 600]                         # the lake, not the sky strip at the left screen edge
    main_w = (mw.max() - mw.min() + 1) / 16
    col = a[:, 1250].astype(int)
    wc = np.where((col[:, 2] > col[:, 0] + 30) & (col[:, 2] > col[:, 1] + 8))[0]
    wc = wc[wc > 360]
    main_d = (wc.max() - wc.min() + 1) / 16
    print(f"   look 082037 lake: minimap width {mini_w} px vs main view {main_w:.1f} tiles -> {mini_w / main_w:.2f};"
          f" depth {mini_d} px vs {main_d:.1f} tiles (column x=1250, may not be the deepest) -> {mini_d / main_d:.2f}")
    vals.append(mini_w / main_w)
    # (b) film motion, claude_63 (720p): minimap terrain shift / main view shift over 2 s
    path = f"{VID}/claude_63.mkv"
    ts = [t for t in np.arange(60, 432, 2.0)]
    F = frames(path, sorted(set([float(t) for t in ts] + [float(t + 2) for t in ts])))
    mot = []
    for t in ts:
        a, b = F.get(float(t)), F.get(float(t + 2))
        if a is None or b is None:
            continue
        rect = M.locate(a)
        if rect is None:
            continue
        H, W = a.shape[:2]
        reg = (slice(int(.45 * H), int(.95 * H)), slice(int(.05 * W), int(.8 * W)))
        dx, dy, q = phase(b.mean(2)[reg], a.mean(2)[reg])
        tiles = dx / (16 * H / 1080)
        if abs(tiles) < 8 or q < 0.1:
            continue
        pa, pb = surface_profile(a, rect), surface_profile(b, rect)
        best = None
        n = len(pa)
        for s_ in range(-60, 61):
            A = pa[max(0, s_) - s_:min(n, n + s_) - s_]
            B = pb[max(0, s_):min(n, n + s_)]
            ok = (A >= 0) & (B >= 0)
            if ok.sum() < 40:
                continue
            d = A[ok] - B[ok]
            e = np.mean(np.abs(d - np.median(d)))
            if best is None or e < best[0]:
                best = (e, s_)
        if best is None or best[0] > 3:
            continue
        mot.append((t, tiles, best[1], best[1] / tiles))
    v = np.array([m[3] for m in mot])
    for m in mot:
        print(f"   claude_63 t={m[0]:.0f}s: main {m[1]:+.1f} tiles, minimap {m[2]:+d} px -> {m[3]:.3f} px/tile (720p)")
    if len(v):
        print(f"   film motion: n={len(v)}, median {np.median(v):.3f} px/tile at 720p, spread (min-max) "
              f"{v.min():.3f}-{v.max():.3f}, sd {v.std():.3f}  => {np.median(v) * 1.5:.2f} px/tile at 1080")
    print(f"   USED: {M.SCALE_1080} px per tile at 1080 (minimap zoom 1: one map pixel per tile); "
          f"{M.SCALE_1080 * 720 / 1080:.3f} at 720")
    return v


# ---------------------------------------------------------------- film helpers
def read_film(path, times):
    F = frames(path, times)
    return {t: (F[t], M.read(F[t])) for t in times if t in F}


def crop_save(a, m, name, label):
    overlay(a, m, 4, label).save(os.path.join(OUT, name))


def main():
    t_all = time.time()
    check_scale()

    # 2. lake ahead west
    print("\n2. LAKE, claude_63, distance to water ahead (W) per second")
    p63 = f"{VID}/claude_63.mkv"
    ts = [float(t) for t in range(205, 236)]
    R = read_film(p63, ts)
    seen = None
    line = []
    for t in ts:
        a, m = R[t]
        if m is None:
            line.append(f"{t:.0f}:none")
            continue
        d = first(m["W"], lambda c: c == "water")
        u = m["under"]
        if d is not None and seen is None:
            seen = t
        line.append(f"{t:.0f}:{d if d is not None else '-'}/{u}")
    print("   t:dist/under  " + "  ".join(line))
    print(f"   first second water is seen ahead W: {seen}")
    lake_imgs = [overlay(R[t][0], R[t][1], 4, f"claude_63 {t:.0f}s") for t in (215.0, 222.0, 229.0, 231.0)
                 if R.get(t) and R[t][1] is not None]

    # 3. false alarms on the forest run
    print("\n3. FALSE ALARMS, claude_63 60-215 s every 0.5 s: water or drop>6 ahead W")
    ts = [60 + 0.5 * k for k in range(int((215 - 60) / 0.5) + 1)]
    R3 = read_film(p63, ts)
    n_ok = 0
    al12, al30 = [], []
    for t in ts:
        a, m = R3.get(t, (None, None))
        if m is None:
            continue
        n_ok += 1
        W = m["W"]
        for lim, lst in ((12, al12), (30, al30)):
            hit = [i + 1 for i, c in enumerate(W[:lim]) if c == "water" or is_drop(c)]
            if hit:
                lst.append((t, hit[0], W[hit[0] - 1]))
        hidden = sum(1 for c in W[:12] if c == "icon")
    print(f"   frames with a minimap: {n_ok} of {len(ts)}")
    print(f"   within 12 tiles: {len(al12)} alarms  (note: at zoom 1 my head icon hides W 1-14, so 12 is mostly 'icon')")
    print(f"   within 30 tiles: {len(al30)} alarms: " + ", ".join(f"{t}s@{d}:{c}" for t, d, c in al30[:40]))
    for f in glob.glob(os.path.join(OUT, "alarm_*.png")):
        os.remove(f)
    last = None
    for t, d, c in al30:
        if last is None or t - last > 3:          # one crop per episode
            a, m = R3[t]
            crop_save(a, m, f"alarm_{t:.1f}.png", f"claude_63 {t}s alarm W {d}: {c}")
        last = t

    # 4. spawn pit
    print("\n4. SPAWN PIT (10 deep, right beside me, east)")
    for nm in ("20261222_081728", "20261222_081805"):
        a = look(nm)
        m = M.read(a)
        print(f"   look {nm}: E {m['E'][:14]} drops {m['drops'][:4]} under {m['under']}")
    ts = [float(t) for t in range(30, 75, 3)]
    R4 = read_film(p63, ts)
    firsts = [t for t in ts if R4.get(t) and R4[t][1] is not None]
    for t in firsts[:6]:
        m = R4[t][1]
        print(f"   claude_63 {t:.0f}s: E {m['E'][:14]} drops {m['drops'][:3]} under {m['under']}")
    if not firsts:
        print("   claude_63 30-72 s: no minimap on screen (menus)")

    # 5. shaft
    print("\n5. SHAFT (79 deep) going east, claude_63 425-437 s")
    ts = [425 + 0.5 * k for k in range(25)]
    R5 = read_film(p63, ts)
    first_seen = None
    for t in ts:
        if t not in R5 or R5[t][1] is None:
            continue
        m = R5[t][1]
        d = first(m["E"], lambda c: is_drop(c, 20))
        if d is not None and first_seen is None:
            first_seen = (t, d)
        print(f"   {t:.1f}s: E first drop>20 at {d}, under {m['under']} {m['under_codes']}")
    print(f"   first seen: {first_seen}")
    shaft_imgs = [overlay(R5[t][0], R5[t][1], 4, f"claude_63 {t}s") for t in (430.0, 434.0, 436.0, 437.0)
                  if t in R5 and R5[t][1] is not None]

    # 6. dug shaft
    print("\n6. DUG SHAFT (6 down), looks 085731 / 085923")
    dug = []
    for nm in ("20261222_085537", "20261222_085731", "20261222_085923"):
        a = look(nm)
        m = M.read(a)
        dug.append(overlay(a, m, 3, nm))
        print(f"   {nm}: under {m['under']} {m['under_codes']}, W {m['W'][:16]}, E {m['E'][:10]}")

    # 7. underground / night looks of 21 Dec
    print("\n7. LOOKS OF 21 DEC (night, underground)")
    cnt = {"none": 0}
    under = {}
    allunk = 0
    n7 = 0
    for p in sorted(glob.glob(os.path.join(RUNS, "20261221_2*_look.png"))):
        a = np.array(Image.open(p).convert("RGB"))
        m = M.read(a)
        if m is None:
            cnt["none"] += 1
            continue
        n7 += 1
        under[m["under"]] = under.get(m["under"], 0) + 1
        near = m["W"][:30] + m["E"][:30]
        if all(c in ("dark", "icon") for c in near):
            allunk += 1
        if n7 in (5, 20, 35):
            dug.append(overlay(a, m, 3, os.path.basename(p)))
    print(f"   {n7} with a minimap, {cnt['none']} without (menus); 'under': {under};"
          f" reads with nothing but dark/icon within 30 tiles both ways: {allunk} of {n7}")

    sheet(lake_imgs + shaft_imgs, os.path.join(OUT, "sheet_lake_shaft.png"))
    sheet(dug, os.path.join(OUT, "sheet_looks.png"))

    # timing
    print("\nCOST")
    for nm, a in (("1080 look", look("20261222_082037")), ("720 frame", R5[436.0][0])):
        M.read(a)
        t0 = time.perf_counter()
        for _ in range(20):
            M.read(a)
        print(f"   {nm}: {(time.perf_counter() - t0) / 20 * 1000:.1f} ms per read")
    print(f"\n(total {time.time() - t_all:.0f} s; pictures in {OUT})")


if __name__ == "__main__":
    main()
