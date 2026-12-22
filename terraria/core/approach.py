"""core/approach.py   Is something coming at me, from which side, how far, how fast, and is it a kind I know?
One sense with one question (design section 10: a sense answers a question from knowledge). Pictures in, nothing out to the game.

    A = Approach();  A.feed(a, t) -> [{"name", "box", "dx", "dy", "dist", "side", "vx", "vy", "speed", "closing", "moving",
                                       "look", "conf", "id", "why"}, ...] nearest first
        a     the kill camera's crop (512 x 192, 16 px a tile, my body middle at 256,128) or a whole screen (as creatures.geom)
        t     seconds (the loop feeds about 3 pictures a second)
        dx,dy tiles from my feet (east +, UP +); dist tiles; side 'left' / 'right' / 'on me' (|dx| < .5)
        vx,vy its own speed in the WORLD (my motion removed), tiles a second over the last second; speed = |v|
        closing True when its distance to me fell by more than its own size over the last second (it comes at me)
        moving False = it travelled before and now sits still where it was (held, at most HOLD_S)
        name  a kind named by SILHOUETTE (the store of labelled masks), or None (a travelling thing of no known shape: saved
              once under runs/approach/unknown/ for labelling); look: its mean colour in words (refines, never names)
    A.status  one line: what this sense cannot say this picture (e.g. "still things are not this sense's job")

HOW (three ideas, each general):
 1 EXPLAIN THE MOTION FIRST. Between two pictures the view is a few sheets each sliding as one (tiles at my speed, each backdrop
   layer slower, sky and UI still). Candidate slides come from the pair itself: the strongest peaks of a phase correlation of edge
   pictures over the whole view and over each of 8 blocks, plus no slide. Sheets are accepted greedily while one more explains
   at least SHEET_MIN of the view that the others did not. A pixel is explained when its colour lies inside the 3 x 3 range of
   the earlier picture under some accepted sheet; what no sheet explains, against both earlier pictures, is a candidate part.
 2 A CREATURE TRAVELS; A FLICKER STAYS. Parts are followed in WORLD coordinates (the tile sheet's slide is my own motion and is
   taken out). A track is reported once its world place has moved by more than its own size (grass, torches, water, leaves
   change in place and never do). Near my body (MINE tiles) my own sword and held light move with me: a track never seen
   outside that reach is explained by me and not reported (a creature that came in from outside keeps its track).
 3 SHAPE, NOT COLOUR. A track's name comes from its silhouette (the mask of what changed where it now is, taken only when it moved
   more than its own size since the picture before, so the mask is the whole body and not a rim), compared as gametext.py
   compares glyphs: area-averaged to a grid, 3 x 3 blurred, plus its size in tiles; flipped too (a creature faces both ways).
   The store is the masks I labelled by eye (knowledge/creatures/labels.json + runs/creatures/unknown/ID.npz). Kinds are
   families: 'Green Slime' and every hatted or wrapped slime are a Slime; the colour word may say which.

CONSTANTS (source of each):
  WORK = 8 px a tile, CHANGE = 24, SPECK = .15 tile^2, GROUP = .5 tile, BIGCHANGE = .35   as creatures.py (measured there)
  SHEET_MIN = .025      a sheet must explain 2.5 % of the view: 1.5 x the area of a zombie (2 x 3 tiles, the largest common
                        surface creature, wiki) in the 32 x 12 tile crop, so a creature's own slide is never taken for a sheet
  GATE = 1.5 + 15 * dt tiles   association: a creature's middle moves at most 15 tiles a second (slime hop: 11 tiles/s measured by
                        eye on c38 dev truth 150.6-153.6; zombie walk about 4), plus 1.5 tiles for a middle by parts
  MINE = 3.5 tiles      my sword's reach from my body middle: Wooden Sword sprite 32 px = 2 tiles from the hand, the hand up to 1 tile
                        across and 1 up from the middle (1.4), so a part that is the blade's tip alone sits up to 3.4 tiles away.
                        A track never seen outside it is mine (sword, held torch); a creature that came in from outside is kept
  TRACK_S = 1.0         a track lives 1 s unseen (3 pictures): a hopping slime is a part in every picture while in the air
  HOLD_S = 5.0          a reported thing that sits still is held this long: slime ground time max 5.13 s (foes_calib.json)
  HOLD_DIFF = .5        held while its own pixels, where it sat (land-shifted, +-1 px), differ on average by at most .5 x CHANGE
  WHOLE = .7            a track is named by its whole-body views only: silhouettes of at least .7 x its biggest (a slime squashed
                        on landing keeps about .75 of its standing area, by eye on w03 dev); smaller views are fragments (rim, half)
  SHAPE_GRID = 12 x 12  silhouette grid; MATCH from leave-one-out on the labelled masks (printed by `approach.py store`)

22 DEC EVENING: THE SENSE PROPOSES, THE GAME NAMES (design section 10 rules 2, 3, 4, 8).
 Of 126 false reports on the four development stretches, sorted by eye on enlarged crops (runs/approach/diag/), 91 were my own
 effects (43 my swing, 19 tile box or pointer, 19 damage or pickup text, 4 the tile I dug, 3 my torch, 3 dust of my hits),
 24 the world changing in place (grass, branches, backdrop), 9 no visible cause, 2 real creatures the labels missed.
 B. WHAT MY BODY DID IS NOT A CREATURE. feed(a, t, body) takes what the body knows this picture (Body.at: pointer, keys held, from
    the key log). A changed part is mine when (each rule general, its source beside its constant):
      swing   use held now or USE_AFTER ago, and the part lies wholly within SWING_R of my body's middle
      pointer the part touches the logged pointer (within PTR_R)
      tool    a part no bigger than TOOL_BOX inside my tile reach (REACH_X, REACH_Y), with use or smart held or lying toward
              the pointer (within CONE degrees): the tile box, the tile I dig or place
      touch   the part comes within NEAR_ME of my body's middle: my held item, my own sprite (torch, pickaxe, sword at rest)
    A part that is mine never starts a track and never continues a candidate (my swing took over a candidate beside me in
    w02); it may continue a track already named a creature (a creature that came at me and touches me).
    text    a track that has only ever risen, almost straight up (RISE_DX), is floating text (damage, pickups), not a walker;
            a named track whose last three sightings rise so is not reported (it slid onto the number rising off a creature I hit)
 C. A MOVER IS A CANDIDATE UNTIL THE GAME NAMES IT. A track that travelled and is not mine is a candidate. A new candidate is named
    from the store of answers (silhouettes confirmed this session) if its whole-body silhouette matches one; else, unless its
    place and colour are remembered as not-a-creature, the sense emits an ask: put the pointer at `point` and read the name the
    game prints beside the pointer. confirm(id, name): a name makes it a creature and stores its silhouettes under that name;
    None stores its world places and colour as not-a-creature (never asked again). A candidate closing on me fast (it reaches me
    within COMING_S) is reported at once as name None, state 'coming'. Reports: state 'creature' (named) or 'coming'.
22 DEC LATE: WHY EVENTS WERE MISSED, AND WHAT CHANGED (seen sets h39 h63 h54 h54c h14 w03 c38 c44; held-out g65n g65d never tuned on)
 Contrast of the 11 found and 13 missed events of the rework (runs/approach/diag: every part near each event and the rule that took it):
 every found event was first seen outside my reach and kept a part of its own in its first two pictures; 7 of the 13 misses lost
 their part in the onset picture or the next to an own-effect rule (4 'my tool': a small slime or bunny part within tile reach while
 use was held, in any direction; 4 'touches me'; one both), 3 had no part or one sighting while I moved fast (h63 jump, land slide
 28,-20 px), 3 are scoring gaps (no labelled picture at the logged times: h14, h54 519 s).
  tool    the tile box, a dug or placed tile lie TOWARD THE POINTER (smart cursor): the rule now needs that direction (CONE) whenever
          the pointer is known; use held alone no longer makes every small part in reach mine. Seen sets: events 8 -> 12 of 18.
  carry   a part of mine may carry on a proposed track that was first seen outside my swing reach (it came at me), not only a named
          one (_came_in).
  not     a remembered not-a-creature place hides a candidate only if its WHOLE path lies in that place (a thing that came in from
          elsewhere is not that place's flicker): a wrong 'nothing' no longer hides a later creature that walks there.
  size    a part continues a track only within SIZE_K of the track's size (a digit or a merged crowd is not the slime beside it).
  text    text lines are looked for only round changed parts (same masks on the seen sets; 175 -> ~5 ms a picture).
 Tried and dropped (seen sets, by measurement): a slide test (does the part move as one shape?) did not separate creature parts from
 mine (share above a control slide: creature parts .58 vs others .34 at the best cut); a reach bound on 'touches me' and a swing-side
 rule lost events or did nothing.
Sends no input to the game."""
import json, os, sys, time
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
import creatures as C

