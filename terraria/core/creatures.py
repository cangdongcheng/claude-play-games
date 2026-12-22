"""core/creatures.py   Where are the creatures round me, and what are they? One general sense: candidates without knowledge, names
from a learned store of KNOWN LOOKS (terraria/knowledge/creatures/store.json), told what to expect, learning a new look from one label.

    find(a, expect=None, prev=None) -> [{"name", "box", "cx", "cy", "dx", "dy", "conf", "why"}, ...] nearest first
        a      H x W x 3 uint8: the kill-camera crop (512 x 192, 16 px a tile, my body at 256,128) or a whole screen (any size;
               tile = 16 * W / 1920 px, my body at the middle)
        expect names likely here ("Slime", ...): their looks are tried first (cheap); with no prev they are searched for over the view
        prev   the previous picture(s) of the same view, newest last (about .3 s apart): the candidates come from what MOVED
        name   a known look's name, or None (an unknown thing: saved once per new look under runs/creatures/unknown/ID.png)
        box    (x0, y0, x1, y1) in a's pixels; cx, cy its middle; dx, dy tiles from my feet (east +, UP +)
    Finder()  the stateful form the loop and replay use: .feed(a, t, expect=None) keeps the last pictures and holds a thing found before that
              stopped moving (a slime waits on the ground 1-5 s between hops) while its own look is still where it was.

    creatures.py label ID "Slime"      teach: unknown ID is a Slime (one label = one look in the store)
    creatures.py label ID "~"          teach: ID is not a creature (my sword, a tree, text, a cloud, land); it is dropped from then on
    creatures.py unknown [N]           list the unlabelled looks; writes runs/creatures/unknown_sheet.png (IDs written on them)
    creatures.py store                 what the store holds, by name (and leave-one-out naming of the store by itself)
    creatures.py relearn               rebuild the store from all labels with the current look (each unknown keeps ID.npz)
    creatures.py read PICTURE [PREV..] print what find() says (and draws runs/creatures/read.png)
    creatures.py selftest

HOW A CANDIDATE IS FOUND (no store, so an unknown creature still gives one):
  1 The land's slide between two pictures (the camera follows me, so the land moves when I do): phase correlation of edge pictures
    (edges: the land is sharp, the hazy backdrop is not) at the work scale (8 px a tile), with my body zeroed out.
  2 A pixel CHANGED when its colour is outside the range of the 3 x 3 neighbourhood of the earlier picture, under each motion the
    view itself has: the land's slide, none (the screen: my body standing, the pointer, sky, sun, far backdrop), half the land's
    (a nearer backdrop layer; the trick of enemy.py). The smallest of those is kept: what is left moved by itself.
  3 With two earlier pictures, a pixel must have changed against BOTH (three-picture difference: the place a creature left is
    not counted, the place it is now is).
  4 Changed pixels are grouped into parts; a part smaller than SPECK tiles is dropped (dust, rain, sparks); my body box is out.
  5 Game text (damage numbers, pickups, hover names: gametext.lines boxes) is masked out when text=True.
WHAT IT NAMES: each part's look = size in tiles, colour histogram of its changed pixels, the shape of its changed pixels (8 x 8).
  Distance to every look in the store; the nearest within MATCH names it; "~" looks drop the part. expect: those names' looks
  are compared first and, if one is within MATCH, the rest are skipped.
KNOWN WEAKNESSES: a creature that never moves (and is not held) is not a candidate (with no prev, only `expect` finds it, by its
  stored look); a creature that keeps pace with me on the screen; a creature inside my body box; swaying leaves, water and torches
  are candidates until taught "~"; the night and underground (dark: few changed pixels) are not measured to work.

CONSTANTS (source of each):
  WORK = 8 px a tile     work scale: half of 1080's 16 px; the smallest creature met (bunny, slime) is >= 1 tile = 8 work px
  REACH = (25, 16, 12)   tiles east/west, up, down looked at on a whole screen: enemy.py REACH 25; the crop is used whole
  ME = (1.0, 3.2)        my body box: half width and height in tiles from the feet (the sprite is 2 x 3 tiles, Terraria wiki)
  CHANGE = 24            /255 per channel outside the 3x3 range, after the view's own motions: on 128 creature-free crops of
                         w01 (teaching set, my sword box left out) the change is p99.9 4, p99.99 17; 24 = 1.4 x p99.99
  GROUP = 0.5 tile       changed pieces this close join into one part: a grey slime's pale middle barely changes, so it
                         breaks into rim pieces; the game draws a hurt creature's life bar about half a tile under it (enemy2.py)
  SPECK = 0.15 tiles^2   smallest part kept: a small critter (the w03 bunny, 0.9 x 0.6 tiles) changes only 11-15 work px
                         (0.17-0.23 tiles^2) between two pictures; dust, digits and leaves above it are taught '~'
  BIGCHANGE = 0.35       more than this share of the view changed = a cut (death screen, map, menu, teleport): nothing is read
  MATCH = 0.36           a look names a part when its distance <= MATCH: leave-one-out on the store taught from w01 + w02
                         (100 looks, 22 Dec): nearest same-name look p90 0.35, nearest other-name look p5 0.38
  HOLD_S = 5.0           a thing that stops moving is held this long: slime ground time max 5.13 s (foes_calib.json, n 9)
  HOLD_NCC = 0.5         ... while its own changed pixels, where it was (land-shifted, +-1 px), differ on average by at most
                         (1 - HOLD_NCC) x CHANGE = half the change threshold: a creature that left shows the land there
Sends no input to the game."""
import hashlib, json, os, sys, time
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
STORE_DIR = os.path.join(HERE, '..', 'knowledge', 'creatures')
STORE = os.path.join(STORE_DIR, 'store.json')
RUNS = os.path.join(HERE, 'runs', 'creatures')
UNKNOWN = os.path.join(RUNS, 'unknown')

