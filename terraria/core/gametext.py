"""core/gametext.py   What did the game just write? A general sense for the text Terraria draws over the world.

    lines(a, scale=None) -> [Line]: the text lines in an RGB picture (H x W x 3 uint8, a crop or a full screen).
        Line: box (x0, y0, x1, y1) in a's pixels, colour class, glyphs (boxes + normalised shapes), gaps.
    Reader(): reads a Line with the learned store (terraria/knowledge/gametext/store.json). Unknown lines are saved under
        runs/gametext/unknown/ID.png (+ ID.json with the glyph shapes) and read as text=None.
    read_pickups(a) -> [(text, box, mean, margin)]: pickup and coin lines read with the game's own font (since 22 Dec; at
        1080 scale only). Damage numbers and hover names are still read by Reader.
    Events(): stateful, fed (picture, t) about 3 a second; returns only NEW things:
        pickup (item, count gained), damage_dealt / damage_taken (value), name (hover text "Slime: 11/14").

    gametext.py label ID "Gel (2)"      teach: the line saved as ID reads "Gel (2)" (per glyph when the glyph count equals the
                                        number of non-space characters, else the whole line is kept as one shape)
    gametext.py label ID "~"            teach: ID is not text (pointer, dust ring, terraria tile): never report it
    gametext.py relearn                 rebuild the store from all labels (each unknown keeps its raw crop ID.raw.png)
    gametext.py read PICTURE            print the lines of a picture with what the reader makes of them
    gametext.py unknown                 list the unread lines saved so far

HOW A LINE IS FOUND (lines): the game draws text as thin bright strokes (2-4 px at 1080) with darker pixels on both sides
(a black outline for item/hover text, a darker shade for damage numbers). A pixel is a STROKE pixel when, along a row or a
column, it is brighter by >= CONTRAST than the darkest pixel within 1..REACH px on BOTH sides. Stroke pixels are grouped into
8-connected parts; dots and stacked parts with the same x range join into one glyph (i, :, ;). Glyphs of similar height whose
middles lie at the same level and whose gap is < 1.2 x height join into a line. A line keeps glyphs of one colour class.
MISSES (known): text over a background as bright as its fill (white text over snow, clouds: no contrast); strokes wider than
REACH (very large crit numbers at 1080 are about 4 px: inside); letters whose fills touch become one glyph (then the label
falls back to a whole-line shape); faded popups (alpha < ~0.4) lose contrast and are not found; chat/status text at other places
is found by lines() but not used by Events. Text touching a sprite of its own colour class joins it into one glyph (hover
'Bunny: 5/5' over the bunny and beside the pointer in 20261222_085005_look: found as a line, not read). My wooden sword
and dust are found as lines; they are learned as not-text ('~') and dropped.
READING (proven on w02/w03 only, see gametext_test.py): per-glyph nearest neighbour; a glyph never labelled stays unread
(saved for a label) rather than read as its nearest letter. A new item's popup is read only after its letters are labelled
(vocabulary snapping fixes one lost letter: 'Coper' -> 'Copper'). Labels are made per line; when the glyph count differs
from the letters, a clearly double-wide glyph is cut, the dust with fewest pixels dropped, else the whole line is kept.

PICKUPS BY THE GAME'S FONT (22 Dec; section FONT): the learned store read 7 of 50 night pickup lines (c65) and 0 of 72 in
player_08: silver coin text is filled at 100-135 (below MIN_FILL, never found), letters touch in blur, a new popup is small
and tilted. Now: knowledge/gametext/font_mouse_text.npz is the game's Mouse_Text font (glyphs, kerning, from Content/Fonts),
item_names_en.json / prefix_names_en.json the game's own names (Terraria.exe); all three are built on each machine by
gamefiles.py build (not in git); without them pickups stay unread and a note says so once. A line start is a letter-sized
part (lower contrast than lines()) with a like-coloured part after it and none before it; the line is read left to right by a beam over
the grammar [prefix] name [(count)] | coin groups, each letter scored by its rendered template (fill minus its black border)
within 1 px. A line is accepted only if its mean, weakest letter, evidence, margin over another meaning, digit lead and
no-letter-before checks all pass; else it stays unread (a doubtful one only keeps its popup alive). Truth and tools:
runs/gametext/truth (eval_truth.py, study.py, sweep.py, misses.py, bench.py). Known misses: popups tilted when new (first
letter scores ~.25), letters covered by damage numbers at the start, a faint '7' read as '1' (p08 418 s, '74 Copper').
UPGRADE OF 22 DEC NIGHT (claude_66 film round its nine kills, every frame: runs/gametext/c66_rate.py, c66_causes.py; lines read at
least once with the right count 11 -> 14 of 19, none wrong): an empty space earns at most SPACE_GAIN ('Gel' alone read 'Gel Dye'),
a count digit must beat ')' ('Gel (21)'), a first part taller than TALL x its row is also placed by the row's baseline, a column
crossing the letter band (a tree trunk) is not 'ink before' a line. Time: first letters only at S_RANGE scales, the side scales
only near a letter (START_NEAR), the line's fill map only after its first letter passed, round my body only damage colours go
through lines() (DAMAGE_CLASSES) and never the pickup lines' own letters, partial sorts for quantiles, a small flood fill for
glyphs (_grow): one Events.feed on the loop's crop about half of the time before (runs/gametext/bench_ab.py).
The live crop rings of the 22 Dec quiz (runs/kills_cam, 451 crisp 1080 crops) showed two false lines the films had not: 'Cloud'
from the interface's 'Claude' (END_MIN: no stroke just past the last letter) and a tail cut by the crop's edge (EDGE_L).
On those live crops one Events.feed: median 72 -> 45 ms, p90 176 -> 109 (bench_ab.py ring).
Still missed on that film: coin lines over a trunk or leaves (the '3' of '30 Copper' on bark), lines on bright sand in the
720p film's blur (their first letter scores .2-.3).

CONSTANTS (and where their values came from; scale = picture width / 1920 multiplies the pixel ones):
    REACH = 4 px       stroke width of popup text in runs/cam/w02 (2-4 px at 1080, damage digits 4 px)
    (tried: hysteresis with a weak level 30 joined letters through JPEG ringing in the outline; dropped)
    CONTRAST = 55      max-channel difference fill vs outline: white text 170-200 vs outline 0-60; orange damage 240 vs 90 bg
    GLYPH_H = 8..34 px glyph height at 1080 (a line needs one such glyph): 'e' of Gel is 9-10, dust marks 6-7 were read as digits at 6; digits of damage up to ~22; crits larger, 34 for room
    MIN_FILL = 140     a line's fill (brighter half of its stroke pixels, max channel) is at least this: text fills in w02 are
                       168-241, grass and bark edges 85-150 (so a popup faded below ~55 % is not seen)
    GAP = 2.0          'Bunny:  5/5' has a 1.5 x height gap after the colon (full picture 085005); 1.2 split it
    MIN_PIX = 8        a glyph has at least this many stroke pixels (rejects JPEG speckle)
    MATCH = 0.07       a glyph is a learned letter when its distance (mean squared difference of the blurred 10x14 shapes +
                       squared differences of width, height, middle in line-height units) is <= MATCH. From the store
                       (481 glyphs, 22 Dec): nearest same-letter from another label p95 0.055; nearest other letter p1 0.087.
                       At 0.12 an unseen red '9' was read as '5' (w03 held out); at 0.07 it stays unread and is saved.
    GEO_W = 1,1,1      weights of width, height and middle in that distance (not tuned)
    POP_GONE = 1.0 s   a pickup popup unseen this long is over (popups live 1-2 s; w03 'Gel' -> 'Gel (3)' had a 0.7 s gap)
    NUM_LIFE = 1.2 s   a damage number with the same value within 40 px and rising is the same number (seen 2-4 frames)
"""
import json, os, sys, time, re
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STORE_DIR = os.path.join(HERE, '..', 'knowledge', 'gametext')
STORE = os.path.join(STORE_DIR, 'store.json')
UNKNOWN = os.path.join(HERE, 'runs', 'gametext', 'unknown')
RAWPAD = 8                  # px of picture kept round an unknown line (ID.raw.png), so a label can be relearned by newer code

REACH = 4
CONTRAST = 55
GLYPH_H = (8, 34)
MIN_PIX = 8
MIN_FILL = 140
GAP = 2.0                   # a glyph joins a line when its gap to the line is < GAP x the median glyph height
GW, GH = 10, 14
MATCH = 0.07
HOLE = 1.0                  # a gap between two read letters wider than this x href (not after ':') is a hole where letters were
                            # lost (dropped as dust or marks, or taken into a sprite they touch): the line is unread, never a
                            # fragment. Word spaces in the store's labels: median .58, p95 .88 href; claude_65 1209.6 s read
                            # 'G (2)' from 'Gel (2)' across a 1.1 href hole (22 Dec)


# ---------------------------------------------------------------- stroke pixels
def _shift(m, d, axis):
    """m shifted by d along axis, edges filled with 255 (bright: an edge never counts as the dark side)."""
    out = np.full_like(m, 255)
    if axis == 1:
        if d > 0: out[:, d:] = m[:, :-d]
        else: out[:, :d] = m[:, -d:]
    else:
        if d > 0: out[d:, :] = m[:-d, :]
        else: out[:d, :] = m[-d:, :]
    return out


def stroke_strength(a, reach=REACH):
    """per pixel: how much brighter it is than the darker side's darkest pixel within 1..reach, along a row or column (best)."""
    v = a.max(axis=2).astype(np.int16)
    best = np.full(v.shape, -255, np.int16)
    for axis in (0, 1):
        lo1 = np.full(v.shape, 255, np.int16); lo2 = np.full(v.shape, 255, np.int16)
        for d in range(1, reach + 1):
            lo1 = np.minimum(lo1, _shift(v, d, axis)); lo2 = np.minimum(lo2, _shift(v, -d, axis))
        best = np.maximum(best, v - np.maximum(lo1, lo2))
    return best


def stroke_mask(a, reach=REACH, contrast=CONTRAST):
    return stroke_strength(a, reach) >= contrast


