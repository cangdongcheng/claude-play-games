"""core/nameline.py   The game's name line beside my pointer ("Demon Eye: 20/60"), read as WHOLE-NAME images against a store of
labelled examples, and life/max read by digit shapes. Design rule 10: a world sense proposes a place, the game confirms by this line.
Offline-safe: reads pictures only, sends nothing.

    read(picture_rgb, pointer_xy) -> None (no name line there) or dict(name, known, life, max, box, dist, crop, kind):
        kind 'name': a creature's line. name = the store's label when the name image is near one (known True), else None and
        known False: an unknown name is NEVER guessed. life/max None when the digits do not read cleanly.
        kind 'other': text that is not a name line (a gravestone's blue box, an item or tile name with no 'life/max').
    teach(crop_or_read, "Name")   one labelled name image into the store (knowledge/named/words.json). crop_or_read: a read()
        result, or a picture crop with the pointer at its top-left corner (then the crop must be at 1920 scale).
    nameline.py read FILE X Y     read one picture with the pointer at X, Y (picture px)
    nameline.py test              = nameline_test.py test (scores, learning side and held-out side apart)

WHY WHOLE NAMES (22 Dec): two letter readers failed (harvest.py Hover 4 of 46 names, gametext's glyph store 12 %). The line is
drawn with one sprite font at one size, so a name looks the same each time up to the picture's blur and +-1 px rounding; one
labelled example per name is a knowledge cache: a new name costs one label (my own look teaches it), a name never taught reads None.

ONE SCALE: every picture is brought to the game's native 1920-wide scale (= the 1456-px reference frame x 1920/1456) by line()
(harvest.line_image's rules, own arrow mask: outlined-white text, 24 rows, 0 = ground, 1 = the line's fill; films 1280 wide are upsampled x1.5, sweep cells
x 0.66). Names, digits and every threshold below are in that scale.

THE LINE: '<name>: <life>/<max>'. The tail ': d+/d+' is parsed right to left with digit templates (Viterbi over x, +-1 px per
glyph); the colon it finds ends the name image. A tail that does not fit (cost per glyph column above TAIL_MAX) = not a name line.
Gravestone and sign boxes are navy (name_at's rule): BLUE_MAX of the line's box navy = 'other'.

STORE knowledge/named/words.json: {'scale': 1920, 'HF': 24, 'glyphs': {c: {adv, tmpl}}, 'words': [{name, w, img (hex 0-f), src}]}.
CONSTANTS: tuned on the learning side only (nameline_test.py SPLIT); sources in comments.
"""
import json, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
STORE = os.path.normpath(os.path.join(HERE, '..', 'knowledge', 'named', 'words.json'))
HF = 24                 # rows of a line image (harvest.HF)
END_GAP = 20            # px: the line ends at an ink gap wider than this (learning lines: gaps inside a line 3-17 px, a stray
                        # sprite after the line 24+)
WIDTH_TOL = 10          # px: a store name is compared only when the read name is at most this narrower than it...
EXTRA_W = 24            # ...or at most this wider (stray ink before the name: learning lines showed 0-20 px of it)
COVER = .05             # learning: a name's labels are added until each learning image is within this of one
SOFT = True             # soften name images before comparing (22 Dec, learning side: same name 90th 0.08 vs other names 1st 0.18;
                        # unsoftened 0.17 vs 0.29)
SHIFT_MAX = 8           # px: name images are compared at right-end shifts up to this (colon kept or lost: 4-6 px; rounding 1-2)
DIST_MAX = 0.30         # a name is known when its normalised distance to a store label is below this (set by `tune` on the
                        # learning side: see nameline_test.py learn; overwritten by the store's own 'dist_max' when present)
MARGIN = 0.05           # ...and the second-nearest OTHER name is at least this much farther (no coin flips between names)
GLYPH_MAX = 1.5         # a parsed glyph's cost per column above this = not a clean glyph (store's 'glyph_max' wins)
TAIL_MAX = 0.6          # mean squared error per tail pixel column above this = not a name line (store's 'tail_max' wins)
BLUE_MAX = .25          # share of navy pixels in the line's box above this = a gravestone / sign box (name_at's rule)
JIT = (-1, 0, 1)
DIGITS = '0123456789'
EXEMPLARS = 12          # aligned slices kept per glyph besides its mean (harvest.EXEMPLARS)


