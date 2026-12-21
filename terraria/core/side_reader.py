"""core/side_reader.py   Which side is the fight on? Read from three things the GAME draws, not from creature pictures.

    side_reader.read(frame, tile=None)  -> {"side": "east"|"west"|"on me"|"none", "tiles": float|None, "kind": str|None,
                                            "hit_me": bool, "marks": [mark, ...]}
        frame: H x W x 3 uint8 RGB of the whole client view (a film frame 1280 x 720, a 1456 x 819 grab, a 1920 x 1080 grab).
        tile:  pixels a tile; default W / 120 (the game at zoom 1: 16 px a tile at 1920 wide, 10.67 at 1280).
        mark:  {"kind": "orange"|"red"|"bar", "east": tiles (+ = east of me), "up": tiles (+ = above me), "w": tiles, "h": tiles}
    side_reader.py selftest      the saved cases in runs/side_reader_cases/ (cases.json: what each should say)
    side_reader.py time          ms a call on a film frame and on a 1920 x 1080 frame

I am always at the middle of the view. The three marks (measured on films claude_53-60, 21 Dec; film pixels, 1280 wide):
 (b) ORANGE damage numbers = my hits on a creature. Blob mean about (185-215, 115-140, 55-75): green/red .60-.66, blue/green
     .45-.55. Drawn full bright (no darkness), with a black outline; a digit about 0.8 tile high. Born at the struck creature,
     then rise 2-4 tiles and fade in about 1 s. Their side = the creature's side AT THE MOMENT OF MY HIT, not now.
 (a) RED damage numbers = damage to a friendly body: mean about (180-200, 50-60, 55-65), blue about equal to green. Over ME
     they say THAT I was hit, never from which side (they are born over my head and stay in world place while knockback moves
     me). A town person hurt also shows red (the Guide, claude_53 746 s). Crits ((255,100,30)-like) are NOT read: they look
     like torch-flame edges. Red sets only hit_me (red mark |east| < 1.5, 1.2-7 tiles up); never side.
 (c) LIFE BARS under a hurt creature: a strip up to ~1.6 tiles wide, 2-3 film px of flat fill (green > half life, yellow, red)
     inside an outline, blue near zero, about 1-1.5 tiles under the creature's middle. Bars are DIMMED by darkness (max channel
     40-70 in a dark pit at night). A creature nobody has hit has none.
Output: the nearest orange or bar mark (by |east| + |up|/2) decides side and tiles (east distance; "on me" under ON_ME tiles).

Look-alikes on film and how they are refused: daylight dirt (180,130,93) is copper-orange (refused by hue: .72/.72); wood and
sand (175,128,57) (hue); torch flames (a yellow-white core in the box); copper pick-up text "94 Copper" (hue: it is paler; NOT
proven in general); the smart cursor's yellow box (posts at both ends, fill under it); grass tops (blue in them); dull olive
ground (a yellow strip must be bright); my own red hair/shirt (BODY box); the HUD band at the top (TOP, never read).

Score on film (docs/side_reader_2026-12-21.md, truth by eye on 27 hits of 21 Dec, 15 with a clear east/west attacker):
 majority side over the 1 s before the hit: tuned set 7 right / 1 wrong of 8; held-out set 6 / 1 of 7 (held-out NOT clean:
 two of its frames were looked at while tuning colours). Strict (last 0.5 s, nearest mark within 4 tiles): 5/0 (+1 tie, 2
 none) and 6/0 (1 none). Frame by frame in the 1 s before: 57 right / 4 wrong of 125 frames; held-out 48 / 15 of 105.
 Quiet daylight walking (claude_56 1860.7-1921, 840 frames): side said in 9 frames (all far: 7-27 tiles; grass strips),
 hit_me in 20 frames (pink cactus flowers and my own head above the BODY box). About 45 ms a call at 1280 x 720, 90 ms
 at 1920 x 1080 (one core, numpy only).

Weak:
 - It reads marks of a fight that already started: nothing before my first hit on a creature (or its first hit on someone).
 - Numbers drift and live ~1 s, so the nearest mark is often an OLD one; a second creature on the other side is missed.
 - Red numbers give no side at all; my crits are not read.
 - Bars of creatures far away, grass and plant strips in daylight and dark red-brown dirt at night pass as bars.
 - Tested only on films 53-60 of one character in one world (forest, desert edge, a night pit); never on a live grab.
No game input, no window: a pure function on pixels."""
import json, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = os.path.join(HERE, "runs", "side_reader_cases")

