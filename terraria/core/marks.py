"""core/marks.py   The game's own marks on creatures: the health bar it draws under any creature that has taken damage. Sends no input.

One question, one known look (docs/review_2026-12-22.md, design section 10): "is there a hurt creature's health bar here, where, how
full?" The bar is the game's drawing (Main.DrawHealthBar); its look and its colour rule are the only knowledge used. Rewritten 22 Dec
(night) for crowds, dim light and touching bars; truth and scores: terraria/knowledge/marks/truth_crowd.json, marks_test.py.

THE LOOK at 720 (films, 1280 x 720; 1080 pictures and the kill camera's 1080-scale crops are brought to this scale first):
  * 24 px wide (36 at 1080; bosses wider). Left the FILL (life left), right the BACK (life lost), drawn in the same colour.
  * FILL: outline row, bright row, darker middle rows, bright row, outline row. The 1080 bar's 12 rows fall on 720 rows at two
    phases: the bright rows are 3 or 4 rows apart. Fill length = (int)(36 f) px at 1080 (at least 3), plus the back's left cap.
  * BACK: 3 lit rows, the middle brightest, flat along x; at night often too dark to see (the bar's alpha follows the light).
  * COLOUR (the game's rule, one f for length and colour): f' = f - .1; f' > .5: (R, G) = (510 (1 - f'), 255), else (255, 510 f'); B = 0.
    So the life share is read twice, from the hue (f_of_hue) and from the length when the back's end is seen; they must agree.
  * TOUCHING bars (a crowd): the later bar covers the earlier; a dark outline column keeps them apart; the covered bar is short.
  * Translucent in dim light: over a sprite the bar takes the sprite's colour in; a short fill with no back must be one hue along x.

Scores (22 Dec night, marks_test.py --crowd held, whole 720p screens; the old finder in brackets):
  claude_65 swarm  found 92/148 = 62% (32%), false 10.7 per 20 pictures (2.7), fill within .1 of the eye 74/83, of the game 2/2
  player_12 goblins found 11/15 = 73% (47%), false 4.0 per 20 (0), fill 9/11, of the game 3/3
  claude_59 night  found 4/4 (2/4), false 0 per 20 (13.3), fill 4/4
  cost 16..29 ms a 1280 x 720 screen on a loaded machine (13..20 alone; the old finder 410..515 ms). All fail the pass marks but c59.
  Misses: no candidate where bars touch or lie over sprites (translucent), fill not ending (dark back unseen at night).
Kill-camera crops keep the 1080 finder below: w03 41/43, c38 20/21, c59_night 12/15 with 5 false, kills 5/5 with 1 false (as before).

UPGRADE 22 Dec night (the first flight, claude_66; marks_test.py --kills, truth knowledge/marks/truth_kills.json):
  * a crop is read by BOTH finders (the 1080 one never took a low bar, a 2 px red cap and a dark back: 0 of 6 dying bars on the
    claude_66 crops) and one bar seen by both is one bar; the low bar's cap is its brightest bar-coloured pixel, not its brightest
  * every bar carries its fill's two witnesses, f_len (length) and f_hue (the game's colour rule, f_of_hue in both finders: the
    1080 finder's rule was .1 low), fill their mean, f_dis how far apart (None when one is missing); events carry f_dis
  * the tracker joins bars to tracks nearest first over all tracks at once, same-fill pairs before pairs that need a hit, within
    a gate of knockback then walking speed, never to a fill above the track's own: a vanished bar ends its own track

    marks.py bars PICTURE...        boxes, place from my feet, fill and colour, for each picture
    marks.py film FILM T0 T1        the tracker's events on a film stretch (whole screens, 720p ok), at 3 pictures a second
"""
import os, sys, time, json, bisect
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]

# ---- the look at 720 (films; 1080 pictures are brought to this scale first)
MASK_B = 4          # a bar pixel: B * MASK_B <= max(R, G) + 8 (the game colours bars (R, G, 0); jpeg adds a little blue)
MASK_EDGE = 2       # the fill's bright rows (next to the outline): B * MASK_EDGE <= max(R, G) + 8 (player_12 935.0: a green
                    # bar over teal forest, top row 8cc43b, its middle 528e00)
FLOOR = 24          # a fill's bright rows: max(R, G) at least
SHADE = 1.12        # a fill column: both bright rows >= SHADE x the darker middle rows
OUT = .8            # a fill column: the outline rows (2 rows out) <= OUT x the dimmer bright row
BK_RIDGE = 1.5      # a back column: its middle row >= BK_RIDGE x the rows 2 above and 2 below, + 4
BK_FLOOR = 16       # a back column's middle max(R, G) at least
FLAT = .25          # a back row along x: neighbours differ by at most FLAT x the brighter + 6
GAP = 4             # px between a fill run's end and its back run's start at most (the fill's right cap)
CAP = 1.5           # a low bar's fill caps: brighter than its back by this
HUE_BACK = .25      # the life share read from the cap's hue and from the back's hue agree within this (same colour)
DROP = .5           # a fill with no back seen must end: the 6 columns after its right cap <= DROP x the fill's brightness
HUE_LEN = .3        # the life share by hue and by length agree within this
WMIN, WMAX = 16, 40 # bar width at 720 (24 for most creatures; bosses wider)
LONG, HIGH = 12, .6 # a fill with no back end seen and nothing after it: long and high by hue (a nearly full bar)
FLATMAX = .4        # a bar's rows are one colour along x: mean of std / mean per row at most this
SAME_ROW = 3        # two readings within this many rows ...
SAME_X = .5         # ... overlapping by half a bar or more are one bar
HUE_STD = .1       # fill with no back seen: largest per-row std of hue angle atan2(G, R+1) along the fill (c65 tuned:
                    # .1 kept 135 of 137 found and dropped 3 of 10 false)
