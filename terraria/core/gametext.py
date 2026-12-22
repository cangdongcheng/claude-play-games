"""core/gametext.py   What did the game just write? A general sense for the text Terraria draws over the world.

    lines(a, scale=None) -> [Line]: the text lines in an RGB picture (H x W x 3 uint8, a crop or a full screen).
        Line: box (x0, y0, x1, y1) in a's pixels, colour class, glyphs (boxes + normalised shapes), gaps.
    Reader(): reads a Line with the learned store (terraria/knowledge/gametext/store.json). Unknown lines are saved under
        runs/gametext/unknown/ID.png (+ ID.json with the glyph shapes) and read as text=None.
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


def _refill(v, ys, xs, x0, y0, x1, y1, rgb):
    """the glyph's full shape: stroke pixels only mark where it is (JPEG breaks them). Inside its box (+1 px), pixels at least
    halfway from the dark surround (10th percentile) to the fill (median of the stroke pixels) that connect to a stroke pixel.
    The outline (or darker shade of damage numbers) closes the glyph, so the background beyond it is not taken."""
    H, W = v.shape
    bx0, by0, bx1, by1 = max(0, x0 - 1), max(0, y0 - 1), min(W, x1 + 1), min(H, y1 + 1)
    box = v[by0:by1, bx0:bx1].astype(np.int16)
    fill = float(np.median(v[ys, xs])); dark = float(np.percentile(box, 10))
    m = box >= (fill + dark) / 2
    seed = np.zeros_like(m); seed[ys - by0, xs - bx0] = True
    keep = np.zeros_like(m)
    for cy, cx in components(m):
        if seed[cy, cx].any(): keep[cy, cx] = True
    g = Glyph.of_mask(keep, bx0, by0, rgb)
    if g is not None: g.n = len(ys)
    return g


def lines(a, scale=None):
    """text lines in an RGB picture. scale: picture pixels per 1080p pixel (default: width/1920, or 1 for crops < 1000 wide)."""
    if scale is None: scale = a.shape[1] / 1920.0 if a.shape[1] >= 1000 else 1.0
    reach = max(2, int(round(REACH * scale)))
    v = a.max(axis=2)
    st = stroke_strength(a, reach)
    strong = st >= CONTRAST
    pys, pxs, pbox = components(strong, boxes=True)
    hmin, hmax = GLYPH_H[0] * scale, GLYPH_H[1] * scale
    raw = []
    ok = (pbox[:, 4] >= max(3, MIN_PIX * scale * scale)) & (pbox[:, 3] - pbox[:, 1] <= hmax) & (pbox[:, 2] - pbox[:, 0] <= 2.5 * hmax)
    for k in np.flatnonzero(ok):
        ys, xs = pys[k], pxs[k]; x0, y0, x1, y1 = (int(v) for v in pbox[k, :4])
        px = a[ys, xs].reshape(-1, 3).astype(float); br = px.max(1)
        top = px[br >= np.median(br)].mean(0)
        if top.max() < 0.9 * MIN_FILL: continue            # too dark to be (part of) a text line: skip early (speed)
        raw.append([x0, y0, x1, y1, ys, xs, colour_class(top)])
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
        bright = rgb.max(1); keep = bright >= np.percentile(bright, 50)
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
        for reg in regs:
            out += self._feed(a, t, reg)
        self.nums = [n for n in self.nums if t - n[4] <= self.NUM_LIFE]
        self.ms.append((time.perf_counter() - t0) * 1000)
        return out

    def _feed(self, a, t, reg):
        H, W = a.shape[:2]; ox = oy = 0
        if reg is not None:
            x0, y0, x1, y1 = max(0, reg[0]), max(0, reg[1]), min(W, reg[2]), min(H, reg[3])
            a = np.ascontiguousarray(a[y0:y1, x0:x1]); ox, oy = x0, y0
        scale = W / 1920.0 if W >= 1000 else 1.0
        self.r.scale = scale
        out = []
        lns = lines(a, scale)
        for ln in lns:
            txt = self.r.read(ln, a, tag='%s@%.1f' % (self.tag, t))
            p = parse(txt, ln.colour, self.r.vocab)
            if p is None: continue
            if p[0] == 'pickup' and cut_off(ln, lns): continue
            cx, cy = ox + (ln.box[0] + ln.box[2]) / 2, oy + (ln.box[1] + ln.box[3]) / 2
            if p[0] == 'name':
                if p[1] != self.last_name[0] or t - self.last_name[1] > 1.5:
                    out.append({'t': t, 'kind': 'name', 'text': p[1]})
                self.last_name = (p[1], t)
            elif p[0] in ('dealt', 'taken'):
                kind = 'damage_' + p[0]
                same = [n for n in self.nums if n[0] == kind and n[1] == p[1] and abs(n[2] - cx) < 40 * max(1, ln.height / 14)
                        and -80 <= cy - n[3] <= 10 and t - n[4] <= self.NUM_LIFE]
                if same:
                    same[0][2:] = [cx, cy, t]
                else:
                    self.nums.append([kind, p[1], cx, cy, t]); out.append({'t': t, 'kind': kind, 'value': p[1], 'box': [int(v) for v in (ln.box[0] + ox, ln.box[1] + oy, ln.box[2] + ox, ln.box[3] + oy)]})
            else:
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
                    ev = {'t': t, 'kind': 'pickup', 'text': txt, 'item': item, 'count': gain}
                    if not p[3]: ev['new_word'] = True      # an item name never labelled: read from letters only
                    out.append(ev)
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