# ---------------------------------------------------------------- the store
def _enc(a): return ''.join('%x' % v for v in np.clip(np.round(np.asarray(a) * 15), 0, 15).astype(int).ravel())


def _dec(s, w): return (np.array([int(c, 16) for c in s], np.float32) / 15).reshape(HF, w)


class Store:
    def __init__(self, path=None):
        self.path = path or STORE; self.items = []; self.glyphs = {}; self.dist_max = DIST_MAX; self.tail_max = TAIL_MAX; self.glyph_max = GLYPH_MAX
        if os.path.exists(self.path):
            d = json.load(open(self.path, encoding='utf-8'))
            self.items = [dict(name=w['name'], img=_dec(w['img'], w['w']), src=w.get('src', '')) for w in d.get('words', [])]
            self.glyphs = {c: (int(g['adv']), (np.array([int(ch, 16) for ch in g['tmpl']], np.float32) / 15).reshape(g['shape']))
                           for c, g in d.get('glyphs', {}).items()}
            self.dist_max = d.get('dist_max', DIST_MAX); self.tail_max = d.get('tail_max', TAIL_MAX); self.glyph_max = d.get('glyph_max', GLYPH_MAX)

    def names(self): return sorted({w['name'] for w in self.items})

    def save(self, path=None):
        d = {'scale': 1920, 'HF': HF, 'made': time.strftime('%Y-%m-%d %H:%M'), 'dist_max': self.dist_max, 'tail_max': self.tail_max, 'glyph_max': self.glyph_max,
             'glyphs': {c: {'adv': a, 'shape': list(np.shape(t)), 'tmpl': _enc(t)} for c, (a, t) in self.glyphs.items()},
             'words': [{'name': w['name'], 'w': int(w['img'].shape[1]), 'img': _enc(w['img']), 'src': w.get('src', '')} for w in self.items]}
        json.dump(d, open(path or self.path, 'w', encoding='utf-8'), indent=0)

    def add(self, img, name, src=''):
        self.items.append(dict(name=name, img=np.asarray(img, np.float32), src=src))

    def match(self, img):
        """-> (name or None, dist, second-best other name's dist)."""
        w = img.shape[1]; best = {}; P = _prep(img)
        for it in self.items:
            if not -WIDTH_TOL <= w - it['img'].shape[1] <= EXTRA_W: continue
            if 'prep' not in it: it['prep'] = _prep(it['img'])
            d = name_dist(P, it['prep'])
            if d < best.get(it['name'], 9): best[it['name']] = d
        if not best: return None, 9.0, 9.0
        order = sorted(best.items(), key=lambda kv: kv[1]); n0, d0 = order[0]; d1 = order[1][1] if len(order) > 1 else 9.0
        return (n0 if d0 <= self.dist_max and d1 - d0 >= MARGIN else None), d0, d1


def _soft(a):
    """a [1 2 1] blur across and down: the films' sub-pixel phase moves strokes by half a pixel."""
    a = np.pad(a, 1); a = (a[:, :-2] + 2 * a[:, 1:-1] + a[:, 2:]) / 4
    return (a[:-2] + 2 * a[1:-1] + a[2:]) / 4


def _prep(img):
    """a name image ready to compare: softened (SOFT), its squared ink, its column profile."""
    a = _soft(img).astype(np.float32) if SOFT else np.asarray(img, np.float32)
    return a, float((a * a).sum()), a.sum(0)


def name_dist(a, b):
    """normalised squared difference of two name images (0 same, ~1 unrelated ink), both softened, best over shifts. Anchored at
    the RIGHT end (a name image ends at its colon), shifted up to SHIFT_MAX px: the colon's faint dots are kept or lost and the
    start can carry stray ink. Ink one image has and the other lacks counts in full, so 'Green Slime' stays far from 'Slime'.
    a, b: images, or _prep() of them."""
    (a, na, pa), (b, nb, pb) = [x if isinstance(x, tuple) else _prep(x) for x in (a, b)]
    m = SHIFT_MAX; W = max(a.shape[1], b.shape[1]) + 2 * m + 2
    PA = np.zeros(W, np.float32); PA[W - m - a.shape[1]:W - m] = pa
    PB = np.zeros(W + 2 * m, np.float32); PB[W - b.shape[1]:W] = pb              # b shifted by s = PB[m - s: m - s + W]
    from numpy.lib.stride_tricks import sliding_window_view
    V = sliding_window_view(PB, W)[::-1]                                          # row k = shift k - m
    best_s = int(np.argmin(((V - PA) ** 2).sum(1))) - m                          # coarse: the column profiles
    A = np.zeros((HF + 2, W), np.float32); A[1:-1, W - m - a.shape[1]:W - m] = a
    best = 9.0
    for s_ in (best_s - 1, best_s, best_s + 1):                                   # fine: the images, +-1 px across and down
        if abs(s_) > m: continue
        x0 = W - m - b.shape[1] + s_
        for dy in (-1, 0, 1):
            Ay = A[1 + dy:1 + dy + HF]
            d = (na - float((Ay[:, x0:x0 + b.shape[1]] ** 2).sum()) + float(((Ay[:, x0:x0 + b.shape[1]] - b) ** 2).sum())) / (na + nb + 1e-6)
            if d < best: best = d
    return best