KN = os.path.join(HERE, '..', 'knowledge', 'creatures')
RUNS = os.path.join(HERE, 'runs', 'approach')
UNKNOWN = os.path.join(RUNS, 'unknown')
WORK, CHANGE, SPECK, GROUP, BIGCHANGE = C.WORK, C.CHANGE, C.SPECK, C.GROUP, C.BIGCHANGE
SHEET_MIN = .025
GATE0, GATE_V = 1.5, 15.0
MINE = 3.5
TRACK_S = 1.0
HOLD_S = 5.0
HOLD_DIFF = .5
WHOLE = .7
GH = GW = 12
MATCH = None                     # set from the store's leave-one-out (Shapes.__init__); see `approach.py store`
FAMILY = {'Green Slime': 'Slime', 'Blue Slime': 'Slime', 'Slime': 'Slime'}
NOT = '~'
# B. what my body did (sources: by eye on the 91 false reports of my own effects, dev stretches c44 c38 w03 w02, 22 Dec;
#    their geometry printed by runs/approach/diag/causes.json)
USE_AFTER = .5      # s: a swing of the Wooden Sword or a pickaxe lasts about 20-25 game ticks (.33-.42 s, wiki useTime); +1 picture
SWING_R = 3.75      # tiles from my body's middle: the farthest corner of 43 swing parts by eye was 3.7 tiles (blade 2 tiles + hand)
PTR_R = 2.0         # tiles from a pointer place of the last USE_AFTER: the arrow lies below and right of its tip, and the log
                    # samples the mouse between pictures (pointer parts by eye at .8-2.0 tiles from the logged place)
REACH_X, REACH_Y = 6.0, 5.0  # tiles from my middle: the game's tile reach is 5 x 4 tiles beyond my body (Player.tileRange, wiki
                    # "Range"); 19 tile-box, dig and torch parts lay within |dx| 5.6, |dy| 4.4
TOOL_BOX = 1.6      # tiles: the tool rule takes only parts no bigger than this both ways (tile-box, held-torch and dug-tile
                    # parts by eye: at most 1.5 x 1.5 away from my body); a sword fight's slimes within reach are bigger or merged
CONE = 45           # degrees: the smart tile box lies toward the pointer (14 of 19 tile-box parts within 26 degrees)
NEAR_ME = 1.5       # tiles from my body box: what first appears touching me is my held item or my own sprite (6 parts at 0-1.2)
RISE_DX = .5        # tiles: text floats up with at most this sideways drift (game CombatText/PopupText rise straight; 19 text parts)
# C. asks and answers
COMING_S = 3.0      # s: a candidate that would reach me within this (distance / closing speed) is reported before it is named;
                    # a zombie walks about 4 tiles a second, so 3 s is 12 tiles: time to turn and swing (my sword ~3.5 tiles)
ASK_WAIT = .4       # s: a candidate with no whole-body silhouette yet waits one more picture for one (to be named from the store)
NOT_R = 1.5         # tiles: a remembered not-a-creature place covers its size or this, whichever is larger
NOT_RGB = 40        # mean colour distance (0-255 per channel) within which a remembered place's look is the same look
# D. (22 Dec late) see the 22 DEC LATE note in the header
SIZE_K = 2.5        # a part continues a track only if its size is within this factor of the track's (median) size: a slime
                    # squashed or stretched keeps .75-1.3 of its size, a rim fragment about half; a damage digit (.6 tile) or a
                    # crowd merged with my sword (6+ tiles) is not the slime it sits beside
TEXT_PAD = 1.0      # tiles round a changed part within which text lines are looked for (text is only a problem where it changed)


def family(name):
    return FAMILY.get(name, name)


