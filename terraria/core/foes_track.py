"""core/foes_track.py   Slime tracking on films, for the L2 (one enemy) numbers in foes_calib.json.

    foes_track.py track FILM T0 T1        tracks of foreground blobs in a stretch -> $FOES_OUT/<film>_<t0>.json (temp dir by default)
    foes_track.py check FILM T0 T1 ...    a sheet with the tracker's blob boxes for the eye

How: the camera follows me, so each frame is shifted back by the background's own shift (phase correlation against the
stretch's first frame, outside my body); a per-pixel median of the shifted frames (every 0.4 s) is the still world; pixels far
from it, outside my body box, joined into blobs, are moving things (slimes, their health bars, damage numbers, my sword's tip,
swaying leaves). A slime is a blob of slime size that persists; my sword is left out by a box round me while 'use' is held.
Positions are in tiles, relative to my centre at the stretch's first frame (+x right, +y UP), and my own centre's place in the
same frame is given per frame (camera shift), so slime-to-me distances need no guess.
Offline only: reads film files, sends no key, never touches the game window. player_04 is refused."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE)
sys.path[:0] = [p for p in (HERE, UP) if p not in sys.path]
VIDEOS = "E:/Claude Play Games/videos"
import tempfile
OUT = os.environ.get("FOES_OUT", os.path.join(tempfile.gettempdir(), "foes_track"))   # working files stay out of the repo
TILE = 10.67                    # film px a tile (1280x720)
HW, HH = 352, 176               # half crop round the screen centre (66 x 33 tiles)
STEP = 2                        # every 2nd frame (15 a second)


def film_path(name):
    if "player_04" in name: sys.exit("player_04 stays unopened")
    return name if name.endswith(".mkv") else os.path.join(VIDEOS, name + ".mkv")


def keys_of(name):
    p = film_path(name)[:-4] + ".jsonl"
    return [json.loads(l) for l in open(p, encoding="utf-8")] if os.path.exists(p) else []


def still_stretches(keys, t_end, min_s=2.0, move=("left", "right", "jump", "down", "up", "hook")):
    """[(t0, t1)]: no movement key held for at least min_s."""
    out, s, last = [], None, 0.0
    for r in keys:
        moving = any(k in move for k in r["keys"])
        if moving:
            if s is not None and r["t"] - s >= min_s: out.append((s, r["t"]))
            s = None
        elif s is None: s = r["t"]
    if s is not None and t_end - s >= min_s: out.append((s, t_end))
    return out


def read_frames(name, t0, t1):
    import av
    ts, fr = [], []
    with av.open(film_path(name)) as c:
        st = c.streams.video[0]
        if t0 > 2: c.seek(int((t0 - 1.5) / st.time_base), stream=st, backward=True)
        for f in c.decode(st):
            t = float(f.time)
            if t < t0: continue
            if t > t1: break
            k = getattr(read_frames, "k", 0); read_frames.k = k + 1
            if k % STEP: continue
            a = f.to_ndarray(format="rgb24"); h, w = a.shape[:2]
            fr.append(a[h // 2 - HH:h // 2 + HH, w // 2 - HW:w // 2 + HW].copy()); ts.append(t)
    return np.array(ts), fr


def shift_of(ref, img, mask):
    """integer (dx, dy) of img's background against ref (phase correlation of grey, my body masked)."""
    g0 = (ref[::2, ::2].mean(2) * mask[::2, ::2]); g1 = (img[::2, ::2].mean(2) * mask[::2, ::2])
    F = np.fft.fft2(g0) * np.conj(np.fft.fft2(g1)); F /= np.abs(F) + 1e-9
    r = np.fft.ifft2(F).real; y, x = np.unravel_index(np.argmax(r), r.shape)
    if y > r.shape[0] // 2: y -= r.shape[0]
    if x > r.shape[1] // 2: x -= r.shape[1]
    return int(x) * 2, int(y) * 2


def opening(m):
    """3x3 erosion then dilation (drops single-pixel specks: leaves' edges, compression noise)."""
    def ero(a):
        b = a.copy(); b[1:] &= a[:-1]; b[:-1] &= a[1:]; c = b.copy(); c[:, 1:] &= b[:, :-1]; c[:, :-1] &= b[:, 1:]; return c
    def dil(a):
        b = a.copy(); b[1:] |= a[:-1]; b[:-1] |= a[1:]; c = b.copy(); c[:, 1:] |= b[:, :-1]; c[:, :-1] |= b[:, 1:]; return c
    return dil(ero(m))