# ---------------------------------------------------------------- the line
ARROW = (22, 22)        # px right of and below the pointer's tip that the pointer sprite covers (cell 1797912236.00 at 1920 scale:
                        # arrow ink x 0-22, y 0-21; the name's first letter starts at x 21, its top at y 24). harvest.line_image
                        # blanks x < 21 on every row, which cut the 'D' of 'Demon Eye' on half the flight's lines.
LEFT_CLEAR = 19         # px: nothing of the line lies left of this (first letter at 20-21: 'D' at 21 in a cell, 20 in a film)
TOP0 = 10               # the line window starts this far below the tip (harvest.line_image, gametext.HOVER)


def line(crop, ptr, s):
    """the hover line as a 24-row float image at 1920 scale (harvest.line_image's rules: outlined white, the line's own fill as
    1), with the pointer blanked only where its sprite is (ARROW) and the end cut at an ink gap over END_GAP. -> (L, xs, xe)."""
    from PIL import Image
    import harvest as hv
    a = np.asarray(crop)[..., :3]; Hh, Ww = a.shape[:2]; px, py = ptr
    x0, y0 = max(0, int(px)), max(0, int(py + TOP0 * s))
    x1, y1 = min(Ww, int(px + 440 * s)), min(Hh, int(py + 70 * s))
    if x1 - x0 < 20 or y1 - y0 < 10: return None
    f = 1.0 / s
    reg = np.asarray(Image.fromarray(np.ascontiguousarray(a[y0:y1, x0:x1])).resize(
        (int(round((x1 - x0) * f)), int(round((y1 - y0) * f))), Image.BICUBIC)).astype(np.int16)
    arrow_rows = max(0, int(round((py + ARROW[1] * s - y0) * f)))     # region rows the pointer sprite reaches
    v = reg.min(2).astype(np.float32); dark = reg.max(2) <= hv.INK_DARK
    near = dark.copy()                                                # dark within 2 px (a 5x5 box, done as rows then columns)
    for d in (1, 2): near[d:] |= dark[:-d]; near[:-d] |= dark[d:]
    nr = near.copy()
    for d in (1, 2): near[:, d:] |= nr[:, :-d]; near[:, :-d] |= nr[:, d:]
    white = (v >= 140) & near
    white[:arrow_rows + 1, :ARROW[0] + 1] = False
    cnt = white[:, ARROW[0] + 9:].sum(1)
    if cnt.max() < 4: return None
    rows = cnt >= max(2, hv.INK_ROW * cnt.max()); top = None
    for y in range(len(rows) - 6):
        if rows[y] and rows[y + 1:y + 6].sum() >= 3: top = y; break
    if top is None: return None
    t0 = max(0, top - hv.TOP_PAD)
    def band(m):
        b = m[t0:t0 + HF]
        return np.pad(b, ((0, HF - b.shape[0]), (0, 0))) if b.shape[0] < HF else b
    vb, nb, wb = band(v), band(near), band(white)
    F = float(np.percentile(vb[wb], 90)) if wb.any() else 255.0     # the line's own fill (the game pulses hover text brightness)
    img = np.clip((vb - .3 * F) / (.7 * F), 0, 1) * nb
    ar = arrow_rows + 1 - t0                                          # band rows still covered by the sprite
    if ar > 0: img[:ar, :ARROW[0] + 1] = 0
    img[:, :LEFT_CLEAR] = 0                                           # the sprite's outline bleeds below it at 720 (learning lines)
    col = (img > .5).any(0)
    xs_ = np.flatnonzero(col)
    if not len(xs_) or xs_[0] > hv.START_MAX: return None
    xs = int(xs_[0]); xe = xs
    for x in xs_[1:]:
        if x - xe - 1 > END_GAP: break
        xe = int(x)
    img = img.astype(np.float32); img[:, xe + 1:] = 0
    return img, xs, xe


