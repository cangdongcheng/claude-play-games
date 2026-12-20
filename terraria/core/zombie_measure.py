"""core/zombie_measure.py   Zombies (and other walkers) measured from film: place against the land, speed, body size.

    zombie_measure.py FILM T0 T1 [--fps 10] [--gain 1] [--sheet]   FILM = claude_19 or a path; never player_04
    zombie_measure.py selftest                                       synthetic film (no file): camera pan + a walker; the calib maths
    zombie_measure.py calib                                          zombie_calib.json from the by-eye samples below (no film)
    zombie_measure.py sheet                                          docs/zombie_2026-12-21.png, the samples' frames (reads films)

How (21 Dec, zombie agent): frames at --fps from T0 to T1; the screen's shift against the land by phase correlation of
consecutive frames (half resolution, 2 film px steps); every frame placed on one land canvas; the land = the per-pixel
median over the frames that saw it; a thing = pixels far from the land (colour distance > thr, thr from the noise),
grouped in 2x2-px cells; kept if 0.8-5 tiles wide and 1-5 tiles high. My own body = the group over the screen centre.
Tracks: nearest group within 1.2 tiles a frame step. Out: one line a track (land x at start and end in tiles from
my first place, slope by least squares = walking speed, median box w x h in tiles, toward me or not), and
runs/zombie_<film>_<t0>.json. What a track IS (zombie, Demon Eye, bunny, a falling coin, the Guide) is for the eye:
--sheet draws the frames with the boxes (runs/zombie_<film>_<t0>.png).
Limits: a walker that stands still long enough melts into the land; in the dark (no torch near) a zombie is below the
noise and is not found (claude_17, 18, 21, 22: see docs/zombie_2026-12-21.md). Offline only: reads a film, sends nothing."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
VIDEOS = "E:/Claude Play Games/videos"
RUNS = os.path.join(HERE, "runs")
TILE = 10.67                      # film px a tile at 1280x720 (16 px at 1920x1080)
ROI = (120, 620)                  # film rows kept: under the hotbar, above the bottom UI
ME = (640, 352)                   # my body's centre on the screen (claude films: the camera holds me at the centre)
D = 2                             # half resolution


def film_path(arg):
    p = arg if arg.endswith(".mkv") else os.path.join(VIDEOS, arg + ".mkv")
    name = os.path.splitext(os.path.basename(p))[0]
    if name == "player_04": sys.exit("player_04 stays unopened")
    return p, name


def read(path, t0, t1, fps=10.0, gain=1.0):
    import av
    ts, fr = [], []; nxt = t0
    with av.open(path) as c:
        st = c.streams.video[0]
        if t0 > 2: c.seek(int((t0 - 1.5) / st.time_base), stream=st, backward=True)
        for f in c.decode(st):
            t = float(f.time)
            if t < nxt - 1e-3: continue
            if t > t1: break
            nxt = t + 1.0 / fps
            a = f.to_ndarray(format="rgb24")
            if a.shape[1] != 1280:                                   # 1920x1080 films: to the 1280 grid
                from PIL import Image
                a = np.asarray(Image.fromarray(a).resize((1280, 720)))
            a = a[ROI[0]:ROI[1]].astype(np.float32) * gain
            fr.append(np.clip(a, 0, 255)[::D, ::D]); ts.append(t)
    return np.array(ts), fr


def shift(a, b):
    """(dx, dy) in half-res px such that b[y, x] ~ a[y + dy, x + dx]: how far the land moved left/up on the screen."""
    g0, g1 = a.mean(2), b.mean(2); g0 = g0 - g0.mean(); g1 = g1 - g1.mean()
    F = np.fft.fft2(g0) * np.conj(np.fft.fft2(g1)); F /= np.abs(F) + 1e-9
    r = np.fft.ifft2(F).real; y, x = np.unravel_index(np.argmax(r), r.shape)
    if y > r.shape[0] // 2: y -= r.shape[0]
    if x > r.shape[1] // 2: x -= r.shape[1]
    return int(x), int(y)


def cams(fr):
    """camera place (x, y) in half-res px for every frame, the first = (0, 0); + = the screen moved right/down."""
    c = [(0, 0)]
    for a, b in zip(fr, fr[1:]):
        dx, dy = shift(a, b); c.append((c[-1][0] + dx, c[-1][1] + dy))
    return np.array(c)


def land(fr, cam):
    h, w = fr[0].shape[:2]; x0, y0 = cam[:, 0].min(), cam[:, 1].min()
    W, H = w + cam[:, 0].max() - x0, h + cam[:, 1].max() - y0
    stack = np.full((len(fr), H, W, 3), np.nan, np.float32)
    for i, (a, (cx, cy)) in enumerate(zip(fr, cam)): stack[i, cy - y0:cy - y0 + h, cx - x0:cx - x0 + w] = a
    return np.nanmedian(stack, 0), (x0, y0)


def groups(m, cell=2):
    """bounding boxes (x0, y0, x1, y1) of 8-connected groups of cells holding a set pixel."""
    h, w = m.shape; H, W = h // cell, w // cell
    c = m[:H * cell, :W * cell].reshape(H, cell, W, cell).sum((1, 3)) >= 2
    lab = -np.ones((H, W), int); out = []
    for y, x in zip(*np.nonzero(c)):
        if lab[y, x] >= 0: continue
        k = len(out); st = [(y, x)]; lab[y, x] = k; ys, xs = [y], [x]
        while st:
            a, b = st.pop()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    p, q = a + dy, b + dx
                    if 0 <= p < H and 0 <= q < W and c[p, q] and lab[p, q] < 0:
                        lab[p, q] = k; st.append((p, q)); ys.append(p); xs.append(q)
        x0, y0, x1, y1 = min(xs) * cell, min(ys) * cell, (max(xs) + 1) * cell, (max(ys) + 1) * cell
        sub = m[y0:y1, x0:x1]; r = np.nonzero(sub.any(1))[0]; q = np.nonzero(sub.any(0))[0]     # pixel-exact box
        out.append((x0 + q[0], y0 + r[0], x0 + q[-1] + 1, y0 + r[-1] + 1))
    return out


def things(fr, cam, bg, off, thr=None):
    """per frame: [(x, y, w, h, me)] land place of each group's centre in tiles (x from my first place), box size in tiles."""
    h, w = fr[0].shape[:2]; out = []; T = TILE / D
    mex, mey = ME[0] / D, (ME[1] - ROI[0]) / D
    for a, (cx, cy) in zip(fr, cam):
        b = bg[cy - off[1]:cy - off[1] + h, cx - off[0]:cx - off[0] + w]
        d = np.sqrt(((a - b) ** 2).sum(2))
        th = thr or max(18.0, 5 * float(np.median(np.abs(d - np.median(d)))))
        m = d > th
        m[: int((300 - ROI[0]) / D), int(1060 / D):] = False                   # minimap and the info lines
        row = []
        for x0, y0, x1, y1 in groups(m):
            gw, gh = (x1 - x0) / T, (y1 - y0) / T
            if not (0.8 <= gw <= 5 and 1.0 <= gh <= 5): continue
            me = x0 <= mex <= x1 and y0 <= mey <= y1
            row.append((round(((x0 + x1) / 2 + cx - mex) / T, 2), round((y1 + cy - mey) / T, 2), round(gw, 2), round(gh, 2), me))
        out.append(row)
    return out


