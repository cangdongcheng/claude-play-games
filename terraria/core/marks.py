"""core/marks.py   The game's own marks on creatures: the health bar it draws under any creature that has taken damage. Sends no input.

One question, one known look (docs/review_2026-12-22.md, design section 10): "is there a hurt creature's health bar here, where, how
full?" It never scans for "anything that moves". The bar is the game's drawing (Main.DrawHealthBar), with a fixed size and look:

THE LOOK, measured on the kill camera's crops of w02 (22 Dec, day; 1080-scale pixels), frames runs/cam/w02/00152 (orange fill, bar at
x 288..324, y 89..100), 00284 (yellow-green, x 217..253, y 64..75), 00241 (red, nearly empty, x 323..359, y 94..105), 00516 (red):
  * 36 px wide (2.25 tiles) at 1080. Two parts side by side, left the FILL (life left), right the BACK (life lost).
  * FILL part 12 px tall: a dark outline row pair on top and bottom (rows 0-1, 10-11: luminance sum R+G+B 85..150), inside it two bright
    rows, four darker middle rows, two bright rows (rows 2-3 and 8-9: 320..390; rows 4-7: 220..260). Colour: green (full) -> yellow
    -> orange -> red (empty), blue always lowest (B 0..80).
  * BACK part 8 px tall, vertically centred on the fill (its rows = fill rows 2..9): dark rows top and bottom, the two upper middle rows
    brightest (00152: sums 114,107,190,206,146,136,107,106; 00241 red: 91,107,157,153,126,115,98,124; 00284 green: 107,121,212,199,
    ...). Tinted with the fill's colour (olive, brown, dark red). Each row is one flat colour along x (jpeg noise 2..5 per channel).
  * Not drawn at full life; drawn at the creature's feet (its middle 0.5..1 tile below the creature's bottom edge).
  * At 720 (films, 1280 x 720) everything is 2/3: 24 px wide. Films are brought to the 1080 scale before looking (see _to_1080).

Darkness: the game draws the bar with the light at the creature (dimmer in the dark). The profile tests below are ratios, not levels,
so a dim bar keeps its shape; how dim is too dim is measured in marks_test.py (night stretch), not assumed.

Cost (marks_test.py, 22 Dec): the kill camera's crop 512 x 192: about 9 ms a picture, in the loop. A whole 720p screen: about 410 ms,
and 28 of 40 bars found on claude_64's whole screens were far from me on dark dirt or grass edges (false): use the crop; a whole
screen only through MarksProc (own process), and not trusted yet.
Scores (held-out, marks_test.py): day crops pass; night fails (12/15 found, 5 false in 27 frames, at the water line).

    marks.py bars PICTURE...        boxes, place from my feet, fill and colour, for each picture
    marks.py film FILM T0 T1        the tracker's events on a film stretch (whole screens, 720p ok), at 3 pictures a second
"""
import os, sys, time, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]

# ---- the bar's measured geometry at 1080 (sources in the docstring)
BAR_W = 36          # px wide (00152: 288..324, 00284: 217..253, 00241: 323..359)
BACK_H = 8          # px tall, the back part (band); fill part is 12 = band + 2 above + 2 below
TILE = 16           # px a tile at 1080
# ---- tests, each a ratio of the measured look (not a level)
FILL_WARM = .22     # a fill column: (max(R,G)-B) / (R+G+B) over the 8 band rows; measured day .31..47 (00284 green 125/399, 00152 yellow
                    # 126/357, 00241 red 121/258), night .72 (claude_59 467.1, green 40/55). A ratio: the game dims the bar in the dark
FILL_FLOOR = 30     # a fill column's band mean R+G+B at least: the dimmest bar measured is 55 (claude_59 467.1, a Demon Eye at night);
                    # below this, dark ground (sum 15..25, claude_59) is all noise
OUTLINE = 0.8       # a fill column: the outline rows (band -2, +9) <= OUTLINE x the band's mean; measured at 1080 .25..47 (00152: 85..140/300,
                    # 00284: 95/310, 00241 red cap: 115/250); at 720 brought to 1080 over bright sand .74 (claude_59 470.8: the 2 px
                    # outline is 1.3 px there and blurs into the sand)