# ---------------------------------------------------------------- B. the body's own record
class Body:
    """What my body did, from a key log: claude_NN.jsonl beside each of my films (dig.keylog: t, keys held, mouse as a share of
    the game picture seen from its middle). Films with one: claude_01..64 (claude_08 too); the kill-camera crops of 22 Dec
    (runs/cam/w02, w03) lie inside claude_64 (their offset: the first crop file's time minus claude_64.json 'begin').
    The loop's own traces (runs/*.ticks.jsonl, *.events.jsonl) hold the task and stance only, no pointer and no keys.
    at(t) -> {'mouse': (mx, my) share, 'use': use held within USE_AFTER, 'smart': smart key within USE_AFTER,
              'move': a move key within 1 s, 'keys': keys held now}"""

    def __init__(self, rows, offset=0.0):
        self.rows = rows; self.ts = [r[0] for r in rows]; self.off = offset

    @classmethod
    def from_film(cls, film, offset=0.0):
        import dig
        return cls(dig.keylog(film), offset)

    def at(self, t):
        import bisect
        if not self.rows: return None
        t = t + self.off; i = min(max(bisect.bisect_right(self.ts, t) - 1, 0), len(self.rows) - 1)
        _, keys, mx, my = self.rows[i]; use = smart = move = False; j = i; mice = []
        while j >= 0 and self.ts[j] >= t - 1.0:
            k = self.rows[j][1]; recent = self.ts[j] >= t - USE_AFTER
            if recent or j == i: mice.append(tuple(self.rows[j][2:4]))
            use |= recent and ('use' in k); smart |= recent and ('smart' in k); move |= bool(k & {'left', 'right', 'jump'}); j -= 1
        return dict(mouse=(mx, my), mice=mice[::-1], use=use, smart=smart, move=move, keys=sorted(keys))


def pointer_px(mouse, shape):
    """the key log's mouse share -> picture px: the whole game picture, or the kill camera's crop (replay.cam_crop: 1080 scale)."""
    mx, my = mouse; H, W = shape[:2]
    if W >= 1000: return (mx + .5) * W, (my + .5) * H
    return (mx + .5) * 1920 - (960 - 256), (my + .5) * 1080 - (534 - 128)


# ---------------------------------------------------------------- 1 sheets
_WIN = {}


def _fft(e):
    """the windowed spectrum of an edge picture (the Hann window per shape is made once)."""
    h, w = e.shape
    if (h, w) not in _WIN: _WIN[(h, w)] = np.outer(np.hanning(h), np.hanning(w)).astype(np.float32)
    return np.fft.rfft2(e * _WIN[(h, w)])