def link(ts, th, gate=1.2):
    tr = []
    for i, row in enumerate(th):
        free = list(range(len(row)))
        for k in tr:
            if k["last"] < i - 2 or not free: continue
            px, py = k["p"][-1][1], k["p"][-1][2]
            j = min(free, key=lambda j: abs(row[j][0] - px) + abs(row[j][1] - py))
            if abs(row[j][0] - px) + abs(row[j][1] - py) <= gate * (i - k["last"]):
                k["p"].append((float(ts[i]),) + tuple(row[j])); k["last"] = i; free.remove(j)
        for j in free: tr.append(dict(p=[(float(ts[i]),) + tuple(row[j])], last=i))
    out = []
    for k in tr:
        p = np.array([q[:5] for q in k["p"]], float)
        if len(p) < 4: continue
        me = np.mean([q[5] for q in k["p"]]) > .5
        dur = p[-1, 0] - p[0, 0]
        v = float(np.polyfit(p[:, 0], p[:, 1], 1)[0]) if dur > 0.3 else 0.0
        out.append(dict(t0=round(p[0, 0], 2), t1=round(p[-1, 0], 2), n=len(p), x0=round(p[0, 1], 2), x1=round(p[-1, 1], 2),
                        y0=round(p[0, 2], 2), y1=round(p[-1, 2], 2), speed=round(v, 2), w=round(float(np.median(p[:, 3])), 2),
                        h=round(float(np.median(p[:, 4])), 2), me=bool(me), path=[[round(q, 2) for q in r[:3]] for r in p.tolist()]))
    return out


