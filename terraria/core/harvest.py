"""core/harvest.py   The game names what the pointer touches ("Goblin Sorcerer: 17/40"): every such moment in the films with a key log
is a named, located look at a thing, with its true life, at no labelling cost. Offline only: reads films and key logs, sends no input,
never starts the game. Never opens player_04 (an exam world, off limits).

    harvest.py scan [FILM ...]      decode each film's key frames (about 1 a second: the recorder puts one every 1-2 s, measured
                                    22 Dec on player_10/12, claude_01/29/61), keep the moments name_at says the game is naming
                                    something at the pointer; save a crop round the pointer and the hover box. Resumable: a film
                                    with a .done mark is skipped, a half-done film goes on after its last second. 2 processes.
    harvest.py read                 read every stored hover box (Hover, below) -> knowledge/named/index.json + kinds table
    harvest.py sheet WHAT [N SEED FILMS]   contact sheets for reading by eye -> runs/harvest/sheet_WHAT_k.jpg + ids:
                                    WHAT = learn | unread | unreadc (creature-like unread) | test (held-out stretches only)
    harvest.py label WHAT i=text .. the lines of the last WHAT sheet as read by eye ('-' = not readable) -> hover_labels.json
                                    (learn/unread/unreadc) or eye_test.json (test). The two never mix (learn refuses).
    harvest.py learn                learn the font's templates from hover_labels.json -> knowledge/named/hover_ocr.json
    harvest.py cross                2-fold cross-check on the learning labels (choosing settings without the held-out set)
    harvest.py score [FILE]         reading accuracy on the held-out lines read by eye (eye_test.json); failures -> fail_*.jpg
    harvest.py table                the kinds table from index.json -> runs/harvest/kinds.txt
    harvest.py truth                knowledge/named/truth/FILM.json: hurt creatures in replay.py's truth format
    harvest.py bars [N]             marks.bars on N hurt-creature moments it never saw: found within 4 tiles, fill error vs life/max
    harvest.py words                names seen, which are readable, which words no label taught

READING (Hover): the hover line is white text with a dark outline in the game's sprite font. At 720 (films) the strokes are 1-2 px
and letters touch through a 1 px outline, so letter-by-letter cutting failed: gametext's glyph store (binary shapes of cut pieces)
read 12 % of unseen lines in a 2-fold cross-check of 130 labels (22 Dec, this file's history). A sprite font draws each letter
with a fixed advance and no pair kerning, so a line is a row of letter templates laid end to end: Hover learns one grey template
per letter (as wide as its advance, at 1080 scale) from labelled lines by forced alignment (EM from advances guessed by least
squares on line widths), and reads a line by the cheapest row of templates (Viterbi over x, +-1 px per letter for the film's
rounding). A letter whose cost per column is above 1.5 x the 99th percentile of the learning lines' own letters reads '?'.

STORE  knowledge/named/
    films/FILM.jsonl     one row per named moment: t, pointer (film px), use held, picture mean, crop file names
    crops/FILM/TTTTT.jpg the picture round the pointer, CROP_TILES (12 x 8 tiles) at the film's own size, pointer in the middle
    text/FILM/TTTTT.png  the hover box from the pointer (gametext.HOVER at film scale) + PAD px, as decoded (lossless)
    index.json           every moment with its reading: name, life, max, kind, unhurt, dark, near

CONSTANTS: source in each comment.
"""
import glob, json, os, re, sys, time
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
VID = "E:/Claude Play Games/videos"
BANNED = "player_04"
NAMED = os.path.normpath(os.path.join(HERE, '..', 'knowledge', 'named'))
SHEETS = os.path.join(HERE, 'runs', 'harvest')

TILE_FRAC = 1 / 120.0     # a tile = width / 120 (name_at.creatures, replay; run 2 measured 10.667 px a tile at 1280: dig catalogue D)
CROP_TILES = (12, 8)      # the crop round the pointer, tiles wide x tall (the task: about 12 x 8 tiles)
PAD = 4                   # px kept round the hover box (the glyph finder needs the dark outline beyond the box edge)
NEAR_TILES = 12           # 'near my body': replay.NEAR / the pass mark's 'within 12 tiles of me'
BODY_Y = 534 / 1080.0     # the body's middle on a whole screen (marks.geom, kill_cam: y 534 of 1080), x = the middle
DARK = 20                 # picture mean (0-255, the top 14 % UI band left out) below this = dark. Source: dig catalogue lum
                          # samples of the 74 films: night/cave pictures 3-13, lit 22-93 (one lit cave 17.7); checked on the
                          # harvest's own histogram in `read` (printed)
TOWN_MAX = 250            # every town NPC has 250 life (Terraria NPC data; seen: 'Connor: 250/250' Guide, 'Garrett: 250/250')
CRITTER_MAX = 5           # critters (bunny, bird, squirrel, worm, frog, mouse, butterfly, firefly...) have 5 life (Terraria NPC data;
                          # seen 'Bunny: 5/5' in gametext's 085005 look)
TEST_STRETCHES = {        # held out from learning: the reading accuracy is scored only here (chosen before any reading)
    'player_12': [(852, 1160), (1665, 1750)],   # Goblin Army by day; Eye of Cthulhu at night (run 2)
    'player_09': [(540, 700)],                  # Eye of Cthulhu at night (run 1)
    'player_10': [(3000, 3600)],                # spider cave, jungle, caverns (dark)
    'claude_61': [(0, 1e9)],                    # my own film, night and caves, townspeople
}
UNSEEN_BY_MARKS = ('claude_38', 'claude_59', 'claude_64')   # marks.py was built/scored on these (marks_test.py): excluded from the bar check


def held_out(film, t):
    return any(a <= t <= b for a, b in TEST_STRETCHES.get(film, ()))


def films():
    """films with a key log, player_04 never."""
    out = []
    for p in sorted(glob.glob(os.path.join(VID, '*.mkv'))):
        n = os.path.basename(p)[:-4]
        if BANNED in n or not os.path.exists(p[:-4] + '.jsonl'): continue
        out.append(n)
    return out


def _keylog(film):
    import dig
    return dig.keylog(film)