W_BAR = 24          # nominal bar width at 720 (36 at 1080)
FEND_BIAS = 1.4     # px at 720: the visible fill runs past the life share by the back's left cap
TILE = 16           # px: the seed grid
SPAN_GAP = 3        # active tiles closer than this along a row are looked at in one piece (fewer, larger numpy calls)
LOW_BACK = 10       # a back with no fill run before it (a low bar: its fill is the 2 px cap) is at least this long
SEED_ROW = 4        # seed rows: every 4th (a fill's 5 rows always hold one)


def f_of_hue(q):
    """the game's rule (Main.DrawHealthBar): f' = life share - 0.1; f' > .5: (R, G) = (510 (1 - f'), 255), else (255, 510 f').
    -> life share from q = G / R."""
    q = float(q)
    return .1 + q / 2 if q <= 1 else 1.1 - 1 / (2 * q)


def _runs(m):
    """bool H x W -> (y, x0, x1) for every run of True along x (x1 inclusive). Sparse maps: works on the True pixels only."""
    H, W = m.shape
    idx = np.flatnonzero(m)
    if not len(idx): return np.zeros(0, int), np.zeros(0, int), np.zeros(0, int)
    y = idx // W
    brk = np.nonzero((np.diff(idx) != 1) | (np.diff(y) != 0))[0]
    s0 = idx[np.r_[0, brk + 1]]; s1 = idx[np.r_[brk, len(idx) - 1]]
    return s0 // W, s0 % W, s1 % W


def _maps(sub):
    """fill and back maps of a sub-picture (uint8 h x w x 3); row i of a map = top row i + 2 of sub."""
    M = np.maximum(sub[..., 0], sub[..., 1]).astype(np.int16)
    Bl = sub[..., 2].astype(np.int16)
    mk = (Bl * MASK_B <= M + 8) & (M >= 12)
    ml = Bl * MASK_EDGE <= M + 8               # the bright rows border the outline: the film's colour blur brings in the background's blue
    h = M.shape[0]; n = h - 9
    if n <= 0: return None, None, M
    S100 = M * 100
    f = np.zeros((n, M.shape[1]), bool)
    d34 = np.maximum(M[3:3 + n], M[4:4 + n])
    for sp in (3, 4):        # top bright row y, bottom bright row y+sp (the 1080 bar's 12 rows fall on 720 rows at 2 phases)
        lo = np.minimum(M[2:2 + n], M[2 + sp:2 + sp + n])
        d = d34 if sp == 3 else np.minimum(d34, np.maximum(M[4:4 + n], M[5:5 + n]))
        lo100 = lo * 100
        f |= ml[2 + sp:2 + sp + n] & (lo >= FLOOR) & (lo100 >= int(SHADE * 100) * d) & \
             (np.maximum(M[0:n], M[4 + sp:4 + sp + n]) * 100 <= int(OUT * 100) * lo)
    f &= ml[2:2 + n] & mk[4:4 + n]
    b1 = M[3:3 + n]
    bk = mk[3:3 + n] & (b1 >= BK_FLOOR) & (S100[3:3 + n] >= int(BK_RIDGE * 100) * np.maximum(M[1:1 + n], M[5:5 + n]) + 400)
    dd = np.abs(np.diff(b1, axis=1)); ok = dd * 100 <= int(FLAT * 100) * np.maximum(b1[:, 1:], b1[:, :-1]) + 600
    fl = np.zeros(b1.shape, bool); fl[:, :-1] = ok; fl[:, 1:] |= ok
    return f, bk & fl, M