def _peaks(ea, eb, k, A=None, B=None):
    """k strongest phase-correlation peaks (dx, dy) that move picture a onto b (A, B: their spectra, if already made)."""
    h, w = ea.shape
    if h < 8 or w < 8: return []
    A = _fft(ea) if A is None else A; B = _fft(eb) if B is None else B; R = B * np.conj(A); R /= np.abs(R) + 1e-6
    c = np.fft.irfft2(R, s=(h, w)); out = []
    for _ in range(k):
        i = int(np.argmax(c)); dy, dx = divmod(i, w)
        out.append((dx if dx <= w // 2 else dx - w, dy if dy <= h // 2 else dy - h))
        c[max(0, dy - 1):dy + 2, max(0, dx - 1):dx + 2] = -1
    return out


def _resid(wb, lohi, s):
    """per pixel: how far b's colour lies outside the earlier picture's 3x3 range (lohi, per channel) slid by s; uncovered: 255."""
    lo, hi = lohi; h, w = wb.shape[:2]; dx, dy = s
    d = np.full((h, w), 255, np.int16)
    if abs(dx) >= w or abs(dy) >= h: return d
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    b = wb[yd, xd]; e = np.maximum(lo[ys, xs] - b, b - hi[ys, xs])
    d[yd, xd] = np.maximum(np.maximum(np.maximum(e[..., 0], e[..., 1]), e[..., 2]), 0)
    return d


_PACK = []   # (picture, its pack): each picture is used in up to four pairs (twice as the later, twice as the earlier)


def _pack(wim, body):
    """a picture's masked edges, their spectra over the whole view and the 8 blocks, and its 3x3 colour range (made once)."""
    for w0, pk in _PACK:
        if w0 is wim: return pk
    e = C._edges(wim); e[body] = 0; h, w = e.shape; bh, bw = h // 2, w // 4
    blocks = [(slice(by * bh, (by + 1) * bh), slice(bx * bw, (bx + 1) * bw)) for by in range(2) for bx in range(4)]
    pk = dict(e=e, F=_fft(e), blocks=blocks, FB=[_fft(e[sl]) if min(e[sl].shape) >= 8 else None for sl in blocks], lohi=None)
    _PACK.append((wim, pk)); del _PACK[:-6]
    return pk


def sheets(wa, wb, body):
    """-> (accepted slides [(dx, dy)], least residual over them per pixel). Candidate slides from the pair itself."""
    pa, pb = _pack(wa, body), _pack(wb, body); ea, eb = pa['e'], pb['e']
    cand = [(0, 0)] + _peaks(ea, eb, 6, pa['F'], pb['F'])
    for sl, A, B in zip(pa['blocks'], pa['FB'], pb['FB']):
        cand += _peaks(ea[sl], eb[sl], 2, A, B)
    cand = list(dict.fromkeys(cand))
    if pa['lohi'] is None: pa['lohi'] = C._range3(wa)
    lohi = pa['lohi']; R = {s: _resid(wb, lohi, s) for s in cand}
    N = float((~body).sum()); expl = body.copy(); acc = []; best = np.full(wb.shape[:2], 255, np.int16)
    OK = {s: R[s] <= CHANGE for s in cand}
    while len(acc) < 6:
        gains = {s: int((OK[s] & ~expl).sum()) for s in cand if s not in acc}
        if not gains: break
        s = max(gains, key=gains.get)
        if gains[s] < SHEET_MIN * N and acc: break
        acc.append(s); expl |= OK[s]; best = np.minimum(best, R[s])
    for s in acc:                       # the strip a sheet uncovers (the land coming into view as I walk) is unknown, not changed
        if s == (0, 0): continue
        h, w = best.shape; dx, dy = s
        if dx > 0: best[:, :dx] = 0
        if dx < 0: best[:, w + dx:] = 0
        if dy > 0: best[:dy, :] = 0
        if dy < 0: best[h + dy:, :] = 0
    return acc, best


# ---------------------------------------------------------------- 3 shapes
def _norm(m):
    """area-average a mask into GH x GW, then 3x3 blur (gametext._norm and _blur)."""
    h, w = m.shape; ys = np.arange(h) * GH // h; xs = np.arange(w) * GW // w
    out = np.zeros((GH, GW)); cnt = np.zeros((GH, GW))
    np.add.at(out, (ys[:, None].repeat(w, 1), xs[None, :].repeat(h, 0)), m.astype(float))
    np.add.at(cnt, (ys[:, None].repeat(w, 1), xs[None, :].repeat(h, 0)), 1.0)
    if (cnt == 0).any():
        nn = m[(np.arange(GH) * h // GH)][:, (np.arange(GW) * w // GW)].astype(float); z = cnt == 0; out[z] = nn[z]; cnt[z] = 1
    s = out / cnt; p = np.pad(s, 1, mode='edge')
    return sum(p[1 + dy:1 + dy + GH, 1 + dx:1 + dx + GW] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9.0


def solid(m, r=1):
    """a mask closed by r px (dilate, then erode) with its holes filled: a creature's body is one solid blob, while what changed
    is often only its rim and the pixels unlike the backdrop behind it."""
    import gametext
    p = np.pad(m, r + 1); d = C._dilate(p, r); e = ~C._dilate(~d, r)
    out = e[r + 1:-r - 1, r + 1:-r - 1].copy(); h, w = out.shape
    for yy, xx in gametext.components(~out):
        if yy.min() > 0 and xx.min() > 0 and yy.max() < h - 1 and xx.max() < w - 1: out[yy, xx] = True
    return out


def silhouette(m):
    """mask (work px) -> (shape GH x GW, (w, h) tiles): made solid, cropped to its own box."""
    m = solid(m)
    ys, xs = np.nonzero(m)
    if not len(ys): return None
    m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return _norm(m), (m.shape[1] / WORK, m.shape[0] / WORK)


def sdist(a, b):
    """0 = the same silhouette: mean squared grid difference (the better of the two facings) + size (log ratio, squared, / 4)."""
    s = min(float(((a[0] - b[0]) ** 2).mean()), float(((a[0][:, ::-1] - b[0]) ** 2).mean()))
    z = (np.log(max(a[1][0], .2) / max(b[1][0], .2)) ** 2 + np.log(max(a[1][1], .2) / max(b[1][1], .2)) ** 2) / 4
    return s + float(z)


SHAPES = os.path.join(RUNS, 'shapes.json')


class Shapes:
    """the store of labelled silhouettes (runs/approach/shapes.json, built by `approach.py teach` from the looks I labelled by eye:
    knowledge/creatures/labels.json gives film, time and box; the silhouettes are this sense's own, taken from those films)."""

    def __init__(self, exclude=(), path=SHAPES):
        global MATCH
        raw = json.load(open(path, encoding='utf8')) if os.path.exists(path) else {'items': []}
        self.items = [(r['name'], r['key'], (np.asarray(r['grid'], float).reshape(GH, GW), tuple(r['wh'])))
                      for r in raw['items'] if r['name'] not in exclude]
        if MATCH is None: MATCH = self.loo()[2] if len(self.items) > 1 else .05

    def nearest(self, s):
        best = (None, 9.0, None)
        for name, key, t in self.items:
            d = sdist(s, t)
            if d < best[1]: best = (name, d, key)
        return best

    def loo(self):
        """leave-one-out, leaving out the whole track (its other sightings are near copies): each track's silhouettes named by
        the other tracks. MATCH = the same-kind p90 (9 of 10 sightings of a known kind are named); with a second kind in the
        store, midway between that and the other-kind p10 if they do not overlap (the old store's rule, creatures.MATCH)."""
        same, other = [], []
        for i, (n, k, s) in enumerate(self.items):
            tk = k.rsplit(':', 1)[0]
            ds = [(sdist(s, t), m) for (m, k2, t) in self.items if k2.rsplit(':', 1)[0] != tk]
            a = [d for d, m in ds if m == n]; b = [d for d, m in ds if m != n]
            if a: same.append(min(a))
            if b: other.append(min(b))
        p90 = float(np.percentile(same, 90)) if same else .05; p10 = float(np.percentile(other, 10)) if other else 9.0
        return p90, p10, ((p90 + p10) / 2 if p10 > p90 and p10 < 9 else p90)


TEACH_TRUTH = (('runs/cam/w03', 0, 1e9, 'w03.json', False), ('runs/cam/w02', 0, 6, 'w02_bunny.json', False),
               ('E:/Claude Play Games/videos/claude_38.mkv', 113.5, 222.5, 'c38.json', True))


def teach(out=SHAPES):
    """the store from what I labelled by eye. (1) labels.json: each labelled look's film tag, time and box (runs/creatures/unknown/
    ID.json), '~' included (my sword, digits, bars: things that move but are not creatures); (2) the dev truth files (w03,
    w02 0-6 s, c38: kind and middle by eye). The sense is replayed over each film; the track that holds a labelled place at that
    time is that kind, and its whole-body silhouettes go into the store. claude_44 (the held-out stretch) is never used."""
    import replay
    lab = json.load(open(os.path.join(KN, 'labels.json'), encoding='utf8'))
    jobs = {}
    for uid, name in lab.items():
        if name == NOT: continue            # '~' labels named the OLD finder's parts (often a fragment of a slime: its bar, its dust);
                                            # on my tracks they named whole slimes '~' (22 Dec, leave-one-out): not transferable
        r = json.load(open(os.path.join(C.UNKNOWN, uid + '.json')))
        b = r['box']; jobs.setdefault((os.path.join(HERE, 'runs', 'cam', r['tag']), 0, 1e9, False), []).append((r['t'], ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2), family(name), 0))
    for src, t0, t1, tf, crop in TEACH_TRUTH:
        T = json.load(open(os.path.join(KN, 'truth', tf), encoding='utf8'))['frames']
        src = src if os.path.isabs(src) or ':' in src else os.path.join(HERE, src)
        for k, v in T.items():
            for th in v:
                if len(th) > 3: continue
                jobs.setdefault((src, t0, t1, crop), []).append((float(k), (th[1], th[2]), family(th[0]), 1))
    items = []
    for (src, t0, t1, crop), ls in jobs.items():
        A = Approach(shapes=Shapes(path='-none-'), log=True, save_unknown=False)
        for t, a in replay.frames(src, t0, t1, .33, crop=crop): A.feed(a, t)
        names = {}
        for t, (x, y), name, _ in ls:          # the track whose box middle is within a tile of the labelled middle (16 crop px)
            for (tt, tid, cb, s) in A.sil_log:
                if abs(tt - t) < .06 and abs((cb[0] + cb[2]) / 2 - x) <= 16 and abs((cb[1] + cb[3]) / 2 - y) <= 16: names[tid] = name
        big = {}
        for (tt, tid, cb, s) in A.sil_log: big[tid] = max(big.get(tid, 0), s[1][0] * s[1][1])
        tag = os.path.basename(src.rstrip('/\\'))
        for (tt, tid, cb, s) in A.sil_log:
            if tid in names and s[1][0] * s[1][1] >= WHOLE * big[tid]:
                items.append(dict(name=names[tid], key=f'{tag}:{tid}:{tt:.1f}', grid=[round(float(v), 3) for v in s[0].ravel()],
                                  wh=[round(float(v), 2) for v in s[1]]))
        from collections import Counter
        print(tag, len(ls), 'labelled places ->', Counter(names.values()), 'tracks', flush=True)
    os.makedirs(os.path.dirname(out), exist_ok=True); json.dump(dict(items=items), open(out, 'w'), indent=0)
    return len(items)


def colour_word(px):
    """mean colour of a part's pixels in a word: refines a name, never decides it."""
    if not len(px): return None
    r, g, b = [float(v) for v in px.reshape(-1, 3).mean(0)]
    mx, mn = max(r, g, b), min(r, g, b)
    if mx - mn < 25: return 'grey' if mx > 70 else 'dark'
    return {0: 'red', 1: 'green', 2: 'blue'}[int(np.argmax([r, g, b]))]


# ---------------------------------------------------------------- 2 tracks
class Track:
    n = 0

    def __init__(self, t, wx, wy, box, m, rel):
        Track.n += 1; self.id = Track.n; self.obs = [(t, wx, wy, box, rel)]; self.t_last = t; self.reported = False
        self.sils = []; self.look = None; self.size = max(box[2] - box[0], box[3] - box[1]) / WORK; self.held = None
        self.unknown_saved = False; self.t_moved = t
        self.sraw = []; self.state = None; self.confirmed = None; self.t_cand = None

    def add(self, t, wx, wy, box, rel):
        self.obs.append((t, wx, wy, box, rel)); self.obs = self.obs[-12:]; self.t_last = t; self.t_moved = t
        self.size = float(np.median([max(b[2] - b[0], b[3] - b[1]) for _, _, _, b, _ in self.obs])) / WORK

    def travelled(self):
        """its world place moved by more than its own size (at least a tile) since it was first seen (work px -> tiles)."""
        t0, x0, y0 = self.obs[0][:3]
        return max(np.hypot(x - x0, y - y0) for _, x, y, _, _ in self.obs) / WORK > max(1.0, self.size)

    def predict(self, t):
        if len(self.obs) < 2: return self.obs[-1][1:3]
        (ta, xa, ya), (tb, xb, yb) = self.obs[-2][:3], self.obs[-1][:3]
        k = (t - tb) / max(.1, tb - ta); return xb + (xb - xa) * min(k, 1.5), yb + (yb - ya) * min(k, 1.5)

    def name(self):
        """the vote of its whole-body views: silhouettes of at least WHOLE x its biggest view (a smaller one is a fragment)."""
        if not self.sils: return None, 0.0
        big = max(a for a, _ in self.sils); v = {}
        for a, n in self.sils:
            if a >= WHOLE * big: v[n] = v.get(n, 0) + 1
        n = max(v, key=v.get); return n, v[n] / sum(v.values())


class Approach:
    """feed(a, t, body) -> reports. ask=False is the sense as it was before 22 Dec evening (every traveller reported, unnamed
    ones as None); ask=True proposes candidates, asks the game to name them (self.asks, answered by confirm) and reports only
    creatures (named) and candidates coming at me (state 'coming'). self.proposed: every live candidate, asked or not."""

    def __init__(self, shapes=None, text=True, save_unknown=True, tag='', unknown_dir=UNKNOWN, log=False, ask=False, not_store=None):
        self.shapes = shapes if shapes is not None else Shapes()
        self.ask = ask; self.not_store = not_store; self.asks = []; self.proposed = []; self._asked = {}; self.n_asks = 0
        self.notes = json.load(open(not_store, encoding='utf8')) if not_store and os.path.exists(not_store) else []
        self.text = text; self.save_unknown = save_unknown; self.tag = tag; self.unknown_dir = unknown_dir
        self.hist = []; self.tracks = []; self.off = np.zeros(2); self.ms = []; self.status = ''; self.last_sheets = []
        self.sil_log = [] if log else None; self._t = 0.0

    def feed(self, a, t=None, body=None):
        t0 = time.perf_counter(); t = time.time() if t is None else t
        self.asks = []; self.proposed = []; self._body = body
        g = C.geom(a.shape); wb = C._work(a, g); body = C._body_mask(wb.shape, g); self._wb_now = wb; self._a_now = a; self._g = g; self._t = t
        prevs = [h for h in self.hist if h[1].shape == wb.shape and 0 < t - h[0] <= 1.5][-2:]
        out = []
        if not prevs:
            self.tracks = []; self.status = 'no earlier picture: motion cannot be read yet'
        else:
            out = self._step(a, g, wb, body, prevs, t)
        self.hist = (self.hist + [(t, wb, g)])[-3:]
        self.ms.append((time.perf_counter() - t0) * 1000)
        return out

    # ------------------------------------------------------------------
    def _step(self, a, g, wb, body, prevs, t):
        k = g['tile'] / WORK
        d = None; land = (0, 0); S = []
        for i, p in enumerate(prevs):
            acc, best = sheets(p[1], wb, body)
            d = best if d is None else np.minimum(d, best)
            if i == len(prevs) - 1:
                S = acc; land = C.land_shift(p[1], wb, body)[:2]
        self.last_sheets = S; self.last_land = tuple(int(v) for v in land)
        fg = (d > CHANGE) & ~body
        if fg.mean() > BIGCHANGE:
            self.tracks = []; self.status = 'a cut (map, menu, death, teleport): nothing read'; return []
        if self.text and not self.ask: fg &= ~self._text_mask(a, g, wb.shape[:2])
        elif self.text:                     # text only where something changed (the whole-view reading cost ~175 ms a picture)
            bx = [p[0] for p in C._parts(fg, SPECK * WORK * WORK)]
            if bx: fg &= ~self._text_mask(a, g, wb.shape[:2], bx)
        self._fg = fg; self._prev_wb = prevs[-1][1]; self._land = tuple(int(v) for v in land)
        self.off += land                                              # world = screen - off (work px)
        fx = (g['feet'][0] - g['win'][0]) / k; fy = (g['feet'][1] - g['win'][1]) / k
        mid = (fx, fy - 1.5 * WORK)                                    # my body's middle, work px
        parts = C._parts(fg, SPECK * WORK * WORK)
        ptr = None; body_now = self._body if self.ask else None
        if body_now and body_now.get('mouse') is not None:
            ptrs = [pointer_px(m, a.shape) for m in body_now.get('mice') or [body_now['mouse']]]
            ptr = [((px - g['win'][0]) / k, (py - g['win'][1]) / k) for px, py in ptrs]
        mine = [self._mine(p[0], mid, ptr, body_now) if self.ask else None for p in parts]
        # associate parts with tracks (nearest predicted world place within the gate), else new tracks
        free = list(range(len(parts))); seen = set()
        cand = []
        for ti, tr in enumerate(self.tracks):
            px, py = tr.predict(t); gate = (GATE0 + GATE_V * (t - tr.t_last)) * WORK
            for pi in free:
                b = parts[pi][0]; wx, wy = (b[0] + b[2]) / 2 - self.off[0], (b[1] + b[3]) / 2 - self.off[1]
                dd = np.hypot(wx - px, wy - py)
                ps = max(b[2] - b[0], b[3] - b[1]) / WORK; same_size = len(tr.obs) < 2 or 1 / SIZE_K <= ps / max(tr.size, .25) <= SIZE_K
                if dd <= gate and same_size and not (mine[pi] and not self._came_in(tr)): cand.append((dd, ti, pi))
        cand.sort()
        used_p, used_t = set(), set()
        for dd, ti, pi in cand:
            if ti in used_t or pi in used_p: continue
            used_t.add(ti); used_p.add(pi); tr = self.tracks[ti]; b = parts[pi][0]
            prevb = tr.obs[-1][3]; prev_w = (tr.obs[-1][1], tr.obs[-1][2])
            wx, wy = (b[0] + b[2]) / 2 - self.off[0], (b[1] + b[3]) / 2 - self.off[1]
            tr.add(t, wx, wy, b, ((b[0] + b[2]) / 2 - mid[0], (b[1] + b[3]) / 2 - mid[1])); tr.held = None
            moved = np.hypot(wx - prev_w[0], wy - prev_w[1])
            if moved >= max(b[2] - b[0], b[3] - b[1]):                 # whole body where it is now: its silhouette counts
                self._vote(tr, fg, wb, b)
        for pi, (b, ys, xs, n) in enumerate(parts):
            if pi in used_p or mine[pi]: continue
            wx, wy = (b[0] + b[2]) / 2 - self.off[0], (b[1] + b[3]) / 2 - self.off[1]
            self.tracks.append(Track(t, wx, wy, b, None, ((b[0] + b[2]) / 2 - mid[0], (b[1] + b[3]) / 2 - mid[1])))
            used_t.add(len(self.tracks) - 1)
        # unseen tracks: a reported one that sits still is held while its pixels are still there; others age out
        keep = []
        for ti, tr in enumerate(self.tracks):
            if ti in used_t: keep.append(tr); continue
            if tr.reported and t - tr.t_moved <= HOLD_S and self._still_there(tr, wb, land):
                keep.append(tr); continue
            if not tr.reported and t - tr.t_last <= TRACK_S: keep.append(tr)
        self.tracks = keep
        if self.ask: return self._candidates(g, mid, t, S)
        out = []
        for tr in self.tracks:
            last = tr.obs[-1]; b = tr.held or last[3]
            moving = tr.t_last == t
            cxw, cyw = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
            near_me = np.hypot(cxw - mid[0], cyw - mid[1]) / WORK <= MINE and all(np.hypot(*o[4]) / WORK <= MINE for o in tr.obs)
            name, share = tr.name()
            if not tr.reported:
                if len(tr.obs) < 2 or not tr.travelled(): continue
                if near_me: continue          # never seen outside my reach: my sword or held light moving with me (explained by me)
                if name == NOT: continue
                tr.reported = True
            if name == NOT: continue
            out.append(self._report(tr, g, b, mid, t, moving, name, share))
        self.status = ('reports only things that travel or come at me; a creature that has stood still since it came into view '
                       'is not seen by this sense' + ('' if S else '; no sheet found'))
        out.sort(key=lambda r: r['dist'])
        return out

    def _mine(self, b, mid, ptr, body):
        """why a changed part is my own doing (rules B in the header), or None."""
        T = WORK; cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; dx, dy = (cx - mid[0]) / T, (cy - mid[1]) / T
        far = max(np.hypot(x - mid[0], y - mid[1]) for x in (b[0], b[2]) for y in (b[1], b[3])) / T
        gap = lambda p: np.hypot(max(b[0] - p[0], 0, p[0] - b[2]), max(b[1] - p[1], 0, p[1] - b[3])) / T
        if gap(mid) <= NEAR_ME: return 'touches me'
        if body and body.get('use') and far <= SWING_R: return 'my swing'
        if ptr and min(gap(p) for p in ptr) <= PTR_R: return 'pointer'
        if abs(dx) <= REACH_X and abs(dy) <= REACH_Y and max(b[2] - b[0], b[3] - b[1]) / T <= TOOL_BOX:
            # the tile box, a dug or placed tile: the tool works toward the pointer (smart cursor), never off to the side
            if ptr:
                p = ptr[-1]; a = abs((np.degrees(np.arctan2(dy, dx) - np.arctan2(p[1] - mid[1], p[0] - mid[0])) + 180) % 360 - 180)
                if a <= CONE: return 'my tool' if body and (body.get('use') or body.get('smart')) else 'tile box toward the pointer'
            elif body and (body.get('use') or body.get('smart')): return 'my tool'
        return None

    def _came_in(self, tr):
        """a proposed track first seen outside my swing reach: it came at me, so a part of mine beside it may carry it on."""
        return tr.state is not None and tr.state != 'not' and np.hypot(*tr.obs[0][4]) / WORK > SWING_R

    def _rising(self, tr, last=None):
        """floating text: every sighting (or the last few) higher than the one before, almost no sideways drift."""
        obs = tr.obs[-last:] if last else tr.obs
        if len(obs) < 2: return False
        ys = [o[2] for o in obs]; xs = [o[1] for o in obs]
        return all(b < a for a, b in zip(ys, ys[1:])) and abs(xs[-1] - xs[0]) / WORK <= RISE_DX

    def _look(self, b):
        x0, y0, x1, y1 = b; m = self._fg[y0:y1, x0:x1]; px = self._wb_now[y0:y1, x0:x1][m]
        return px.reshape(-1, 3).astype(np.float32).mean(0) if len(px) else None

    def _known_not(self, tr):
        """its places and look match a place I was told holds no creature."""
        rgb = self._look(tr.obs[-1][3])
        for n in self.notes:
            r = max(NOT_R, n['size']) * WORK
            if all(np.hypot(o[1] - n['x'], o[2] - n['y']) <= r for o in tr.obs):   # it stayed in that place (one that came in
                                                                                       # from elsewhere is not that place's flicker)
                if rgb is None or n['rgb'] is None or float(np.abs(rgb - np.asarray(n['rgb'])).mean()) <= NOT_RGB: return True
        return False

    def _candidates(self, g, mid, t, S):
        out = []
        for tr in self.tracks:
            b = tr.held or tr.obs[-1][3]; moving = tr.t_last == t
            cxw, cyw = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
            name, share = tr.name()
            if tr.state is None:
                if len(tr.obs) < 2 or not tr.travelled(): continue
                if np.hypot(cxw - mid[0], cyw - mid[1]) / WORK <= MINE and all(np.hypot(*o[4]) / WORK <= MINE for o in tr.obs): continue
                if name == NOT or self._rising(tr): continue
                tr.reported = True; tr.t_cand = t
                tr.state = 'creature' if name else ('not' if self._known_not(tr) else 'waiting')
            if tr.state == 'not': continue
            if self._rising(tr, 3): continue      # a named track that slid onto the damage number rising off it (c44 dev, by eye)
            if tr.state == 'waiting':
                if name: tr.state = 'creature'
                elif tr.sraw or t - tr.t_cand >= ASK_WAIT:
                    tr.state = 'asked'; self._asked[tr.id] = tr; self.n_asks += 1
                    k = g['tile'] / WORK; X0, Y0 = g['win'][:2]
                    self.asks.append(dict(id=tr.id, t=t, point=(int(X0 + cxw * k), int(Y0 + cyw * k)),
                                          box=[int(X0 + b[0] * k), int(Y0 + b[1] * k), int(X0 + b[2] * k), int(Y0 + b[3] * k)]))
            nm = tr.confirmed or (name if tr.state == 'creature' else None)
            r = self._report(tr, g, b, mid, t, moving, nm, share if nm and not tr.confirmed else 1.0)
            r['state'] = 'creature' if tr.state == 'creature' else ('coming' if r['eta'] <= COMING_S else tr.state)
            self.proposed.append(r)
            if r['state'] in ('creature', 'coming'): out.append(r)
        self.status = ('reports creatures the game has named (or the store of its answers names) and unnamed candidates coming at '
                       'me; asks the game to name the rest' + ('' if S else '; no sheet found'))
        out.sort(key=lambda r: r['dist'])
        return out

    def confirm(self, tid, name):
        """the game's answer to an ask: a name, or None (the pointer named nothing there)."""
        tr = self._asked.pop(tid, None)
        if tr is None: return
        if name:
            tr.confirmed = family(name); tr.state = 'creature'
            if tr.sraw:
                big = max(a for a, _ in tr.sraw)
                self.shapes.items += [(tr.confirmed, f'ask:{tr.id}:{i}', s) for i, (a, s) in enumerate(tr.sraw) if a >= WHOLE * big]
        else:
            tr.state = 'not'; rgb = self._look(tr.obs[-1][3]) if getattr(self, '_fg', None) is not None else None
            for o in tr.obs:
                self.notes.append(dict(x=float(o[1]), y=float(o[2]), size=float(tr.size), rgb=None if rgb is None else [round(float(v), 1) for v in rgb]))
            if self.not_store:
                os.makedirs(os.path.dirname(self.not_store), exist_ok=True); json.dump(self.notes, open(self.not_store, 'w'), indent=0)

    def _vote(self, tr, fg, wb, b):
        x0, y0, x1, y1 = b; m = fg[y0:y1, x0:x1]
        if m.sum() < SPECK * WORK * WORK: return
        s = silhouette(m)
        if not s: return
        if self.sil_log is not None:
            k = self._g['tile'] / WORK; X0, Y0 = self._g['win'][:2]
            self.sil_log.append((self._t, tr.id, [int(X0 + x0 * k), int(Y0 + y0 * k), int(X0 + x1 * k), int(Y0 + y1 * k)], s))
        name, dd, uid = self.shapes.nearest(s); tr.sraw.append((s[1][0] * s[1][1], s))
        tr.sils.append((s[1][0] * s[1][1], name if (name is not None and dd <= MATCH) else None))
        tr.look = colour_word(wb[y0:y1, x0:x1][m].astype(np.float32)); tr.last_sil = (s, dd, name)

    def _still_there(self, tr, wb, land):
        """a sitting creature: its last patch, slid with the land, is still where it sat (+-1 px)."""
        if not hasattr(tr, 'patch'): return False
        x0, y0, x1, y1 = tr.held or tr.obs[-1][3]; x0 += land[0]; x1 += land[0]; y0 += land[1]; y1 += land[1]
        H, W = wb.shape[:2]; best = 9e9; bb = None
        for ey in (-1, 0, 1):
            for ex in (-1, 0, 1):
                if y0 + ey < 0 or x0 + ex < 0 or y1 + ey > H or x1 + ex > W: continue
                q = wb[y0 + ey:y1 + ey, x0 + ex:x1 + ex].astype(np.int16)
                if q.shape != tr.patch.shape: continue
                mk = tr.pmask if tr.pmask.any() else np.ones(q.shape[:2], bool)
                e = float(np.abs(q[mk] - tr.patch[mk]).max(axis=-1).mean())
                if e < best: best, bb = e, (x0 + ex, y0 + ey, x1 + ex, y1 + ey)
        if bb is None or best > HOLD_DIFF * CHANGE: return False
        tr.held = bb; return True

    def _report(self, tr, g, b, mid, t, moving, name, share):
        k = g['tile'] / WORK; X0, Y0 = g['win'][:2]
        box = [int(X0 + b[0] * k), int(Y0 + b[1] * k), int(X0 + b[2] * k), int(Y0 + b[3] * k)]
        cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        dx = (cx - g['feet'][0]) / g['tile']; dy = (g['feet'][1] - box[3]) / g['tile']
        rel = ((b[0] + b[2]) / 2 - mid[0], (b[1] + b[3]) / 2 - mid[1])
        recent = [o for o in tr.obs if t - o[0] <= 1.0 + 1e-6] or tr.obs[-1:]
        o0, o1 = recent[0], tr.obs[-1]; dt = max(o1[0] - o0[0], .33)
        vx = (o1[1] - o0[1]) / WORK / dt if moving else 0.0; vy = -(o1[2] - o0[2]) / WORK / dt if moving else 0.0
        r0 = np.hypot(*o0[4]) / WORK; r1 = np.hypot(*rel) / WORK
        closing = (r0 - r1) > max(1.0, tr.size) * .5 and moving
        eta = r1 / max((r0 - r1) / dt, 1e-6) if (moving and r0 > r1) else 9e9   # seconds until it reaches me at this closing speed
        # keep its look for holding it when it stops
        if moving:
            x0, y0, x1, y1 = b; tr.patch = self._wb_now[y0:y1, x0:x1].astype(np.int16).copy(); tr.pmask = self._fg[y0:y1, x0:x1].copy()
        side = 'on me' if abs(dx) < .5 else ('right' if dx > 0 else 'left')
        why = (f"track {tr.id}: {len(tr.obs)} sightings, world travel; sheets {self.last_sheets}" + (f"; named by silhouette ({share:.0%} of votes)" if name else
               "; no known silhouette"))
        r = dict(name=name, box=box, dx=round(dx, 1), dy=round(dy, 1), dist=round(float(np.hypot(dx, dy)), 1), side=side,
                 vx=round(vx, 1), vy=round(vy, 1), speed=round(float(np.hypot(vx, vy)), 1), closing=bool(closing), moving=moving,
                 look=tr.look, conf=round(share if name else .5, 2), id=tr.id, why=why, eta=round(float(eta), 1))
        if name is None and self.save_unknown and not tr.unknown_saved:
            tr.unknown_saved = True; self._save_unknown(r, t)
        return r

    def _text_mask(self, a, g, shape, boxes=None):
        """game text is not a creature: every line gametext.lines finds that its Reader reads as text (letters or digits: damage
        numbers, pickups, hover names) is masked. A sprite part that reads as nothing (a slime's bow) is left alone."""
        import gametext
        if getattr(self, '_reader', None) is None: self._reader = gametext.Reader(save_unknown=False)
        m = np.zeros(shape, bool); k = WORK / g['tile']; x0, y0, x1, y1 = g['win']
        wins = [(x0, y0, x1, y1)]
        if boxes is not None:              # only round the changed parts (work px boxes), padded by TEXT_PAD tiles
            pad = int(TEXT_PAD * WORK); q = np.zeros(shape, bool)
            for b in boxes: q[max(0, b[1] - pad):b[3] + pad, max(0, b[0] - pad):b[2] + pad] = True
            import gametext as _g
            _, _, bx = _g.components(q, boxes=True)
            wins = [(x0 + int(r[0] / k), y0 + int(r[1] / k), x0 + int(r[2] / k), y0 + int(r[3] / k)) for r in bx]
        lns = []
        for wx0, wy0, wx1, wy1 in wins:
            try: got = gametext.lines(np.ascontiguousarray(a[wy0:wy1, wx0:wx1]), g['s'])
            except Exception: continue
            for ln in got:
                ln.box = (ln.box[0] + wx0 - x0, ln.box[1] + wy0 - y0, ln.box[2] + wx0 - x0, ln.box[3] + wy0 - y0); lns.append(ln)
        for ln in lns:
            try: txt = self._reader.read(ln)
            except Exception: txt = None
            if not txt or txt == '~': continue
            b = ln.box
            m[max(0, int(b[1] * k) - 1):int(b[3] * k) + 2, max(0, int(b[0] * k) - 1):int(b[2] * k) + 2] = True
        return m

    def _save_unknown(self, r, t):
        os.makedirs(self.unknown_dir, exist_ok=True); a = getattr(self, '_a_now', None)
        if a is None: return
        b = r['box']; H, W = a.shape[:2]; p = 16
        Image.fromarray(np.ascontiguousarray(a[max(0, b[1] - p):min(H, b[3] + p), max(0, b[0] - p):min(W, b[2] + p)])).save(
            os.path.join(self.unknown_dir, f"{self.tag}_{t:07.1f}_{r['id']}.png"))


def draw(a, rep, out):
    from PIL import ImageDraw
    im = Image.fromarray(a); d = ImageDraw.Draw(im)
    for r in rep:
        col = (60, 255, 60) if r['name'] else (255, 60, 60)
        d.rectangle(r['box'], outline=col)
        d.text((r['box'][0], max(0, r['box'][1] - 10)), f"{r['name'] or '?'} {r['side']} {r['speed']}t/s{' CLOSING' if r['closing'] else ''}", fill=col)
    im.save(out)


def _main(argv):
    if argv and argv[0] == 'teach':
        print('store:', teach(), 'silhouettes ->', SHAPES)
    elif argv and argv[0] == 'store':
        S = Shapes(); from collections import Counter
        print(Counter(n for n, _, _ in S.items)); p90, p10, m = S.loo()
        print(f'leave-one-out nearest: same kind p90 {p90:.3f}, other kind p10 {p10:.3f} -> MATCH {m:.3f}')
    else:
        print(__doc__)


if __name__ == '__main__':
    _main(sys.argv[1:])