def measure(fr, ts):
    cam = cams(fr); bg, off = land(fr, cam); th = things(fr, cam, bg, off)
    tr = link(ts, th)
    me = [k for k in tr if k["me"]]
    for k in tr:
        if k["me"]: continue
        mx = np.mean([m["x0"] for m in me]) if me else 0.0
        k["toward_me"] = bool((k["speed"] > 0) == (k["x0"] < mx)) if abs(k["speed"]) > .3 else None
    return cam, tr


def run(arg, t0, t1, fps=10.0, gain=1.0, sheet=False):
    path, name = film_path(arg)
    ts, fr = read(path, t0, t1, fps, gain)
    cam, tr = measure(fr, ts)
    os.makedirs(RUNS, exist_ok=True)
    o = dict(film=name, t0=t0, t1=t1, fps=fps, tile_px=TILE, cam_tiles=[[round(float(t), 2), round(c[0] * D / TILE, 2), round(c[1] * D / TILE, 2)]
             for t, c in zip(ts, cam)], tracks=tr)
    json.dump(o, open(os.path.join(RUNS, f"zombie_{name}_{int(t0)}.json"), "w"), indent=1)
    print(f"{name} {t0}-{t1}: {len(fr)} frames, camera moved {cam[-1][0] * D / TILE:+.1f} tiles x; {len(tr)} tracks")
    for k in sorted(tr, key=lambda k: k["t0"]):
        print(f"  {'ME ' if k['me'] else '   '}{k['t0']:7.2f}-{k['t1']:7.2f} s  n {k['n']:3d}  x {k['x0']:+6.1f} -> {k['x1']:+6.1f} tiles  "
              f"speed {k['speed']:+5.2f} t/s  box {k['w']:.1f} x {k['h']:.1f}  toward me {k.get('toward_me')}")
    if sheet: draw(path, name, t0, ts, fr, cam, tr)
    return o