# ---------------------------------------------------------------- scan
def scan(film):
    import av, bisect, name_at
    if BANNED in film: raise SystemExit("player_04 is off limits")
    fdir = os.path.join(NAMED, 'films'); os.makedirs(fdir, exist_ok=True)
    done = os.path.join(fdir, film + '.done'); rows_p = os.path.join(fdir, film + '.jsonl')
    if os.path.exists(done): return film, 'done before'
    last = -1.0
    if os.path.exists(rows_p):
        for ln in open(rows_p, encoding='utf-8'):
            try: last = max(last, json.loads(ln)['t'])
            except ValueError: pass
        prog = rows_p + '.at'
        if os.path.exists(prog): last = max(last, float(open(prog).read() or -1))
    rows = _keylog(film); ts = [r[0] for r in rows]
    cdir = os.path.join(NAMED, 'crops', film); tdir = os.path.join(NAMED, 'text', film)
    os.makedirs(cdir, exist_ok=True); os.makedirs(tdir, exist_ok=True)
    c = av.open(os.path.join(VID, film + '.mkv')); st = c.streams.video[0]
    st.thread_type = 'AUTO'; st.codec_context.skip_frame = 'NONKEY'
    if last > 3: c.seek(int((last - 2) / st.time_base), stream=st, backward=True)
    n = found = 0; t0 = time.time(); out = open(rows_p, 'a', encoding='utf-8'); tlast = last
    for fr in c.decode(st):
        if fr.pts is None: continue
        t = float(fr.pts * st.time_base)
        if t <= last + 1e-3: continue
        n += 1; tlast = t
        if n % 200 == 0:
            out.flush(); open(rows_p + '.at', 'w').write('%.2f' % t)
        if t < ts[0] - .5 or t > ts[-1] + .5: continue          # no key log here: pointer unknown
        i = min(max(bisect.bisect_left(ts, t), 0), len(rows) - 1)
        if i > 0 and abs(ts[i - 1] - t) < abs(ts[i] - t): i -= 1
        if abs(ts[i] - t) > .25: continue                       # key log gap (recorder pause): pointer unknown
        _, ks, mx, my = rows[i]
        if abs(mx) > .5 or abs(my) > .5: continue               # pointer off the picture
        a = fr.to_ndarray(format='rgb24'); H, W = a.shape[:2]
        px, py = (mx + .5) * W, (my + .5) * H                   # dig.py: mouse = share of the picture from its middle
        _, im = name_at.name_at(a, (px, py))
        if im is None: continue
        found += 1; key = '%05d' % int(round(t * 10))
        T = W * TILE_FRAC; cw, ch = int(round(CROP_TILES[0] * T)), int(round(CROP_TILES[1] * T))
        cx0, cy0 = int(round(px - cw / 2)), int(round(py - ch / 2))
        crop = np.zeros((ch, cw, 3), np.uint8)                  # pointer stays in the middle; outside the picture = black
        sx0, sy0, sx1, sy1 = max(0, cx0), max(0, cy0), min(W, cx0 + cw), min(H, cy0 + ch)
        crop[sy0 - cy0:sy1 - cy0, sx0 - cx0:sx1 - cx0] = a[sy0:sy1, sx0:sx1]
        Image.fromarray(crop).save(os.path.join(cdir, key + '.jpg'), quality=92)
        import gametext
        s = W / 1920.0; hb = gametext.HOVER
        bx0, by0 = max(0, int(px + hb[0] * s) - PAD), max(0, int(py + hb[1] * s) - PAD)
        bx1, by1 = min(W, int(px + hb[2] * s) + PAD), min(H, int(py + hb[3] * s) + PAD)
        Image.fromarray(np.ascontiguousarray(a[by0:by1, bx0:bx1])).save(os.path.join(tdir, key + '.png'))
        lum = float(a[int(.14 * H):].mean())
        rec = {'film': film, 't': round(t, 2), 'key': key, 'W': W, 'H': H, 'ptr': [round(px, 1), round(py, 1)],
               'use': 'use' in ks, 'lum': round(lum, 1), 'crop_at': [cx0, cy0], 'text_at': [bx0, by0], 'scale': s}
        out.write(json.dumps(rec) + '\n')
    c.close(); out.close()
    open(done, 'w').write(json.dumps({'pictures': n, 'named': found, 'last_t': round(tlast, 1), 's': round(time.time() - t0)}))
    return film, '%d pictures, %d named, %.0f s' % (n, found, time.time() - t0)


def scan_all(names=None, procs=2):
    import multiprocessing as mp
    fl = names or films()
    sizes = {f: os.path.getsize(os.path.join(VID, f + '.mkv')) for f in fl}
    fl = sorted(fl, key=lambda f: -sizes[f])                    # long films first: the two processes end together
    t0 = time.time()
    with mp.Pool(procs) as p:
        for film, msg in p.imap_unordered(scan, fl):
            print('%6.0f s  %s: %s' % (time.time() - t0, film, msg), flush=True)
    print('scan done in %.0f s' % (time.time() - t0))


# ---------------------------------------------------------------- read
def moments():
    out = []
    for p in sorted(glob.glob(os.path.join(NAMED, 'films', '*.jsonl'))):
        for ln in open(p, encoding='utf-8'):
            try: out.append(json.loads(ln))
            except ValueError: pass
    return out


def text_picture(m):
    return np.asarray(Image.open(os.path.join(NAMED, 'text', m['film'], m['key'] + '.png')).convert('RGB'))


def kind_of(r, m):
    """creature / townsperson / critter / boss... from the reading alone:
    a line 'Name: life/max' is a living thing; max == TOWN_MAX and a one-word name = townsperson (their given names; enemies with
    250 life have two-word names in the early game, e.g. none seen); max <= CRITTER_MAX = critter; else creature.
    No 'life/max' and a name: item or tile ('item' when the pointer is in the bag's corner: x < 45 %, y < 32 %, dig.hoverscan)."""
    if r is None: return 'none'
    if r['unknown'] or not r['text']: return 'unread'
    if r['max'] is not None:
        if r['max'] == TOWN_MAX and len(r['name'].split()) == 1: return 'townsperson'
        if r['max'] <= CRITTER_MAX: return 'critter'
        return 'creature'
    px, py = m['ptr'][0] / m['W'], m['ptr'][1] / m['H']
    return 'item_in_bag' if (px < .45 and py < .32) else 'item_or_tile'