def _blue(crop, ptr, s, xs, xe):
    """share of navy pixels (name_at's gravestone / sign box rule) in the box the line occupies."""
    a = np.asarray(crop)[..., :3]; px, py = ptr
    x0, x1 = int(px + xs * s), int(px + (xe + 1) * s); y0, y1 = int(py + 10 * s), int(py + 60 * s)
    reg = a[max(0, y0):max(0, y1), max(0, x0):max(0, x1)].astype(np.int16)
    if reg.size == 0: return 0.0
    blue = (reg[..., 2] >= 60) & (reg[..., 2] <= 170) & (reg[..., 0] < 50) & (reg[..., 1] < 60) & (reg[..., 2] > 2 * reg[..., 1])
    return float(blue.mean())


_GW = {}


def _by_width(glyphs, chars):
    """templates grouped by drawn width: {w: (flat exemplars (k, HF*w), their |T|^2, [(c, j, rows)])}; cached per glyph set."""
    key = (id(glyphs), chars)
    if key in _GW: return _GW[key]
    g = {}
    for c in chars:
        adv, T = glyphs[c]; T3 = T if T.ndim == 3 else T[None]
        for j in JIT:
            w = adv + j
            if w < 2: continue
            Tj = (T3[:, :, :w] if j <= 0 else np.pad(T3, ((0, 0), (0, 0), (0, j)))).reshape(len(T3), -1).astype(np.float32)
            g.setdefault(w, []).append((c, j, Tj))
    out = {}
    for w, v in g.items():
        F = np.concatenate([t for _, _, t in v]); rows = []; k = 0
        for c, j, t in v: rows.append((c, j, slice(k, k + len(t)))); k += len(t)
        out[w] = (F, (F * F).sum(1), rows)
    _GW[key] = out
    return out


def _costs(L, glyphs, chars):
    """{(c, j): cost of glyph c ENDING at each x (exclusive end) with advance adv+j}: squared difference to the nearest of the
    glyph's exemplars (|W|^2 - 2 W.T + |T|^2: one matrix product per drawn width)."""
    from numpy.lib.stride_tricks import sliding_window_view
    n = L.shape[1]; out = {}; G = _by_width(glyphs, chars)
    wmax = max(G); Lp = np.zeros((HF, n + wmax + 2), np.float32); Lp[:, wmax:wmax + n] = L
    for w, (F, F2, rows) in G.items():
        Wn = sliding_window_view(Lp[:, wmax - w:], (HF, w))[0][:n + 2].reshape(-1, HF * w)   # window k covers L[k-w:k]
        cst = (Wn * Wn).sum(1)[:, None] - 2 * (Wn @ F.T) + F2[None]
        for c, j, sl in rows: out[(c, j)] = cst[:, sl].min(1)
    return out


END_GAP_MIN = 5         # px blank after a place the parse may end (digits of one number stand 0-3 px apart)
END_SLACK = 1.3         # a parse ending further right is kept unless its cost per column is over this x the best one's
TAIL_W = 120            # px: ': 9999/9999' is about 100 px wide at 1920 scale (glyph advances 3-10)


def tail(L, xs, xe, glyphs, ends=4, glyph_max=None):
    """parse ': life/max' right to left. The line may carry stray ink after it (a sprite, a health bar): the parse ends at the
    last ink run followed by a blank gap, or, when a glyph of that parse is unlike its template (cost per column above glyph_max:
    stray ink read as digits), at one of the `ends` - 1 such runs before it.
    -> (first digit's x, life, max, cost per column, end, worst glyph's cost per column) or None. The name image is the ink left of the first digit (the colon
    stays in it: where the colon ends and the space begins is not well defined at 720, the first digit's start is)."""
    if not glyphs: return None
    col = (L > .5).any(0)
    runs = [x + 1 for x in range(xs, xe + 1) if col[x] and not col[x + 1:x + 1 + END_GAP_MIN].any()]   # ink followed by a gap
    cands = []
    for e_ink in runs[::-1][:ends]:
        if e_ink - xs < 30: break
        o = max(xs, e_ink - TAIL_W)
        r = _tail(L[:, o:e_ink + 6], max(0, xs - o), e_ink - 1 - o, glyphs)
        if r is None: continue
        r = (r[0] + o, r[1], r[2], r[3], e_ink, r[4])
        if glyph_max is not None and r[5] <= glyph_max: return r        # the rightmost end whose every glyph looks like one
        cands.append(r)
    if not cands: return None
    return min(cands, key=lambda r: r[5])                              # none clean: the least bad (its digits then read None)