def blobs(m, cell=4, gap=1):
    """bounding slices of groups of 4x4-px cells holding a set pixel, cells within `gap` cells joined (flood fill)."""
    h, w = m.shape; H, W = h // cell, w // cell
    c = m[:H * cell, :W * cell].reshape(H, cell, W, cell).any((1, 3))
    left = set(zip(*np.nonzero(c))); out = []
    while left:
        st = [left.pop()]; grp = list(st)
        while st:
            y, x = st.pop()
            for dy in range(-gap - 1, gap + 2):
                for dx in range(-gap - 1, gap + 2):
                    q = (y + dy, x + dx)
                    if q in left: left.remove(q); st.append(q); grp.append(q)
        ys = [g[0] for g in grp]; xs = [g[1] for g in grp]
        out.append((slice(min(ys) * cell, (max(ys) + 1) * cell), slice(min(xs) * cell, (max(xs) + 1) * cell)))
    return out


def body_box(h, w, sword=False):
    bx, by = (3.2 if sword else 1.1) * TILE, (3.4 if sword else 1.7) * TILE
    return int(w / 2 - bx), int(w / 2 + bx), int(h / 2 - by), int(h / 2 + by)


def track(name, t0, t1, thr=45, min_area=25, max_area=900):
    """{'t': [...], 'cam': [[dx,dy]...] (tiles, my place vs the first frame), 'blobs': [[ [x,y,w,h,area,r,g,b] tiles... ] per frame]}"""
    ts, fr = read_frames(name, t0, t1)
    if not fr: return None
    h, w = fr[0].shape[:2]
    mask = np.ones((h, w)); x0, x1, y0, y1 = body_box(h, w, True); mask[y0:y1, x0:x1] = 0
    cams = [shift_of(fr[0], f, mask) for f in fr]          # background moved by (dx,dy): I moved by (-dx, -dy) px
    # shift each frame back into the first frame's place
    def back(f, d):
        return np.roll(np.roll(f, d[1], 0), d[0], 1)
    sel = [i for i in range(len(fr)) if i == 0 or ts[i] - ts[0] >= 0] [::max(1, int(round(.4 / max(1e-3, np.median(np.diff(ts))))))]
    bg = np.median(np.stack([back(fr[i], cams[i]) for i in sel]).astype(np.int16), 0)
    keys = keys_of(name); kt = np.array([r["t"] for r in keys]) if keys else np.array([])
    out = {"film": name, "t0": t0, "t1": t1, "t": [], "cam": [], "blobs": [], "use": []}
    for i, f in enumerate(fr):
        d = cams[i]; g = back(f, d).astype(np.int16)
        diff = np.abs(g - bg).max(2) > thr
        # invalid border of the roll
        if d[0] > 0: diff[:, :d[0]] = False
        if d[0] < 0: diff[:, d[0]:] = False
        if d[1] > 0: diff[:d[1]] = False
        if d[1] < 0: diff[d[1]:] = False
        use = False
        if len(kt):
            j = int(np.searchsorted(kt, ts[i])); j = min(max(j - 1, 0), len(keys) - 1); use = "use" in keys[j]["keys"]
        # my body (and sword while use is held) sit at the screen centre, which is (cx - d) in the shifted frame
        bx0, bx1, by0, by1 = body_box(h, w, use)
        diff[max(0, by0 + d[1]):max(0, by1 + d[1]), max(0, bx0 + d[0]):max(0, bx1 + d[0])] = False
        diff = opening(diff)
        bl = []
        for sl in blobs(diff):
            m = diff[sl]; area = int(m.sum())
            if area < min_area or area > max_area: continue
            ys, xs = np.nonzero(m); col = g[sl][m].mean(0)
            cx = (sl[1].start + xs.mean() - w / 2) / TILE; cy = -(sl[0].start + ys.mean() - h / 2) / TILE
            bw = (xs.max() - xs.min() + 1) / TILE; bh = (ys.max() - ys.min() + 1) / TILE
            bot = -(sl[0].start + ys.max() - h / 2) / TILE
            bl.append([round(cx, 2), round(cy, 2), round(bw, 2), round(bh, 2), area, round(bot, 2)] + [int(c) for c in col])
        out["t"].append(round(float(ts[i]), 3)); out["cam"].append([round(-d[0] / TILE, 2), round(d[1] / TILE, 2)])
        out["blobs"].append(bl); out["use"].append(use)
    return out