def read_all():
    H = Hover()
    ms = moments(); idx = []; t0 = time.time()
    for m in ms:
        r = read_line(m, H)
        k = kind_of(r, m)
        W, H = m['W'], m['H']; T = W * TILE_FRAC
        dx, dy = (m['ptr'][0] - W / 2) / T, (BODY_Y * H - m['ptr'][1]) / T
        e = dict(m, text=r and r['text'], name=r and r['name'], life=r and r['life'], max=r and r['max'], kind=k,
                 dark=m['lum'] < DARK, dx=round(dx, 1), dy=round(dy, 1),
                 near=(dx * dx + dy * dy) ** .5 <= NEAR_TILES, held_out=held_out(m['film'], m['t']))
        e['unhurt'] = (e['life'] == e['max']) if e['max'] else None
        idx.append(e)
    json.dump({'made': time.strftime('%Y-%m-%d %H:%M'), 'n': len(idx), 'moments': idx}, open(os.path.join(NAMED, 'index.json'), 'w'), indent=0)
    print('read', len(idx), 'moments in %.0f s' % (time.time() - t0))
    lum = np.array([e['lum'] for e in idx]); h, b = np.histogram(lum, bins=[0, 5, 10, 15, 20, 25, 30, 40, 60, 80, 120, 256])
    print('picture mean histogram (DARK = %d):' % DARK, list(zip(b[:-1].astype(int).tolist(), h.tolist())))
    table(idx)
    return idx


def load_index():
    return json.load(open(os.path.join(NAMED, 'index.json')))['moments']


def table(idx=None, out=True):
    idx = idx or load_index()
    from collections import Counter, defaultdict
    kc = Counter(e['kind'] for e in idx)
    lines = ['moments by kind: ' + ', '.join('%s %d' % kv for kv in kc.most_common())]
    g = defaultdict(list)
    for e in idx:
        if e['kind'] in ('creature', 'townsperson', 'critter'): g[(e['kind'], e['name'])].append(e)
    lines.append('%-12s %-26s %5s %6s %5s %5s  %s' % ('kind', 'name', 'n', 'unhurt', 'dark', 'near', 'films'))
    for (k, n), es in sorted(g.items(), key=lambda kv: -len(kv[1])):
        fl = Counter(e['film'].replace('player_', 'p').replace('claude_', 'c') for e in es)
        lines.append('%-12s %-26s %5d %6d %5d %5d  %s' % (k, n[:26], len(es), sum(bool(e['unhurt']) for e in es),
                     sum(e['dark'] for e in es), sum(e['near'] for e in es), ' '.join('%s:%d' % kv for kv in fl.most_common(6))))
    s = '\n'.join(lines)
    os.makedirs(SHEETS, exist_ok=True); open(os.path.join(SHEETS, 'kinds.txt'), 'w', encoding='utf-8').write(s + '\n')
    if out: print(s)
    return s


# ---------------------------------------------------------------- learning the hover letters (labels by eye)
LABELS = os.path.join(NAMED, 'hover_labels.json')      # {"FILM@KEY": "text read by eye"}: the learning set
EYE_TEST = os.path.join(NAMED, 'eye_test.json')        # {"FILM@KEY": "text read by eye"}: held out, scored only


def _mid(film, key):
    return '%s@%s' % (film, key)


def by_id():
    return {_mid(m['film'], m['key']): m for m in moments()}


# ---------------------------------------------------------------- the hover reader (templates of the game's font)
OCR = os.path.join(NAMED, 'hover_ocr.json')
HF = 24                # rows of the line image at 1080 scale: 2 px above the cap top + cap 14-15 + descender 5 (player_12 896 s x1.5)
TOP_PAD = 2
INK_DARK = 80          # outline pixel: max channel <= 80 (name_at BLACK 70, a little looser after the film's scaling)
INK_ROW = .2           # a text row holds >= this share of the fullest row's outlined-white pixels (claude_60 183 s: an item
                       # icon above the line joins it at '>= 2 px'; text rows hold 30-80 px at 720, icon rows 5-15)
ARROW_END = 21         # px at 1080 right of the tip: the pointer's arrow ends here, the text starts 22-35 px right (player_12)
START_MAX = 70         # px at 1080: the line's first letter starts at most this far right of the tip
JIT = (-1, 0, 1)       # a letter's advance at 1080 is a whole pixel; a 720 film rounds positions: +-1 px
EXEMPLARS = 12         # slices kept per letter (cost grows with it; 12 covers the 3 phases several times)
TRAIN_JIT = (-3, -2, -1, 0, 1, 2, 3)   # learning's first rounds: the first advances are guesses (from letters standing apart)