TOP = .14            # share of the view at the top never read (HUD: hotbar, hearts, buffs)
REACH = 30.0         # tiles: marks farther than this are ignored
ON_ME = 0.6          # tiles east/west under which a mark is "on me"
MAX_TEXT_W = 3.2     # tiles: a damage number is at most this wide (3 digits ~ 1.8; crits ~ 2.5)
TEXT_H = (.35, 1.6)  # tiles: a number's height
BAR_W = (.3, 3.6)    # tiles: the fill of one bar is up to 1.6 wide and shrinks with the creature's life; two side by side
BAR_H = (0, .7)      # tiles: the fill is 2-3 film pixels high; with its outline rows (daylight) about 6 px = .56 tile
DARK_RING = .12      # share of dark pixels (max channel < 60) round a number: its black outline
FLAT = 20           # a bar's fill row is one flat colour: neighbours differ by at most this (sum of channels)
BODY = (1.0, -1.6, 1.4)   # tiles: |east| < 1.0 and up in (-1.6, 1.4) is my own body (red hair, red shirt, flat clothes)
BAR_MIN = 35         # max(R, G) of a bar pixel at least this (bars are dimmed at night)


def _masks(f):
    """Pixel masks of the three marks. Only candidate pixels are tested in full (speed: most of a frame is ruled out by one
    comparison on bytes)."""
    H, W = f.shape[:2]
    R, G, B = f[..., 0], f[..., 1], f[..., 2]
    orange = np.zeros((H, W), bool); red = np.zeros((H, W), bool); bar = np.zeros((H, W), bool); hue = np.zeros((H, W), bool)
    # damage numbers are drawn at full brightness: hue ratios measured on film (blob means, 21 Dec)
    ys, xs = np.nonzero((R >= 160) & (G < 200) & (B < 200))           # white clouds, sun, text: out at once
    if len(ys):
        r, g, b = (c[ys, xs].astype(np.int32) for c in (R, G, B))
        o = (g * 100 >= 52 * r) & (g * 100 <= 75 * r) & (b * 100 >= 28 * g) & (b * 100 <= 75 * g)
        d = (g * 100 <= 42 * r) & (b * 100 >= 75 * g) & (b * 100 <= 160 * g + 100)
        orange[ys[o], xs[o]] = True; red[ys[d], xs[d]] = True
    # a life bar: green (life > half), yellow to red (less); dimmed by the dark, never with blue; dull olive-brown ground is
    # refused by asking a yellow-orange strip to be bright; its fill rows are one flat colour
    mx = np.maximum(R, G)
    ys, xs = np.nonzero((mx >= BAR_MIN) & (B <= (mx >> 2)))
    if len(ys):
        r, g, b = (c[ys, xs].astype(np.int32) for c in (R, G, B)); m = np.maximum(r, g)
        k = (b * 100 <= 15 * m) & ((g * 2 >= r * 3) | (r * 2 >= g * 5) | (m >= 90))
        k &= xs < W - 1
        ys, xs = ys[k], xs[k]; hue[ys, xs] = True
        nb = f[ys, xs + 1].astype(np.int32) - f[ys, xs].astype(np.int32)
        k = np.abs(nb).sum(axis=1) <= FLAT
        bar[ys[k], xs[k]] = True
    return orange, red, bar, hue, mx


def _hue_ok(kind, px):
    r, g, b = px.mean(axis=0)
    if kind == "orange": return .56 <= g / r <= .685 and .36 <= b / max(g, 1) <= .62     # daylight dirt (180,130,93) is .72/.72
    return g / r <= .38 and .85 <= b / max(g, 1) <= 1.45