def save(o):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, f"{o['film']}_{o['t0']:.1f}.json"); json.dump(o, open(p, "w")); return p


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "track":
        o = track(a[1], float(a[2]), float(a[3])); print(save(o), len(o["t"]))
    elif a and a[0] == "many":           # many FILM:T0:T1 ...
        for job in a[1:]:
            f, t0, t1 = job.split(":"); o = track(f, float(t0), float(t1)); print(save(o), len(o["t"]), flush=True)
    elif a and a[0] == "stills":
        k = keys_of(a[1]); print(still_stretches(k, k[-1]["t"] if k else 0, float(a[2]) if len(a) > 2 else 2.0))
    else:
        print(__doc__)


# ---------------------------------------------------------------- analysis of the tracks
def slime_like(b):
    x, y, w, h, area, bot = b[:6]
    return 60 <= area <= 700 and .8 <= w <= 3.2 and .8 <= h <= 3.2


def link(o, gate=2.0, max_gap=3):
    """tracks: lists of (frame index, t, x, bottom, x_rel_me, y_rel_me, w, h, rgb); nearest neighbour, gaps up to max_gap frames."""
    tracks, live = [], []
    for i, bl in enumerate(o["blobs"]):
        cand = [b for b in bl if slime_like(b)]; used = set()
        for tr in sorted(live, key=lambda tr: -len(tr)):
            last = tr[-1]; best = None
            for j, b in enumerate(cand):
                if j in used: continue
                d = abs(b[0] - last[2]) + abs(b[5] - last[3]) * .6
                if d < gate * (i - last[0]) ** .5 and (best is None or d < best[0]): best = (d, j)
            if best: used.add(best[1]); b = cand[best[1]]; tr.append(_pt(o, i, b))
        for j, b in enumerate(cand):
            if j not in used: t = [_pt(o, i, b)]; tracks.append(t); live.append(t)
        live = [tr for tr in live if i - tr[-1][0] <= max_gap]
    return [tr for tr in tracks if len(tr) >= 8 and max(p[2] for p in tr) - min(p[2] for p in tr) + max(p[3] for p in tr) - min(p[3] for p in tr) > 1.0]


def _pt(o, i, b):
    cx, cy = o["cam"][i]
    return (i, o["t"][i], b[0], b[5], round(b[0] - cx, 2), round(b[1] - cy, 2), b[2], b[3], tuple(b[6:9]))


def hops(tr, fps_gap=.2):
    """[(take-off t, landing t, length, height, toward_me, x0, x1)] and rests [(t0, t1, complete)]: a rest = bottom and x still
    (within .25 tile) for >= .2 s; a hop = between rests with the bottom rising .6 tile or more."""
    rests, cur = [], [tr[0]]
    for p in tr[1:]:
        q = cur[0]
        if abs(p[3] - q[3]) < .25 and abs(p[2] - q[2]) < .35 and p[0] - cur[-1][0] <= 2: cur.append(p)
        else:
            if cur[-1][1] - cur[0][1] >= fps_gap: rests.append(cur)
            cur = [p]
    if cur[-1][1] - cur[0][1] >= fps_gap: rests.append(cur)
    out = []
    for a, b in zip(rests, rests[1:]):
        seg = [p for p in tr if a[-1][0] <= p[0] <= b[0][0]]
        if not seg: continue
        gaps = max((q[0] - p[0] for p, q in zip(seg, seg[1:])), default=0)
        h = max(p[3] for p in seg) - a[-1][3]
        if h < .6 or gaps > 3: continue
        me = -(a[-1][4] - a[-1][2])     # my x in the stretch frame
        dx = b[0][2] - a[-1][2]
        toward = None if abs(me - a[-1][2]) < .5 else (dx * (me - a[-1][2]) > 0)
        out.append(dict(t0=a[-1][1], t1=b[0][1], air=round(b[0][1] - a[-1][1], 3), length=round(abs(dx), 2), height=round(h, 2),
                        toward=toward, rest_before=round(a[-1][1] - a[0][1], 3), rest_complete=a[0] is not rests[0][0] or tr[0][0] > 0,
                        x0=a[-1][2], x1=b[0][2], me_dx=round(a[-1][4], 2)))
    return out


def analyse(files):
    import glob
    allh = []
    for f in files:
        o = json.load(open(f))
        for k, tr in enumerate(link(o)):
            for h in hops(tr):
                h.update(film=o["film"], track=k, n=len(tr), rgb=tr[0][8]); allh.append(h)
    return allh
