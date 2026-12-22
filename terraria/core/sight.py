"""core/sight.py   Where my light ends, and how (21 Dec quiz: "west is not a dead end, your visual got problem").

    s = sight(picture)       -> {"W": {...}, "E": {...}, "U": {...}, "D": {...}, "floor": {"W": n, "E": n}, "water": [...]}
    lit_floor(s, way)        -> tiles of lit floor that way (my rule: a walk is never longer than this, from the last picture)
    water_in_view(s)         -> the nearest lit water surface {"way", "dx", "dy"} or None
    line(s)                  -> one line for `live.py look`
    sight.py test            the labels in sight_truth.json (by eye, 21 Dec looks), confusion table
    sight.py show PNG        the rays drawn on a brightened copy (scratch file) for checking by eye

Each way: "n" = tiles I see from my body before black (or the picture's edge), "end" = how the view ends:
    "edge"  lit up to the picture's edge: more beyond, unknown
    "dark"  the light fades or stops: UNKNOWN. Never "closed", never "dead end".
    "wall"  lit solid that ends the view (claimed only when sure, see WALL below; every doubt is "dark")
What the game draws (measured on the looks of 21 Dec, 1920 x 1080, a tile 16 px, my feet at y 560, my body's middle x 960):
unseen tiles are exactly black (0, 0, 0); the dimmest drawn tiles are 1-4 (raw), with red and yellow speckles ("the fringe") where the
light runs out, in air and in solid alike. Light in air fades over 10-40 tiles; into solid it also goes several tiles when the torch is
near (the pocket of 22:47:37). So the place where the light ends says NOTHING by itself about a wall.
WALL: claimed only when EVERY ray along my body ends with the light falling smoothly from a face >= WALL_FACE to black at a
mean ratio <= WALL_DECAY a tile (solid: .55-.65; air: .85-.9, measured on the 21 Dec looks). Score: `sight.py test`.
WATER: a liquid lit by a torch draws with blue far below red (b/r <= .28; air, dirt and stone .44-.46 on the same pictures) and a far
lake lit by nothing warm draws blue (b/r >= 1.3); a body of water is a region of such tiles at least WATER_W wide with a flat top.
Weak: sand, wood and copper are warm too (a flat-topped run of them reads as water); sky over water hides the top; untested by day.
"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FEET = 425.0 / 819                    # the line under my feet as a share of the height (units.FEET, scene.FEET)
SEEN = 2                              # a pixel with a channel this bright (raw 0-255) is drawn, not black
SEEN_SHARE = .4                       # a tile with this share of drawn pixels is seen
WALL_FACE = 8.0                       # raw mean (0-255) of the brightest of the last WALL_LAST tiles before black, for a "wall"
WALL_LAST = 6
WALL_DECAY = .75                      # mean light ratio per tile from that face to black, at most (solid .55-.65, air .85-.9: measured)
STEP_LO, STEP_HI = .3, 1.15           # every step of that fall: a smooth fall of light, not a cliff (my pointer, a thing in the way)
WATER_W = 4                           # tiles wide for a body of water
LO_BR, HI_BR = .33, 1.3
TRUTH = os.path.join(HERE, "sight_truth.json")
RUNS = os.path.join(HERE, "runs")


def _grid(a):
    """Per tile: share of drawn pixels, mean brightness, mean colour; tiles aligned on my body (col c = dx + C0, row r: k = R0 - r,
    k 1 = the row just over my feet, k 0 = just under them)."""
    a = np.asarray(a)[..., :3]
    H, W = a.shape[:2]; T = W / 120.0; cx = W / 2.0; fy = FEET * H
    x0 = cx - .5 * T - T * int((cx - .5 * T) // T); y0 = fy - T * int(fy // T)
    xs = np.round(np.arange(x0, W + .01, T)).astype(int); ys = np.round(np.arange(y0, H + .01, T)).astype(int)
    xs = xs[xs <= W]; ys = ys[ys <= H]
    # 22 Dec (film claude_65, the walk's ticks at .25-.32 s): sub.max(2) over a float copy of the whole picture took ~140 of sight's
    # ~145 ms. The same sums on the uint8 channels with an integer accumulator: equal results, about a tenth of the time.
    sub = a[ys[0]:ys[-1], xs[0]:xs[-1]]
    drawn = np.maximum(np.maximum(sub[..., 0], sub[..., 1]), sub[..., 2]) >= SEEN
    rx = xs[:-1] - xs[0]; ry = ys[:-1] - ys[0]
    n = np.outer(np.diff(ys), np.diff(xs)).astype(np.float32)
    def red(m): return np.add.reduceat(np.add.reduceat(m, ry, axis=0, dtype=np.int32), rx, axis=1).astype(np.float32)
    share = red(drawn) / n
    col = red(sub) / n[..., None]                                       # the three channels in one pass
    C0 = int(round((cx - xs[0]) / T - .5)); R0 = int(round((fy - ys[0]) / T)) - 1     # row R0 = k 1 (just over my feet)
    return share, col, C0, R0, (xs, ys, T)


def _hud(a, share, xs, ys):
    """Tiles under the bar, the minimap, the hearts and the breath row: never 'seen' (UI is drawn on black)."""
    H, W = np.asarray(a).shape[:2]; s = W / 1920.0
    m = np.zeros(share.shape, bool)
    for (x0, y0, x1, y1) in ((0, 0, 600, 150), (1600, 0, 1920, 370), (0, 1040, 600, 1080)):   # bar + item name + buff icons, minimap + hearts, fps line
        cx0 = np.searchsorted(xs, x0 * s, "right") - 1; cx1 = np.searchsorted(xs, x1 * s); cy0 = np.searchsorted(ys, y0 * s, "right") - 1; cy1 = np.searchsorted(ys, y1 * s)
        m[max(0, cy0):cy1, max(0, cx0):cx1] = True
    try:
        import water
        if water.under_water(a)[0]:                                   # the breath row over my head is UI on black
            cy0 = np.searchsorted(ys, 445 * s, "right") - 1; cy1 = np.searchsorted(ys, 475 * s)
            cx0 = np.searchsorted(xs, 830 * s, "right") - 1; cx1 = np.searchsorted(xs, 1100 * s)
            m[max(0, cy0):cy1, max(0, cx0):cx1] = True
    except Exception: pass
    return m


def _ray(lum, seen, cells, hud=None):
    """Walk the cells in order: (tiles seen, ran off the picture, brightness of the seen cells). UI tiles are passed over."""
    out = []
    for (r, c) in cells:
        if not (0 <= r < seen.shape[0] and 0 <= c < seen.shape[1]): return len(out), True, out
        if hud is not None and hud[r, c]: out.append(out[-1] if out else 0.0); continue
        if not seen[r, c]: return len(out), False, out
        out.append(float(lum[r, c]))
    return len(out), True, out


def _end(n, off, prof):
    """edge | wall | dark. wall: the light falls from a face >= WALL_FACE to black in the last WALL_LAST tiles, smoothly, at a mean
    ratio <= WALL_DECAY per tile: how light dies in solid. In air it dies at .85-.9 a tile, so a face that bright would need 19+ tiles."""
    if off: return "edge"
    if n < 3: return "dark"
    last = prof[-WALL_LAST:]; i = int(np.argmax(last)); seg = last[i:]
    if len(seg) < 3 or seg[0] < WALL_FACE: return "dark"
    if any(not (STEP_LO <= b / max(a, 1e-3) <= STEP_HI) for a, b in zip(seg, seg[1:])): return "dark"
    if (seg[-1] / seg[0]) ** (1.0 / (len(seg) - 1)) > WALL_DECAY: return "dark"
    return "wall"


def _join(rays):
    """One answer for a way from the rays along my body (3 rows sideways, 2 columns up and down): the longest ray's n; 'edge' when any
    ray leaves the picture; 'wall' only when EVERY ray ends in a wall (a wall must close my whole body); else 'dark'."""
    best = max(rays, key=lambda e: (e["end"] == "edge", e["n"]))
    end = "edge" if any(e["end"] == "edge" for e in rays) else "wall" if all(e["end"] == "wall" for e in rays) else "dark"
    return dict(best, end=end, rays=[(e["n"], e["end"]) for e in rays])


def sight(a):
    a = np.asarray(a)
    share, col, C0, R0, (xs, ys, T) = _grid(a)
    lum = col.mean(-1); hud = _hud(a, share, xs, ys); seen = (share >= SEEN_SHARE) & ~hud
    out = {}
    START = 2                                                          # my body covers dx -1..1
    for way, sgn in (("W", -1), ("E", 1)):
        rays = []
        for k in (1, 2, 3):
            r = R0 - (k - 1)
            n, off, prof = _ray(lum, seen, [(r, C0 + sgn * d) for d in range(START, 200)], hud)
            rays.append(dict(n=n + START - 1 if n else 0, end=_end(n, off, prof), row=k, prof=[round(p, 1) for p in prof[-6:]]))
        out[way] = _join(rays)
    for way, rows in (("U", [R0 - 3 - i for i in range(200)]), ("D", [R0 + 1 + i for i in range(200)])):
        rays = []
        for dc in (-1, 0):
            n, off, prof = _ray(lum, seen, [(r, C0 + dc) for r in rows], hud)
            rays.append(dict(n=n, end=_end(n, off, prof), col=dc, prof=[round(p, 1) for p in prof[-6:]]))
        out[way] = _join(rays)
    # lit floor: the tile under my feet's row seen, and the two rows over it seen, tile by tile from my body; water ends it
    wat = _water_cells(col, seen)
    bodies = _water_bodies(wat, C0, R0, seen)
    wet = set()                                                        # columns of a water body whose surface is within 3 rows of my feet
    for w in bodies:
        if abs(w["dy"]) <= 3: wet.update(range(w["c0"], w["c1"] + 1))
    floor = {}
    for way, sgn in (("W", -1), ("E", 1)):
        n = 0
        for d in range(START, 200):
            c = C0 + sgn * d
            if not (0 <= c < seen.shape[1]) or not (seen[R0 + 1, c] and seen[R0, c] and seen[R0 - 1, c]) or wat[R0 + 1, c] or wat[R0, c] or c in wet: break
            n += 1
        floor[way] = n + START - 1 if n else 0
    out["floor"] = floor
    out["water"] = bodies
    out["dark_share"] = round(float(1 - seen.mean()), 2)
    return out


def _water_cells(col, seen):
    r, g, b = col[..., 0], col[..., 1], col[..., 2]
    br = b / np.maximum(r, .3); gr = g / np.maximum(r, .3)
    warm = (br <= LO_BR) & (gr >= .6) & (gr <= .9) & (r >= .8)          # torch-lit water: blue far under red, green as in air (not grass, not the fringe)
    blue = (br >= 2.0) & (b >= 1.5 * g) & (col.mean(-1) <= 30)              # water lit by nothing warm: blue well over green (sky by day and night: b about g; grass: g over b)
    return seen & (col.mean(-1) >= 1.5) & (warm | blue)


def _water_bodies(wat, C0, R0, seen):
    """Regions of water tiles WATER_W wide or more whose top is flat (most columns start on the same row) and has non-water above it."""
    H, W = wat.shape; lab = -np.ones(wat.shape, int); out = []; k = 0
    for y in range(H):
        for x in range(W):
            if not wat[y, x] or lab[y, x] >= 0: continue
            st = [(y, x)]; lab[y, x] = k; cells = []
            while st:
                yy, xx = st.pop(); cells.append((yy, xx))
                for y2, x2 in ((yy + 1, xx), (yy - 1, xx), (yy, xx + 1), (yy, xx - 1)):
                    if 0 <= y2 < H and 0 <= x2 < W and wat[y2, x2] and lab[y2, x2] < 0: lab[y2, x2] = k; st.append((y2, x2))
            k += 1
            cs = sorted({c for _, c in cells})
            if len(cs) < WATER_W or min(yy for yy, _ in cells) == 0: continue          # the sky touches the picture's top; water does not
            tops = {c: min(yy for yy, cc in cells if cc == c) for c in cs}
            vals, cnt = np.unique(list(tops.values()), return_counts=True); top = int(vals[cnt.argmax()])
            flat = [c for c in cs if top <= tops[c] <= top + 1]          # a surface: most columns start on one row (one row of slack: tiles mix air and water)
            if len(flat) < WATER_W or len(flat) < .6 * len(cs): continue
            near = min(flat, key=lambda c: abs(c - C0)); dx = near - C0
            out.append(dict(way="E" if dx > 0 else "W" if dx < 0 else "here", dx=int(dx), dy=int(top - (R0 + 1)), w=len(cs), c0=int(min(cs)), c1=int(max(cs))))  # dy: rows of the top under my feet's row (+ = below)
    return sorted(out, key=lambda w: abs(w["dx"]) + abs(w["dy"]))


def lit_floor(s, way):
    return s["floor"]["W" if way in ("W", "west", "left", -1) else "E"]


def water_in_view(s):
    return s["water"][0] if s["water"] else None


def line(s):
    def one(w):
        e = s[w]; return f"{w} {e['n']} {e['end']}" + (" (unknown)" if e["end"] in ("dark", "edge") else "")
    wt = water_in_view(s)
    ws = (f" | water {wt['way']} at {abs(wt['dx'])}" + (f", {wt['dy']} down" if wt['dy'] > 0 else f", {-wt['dy']} up" if wt['dy'] < 0 else "")) if wt else ""
    return (f"sight: {one('W')} | {one('E')} | {one('U')} | {one('D')} | floor W {s['floor']['W']}, E {s['floor']['E']}{ws}  "
            f"(dark = where my light ends, NOT a wall; walk no further than the lit floor)")


def read_png(path):
    from PIL import Image
    return np.asarray(Image.open(path).convert("RGB"))


def show(path, out):
    """The rays and water on a brightened copy, for checking by eye."""
    from PIL import Image, ImageDraw
    a = read_png(path); s = sight(a)
    b = (np.clip((a / 255.0) ** .35 * 1.15, 0, 1) * 255).astype(np.uint8)
    im = Image.fromarray(b); d = ImageDraw.Draw(im); T = a.shape[1] / 120; cx = a.shape[1] / 2; fy = FEET * a.shape[0]
    col = {"edge": (0, 255, 0), "dark": (255, 160, 0), "wall": (255, 0, 0)}
    for w, (sx, sy) in (("W", (-1, 0)), ("E", (1, 0)), ("U", (0, -1)), ("D", (0, 1))):
        e = s[w]; y = fy - (e.get("row", 2) - .5) * T if w in "WE" else None
        if w in "WE": d.line([(cx, y), (cx + sx * (e["n"] + .5) * T, y)], fill=col[e["end"]], width=3)
        else:
            x = cx + (e["col"]) * T; y0 = fy - 3 * T if w == "U" else fy
            d.line([(x, y0), (x, y0 + sy * e["n"] * T)], fill=col[e["end"]], width=3)
    for w in s["water"]:
        x = cx + w["dx"] * T; y = fy + w["dy"] * T; d.rectangle([x - 6, y - 6, x + 6, y + 6], outline=(0, 128, 255), width=3)
    d.text((10, 1050), line(s)[:200], fill=(255, 255, 0))
    im.resize((1280, 720)).save(out); return s


def _table(cases, cache, say, name):
    kinds = ("edge", "dark", "wall"); tab = {(t, g): 0 for t in kinds for g in kinds}; wrong = []; dist = []
    for e in cases:
        p = os.path.join(RUNS, e["pic"]) if e.get("pic") else os.path.join(RUNS, f"20261221_{e['look']}_look.png")
        if p not in cache: cache[p] = sight(read_png(p))
        g = cache[p][e["way"]]; tab[(e["end"], g["end"])] += 1
        if g["end"] != e["end"]: wrong.append((e["look"], e["way"], e["end"], g["end"], g["n"]))
        if e.get("n") is not None: dist.append(abs(g["n"] - e["n"]))
    say(f"{name}: {len(cases)} cases by eye; rows = truth, columns = reader")
    say("          " + " ".join(f"{k:>6s}" for k in kinds))
    for t in kinds: say(f"   {t:6s} " + " ".join(f"{tab[(t, g)]:6d}" for g in kinds))
    costly = tab[("dark", "wall")] + tab[("edge", "wall")]
    say(f"  costly (wall where it is dark or open): {costly}; safe misses (dark/edge where it is a wall): {tab[('wall', 'dark')] + tab[('wall', 'edge')]}")
    if dist: say(f"  tiles seen vs by eye: median off {np.median(dist):.0f}, within 3 tiles {sum(d <= 3 for d in dist)}/{len(dist)}")
    for w in wrong: say("   wrong", *w)
    return tab, costly


def test(say=print):
    """Confusion tables of `end` against the labels by eye in sight_truth.json: 'cases' (the looks the rules were set on) and
    'holdout' (film frames labelled after the rules were set). Ends with ALL OK when nothing costly happened on either."""
    tr = json.load(open(TRUTH, encoding="utf-8")); cache = {}
    _, c1 = _table(tr["cases"], cache, say, "looks (rules set on these)")
    _, c2 = _table(tr.get("holdout", []), cache, say, "held out (film frames)")
    wl = tr.get("water", {}); wbad = 0
    if wl:
        tp = fn = fp = tn = 0
        for look, want in wl.items():
            p = os.path.join(RUNS, f"20261221_{look}_look.png"); s = cache.get(p) or sight(read_png(p)); got = bool(s["water"])
            tp += got and want; fn += want and not got; fp += got and not want; tn += (not got) and (not want)
            if got != want: say(f"   water wrong {look}: by eye {want}, reader {s['water'][:2]}")
        say(f"water: {len(wl)} looks; shown {tp + fn} (found {tp}, missed {fn}); none shown {fp + tn} (false {fp}, right {tn})"); wbad = fp
    say("ALL OK (no wall where it is dark or open)" if c1 + c2 == 0 else f"COSTLY ERRORS: {c1 + c2}")
    return c1 + c2


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test": test()
    elif len(sys.argv) > 2 and sys.argv[1] == "show": s = show(sys.argv[2], sys.argv[3]); print(line(s))
    else:
        for p in sys.argv[1:]: print(os.path.basename(p), line(sight(read_png(p))))