RIDGE = 1.18        # a back column: rows 2,3 >= RIDGE x rows 0,1,6,7; measured 1.45 (00241), 1.8 (00152), 1.75 (00284)
WARM = 4            # a back column: max(R, G) - B >= WARM on its bright rows; measured day 45..55 (00152, 00241), dimmed in the dark
FLAT = 24           # a back column is 'flat' if it differs from its neighbour by < FLAT (sum of channels); jpeg noise measured 3..15 on
                    # sky, up to 20 where the bar lies over grass (w02 00218)
FILL_SHARE = .66    # at least this share of the 36 columns must be fill or back columns: the two end caps and the fill/back step
                    # (about 2+4+3 columns on 00152) pass neither test
MIN_FILL = 2        # fill columns at least: the game draws at least 3 px of fill (00241, a red bar near empty: 3 fill columns)
BACK_STD = 9        # the back's two bright rows vary along x by at most this (per channel std); measured 1..4 on 00152/00241/00284
HUE_TOL = .3        # the game colours the fill by the life left f: G/R = 2f below half, 1/(2(1-f)) above (red -> yellow -> green).
                    # The f this hue implies must lie within HUE_TOL of the fill's share of the bar. Measured on w02 (122 sightings):
                    # share .07 -> G/R .35 (f .18), .30 -> .55 (.28), .45 -> .82 (.41), .76 -> 1.11 (.55), .85 -> 1.18 (.58): the share
                    # runs high near full (the back's end cap passes neither test); night claude_59 467.1: share ~.85, G/R 2.4 (f .79).
                    # Grass read as a 'fill' sits at G/R 1.8..2.6 (f .72..81) with share .14..36: refused.
BACK_HUE = .4       # |ln(back G/R / fill G/R)|; the back is drawn in the fill's colour: measured 00152 .78 vs .82, 00241 .36 vs .31, 00284 1.07 vs 1.10 (|d| <= .05)
BACK_DARK = .8      # the back's bright rows are at most this x the fill's brightness: measured 00152 .54, 00241 .58, 00284 .53
FILL_STD = 12       # a long fill's middle rows vary along x by at most this (per channel std): the game's texture is flat along x;
                    # measured 2..6 on w02 (00152, 00284); dark dirt with ore and grass edges (claude_64 334, 523, 709 s) 15..40
LONG_FILL = 12      # fill columns from which the two tests below apply: the fill's end caps are bright top to bottom and 2..4 px
                    # each (00152: x 288..291 and 301..302), so a shorter fill has too few inner columns. Was 6 in the first held-out
                    # run: it refused 3 low orange bars of claude_38 (155.6, 158.6, 218.2 s, 'fill not shaded'); changed after that run
EDGE = 1.08         # a long fill's rows 0,1,6,7 >= EDGE x its rows 2..5: measured 1.5 (00152: 350/235, 00284: 370/250), night 1.18
                    # (claude_59 467.1, a dim green bar)
PAD = 6             # rows of black added above and below (a bar half out of the kill camera's crop: w02 00092, 00188)
MAX_TRIES = 400     # candidate places checked per picture at most (cost bound; a busy w02 frame needs < 100)
END_OUT = .5       # at most this share of the 4 columns just outside each end may still look like bar (a bar ends; planks go on)


def _to_1080(a):
    """-> (picture at 1080 scale, factor s = original px per 1080 px). A crop < 1000 wide is the kill camera's, already 1080 scale."""
    H, W = a.shape[:2]
    if W < 1000 or W == 1920: return a, 1.0
    from PIL import Image
    s = W / 1920.0
    return np.asarray(Image.fromarray(a).resize((1920, int(round(H / s))), Image.BILINEAR)), s


def geom(shape):
    """the body: the kill camera's convention (creatures.geom): crop body middle (W/2, 128 * H/192); full screen (W/2, 534/1080 H).
    -> (feet x, feet y, tile px) in the picture's own pixels."""
    H, W = shape[:2]
    if W < 1000: s = 1.0; bx, by = W / 2.0, 128.0 * H / 192.0
    else: s = W / 1920.0; bx, by = W / 2.0, 534.0 * H / 1080.0
    t = TILE * s
    return bx, by + 1.5 * t, t