WORK = 8
REACH = (25, 16, 12)
ME = (1.0, 3.2)
CHANGE = 24
SPECK = 0.15
GROUP = 0.5
BIGCHANGE = 0.35
MATCH = 0.36
HOLD_S = 5.0
HOLD_NCC = 0.5
HOLD_UNKNOWN = True
NOTCREATURE = '~'


# ---------------------------------------------------------------- geometry
def geom(shape):
    """-> dict: s (picture px per 1080 px), tile (px), feet (x, y) in the picture, window (x0, y0, x1, y1) looked at."""
    H, W = shape[:2]
    if W < 1000:                                    # the kill camera's crop (kill_cam.BOX): 16 px a tile, body middle at 256,128
        s = 1.0; body = (W / 2.0, 128.0 * H / 192.0); win = (0, 0, W, H)
    else:
        s = W / 1920.0; body = (W / 2.0, 534.0 * H / 1080.0)       # kill_cam.BOX: the body's middle at 960, 534 of 1920 x 1080
        t = 16 * s
        win = (max(0, int(body[0] - REACH[0] * t)), max(int(.14 * H), int(body[1] - REACH[1] * t)),   # .14: the bar band (readers)
               min(W, int(body[0] + REACH[0] * t)), min(H, int(body[1] + REACH[2] * t)))
    t = 16 * s
    return dict(s=s, tile=t, feet=(body[0], body[1] + 1.5 * t), win=win)


def _work(a, g):
    """the window at the work scale (WORK px a tile), int16."""
    x0, y0, x1, y1 = g['win']; k = WORK / g['tile']
    im = Image.fromarray(np.ascontiguousarray(a[y0:y1, x0:x1]))
    w, h = max(1, int(round((x1 - x0) * k))), max(1, int(round((y1 - y0) * k)))
    return np.asarray(im.resize((w, h), Image.BILINEAR)).astype(np.int16)


def _body_mask(shape_w, g):
    """bool mask of my body box at the work scale."""
    h, w = shape_w[:2]; m = np.zeros((h, w), bool); k = WORK / g['tile']
    fx, fy = (g['feet'][0] - g['win'][0]) * k, (g['feet'][1] - g['win'][1]) * k
    m[max(0, int(fy - ME[1] * WORK)):max(0, int(fy + .3 * WORK)), max(0, int(fx - ME[0] * WORK)):max(0, int(fx + ME[0] * WORK))] = True
    return m


# ---------------------------------------------------------------- the land's slide
def _edges(w):
    v = w.max(axis=2).astype(np.float32)
    e = np.zeros_like(v); e[:, 1:] += np.abs(np.diff(v, axis=1)); e[1:, :] += np.abs(np.diff(v, axis=0))
    return e