def line_image(a, pointer, scale):
    """the hover line beside the pointer as a float image HF rows high at 1080 scale (0 = background, 1 = the text's fill),
    outlined white only (bright ground away from an outline is 0). -> (img, x_start, x_end) or None."""
    from PIL import Image
    a = np.asarray(a)[..., :3]; Hh, Ww = a.shape[:2]; px, py = pointer
    x0, y0 = max(0, int(px)), max(0, int(py + 10 * scale))
    x1, y1 = min(Ww, int(px + 440 * scale)), min(Hh, int(py + 70 * scale))
    if x1 - x0 < 20 or y1 - y0 < 10: return None
    f = 1.0 / scale
    reg = np.asarray(Image.fromarray(np.ascontiguousarray(a[y0:y1, x0:x1])).resize(
        (int(round((x1 - x0) * f)), int(round((y1 - y0) * f))), Image.BICUBIC)).astype(np.int16)
    v = reg.min(2).astype(float); dark = reg.max(2) <= INK_DARK; near = np.zeros_like(dark)
    for dy in (-2, -1, 0, 1, 2):
        for dx in (-2, -1, 0, 1, 2): near |= np.roll(np.roll(dark, dy, 0), dx, 1)
    white = (v >= 140) & near                           # name_at's outlined white (170 there, 140 after the film's scaling)
    cnt = white[:, ARROW_END + 9:].sum(1)
    if cnt.max() < 4: return None
    rows = cnt >= max(2, INK_ROW * cnt.max()); top = None
    for y in range(len(rows) - 6):
        if rows[y] and rows[y + 1:y + 6].sum() >= 3: top = y; break    # the first row of the topmost line
    if top is None: return None
    t0 = max(0, top - TOP_PAD); band = v[t0:t0 + HF]; nb = near[t0:t0 + HF]
    if band.shape[0] < HF: band = np.pad(band, ((0, HF - band.shape[0]), (0, 0))); nb = np.pad(nb, ((0, HF - nb.shape[0]), (0, 0)))
    wb = white[t0:t0 + HF] if white[t0:t0 + HF].shape[0] == HF else np.pad(white[t0:t0 + HF], ((0, HF - white[t0:t0 + HF].shape[0]), (0, 0)))
    F = float(np.percentile(band[wb], 90)) if wb.any() else 255.0     # the line's own fill (the game pulses hover text brightness)
    img = np.clip((band - .3 * F) / (.7 * F), 0, 1) * nb
    col = (img > .5).any(0); col[:ARROW_END] = False
    xs = np.flatnonzero(col)
    if not len(xs) or xs[0] > START_MAX: return None
    xe = xs[0]
    for x in xs:                                        # the line ends at a gap of 1.2 line heights (a sprite or a 2nd text)
        if x - xe > 1.2 * HF: break
        xe = x
    img = img.copy(); img[:, :ARROW_END] = 0; img[:, xe + 1:] = 0
    return img, int(xs[0]), int(xe)


def _windows(L, w):
    from numpy.lib.stride_tricks import sliding_window_view
    if L.shape[1] < w: L = np.pad(L, ((0, 0), (0, w - L.shape[1])))
    return sliding_window_view(L, (L.shape[0], w))[0]          # (n, HF, w)


class Hover:
    """reads the hover line with learned templates of the game's font (one per letter: a grey image as wide as the letter's
    advance at 1080 scale). The game draws text from a sprite font: each letter has a fixed advance (no pair kerning), so
    a line is a row of templates laid end to end; the best row is found by dynamic programming over x (Viterbi), and a
    labelled line is aligned to its text the same way (forced alignment) to learn the templates (EM from a guess)."""
    def __init__(self, path=OCR):
        self.T, self.adv, self.thr, self.vocab = {}, {}, 1.0, []
        if os.path.exists(path):
            d = json.load(open(path, encoding='utf-8'))
            self.T = {c: np.array(t) for c, t in d['tmpl'].items()}; self.adv = {c: int(a) for c, a in d['adv'].items()}
            self.thr = d.get('thr', 1.0); self.vocab = d.get('vocab', [])

    def costs(self, L, only=None, jit=JIT):
        """{(c, j): cost of letter c starting at each x with advance adv+j} (SSD over the advance's columns)."""
        Lp = np.pad(L, ((0, 0), (0, 40))).astype(np.float32); out = {}
        for c, T in self.T.items():
            if only is not None and c not in only: continue
            T = T.astype(np.float32)
            if T.ndim == 2: T = T[None]                     # one averaged template, or a stack of exemplars (min over them)
            for j in jit:
                w = self.adv[c] + j
                if w < 2: continue
                Tj = T[:, :, :w] if j <= 0 else np.pad(T, ((0, 0), (0, 0), (0, j)))
                W_ = _windows(Lp, w)
                out[(c, j)] = np.min([((W_ - t_) ** 2).sum((1, 2)) for t_ in Tj], 0)
        return out

    def read(self, L, xs, xe):
        """free reading: the cheapest row of letters covering xs .. past xe. -> (text, per-letter costs)."""
        C = self.costs(L); keys = list(C); n = L.shape[1] + 40
        adv = np.array([self.adv[c] + j for c, j in keys]); M = np.stack([C[k][:n] if len(C[k]) >= n else np.pad(C[k], (0, n - len(C[k])), constant_values=1e9) for k in keys])
        INF = 1e18; NB = n + int(adv.max()) + 2; best = np.full(NB, INF); bp = np.full(NB, -1); bk = np.full(NB, -1); best[xs] = 0
        for x in range(xs, min(n, xe + 1)):
            if best[x] >= INF: continue
            cand = best[x] + M[:, x]; tg = x + adv
            ok = cand < best[tg]
            if not ok.any(): continue
            o = np.flatnonzero(ok); o = o[np.argsort(-cand[o])]
            best[tg[o]] = cand[o]; bp[tg[o]] = x; bk[tg[o]] = o
        ends = range(xe + 1, min(len(best), xe + 1 + 14))
        e = min(ends, key=lambda x: best[x])
        if best[e] >= INF: return None, []
        seq = []; x = e
        while x > xs:
            k = bk[x]; c = keys[k][0]; px_ = bp[x]; seq.append((c, float(M[k, px_]) / max(1, adv[k]))); x = px_
        seq.reverse()
        txt = ''.join(c for c, _ in seq)
        txt = ''.join(c if cost <= self.thr else '?' for c, cost in seq)
        return re.sub(' +', ' ', txt).strip(), seq

    def align(self, L, xs, text, jit=JIT, xe=None):
        """forced alignment: start columns of each character of text (spaces included), or None. Learning uses a wider
        jit (TRAIN_JIT) so that wrong first advances can still find the letters."""
        C = self.costs(L, set(text), jit); n = L.shape[1] + 40; INF = 1e18
        cur = {xs: (0.0, [])}
        for ch in text:
            nxt = {}
            for x, (c0, path) in cur.items():
                for j in jit:
                    k = (ch, j)
                    if k not in C or x >= len(C[k]): continue
                    nx = x + self.adv[ch] + j; cc = c0 + C[k][x]
                    if nx not in nxt or nxt[nx][0] > cc: nxt[nx] = (cc, path + [x])
            if not nxt: return None
            keep = sorted(nxt.items(), key=lambda kv: kv[1][0])[:60]      # beam: 60 places
            cur = dict(keep)
        if xe is not None:                                  # the text ends where the ink ends: the last letter's advance
            end = {x: v for x, v in cur.items() if xe - 1 <= x <= xe + 8}   # passes its ink by 0..8 px (right bearing)
            if end: cur = end
            else: cur = {min(cur, key=lambda x: abs(x - xe - 3)): cur[min(cur, key=lambda x: abs(x - xe - 3))]}
        return min(cur.values(), key=lambda v: v[0])[1]