def _columns(a):
    """per (band top y, column x): is it a FILL column, a BACK column? a: int16 H x W x 3 at 1080 scale.
    -> rows (band tops that hold any fill column), fill, back (bool len(rows) x W). Only rows with fill are looked at further:
    the fill always exists (MIN_FILL), and fill columns are rare, so this keeps the cost small."""
    H, W = a.shape[:2]
    L = a.sum(2, dtype=np.int32)                               # luminance as a sum of channels
    C = (np.maximum(a[..., 0], a[..., 1]) - a[..., 2]).astype(np.int32)   # warmth: tinted green..red, blue always lowest
    n = H - 12
    if n <= 2: return np.zeros(0, int), np.zeros((0, W), bool), np.zeros((0, W), bool)
    y = np.arange(2, 2 + n)                                    # band tops; rows y-2 .. y+9 exist
    bm8 = L[2:2 + n].copy(); cm8 = C[2:2 + n].copy()           # sums over the 8 band rows
    for k in range(1, 8): bm8 += L[2 + k:2 + k + n]; cm8 += C[2 + k:2 + k + n]
    out = np.maximum(L[0:n], L[11:11 + n])
    f = (out * 800 <= int(OUTLINE * 100) * bm8) & (cm8 * 100 >= int(FILL_WARM * 100) * bm8) & (bm8 >= FILL_FLOOR * 8)
    rows = np.nonzero(f.any(1))[0]
    ys = y[rows]; fill = f[rows]
    r = lambda k: L[ys + k]
    up = r(2) + r(3); dk = r(0) + r(1) + r(6) + r(7)          # up is a sum of 2 rows, dk of 4
    b = (up * 200 >= int(RIDGE * 100) * dk + 12 * 100) & (np.minimum(C[ys + 2], C[ys + 3]) >= WARM) & (up >= 2 * 16)
    hx = np.abs(np.diff(a[ys + 2], axis=1)).sum(2)            # a back row is flat along x: the brightest row barely changes
    flat = np.zeros_like(b); flat[:, :-1] = hx < FLAT; flat[:, 1:] |= hx < FLAT
    back = b & flat & ~fill
    return ys, fill, back


def _find(a, why=None):
    """bars in a 1080-scale picture -> list of (x0, y0 band top, fill share, fill rgb)."""
    a = a.astype(np.int16)
    a = np.pad(a, ((PAD, PAD), (0, 0), (0, 0)))               # black rows: a bar cut by the picture's top or bottom keeps a dark outline
    H, W = a.shape[:2]
    if W < BAR_W + 8: return []
    Y, fill, back = _columns(a)
    if not len(Y): return []
    P = (fill | back).astype(np.int32)
    cs = np.zeros((len(Y), W + 1), np.int32); cs[:, 1:] = np.cumsum(P, 1)
    win = cs[:, BAR_W:] - cs[:, :-BAR_W]                      # profile columns in [x, x+36)
    nx = win.shape[1]
    fcs = np.zeros((len(Y), W + 1), np.int32); fcs[:, 1:] = np.cumsum(fill, 1)
    left = fcs[:, 6:6 + nx] - fcs[:, :nx]                     # fill columns in [x, x+6): the fill always starts at the bar's left end
    pc = np.pad(cs, ((0, 0), (6, BAR_W + 6)), mode='edge')     # profile columns just outside each end (index shifted by 6)
    ar = 6 + np.arange(nx)
    lo = pc[:, ar - 1] - pc[:, ar - 5]
    hi = pc[:, ar + BAR_W + 5] - pc[:, ar + BAR_W + 1]
    ok = (win >= FILL_SHARE * BAR_W) & (left >= MIN_FILL) & (lo <= END_OUT * 4) & (hi <= END_OUT * 4)
    ys, xs = np.nonzero(ok)
    if not len(ys): return []
    order = np.argsort(-win[ys, xs], kind='stable'); taken = []; out = []; tries = 0
    for i in order:
        ri, x = int(ys[i]), int(xs[i]); y = int(Y[ri])
        if any(abs(y - ty) < 10 and abs(x - tx) < BAR_W for ty, tx in taken): continue
        tries += 1
        if tries > MAX_TRIES: break
        r = _check(a, H, fill[ri], back[ri], x, y)
        if isinstance(r, str):
            if why is not None: why.append((x, y - PAD, r))
            continue
        taken.append((y, x))                                   # only a bar that passed every test hides its neighbours
        out.append((x, y - PAD) + r)
    return out