def land_shift(wa, wb, body):
    """(dx, dy) work px that moves picture a onto b (phase correlation of edge pictures, my body zeroed), and the peak's strength."""
    ea, eb = _edges(wa), _edges(wb); ea[body] = 0; eb[body] = 0
    h, w = ea.shape; win = np.outer(np.hanning(h), np.hanning(w)).astype(np.float32)
    A = np.fft.rfft2(ea * win); B = np.fft.rfft2(eb * win); R = B * np.conj(A); R /= np.abs(R) + 1e-6
    c = np.fft.irfft2(R, s=(h, w))
    # the strongest peaks are candidates (a large thing moving by itself can make a peak too): the one that leaves the least
    # robust difference over the view wins (the land is most of the view)
    peaks = []; cc = c.copy()
    for _ in range(4):
        i = int(np.argmax(cc)); dy, dx = divmod(i, w); peaks.append((float(cc.flat[i]), dx if dx <= w // 2 else dx - w, dy if dy <= h // 2 else dy - h))
        cc[max(0, dy - 2):dy + 3, max(0, dx - 2):dx + 3] = -1
    best = None; va = wa.max(axis=2); vb = wb.max(axis=2)
    for pk, dx, dy in peaks + [(0.0, 0, 0)]:
        s, ok = _shifted(va, dx, dy); ok &= ~body
        if ok.sum() < .3 * ok.size: continue
        e = float(np.minimum(np.abs(vb[ok] - s[ok]), 60).mean())
        if best is None or e < best[0]: best = (e, dx, dy, pk)
    if best is None: return 0, 0, 0.0
    return int(best[1]), int(best[2]), best[3]


def _shifted(a, dx, dy):
    """a moved by (dx, dy); uncovered pixels are marked invalid (second return)."""
    h, w = a.shape[:2]; out = np.zeros_like(a); ok = np.zeros((h, w), bool)
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    if abs(dx) < w and abs(dy) < h: out[yd, xd] = a[ys, xs]; ok[yd, xd] = True
    return out, ok


def _range3(a):
    """per channel min and max over the 3 x 3 neighbourhood."""
    p = np.pad(a, ((1, 1), (1, 1), (0, 0)), mode='edge'); h, w = a.shape[:2]
    lo = p[1:-1, 1:-1].copy(); hi = lo.copy()
    for dy in (0, 1, 2):
        for dx in (0, 1, 2):
            if dy == 1 and dx == 1: continue
            q = p[dy:dy + h, dx:dx + w]; np.minimum(lo, q, out=lo); np.maximum(hi, q, out=hi)
    return lo, hi


def change(wb, wa, sh):
    """per work pixel: how far b's colour lies outside a's 3x3 range, the least over the view's own motions (land, none, half)."""
    dx, dy = sh; best = None; valid = np.zeros(wb.shape[:2], bool)
    for mx, my in {(dx, dy), (0, 0), (int(round(dx / 2)), int(round(dy / 2)))}:
        s, ok = _shifted(wa, mx, my); lo, hi = _range3(s)
        d = np.maximum(np.maximum(lo - wb, wb - hi), 0).max(axis=2)
        d[~ok] = 0; valid |= ok
        best = d if best is None else np.minimum(best, d)
    return best


# ---------------------------------------------------------------- parts and looks
def _dilate(m, r):
    """bool mask grown by r pixels (a square)."""
    out = m.copy()
    for _ in range(r):
        g = out.copy(); g[1:] |= out[:-1]; g[:-1] |= out[1:]; g[:, 1:] |= out[:, :-1]; g[:, :-1] |= out[:, 1:]; out = g
    return out


def _parts(fg, minpix, r=None):
    """parts of the changed mask; pieces closer than GROUP tiles join (a sprite's pale middle breaks it into pieces; its life bar
    sits just under it). -> [(box of the changed pixels, ys, xs, n)]"""
    import gametext
    r = max(1, int(round(GROUP * WORK))) if r is None else r
    ys, xs, bx = gametext.components(_dilate(fg, r), boxes=True)
    out = []
    for y, x, b in zip(ys, xs, bx):
        k = fg[y, x]; n = int(k.sum())
        if n >= minpix:
            y2, x2 = y[k], x[k]; out.append(([int(x2.min()), int(y2.min()), int(x2.max()) + 1, int(y2.max()) + 1], y2, x2, n))
    return out


def look_of(wb, fgm, box):
    """the look of one part: size (tiles), colour histogram of its changed pixels (4x4x4), shape (8x8 of the changed mask)."""
    x0, y0, x1, y1 = box; m = fgm[y0:y1, x0:x1]; px = wb[y0:y1, x0:x1][m]
    q = np.clip(px // 64, 0, 3); idx = q[:, 0] * 16 + q[:, 1] * 4 + q[:, 2]
    hist = np.bincount(idx, minlength=64).astype(np.float32); hist /= max(1.0, hist.sum())
    sh = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((8, 8), Image.BILINEAR), np.float32) / 255
    th = np.zeros((4, 4, 3), np.float32); p = wb[y0:y1, x0:x1].astype(np.float32); H, W = m.shape
    for i in range(4):                                                # colour layout: mean colour of the changed pixels per cell
        for j in range(4):
            cm = m[i * H // 4:max(i * H // 4 + 1, (i + 1) * H // 4), j * W // 4:max(j * W // 4 + 1, (j + 1) * W // 4)]
            cp = p[i * H // 4:max(i * H // 4 + 1, (i + 1) * H // 4), j * W // 4:max(j * W // 4 + 1, (j + 1) * W // 4)]
            th[i, j] = (cp[cm].mean(0) if cm.any() else cp.reshape(-1, 3).mean(0)) / 255
    return dict(w=(x1 - x0) / WORK, h=(y1 - y0) / WORK, hist=hist, shape=sh, thumb=th)


W_LOOK = (.4, .2, .25, .15)        # colour histogram, shape, colour layout, size: not tuned (equal-ish, colour first)


def dist(l1, l2, w=None):
    """0 = the same look: (1 - histogram intersection), mean shape difference, mean colour-layout difference x 4 (a layout
    difference of .25 of full scale counts as 1), size (log ratio, capped at 1); weighted by W_LOOK."""
    w = w or W_LOOK
    c = 1.0 - float(np.minimum(l1['hist'], l2['hist']).sum())
    s = float(np.abs(l1['shape'] - l2['shape']).mean())
    t = min(1.0, 4 * float(np.abs(l1['thumb'] - l2['thumb']).mean())) if 'thumb' in l1 and 'thumb' in l2 else c
    z = min(1.0, (abs(np.log(max(l1['w'], .1) / max(l2['w'], .1))) + abs(np.log(max(l1['h'], .1) / max(l2['h'], .1)))) / 2)
    return w[0] * c + w[1] * s + w[2] * t + w[3] * z


# ---------------------------------------------------------------- the store
def _as_look(rec):
    out = dict(w=rec['w'], h=rec['h'], hist=np.asarray(rec['hist'], np.float32), shape=np.asarray(rec['shape'], np.float32).reshape(8, 8),
               name=rec.get('name'), id=rec.get('id'))
    if 'thumb' in rec: out['thumb'] = np.asarray(rec['thumb'], np.float32).reshape(4, 4, 3)
    return out


def _rec(look):
    return dict(w=round(float(look['w']), 3), h=round(float(look['h']), 3), hist=[round(float(v), 4) for v in look['hist']],
                shape=[round(float(v), 3) for v in np.asarray(look['shape']).ravel()],
                thumb=[round(float(v), 3) for v in np.asarray(look['thumb']).ravel()])


class Store:
    def __init__(self, path=STORE, exclude=()):
        """exclude: names left out (to test an unknown kind: the Bunny held out of the store)."""
        self.path = path; self.exclude = set(exclude); self.reload()

    def reload(self):
        try: self.raw = json.load(open(self.path, encoding='utf8'))
        except Exception: self.raw = {'looks': []}
        self.looks = [_as_look(r) for r in self.raw['looks'] if r.get('name') not in self.exclude]
        L = self.looks; n = len(L)                                    # the same looks as arrays: one vectorised distance (cost)
        self._H = np.array([l['hist'] for l in L], np.float32).reshape(n, 64)
        self._S = np.array([l['shape'].ravel() for l in L], np.float32).reshape(n, 64)
        self._T = np.array([l['thumb'].ravel() if 'thumb' in l else np.full(48, np.nan) for l in L], np.float32).reshape(n, 48)
        self._WH = np.array([[l['w'], l['h']] for l in L], np.float32).reshape(n, 2)
        self._names = np.array([l['name'] for l in L], object)

    def dists(self, look):
        """dist(look, every stored look) at once (the same formula as dist)."""
        w = W_LOOK
        c = 1.0 - np.minimum(self._H, look['hist'][None]).sum(1)
        sh = np.abs(self._S - look['shape'].ravel()[None]).mean(1)
        t = np.minimum(1.0, 4 * np.abs(self._T - look['thumb'].ravel()[None]).mean(1)) if 'thumb' in look else c
        t = np.where(np.isnan(t), c, t)
        wh = np.maximum(self._WH, .1); z = np.minimum(1.0, (np.abs(np.log(max(look['w'], .1) / wh[:, 0])) + np.abs(np.log(max(look['h'], .1) / wh[:, 1]))) / 2)
        return w[0] * c + w[1] * sh + w[2] * t + w[3] * z

    def names(self): return sorted({l['name'] for l in self.looks})

    def nearest(self, look, expect=None):
        """(name, distance, id) of the nearest look; expect: those names first, and if one is within MATCH the rest are skipped."""
        if not self.looks: return (None, 9.0, None, 0)
        n = len(self.looks); groups = [np.arange(n)]
        if expect:
            m = np.isin(self._names, list(expect)); groups = [np.nonzero(m)[0], np.nonzero(~m)[0]]
        best = (None, 9.0, None); tried = 0
        for gi in groups:
            if not len(gi): continue
            sub = Store.__new__(Store); sub.looks = [self.looks[i] for i in gi]
            sub._H, sub._S, sub._T, sub._WH = self._H[gi], self._S[gi], self._T[gi], self._WH[gi]
            d = sub.dists(look); i = int(np.argmin(d)); tried += len(gi)
            if d[i] < best[1]: best = (self.looks[gi[i]]['name'], float(d[i]), self.looks[gi[i]]['id'])
            if best[1] <= MATCH: break
        return best + (tried,)


def save_store(raw, path=STORE):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(raw, open(path, 'w', encoding='utf8'), indent=0)


# ---------------------------------------------------------------- find
def _ncc(p, q):
    p = p.astype(np.float32).ravel(); q = q.astype(np.float32).ravel(); p -= p.mean(); q -= q.mean()
    return float((p * q).sum() / (np.sqrt((p * p).sum() * (q * q).sum()) + 1e-6))


class Finder:
    """stateful: feed(a, t) every picture (about 3 a second); keeps two earlier pictures and holds still named things."""

    def __init__(self, store=None, save_unknown=True, text=True, tag='', unknown_dir=UNKNOWN):
        self.store = store if store is not None else Store()
        self.save_unknown = save_unknown; self.text = text; self.tag = tag; self.unknown_dir = unknown_dir
        self.hist = []          # [(t, work picture, geom)]
        self.held = []          # named things: dict(name, wbox, patch, t_seen, t_moved)
        self.ms = []; self._seen_unknown = None

    # one picture -------------------------------------------------------------------------------------
    def feed(self, a, t=None, expect=None):
        t0 = time.perf_counter(); t = time.time() if t is None else t; self._t = t
        g = geom(a.shape); wb = _work(a, g); body = _body_mask(wb.shape, g)
        prevs = [h for h in self.hist if h[1].shape == wb.shape and 0 < t - h[0] <= 1.5][-2:]
        out = []
        if prevs:
            out = self._moving(a, g, wb, body, prevs, t, expect)
        elif expect:
            out = self._search(a, g, wb, body, expect)
        if prevs and out is not None:
            out = self._hold(out, g, wb, prevs[-1], t)
        if out is None: out = []
        self.hist = (self.hist + [(t, wb, g)])[-3:]
        for c in out: c.pop('_w', None)
        out.sort(key=lambda c: c['dx'] ** 2 + c['dy'] ** 2)
        self.ms.append((time.perf_counter() - t0) * 1000)
        return out

    def _cand(self, g, wbox, name, conf, why):
        k = g['tile'] / WORK; x0, y0 = g['win'][:2]
        box = [int(x0 + wbox[0] * k), int(y0 + wbox[1] * k), int(x0 + wbox[2] * k), int(y0 + wbox[3] * k)]
        cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        return dict(name=name, box=box, cx=round(cx, 1), cy=round(cy, 1), dx=round((cx - g['feet'][0]) / g['tile'], 1),
                    dy=round((g['feet'][1] - box[3]) / g['tile'], 1), conf=round(float(conf), 2), why=why, _w=list(wbox))

    def _moving(self, a, g, wb, body, prevs, t, expect):
        sh = [land_shift(p[1], wb, body) for p in prevs]; self._shift_last = sh[-1]
        d = None
        for (dx, dy, _), p in zip(sh, prevs):
            c = change(wb, p[1], (dx, dy)); d = c if d is None else np.minimum(d, c)
        fg = (d > CHANGE) & ~body; self._wb = wb
        if fg.mean() > BIGCHANGE: return None                          # a cut: nothing is read this picture
        if self.text: fg &= ~self._text_mask(a, g, wb.shape[:2])
        self._fg = fg
        out = []
        for wbox, ys, xs, n in _parts(fg, SPECK * WORK * WORK):
            look = look_of(wb, fg, wbox)
            name, dd, lid, tried = self.store.nearest(look, expect)
            why = f"moved ({n / WORK ** 2:.1f} tiles changed); land slide {sh[-1][0]},{sh[-1][1]}"
            if name is not None and dd <= MATCH:
                if name == NOTCREATURE: continue
                out.append(self._cand(g, wbox, name, 1 - dd / (2 * MATCH), why + f"; look {lid} at {dd:.2f} ({tried} tried)"))
            else:
                c = self._cand(g, wbox, None, min(1.0, n / (4 * WORK ** 2)), why + (f"; nearest {name} at {dd:.2f}" if name else "; store empty"))
                if self.save_unknown: c['id'] = self._save_unknown(a, g, wbox, look)
                out.append(c)
        return out

    def _text_mask(self, a, g, shape):
        import gametext
        m = np.zeros(shape, bool); k = WORK / g['tile']; x0, y0, x1, y1 = g['win']
        try: lns = gametext.lines(np.ascontiguousarray(a[y0:y1, x0:x1]), g['s'])
        except Exception: return m
        for ln in lns:
            # gametext.lines also finds sprites (a slime's white bow is a one-glyph 'line', grass a green one): only lines that
            # look like words (3+ glyphs, text colours) or numbers (2+ glyphs, damage colours) are masked; single digits are
            # left to the store ('~' looks)
            ng = len(ln.glyphs)
            if not ((ng >= 3 and ln.colour in ('white', 'orange', 'red', 'yellow')) or (ng >= 2 and ln.colour in ('orange', 'red'))): continue
            b = ln.box
            m[max(0, int(b[1] * k) - 1):int(b[3] * k) + 2, max(0, int(b[0] * k) - 1):int(b[2] * k) + 2] = True
        return m

    def _hold(self, out, g, wb, prev, t):
        """a thing found before (named or not) and not found moving now: held while its own patch is still where it was (land-shifted)."""
        dx, dy, _ = getattr(self, '_shift_last', None) or land_shift(prev[1], wb, _body_mask(wb.shape, g))
        keep = []
        for h in self.held:
            x0, y0, x1, y1 = h['wbox']; x0 += dx; x1 += dx; y0 += dy; y1 += dy
            if any(_overlap(c['_w'], (x0, y0, x1, y1)) > 0 for c in out): continue
            if t - h['t_moved'] > HOLD_S or x0 < 0 or y0 < 0 or x1 > wb.shape[1] or y1 > wb.shape[0]: continue
            best = (-1, 0, 0)
            for ey in (-1, 0, 1):
                for ex in (-1, 0, 1):
                    if y0 + ey < 0 or x0 + ex < 0 or y1 + ey > wb.shape[0] or x1 + ex > wb.shape[1]: continue
                    q = wb[y0 + ey:y1 + ey, x0 + ex:x1 + ex]; mk = h['mask'] if h['mask'].any() else np.ones(q.shape[:2], bool)
                    r = 1 - float(np.abs(q[mk] - h['patch'][mk]).max(axis=-1).mean()) / CHANGE      # 1 = the same pixels
                    if r > best[0]: best = (r, ex, ey)
            if best[0] >= HOLD_NCC and h['mask'].sum() >= SPECK * WORK * WORK:      # a sliver left of a part is not held
                wbox = (x0 + best[1], y0 + best[2], x1 + best[1], y1 + best[2])
                c = self._cand(g, wbox, h['name'], best[0] * .8, f"held: still, its own pixels differ by {(1 - best[0]) * CHANGE:.0f}, moved {t - h['t_moved']:.1f} s ago")
                out.append(c); keep.append(dict(h, wbox=wbox))
        for c in out:
            if not c['why'].startswith('held') and (HOLD_UNKNOWN or c['name'] is not None):
                x0, y0, x1, y1 = c['_w']; keep.append(dict(name=c['name'], wbox=(x0, y0, x1, y1), patch=wb[y0:y1, x0:x1].copy(), mask=self._fg[y0:y1, x0:x1].copy(), t_moved=t))
        self.held = keep
        return out

    def _search(self, a, g, wb, body, expect):
        """no earlier picture: look for the expected names' stored looks over the view (colour histogram per window of the look's
        size, then the shape of the matching pixels). Slower and store-dependent: the fallback for a single picture."""
        out = []; looks = [l for l in self.store.looks if l['name'] in set(expect)]
        if not looks: return out
        h, w = wb.shape[:2]; q = np.clip(wb // 64, 0, 3); idx = q[..., 0] * 16 + q[..., 1] * 4 + q[..., 2]
        onehot = np.zeros((h + 1, w + 1, 64), np.float32)
        np.add.at(onehot, (np.arange(h)[:, None] + 1, np.arange(w)[None, :] + 1, idx), 1)
        ii = onehot.cumsum(0).cumsum(1)                               # integral histogram
        hits = []
        for l in looks:
            bw, bh = max(4, int(round(l['w'] * WORK))), max(4, int(round(l['h'] * WORK)))
            if bw >= w or bh >= h: continue
            step = max(2, WORK // 4)
            for y in range(0, h - bh, step):
                hs = ii[y + bh, bw:, :] - ii[y, bw:, :] - ii[y + bh, :-bw, :] + ii[y, :-bw, :]
                hs = hs[::step]; tot = hs.sum(1, keepdims=True); tot[tot == 0] = 1; hs = hs / tot
                fill = float(l['shape'].mean())                       # the look's own share of its box; the rest is background
                inter = np.minimum(hs, l['hist'][None, :] * fill).sum(1) / max(fill, .05)
                for xi in np.nonzero(inter >= 1 - MATCH)[0]:
                    x = xi * step
                    if not body[y:y + bh, x:x + bw].any(): hits.append((float(inter[xi]), (x, y, x + bw, y + bh), l))
        hits.sort(key=lambda z: -z[0])
        for sc, b, l in hits:
            if any(_overlap(b, c['_w']) > 0 for c in out): continue
            out.append(self._cand(g, b, l['name'], sc, f"searched for the expected look {l['id']}: colour {sc:.2f}"))
            if len(out) >= 8: break
        return out

    # unknown looks ------------------------------------------------------------------------------------
    def _save_unknown(self, a, g, wbox, look):
        os.makedirs(self.unknown_dir, exist_ok=True)
        if self._seen_unknown is None:
            self._seen_unknown = []
            for f in os.listdir(self.unknown_dir):
                if f.endswith('.json'):
                    try: r = json.load(open(os.path.join(self.unknown_dir, f))); self._seen_unknown.append((f[:-5], _as_look(r['look'])))
                    except Exception: pass
        for uid, l in self._seen_unknown:
            if dist(look, l) <= MATCH / 2: return uid                 # the same new look: saved once
        k = g['tile'] / WORK; x0, y0 = g['win'][:2]; p = g['tile']
        box = [int(x0 + wbox[0] * k), int(y0 + wbox[1] * k), int(x0 + wbox[2] * k), int(y0 + wbox[3] * k)]
        uid = hashlib.md5(f"{self.tag} {getattr(self, '_t', 0):.2f} {box}".encode()).hexdigest()[:8]
        x0w, y0w, x1w, y1w = wbox
        np.savez_compressed(os.path.join(self.unknown_dir, uid + '.npz'), patch=self._wb[y0w:y1w, x0w:x1w].astype(np.uint8),
                            mask=self._fg[y0w:y1w, x0w:x1w])            # the raw look: relearn() recomputes it with newer code
        H, W = a.shape[:2]; c = a[max(0, int(box[1] - p)):min(H, int(box[3] + p)), max(0, int(box[0] - p)):min(W, int(box[2] + p))]
        im = Image.fromarray(np.ascontiguousarray(c)); im = im.resize((max(1, int(im.width / g['s'])), max(1, int(im.height / g['s']))))
        im.save(os.path.join(self.unknown_dir, uid + '.png'))
        json.dump(dict(tag=self.tag, t=round(float(getattr(self, '_t', 0)), 1), box=box, look=_rec(look)), open(os.path.join(self.unknown_dir, uid + '.json'), 'w'))
        self._seen_unknown.append((uid, look)); return uid


def _overlap(a, b):
    w = min(a[2], b[2]) - max(a[0], b[0]); h = min(a[3], b[3]) - max(a[1], b[1])
    return max(0, w) * max(0, h)


def find(a, expect=None, prev=None, store=None, save_unknown=True):
    """one picture (with its earlier pictures in prev, oldest first, about .3 s apart) -> candidates (see the module text)."""
    f = Finder(store=store, save_unknown=save_unknown)
    if prev is not None:
        prev = prev if isinstance(prev, (list, tuple)) else [prev]
        for i, p in enumerate(prev[-2:]): f.hist.append((-.33 * (len(prev[-2:]) - i), _work(p, geom(p.shape)), geom(p.shape)))
    return f.feed(a, 0.0, expect)


# ---------------------------------------------------------------- teaching
def label(uid, name, path=STORE):
    r = json.load(open(os.path.join(UNKNOWN, uid + '.json')))
    try: raw = json.load(open(path, encoding='utf8'))
    except Exception: raw = {'looks': []}
    raw['looks'] = [l for l in raw['looks'] if l.get('id') != uid]
    raw['looks'].append(dict(r['look'], id=uid, name=name, tag=r.get('tag', '')))
    save_store(raw, path)
    lab = dict(json.load(open(os.path.join(STORE_DIR, 'labels.json')))) if os.path.exists(os.path.join(STORE_DIR, 'labels.json')) else {}
    lab[uid] = name; json.dump(lab, open(os.path.join(STORE_DIR, 'labels.json'), 'w'), indent=0)
    os.makedirs(os.path.join(STORE_DIR, 'looks'), exist_ok=True)
    try: Image.open(os.path.join(UNKNOWN, uid + '.png')).save(os.path.join(STORE_DIR, 'looks', uid + '.png'))
    except Exception: pass
    return len(raw['looks'])


def relearn(path=STORE):
    """rebuild the store from labels.json and the raw looks (ID.npz) with the current look_of."""
    lab = json.load(open(os.path.join(STORE_DIR, 'labels.json')))
    raw = {'looks': []}
    for uid, name in lab.items():
        f = os.path.join(UNKNOWN, uid + '.npz')
        if not os.path.exists(f): continue
        z = np.load(f); p, m = z['patch'].astype(np.int16), z['mask']
        look = look_of(p, m, (0, 0, m.shape[1], m.shape[0]))
        raw['looks'].append(dict(_rec(look), id=uid, name=name))
    save_store(raw, path); return len(raw['looks'])


def unknown_sheet(n=60, out=os.path.join(RUNS, 'unknown_sheet.png'), only_new=True):
    from PIL import ImageDraw
    lab = json.load(open(os.path.join(STORE_DIR, 'labels.json'))) if os.path.exists(os.path.join(STORE_DIR, 'labels.json')) else {}
    fs = sorted([f[:-5] for f in os.listdir(UNKNOWN) if f.endswith('.json')], key=lambda u: os.path.getmtime(os.path.join(UNKNOWN, u + '.json')))
    fs = [u for u in fs if not (only_new and u in lab)][:n]
    cell = 128; cols = 8; rows = max(1, (len(fs) + cols - 1) // cols); S = Image.new('RGB', (cols * cell, rows * (cell + 14)), (40, 40, 40))
    for i, u in enumerate(fs):
        im = Image.open(os.path.join(UNKNOWN, u + '.png')); f = min(cell / im.width, cell / im.height, 3.0)
        im = im.resize((max(1, int(im.width * f)), max(1, int(im.height * f))), Image.NEAREST)
        S.paste(im, ((i % cols) * cell, (i // cols) * (cell + 14) + 14))
        ImageDraw.Draw(S).text(((i % cols) * cell + 2, (i // cols) * (cell + 14)), u, fill=(255, 255, 0))
    S.save(out); return fs, out


def draw(a, cands, out):
    from PIL import ImageDraw
    im = Image.fromarray(a); d = ImageDraw.Draw(im)
    for c in cands:
        col = (255, 60, 60) if c['name'] is None else (60, 255, 60)
        d.rectangle(c['box'], outline=col); d.text((c['box'][0], max(0, c['box'][1] - 10)), str(c['name'] or c.get('id', '?')), fill=col)
    im.save(out)


def selftest():
    """a bright 2 x 1.5 tile thing hops across a sliding land: found, named after one label, dropped after '~'."""
    rng = np.random.default_rng(0); H, W = 192, 512
    land = np.kron(rng.integers(40, 140, (H // 16, (W + 200) // 16 + 1, 3)), np.ones((16, 16, 1)))[:H, :W + 200].astype(np.uint8)   # tiles of 16 px
    tmp = os.path.join(RUNS, 'selftest'); store_p = os.path.join(tmp, 'store.json')
    import shutil; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    def pic(k, x, y):
        a = land[:, 6 * k:6 * k + W].copy(); a[y:y + 24, x:x + 32] = (200, 210, 230); a[y + 4:y + 8, x + 6:x + 10] = 20; return a
    st = Store(store_p); f = Finder(store=st, unknown_dir=tmp, text=False)
    r = [f.feed(pic(k, 60 + 30 * k, 120 - 4 * (k % 2)), k * .33) for k in range(4)]
    assert r[-1] and r[-1][0]['name'] is None, r
    uid = r[-1][0]['id']; rec = json.load(open(os.path.join(tmp, uid + '.json')))
    raw = {'looks': [dict(rec['look'], id=uid, name='Thing')]}; save_store(raw, store_p); st.reload()
    f2 = Finder(store=st, unknown_dir=tmp, text=False); r2 = [f2.feed(pic(k, 440 - 30 * k, 120 - 4 * (k % 2)), k * .33) for k in range(4)]
    assert r2[-1] and r2[-1][0]['name'] == 'Thing', r2[-1]
    raw['looks'][0]['name'] = NOTCREATURE; save_store(raw, store_p); st.reload()
    f3 = Finder(store=st, unknown_dir=tmp, text=False); r3 = [f3.feed(pic(k, 440 - 30 * k, 120), k * .33) for k in range(4)]
    assert not r3[-1], r3[-1]
    print('selftest ok: found unknown, named after one label, dropped after "~";', f'{np.median(f.ms):.1f} ms a picture')


def _main(argv):
    if argv and argv[0] == 'label' and len(argv) >= 3:
        have = {f[:-5] for f in os.listdir(UNKNOWN) if f.endswith('.json')}
        for uid in argv[1].split(','):
            m = [h for h in have if h == uid] or [h for h in have if h[:5] == uid[:5]]          # a misread last letter is forgiven
            if len(m) != 1: print(uid, 'NOT FOUND (or not unique): nothing learned'); continue
            print(m[0], '->', argv[2], '; store holds', label(m[0], argv[2]))
    elif argv and argv[0] == 'relearn':
        print('store rebuilt:', relearn(), 'looks')
    elif argv and argv[0] == 'unknown':
        fs, out = unknown_sheet(int(argv[1]) if len(argv) > 1 else 64); print(len(fs), 'unlabelled looks; sheet', out); print(' '.join(fs))
    elif argv and argv[0] == 'store':
        st = Store(); from collections import Counter; print(Counter(l['name'] for l in st.looks))
        ok = n = 0                                                    # leave-one-out on the store: each look named by the others
        for i, l in enumerate(st.looks):
            others = [m for j, m in enumerate(st.looks) if j != i]
            if not others: break
            d = sorted((dist(l, m), m['name']) for m in others)[0]; n += 1; ok += (d[1] == l['name'] and d[0] <= MATCH)
        print(f'leave-one-out: {ok} of {n} looks named by the others within MATCH {MATCH}')
    elif argv and argv[0] == 'read':
        pics = [np.asarray(Image.open(p).convert('RGB')) for p in argv[1:]]
        r = find(pics[0], prev=pics[1:][::-1] or None)
        for c in r: print(c)
        draw(pics[0], r, os.path.join(RUNS, 'read.png'))
    elif argv and argv[0] == 'selftest':
        selftest()
    else:
        print(__doc__)


if __name__ == '__main__':
    _main(sys.argv[1:])