def _lines_for(ids, ms):
    out = {}
    for k in ids:
        m = ms[k]; a = text_picture(m); bx0, by0 = m['text_at']
        r = line_image(a, (m['ptr'][0] - bx0, m['ptr'][1] - by0), m['scale'])
        if r is not None: out[k] = r
    return out


def train_ocr(only=None, out=OCR, rounds=8, say=print, search=0):
    """learn the templates from the labels (EM): advances from line widths (least squares), then align / re-estimate."""
    labels = {k: v for k, v in json.load(open(LABELS, encoding='utf-8')).items() if v not in ('-', '~')}
    if only is not None: labels = {k: v for k, v in labels.items() if k in only}
    ms = by_id(); test = set(json.load(open(EYE_TEST, encoding='utf-8'))) if os.path.exists(EYE_TEST) else set()
    bad = [k for k in labels if k in test or held_out(ms[k]['film'], ms[k]['t'])]
    if bad: raise SystemExit('labels from the held-out set: %s' % bad[:5])
    Ls = _lines_for(labels, ms)
    chars = sorted({c for k in Ls for c in labels[k]})
    # first advances: lines whose letters stand apart (as many runs of ink columns as letters) give each letter's start;
    # the advance is the step to the next letter's start in the same word (a space adds the step over it)
    steps = {c: [] for c in chars}; ink_w = []
    for k, (L, xs, xe) in Ls.items():
        col = (L > .35).any(0); runs = []; x = xs
        while x <= xe:
            if not col[x]: x += 1; continue
            s0 = x
            while x <= xe and col[x]: x += 1
            runs.append((s0, x))
        t = labels[k]; letters = [i for i, c in enumerate(t) if c != ' ']
        if len(runs) != len(letters): continue
        for (r0, r1), (q0, _), i in zip(runs, runs[1:], letters):
            if i + 1 < len(t) and t[i + 1] != ' ': steps[t[i]].append(q0 - r0)
            elif i + 2 < len(t): steps[' '].append(q0 - r1)
        ink_w += [r1 - r0 for r0, r1 in runs]
    base = int(np.median(ink_w)) + 2 if ink_w else 9
    adv = {c: int(round(np.median(v))) if len(v) else base for c, v in steps.items()}
    adv[' '] = int(round(np.median(steps[' ']))) if steps[' '] else 6
    init = dict(adv)
    say('first advances from %d lines with letters apart: %s' % (sum(1 for v in steps.values() for _ in v), {c: adv[c] for c in sorted(adv)}))
    H = Hover(path='-'); H.adv = adv
    # first templates: letters laid at their guessed advances, scaled to each line's width
    acc = {c: [] for c in chars}
    for k, (L, xs, xe) in Ls.items():
        t = labels[k]; tot = sum(adv[c] for c in t); sc = (xe - xs + 3) / tot; x = float(xs)
        for c in t:
            x0 = int(round(x)); seg = L[:, x0:x0 + adv[c]]
            if seg.shape[1] == adv[c]: acc[c].append(seg)
            x += adv[c] * sc
    H.T = {c: (np.mean(v, 0) if v else np.zeros((HF, adv[c]))) for c, v in acc.items()}
    for rnd in range(rounds):
        acc = {c: [] for c in chars}; used = {c: [] for c in chars}; tot = 0.0; nal = 0
        for k, (L, xs, xe) in Ls.items():
            t = labels[k]; pos = H.align(L, xs, t, TRAIN_JIT if rnd < rounds - 2 else JIT, xe)
            if pos is None: continue
            nal += 1; pos = pos + [None]
            for i, c in enumerate(t):
                x0 = pos[i]; seg = L[:, x0:x0 + H.adv[c]]
                if seg.shape[1] == H.adv[c]: acc[c].append(seg)
                if pos[i + 1] is not None and i + 1 < len(t): used[c].append(pos[i + 1] - x0)
        for c in chars:
            if used[c]: H.adv[c] = int(min(max(round(float(np.median(used[c]))), .6 * init[c]), 1.8 * init[c]))   # EM may not run away
            v = [s_ for s_ in acc[c] if s_.shape[1] >= H.adv[c]]
            if v: H.T[c] = np.mean([s_[:, :H.adv[c]] for s_ in v], 0)
            elif H.T[c].shape[1] != H.adv[c]: H.T[c] = np.pad(H.T[c], ((0, 0), (0, max(0, H.adv[c] - H.T[c].shape[1]))))[:, :H.adv[c]]
        H.T[' '] = np.zeros((HF, H.adv.get(' ', 6)))
    # advances by search: for each letter, the advance (+-3 px) under which its lines align at the least total cost
    # (the step medians stay near the first guesses when those are wrong: 'm' 9 px read 'Slinte' for 'Slime')
    def total(sub):
        tot = 0.0
        for k in sub:
            L, xs, xe = Ls[k]; pos = H.align(L, xs, labels[k], JIT, xe)
            if pos is None: tot += 1e6; continue
            pos = pos + [None]; t = labels[k]
            for i, c in enumerate(t):
                seg = L[:, pos[i]:pos[i] + H.adv[c]]; T = H.T[c][:, :seg.shape[1]]
                if T.shape[1] < seg.shape[1]: T = np.pad(T, ((0, 0), (0, seg.shape[1] - T.shape[1])))
                tot += float(((seg - T) ** 2).sum())
        return tot
    for sweep in range(search):
        changed = 0
        for c in sorted(chars, key=lambda c: -sum(labels[k].count(c) for k in Ls)):
            if c == ' ': continue
            sub = [k for k in Ls if c in labels[k]][:40]
            a0, T0 = H.adv[c], H.T[c]; best = (total(sub), a0, T0)
            for d in (-3, -2, -1, 1, 2, 3):
                a1 = a0 + d
                if a1 < 3: continue
                H.adv[c] = a1; H.T[c] = T0[:, :a1] if a1 <= T0.shape[1] else np.pad(T0, ((0, 0), (0, a1 - T0.shape[1])))
                tt = total(sub)
                if tt < best[0]: best = (tt, a1, H.T[c])
            H.adv[c], H.T[c] = best[1], best[2]; changed += best[1] != a0
        say('advance search %d: %d letters changed' % (sweep + 1, changed))
        for k_ in range(2):                                 # templates again under the new advances
            acc = {c: [] for c in chars}
            for k, (L, xs, xe) in Ls.items():
                t = labels[k]; pos = H.align(L, xs, t, JIT, xe)
                if pos is None: continue
                for i, c in enumerate(t):
                    seg = L[:, pos[i]:pos[i] + H.adv[c]]
                    if seg.shape[1] == H.adv[c]: acc[c].append(seg)
            for c in chars:
                if acc[c] and c != ' ': H.T[c] = np.mean(acc[c], 0)
            H.T[' '] = np.zeros((HF, H.adv[' ']))
    # exemplars: up to EXEMPLARS slices of each letter from the final alignment (an average blurs the 720 film's three
    # sub-pixel phases; the nearest exemplar keeps them sharp)
    rng = np.random.RandomState(0); ex = {c: [] for c in chars}
    for k, (L, xs, xe) in Ls.items():
        t = labels[k]; pos = H.align(L, xs, t, JIT, xe)
        if pos is None: continue
        for i, c in enumerate(t):
            seg = L[:, pos[i]:pos[i] + H.adv[c]]
            if seg.shape[1] == H.adv[c] and c != ' ': ex[c].append(seg)
    for c, v in ex.items():
        if v:
            pick = rng.permutation(len(v))[:EXEMPLARS]; H.T[c] = np.stack([v[i] for i in pick])
    # the unsure level: per-column cost of letters in their own aligned lines, 99th percentile
    pc = []
    for k, (L, xs, xe) in Ls.items():
        txt, seq = H.read(L, xs, xe)
        pc += [cst for c, cst in seq if c != ' ']
    H.thr = float(np.percentile(pc, 99)) * 1.5 if pc else 1.0
    vocab = sorted({w.strip('():!,.') for v in labels.values() for w in v.split() if w.strip('():!,.').isalpha()})
    json.dump({'HF': HF, 'adv': H.adv, 'tmpl': {c: np.asarray(T).round(2).tolist() for c, T in H.T.items()}, 'thr': H.thr, 'vocab': vocab,
               'labels': len(Ls)}, open(out, 'w', encoding='utf-8'))
    say('templates: %d letters from %d labelled lines (%d aligned in the last round); unsure above %.3f' % (len(H.T), len(Ls), nal, H.thr))
    return H