def _tail(L, xs, xe, glyphs):
    """Viterbi right to left over ': d{1,4}/d{1,4}' ending within 0-3 px after the ink end xe. -> (digit_x, life, max, per)."""
    n = L.shape[1] + 2; INF = 1e18
    C = _costs(L, glyphs, DIGITS + '/: ')
    groups = {}
    for chars in (DIGITS, '/', ' ', ':'):
        keys = [(c, j) for c in chars for j in JIT if (c, j) in C]; byw = {}
        for ki, (c, j) in enumerate(keys): byw.setdefault(glyphs[c][0] + j, []).append(ki)
        groups[chars] = (keys, [(w, np.array(ks), np.stack([C[keys[k]][:n] for k in ks])) for w, ks in byw.items()])
    def step(prev, chars):
        """prev[x] = cost of the parse right of x; a glyph ending at x: new[x - adv] = prev[x] + cost; arg = (key, advance)."""
        keys, G = groups[chars]; new = np.full(n, INF); arg = np.full((n, 2), -1, np.int32)
        for w, ks, M in G:                                     # one array operation per drawn width
            cand = prev[None, w:] + M[:, w:n]; k = cand.argmin(0); cv = cand[k, np.arange(n - w)]
            ok = cv < new[:n - w]
            new[:n - w][ok] = cv[ok]; arg[:n - w][ok, 0] = ks[k[ok]]; arg[:n - w][ok, 1] = w
        return new, arg, keys
    def digits(prev):
        """1-4 digits: the cheapest count at each x. -> (cost, which count, [step args])"""
        cs, hs = [], []; cur = prev
        for k in range(4):
            cur, arg, keys = step(cur, DIGITS); cs.append(cur); hs.append((arg, keys))
        cs = np.stack(cs); k = cs.argmin(0); return cs[k, np.arange(n)], k, hs
    end = np.full(n, INF); end[xe + 1:min(n, xe + 5)] = 0.0   # the last digit's advance passes its ink by 0-3 px
    M, kM, hM = digits(end)
    S, aS, kS = step(M, '/')
    Lf, kL, hL = digits(S)
    P, aP, kP = step(Lf, ' ')
    Co, aC, kC = step(P, ':')
    lo = xs + 8                                                # a name is at least one letter wide
    if lo >= xe: return None
    per = Co[lo:xe] / np.maximum(1, xe + 1 - np.arange(lo, xe))
    x = lo + int(np.argmin(per))
    if Co[x] >= INF: return None
    seq = []; gcost = []; pos = x
    def take(arg, keys):
        nonlocal pos
        ki, w = arg[pos]
        if ki < 0: raise ValueError
        c = keys[ki][0]; seq.append(c)
        if c != ' ': gcost.append(float(C[keys[ki]][pos + w]) / w)
        pos += w
    try:
        take(aC, kC); take(aP, kP); d0 = pos             # d0: where the first digit starts
        for k in range(kL[pos], -1, -1): take(*hL[k])
        take(aS, kS)
        for k in range(kM[pos], -1, -1): take(*hM[k])
        a, b = ''.join(seq)[2:].split('/'); return d0, int(a), int(b), float(per[x - lo]), float(max(gcost))
    except (ValueError, IndexError):
        return None


def name_image(L, xs, x_digit):
    """the name's ink: from the line's start to the last ink column left of the first digit (colon included). The parse's digit
    start can be off by a few px (learning lines: half a digit kept); the cut goes to the widest blank gap near it (the space
    after the colon, 4-7 px blank), which the ink itself places."""
    col = (L > .35).any(0); lo, hi = max(xs + 4, x_digit - 12), min(L.shape[1], x_digit + 6)
    best, run, start = (0, x_digit), 0, None
    for x in range(lo, hi):
        if not col[x]:
            if run == 0: start = x
            run += 1
            if run > best[0]: best = (run, start)
        else: run = 0
    if best[0] >= 3: x_digit = best[1]
    img = L[:, xs:x_digit]; ink = np.flatnonzero((img > .35).any(0))
    return img[:, :ink[-1] + 1] if len(ink) else None