def draw(path, name, t0, ts, fr, cam, tr, every=5):
    from PIL import Image, ImageDraw
    T = TILE / D; ims = []
    for i in range(0, len(fr), every):
        im = Image.fromarray(np.clip(fr[i] * 2, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        for k in tr:
            for q in k["path"]:
                if abs(q[0] - ts[i]) < 1e-3:
                    x = q[1] * T + ME[0] / D - cam[i][0]; y = q[2] * T + (ME[1] - ROI[0]) / D - cam[i][1]
                    d.rectangle([x - k["w"] * T / 2, y - k["h"] * T, x + k["w"] * T / 2, y], outline=(255, 255, 0) if not k["me"] else (0, 255, 255))
        d.text((2, 2), f"{name} {ts[i]:.2f}", fill=(255, 255, 255)); ims.append(im)
    W, H = ims[0].size; S = Image.new("RGB", (W * 2, H * ((len(ims) + 1) // 2)))
    for j, im in enumerate(ims): S.paste(im, ((j % 2) * W, (j // 2) * H))
    S.save(os.path.join(RUNS, f"zombie_{name}_{int(t0)}.png"))


def selftest():
    """a 2x3-tile walker at 3.5 tiles/s on a textured land, the camera panning 2 tiles/s the other way; 10 fps, 4 s."""
    rng = np.random.default_rng(1); H, W = (ROI[1] - ROI[0]) // D, 1280 // D
    landimg = rng.uniform(20, 90, (H, W * 3, 3)).astype(np.float32)
    landimg = (landimg + np.roll(landimg, 1, 1) + np.roll(landimg, 1, 0)) / 3
    T = TILE / D; ts = np.arange(0, 4.0, .1); fr = []
    for t in ts:
        cx = int(round(-2.0 * t * T)) + W                      # camera (screen left edge on the land)
        a = landimg[:, cx:cx + W].copy()
        zx = W + 300 / D + 3.5 * t * T - cx; zy = (ME[1] - ROI[0]) / D     # screen x of the walker
        a[int(zy - 3 * T):int(zy), int(zx - T):int(zx + T)] = (200, 60, 60)
        fr.append(a + rng.normal(0, 2, a.shape).astype(np.float32))
    cam, tr = measure(fr, ts)
    cam_ok = abs(cam[-1][0] * D / TILE - (-2.0 * ts[-1])) < .3
    z = [k for k in tr if not k["me"] and k["n"] > 20]
    ok = cam_ok and len(z) == 1 and abs(z[0]["speed"] - 3.5) < .2 and abs(z[0]["w"] - 2) < .4 and abs(z[0]["h"] - 3) < .4
    print(f"camera {cam[-1][0] * D / TILE:+.2f} tiles (want {-2.0 * ts[-1]:+.2f}); tracks {[(k['speed'], k['w'], k['h'], k['n']) for k in tr]}")
    print("selftest", "passed" if ok else "FAILED"); return ok


# ---- by-eye samples (21 Dec). Places are film px on 1280x720 frames, read on labelled crops (roi grids every 10 px) ----------
# Speed samples are only taken where the camera did not move (gravestones and tree trunks at the same film px in every frame:
# I stood still), so film px = land px. Me = the orange-haired body at the screen centre (claude_23: the camera follows it).
SPEED = [   # (film, walker, [(t, x_px), ...]); walker body centre x
    ("claude_19", "dark-skinned walker, flat ground then a 1-tile step up near x 470", [(40.0, 284), (41.0, 322), (42.0, 362), (43.03, 402), (44.03, 442), (45.0, 480), (46.0, 517), (47.0, 557)]),
    ("claude_19", "walker with a hat and a torch (health bar under it: an enemy)", [(42.0, 252), (43.03, 295), (44.03, 335), (45.0, 372), (46.0, 415), (47.0, 455)]),
    ("claude_14", "walker with a hat and a torch, down a slope, ends in touch (hit 13 at 26.77)", [(22.03, 452), (23.0, 490), (24.0, 522), (25.0, 560), (26.0, 597)]),
    ("claude_14", "skull-faced walker beside it", [(22.03, 422), (23.0, 462), (24.0, 505), (25.0, 547)]),
]
SIZE = [    # (film, t, walker, height px, width px) on x8 crops; width = arms and all
    ("claude_19", 47.0, "dark-skinned walker", 25.6, 18.0),
    ("claude_14", 24.0, "skull-faced walker", 27.0, 16.0),
    ("claude_14", 24.0, "torch walker (with its hat, without the torch)", 28.0, 17.0),
]
# red numbers over me at each life drop the heart reader found (hits.find_hits), read on crops 0.3 s after; 'walker' = a walker in
# touch and no flyer within 3 tiles on the frame before; 'eye' = a Demon Eye named or seen in touch; '?' = too dark to say
CONTACT = [
    ("claude_14", 1.13, 12, "walker"), ("claude_14", 26.77, 13, "walker"), ("claude_14", 27.5, 13, "walker"), ("claude_14", 28.5, 13, "walker"),
    ("claude_14", 30.8, 13, "walker"), ("claude_14", 50.57, 13, "walker"), ("claude_14", 51.97, 12, "walker"), ("claude_14", 52.77, 14, "walker"),
    ("claude_14", 53.67, 13, "walker"), ("claude_14", 54.4, 13, "walker"), ("claude_14", 55.23, 16, "walker"),
    ("claude_15", 7.63, 12, "walker"), ("claude_15", 9.1, 12, "walker"),
    ("claude_19", 50.03, 9, "walker"), ("claude_19", 50.93, 9, "walker"), ("claude_19", 52.93, 9, "walker"), ("claude_19", 53.77, 9, "walker"),
    ("claude_19", 55.13, 14, "walker"), ("claude_19", 55.93, 12, "walker"),
    ("claude_22", 94.7, 14, "walker"),
    ("claude_23", 15.63, 13, "walker"), ("claude_23", 17.07, 13, "walker"), ("claude_23", 18.8, 13, "walker"), ("claude_23", 19.83, 13, "walker"), ("claude_23", 22.13, 13, "walker"),
    ("claude_16", 2.33, 17, "eye"),
    ("claude_14", 32.0, 15, "?"), ("claude_16", 4.63, 17, "?"), ("claude_17", 1.93, 19, "?"), ("claude_18", 20.13, 17, "?"), ("claude_18", 25.9, 17, "?"),
    ("claude_18", 26.7, 14, "?"), ("claude_18", 28.53, 16, "?"), ("claude_18", 31.23, 12, "?"), ("claude_22", 90.77, 16, "?"),
]
# hits on me in one run while walkers were in touch (heart reader times; a gap = time between two hits)
HIT_RUNS = [("claude_14", [26.77, 27.5, 28.5, 29.33, 30.8, 32.0]), ("claude_14", [50.57, 51.97, 52.77, 53.67, 54.4, 55.23]),
            ("claude_15", [7.63, 9.1]), ("claude_23", [15.63, 17.07, 18.8, 19.83, 22.13])]
SWORD = [("claude_23", 16.4, 7), ("claude_23", 16.8, 6), ("claude_23", 17.0, 5), ("claude_23", 17.6, 5),   # orange numbers on walkers, my
         ("claude_19", 55.07, 4), ("claude_19", 55.37, 5), ("claude_19", 55.7, 6), ("claude_19", 55.97, 5), ("claude_19", 56.1, 5)]  # Wooden Sword
THROW = [("claude_19", "dark-skinned walker after my swing at 55.94 (camera still)", [(55.8, 665), (55.97, 679), (56.1, 697), (56.27, 711), (56.5, 726), (56.67, 722)])]
# radar line "N enemies nearby!" (the human's info accessory), every 5 s, only frames whose depth line says "Surface" at 150' or more
RADAR = {
    "player_11": {2050: 1, 2070: 2, 2075: 2, 2080: 2, 2085: 2, 2090: 2, 2095: 1, 2100: 2, 2105: 1, 2110: 1, 2115: 1, 2125: 1, 2145: 0, 2195: 2,
                  2200: 2, 2215: 2, 2225: 2, 2230: 1, 2240: 1, 2245: 0, 2250: 0, 2255: 0, 2260: 1, 2265: 1, 2290: 2, 2295: 2, 2300: 0, 2445: 0,
                  2450: 0, 2495: 3, 2515: 3, 2520: 2, 2525: 2, 2530: 3, 2535: 4, 2545: 2, 2550: 2, 2555: 2, 2560: 2, 2565: 2, 2575: 1, 2585: 1,
                  2590: 1, 2595: 1, 2600: 2, 2605: 2, 2610: 2, 2615: 2},
    "player_12": {105: 0, 120: 0, 125: 0, 130: 0, 135: 0, 140: 0, 145: 0, 150: 0, 155: 1, 160: 1, 165: 1, 170: 1, 175: 1, 180: 0, 185: 1, 190: 0,
                  195: 0, 200: 0, 205: 0, 210: 0, 215: 1, 220: 1, 225: 1, 230: 0, 240: 0, 245: 0, 250: 1, 255: 1, 260: 1, 265: 1, 270: 0, 275: 0,
                  280: 0, 285: 1, 290: 2, 295: 4, 300: 5, 305: 5, 315: 0, 320: 2, 325: 2, 330: 3, 335: 2, 340: 4, 345: 3, 350: 2, 355: 1, 360: 1,
                  365: 6, 375: 2, 380: 1, 385: 2, 390: 4, 395: 1, 400: 4, 410: 4, 415: 3, 420: 3, 425: 1, 440: 2, 445: 3, 450: 5, 455: 2, 460: 3,
                  465: 5, 470: 4, 530: 0, 545: 2, 575: 1, 580: 2, 585: 3, 590: 2, 595: 0, 605: 2},
}


def stat(v, src):
    v = [float(x) for x in v]
    return dict(n=len(v), median=round(float(np.median(v)), 2), min=round(min(v), 2), max=round(max(v), 2), values=[round(x, 2) for x in v],
                few=len(v) < 5, sources=src)


def fit(pts):
    t = np.array([p[0] for p in pts]); x = np.array([p[1] for p in pts]) / TILE
    return float(np.polyfit(t, x, 1)[0])


def calib():
    sp = [abs(fit(p)) for _, _, p in SPEED]
    gaps = [round(b - a, 2) for _, ts in HIT_RUNS for a, b in zip(ts, ts[1:])]
    walk = [c for c in CONTACT if c[3] == "walker"]
    th = THROW[0][2]; peak = max(th, key=lambda q: q[1])
    radar = {f: [v for t, v in sorted(d.items())] for f, d in RADAR.items()}
    allr = radar["player_11"] + radar["player_12"]
    o = {
        "made": "2026-12-21, offline, zombie_measure.py calib (by-eye samples in its tables; films claude_14-23, player_11, player_12)",
        "px_per_tile": {"film_1280x720": TILE, "look_png_1920x1080": 16.0},
        "kind_note": "on my films the night walkers are of several looks (dark-skinned, skull-faced, with a hat and a torch); all have a health bar and walk the same way; they are pooled as 'zombie'. The Guide (brown hair, no health bar, named 'Connor: 250/250' when hovered, claude_16 0.8 s) also walks there and shoots them (orange 8-10 numbers I did not deal).",
        "zombie": {
            "walk_speed_tiles_per_s": dict(stat(sp, [f"{f} {p[0][0]}-{p[-1][0]} s: {w}" for f, w, p in SPEED]), status="measured",
                                           how="least-squares slope of the body centre (film px / 10.67) over 4-7 s, camera still"),
            "body_height_tiles": dict(stat([s[3] / TILE for s in SIZE], [f"{f} {t} s {w}" for f, t, w, _, _ in SIZE]), status="measured",
                                      how="sprite top to feet on x8 crops; the hitbox is not visible"),
            "body_width_tiles": dict(stat([s[4] / TILE for s in SIZE], [f"{f} {t} s {w}" for f, t, w, _, _ in SIZE]), status="measured",
                                     how="sprite incl. outstretched arms (walking pose); a hitbox would be narrower"),
            "step_1_tile": dict(n=1, status="measured", few=True, value="climbed without a stop or a jump seen; speed 3.67 t/s before, 3.63 after",
                                sources=["claude_19 44-46 s, dark-skinned walker at x 470 px"]),
            "step_2_or_more": dict(status="not measured", why="no walker met a 2+ tile step in a lit frame of these films"),
            "edge_or_pit": dict(status="not measured", why="no walker seen at an edge or a pit; down a slope (claude_14 23-26 s) it walked on at 3.4 t/s"),
            "contact_damage_to_me_life_points": dict(stat([c[2] for c in walk], [f"{c[0]} {c[1]} s" for c in walk]), status="measured",
                how="red number over me 0.3 s after each life drop, a walker in touch; claude_19 four 9s: why lower than the others (12-16) is not known",
                without_claude_19_9s=stat([c[2] for c in walk if c[2] != 9], "same, without the four 9s")),
            "shortest_gap_between_hits_s": dict(stat(gaps, [f"{f} {ts}" for f, ts in HIT_RUNS]), status="measured",
                how="heart-reader times (+-0.1 s) of successive hits while walkers were in touch; min is the number for the simulator"),
            "my_wooden_sword_damage_per_hit": dict(stat([w[2] for w in SWORD], [f"{w[0]} {w[1]} s" for w in SWORD]), status="measured",
                how="orange numbers over a walker while I swung (keys: use)"),
            "hits_per_kill_wooden_sword": dict(status="not measured", why="no kill was followed to the end in a lit frame (bodies leave the light, others hit the same walker)",
                wiki_derived="(wiki) Zombie life 45: 45 / measured median 5 a hit = 9 hits; a wiki number, not a count"),
            "throw_by_one_wooden_sword_hit": dict(n=1, few=True, status="measured", tiles=round((peak[1] - th[0][1]) / TILE, 2),
                seconds_to_farthest=round(peak[0] - th[0][0], 2), walking_back_at_s=56.67,
                sources=[f"{THROW[0][0]} {th[0][0]}-{th[-1][0]} s: {THROW[0][1]}; my swings 55.94-56.18 hit it more than once, so this is the throw of 1-2 hits"]),
            "time_back_in_touch_after_throw": dict(status="not measured", why="the only thrown walker was hit again (10, not mine) before it came back"),
            "toward_my_column": dict(n=4, toward=4, status="measured", sources="the 4 speed samples: each walked straight at me from 15-35 tiles, no pause, no turn"),
            "player_below_underground": dict(status="not measured", why="no film shows a zombie above a player who is underground"),
            "player_above_on_a_platform": dict(status="not measured (radar only)", note="player_11 2550-2615 s: the player on a platform ~20 tiles over the ground, radar '2 enemies' at 20-54' for 60 s; the walkers are not visible in the dark"),
            "wall_between": dict(status="not measured", why="not seen"),
        },
        "night_counts_radar_human": {
            "how": "'N enemies nearby!' line (all hostile kinds, flyers too), read every 5 s; only frames at the surface (depth line 'Surface' >= 150')",
            "player_11_night2": dict(stat(radar["player_11"], [f"player_11 {t} s" for t in RADAR["player_11"]]), status="measured"),
            "player_12_night3": dict(stat(radar["player_12"], [f"player_12 {t} s" for t in RADAR["player_12"]]), status="measured"),
            "pooled": dict(stat(allr, "both"), status="measured"),
            "first_enemy_after_dusk": dict(status="measured", few=True, values={"player_12": "sky pink until about 120 s; radar 0 at 105-150 s, first 1 at 155 s",
                                                                         "player_11": "purple dusk sky at 2040-2070 s; first 1 at 2050 s (still dusk)"},
                                           note="the moment of nightfall is read from the sky colour, so +-10 s"),
            "rate_per_s": dict(status="not measured", why="the radar gives counts, not arrivals; kills and leaving are not seen"),
        },
        "demon_eye_night": {
            "contact_damage_to_me_life_points": dict(n=1, few=True, value=17, status="measured", sources=["claude_16 2.33 s (hover 'Demon Eye: 56/65' at 2.1 s)"]),
            "life": dict(n=1, value=65, status="measured", sources=["claude_16 2.1 s hover: 56/65"]),
            "speed": dict(status="not measured", why="dark; seen as a red dot in 1-3 frames"),
        },
        "human_weapons": {
            "seen": "player_11 night 2: Shadewood Sword (about 2120 s), Platinum Bow, Zealous Zombie Arm (from about 2645 s); player_12 night 3: Starfury (most of the night), on a mount",
            "damage_numbers_near_walkers": dict(n=2, values=[24, 32], few=True, status="measured",
                sources=["player_12 299 s (24)", "player_12 301 s (32)"], note="on the mount holding Starfury: sword and mount not separated"),
            "hits_per_kill": dict(status="not measured", why="the player moves fast on a mount; bodies leave the frame; nights are dark"),
            "contact_damage_to_player": dict(n=1, values=[11], status="measured", sources=["player_12 299 s, red 11"], note="the player wears armour: not my number"),
        },
        "existing_n27_check": "foes_calib zombie_night.contact_damage (n 27, 7-19, median 14) came from the heart reader's 'hit' events in claude_15-23 with zombies and Demon Eyes pooled; the heart reader works in 20-point hearts and flickers below 10 life (claude_20: 9 false hits at 1-13 s, no red number on any). The red numbers here: walkers median 13 (12-16 without claude_19's 9s), Demon Eye 17: the n27 median holds, its 7 and 10 are not seen as red numbers.",
    }
    json.dump(o, open(os.path.join(HERE, "zombie_calib.json"), "w", encoding="utf8"), indent=1, ensure_ascii=False)
    z = o["zombie"]
    print("speed", z["walk_speed_tiles_per_s"]["median"], "h", z["body_height_tiles"]["median"], "w", z["body_width_tiles"]["median"],
          "dmg", z["contact_damage_to_me_life_points"]["median"], "gap min", z["shortest_gap_between_hits_s"]["min"], "throw", z["throw_by_one_wooden_sword_hit"]["tiles"],
          "radar", o["night_counts_radar_human"]["pooled"]["median"])
    return o


SHEET = [("claude_19", 40.0, (200, 260, 680, 380), "walker at 284 px, camera still"), ("claude_19", 47.0, (200, 260, 680, 380), "same walker at 557 px: 3.66 t/s"),
         ("claude_14", 22.03, (360, 270, 700, 380), "torch walker 452 px, skull walker 422 px"), ("claude_14", 27.0, (520, 240, 760, 380), "torch walker in touch: red 13"),
         ("claude_23", 19.1, (520, 240, 760, 400), "walker ahead in touch: red 13"), ("claude_23", 17.37, (520, 240, 760, 400), "my Wooden Sword: orange 7 6 5"),
         ("claude_16", 2.1, (440, 240, 760, 400), "hover 'Demon Eye: 56/65', red 17 at 2.33"), ("claude_19", 55.8, (560, 260, 780, 380), "walker at 665 px before my swing"),
         ("claude_19", 56.5, (560, 260, 780, 380), "thrown to 726 px (5.7 tiles)"), ("player_12", 299.0, (430, 250, 850, 460), "Starfury on mount: orange 24, red 11"),
         ("player_11", 2556.0, (300, 300, 980, 580), "player on a sky platform, walker below (dark)"), ("claude_20", 7.23, (440, 240, 840, 420), "no red number: heart-reader false hit")]


def sheet():
    import av
    from PIL import Image, ImageDraw, ImageFont
    try: font = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 15)
    except Exception: font = ImageFont.load_default()
    cells = []
    for film, t, (x0, y0, x1, y1), what in SHEET:
        path, _ = film_path(film); a = None
        with av.open(path) as c:
            st = c.streams.video[0]; c.seek(int(max(0, t - 1.5) / st.time_base), stream=st, backward=True)
            for f in c.decode(st):
                if float(f.time) >= t - 1 / 60: a = f.to_ndarray(format="rgb24"); break
        a = np.clip(a[y0:y1, x0:x1].astype(np.float32) * 1.8, 0, 255).astype(np.uint8)
        im = Image.fromarray(a); k = 400 / im.size[0]; im = im.resize((400, int(im.size[1] * k)), Image.NEAREST)
        cell = Image.new("RGB", (400, 260)); cell.paste(im.crop((0, 0, 400, min(220, im.size[1]))), (0, 0)); d = ImageDraw.Draw(cell)
        d.rectangle([0, 220, 400, 260], fill=(0, 0, 0)); d.text((4, 222), f"{film}  {t:.2f} s", fill=(255, 255, 0), font=font)
        d.text((4, 240), what, fill=(255, 255, 255), font=font); cells.append(cell)
    S = Image.new("RGB", (400 * 4, 260 * 3))
    for i, c in enumerate(cells): S.paste(c, ((i % 4) * 400, (i // 4) * 260))
    out = os.path.join(os.path.dirname(os.path.dirname(HERE)), "docs", "zombie_2026-12-21.png"); S.save(out); print(out)


def selftest_calib():
    ok = abs(fit([(0, 0), (1, TILE * 3.5), (2, TILE * 7)]) - 3.5) < 1e-6 and stat([1, 2, 9], "x")["median"] == 2
    print("calib maths", "ok" if ok else "FAILED"); return ok


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "selftest": sys.exit(0 if (selftest() & selftest_calib()) else 1)
    if a[0] == "calib": calib(); sys.exit(0)
    if a[0] == "sheet": sheet(); sys.exit(0)
    opt = lambda k, d: float(a[a.index(k) + 1]) if k in a else d
    run(a[0], float(a[1]), float(a[2]), opt("--fps", 10.0), opt("--gain", 1.0), "--sheet" in a)