def _blobs(m, cs, gap):
    """Groups of mask pixels: cells of cs x cs pixels with >= 2 pixels, joined when within `gap` cells. -> [(x0,y0,x1,y1,n)] px."""
    H, W = m.shape; h, w = H // cs, W // cs
    c = m[:h * cs, :w * cs].reshape(h, cs, w, cs).sum(axis=(1, 3))
    ys, xs = np.nonzero(c >= min(2, cs * cs))
    if len(ys) == 0 or len(ys) > 3000: return []
    cells = set(zip(ys.tolist(), xs.tolist())); out = []
    while cells:
        st = [cells.pop()]; grp = [st[0]]
        while st:
            y, x = st.pop()
            for dy in range(-1, 2):
                for dx in range(-gap, gap + 1):
                    k = (y + dy, x + dx)
                    if k in cells: cells.remove(k); st.append(k); grp.append(k)
        gy = [p[0] for p in grp]; gx = [p[1] for p in grp]
        out.append((min(gx) * cs, min(gy) * cs, (max(gx) + 1) * cs, (max(gy) + 1) * cs, int(sum(c[p] for p in grp))))
    return out


def _strips(m, minlen):
    """Flat strips: runs of >= minlen pixels in a row, joined with runs on the next row that overlap most of them.
    -> [(x0, y0, x1, y1, n)]"""
    H, W = m.shape
    p = np.zeros((H, W + 2), np.int8); p[:, 1:-1] = m
    d = np.diff(p, axis=1); ys, xs = np.nonzero(d == 1); ye, xe = np.nonzero(d == -1)
    keep = (xe - xs) >= minlen; ys, xs, xe = ys[keep], xs[keep], xe[keep]
    if len(ys) > 4000: return []
    groups = []; open_ = []                                  # [x0, x1, y0, y1, n, last_row]
    for y, a, b in zip(ys.tolist(), xs.tolist(), xe.tolist()):
        hit = None
        for g in open_:
            if g[5] == y - 1 and min(b, g[1]) - max(a, g[0]) >= .6 * min(b - a, g[1] - g[0]): hit = g; break
        if hit: hit[0] = min(hit[0], a); hit[1] = max(hit[1], b); hit[3] = y + 1; hit[4] += b - a; hit[5] = y
        else: g = [a, b, y, y + 1, b - a, y]; open_.append(g); groups.append(g)
        open_ = [g for g in open_ if g[5] >= y - 1]
    return [(g[0], g[2], g[1], g[3], g[4]) for g in groups]


def marks(frame, tile=None):
    H, W = frame.shape[:2]; tile = tile or W / 120.0
    y0 = int(TOP * H); f = frame[y0:, :, :3]
    cx, cy = W / 2.0, H / 2.0 - y0
    orange, red, bar, hue, mx = _masks(f)
    cs = max(2, int(round(tile / 4))); out = []
    for kind, m in (("orange", orange), ("red", red)):
        for x0, ya, x1, yb, n in _blobs(m, cs, gap=max(1, int(round(.45 * tile / cs)))):
            w, h = (x1 - x0) / tile, (yb - ya) / tile
            if not (TEXT_H[0] <= h <= TEXT_H[1] and .2 <= w <= MAX_TEXT_W): continue
            if n < .04 * tile * tile: continue                          # a speck (a spark, a single pixel line)
            if not _hue_ok(kind, f[ya:yb, x0:x1][m[ya:yb, x0:x1]].astype(float)): continue
            box = f[max(0, ya - 2):yb + 2, max(0, x0 - 2):x1 + 2]
            if ((box[..., 0] >= 235) & (box[..., 1] >= 225)).sum() >= 3: continue     # a torch flame: yellow-white core
            if (mx[max(0, ya - 2):yb + 2, max(0, x0 - 2):x1 + 2] < 60).mean() < DARK_RING: continue   # numbers have a black outline
            out.append({"kind": kind, "east": round(((x0 + x1) / 2 - cx) / tile, 1), "up": round((cy - (ya + yb) / 2) / tile, 1),
                        "w": round(w, 1), "h": round(h, 1)})
    for x0, ya, x1, yb, n in _strips(bar, max(4, int(round(.5 * tile)))):
        w, h = (x1 - x0) / tile, (yb - ya) / tile
        if not (BAR_W[0] <= w <= BAR_W[1] and h <= BAR_H[1] and yb - ya >= 2): continue
        p = int(round(.6 * tile)); q = max(2, int(round(.25 * tile)))   # clear a little above and below: a strip, not a patch
        above = hue[max(0, ya - p):max(0, ya - q), x0:x1]; below = hue[yb + q:yb + p, x0:x1]
        if (above.size and above.mean() > .2) or (below.size and below.mean() > .2): continue
        v, g = int(round(.9 * tile)), int(round(.3 * tile)); posts = 0    # the smart cursor's square: posts down/up at both ends
        for xa in (x0, x1 - 2):
            cols = slice(max(0, xa - 1), xa + 3)
            run = hue[max(0, ya - v):max(0, ya - g), cols].any(axis=1).sum() + hue[yb + g:yb + v, cols].any(axis=1).sum()
            posts += run >= .3 * tile
        if posts == 2: continue
        out.append({"kind": "bar", "east": round(((x0 + x1) / 2 - cx) / tile, 1), "up": round((cy - (ya + yb) / 2) / tile + 1.2, 1),
                    "w": round(w, 1), "h": round(h, 1)})
    def body(m):
        up = m["up"] - (1.2 if m["kind"] == "bar" else 0)
        return abs(m["east"]) < BODY[0] and BODY[1] < up < BODY[2]
    return [m for m in out if (m["east"] ** 2 + m["up"] ** 2) ** .5 <= REACH and not body(m)]