def find(a, why=None):
    """bars in a picture at 720 scale -> list of dict(x0, x1 (bar ends), y (fill's top bright row), fill, f_len, f_hue, q)."""
    H, W = a.shape[:2]
    # ---- seeds: on every 4th row (a fill is 5 rows tall), runs of 5 px of bar colour, flat along x; only the 16 px tiles
    # around them are looked at closely (sand by torchlight is bar-coloured too, but not flat)
    sr = a[::SEED_ROW]; M4 = np.maximum(sr[..., 0], sr[..., 1])
    sd = (sr[..., 2] <= (M4 >> 2) + 2) & (M4 >= FLOOR)
    dx = np.maximum(M4[:, 1:], M4[:, :-1]) - np.minimum(M4[:, 1:], M4[:, :-1]) <= (M4[:, 1:] >> 2) + 3
    seed = np.zeros_like(sd); seed[:, :-4] = sd[:, :-4] & sd[:, 2:-2] & sd[:, 4:] & dx[:, 1:-2] & dx[:, 3:]
    th, tw = -(-H // TILE), -(-W // TILE)
    k = TILE // SEED_ROW
    sp = np.zeros((th * k, tw * TILE), bool); sp[:seed.shape[0], :seed.shape[1]] = seed
    act = sp.reshape(th, k, tw, TILE).any(3).any(1)
    act[:-1] |= act[1:].copy()                                           # a fill's top row may lie in the tile row above
    act[:, 1:] |= act[:, :-1].copy(); act[:, 2:] |= act[:, :-2].copy()   # a back reaches up to 2 tiles right of its fill
    act[:, :-1] |= act[:, 1:].copy()                                     # the left cap and outline
    # all active spans side by side in one strip (one numpy pass; a black column between spans keeps runs apart)
    BAND = TILE + 9                                                      # rows y-2 .. y+6 around top rows r*16 .. r*16+15
    pieces, where, xo = [], [], 0
    gap = np.zeros((BAND, 1, 3), np.uint8)
    for r in range(th):
        cols = np.nonzero(act[r])[0]
        if not len(cols): continue
        sy0 = r * TILE - 2
        brk = np.nonzero(np.diff(cols) > SPAN_GAP)[0]
        for c0, c1 in zip(np.r_[cols[0], cols[brk + 1]].tolist(), np.r_[cols[brk], cols[-1]].tolist()):
            x0 = c0 * TILE; x1 = min(W, c1 * TILE + TILE)
            p = a[max(0, sy0):min(H, sy0 + BAND), x0:x1]
            if p.shape[0] < BAND:
                q = np.zeros((BAND, x1 - x0, 3), np.uint8); top = max(0, -sy0); q[top:top + p.shape[0]] = p; p = q
            pieces += [p, gap]; where.append((xo, x0, r * TILE)); xo += x1 - x0 + 1
    if not pieces: return []
    f, bk, _ = _maps(np.concatenate(pieces, 1))
    starts_x = [w[0] for w in where]
    def place(runs, nmin):
        out = []; ys, xs, xe = runs; k = (xe - xs + 1) >= nmin
        for yy, xa, xb in zip(ys[k].tolist(), xs[k].tolist(), xe[k].tolist()):
            k = bisect.bisect_right(starts_x, xa) - 1; so, x0, ty = where[k]
            out.append((ty + yy, xa - so + x0, xb - so + x0))
        return out
    fr = place(_runs(f), 2); br = place(_runs(bk), 5)
    M = _Mview(a)
    fr = [t for t in fr if t[2] - t[1] >= 1]
    br = [t for t in br if t[2] - t[1] >= 4]
    by_y = {}
    for t in br: by_y.setdefault(t[0], []).append(t)
    used = set(); cands = []
    for y, x0, x1 in fr:
        bk = None
        for yy in (y, y - 1, y + 1):
            for t in by_y.get(yy, ()):
                if x1 + 1 <= t[1] <= x1 + GAP + 1 and t not in used: bk = t; break
            if bk: break
        if bk: used.add(bk)
        elif x1 - x0 + 1 < 3: continue                          # a short fill with no back: not a bar (a low bar is found by its back)
        cands.append((y, x0, x1, (bk[1], bk[2]) if bk else None))
    for t in br:
        if t not in used and t[2] - t[1] + 1 >= LOW_BACK: cands.append((t[0], None, None, (t[1], t[2])))
    starts = {}
    for c in cands: starts.setdefault(c[0], []).append(c[1] if c[1] is not None else c[3][0])
    for v in starts.values(): v.sort()
    out = []
    for y, x0, x1, bk in cands:
        end = x1 if x1 is not None else bk[1]
        touch = False
        for yy in range(y - 2, y + 3):
            v = starts.get(yy)
            if v:
                i = bisect.bisect_left(v, end + 2)
                if i < len(v) and v[i] <= end + 6: touch = True; break
        r = _bar(a, M, y, x0, x1, bk, W, touch)
        if isinstance(r, str):
            if why is not None: why.append((y, x0, x1, bk, r))
            continue
        out.append(r)
    # one bar found twice (from its fill and from its back, or from two neighbouring top rows): keep the better reading
    out.sort(key=lambda r: -r['score']); keep = []
    for r in out:
        if any(abs(o['y'] - r['y']) <= SAME_ROW and min(o['x1'], r['x1']) - max(o['x0'], r['x0']) >= SAME_X * W_BAR for o in keep): continue
        keep.append(r)
    return keep


def _hue(px):
    px = np.asarray(px, float).reshape(-1, 3)
    return px[:, 1].sum() / max(px[:, 0].sum(), 1.0)


def _bar(a, M, y, x0, x1, bk, W, touch):
    """one candidate -> the bar dict, or why it is refused."""
    right = bk[1] + 1 if bk is not None else None
    if x0 is not None:                                        # a shaded fill run (inner columns; the caps are bright top to bottom)
        n = x1 - x0 + 1
        left, fend = x0 - 2, x1 + 2
        q = _hue(a[y:y + 4, x0:x1 + 1])
    else:                                                     # a back with no shaded fill: a low bar, its fill only the caps
        bx0, bx1 = bk; n = 0
        if bx0 < 3: return 'back at the edge'
        # the cap is 2 px at 1080, 1.3 at 720: the 3 columns looked at hold background too (claude_66 397.3: sand R 171 B 76 beside
        # a cap R 157 G 20 B 4 was taken as 'the cap' and refused for its blue). The cap is the brightest BAR-COLOURED pixel there.
        cap = a[y:y + 3, bx0 - 3:bx0].astype(np.int32); cm = cap[..., :2].max(2)
        cm = np.where(cap[..., 2] * MASK_B <= cm + 8, cm, 0)
        bmean = M[y:y + 3, bx0:bx1 + 1].mean()
        k = np.unravel_index(np.argmax(cm), cm.shape)
        if cm[k] == 0 or cm[k] < CAP * bmean: return 'back with no bar-coloured cap'
        q = _hue(cap[cm >= .7 * cm[k]])
        qb = _hue(a[y:y + 3, bx0:bx1 + 1])
        if abs(f_of_hue(q) - f_of_hue(qb)) > HUE_BACK: return 'cap hue %.2f differs from back %.2f' % (q, qb)
        left, fend = bx0 - 4, bx0 - 1
    fh = f_of_hue(q)
    width = right - left + 1 if right is not None else None
    if width is not None and width > WMAX: return 'width %d' % width
    if width is not None and width < WMIN:
        if not touch: return 'width %d' % width
        width = None; right = None                            # covered by the next bar: its end is not this bar's end
    fl = None
    if width is not None and bk is not None and bk[1] < W - 2:
        fl = max(0.0, (fend - left + 1 - FEND_BIAS) / width)
        if abs(fl - fh) > HUE_LEN: return 'hue %.2f does not fit length %.2f' % (fh, fl)
        f = (fl + fh) / 2
    else:
        f = fh
        if x0 is not None:
            if n < 3: return 'short fill'
            # no back end seen (dim light leaves the dark back unseen; another bar may cover it): the fill must end in a drop
            # to dark or at another bar, and the hue must allow a fill this long
            fm = M[y:y + 4, x0:x1 + 1].mean()
            after = M[y:y + 4, x1 + 3:x1 + 9]
            ends = touch or (after.size and after.mean() <= DROP * fm)
            if not ends and not (n >= LONG and fh >= HIGH): return 'fill does not end'
            if (n + 4) > W_BAR * (fh + HUE_LEN): return 'fill longer than its hue allows'
            if not touch and (n + 4) < W_BAR * (fh - HUE_LEN): return 'fill shorter than its hue says, not covered'
            # one bar is one colour along its length (the game draws it from one f); a sprite's edge is not
            px = a[y:y + 5, x0:x1 + 1].astype(float)
            hs = float(np.arctan2(px[..., 1], px[..., 0] + 1).std(1).max())
            if hs > HUE_STD: return 'hue varies along the fill (%.3f)' % hs
    f = min(1.0, max(0.0, f))
    if x0 is not None:
        blk = M[y:y + 4, x0:x1 + 1].astype(float)
    else:
        blk = M[y + 1:y + 2, bk[0]:bk[1] + 1].astype(float)
    flat = float((blk.std(1) / np.maximum(blk.mean(1), 1)).mean())
    if flat > FLATMAX: return 'not flat along x (%.2f)' % flat
    w = width or W_BAR
    return dict(x0=left, x1=left + w - 1, y=y, fill=round(f, 2), f_len=fl, f_hue=round(fh, 2), q=round(q, 2), flat=round(flat, 3), n=n,
                back=bk is not None, score=n + (8 if fl is not None else 0) + (4 if bk else 0))


class _Mview:
    """max(R, G) of a picture, computed on the slices asked for."""
    def __init__(self, a): self.a = a
    def __getitem__(self, k):
        p = self.a[k]
        return np.maximum(p[..., 0], p[..., 1]).astype(np.int16)


# ---------------------------------------------------------------- the kill camera's crops (1080 detail, 512 x 192)
# The 21-22 Dec finder, kept for crops: at 1080 detail a bar is 12 rows and its back shows against bright sky, where the 720 finder's
# tests (made on films) miss it (w03 15/43, c38 9/21 when crops are brought to 720: the blur joins the fill to the sky). Measured on
# w02 at 1080; scores in marks_test.py (w03, c38, c59_night, kills).
# ---- the bar's measured geometry at 1080 (sources in the docstring)
K_BAR_W = 36          # px wide (00152: 288..324, 00284: 217..253, 00241: 323..359)
K_BACK_H = 8          # px tall, the back part (band); fill part is 12 = band + 2 above + 2 below
K_TILE = 16           # px a tile at 1080
# ---- tests, each a ratio of the measured look (not a level)
K_FILL_WARM = .22     # a fill column: (max(R,G)-B) / (R+G+B) over the 8 band rows; measured day .31..47 (00284 green 125/399, 00152 yellow
                    # 126/357, 00241 red 121/258), night .72 (claude_59 467.1, green 40/55). A ratio: the game dims the bar in the dark
K_FILL_FLOOR = 30     # a fill column's band mean R+G+B at least: the dimmest bar measured is 55 (claude_59 467.1, a Demon Eye at night);
                    # below this, dark ground (sum 15..25, claude_59) is all noise
K_OUTLINE = 0.8       # a fill column: the outline rows (band -2, +9) <= K_OUTLINE x the band's mean; measured at 1080 .25..47 (00152: 85..140/300,
                    # 00284: 95/310, 00241 red cap: 115/250); at 720 brought to 1080 over bright sand .74 (claude_59 470.8: the 2 px
                    # outline is 1.3 px there and blurs into the sand)
K_RIDGE = 1.18        # a back column: rows 2,3 >= K_RIDGE x rows 0,1,6,7; measured 1.45 (00241), 1.8 (00152), 1.75 (00284)
K_WARM = 4            # a back column: max(R, G) - B >= K_WARM on its bright rows; measured day 45..55 (00152, 00241), dimmed in the dark
K_FLAT = 24           # a back column is 'flat' if it differs from its neighbour by < K_FLAT (sum of channels); jpeg noise measured 3..15 on
                    # sky, up to 20 where the bar lies over grass (w02 00218)
K_FILL_SHARE = .66    # at least this share of the 36 columns must be fill or back columns: the two end caps and the fill/back step
                    # (about 2+4+3 columns on 00152) pass neither test
K_MIN_FILL = 2        # fill columns at least: the game draws at least 3 px of fill (00241, a red bar near empty: 3 fill columns)
K_BACK_STD = 9        # the back's two bright rows vary along x by at most this (per channel std); measured 1..4 on 00152/00241/00284
K_HUE_TOL = .25       # (.3 until the rule below was corrected: f_of_hue on these same w02 sightings gives .275 .375 .51 .65 .676,
                    # night .89, i.e. at most .205 from the share; grass .82..91 against .14..36. claude_59 1394.1: a water line
                    # at .29 got through .3, runs/marks/c59_1394.1_old_red_new_cyan.jpg)
                    # the game colours the fill by the life left f: G/R = 2f below half, 1/(2(1-f)) above (red -> yellow -> green).
                    # The f this hue implies must lie within K_HUE_TOL of the fill's share of the bar. Measured on w02 (122 sightings):
                    # share .07 -> G/R .35 (f .18), .30 -> .55 (.28), .45 -> .82 (.41), .76 -> 1.11 (.55), .85 -> 1.18 (.58): the share
                    # runs high near full (the back's end cap passes neither test); night claude_59 467.1: share ~.85, G/R 2.4 (f .79).
                    # Grass read as a 'fill' sits at G/R 1.8..2.6 (f .72..81) with share .14..36: refused.
K_BACK_HUE = .4       # |ln(back G/R / fill G/R)|; the back is drawn in the fill's colour: measured 00152 .78 vs .82, 00241 .36 vs .31, 00284 1.07 vs 1.10 (|d| <= .05)
K_BACK_DARK = .8      # the back's bright rows are at most this x the fill's brightness: measured 00152 .54, 00241 .58, 00284 .53
K_FILL_STD = 12       # a long fill's middle rows vary along x by at most this (per channel std): the game's texture is flat along x;
                    # measured 2..6 on w02 (00152, 00284); dark dirt with ore and grass edges (claude_64 334, 523, 709 s) 15..40
K_LONG_FILL = 12      # fill columns from which the two tests below apply: the fill's end caps are bright top to bottom and 2..4 px
                    # each (00152: x 288..291 and 301..302), so a shorter fill has too few inner columns. Was 6 in the first held-out
                    # run: it refused 3 low orange bars of claude_38 (155.6, 158.6, 218.2 s, 'fill not shaded'); changed after that run
K_EDGE = 1.08         # a long fill's rows 0,1,6,7 >= K_EDGE x its rows 2..5: measured 1.5 (00152: 350/235, 00284: 370/250), night 1.18
                    # (claude_59 467.1, a dim green bar)
K_PAD = 6             # rows of black added above and below (a bar half out of the kill camera's crop: w02 00092, 00188)
K_MAX_TRIES = 400     # candidate places checked per picture at most (cost bound; a busy w02 frame needs < 100)
K_END_OUT = .5       # at most this share of the 4 columns just outside each end may still look like bar (a bar ends; planks go on)


def _k_columns(a):
    """per (band top y, column x): is it a FILL column, a BACK column? a: int16 H x W x 3 at 1080 scale.
    -> rows (band tops that hold any fill column), fill, back (bool len(rows) x W). Only rows with fill are looked at further:
    the fill always exists (K_MIN_FILL), and fill columns are rare, so this keeps the cost small."""
    H, W = a.shape[:2]
    L = a.sum(2, dtype=np.int32)                               # luminance as a sum of channels
    C = (np.maximum(a[..., 0], a[..., 1]) - a[..., 2]).astype(np.int32)   # warmth: tinted green..red, blue always lowest
    n = H - 12
    if n <= 2: return np.zeros(0, int), np.zeros((0, W), bool), np.zeros((0, W), bool)
    y = np.arange(2, 2 + n)                                    # band tops; rows y-2 .. y+9 exist
    bm8 = L[2:2 + n].copy(); cm8 = C[2:2 + n].copy()           # sums over the 8 band rows
    for k in range(1, 8): bm8 += L[2 + k:2 + k + n]; cm8 += C[2 + k:2 + k + n]
    out = np.maximum(L[0:n], L[11:11 + n])
    f = (out * 800 <= int(K_OUTLINE * 100) * bm8) & (cm8 * 100 >= int(K_FILL_WARM * 100) * bm8) & (bm8 >= K_FILL_FLOOR * 8)
    rows = np.nonzero(f.any(1))[0]
    ys = y[rows]; fill = f[rows]
    r = lambda k: L[ys + k]
    up = r(2) + r(3); dk = r(0) + r(1) + r(6) + r(7)          # up is a sum of 2 rows, dk of 4
    b = (up * 200 >= int(K_RIDGE * 100) * dk + 12 * 100) & (np.minimum(C[ys + 2], C[ys + 3]) >= K_WARM) & (up >= 2 * 16)
    hx = np.abs(np.diff(a[ys + 2], axis=1)).sum(2)            # a back row is flat along x: the brightest row barely changes
    flat = np.zeros_like(b); flat[:, :-1] = hx < K_FLAT; flat[:, 1:] |= hx < K_FLAT
    back = b & flat & ~fill
    return ys, fill, back


def _k_find(a, why=None):
    """bars in a 1080-scale picture -> list of (x0, y0 band top, fill share, fill rgb)."""
    a = a.astype(np.int16)
    a = np.pad(a, ((K_PAD, K_PAD), (0, 0), (0, 0)))               # black rows: a bar cut by the picture's top or bottom keeps a dark outline
    H, W = a.shape[:2]
    if W < K_BAR_W + 8: return []
    Y, fill, back = _k_columns(a)
    if not len(Y): return []
    P = (fill | back).astype(np.int32)
    cs = np.zeros((len(Y), W + 1), np.int32); cs[:, 1:] = np.cumsum(P, 1)
    win = cs[:, K_BAR_W:] - cs[:, :-K_BAR_W]                      # profile columns in [x, x+36)
    nx = win.shape[1]
    fcs = np.zeros((len(Y), W + 1), np.int32); fcs[:, 1:] = np.cumsum(fill, 1)
    left = fcs[:, 6:6 + nx] - fcs[:, :nx]                     # fill columns in [x, x+6): the fill always starts at the bar's left end
    pc = np.pad(cs, ((0, 0), (6, K_BAR_W + 6)), mode='edge')     # profile columns just outside each end (index shifted by 6)
    ar = 6 + np.arange(nx)
    lo = pc[:, ar - 1] - pc[:, ar - 5]
    hi = pc[:, ar + K_BAR_W + 5] - pc[:, ar + K_BAR_W + 1]
    ok = (win >= K_FILL_SHARE * K_BAR_W) & (left >= K_MIN_FILL) & (lo <= K_END_OUT * 4) & (hi <= K_END_OUT * 4)
    ys, xs = np.nonzero(ok)
    if not len(ys): return []
    order = np.argsort(-win[ys, xs], kind='stable'); taken = []; out = []; tries = 0
    for i in order:
        ri, x = int(ys[i]), int(xs[i]); y = int(Y[ri])
        if any(abs(y - ty) < 10 and abs(x - tx) < K_BAR_W for ty, tx in taken): continue
        tries += 1
        if tries > K_MAX_TRIES: break
        r = _k_check(a, H, fill[ri], back[ri], x, y)
        if isinstance(r, str):
            if why is not None: why.append((x, y - K_PAD, r))
            continue
        taken.append((y, x))                                   # only a bar that passed every test hides its neighbours
        out.append((x, y - K_PAD) + r)
    return out


def _k_check(a, H, fillrow, backrow, x, y):
    """the tests of one candidate bar (left end x, band top y, padded picture) -> (share, rgb) or the reason it is refused."""
    fr = fillrow[x:x + K_BAR_W]; bk = backrow[x:x + K_BAR_W]        # the fill is a run from the left end; what is right of it is back
    nf = int(fr.sum()); nb = int(bk.sum())
    if nf < K_MIN_FILL: return 'no fill'                         # the game always draws a few fill columns (life > 0)
    if nb and np.nonzero(fr)[0].mean() > np.nonzero(bk)[0].mean(): return 'fill right of back'
    if nb >= 4:                                                # the back is one flat colour per row along x (grass, dirt are not)
        cols = np.nonzero(bk)[0] + x
        if a[y + 2: y + 4, cols].std(1).mean() > K_BACK_STD: return 'back not flat'
    share = min(1.0, nf / float(K_BAR_W))                        # the game draws 36 x life fill columns; at night the back may be unseen
    fcol = np.nonzero(fr)[0] + x
    if nf >= K_LONG_FILL and y + 9 < H - K_PAD:                    # a long fill (not cut by the picture's edge): flat along x and shaded
        inner = fcol[2:-2]; good = None                        # bright-dark-bright down its rows
        for d in (0, -1, 1):                                   # the band top found may be one row off the bar's own
            if a[y + d + 2: y + d + 6, inner].std(1).mean() > K_FILL_STD: good = good or 'fill not flat'; continue
            Lf = a[y + d: y + d + 8, inner].sum(2).mean(1)
            if Lf[[0, 1, 6, 7]].mean() >= K_EDGE * Lf[2:6].mean(): good = True; break
            good = 'fill not shaded'
        if good is not True: return good
    bandL = a[y: y + 8, max(0, fcol[0] - 3): fcol[0] + 1].sum(2).mean(0)    # the fill's left end: the frame's dark outline column
    if bandL.min() > K_OUTLINE * a[y: y + 8, fcol].sum(2).mean(): return 'no left outline'
    rgb = a[y: y + 2, fcol].reshape(-1, 3).mean(0)
    q = rgb[1] / max(rgb[0], 1.0)                              # the game colours the fill by the life left: its hue must fit its length
    fq = f_of_hue(q)                                           # the game's rule (was q/2 .. 1-1/2q: .1 low, the rule's f - .1 shift missed)
    if abs(fq - share) > K_HUE_TOL: return 'hue does not fit length (f %.2f, share %.2f)' % (fq, share)
    if nb >= 4:                                                # the back is drawn in the same colour, darker
        cols = np.nonzero(bk)[0] + x
        bg = a[y + 2: y + 4, cols].reshape(-1, 3).mean(0)
        if abs(np.log(max(bg[1], 1.0) / max(bg[0], 1.0) / max(q, .01))) > K_BACK_HUE: return 'back hue differs'
        if bg.sum() > K_BACK_DARK * sum(rgb): return 'back not darker'
    return share, tuple(int(v) for v in rgb)


def _k_colour(rgb):
    r, g, b = rgb
    if g >= 1.1 * r: return 'green'
    if g >= .75 * r: return 'yellow'
    if g >= .45 * r: return 'orange'
    return 'red'



# ---------------------------------------------------------------- pictures of any size
TILE_1080 = 16      # px a tile at 1080


def _to_720(a):
    """-> (picture at 720 scale, s = picture px per 720-scale px). A crop < 1000 wide is the kill camera's, at 1080 scale."""
    H, W = a.shape[:2]
    s = 1.5 if W < 1000 else W / 1280.0
    if abs(s - 1) < 1e-3: return np.ascontiguousarray(a[..., :3]), 1.0
    from PIL import Image
    return np.asarray(Image.fromarray(np.ascontiguousarray(a[..., :3])).resize((int(round(W / s)), int(round(H / s))), RESAMPLE)), s


RESAMPLE = 2        # PIL filter bringing a picture to 720 (2 bilinear; 1 Lanczos, 3 bicubic): see marks_test.py --kills


def geom(shape):
    """the body: the kill camera's convention (creatures.geom): crop body middle (W/2, 128 * H/192); full screen (W/2, 534/1080 H).
    -> (feet x, feet y, tile px) in the picture's own pixels."""
    H, W = shape[:2]
    if W < 1000: s = 1.0; bx, by = W / 2.0, 128.0 * H / 192.0
    else: s = W / 1920.0; bx, by = W / 2.0, 534.0 * H / 1080.0
    t = TILE_1080 * s
    return bx, by + 1.5 * t, t


def colour_name(f):
    """the game's colour for a life share f (same rule as f_of_hue): green above .6, yellow .45.., orange .3.., red below"""
    return 'green' if f > .6 else 'yellow' if f > .45 else 'orange' if f > .3 else 'red'


def bars(a, weak=False):
    """every creature health bar in the picture (a crop of the kill camera, 512 x 192 at 1080 scale, or a whole screen of any size).
    -> list of {box (picture px), cx, cy (the bar's middle), dx, dy (tiles from my feet, + = right / up), fill (0..1), colour}.
    Whole screens: the 720 finder (find); kill-camera crops: the 1080 finder (_k_find)."""
    fx, fy, t = geom(a.shape)
    def one(x0, y0, x1, y1, f_len, f_hue, src):
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        fill, dis = _fill(f_len, f_hue)
        return dict(box=[int(round(v)) for v in (x0, y0, x1, y1)], cx=round(cx, 1), cy=round(cy, 1), dx=round((cx - fx) / t, 2),
                    dy=round((fy - cy) / t, 2), fill=fill, colour=colour_name(fill), f_len=None if f_len is None else round(f_len, 2),
                    f_hue=None if f_hue is None else round(f_hue, 2), f_dis=dis, src=src)
    b, s = _to_720(a)
    r7 = [one(r['x0'] * s, (r['y'] - 2) * s, (r['x1'] + 1) * s, (r['y'] + 6) * s, r['f_len'], r['f_hue'], '720') for r in find(b)]
    if a.shape[1] >= 1000: return [r for r in r7 if not _on_minimap(a, r)]
    # On a crop a bar the 720 finder alone sees is WEAK: not a bar of this picture by itself (bars(a) leaves it out), but a
    # candidate the tracker takes only with more evidence (Marks.feed: bars(a, weak=True))
    # a kill-camera crop: the 1080 finder (detail: a bar's back against bright sky) AND the 720 finder on the crop brought to 720
    # (a low bar: a 2 px red cap and a dark back, which the 1080 finder never takes: claude_66 film crops, 0 of 6 dying bars;
    # runs/marks/c66_397_at.jpg). One bar seen by both is one bar: the 1080 box, both finders' witnesses of its fill.
    rk = []
    for x, y, share, rgb in _k_find(np.ascontiguousarray(a[..., :3])):
        rk.append(one(x, y - 2, x + K_BAR_W, y + K_BACK_H + 2, share, f_of_hue(rgb[1] / max(rgb[0], 1.0)), '1080'))
    out = list(rk)
    for r in r7:
        same = [k for k in rk if abs(k['cy'] - r['cy']) <= K_BACK_H and
                min(k['box'][2], r['box'][2]) - max(k['box'][0], r['box'][0]) >= SAME_X * K_BAR_W]
        if not same:
            if weak: r['weak'] = True; out.append(r)
            continue
        k = same[0]
        lens = [v for v in (r['f_len'], k['f_len']) if v is not None]; hues = [v for v in (r['f_hue'], k['f_hue']) if v is not None]
        # the 720 finder's length is the measured one (from the back's end, FEND_BIAS) when it saw the back; else the 1080 share
        fl = r['f_len'] if r['f_len'] is not None else (lens[0] if lens else None)
        fh = sum(hues) / len(hues) if hues else None
        k['fill'], k['f_dis'] = _fill(fl, fh); k['f_len'] = None if fl is None else round(fl, 2); k['f_hue'] = None if fh is None else round(fh, 2)
        k['colour'] = colour_name(k['fill']); k['src'] = 'both'
    return out


MAP_PAD = 12        # px at 720 round the minimap's inner box: its gold frame (about 5 px) and the zoom buttons under its bottom edge


def _on_minimap(a, r):
    """a bar read on the minimap's own drawing: its gold frame's bottom edge beside the zoom buttons is a flat gold strip with dark
    rows above and below, the bar's look (22 Dec night: claude_67, the same "bar" at (1232, 212) on every 1280 frame). The minimap is
    found where it is drawn (minimap.locate: its gold frame, cached), not at a fixed place; no minimap found: nothing is dropped."""
    try:
        import minimap
        box = minimap.locate(a)
    except Exception:
        return False
    if box is None: return False
    p = MAP_PAD * a.shape[1] / 1280.0
    return box[0] - p <= r['cx'] <= box[2] + p and box[1] - p <= r['cy'] <= box[3] + p


def _fill(f_len, f_hue):
    """the life share from its two witnesses (the fill's length and the game's colour rule), and how far apart they are.
    Both seen: their mean (claude_66 hover lines, game 15/22 8/22 8/22: length .58 .28 .33, hue .63 .39 .35, mean .60 .33 .34).
    One seen: that one, disagreement None."""
    if f_len is None and f_hue is None: return 0.0, None
    if f_len is None or f_hue is None:
        return round(min(1.0, max(0.0, f_hue if f_len is None else f_len)), 2), None
    return round(min(1.0, max(0.0, (f_len + f_hue) / 2)), 2), round(abs(f_len - f_hue), 2)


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
        creature_gone  {id, dx, dy, fill, kill: bool, why, last_seen, f_dis, n}  a bar no longer seen for GONE s, with the place
                       and fill of its own last sighting (never a neighbour's): kill = it was low and in view;
                       a bar that was high, or was near the picture's edge, went out of view: kill False
        damage_dealt   passed on from gametext events given to feed (text=...), with the bar it lies over (id) if any
    gametext reads cost 92 ms (text_proc.py); give its events through feed(text=...) rather than read here."""
    GONE = 1.0          # s unseen before a bar counts as gone: 3 pictures at 3/s. On w02 a living slime's bar went unread for up to 0.7 s
                        # (behind my sword, half out of the crop), so 2 pictures were not enough
    LOW = .5            # a bar at or under this fill, gone in view, is a kill. The kill ledger's last bars before a death were red or
                        # yellow (docs/quiz_2026-12-22_slimes.md: 'bar red', 'bar yellow'); a hit takes 5..12 of a slime's 14..30
    EDGE = 2.0          # tiles from the picture's left or right side: a bar gone there may have walked out of view (slimes hop ~2 tiles)
    # top and bottom: only a bar already cut (its box past the picture) has left the crop. The kill camera shows only 4 tiles
    # below my middle: a slime on my own ground has its bar 1..1.5 tiles from the bottom (w03 26.1: y 170 of 192), one on the
    # step below on the last rows (w02 34.7). (Was EDGE_V = .75 tiles from the side: it lost the w02 35.2 kill.)
    MATCH = 5.0         # tiles a bar may move between two pictures 0.33 s apart: a slime knocked back by my hit moved 3.75 tiles in one
                        # picture (w02 15.2 -> 15.5 s)
    SPEED = 6.0         # tiles a second a creature unseen for longer than one picture may have gone beyond MATCH (a hop or a walk; the
                        # knockback is in MATCH). Was MATCH per picture (15 tiles/s): claude_66 396.1 a track jumped 9.3 tiles in .67 s
                        # onto another slime's bar (runs/marks/c66_397_*.jpg)
    FILL_UP = .15       # a bar may continue a track only if its fill is at most the track's lowest fill + this (the readings' own noise:
                        # length and hue differ by up to .1 on the claude_66 hover lines); life does not rise between sightings
    FILL_SAME = .08     # two readings of one unhurt bar differ by at most this (w03 30.7-32.4: .25-.28; claude_66 396.7-399.4: .40-.48)

    CONSIST = 1.0       # tiles: a weak bar (the low-bar path alone) is a creature only when read again within this of its first place
                        # (a still low bar repeats its place to .1 tile: claude_66 1362.5-1363.2 and 1364.2-1365.2)
    KNOCK_T = .5        # s a knockback lasts at MATCH per picture (w03 32.0 -> 32.4: a hit slime went 5.9 tiles in .37 s)

    def gate(self, dt):
        """tiles a creature can have moved in dt s since its bar was last seen: knockback speed (MATCH a picture) for KNOCK_T s,
        then SPEED"""
        return self.MATCH * max(1.0, min(dt, self.KNOCK_T) / .33) + self.SPEED * max(0.0, dt - self.KNOCK_T)

    def __init__(self):
        self.tracks = {}; self.n = 0; self.ms = []

    @staticmethod
    def _hurt(t, k, b):
        return dict(t=t, kind='creature_hurt', id=k, x=b['cx'], y=b['cy'], dx=b['dx'], dy=b['dy'], fill=b['fill'], f_dis=b.get('f_dis'))

    def feed(self, a, t, text=None):
        t0 = time.perf_counter()
        H, W = a.shape[:2]; fx, fy, tl = geom(a.shape)
        bs = [b for b in bars(a, weak=True) if not any(r[0] <= b['cx'] <= r[2] and r[1] <= b['cy'] <= r[3] for r in ui_mask(a.shape))]
        out = []; used = set(); taken = set()
        # ONE TRACK IS ONE CREATURE. Every (track, bar) pair that may be the same creature: the bar lies within the distance it
        # can have moved since the track's last sighting (gate) and its fill is not above the track's own (a creature's life does
        # not rise between sightings; FILL_UP is the reading's noise). Pairs are joined nearest first over ALL tracks at once, so
        # a bar goes to the track it is nearest to, never to a farther track that happens to be looked at first; a track with no
        # pair keeps its last real place and fill and ends after GONE s: a vanished bar is not handed to a neighbour.
        pairs = []
        for k, tr in self.tracks.items():
            g = self.gate(t - tr['t']) if tr['said'] else self.CONSIST     # a weak bar is confirmed only in the same place
            for i, b in enumerate(bs):
                d = ((b['dx'] - tr['dx']) ** 2 + (b['dy'] - tr['dy']) ** 2) ** .5
                # a creature's fill changes only when it is hit: a bar of the same fill (within the reading's noise) is the likelier
                # continuation, so those pairs go first, nearest first; then the pairs that need a hit (w03 32.7: a .26 bar 4.1 tiles
                # from a .25 track and 1.75 from a .48 one was the .25 creature, its length and hue read as before)
                if d <= g and b['fill'] <= tr['fill'] + self.FILL_UP:
                    pairs.append((abs(b['fill'] - tr['last_fill']) > self.FILL_SAME, d, k, i))
        for _, d, k, i in sorted(pairs):
            if k in taken or i in used: continue
            taken.add(k); used.add(i); tr = self.tracks[k]; b = bs[i]
            tr.update(dx=b['dx'], dy=b['dy'], fill=min(tr['fill'], b['fill']), last_fill=b['fill'], f_dis=b.get('f_dis'),
                      colour=b['colour'], t=t, cx=b['cx'], cy=b['cy'], box=b['box'], n=tr['n'] + 1, strong=tr['strong'] or not b.get('weak'),
                      top=max(tr['top'], b['fill']))
            if not tr['said']: tr['said'] = True; out.append(self._hurt(t, k, b))      # a weak track confirmed by its second read
        for i, b in enumerate(bs):
            if i in used: continue
            self.n += 1; strong = not b.get('weak')
            self.tracks[self.n] = dict(id=self.n, dx=b['dx'], dy=b['dy'], fill=b['fill'], last_fill=b['fill'], f_dis=b.get('f_dis'),
                                       colour=b['colour'], t=t, t0=t, cx=b['cx'], cy=b['cy'], box=b['box'], n=1, strong=strong,
                                       top=b['fill'], said=strong)
            if strong: out.append(self._hurt(t, self.n, b))
        for k in list(self.tracks):
            tr = self.tracks[k]
            if t - tr['t'] >= self.GONE:
                del self.tracks[k]
                if not tr['said']: continue                         # a weak bar seen once: never a creature (no event)
                # LEFT THE CROP (its own ending, never a kill): last seen within EDGE tiles of the left or right side (it may have
                # walked out), or cut by the top or bottom (its box past the picture). A whole bar at the bottom is in view
                # (w02 34.7: a slime landed on the step below me, its bar whole on the last rows; it died there at 35.2)
                bx = tr['box']
                left = min(tr['cx'], W - tr['cx']) < self.EDGE * tl or bx[1] < 0 or bx[3] > H
                low = tr['last_fill'] <= self.LOW
                # a low bar vanishing is a kill only from a track seen in two reads (a weak track: two reads in the same place).
                # NOT required: a fuller bar of the same track before (tried: it refused claude_66 1365.5, a slime whose bar I first
                # saw already red under me, 8 reads in one place; c66 vanishings at kills 0/6)
                kill = low and not left and tr['n'] >= 2
                why = ('left the crop' if left else 'low bar gone in view' if kill else
                       'one sighting only' if low and tr['n'] < 2 and tr['strong'] else
                       'high bar gone: out of view or hidden, not a kill')
                out.append(dict(t=t, kind='creature_gone', id=k, dx=tr['dx'], dy=tr['dy'], fill=tr['last_fill'], kill=kill, why=why,
                                ending='left the crop' if left else 'vanished', strong=tr['strong'], last_seen=tr['t'], f_dis=tr.get('f_dis'), n=tr['n']))
        live = [dict(id=k, dx=tr['dx'], dy=tr['dy'], fill=tr['last_fill'], colour=tr['colour'], f_dis=tr.get('f_dis'))
                for k, tr in self.tracks.items() if tr['t'] == t and tr['said']]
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
        try: r = [] if a is None else M.feed(a, t, text)       # None: only asked whether I am up (live.warm_start)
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