def read_line(m, H):
    """-> dict(text, name, life, max, unknown) or None for a stored moment."""
    import gametext
    a = text_picture(m); bx0, by0 = m['text_at']
    r = line_image(a, (m['ptr'][0] - bx0, m['ptr'][1] - by0), m['scale'])
    if r is None or not H.T: return None
    txt, seq = H.read(*r)
    if txt is None: return None
    unk = txt.count('?')
    if not unk: txt = gametext.snap(txt, H.vocab)
    out = {'text': txt, 'name': None, 'life': None, 'max': None, 'unknown': unk}
    mm = gametext.NAME_RE.match(txt.replace(' /', '/').replace('/ ', '/'))
    if not unk and mm: out.update(name=mm.group(1).strip(), life=int(mm.group(2)), max=int(mm.group(3)))
    elif not unk and txt: out['name'] = txt
    return out


def score_ocr(path=None, model=OCR, only=None, show=True):
    import gametext
    path = path or EYE_TEST
    truth = {k: v for k, v in json.load(open(path, encoding='utf-8')).items() if v not in ('-', '~') and (only is None or k in only)}
    ms = by_id(); H = Hover(model); ok = unread = wrong = 0; cre = [0, 0, 0, 0, 0]; fails = []
    for k, want in sorted(truth.items()):
        r = read_line(ms[k], H); got = r['text'] if r else None
        if got == want: ok += 1
        else:
            fails.append((ms[k], 'got %r' % got))
            if got is None or '?' in got: unread += 1
            else: wrong += 1
        mm = gametext.NAME_RE.match(want)
        if mm:
            cre[0] += 1; r = r or {}
            cre[1] += r.get('name') == mm.group(1).strip(); cre[2] += r.get('life') == int(mm.group(2)); cre[3] += r.get('max') == int(mm.group(3))
            cre[4] += bool(r.get('name')) and (r.get('name'), r.get('life'), r.get('max')) != (mm.group(1).strip(), int(mm.group(2)), int(mm.group(3)))
    s = ('%s: %d lines, exact %d (%.0f %%); not exact: %d unsure (a ? or no line), %d read WRONG. Creature lines %d: name %d, life %d, '
         'max %d, confidently wrong %d' % (os.path.basename(path), len(truth), ok, 100.0 * ok / max(1, len(truth)), unread, wrong, *cre))
    print(s)
    if show and fails: sheet([(m, lab[:60]) for m, lab in fails], 'fail_' + os.path.basename(path)[:-5])
    return s, fails


def cross_ocr(k=2):
    labels = sorted(k_ for k_, v in json.load(open(LABELS, encoding='utf-8')).items() if v not in ('-', '~'))
    tmp = os.path.join(SHEETS, 'cv_ocr_%d.json' % os.getpid()); outs = []
    for f in range(k):
        test = set(labels[f::k]); train_ocr(only=set(labels) - test, out=tmp)
        outs.append(score_ocr(LABELS, model=tmp, only=test, show=False)[0])
    os.remove(tmp); return outs