def read_crop(crop, ptr, s, store=None):
    """read with a known scale s (picture px per 1920-scale px). store: a Store, a path, or None (the default store)."""
    st = store if isinstance(store, Store) else _store(store)
    r = line(crop, ptr, s)
    if r is None: return None
    L, xs, xe = r; px, py = ptr
    box = (int(px + xs * s), int(py + 10 * s), int(px + (xe + 1) * s), int(py + 40 * s))
    out = dict(kind='other', name=None, known=False, life=None, max=None, box=box, dist=9.0, crop=None, img=None)
    if _blue(crop, ptr, s, xs, xe) > BLUE_MAX: out['why'] = 'navy box'; return out
    t = tail(L, xs, xe, st.glyphs, glyph_max=st.glyph_max)
    if t is None or t[3] > st.tail_max: out['why'] = 'no life/max'; out['tail'] = t and round(t[3], 3); return out
    cx, life, mx, per = t[:4]
    img = name_image(L, xs, cx)
    if img is None: out['why'] = 'empty name'; return out
    name, d0, d1 = st.match(img)
    sure = t[5] <= st.glyph_max and life <= mx                     # a creature's life never exceeds its max (the game's line)
    out.update(kind='name', name=name, known=name is not None, life=life if sure else None, max=mx if sure else None,
               dist=round(d0, 3), dist2=round(d1, 3), tail=round(per, 3), glyph=round(t[5], 3), img=img)
    out['crop'] = np.asarray(crop)[max(0, box[1]):box[3], max(0, box[0]):box[2]]
    return out


_ST = {}


def _store(path=None):
    p = path or STORE; m = os.path.getmtime(p) if os.path.exists(p) else 0
    if p not in _ST or _ST[p][0] != m: _ST[p] = (m, Store(p))
    return _ST[p][1]


def read(picture_rgb, pointer_xy, store=None):
    """the name line beside the pointer in a whole picture (any 16:9 size); only a window round the pointer is used."""
    a = np.asarray(picture_rgb); H, W = a.shape[:2]; s = W / 1920.0; px, py = pointer_xy
    x0, y0, x1, y1 = int(max(0, px - 8 * s)), int(max(0, py)), int(min(W, px + 470 * s)), int(min(H, py + 80 * s))
    r = read_crop(a[y0:y1, x0:x1], (px - x0, py - y0), s, store)
    if r is not None:
        b = r['box']; r['box'] = (b[0] + x0, b[1] + y0, b[2] + x0, b[3] + y0)
    return r


def teach(crop_or_read, name, store=None, src='taught'):
    """one labelled name image into the store. A read() result (its name image), or a crop with the pointer at (0, 0) at 1920 scale."""
    st = store if isinstance(store, Store) else Store(store)
    if isinstance(crop_or_read, dict):
        img = crop_or_read.get('img')
        if img is None: raise ValueError('this read holds no name image (kind %r)' % crop_or_read.get('kind'))
    else:
        r = read_crop(crop_or_read, (0, 0), 1.0, st)
        if r is None or r.get('img') is None: raise ValueError('no name line in this crop')
        img = r['img']
    st.add(img, name, src); st.save()
    return st