def read(frame, tile=None):
    ms = marks(frame, tile)
    hit_me = any(m["kind"] == "red" and abs(m["east"]) < 1.5 and 1.2 <= m["up"] <= 7 for m in ms)   # over my head, not my red hair
    foe = [m for m in ms if m["kind"] in ("orange", "bar")]
    # my own body box: a bar right under my feet is the creature standing in me; keep it ("on me")
    if not foe: return {"side": "none", "tiles": None, "kind": None, "hit_me": hit_me, "marks": ms}
    n = min(foe, key=lambda m: abs(m["east"]) + .5 * abs(m["up"]))
    side = "on me" if abs(n["east"]) < ON_ME else ("east" if n["east"] > 0 else "west")
    return {"side": side, "tiles": abs(n["east"]), "kind": n["kind"], "hit_me": hit_me, "marks": ms}


# ------------------------------------------------------------------ cases and timing
def _load_case(p):
    if p.endswith(".npy"): return np.load(p)
    from PIL import Image
    return np.asarray(Image.open(p).convert("RGB"))


def selftest():
    spec = json.load(open(os.path.join(CASES, "cases.json"), encoding="utf8")); bad = 0
    for c in spec:
        a = _load_case(os.path.join(CASES, c["file"]))
        if c.get("scale"):
            from PIL import Image
            a = np.asarray(Image.fromarray(a).resize((int(a.shape[1] * c["scale"]), int(a.shape[0] * c["scale"])), Image.NEAREST))
        r = read(a, c.get("tile"))
        ok = r["side"] == c["side"] and (c.get("kind") is None or r["kind"] == c["kind"]) and \
             (c.get("hit_me") is None or r["hit_me"] == c["hit_me"])
        bad += not ok
        print(("ok  " if ok else "BAD ") + f'{c["file"]:28s} want {c["side"]:6s}/{c.get("kind")}  got {r["side"]:6s}/{r["kind"]} '
              f'tiles {r["tiles"]} hit_me {r["hit_me"]}   ({c.get("why", "")})')
    print(f"{len(spec) - bad} of {len(spec)} cases"); return bad == 0


def timing():
    rng = np.random.default_rng(1)
    for W, H in ((1280, 720), (1920, 1080)):
        files = [c for c in os.listdir(CASES) if c.endswith(".png")] if os.path.isdir(CASES) else []
        a = None
        if files:
            from PIL import Image
            a = np.asarray(Image.open(os.path.join(CASES, files[0])).convert("RGB").resize((W, H), Image.NEAREST))
        if a is None: a = (rng.random((H, W, 3)) * 60).astype(np.uint8)
        read(a); t = time.perf_counter(); k = 20
        for _ in range(k): read(a)
        print(f"{W} x {H}: {(time.perf_counter() - t) / k * 1000:.1f} ms a call")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "selftest"
    if cmd == "selftest": sys.exit(0 if selftest() else 1)
    if cmd == "time": timing()