# ---------------------------------------------------------------- connected parts (run-length union-find)
def components(mask, boxes=False):
    """8-connected parts of a bool mask -> list of (ys, xs) arrays (boxes=True: ys list, xs list, [x0,y0,x1,y1,n] array)."""
    H, W = mask.shape
    m = mask.astype(np.int8)
    d = np.diff(np.pad(m, ((0, 0), (1, 1))), axis=1)
    ry, rs = np.nonzero(d == 1); ry2, re_ = np.nonzero(d == -1)
    n = len(ry)
    if n == 0: return ([], [], np.zeros((0, 5), int)) if boxes else []
    parent = list(range(n))
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    rowstart = np.searchsorted(ry, np.arange(H + 1))
    for y in range(1, H):
        a0, a1 = rowstart[y - 1], rowstart[y]; b0, b1 = rowstart[y], rowstart[y + 1]
        if a0 == a1 or b0 == b1: continue
        i = a0
        for j in range(b0, b1):
            s, e = rs[j] - 1, re_[j] + 1          # 8-connectivity: widen by one
            while i < a1 and re_[i] < s + 1: i += 1
            k = i
            while k < a1 and rs[k] < e:
                ri, rj = find(k), find(j)
                if ri != rj: parent[ri] = rj
                k += 1
    root = np.array([find(j) for j in range(n)])
    ln = re_ - rs
    ys = np.repeat(ry, ln)
    starts = np.repeat(rs - np.concatenate([[0], np.cumsum(ln)[:-1]]), ln)
    xs = starts + np.arange(ln.sum())
    lab = np.repeat(root, ln)
    order = np.argsort(lab, kind='stable')
    lab, ys, xs = lab[order], ys[order], xs[order]
    cut = np.flatnonzero(np.diff(lab)) + 1
    if boxes:
        st = np.concatenate([[0], cut])
        bx = (np.minimum.reduceat(xs, st), np.minimum.reduceat(ys, st), np.maximum.reduceat(xs, st) + 1,
              np.maximum.reduceat(ys, st) + 1, np.diff(np.concatenate([st, [len(xs)]])))
        return np.split(ys, cut), np.split(xs, cut), np.stack(bx, 1)
    return list(zip(np.split(ys, cut), np.split(xs, cut)))


# ---------------------------------------------------------------- colour class
def colour_class(rgb):
    """white / orange (damage dealt 255,160,80; crit 255,100,30; copper coins) / red (damage taken 255,80,90: blue >= green)
    / yellow / green / other. Game colours are the CombatText constants; measured in w02 after JPEG: dealt ~(210,140,85),
    crit ~(205,88,38), taken ~(225,86,98), copper coin ~(170,115,97), item names ~(180,178,178).
    Bounds: white needs min >= .8 max (sword .7, text .97); orange needs green < .78 red (text .43-.68, sword .8)."""
    r, g, b = [float(x) for x in rgb]
    mx, mn = max(r, g, b), min(r, g, b)
    if mx - mn < 45 and mn >= 0.8 * mx: return 'white'
    if r >= g and r >= b:
        if g < 0.55 * r and b >= 0.8 * g: return 'red'
        if g < 0.78 * r: return 'orange'
        return 'yellow' if b < 0.6 * r else 'other'      # brownish grey (my wooden sword ~150,120,105) is not text
    if g >= r and g >= b: return 'green' if r < 0.8 * g else 'yellow'
    return 'other'


# ---------------------------------------------------------------- glyphs and lines
class Glyph:
    __slots__ = ('x0', 'y0', 'x1', 'y1', 'n', 'rgb', 'mask')
    def __init__(self, x0, y0, x1, y1, n, rgb, mask):
        self.x0, self.y0, self.x1, self.y1, self.n, self.rgb, self.mask = x0, y0, x1, y1, n, rgb, mask
    @property
    def h(self): return self.y1 - self.y0
    @property
    def w(self): return self.x1 - self.x0
    @staticmethod
    def of_mask(mask, x0, y0, rgb=(0, 0, 0)):
        """a glyph from a mask placed at (x0, y0), trimmed to its pixels (None if empty)."""
        ys, xs = np.nonzero(mask)
        if len(ys) == 0: return None
        m = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        return Glyph(x0 + xs.min(), y0 + ys.min(), x0 + xs.max() + 1, y0 + ys.max() + 1, len(ys), rgb, m)
    def splits(self, k=3):
        """up to k ways to cut a glyph that may be two touching letters: at its weakest columns (fewest fill pixels) in the
        middle 20-80 % of its width -> [(left, right), ...], weakest first."""
        w = self.w
        if w < 6: return []
        col = self.mask.sum(0)
        cand = sorted(range(max(2, int(0.2 * w)), min(w - 2, int(0.8 * w) + 1)), key=lambda c: (col[c], abs(c - w / 2)))
        out = []
        for c in cand[:k]:
            l = Glyph.of_mask(self.mask[:, :c], self.x0, self.y0, self.rgb)
            r = Glyph.of_mask(self.mask[:, c:], self.x0 + c, self.y0, self.rgb)
            if l is not None and r is not None and l.n >= 4 and r.n >= 4: out.append((l, r))
        return out


def _ref(glyphs):
    """the line's reference height and middle: median glyph height and median glyph middle (robust to (, p, dots)."""
    hs = [g.h for g in glyphs]; ms = [(g.y0 + g.y1) / 2 for g in glyphs]
    return float(max(1, np.median(hs))), float(np.median(ms))


def shape_of(g, href, mid):
    """a glyph's description: GH x GW area-averaged mask + (width, height, middle offset) in units of the line's href."""
    return _blur(_norm(g.mask)), (g.w / href, g.h / href, ((g.y0 + g.y1) / 2 - mid) / href)