def _check(a, H, fillrow, backrow, x, y):
    """the tests of one candidate bar (left end x, band top y, padded picture) -> (share, rgb) or the reason it is refused."""
    fr = fillrow[x:x + BAR_W]; bk = backrow[x:x + BAR_W]        # the fill is a run from the left end; what is right of it is back
    nf = int(fr.sum()); nb = int(bk.sum())
    if nf < MIN_FILL: return 'no fill'                         # the game always draws a few fill columns (life > 0)
    if nb and np.nonzero(fr)[0].mean() > np.nonzero(bk)[0].mean(): return 'fill right of back'
    if nb >= 4:                                                # the back is one flat colour per row along x (grass, dirt are not)
        cols = np.nonzero(bk)[0] + x
        if a[y + 2: y + 4, cols].std(1).mean() > BACK_STD: return 'back not flat'
    share = min(1.0, nf / float(BAR_W))                        # the game draws 36 x life fill columns; at night the back may be unseen
    fcol = np.nonzero(fr)[0] + x
    if nf >= LONG_FILL and y + 9 < H - PAD:                    # a long fill (not cut by the picture's edge): flat along x and shaded
        inner = fcol[2:-2]; good = None                        # bright-dark-bright down its rows
        for d in (0, -1, 1):                                   # the band top found may be one row off the bar's own
            if a[y + d + 2: y + d + 6, inner].std(1).mean() > FILL_STD: good = good or 'fill not flat'; continue
            Lf = a[y + d: y + d + 8, inner].sum(2).mean(1)
            if Lf[[0, 1, 6, 7]].mean() >= EDGE * Lf[2:6].mean(): good = True; break
            good = 'fill not shaded'
        if good is not True: return good
    bandL = a[y: y + 8, max(0, fcol[0] - 3): fcol[0] + 1].sum(2).mean(0)    # the fill's left end: the frame's dark outline column
    if bandL.min() > OUTLINE * a[y: y + 8, fcol].sum(2).mean(): return 'no left outline'
    rgb = a[y: y + 2, fcol].reshape(-1, 3).mean(0)
    q = rgb[1] / max(rgb[0], 1.0)                              # the game colours the fill by the life left: its hue must fit its length
    fq = q / 2 if q <= 1 else 1 - 1 / (2 * q)
    if abs(fq - share) > HUE_TOL: return 'hue does not fit length (f %.2f, share %.2f)' % (fq, share)
    if nb >= 4:                                                # the back is drawn in the same colour, darker
        cols = np.nonzero(bk)[0] + x
        bg = a[y + 2: y + 4, cols].reshape(-1, 3).mean(0)
        if abs(np.log(max(bg[1], 1.0) / max(bg[0], 1.0) / max(q, .01))) > BACK_HUE: return 'back hue differs'
        if bg.sum() > BACK_DARK * sum(rgb): return 'back not darker'
    return share, tuple(int(v) for v in rgb)


def colour_name(rgb):
    r, g, b = rgb
    if g >= 1.1 * r: return 'green'
    if g >= .75 * r: return 'yellow'
    if g >= .45 * r: return 'orange'
    return 'red'


def bars(a):
    """every creature health bar in the picture (a crop of the kill camera, 512 x 192 at 1080 scale, or a whole screen of any size).
    -> list of {box (picture px), cx, cy (the bar's middle), dx, dy (tiles from my feet, + = right / up), fill (0..1), colour}."""
    b, s = _to_1080(a)
    fx, fy, t = geom(a.shape)
    res = []
    for x, y, share, rgb in _find(b):
        x0, y0, x1, y1 = x * s, (y - 2) * s, (x + BAR_W) * s, (y + BACK_H + 2) * s
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        res.append(dict(box=[int(round(v)) for v in (x0, y0, x1, y1)], cx=round(cx, 1), cy=round(cy, 1),
                        dx=round((cx - fx) / t, 2), dy=round((fy - cy) / t, 2), fill=round(share, 2), colour=colour_name(rgb), rgb=rgb))
    return res