# ---------------------------------------------------------------- learning (learning side only: nameline_test.SPLIT)
def learn_glyphs(lines, rounds=6, say=print):
    """digit / '/' / ':' templates from labelled lines [(L, xs, xe, life, max)] by right-anchored forced alignment (EM)."""
    adv = {d: 10 for d in DIGITS}; adv.update({'1': 6, '/': 8, ':': 5, ' ': 8})   # first guesses measured on a clean cell line
    init = dict(adv)                                                                # (runs/nameline/lines.png; harvest's ':' 5, ' ' 8)
    G = {c: (a, np.zeros((HF, a), np.float32)) for c, a in adv.items()}
    # first templates: glyphs laid right to left from the ink end at the guessed advances
    acc = {c: [] for c in adv}
    for L, xs, xe, life, mx in lines:
        txt = ': %d/%d' % (life, mx); x = xe + 2
        for c in reversed(txt):
            x -= adv[c]
            if x >= 0: acc[c].append(L[:, x:x + adv[c]])
    G = {c: (adv[c], np.mean(v, 0) if v else np.zeros((HF, adv[c]), np.float32)) for c, v in acc.items()}
    G[' '] = (adv[' '], np.zeros((HF, adv[' ']), np.float32))
    for rnd in range(rounds):
        acc = {c: [] for c in adv}; steps = {c: [] for c in adv}
        for L, xs, xe, life, mx in lines:
            pos = align_tail(L, xe, ': %d/%d' % (life, mx), G, jit=(-2, -1, 0, 1, 2) if rnd < rounds - 2 else JIT)
            if pos is None: continue
            for (c, x0, w) in pos: acc[c].append(L[:, x0:x0 + w]); steps[c].append(w)
        for c in adv:
            if c == ' ': continue
            a = int(round(float(np.median(steps[c])))) if steps[c] else G[c][0]
            a = min(max(a, init[c] - 2), init[c] + 2)                                # EM may not run away
            v = [s_[:, :a] for s_ in acc[c] if s_.shape[1] >= a]
            G[c] = (a, np.mean(v, 0).astype(np.float32) if v else G[c][1])
        if steps[' ']:
            a = min(max(int(round(float(np.median(steps[' '])))), init[' '] - 2), init[' '] + 2); G[' '] = (a, np.zeros((HF, a), np.float32))
    rng = np.random.RandomState(0); acc = {c: [] for c in adv}
    for L, xs, xe, life, mx in lines:
        pos = align_tail(L, xe, ': %d/%d' % (life, mx), G)
        if pos is None: continue
        for (c, x0, w) in pos:
            seg = L[:, x0:x0 + G[c][0]]
            if seg.shape[1] == G[c][0] and c != ' ': acc[c].append(seg)
    for c, v in acc.items():                   # the mean blurs the films' sub-pixel phases; exemplars keep them (harvest's lesson)
        if v: G[c] = (G[c][0], np.stack([G[c][1]] + [v[k] for k in rng.permutation(len(v))[:EXEMPLARS]]).astype(np.float32))
    say('glyph advances: %s' % {c: G[c][0] for c in sorted(G)})
    return G


def align_tail(L, xe, txt, G, jit=JIT):
    """forced right-anchored alignment of a known tail text -> [(char, x0, width)] left to right, or None."""
    cur = {e: (0.0, []) for e in range(xe + 1, xe + 5)}
    for c in reversed(txt):
        adv, T = G[c]; nxt = {}
        for x, (c0, path) in cur.items():
            for j in jit:
                w = adv + j; x0 = x - w
                if w < 2 or x0 < 0: continue
                T3 = T if T.ndim == 3 else T[None]; seg = L[:, x0:x]
                Tw = T3[:, :, :w] if T3.shape[2] >= w else np.pad(T3, ((0, 0), (0, 0), (0, w - T3.shape[2])))
                cc = c0 + float(((seg[None] - Tw) ** 2).sum((1, 2)).min())
                if x0 not in nxt or nxt[x0][0] > cc: nxt[x0] = (cc, [(c, x0, w)] + path)
        if not nxt: return None
        cur = dict(sorted(nxt.items(), key=lambda kv: kv[1][0])[:40])
    return min(cur.values(), key=lambda v: v[0])[1]