# ---------------------------------------------------------------- sheets for the eye
def _tile(m, label, rd=None):
    """the hover box from the pointer, x3, cut to 140 film px wide x the box height; label top-left."""
    a = text_picture(m); bx0, by0 = m['text_at']; qx, qy = m['ptr'][0] - bx0, m['ptr'][1] - by0
    x0 = max(0, int(qx)); c = a[:, x0:x0 + int(210 * m['scale'] * 1.5)]
    im = Image.fromarray(np.ascontiguousarray(c)); im = im.resize((im.width * 3, im.height * 3), Image.NEAREST)
    T = Image.new('RGB', (im.width + 4, im.height + 16), (40, 0, 40)); T.paste(im, (2, 16)); d = ImageDraw.Draw(T)
    d.text((3, 2), label, fill=(255, 255, 0))
    return T


def sheet(items, name, cols=3):
    """items: [(moment, label)] -> runs/harvest/NAME_k.jpg, 36 a sheet."""
    tiles = [_tile(m, lab) for m, lab in items]
    if not tiles: print('nothing for', name); return []
    out = []
    for k in range(0, len(tiles), 36):
        tt = tiles[k:k + 36]; w = max(t.width for t in tt); h = max(t.height for t in tt)
        S = Image.new('RGB', (w * cols, h * ((len(tt) + cols - 1) // cols)))
        for i, T in enumerate(tt): S.paste(T, (w * (i % cols), h * (i // cols)))
        os.makedirs(SHEETS, exist_ok=True); p = os.path.join(SHEETS, '%s_%d.jpg' % (name, k // 36)); S.save(p, quality=93); out.append(p)
    print('->', out); return out


def pick_sheet(what, n=36, seed=0, films_only=None):
    """what: learn (unlabelled, not held out, spread over films; ones the store cannot read first) | test (held out)."""
    import random
    rnd = random.Random(seed); ms = moments()
    labels = json.load(open(LABELS, encoding='utf-8')) if os.path.exists(LABELS) else {}
    test = json.load(open(EYE_TEST, encoding='utf-8')) if os.path.exists(EYE_TEST) else {}
    if what == 'test':
        pool = [m for m in ms if held_out(m['film'], m['t']) and _mid(m['film'], m['key']) not in test]
    else:
        pool = [m for m in ms if not held_out(m['film'], m['t']) and _mid(m['film'], m['key']) not in labels
                and (not films_only or m['film'] in films_only)]
        if what in ('unread', 'unreadc'):
            H = Hover(); keep = []
            for m in pool:
                r = read_line(m, H)
                if r is None: continue
                t = r['text']
                if what == 'unread' and r['unknown']: keep.append(m)
                if what == 'unreadc' and r['unknown'] and ('/' in t or ':' in t): keep.append(m)     # creature-like lines
            pool = keep
    rnd.shuffle(pool)
    byf = {}
    for m in pool: byf.setdefault(m['film'], []).append(m)
    pick = []
    while len(pick) < n and any(byf.values()):            # round robin over films: many kinds, day and dark
        for f in sorted(byf):
            if byf[f] and len(pick) < n: pick.append(byf[f].pop())
    ids = [_mid(m['film'], m['key']) for m in pick]
    json.dump(ids, open(os.path.join(SHEETS, 'sheet_%s_ids.json' % what), 'w'))
    sheet([(m, '%d %s %.0f' % (i, m['film'], m['t'])) for i, m in enumerate(pick)], 'sheet_' + what)


def add_labels(what, pairs):
    """pairs: 'i=text' strings for the last sheet of `what` -> LABELS (learn/unread) or EYE_TEST (test). text '-' = not a
    readable line (cut off, two lines mixed): kept as '-' so it is not shown again."""
    ids = json.load(open(os.path.join(SHEETS, 'sheet_%s_ids.json' % what)))
    path = EYE_TEST if what == 'test' else LABELS
    d = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    for p in pairs:
        i, t = p.split('=', 1); d[ids[int(i)]] = t
    json.dump(d, open(path, 'w', encoding='utf-8'), indent=0, ensure_ascii=False); print(len(d), 'in', path)


# ---------------------------------------------------------------- use 1: truth for the health-bar reader
BAR_NEAR = 4             # tiles: a bar counts as this creature's when its middle is this near the pointer (the task's 4 tiles;
                         # the bar is drawn at the feet, the pointer lies on the body: 1-2 tiles apart for a 2-3 tile creature)
GOBLIN_CHECKED = ('player_12', 852, 1160)   # the 20 goblin moments already checked by hand on marks: left out as 'seen'


def truth_files(idx=None):
    """knowledge/named/truth/FILM.json (replay.py's truth format, crop false, whole screens): every hurt creature read
    with certainty: [name, pointer x, pointer y, life, max] at film second T (key frame time, 1 decimal)."""
    idx = idx or load_index(); out = {}
    for e in idx:
        if e['kind'] != 'creature' or not e['max'] or e['life'] is None or e['life'] >= e['max']: continue
        out.setdefault(e['film'], {})['%.1f' % e['t']] = [[e['name'], round(e['ptr'][0]), round(e['ptr'][1]), e['life'], e['max']]]
    d = os.path.join(NAMED, 'truth'); os.makedirs(d, exist_ok=True)
    for f, fr in out.items():
        json.dump({'source': '%s/%s.mkv' % (VID, f), 'crop': False,
                   'by': 'harvest.py: the game\'s own hover line "Name: life/max" at the pointer (read by harvest.Hover, '
                         'no unknown glyph), key frames; x,y = the pointer (film px), on the creature\'s body',
                   'how': 'PARTIAL truth: only the creature under the pointer; score found/fill only, never false alarms',
                   'frames': fr}, open(os.path.join(d, f + '.json'), 'w'), indent=0)
    print('truth files:', {f: len(v) for f, v in out.items()})
    return out


def bars_check(n=100, seed=0):
    import random, marks, dig
    idx = load_index(); truth_files(idx); rnd = random.Random(seed)
    pool = [e for e in idx if e['kind'] == 'creature' and e['max'] and e['life'] is not None and e['life'] < e['max']
            and e['film'] not in UNSEEN_BY_MARKS
            and not (e['film'] == GOBLIN_CHECKED[0] and GOBLIN_CHECKED[1] <= e['t'] <= GOBLIN_CHECKED[2])]
    rnd.shuffle(pool); byf = {}
    for e in pool: byf.setdefault(e['film'], []).append(e)
    pick = []
    while len(pick) < n and any(byf.values()):
        for f in sorted(byf):
            if byf[f] and len(pick) < n: pick.append(byf[f].pop())
    res = []; tiles = []
    for f in sorted({e['film'] for e in pick}):
        es = [e for e in pick if e['film'] == f]; fr = dig.grab(f, [e['t'] for e in es])
        for e in es:
            a = fr.get(e['t'])
            if a is None: continue
            T = a.shape[1] * TILE_FRAC; bs = marks.bars(a); px, py = e['ptr']
            near = sorted(((((b['cx'] - px) ** 2 + (b['cy'] - py) ** 2) ** .5 / T, b) for b in bs), key=lambda q: q[0])
            hit = near[0] if near and near[0][0] <= BAR_NEAR else None
            want = e['life'] / e['max']
            r = dict(film=f, t=e['t'], name=e['name'], want=round(want, 2), dark=e['dark'], found=bool(hit),
                     dist=round(hit[0], 1) if hit else None, fill=hit[1]['fill'] if hit else None, bars=len(bs))
            res.append(r)
            c = Image.fromarray(a[max(0, int(py - 5 * T)):int(py + 4 * T), max(0, int(px - 7 * T)):int(px + 7 * T)])
            c = c.resize((c.width * 2, c.height * 2), Image.NEAREST); d = ImageDraw.Draw(c)
            ox, oy = max(0, int(px - 7 * T)), max(0, int(py - 5 * T))
            d.ellipse(((px - ox) * 2 - 6, (py - oy) * 2 - 6, (px - ox) * 2 + 6, (py - oy) * 2 + 6), outline=(255, 0, 255), width=2)
            for _, b in near[:3]:
                x0, y0, x1, y1 = b['box']; d.rectangle(((x0 - ox) * 2, (y0 - oy) * 2, (x1 - ox) * 2, (y1 - oy) * 2), outline=(0, 255, 255))
            d.rectangle((0, 0, 300, 14), fill=(0, 0, 0))
            d.text((2, 1), '%s %.0f %s %d%% %s' % (f[-2:], e['t'], e['name'][:14], 100 * want, ('fill %.2f' % r['fill']) if hit else 'NOT FOUND'),
                   fill=(255, 255, 0)); tiles.append((r['found'], c))
    fnd = [r for r in res if r['found']]; err = [abs(r['fill'] - r['want']) for r in fnd]
    dk = [r for r in res if r['dark']]
    s = ('marks.bars on %d unseen hurt-creature moments (%d films): found within %d tiles %d (%.0f %%); fill error vs life/max: '
         'median %.2f, mean %.2f, max %.2f; in the dark %d of %d found' % (
             len(res), len({r['film'] for r in res}), BAR_NEAR, len(fnd), 100.0 * len(fnd) / max(1, len(res)),
             float(np.median(err)) if err else -1, float(np.mean(err)) if err else -1, max(err) if err else -1,
             sum(r['found'] for r in dk), len(dk)))
    print(s)
    json.dump({'summary': s, 'moments': res}, open(os.path.join(SHEETS, 'bars_check.json'), 'w'), indent=0)
    for ok in (False, True):
        tt = [c for f_, c in tiles if f_ == ok][:24]
        if not tt: continue
        w = max(c.width for c in tt); h = max(c.height for c in tt)
        S = Image.new('RGB', (w * 4, h * ((len(tt) + 3) // 4)))
        for i, c in enumerate(tt): S.paste(c, (w * (i % 4), h * (i // 4)))
        S.save(os.path.join(SHEETS, 'bars_%s.jpg' % ('found' if ok else 'missed')), quality=88)
    return s


# ---------------------------------------------------------------- use 2: new words for the text store
def words():
    """names seen (creature, townsperson, critter, item/tile) with counts; which are readable: every letter has a template
    (learned from a label), and which words no label ever taught (read from letters alone)."""
    import gametext
    idx = load_index(); from collections import Counter
    c = Counter(e['name'] for e in idx if e['name'] and e['kind'] not in ('unread', 'none'))
    H = Hover(); have = set(H.T); vocab = set(H.vocab)
    main = {g['c'] for g in gametext._load()['glyphs']}
    rows = [(n, k, all(ch in have for ch in n), all(ch in main for ch in n.replace(' ', ''))) for n, k in c.most_common()]
    new = [n for n, *_ in rows if any(w.strip('():!,.') not in vocab for w in n.split() if w.strip('():!,.').isalpha())]
    s = ('names seen: %d distinct (%d moments); all letters have a template: %d; letters all in gametext\'s main store: %d; '
         'names with a word no label taught (read from letters alone): %d' % (len(rows), sum(c.values()),
         sum(r[2] for r in rows), sum(r[3] for r in rows), len(new)))
    print(s)
    json.dump({'summary': s, 'new_words': new, 'names': [{'name': n, 'n': k, 'templates': a, 'main_store_letters': b} for n, k, a, b in rows]},
              open(os.path.join(SHEETS, 'words.json'), 'w', encoding='utf-8'), indent=0, ensure_ascii=False)
    return s


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a: print(__doc__)
    elif a[0] == 'scan': scan_all(a[1:] or None)
    elif a[0] == 'scan1': print(scan(a[1]))
    elif a[0] == 'read': read_all()
    elif a[0] == 'table': table()
    elif a[0] == 'sheet': pick_sheet(a[1], int(a[2]) if len(a) > 2 else 36, int(a[3]) if len(a) > 3 else 0, a[4].split(',') if len(a) > 4 else None)
    elif a[0] == 'label': add_labels(a[1], a[2:])
    elif a[0] == 'learn': train_ocr()
    elif a[0] == 'cross': cross_ocr()
    elif a[0] == 'score': score_ocr(os.path.join(NAMED, a[1]) if len(a) > 1 else None)
    elif a[0] == 'bars': bars_check(int(a[1]) if len(a) > 1 else 100)
    elif a[0] == 'truth': truth_files()
    elif a[0] == 'words': words()