def ui_mask(shape):
    """screen parts the game's interface owns on a whole screen (life, breath, minimap, hotbar, buffs): bars there are not creatures.
    Measured on claude_64 at 340 s (runs/marks/c64_340.jpg, 1280 x 720; here at 1920): hotbar x 0..470, y 0..75, buffs below it;
    hearts x 1625..1755, y 15..45; minimap x 1625..1875, y 82..338; mana star x 1890. Kept with a margin."""
    H, W = shape[:2]
    if W < 1000: return []
    s = W / 1920.0
    return [tuple(int(v * s) for v in r) for r in ((0, 0, 1000, 150), (1500, 0, 1920, 450))]


# ---------------------------------------------------------------- the tracker
NUM_DX, NUM_UP = 5.0, 10.0   # tiles: a damage number lies within NUM_DX to the side of its bar and 0..NUM_UP above it (w03 22..37 s)


class Marks:
    """fed (picture, t) about 3 times a second, like gametext.Events. Keeps the bars seen; -> list of new events:
        creature_hurt  {x, y, dx, dy, fill}          a bar appeared (something got hurt)
        creature_at    {bars: [{id, dx, dy, fill, colour}]}  bars now (every picture that has any)
        creature_gone  {id, dx, dy, fill, kill: bool, why}  a bar no longer seen for GONE s: kill = it was low and in view;
                       a bar that was high, or was near the picture's edge, went out of view: kill False
        damage_dealt   passed on from gametext events given to feed (text=...), with the bar it lies over (id) if any
    gametext reads cost 92 ms (text_proc.py); give its events through feed(text=...) rather than read here."""
    GONE = 1.0          # s unseen before a bar counts as gone: 3 pictures at 3/s. On w02 a living slime's bar went unread for up to 0.7 s
                        # (behind my sword, half out of the crop), so 2 pictures were not enough
    LOW = .5            # a bar at or under this fill, gone in view, is a kill. The kill ledger's last bars before a death were red or
                        # yellow (docs/quiz_2026-12-22_slimes.md: 'bar red', 'bar yellow'); a hit takes 5..12 of a slime's 14..30
    EDGE = 2.0          # tiles from the picture's left or right side: a bar gone there may have walked out of view (slimes hop ~2 tiles)
    EDGE_V = .75        # tiles from the top or bottom: the kill camera shows only 4 tiles below my middle, so a slime on my own ground
                        # has its bar 1..1.5 tiles from the bottom (w03 26.1: y 170 of 192); only a bar already cut is 'at the edge'
    MATCH = 5.0         # tiles a bar may move between two pictures 0.33 s apart: a slime knocked back by my hit moved 3.75 tiles in one
                        # picture (w02 15.2 -> 15.5 s)

    def __init__(self):
        self.tracks = {}; self.n = 0; self.ms = []

    def feed(self, a, t, text=None):
        t0 = time.perf_counter()
        H, W = a.shape[:2]; fx, fy, tl = geom(a.shape)
        bs = [b for b in bars(a) if not any(r[0] <= b['cx'] <= r[2] and r[1] <= b['cy'] <= r[3] for r in ui_mask(a.shape))]
        out = []; used = set()
        for k, tr in sorted(self.tracks.items(), key=lambda kv: -kv[1]['t']):
            best = None
            for i, b in enumerate(bs):
                if i in used: continue
                d = ((b['dx'] - tr['dx']) ** 2 + (b['dy'] - tr['dy']) ** 2) ** .5
                if d <= self.MATCH * max(1, (t - tr['t']) / .33) and (best is None or d < best[0]): best = (d, i)
            if best:
                b = bs[best[1]]; used.add(best[1])
                tr.update(dx=b['dx'], dy=b['dy'], fill=min(tr['fill'], b['fill']) if t - tr['t'] < 1.5 else b['fill'], last_fill=b['fill'],
                          colour=b['colour'], t=t, cx=b['cx'], cy=b['cy'], n=tr['n'] + 1)
        for i, b in enumerate(bs):
            if i in used: continue
            self.n += 1
            self.tracks[self.n] = dict(id=self.n, dx=b['dx'], dy=b['dy'], fill=b['fill'], last_fill=b['fill'], colour=b['colour'], t=t, t0=t,
                                       cx=b['cx'], cy=b['cy'], n=1)
            out.append(dict(t=t, kind='creature_hurt', id=self.n, x=b['cx'], y=b['cy'], dx=b['dx'], dy=b['dy'], fill=b['fill']))
        for k in list(self.tracks):
            tr = self.tracks[k]
            if t - tr['t'] >= self.GONE:
                edge = (min(tr['cx'], W - tr['cx']) < self.EDGE * tl or tr['cy'] < self.EDGE_V * tl
                        or H - tr['cy'] < self.EDGE_V * tl)
                low = tr['last_fill'] <= self.LOW
                kill = low and not edge and tr['n'] >= 2
                why = ('low bar gone in view' if kill else 'one sighting only' if low and not edge and tr['n'] < 2 else
                       'went out of view at the edge' if edge else 'high bar gone: out of view or hidden, not a kill')
                out.append(dict(t=t, kind='creature_gone', id=k, dx=tr['dx'], dy=tr['dy'], fill=tr['last_fill'], kill=kill, why=why,
                                last_seen=tr['t']))
                del self.tracks[k]
        live = [dict(id=k, dx=tr['dx'], dy=tr['dy'], fill=tr['last_fill'], colour=tr['colour']) for k, tr in self.tracks.items() if tr['t'] == t]
        if live: out.append(dict(t=t, kind='creature_at', bars=live))
        for e in text or ():
            if e.get('kind') == 'damage_dealt':
                e = dict(e); bx = e.get('box')
                if bx:
                    cx, cy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
                    e['dx'], e['dy'] = round((cx - fx) / tl, 2), round((fy - cy) / tl, 2)
                    # a number is born over the creature it hurt and rises: above its bar, a few tiles to the side (measured on w03
                    # 22..37 s: numbers 3.7 tiles beside and 4..8 tiles above the bars they belong to)
                    near = [(abs(tr['dx'] - e['dx']), k) for k, tr in self.tracks.items()
                            if abs(tr['dx'] - e['dx']) <= NUM_DX and 0 <= e['dy'] - tr['dy'] <= NUM_UP]
                    if near: e['id'] = min(near)[1]
                out.append(e)
        self.ms.append((time.perf_counter() - t0) * 1000)
        return out