def learn_store(fix, path=None, per_name=6, say=print):
    """the store from scratch, from the LEARNING side of the fixture only (nameline_test.SPLIT): digit glyphs from every learning
    name line with life and max; up to per_name name images per name (spread over sources); dist_max and tail_max set from the
    learning lines' own distances."""
    learn = [e for e in fix if e['side'] == 'learn']
    assert all(e['side'] == 'learn' for e in learn)
    lines = []
    for e in learn:
        if e['kind'] != 'name' or e['life'] is None or e['max'] is None: continue
        r = line(e['crop'], e['ptr'], e['s'])
        if r is not None: lines.append((r[0], r[1], r[2], e['life'], e['max'], e))
    st = Store(path or STORE + '.new'); st.items = []
    st.glyphs = learn_glyphs([l[:5] for l in lines], say=say)
    # name images: cut exactly as read_crop cuts them; kept only where the tail read the true life/max (the cut is then right)
    gc = []
    for L, xs, xe, life, mx, e in lines:
        t = tail(L, xs, xe, st.glyphs, ends=1)
        if t is not None and (t[1], t[2]) == (life, mx): gc.append(t[5])
    st.glyph_max = float(np.percentile(gc, 97)) * 1.2                  # the worst glyph of right parses, with room
    say('worst glyph cost per column on right parses: %s -> glyph_max %.3f' % (np.percentile(gc, [50, 90, 97, 100]).round(3), st.glyph_max))
    imgs = {}
    for L, xs, xe, life, mx, e in lines:
        t = tail(L, xs, xe, st.glyphs, ends=1)
        if t is None or (t[1], t[2]) != (life, mx): continue
        img = name_image(L, xs, t[0])
        if img is not None: imgs.setdefault(e['name'], []).append((img, e['src'] + ':' + e['id']))
    rng = np.random.RandomState(0)
    for nm, v in sorted(imgs.items()):
        # farthest first: a random first label, then the learning image least like any label picked so far (covers the films'
        # blur, the cells' sharpness, stray ink), until per_name labels or every image is within half the other-name gap
        pick = [v[rng.randint(len(v))]]
        while len(pick) < per_name:
            far = [(min(name_dist(im, p[0]) for p in pick), k) for k, (im, src) in enumerate(v)]
            dmax, k = max(far)
            if dmax < COVER: break
            pick.append(v[k])
        for im, src in pick: st.add(im, nm, src)
    # thresholds from the learning lines: tail cost of name lines vs other text; name distances same vs other name
    tails_name, tails_other, same, other = [], [], [], []
    for e in learn:
        r = line(e['crop'], e['ptr'], e['s'])
        if r is None or e['kind'] == 'empty': continue
        t = tail(r[0], r[1], r[2], st.glyphs, glyph_max=st.glyph_max)
        (tails_name if e['kind'] == 'name' else tails_other).append(t[3] if t else 9.0)
        if e['kind'] == 'name' and t:
            img = name_image(r[0], r[1], t[0])
            if img is None: continue
            for it in st.items:
                if not -WIDTH_TOL <= img.shape[1] - it['img'].shape[1] <= EXTRA_W: continue
                (same if it['name'] == e['name'] else other).append(name_dist(img, it['img']))
    tn, to = np.array(tails_name), np.array(tails_other)
    say('tail cost per column: name lines %s; other text %s' % (np.percentile(tn, [50, 90, 99, 100]).round(3), np.percentile(to, [0, 1, 10, 50]).round(3) if len(to) else '-'))
    sa, ot = np.array(same), np.array(other)
    say('name distance: same name %s (50/90/99/max); other names %s (min/1/10/50)' % (np.percentile(sa, [50, 90, 99, 100]).round(3),
        np.percentile(ot, [0, 1, 10, 50]).round(3) if len(ot) else '-'))
    # the cut-offs sit halfway between the two kinds' robust edges (90th of the same kind, 5th of the other), so a few mislabelled
    # learning lines cannot move them far
    if len(to): st.tail_max = float((np.percentile(tn, 95) + np.percentile(to, 5)) / 2)
    if len(ot): st.dist_max = float(min((np.percentile(sa, 90) + np.percentile(ot, 5)) / 2, .6 * np.percentile(ot, 1)))
    # never confidently wrong comes first: the cut-off stays well under the nearest other-name distances seen
    say('store: %d labels of %d names; tail_max %.3f, dist_max %.3f' % (len(st.items), len(st.names()), st.tail_max, st.dist_max))
    st.save(path or STORE)
    return st


def teach_unseen(fix, st, say=print):
    """held-out names the store never learned: ONE label each from the learning side if one exists there (never held out)."""
    known = set(st.names()); held = {e['name'] for e in fix if e['side'] == 'held' and e['kind'] == 'name'} - known
    for nm in sorted(held):
        src = [e for e in fix if e['side'] == 'learn' and e['name'] == nm]
        if not src: say('  %s: no label on the learning side, stays unknown' % nm); continue
        e = src[0]; r = read_crop(e['crop'], e['ptr'], e['s'], st)
        if r and r.get('img') is not None: st.add(r['img'], nm, 'taught:' + e['id']); say('  %s: taught from %s' % (nm, e['id']))
    return st

if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['read'] and len(a) == 4:
        from PIL import Image
        pic = np.asarray(Image.open(a[1]).convert('RGB')); t0 = time.perf_counter()
        r = read(pic, (float(a[2]), float(a[3]))); ms = (time.perf_counter() - t0) * 1000
        print('%.1f ms' % ms, None if r is None else {k: v for k, v in r.items() if k not in ('crop', 'img')})
    elif a[:1] == ['test']:
        import nameline_test; nameline_test.main(['', 'test'])
    else:
        print(__doc__)