def _blur(s):
    """3x3 box blur of a normalised shape: a stroke one cell off still overlaps (same-letter distances in w02 fell from
    up to 0.41 to up to 0.18 with it)."""
    p = np.pad(s, 1, mode='edge')
    return sum(p[1 + dy:1 + dy + s.shape[0], 1 + dx:1 + dx + s.shape[1]] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9.0


class Line:
    def __init__(self, glyphs):
        self.glyphs = sorted(glyphs, key=lambda g: g.x0)
        self.box = (min(g.x0 for g in glyphs), min(g.y0 for g in glyphs), max(g.x1 for g in glyphs), max(g.y1 for g in glyphs))
        w = np.array([g.n for g in glyphs], float)
        self.rgb = tuple((np.array([g.rgb for g in glyphs]) * w[:, None]).sum(0) / w.sum())
        self.colour = colour_class(self.rgb)
        self.height = self.box[3] - self.box[1]
        self.href, self.mid = _ref(self.glyphs)
        self.text = None
        self.uid = None
    def gap(self, a, b): return (b.x0 - a.x1) / self.href
    def shapes(self): return [shape_of(g, self.href, self.mid) for g in self.glyphs]
    def __repr__(self):
        return f"Line({self.box}, {self.colour}, {len(self.glyphs)} glyphs, text={self.text!r})"


def _norm(mask):
    """area-average a glyph mask into GH x GW (keeps shape across small size changes)."""
    h, w = mask.shape
    ys = (np.arange(h) * GH // h); xs = (np.arange(w) * GW // w)
    out = np.zeros((GH, GW)); cnt = np.zeros((GH, GW))
    np.add.at(out, (ys[:, None].repeat(w, 1), xs[None, :].repeat(h, 0)), mask.astype(float))
    np.add.at(cnt, (ys[:, None].repeat(w, 1), xs[None, :].repeat(h, 0)), 1.0)
    # empty cells (glyph smaller than the grid): copy from the nearest filled cell via nearest-neighbour resample
    if (cnt == 0).any():
        yy = (np.arange(GH) * h // GH); xx = (np.arange(GW) * w // GW)
        nn = mask[yy][:, xx].astype(float)
        cnt0 = cnt == 0; out[cnt0] = nn[cnt0]; cnt[cnt0] = 1
    return out / cnt


def _q(x, q):
    """np.percentile(x, 100 q) (linear), by a partial sort: the full sort was a tenth of a read (22 Dec night)"""
    x = np.asarray(x).ravel(); n = len(x); k = q * (n - 1); lo = int(k); hi = min(lo + 1, n - 1)
    p = np.partition(x, (lo, hi)); return float(p[lo]) + (k - lo) * (float(p[hi]) - float(p[lo]))


def _grow(cur, m):
    """the pixels of m 8-connected to cur (cur inside m): grown one ring at a time (a glyph's box is small; components() on each
    box cost ~1 ms, this ~0.1)"""
    while True:
        p = np.pad(cur, 1); g = p[1:-1, 1:-1].copy()
        for dy in (0, 1, 2):
            for dx in (0, 1, 2):
                if dy != 1 or dx != 1: g |= p[dy:dy + cur.shape[0], dx:dx + cur.shape[1]]
        g &= m
        if (g == cur).all(): return g
        cur = g


def _refill(v, ys, xs, x0, y0, x1, y1, rgb):
    """the glyph's full shape: stroke pixels only mark where it is (JPEG breaks them). Inside its box (+1 px), pixels at least
    halfway from the dark surround (10th percentile) to the fill (median of the stroke pixels) that connect to a stroke pixel.
    The outline (or darker shade of damage numbers) closes the glyph, so the background beyond it is not taken."""
    H, W = v.shape
    bx0, by0, bx1, by1 = max(0, x0 - 1), max(0, y0 - 1), min(W, x1 + 1), min(H, y1 + 1)
    box = v[by0:by1, bx0:bx1].astype(np.int16)
    fill = _q(v[ys, xs], 0.5); dark = _q(box, 0.1)
    m = box >= (fill + dark) / 2
    seed = np.zeros_like(m); seed[ys - by0, xs - bx0] = True
    g = Glyph.of_mask(_grow(seed & m, m), bx0, by0, rgb)
    if g is not None: g.n = len(ys)
    return g


def lines(a, scale=None, st=None, classes=None, skip=()):
    """text lines in an RGB picture. scale: picture pixels per 1080p pixel (default: width/1920, or 1 for crops < 1000 wide).
    st: its stroke_strength at this scale's reach, when already made (Events shares it with the pickup reader).
    classes: only parts of these colour classes become glyphs (Events: the classes it reads; leaves and bark are 'green' and
    'other' and were most of the ~70 glyphs a crop that each cost a fill and a match, claude_66 film, 22 Dec night).
    skip: boxes (x0, y0, x1, y1) already read (Events: the pickup lines): parts with their middle inside one are left out."""
    if scale is None: scale = a.shape[1] / 1920.0 if a.shape[1] >= 1000 else 1.0
    reach = max(2, int(round(REACH * scale)))
    v = a.max(axis=2)
    if st is None: st = stroke_strength(a, reach)
    strong = st >= CONTRAST
    pys, pxs, pbox = components(strong, boxes=True)
    hmin, hmax = GLYPH_H[0] * scale, GLYPH_H[1] * scale
    raw = []
    ok = (pbox[:, 4] >= max(3, MIN_PIX * scale * scale)) & (pbox[:, 3] - pbox[:, 1] <= hmax) & (pbox[:, 2] - pbox[:, 0] <= 2.5 * hmax)
    for k in np.flatnonzero(ok):
        ys, xs = pys[k], pxs[k]; x0, y0, x1, y1 = (int(v) for v in pbox[k, :4])
        px = a[ys, xs].reshape(-1, 3).astype(float); br = px.max(1)
        top = px[br >= _q(br, 0.5)].mean(0)
        if top.max() < 0.9 * MIN_FILL: continue            # too dark to be (part of) a text line: skip early (speed)
        cc = colour_class(top)
        if classes is not None and cc not in classes: continue
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        if any(b[0] - 2 <= mx <= b[2] + 2 and b[1] - 2 <= my <= b[3] + 2 for b in skip): continue
        raw.append([x0, y0, x1, y1, ys, xs, cc])
    # join parts stacked in one column (i, j, :, ;, !, ?) and pieces of one letter that JPEG broke (box mostly inside another)
    raw.sort(key=lambda r: r[0])
    merged = []; active = []
    for r in raw:
        active = [q for q in active if q[2] > r[0] - 1]     # parts ending left of this one can no longer join it
        for q in active:
            ov = min(q[2], r[2]) - max(q[0], r[0])
            gap_y = max(q[1], r[1]) - min(q[3], r[3])
            ovy = min(q[3], r[3]) - max(q[1], r[1])
            inside = ov > 0 and ovy > 0 and ov * ovy >= 0.5 * (r[2] - r[0]) * (r[3] - r[1])   # a broken piece inside a glyph's box
            if q[6] != r[6]: continue                     # two popups stacked tight: never join white to orange
            if inside or (ov >= 0.6 * min(q[2] - q[0], r[2] - r[0]) and gap_y <= max(2, 0.35 * max(q[3] - q[1], r[3] - r[1]))):
                q[0], q[1], q[2], q[3] = min(q[0], r[0]), min(q[1], r[1]), max(q[2], r[2]), max(q[3], r[3])
                q[4] = np.concatenate([q[4], r[4]]); q[5] = np.concatenate([q[5], r[5]])
                break
        else:
            merged.append(list(r)); active.append(merged[-1])
    glyphs = []
    for x0, y0, x1, y1, ys, xs, _ in merged:
        if not (hmin <= y1 - y0 <= hmax):
            if y1 - y0 < hmin and len(ys) >= 3: pass     # small marks (., ,, -) are kept only inside a line, below
            else: continue
        rgb = a[ys, xs].reshape(-1, 3).astype(float)
        bright = rgb.max(1); keep = bright >= _q(bright, 0.5)
        g = _refill(v, ys, xs, x0, y0, x1, y1, rgb[keep].mean(0))
        if g is not None: glyphs.append(g)
    # group into lines: same colour class, middles level, gap < 1.2 x the median glyph height. Glyphs are sorted by left
    # edge, so a line grows rightwards from its leftmost glyph in one scan.
    glyphs.sort(key=lambda g: g.x0)
    cls_of = [colour_class(g.rgb) for g in glyphs]
    used = [False] * len(glyphs); out = []
    for i, g in enumerate(glyphs):
        if used[i] or g.h < hmin: continue
        used[i] = True; members = [g]; cls = cls_of[i]
        top, bot, right = g.y0, g.y1, g.x1
        hs = [g.h]; Hm = float(g.h)
        for j in range(i + 1, len(glyphs)):
            k = glyphs[j]
            if k.x0 > right + GAP * Hm: break
            if used[j] or cls_of[j] != cls: continue
            H = bot - top
            if k.y0 > bot - 0.25 * H and k.h >= hmin: continue
            if k.y1 < top + 0.25 * H: continue
            if k.h > 1.6 * Hm or (k.h >= hmin and k.h < 0.4 * Hm): continue
            if k.y0 < top - 0.6 * H or k.y1 > bot + 0.6 * H: continue
            if k.h < hmin and (k.y0 < top - 0.3 * H or k.y1 > bot + 0.3 * H): continue   # a small mark sits inside the line
            used[j] = True; members.append(k)
            if k.h >= hmin:
                top, bot = min(top, k.y0), max(bot, k.y1)
                hs.append(k.h); Hm = float(np.median(hs))          # robust to a descender or a dust grain on top
            right = max(right, k.x1)
        ln = Line(members)
        if max(ln.rgb) >= MIN_FILL: out.append(ln)
    return out


# ---------------------------------------------------------------- the learned store and the reader
def _load():
    if os.path.exists(STORE):
        with open(STORE, encoding='utf-8') as f: return json.load(f)
    return {'glyphs': [], 'lines': [], 'space': None, 'gapstat': {'space': [], 'none': []}, 'labels': {}}


def _save(st):
    os.makedirs(STORE_DIR, exist_ok=True)
    with open(STORE, 'w', encoding='utf-8') as f: json.dump(st, f)


GEO_W = (1.0, 1.0, 1.0)     # weights of (width, height, middle) differences, in href units squared (see MATCH)


def _dist(s1, g1, s2, g2):
    return float(((s1 - s2) ** 2).mean()) + sum(w * (a - b) ** 2 for w, a, b in zip(GEO_W, g1, g2))


class Reader:
    """reads Lines with the store. Per glyph: nearest learned glyph within MATCH; a glyph that matches nothing is tried as
    two touching letters (cut at its weakest columns); a small unmatched mark (< 60 % of href) is dropped as dust."""
    def __init__(self, save_unknown=True, store=None):
        self.save_unknown = save_unknown; self.scale = 1.0; self.given = store
        self.recent = []            # (line shape, n glyphs, uid) of unknowns saved by this reader: one picture per new look
        self.reload()

    def reload(self):
        self.st = self.given if self.given is not None else _load(); st = self.st
        self.S = np.array([g['s'] for g in st['glyphs']]).reshape(len(st['glyphs']), GH, GW) if st['glyphs'] else None
        self.Gg = np.array([g['g'] for g in st['glyphs']]) if st['glyphs'] else None
        self.C = [g['c'] for g in st['glyphs']]
        self.isjunk = np.array([c == '~' for c in self.C])
        self.vocab = sorted({w.strip('():') for t in st['labels'].values() for w in t.split() if w.strip('():').isalpha()})
        self.L = [(np.array(l['s']), l['n'], l['t']) for l in st['lines']]
        self.space = st.get('space') or 0.42

    def best(self, s, geo, junk=False):
        """nearest learned letter (junk=False), not-text mark (junk=True) or either (None): (distance, char)."""
        if self.S is None: return 1e9, None
        d = ((self.S - s) ** 2).mean(axis=(1, 2)) + (((self.Gg - np.array(geo)) ** 2) * np.array(GEO_W)).sum(1)
        if junk is not None: d = np.where(self.isjunk == junk, d, 1e9)
        i = int(d.argmin()); return float(d[i]), self.C[i]

    def _glyph(self, g, line, depth=0):
        """-> list of (char, glyph) or None. The nearest learned letter within MATCH, unless a learned not-text mark ('~') is
        less than half as far; else the glyph cut in two touching letters; else a mark."""
        sh = shape_of(g, line.href, line.mid)
        d, c = self.best(*sh, junk=False)
        dj, _ = self.best(*sh, junk=True)
        if d <= MATCH / 3 and not dj < 0.5 * d: return [(c, g)]  # a sure letter
        if depth < 1 and g.w >= 0.8 * line.href:                 # wide: two touching letters fit better?
            best2 = None
            for l, r in g.splits():
                dl, cl = self.best(*shape_of(l, line.href, line.mid), junk=False)
                dr, cr = self.best(*shape_of(r, line.href, line.mid), junk=False)
                if max(dl, dr) <= MATCH and (best2 is None or max(dl, dr) < best2[0]): best2 = (max(dl, dr), [(cl, l), (cr, r)])
            if best2 and (best2[0] < d or d > MATCH): return best2[1]
        if d <= MATCH and not dj < 0.5 * d: return [(c, g)]     # a letter, unless a learned mark is far nearer
        if dj <= MATCH: return [('~', g)]
        return None

    def read_glyphs(self, line):
        """text of the line, '~' when it is all learned not-text marks, None when a glyph is unknown."""
        if self.S is None: return None
        got = []
        for g in line.glyphs:
            r = self._glyph(g, line)
            if r is None:
                if g.h < 0.6 * line.href: continue          # dust or a speck between letters
                return None
            got += r
        letters = [(c, g) for c, g in got if c != '~']      # a mark beside letters (sword over a popup) is dropped
        if not letters: return '~' if got else None
        txt = letters[0][0]
        for (c0, g0), (c1, g1) in zip(letters, letters[1:]):
            if line.gap(g0, g1) > HOLE and c0 != ':': return None      # letters were lost here: the read would be a fragment
            txt += (' ' if line.gap(g0, g1) > self.space else '') + c1
        return txt

    def read_whole(self, line):
        if not self.L: return None
        s = _line_shape(line); best, bt = 1e9, None
        for (s2, n, t) in self.L:
            if n != len(line.glyphs): continue
            d = float(((s - s2) ** 2).mean())
            if d < best: best, bt = d, t
        return bt if best < MATCH else None

    def read(self, line, a=None, tag=''):
        t = self.read_glyphs(line)
        if t is None: t = self.read_whole(line)
        if t is not None and set(t.replace(' ', '')) <= {'~'}: t = '~'
        line.text = t
        if t is None and self.save_unknown and a is not None: self._save_unknown(line, a, tag)
        return t

    def _save_unknown(self, line, a, tag):
        ls = _line_shape(line)
        for s2, n, col, uid in self.recent:
            if n == len(line.glyphs) and col == line.colour and float(((ls - s2) ** 2).mean()) < MATCH / 2:
                line.uid = uid; return                   # the same unknown look as one already saved: no new picture
        os.makedirs(UNKNOWN, exist_ok=True)
        k = len([f for f in os.listdir(UNKNOWN) if f.endswith('.json')]) + 1
        while os.path.exists(os.path.join(UNKNOWN, 'u%05d.json' % k)): k += 1
        uid = 'u%05d' % k
        x0, y0, x1, y1 = line.box; p = 3; P = RAWPAD
        from PIL import Image
        crop = a[max(0, y0 - p):y1 + p, max(0, x0 - p):x1 + p]
        Image.fromarray(crop).resize((crop.shape[1] * 4, crop.shape[0] * 4), Image.NEAREST).save(os.path.join(UNKNOWN, uid + '.png'))
        rx, ry = max(0, x0 - P), max(0, y0 - P)
        Image.fromarray(np.ascontiguousarray(a[ry:y1 + P, rx:x1 + P])).save(os.path.join(UNKNOWN, uid + '.raw.png'))
        rec = {'tag': tag, 'box': [int(v) for v in line.box], 'raw_at': [int(rx), int(ry)], 'scale': self.scale,
               'colour': line.colour, 'rgb': [round(v) for v in line.rgb], 'line_shape': ls.round(3).tolist()}
        with open(os.path.join(UNKNOWN, uid + '.json'), 'w') as f: json.dump(rec, f)
        self.recent = (self.recent + [(ls, len(line.glyphs), line.colour, uid)])[-50:]
        line.uid = uid


def _line_shape(line):
    x0, y0, x1, y1 = line.box
    m = np.zeros((y1 - y0, x1 - x0), bool)
    for g in line.glyphs: m[g.y0 - y0:g.y1 - y0, g.x0 - x0:g.x1 - x0] |= g.mask
    h, w = m.shape; W = 6 * GW
    ys = np.arange(GH) * h // GH; xs = np.arange(W) * w // W
    return m[ys][:, xs].astype(float)


def line_of(uid):
    """the Line saved as uid, found again by lines() in its raw crop (the one overlapping the saved box most)."""
    from PIL import Image
    with open(os.path.join(UNKNOWN, uid + '.json')) as f: rec = json.load(f)
    a = np.asarray(Image.open(os.path.join(UNKNOWN, uid + '.raw.png')).convert('RGB'))
    rx, ry = rec['raw_at']; bx0, by0, bx1, by1 = rec['box']
    best, bl = 0, None
    for ln in lines(a, rec.get('scale', 1.0)):
        x0, y0, x1, y1 = ln.box
        ov = max(0, min(x1 + rx, bx1) - max(x0 + rx, bx0)) * max(0, min(y1 + ry, by1) - max(y0 + ry, by0))
        if ov > best: best, bl = ov, ln
    return bl, rec


def learn(st, line, text, uid=None):
    """add one labelled Line to the store st. Per glyph when the glyphs can be made to agree with the label's characters:
    too few glyphs -> cut the widest at its weakest column (touching letters), too many -> drop the one with fewest stroke
    pixels (dust). Else the whole line's shape is kept with its text."""
    gl = list(line.glyphs); href, mid = line.href, line.mid
    chars = [c for c in text if c != ' ']
    if text == '~': chars = ['~'] * len(gl)
    note = ''
    while len(gl) < len(chars):
        i = max(range(len(gl)), key=lambda j: gl[j].w)
        sp = gl[i].splits(1)
        if not sp or gl[i].w < 1.5 * np.median([g.w for g in gl]): break   # only a clearly double-wide glyph is cut
        gl[i:i + 1] = list(sp[0]); note = ' (cut touching letters)'
    while len(gl) > len(chars):
        i = min(range(len(gl)), key=lambda j: gl[j].n); del gl[i]; note = ' (dropped dust)'
    if len(gl) != len(chars):
        st['lines'].append({'s': _line_shape(line).round(3).tolist(), 'n': len(line.glyphs), 't': text, 'from': uid})
        return 'whole line (%d glyphs, %d characters)' % (len(line.glyphs), len(chars))
    gl.sort(key=lambda g: g.x0)
    for g, c in zip(gl, chars):
        sh, geo = shape_of(g, href, mid)
        st['glyphs'].append({'s': sh.round(3).tolist(), 'g': [round(v, 3) for v in geo], 'c': c, 'from': uid})
    if text != '~':
        sp = st.setdefault('gapstat', {'space': [], 'none': []})
        gi = 0
        for i, ch in enumerate(text):
            if ch == ' ': continue
            if gi > 0:
                (sp['space'] if text[i - 1] == ' ' else sp['none']).append(round((gl[gi].x0 - gl[gi - 1].x1) / href, 3))
            gi += 1
        if sp['space'] and sp['none']:
            st['space'] = (min(sp['space']) + max(sp['none'])) / 2
    return 'glyphs' + note


def label(uid, text, st=None):
    save = st is None
    st = st or _load()
    ln, rec = line_of(uid)
    if ln is None: return 'NOT FOUND again in its crop: not learned'
    how = learn(st, ln, text, uid)
    st['labels'][uid] = text
    if save: _save(st)
    return how


def relearn():
    """rebuild the store from all labels (after the finder or the shapes changed)."""
    old = _load(); st = {'glyphs': [], 'lines': [], 'space': None, 'gapstat': {'space': [], 'none': []}, 'labels': {}}
    for uid, text in old['labels'].items(): label(uid, text, st)
    _save(st); return len(st['glyphs']), len(st['lines'])


# ---------------------------------------------------------------- the game's own font: pickup lines read by rendering (22 Dec)
# Pickup and coin popups are drawn with the game's Mouse_Text font (white or rarity colour, black border 2 px). Its glyphs and
# advances were read from the game's content file (gamefiles.py build -> knowledge/gametext/font_mouse_text.npz) and every
# item name from the game's English text (knowledge/gametext/item_names_en.json, prefix_names_en.json). A pickup line is read by
# placing the font's own letters one after another where the game would draw them and keeping only strings the game can write:
#   ITEM  = [PREFIX ' '] NAME [' (' DIGITS ')']           COIN = DIGITS ' ' COINWORD (' ' DIGITS ' ' COINWORD)*
# No letter is cut out of the picture, so touching letters, a damage number over a letter or a broken outline cost score, not the
# read. A line whose best string is not clearly better than the next different meaning stays unread.
FONT = os.path.join(STORE_DIR, 'font_mouse_text.npz')
NAMES = os.path.join(STORE_DIR, 'item_names_en.json')
PREFIXES = os.path.join(STORE_DIR, 'prefix_names_en.json')
BORDER = 2              # px at 1080: the game draws the text 4 times in black, 2 px left/right/up/down, then in colour on top
COIN_ORDER = ['Platinum', 'Gold', 'Silver', 'Copper']
F_HUE = 0.4             # hue distance (largest channel difference, channels / the brightest) at which a pixel stops being fill
F_DARK = 40             # max-channel value counted as the black border
BEAM = 8                # hypotheses kept while reading a line
START_SCORE = 0.35      # a line is read only from a first letter scoring this much
GIVE_UP = 0.35          # reading stops when the best string's mean letter score falls below this (after 3 letters)
TAU = 0.3               # a letter adds (max(score, FLOOR) - TAU) to its string: good letters (.45-.6 on 720p film, .6-.9 at 1080)
                        # lengthen it, wrong ones (< .25) shorten it
FLOOR = 0.1             # one letter hidden under a damage number or a life bar costs at most this much (TAU - FLOOR): the
                        # whole line then outscores its own cut-short start ('4 Silver' of '4 Silver 35 Copper', 1208.7 s)
ACCEPT = 0.45           # mean letter score of an accepted line (tuned split, runs/gametext/sweep.py: .45-.5 equal there)
MARGIN = 0.1            # the best string's sum of (score - TAU) must beat the best string with another meaning by this much
DEBUG = False
LEFT_MAX = 0.45         # a letter left of a line's start scoring this much makes the line a tail: unread
DIGIT_LEAD = 0.05       # each count digit must beat every other digit at its own place by this much ('36 Copper' for '56', p08 634 s: .02)
START_MIN = 0.0         # blank score just left of a line's first letter (1 empty, -1 full of fill): below this it is a tail
EVIDENCE_MIN = 0.2      # sum of (letter score - TAU) of an accepted line: 'Gi' (an item; .15) read from 'Gel' with its 'e' hidden
                        # (w02 27.4 s) had too few good letters to be sure; right reads in the tuned split: .22 and up
MIN_LET = 0.25          # no letter of an accepted line may score below this ('Torch (1714)' for 'Torch (17)': its '14' .01-.07)


class Font:
    def __init__(self, path=None):
        f = np.load(path or FONT)
        self.atlas = f['atlas'].astype(np.float32) / 255.0
        self.idx = {chr(c): i for i, c in enumerate(f['chars'])}
        self.glyph, self.crop, self.kern = f['glyph'], f['crop'], f['kern']
        self.cache = {}

    def has(self, c): return c in self.idx

    def adv(self, c, first=False):
        kx, ky, kz = self.kern[self.idx[c]]
        return (max(kx, 0.0) if first else kx) + ky + kz

    def ink(self, c):
        """(left, top, bottom) of the glyph's ink from the pen at scale 1 (alpha >= .5)."""
        i = self.idx[c]; x, y, w, h = self.glyph[i]; a = self.atlas[y:y + h, x:x + w]
        rows = np.flatnonzero(a.max(1) >= .5); cols = np.flatnonzero(a.max(0) >= .5)
        if not len(rows): return None
        kx = self.kern[i][0]
        return kx + self.crop[i][0] + cols[0], self.crop[i][1] + rows[0], self.crop[i][1] + rows[-1] + 1

    def tmpl(self, c, s, first=False):
        """the letter's weights at text scale s: (ox, oy, W) placed at (pen x + ox, top + oy); W = fill / its sum - border-only
        ring (inside the letter's own advance) / its sum. Score of a letter = sum(F * W) in [-1, 1]."""
        key = (c, int(round(s * 50)), first)
        if key in self.cache: return self.cache[key]
        i = self.idx[c]; x, y, w, h = self.glyph[i]; kx, ky, kz = self.kern[i]
        if first: kx = max(kx, 0.0)
        a = self.atlas[y:y + h, x:x + w]
        from PIL import Image
        W, H = max(1, int(round(w * s))), max(1, int(round(h * s)))
        A = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) / 255.0
        b = BORDER; P = np.zeros((H + 2 * b, W + 2 * b), np.float32); P[b:b + H, b:b + W] = A
        B = P.copy()
        for dy, dx in ((0, b), (0, -b), (b, 0), (-b, 0)):
            B = np.maximum(B, np.roll(np.roll(P, dy, 0), dx, 1))
        ring = np.clip(B - P, 0, 1)
        gx = (kx + self.crop[i][0]) * s; gy = self.crop[i][1] * s
        ox, oy = int(round(gx)) - b, int(round(gy)) - b
        # the ring is kept only inside this letter's advance (a neighbour's fill may lie in it)
        a0 = 0 - ox; a1 = int(round((kx + ky + kz) * s)) - ox
        cols = np.arange(P.shape[1]); ring[:, (cols < a0) | (cols >= a1)] = 0
        Wt = P / max(P.sum(), 1e-6) - (ring / ring.sum() if ring.sum() > 0 else 0)
        out = (ox, oy, Wt.astype(np.float32))
        self.cache[key] = out
        return out


class Grammar:
    """the strings the game writes in a pickup popup, as a walk over letter tries (see FONT section header)."""
    def __init__(self, names, prefixes):
        self.names = self._trie(names); self.prefixes = self._trie(prefixes)
        self.coins = self._trie(COIN_ORDER)

    @staticmethod
    def _trie(words):
        root = {}
        for w in words:
            n = root
            for ch in w: n = n.setdefault(ch, {})
            n['$'] = w
        return root

    def start(self): return [('N', self.names, self.prefixes), ('D', 0, 0)]

    def nexts(self, st):
        """-> [(char, new state)] for one state. States: ('N', name node, prefix node) a name (or a prefix) being written;
        ('C', 'open'|digits) the count; ('D', ndigits, coin index) coin digits; ('W', coin node, coin index) a coin word;
        ('F',) finished line that may still take ' (' / ' ' + more."""
        k = st[0]; out = []
        if k == 'N':
            _, nn, pn = st
            for ch in sorted(set(nn or ()) | set(pn or ())):      # sorted: set order changes with Python's string hashing
                if ch == '$': continue
                if ch == ' ' and pn is not None and '$' in pn:      # a prefix is done: a name starts after its space
                    out.append((' ', ('N', self.names, None)))
                nn2 = nn.get(ch) if nn is not None else None
                pn2 = pn.get(ch) if pn is not None else None
                if nn2 is not None or pn2 is not None: out.append((ch, ('N', nn2, pn2)))
            if nn is not None and '$' in nn: out.append((' ', ('C', 'sp')))
        elif k == 'C':
            if st[1] == 'sp': out.append(('(', ('C', 0)))
            else:
                n = st[1]
                if n < 4: out += [(d, ('C', n + 1)) for d in '0123456789' if not (n == 0 and d == '0')]
                if n >= 1: out.append((')', ('E',)))
        elif k == 'D':
            n, ci = st[1], st[2]
            if n < (3 if ci == 0 else 2): out += [(d, ('D', n + 1, ci)) for d in '0123456789' if not (n == 0 and d == '0')]
            if n >= 1: out.append((' ', ('W', self.coins, ci)))
        elif k == 'W':
            node, ci = st[1], st[2]
            for ch, n2 in node.items():
                if ch == '$': continue
                if node is self.coins and COIN_ORDER.index(self._first(n2)) < ci: continue
                out.append((ch, ('W', n2, ci)))
            if '$' in node and node['$'] != 'Copper':
                out.append((' ', ('D', 0, COIN_ORDER.index(node['$']) + 1)))
        return out

    @staticmethod
    def _first(n):
        while '$' not in n: n = n[next(iter(n))]
        return n['$']

    @staticmethod
    def final(st):
        return (st[0] == 'N' and st[1] is not None and '$' in st[1]) or st[0] == 'E' or (st[0] == 'W' and '$' in st[1])


class FontReader:
    """reads pickup and coin popups with the game's font. All letters allowed at a place are scored at once (one matrix
    product per place, each letter at 9 offsets within 1 px: a scale a little off, a tilted new popup)."""
    def __init__(self):
        self.font = Font()
        with open(NAMES, encoding='utf-8') as f: names = {v for v in json.load(f).values() if v and '{' not in v}
        with open(PREFIXES, encoding='utf-8') as f: prefixes = {v for v in json.load(f).values() if v and '{' not in v}
        names = {n for n in names if all(self.font.has(c) for c in n)}
        self.g = Grammar(sorted(names), sorted(prefixes))     # one order on every run (sets follow the string hash seed)
        cs = sorted({c for n in names | prefixes for c in n} | set('0123456789()') - {' '})
        self.chars = cs; self.ci = {c: i for i, c in enumerate(cs)}
        self.first_chars = sorted({n[0] for n in names if n[0].isupper() or n[0].isdigit()} | set('123456789'))
        groups = {}
        for c in self.first_chars:
            ink = self.font.ink(c)
            if c not in self.ci or ink is None: continue
            l, t, b = ink; groups.setdefault(int(b - t), []).append((c, l, t, b - t))
        # letters of like ink height share one placement (left edge, top and height: their means; searched within 2 px)
        self.first_groups = [([self.ci[c] for c, *_ in v], float(np.mean([x[1] for x in v])), float(np.mean([x[2] for x in v])),
                              float(np.mean([x[3] for x in v]))) for v in groups.values()]
        self.stacks = {}

    def stack(self, s):
        """all letters' weights at scale s in one canvas: (ox, oy, h, w, T (n letters, h*w))."""
        k = int(round(s * 50))
        if k in self.stacks: return self.stacks[k]
        s = k / 50.0; ts = [self.font.tmpl(c, s) for c in self.chars]
        x0 = min(t[0] for t in ts); y0 = min(t[1] for t in ts)
        x1 = max(t[0] + t[2].shape[1] for t in ts); y1 = max(t[1] + t[2].shape[0] for t in ts)
        T = np.zeros((len(ts), y1 - y0, x1 - x0), np.float32)
        for i, (ox, oy, W) in enumerate(ts): T[i, oy - y0:oy - y0 + W.shape[0], ox - x0:ox - x0 + W.shape[1]] = W
        out = (x0, y0, y1 - y0, x1 - x0, T.reshape(len(ts), -1))
        self.stacks[k] = out
        return out

    def scores(self, F, idx, pen, top, s, r=1):
        """scores of letters idx placed at (pen, top), each at its best offset within r px: -> (scores, dx, dy) arrays."""
        ox, oy, h, w, T = self.stack(s)
        x, y = int(round(pen)) + ox - r, int(round(top)) + oy - r; n = 2 * r + 1
        if x < 0 or y < 0 or y + h + 2 * r > F.shape[0] or x + w + 2 * r > F.shape[1]:
            k = len(idx); return np.full(k, -1.0), np.zeros(k, int), np.zeros(k, int)
        R = np.ascontiguousarray(F[y:y + h + 2 * r, x:x + w + 2 * r])
        st = R.strides
        V = np.lib.stride_tricks.as_strided(R, (n, n, h, w), (st[0], st[1], st[0], st[1])).reshape(n * n, h * w)
        S = V @ T[idx].T                                   # (offsets, letters)
        k = S.argmax(0); dy, dx = np.divmod(k, n)
        return S[k, np.arange(len(idx))], dx - r, dy - r

    def blank(self, F, pen, top, s, width, strict=False):
        """1 - 2 x mean fill in the letter band from pen over width (a space or the end of the line): 1 = empty. strict: the
        fullest column counts (one letter stroke there is enough to say 'not empty': the tail 'Healing Potion' of 'Lesser
        Healing Potion', p08 562 s, had a mean blank of .88 over the space and the end of 'r')."""
        x0, x1 = int(round(pen)), int(round(pen + width)); y0, y1 = int(round(top + 3 * s)), int(round(top + 16 * s))
        if x0 < 0 or x1 > F.shape[1] or y0 < 0 or y1 > F.shape[0] or x1 <= x0: return 0.0
        w = F[y0:y1, x0:x1]
        if not strict: return 1.0 - 2.0 * float(w.mean())
        col = w.mean(0)
        # a column whose fill goes on above AND below the letter band is a thing crossing the line (a tree trunk's edge left of
        # '75 Copper', claude_66 1366.6 s: blank -.53), not a letter written before it: it does not count
        d = max(2, int(round(4 * s)))
        if y0 - d - 2 >= 0 and y1 + d + 2 <= F.shape[0]:
            up = F[y0 - d - 2:y0 - 2, x0:x1].mean(0); dn = F[y1 + 2:y1 + d + 2, x0:x1].mean(0)
            col = np.where((up > 0.3) & (dn > 0.3), 0.0, col)
        return 1.0 - 2.0 * float(col.max())

    def starts(self, F, gx0, gy0, gh, k=6, base=None):
        """where the line's first letter may be: possible first letters in groups of like ink (capitals, digits, the rest),
        each group placed by its mean ink on the first glyph's box (left, top, height -> pen, top, scale) at 3 scales and
        searched within 2 px -> best k (score, letter, pen, top, s). base: the box is not the letter's alone; place each group
        by its left edge and this baseline instead, at scales .9-1.1 (popups at 1080 are drawn at 1, growing a little when new)."""
        out = []
        for idx, l, t, ih in self.first_groups:
            s0 = gh / ih if base is None else 1.0
            if not 0.5 <= s0 <= 1.6: continue
            for f in ((1.0, 0.95, 1.05) if base is None else (1.0, 0.92, 1.08)):
                s = round(s0 * f * 50) / 50.0
                if not S_RANGE[0] <= s <= S_RANGE[1]: continue
                px, ty = gx0 - l * s, (gy0 - t * s if base is None else base - (t + ih) * s)
                sc, dx, dy = self.scores(F, idx, px, ty, s, r=2)
                for j in np.argsort(-sc)[:k]: out.append((float(sc[j]), self.chars[idx[j]], px + dx[j], ty + dy[j], s))
                if f == 1.0 and sc.max() < START_SCORE - START_NEAR: break     # far from any letter at its own scale: the
                                                                               # others are not tried (time only)
        out.sort(key=lambda z: -z[0])
        return out[:k]

    def left_letter(self, F, pen, top, s):
        """the best score of any letter written just left of pen (touching, or one space before): a line read from a tail
        of a longer line ('Healing Potion' of 'Lesser Healing Potion') has one there."""
        best = -1.0; groups = {}
        for c in self.chars:
            if c in '()': continue
            for gap in (0.0, self.font.adv(' ')):
                groups.setdefault(int(round(pen - (gap + self.font.adv(c)) * s)), []).append(self.ci[c])
        for px, idx in groups.items():
            sc, _, _ = self.scores(F, sorted(set(idx)), px, top, s)
            best = max(best, float(sc.max()))
        return best

    def read(self, F, starts):
        """F: fill likeness (0 dark .. 1 text fill), padded. starts: [(score, first letter, pen x, top, s)].
        -> (text, mean, margin, min letter, pen end, blank before, pen0, top0, s, placements [(letter, x, top)]) or None."""
        fnt = self.font; beam = []
        for sc, c, pen, top, s in starts:
            b0 = self.blank(F, pen - 11 * s, top, s, 10 * s, strict=True)   # the line starts here only if nothing is written just left
            for st in self.g.start():
                for ch, st2 in self.g.nexts(st):
                    if ch == c: beam.append((sc + b0 - 2 * TAU, [b0, sc], ch, st2, pen + fnt.adv(ch, True) * s, top, s, (pen, top, s), [(ch, pen, top)]))
        beam.sort(key=lambda b: -b[0]); beam = beam[:BEAM]
        done = []
        for step in range(60):
            nb = []
            for tot, scs, txt, st, pen, top, s, o, pl in beam:
                if Grammar.final(st):
                    e = self.blank(F, pen, top, s, 16 * s)     # past a space and the next letter: a ' (' after a name ends it here only if empty
                    done.append((tot + e - TAU, scs + [e], txt, pen, o, pl))
                nx = self.g.nexts(st)
                let = [(ch, st2) for ch, st2 in nx if ch != ' ']
                if let:
                    sc, dx, dy = self.scores(F, [self.ci[ch] for ch, _ in let], pen, top, s)
                    for (ch, st2), v, ddx, ddy in zip(let, sc, dx, dy):
                        if v < -0.3: continue
                        nb.append((tot + max(float(v), FLOOR) - TAU, scs + [float(v)], txt + ch, st2, pen + ddx + fnt.adv(ch) * s, top + ddy, s, o,
                                   pl + [(ch, pen + ddx, top + ddy)]))
                sp = [st2 for ch, st2 in nx if ch == ' ']
                if sp:
                    v = self.blank(F, pen, top, s, fnt.adv(' ') * s)
                    # an empty space earns at most SPACE_GAIN: it was credited like a letter (+.7) until 22 Dec night, so the empty
                    # space and the empty end after a name paid twice for the same blank and 'Gel' alone read 'Gel Dye' (claude_66
                    # 1364.6, 1399.7 s: the 'Dye' letters scored ~0)
                    for st2 in sp: nb.append((tot + min(SPACE_GAIN, max(v, FLOOR) - TAU), scs + [v], txt + ' ', st2, pen + fnt.adv(' ') * s, top, s, o, pl))
            if not nb: break
            nb.sort(key=lambda b: -b[0]); beam = nb[:BEAM]
            if step >= 2 and float(np.mean(beam[0][1])) < GIVE_UP: break    # nothing like text here: stop early
        if not done: return None
        if DEBUG: print('   done', sorted([(round(float(np.mean(d[1])),2), d[2], [round(x,2) for x in d[1]]) for d in done], key=lambda z: -z[0])[:6])
        best = {}           # text -> (sum of (score - TAU), mean, min, pen end, ...): a longer string that fits wins over its own start
        for tot, scs, txt, pen, o, pl in done:
            if len(txt) < 2: continue
            if txt not in best or tot > best[txt][0]:      # the weakest letter (scs[1:-1] are txt's characters; spaces may be crossed by other text)
                let = [v for v, ch in zip(scs[1:-1], txt) if ch != ' ']
                best[txt] = (tot, float(np.mean(scs)), min(let), pen, scs[0], o, pl, float(sum(let)) - TAU * len(let))
        if not best: return None
        ranked = sorted(best.items(), key=lambda kv: -kv[1][0])
        txt, (tot, m, mn, pen, b0, (pen0, top0, s0), pl, evid) = ranked[0]
        meaning = parse(txt, 'white', ())
        other = [v[0] for t, v in ranked[1:] if parse(t, 'white', ()) != meaning]
        margin = tot - (other[0] if other else 0.0)
        return txt, m, margin, mn, pen, b0, pen0, top0, s0, pl, evid

    def digit_lead(self, F, pl, s):
        """the least lead of a count digit over the next best digit at the place it was read (9 if there is no digit): a
        wrong digit read in blur ('36 Copper' for '56 Copper', p08 634 s) leads by little."""
        lead = 9.0; dig = [self.ci[d] for d in '0123456789)']; inside = False
        for ch, x, y in pl:
            if ch == '(': inside = True
            if not ch.isdigit(): continue
            sc, _, _ = self.scores(F, dig, x, y, s, r=2)        # each other digit at its own best place nearby
            if not inside: sc = sc[:10]                         # a count digit must also beat the closing bracket: ')' read as
            i = '0123456789'.index(ch)                          # '1' made 'Gel (21)' of 'Gel (2)' (claude_66 311.5 s)
            lead = min(lead, float(sc[i] - np.delete(sc, i).max()))
        return lead


_FR = None
_FR_MISSING = False


def font_reader():
    """the FontReader, or None when the game's files are not built (a fresh clone: they are the game's data, kept out of
    git). Then pickups stay unread, said once; damage numbers and hover names still come from the learned store."""
    global _FR, _FR_MISSING
    if _FR is None and not _FR_MISSING:
        if all(os.path.exists(p) for p in (FONT, NAMES, PREFIXES)): _FR = FontReader()
        else:
            _FR_MISSING = True
            print('gametext: game font not built: run gamefiles.py build (pickups stay unread until then)', file=sys.stderr)
    return _FR


def fill_map(a, fill, colour=None, v=None):
    """fill likeness of an RGB picture: 0 at the black border (<= F_DARK), 1 at the line's fill brightness. colour: the
    fill's hue (each channel / the brightest); pixels of another hue count less, down to 0 at F_HUE away (a white line
    over a bright day sky, still 20261221_183030: by brightness alone the sky was 'fill' all round the letters). v: a's max
    channel when already made. (Tried 22 Dec night: only pixels within 3 px of a dark one as fill, the text's black border; on
    the claude_66 film it read 13 of 19 lines against 15 without, the tuned truth equal: the film's blur spreads the border.)"""
    v = (a.max(axis=2) if v is None else v).astype(np.float32)
    F = np.clip((v - F_DARK) / max(30.0, fill - F_DARK), 0, 1)
    if colour is None: return F
    hue = a.astype(np.float32) / np.maximum(v, 1.0)[..., None]
    return F * np.clip(1.0 - np.abs(hue - np.asarray(colour, np.float32)).max(axis=2) / F_HUE, 0, 1)


RAWLOG = None           # a list: every line's best read is appended (threshold studies, runs/gametext/eval_truth.py); a start that
                        # gave no read is logged as '#nostart' (first letter below START_SCORE) or '#noread' (no string), its score second


def accept(m, margin, mn, b0):
    """is a line's best string a sure read? (mean letter score, margin over another meaning, weakest letter, blank before it)"""
    return m >= ACCEPT and margin >= MARGIN and mn >= MIN_LET and b0 >= START_MIN


P_CONTRAST = 40         # stroke contrast for popup letters (lines() uses 55): silver coin text in the 720p night film (claude_65
                        # 1214 s) is filled at 100-135 only, below lines()' MIN_FILL 140, so lines() never saw '9 Silver 36 Copper'
P_FILL = 80             # least fill (max channel) of a popup letter
LINE_MAX = 450          # longest line from its start, px ('99 Platinum 99 Gold 99 Silver 99 Copper' at scale 1.1: ~375)
SPACE_GAIN = 0.2        # most an empty space adds to a string: less than two unseen letters cost (2 x (TAU - FLOOR)), so a
                        # name never grows a word that is not there; > 0 so a real second word ('Flipper Potion', p08 597.5 s) is kept
S_RANGE = (0.82, 1.2)    # text scale a first letter is tried at: accepted reads (claude_66 film + tuned truth, 170) were at
                        # .91-1.08 (1st-99th percentile; one at .78): popups at 1080 are drawn near 1. Other scales cost time only
START_NEAR = 0.15       # a first-letter group scoring this far below START_SCORE at its measured scale is not tried at the
                        # two scales beside it
END_W = 4.0             # px at scale 1 past a line's last letter that must hold no letter stroke (a space is ~6)
END_MIN = -0.2          # least strict blank there for a sure line: accepted reads on claude_66, the tuned truth and the live crop
                        # rings of 22 Dec (236) had >= -.06 except 'Cloud' of 'Claude' (-.36, 9 crops)
EDGE_L = 20.0           # px at scale 1: a line starting closer than this to the picture's left edge may be a tail (the letters
                        # before it are outside): never sure
TALL = 1.15             # a first part this much taller than the row's median part is also placed by the row's baseline (was 1.3:
                        # the 'G' of 'Gel' joined to a coin below was 18 px over a row median of 14, claude_66 1399.7 s)
P_COLOUR = 0.25         # parts of one line differ in colour (each channel / the brightest) by less than this


def merge_stacked(bx):
    """join parts lying one above the other within 3 px and overlapping in x by half the narrower one: one letter broken by
    blur or by a dark crossing ('S' of 'Stone Block' as two arcs at p08 474 s) -> boxes [x0, y0, x1, y1, size]."""
    n = len(bx)
    if n < 2: return bx
    x0, y0, x1, y1 = (bx[:, k][:, None] for k in range(4))
    ov = np.minimum(x1, x1.T) - np.maximum(x0, x0.T); w = x1 - x0
    gap = np.maximum(y0.T - y1, y0 - y1.T)                     # vertical gap between the two (negative: they overlap)
    pair = (ov >= 0.5 * np.minimum(w, w.T)) & (gap <= 3)
    np.fill_diagonal(pair, False)
    ii, jj = np.nonzero(np.triu(pair))
    if not len(ii): return bx
    lab = np.arange(n)
    for i, j in zip(ii, jj):
        ri, rj = lab[i], lab[j]
        while lab[ri] != ri: ri = lab[ri]
        while lab[rj] != rj: rj = lab[rj]
        if ri != rj: lab[max(ri, rj)] = min(ri, rj)
    for i in range(n):
        r = i
        while lab[r] != r: r = lab[r]
        lab[i] = r
    out = []
    for r in np.unique(lab):
        g = bx[lab == r]
        out.append([g[:, 0].min(), g[:, 1].min(), g[:, 2].max(), g[:, 3].max(), g[:, 4].sum()])
    return np.array(out, dtype=bx.dtype)


def line_starts(a, st=None):
    """where pickup lines may begin: letter-sized parts of the stroke mask (contrast >= P_CONTRAST, fill >= P_FILL), as found
    and with parts above or below joined (merge_stacked: a letter broken in two), that have a part of like colour right after
    them on the same row (a line has at least two letters) and none of like colour just before them (not inside a word; a
    damage number touching a line's first letter, claude_65 1209.7 s, is another colour) -> [(x0, y0, h, fill)] (1080 scale)."""
    if st is None: st = stroke_strength(a, REACH)
    v = a.max(axis=2)
    ys, xs, bx = components((st >= P_CONTRAST) & (v >= P_FILL), boxes=True)
    if len(bx) == 0: return []
    bx = bx[bx[:, 4] >= 3]
    bx = np.unique(np.concatenate([bx, merge_stacked(bx.copy())]), axis=0)
    _, first = np.unique(bx[:, :4], axis=0, return_index=True); bx = bx[np.sort(first)]   # one box once (a merged box's size differs)
    h = bx[:, 3] - bx[:, 1]; w = bx[:, 2] - bx[:, 0]
    B = bx[(h >= 7) & (h <= 24) & (bx[:, 4] >= 8) & (w <= 3 * h)]
    if len(B) == 0: return []
    H = (B[:, 3] - B[:, 1]).astype(float)
    col = np.zeros((len(B), 3)); fill = np.zeros(len(B))
    for i, (x0, y0, x1, y1, _) in enumerate(B):
        m = st[y0:y1, x0:x1] >= P_CONTRAST
        if not m.any(): continue
        px = a[y0:y1, x0:x1][m].astype(np.float32); vv = px.max(axis=1); k = len(vv)
        q = np.partition(vv, (int(0.6 * (k - 1)), int(0.8 * (k - 1))))
        c = px[vv >= q[int(0.6 * (k - 1))]].mean(axis=0)
        fill[i] = float(q[int(0.8 * (k - 1))]); col[i] = c / max(1.0, c.max())
    out = []
    LIKE = np.abs(col[:, None, :] - col[None, :, :]).max(axis=2) < P_COLOUR; np.fill_diagonal(LIKE, False)
    for i in range(len(B)):
        x0, y0, x1, y1, _ = B[i]; hh = H[i]
        like = LIKE[i]
        row = like & (np.minimum(B[:, 3], y1) - np.maximum(B[:, 1], y0) > 0.4 * hh) & (H > 0.4 * hh) & (H < 1.8 * hh)
        gap_r = B[:, 0] - x1; gap_l = x0 - B[:, 2]
        nxt = row & (gap_r >= -1) & (gap_r <= 1.0 * hh)
        if not nxt.any(): continue
        if (row & (gap_l >= -1) & (gap_l <= 0.9 * hh)).any(): continue
        # the line's baseline and letter height from what follows on the row (up to 3 h): a first part much taller than
        # them took in something above or below it (the 'C' of 'Cobweb (12)' joined to a chandelier chain, p08 635.5 s)
        on = row & (gap_r >= -1) & (gap_r <= 3 * hh)
        out.append((int(x0), int(y0), int(y1 - y0), fill[i], float(np.median(B[on, 3])), float(np.median(H[on])), col[i]))
    return out


def read_pickups(a, st=None, seen=None):
    """pickup lines in picture a (1080-scale pixels): -> [(text, box, mean, margin)]. Each line start (line_starts) is read
    with the font; a start inside a line already read is skipped. seen: a list to get (text, box) of lines that look like
    text but are not sure (count or meaning in doubt): enough to know a popup is still there, never to count it."""
    fr = font_reader(); out = []; taken = []
    if fr is None: return out
    PAD = 40; V = a.max(axis=2)
    for x0, y0, gh, fill, bl, nh, hue in sorted(line_starts(a, st), key=lambda z: (z[0], z[1])):   # leftmost first: a line before its tail
        if any(t[1] - 4 <= y0 + gh / 2 <= t[3] + 4 and t[0] - 2 <= x0 <= t[2] for t in taken): continue
        y0b, y1b = max(0, int(y0 - 20)), min(a.shape[0], int(y0 + gh + 20))
        x0b, x1b = max(0, int(x0 - 30)), min(a.shape[1], int(x0 + LINE_MAX))
        # the first letter is searched on the line's first 80 px only (most starts are not text and end here); the fill map of
        # the whole line is made only for a start that passes (the same values there: the same read as one map)
        xn = min(x1b, int(x0 + 80))
        F = np.pad(fill_map(a[y0b:y1b, x0b:xn], fill, hue, V[y0b:y1b, x0b:xn]), PAD, constant_values=0.5)
        gx, gy = x0 - x0b + PAD, y0 - y0b + PAD
        s0 = fr.starts(F, gx, gy, gh)
        if gh > TALL * nh:      # taller than the letters after it: maybe joined to something (a coin or dust under 'Gel', c66 1399.7 s)
            s0 = sorted(s0 + fr.starts(F, gx, gy, gh, base=bl - y0b + PAD), key=lambda z: -z[0])[:6]
        if not s0 or s0[0][0] < START_SCORE:
            if RAWLOG is not None: RAWLOG.append(('#nostart', s0[0][0] if s0 else -1, 0, 0, 0, (int(x0), int(y0), int(x0), int(y0 + gh)), 0, 0, 0, 0))
            continue
        if xn < x1b: F = np.pad(fill_map(a[y0b:y1b, x0b:x1b], fill, hue, V[y0b:y1b, x0b:x1b]), PAD, constant_values=0.5)
        r = fr.read(F, s0)
        if r is None:
            if RAWLOG is not None: RAWLOG.append(('#noread', s0[0][0], 0, 0, 0, (int(x0), int(y0), int(x0), int(y0 + gh)), 0, 0, 0, 0))
            continue
        txt, m, margin, mn, pen, b0 = r[:6]
        box = (int(x0), int(y0), int(pen - PAD + x0b), int(y0 + gh))
        sure = accept(m, margin, mn, b0) and r[10] >= EVIDENCE_MIN
        looks = m >= ACCEPT and mn >= MIN_LET and r[10] >= EVIDENCE_MIN
        if sure or looks or RAWLOG is not None:
            el = fr.left_letter(F, r[6], r[7], r[8]); dl = fr.digit_lead(F, r[9], r[8])
            # the end: just past the last letter no letter stroke ('Cloud' read from 'Claude', a name in the game's interface, live
            # crop 20261222_213621/00111: its 'e' stood there); the start: not at the picture's left edge, else it may be a tail
            # cut by the edge ('1 Copper' of '1 Silver 1 Copper', 213621/00315, 11 px from the edge)
            ee = fr.blank(F, pen, r[9][-1][2], r[8], END_W * r[8], strict=True)
            inside_l = x0 >= EDGE_L * r[8]
            if RAWLOG is not None: RAWLOG.append((txt, m, margin, mn, b0, box, el, dl, r[8], r[10], ee, inside_l))
        if sure and el < LEFT_MAX and dl >= DIGIT_LEAD and ee >= END_MIN and inside_l:
            taken.append(box); out.append((txt, box, m, margin))
        elif looks and el < LEFT_MAX and seen is not None:
            seen.append((txt, box))
    return out


# ---------------------------------------------------------------- events
NAME_RE = re.compile(r'^(.+?):\s*(\d+)/(\d+)$')
ITEM_RE = re.compile(r'^(.+?)(?:\s*\((\d+)\))?$')
COIN_RE = re.compile(r'^(\d+)\s*(Copper|Silver|Gold|Platinum)$')
# THE GAME'S ITEM-LINE GRAMMAR (22 Dec, claude_65 night: the loop counted 'pper', 'ppe', 'Gel_(', 'Gel_)', 'Copper' as items).
# A pickup popup is the item's name, then ' (n)' when more than one: names start with a capital and are words of letters
# (minor words such as 'of', 'in', 'a' are lower case; ' and - occur: "Hermes Boots", "Band of Regeneration", "Cloud in a
# Bottle"). A read that breaks the grammar (lower-case start, a lone bracket, a digit in the name) lost glyphs at its start or
# in its count; a coin word alone ('Copper') is a coin line that lost its number ("23 Copper"). Such reads are fragments:
# not counted, since a wrong item count is worse than a missed one (the loop's `until count.X` trusts it).
ITEM_NAME_RE = re.compile(r"^[A-Z][A-Za-z'\-]*(?: [A-Za-z'\-]+)*$")
COIN_WORDS = {'Copper', 'Silver', 'Gold', 'Platinum'}
# a coin popup with several kinds (claude_65: '1 Silver 57 Copper') is counted as its value in Copper Coins (100 a Silver, as the game)
COINS_RE = re.compile(r'^\d+ (?:Platinum|Gold|Silver|Copper)(?: \d+ (?:Gold|Silver|Copper))+$')
COIN_VALUE = {'Copper': 1, 'Silver': 100, 'Gold': 10000, 'Platinum': 1000000}


def _edit(a, b):
    d = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        prev, d[0] = d[0], i
        for j, cb in enumerate(b, 1):
            prev, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, prev + (ca != cb))
    return d[-1]


def snap(text, vocab):
    """each run of letters that is not a learned word becomes the nearest learned word when at most a third of its letters
    differ (one glyph lost to dust: 'Coper' -> 'Copper', 'Grl' -> 'Gel'). vocab: words of all labels."""
    if not vocab: return text
    def one(m):
        w = m.group(0)
        if w in vocab: return w
        d, best = min((_edit(w, v), v) for v in vocab)
        return best if d <= max(1, len(w) // 3) else w
    return re.sub(r'[A-Za-z]+', one, text)


def parse(text, colour, vocab=()):
    """what a read line means: ('name', text) / ('dealt'|'taken', value) / ('pickup', item, count, known) / None."""
    if text is None or text == '~': return None
    text = snap(text, vocab)
    m = NAME_RE.match(text)
    if m: return ('name', text)
    if text.replace(' ', '').isdigit():                  # digits of one number: spaces between them are not words
        text = text.replace(' ', '')
        if colour == 'red': return ('taken', int(text))
        if colour in ('orange', 'yellow'): return ('dealt', int(text))
        return None
    m = COIN_RE.match(text)
    if m: return ('pickup', m.group(2) + ' Coin', int(m.group(1)), True)
    if COINS_RE.match(text):                             # '9 Silver 23 Copper': one popup, several coins -> its value in copper
        v = sum(int(n) * COIN_VALUE[c] for n, c in re.findall(r'(\d+) (Platinum|Gold|Silver|Copper)', text))
        return ('pickup', 'Copper Coin', v, True)
    m = ITEM_RE.match(text)
    if m and re.match(r'[A-Za-z]{2}', m.group(1)) and colour not in ('red', 'orange'):
        item = m.group(1).strip()
        if not ITEM_NAME_RE.match(item) or item in COIN_WORDS: return None     # a fragment of a line, not an item (see ITEM_NAME_RE)
        return ('pickup', item, int(m.group(2) or 1), all(w in vocab for w in item.split()))
    return None


SIDE = 1.0      # href: text ink of another (non-damage) line on the same row closer than this to a line's end means the line was
                # cut there (a letter taken into a sprite or a damage number it touches): live still 20261222_120913_look,
                # 'Torch (16)' was found as 'To' + 'ch (16)' with 'r' merged into the sword; 'To' was read and counted (22 Dec)


def cut_off(ln, lns):
    """True when ln is a piece of a longer line: another line's ink (not damage colours) sits on the same row within SIDE x href
    of its left or right end. A popup line stands alone on its row (the game stacks popups one above another)."""
    x0, y0, x1, y1 = ln.box; reach = SIDE * ln.href
    for o in lns:
        if o is ln or o.colour in ('orange', 'red'): continue
        a0, b0, a1, b1 = o.box
        if min(y1, b1) - max(y0, b0) < 0.5 * min(y1 - y0, b1 - b0): continue      # not on the same row
        if -reach <= x0 - a1 <= reach and a0 < x0 or -reach <= a0 - x1 <= reach and a1 > x1: return True
    return False


READ_CLASSES = ('white', 'orange', 'red', 'yellow')   # line colours Events reads with the store under the pointer: hover
                                  # names (white), damage dealt (orange, yellow), taken (red); parse() makes no event of green or other
DAMAGE_CLASSES = ('orange', 'red', 'yellow')          # round my body only damage numbers (names come from the pointer's region):
                                  # white junk lines (dust, sword, pickups' own letters) were a third of a read's time (22 Dec night)
POPUP = (-256, -128, 256, -3)     # popup region from the screen's middle at 1920 (px): the crops w02/w03 (512 wide, body at
                                  # x 256, y ~128) held every pickup popup and damage number over me in rows 0-125
HOVER = (0, 10, 440, 70)          # hover line from the pointer at 1920 (name_at.BOX, a little wider)


def popup_region(shape):
    H, W = shape[:2]
    if W < 1000: return None
    sc = W / 1920.0; cx, cy = W // 2, H // 2
    return (int(cx + POPUP[0] * sc), int(cy + POPUP[1] * sc), int(cx + POPUP[2] * sc), int(cy + POPUP[3] * sc))


class Events:
    """fed (picture, t) ~3/s. region: (x0, y0, x1, y1) to look in (default: whole picture). pointer: optional (x, y) per call."""
    POP_GONE = 1.0          # s unseen after which a pickup popup is over (popups live 1-2 s; frames every ~0.33 s)
    NUM_LIFE = 1.2          # s a damage number lives and rises (seen 2-4 frames in w02)

    def __init__(self, reader=None, region=None, tag=''):
        self.r = reader or Reader(); self.region = region; self.tag = tag
        self.pops = {}      # item -> [count shown, last t]
        self.nums = []      # [kind, value, x, y, t]
        self.last_name = (None, -9)
        self.ms = []

    def feed(self, a, t, region=None, pointer=None):
        """a: the picture (a crop round my body, or the full screen); t: seconds. region: where to look (default: the whole
        picture if it is a crop < 1000 wide, else the popup region over my body at the screen's middle). pointer: (x, y) of
        the pointer on a full screen: its hover line is read too. -> list of new events."""
        t0 = time.perf_counter()
        out = []
        regs = [region or self.region or popup_region(a.shape)]
        if pointer is not None:
            sc = a.shape[1] / 1920.0; px, py = pointer
            regs.append((int(px + HOVER[0] * sc), int(py + HOVER[1] * sc), int(px + HOVER[2] * sc), int(py + HOVER[3] * sc)))
        for i, reg in enumerate(regs):
            out += self._feed(a, t, reg, hover=i > 0)
        self.nums = [n for n in self.nums if t - n[4] <= self.NUM_LIFE]
        self.ms.append((time.perf_counter() - t0) * 1000)
        return out

    def _feed(self, a, t, reg, hover=False):
        H, W = a.shape[:2]; ox = oy = 0
        if reg is not None:
            x0, y0, x1, y1 = max(0, reg[0]), max(0, reg[1]), min(W, reg[2]), min(H, reg[3])
            a = np.ascontiguousarray(a[y0:y1, x0:x1]); ox, oy = x0, y0
        scale = W / 1920.0 if W >= 1000 else 1.0
        self.r.scale = scale
        out = []
        st = stroke_strength(a, max(2, int(round(REACH * scale))))
        seen = []
        picks = read_pickups(a, st, seen) if abs(scale - 1.0) < 0.05 else []
        lns = lines(a, scale, st, classes=READ_CLASSES if hover else DAMAGE_CLASSES, skip=[bx for _, bx, _, _ in picks])
        def inside(ln):
            return any(min(ln.box[2], bx[2]) - max(ln.box[0], bx[0]) > 0 and min(ln.box[3], bx[3] + 2) - max(ln.box[1], bx[1] - 2) > 0.5 * ln.height
                       for _, bx, _, _ in picks)
        for ln in lns:                      # damage numbers and hover names: the learned glyph store (not on a pickup line)
            if picks and inside(ln): continue
            txt = self.r.read(ln, a, tag='%s@%.1f' % (self.tag, t))
            p = parse(txt, ln.colour, self.r.vocab)
            if p is None or p[0] == 'pickup': continue
            cx, cy = ox + (ln.box[0] + ln.box[2]) / 2, oy + (ln.box[1] + ln.box[3]) / 2
            if p[0] == 'name':
                if p[1] != self.last_name[0] or t - self.last_name[1] > 1.5:
                    out.append({'t': t, 'kind': 'name', 'text': p[1]})
                self.last_name = (p[1], t)
            else:
                kind = 'damage_' + p[0]
                same = [n for n in self.nums if n[0] == kind and n[1] == p[1] and abs(n[2] - cx) < 40 * max(1, ln.height / 14)
                        and -80 <= cy - n[3] <= 10 and t - n[4] <= self.NUM_LIFE]
                if same:
                    same[0][2:] = [cx, cy, t]
                else:
                    self.nums.append([kind, p[1], cx, cy, t]); out.append({'t': t, 'kind': kind, 'value': p[1], 'box': [int(v) for v in (ln.box[0] + ox, ln.box[1] + oy, ln.box[2] + ox, ln.box[3] + oy)]})
        # pickups and coins: the game's own font (FONT section); a popup's count only rises while it lives. A line seen but not
        # sure (count in doubt) keeps its popup alive: w03 'Gel' 35.0 s, unsure 35.4-36.3 s, 'Gel (3)' 37.0 s is +2, not +3
        for txt, box in seen:
            p = parse(txt, 'white', ())
            if p and p[0] == 'pickup' and p[1] in self.pops and t - self.pops[p[1]][1] <= self.POP_GONE: self.pops[p[1]][1] = t
        for txt, box, m, mg in picks:
            p = parse(txt, 'white', ())
            if p is None or p[0] != 'pickup': continue
            item, c = p[1], p[2]
            old = self.pops.get(item)
            if old is None or t - old[1] > self.POP_GONE:
                gain = c
            elif c > old[0]:
                gain = c - old[0]
            else:
                gain = 0
                c = max(c, old[0])     # a misread lower count does not lower what was shown
            self.pops[item] = [c, t]
            if gain > 0:
                out.append({'t': t, 'kind': 'pickup', 'text': txt, 'item': item, 'count': gain,
                            'box': [box[0] + ox, box[1] + oy, box[2] + ox, box[3] + oy], 'fit': round(m, 3)})
        return out


# ---------------------------------------------------------------- command line
def _main(argv):
    if argv and argv[0] == 'relearn':
        print('store rebuilt: %d glyphs, %d whole lines' % relearn())
    elif len(argv) >= 3 and argv[0] == 'label':
        print(argv[1], '->', repr(argv[2]), 'learned as', label(argv[1], argv[2]))
    elif argv and argv[0] == 'read':
        from PIL import Image
        a = np.asarray(Image.open(argv[1]).convert('RGB'))
        r = Reader(save_unknown=True)
        for ln in lines(a):
            r.read(ln, a, tag=os.path.basename(argv[1]))
            print(ln, getattr(ln, 'uid', ''))
    elif argv and argv[0] == 'unknown':
        st = _load()
        for f in sorted(os.listdir(UNKNOWN)) if os.path.isdir(UNKNOWN) else []:
            if f.endswith('.json') and f[:-5] not in st['labels']:
                with open(os.path.join(UNKNOWN, f)) as fh: rec = json.load(fh)
                print(f[:-5], rec['tag'], rec['box'], rec['colour'])
    else:
        print(__doc__)


if __name__ == '__main__':
    _main(sys.argv[1:])