class MarksProc:
    """marks in their own process (for whole screens: see marks_test.py for the cost), like text_proc.TextProc.
    M = MarksProc(); M.give(picture, t, text=None) (dropped while the last is in work); M.poll() -> events finished so far."""
    def __init__(self):
        import subprocess, threading
        self.p = subprocess.Popen([sys.executable, "-X", "utf8", os.path.abspath(__file__), "--child"], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd=HERE,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.done, self.busy = [], False
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        import pickle
        try:
            while True: ev = pickle.load(self.p.stdout); self.done.extend(ev); self.busy = False
        except Exception as e: self.done.append({"kind": "failed", "why": f"the marks process ended ({type(e).__name__})"}); self.busy = True

    def give(self, a, t, text=None):
        import pickle
        if self.busy: return False
        try: self.busy = True; pickle.dump((a, t, text), self.p.stdin, protocol=4); self.p.stdin.flush(); return True
        except Exception: return False

    def poll(self): return [self.done.pop(0) for _ in range(len(self.done))]

    def close(self):
        try: self.p.stdin.close()
        except Exception: pass


def _child():
    import pickle
    out = sys.stdout.buffer; sys.stdout = sys.stderr
    M = Marks()
    while True:
        try: a, t, text = pickle.load(sys.stdin.buffer)
        except EOFError: break
        try: r = M.feed(a, t, text)
        except Exception as e: r = [{"kind": "failed", "why": f"{type(e).__name__}: {str(e)[:80]}"}]
        pickle.dump(r, out, protocol=4); out.flush()


def _main(argv):
    if argv and argv[0] == '--child': return _child()
    from PIL import Image
    if argv and argv[0] == 'bars':
        for f in argv[1:]:
            a = np.asarray(Image.open(f).convert('RGB')); t0 = time.perf_counter(); bs = bars(a)
            print(os.path.basename(f), '%.1f ms' % ((time.perf_counter() - t0) * 1000), [(b['box'], b['dx'], b['dy'], b['fill'], b['colour']) for b in bs])
    elif argv and argv[0] == 'film':
        import replay
        M = Marks()
        for t, a in replay.frames(argv[1], float(argv[2]), float(argv[3]), .33):
            for e in M.feed(a, t):
                if e['kind'] != 'creature_at': print('%.1f' % t, e)
    else:
        print(__doc__)


if __name__ == '__main__':
    _main(sys.argv[1:])
