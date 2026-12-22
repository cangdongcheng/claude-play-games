"""core/harm.py   The reading "nearest harm": WHERE IS THE NEAREST THING THAT CAN HURT ME. Sends no input.

    r = harm.Reader();  v = r.feed(frame, t, swing=False)   one call a picture (made for 30 a second: the stance, the holding state)
    v = {"side": "east"|"west"|"on me"|"none"|"unknown", "dx", "dy" (tiles from my body, east +, up +), "tiles", "kind":
         "ground"|"flying"|"unknown", "sure" 0..1, "cue": "bar"|"motion"|None, "light" (mean luminance round me), "why"}
    harm.line(v)                         one line for the layer that looks
    harm.py selftest                     made pictures, no film

General: no creature is named, no look of one is used. Two cues the game gives, combined nearest-first:
  BAR     the life bar the game draws under any HURT creature (marks.bars, its known look): place = the bar + BAR_UP tiles. sure .9.
  MOTION  what moved by itself against the land between pictures (my walking slides the land: the slide is found by matching the
          view, enemy.land_shift; the sky and backdrop move with the screen or part of the land's slide: those motions are tried
          too). Changes of the light itself (the dusk sky flickers frame to frame on my films, a torch flickers) are taken out by
          removing each block's own median change first. Kept only if seen in two picture pairs, of creature size (not a text
          line: wide and flat), and not inside my own body box (or my swing's box while `use` is held: there the bar must speak).
          A thing kept on SEEN reads in a row (default 2) is reported; sure .4 .. .7 by how long it was seen.
  KIND    ground or flying, from the thing's own vertical motion over its track: a walker's height changes little between reads,
          a flyer's (or a jumper's in the air) a lot. Weak: says "unknown" until the track is LONG reads old.
  UNKNOWN when the light round me (mean luminance of +-12 tiles) is under LIGHT_MIN and nothing is found: the dark hides walkers
          (claude_67 death 88: the attackers were not visible even on brightened frames). Below that light, "none" is never said.

Truth and marks: terraria/knowledge/creatures/truth/nearest_harm.json (by eye, 22 Dec night), harm_test.py. Light it needs:
terraria/knowledge/creatures/harm_light.json (nothing found under 1.3 mean luminance on the creature).
Score 22 Dec night (found = side right and distance within 1.5 tiles; quiet = no enemy within 15 tiles):
  tuning (claude_67 < 520 s, player_10 < 2000 s)  found 51/68, false alarms 3/20 quiet, lit hits found at -1 s 6/7
       (the best old reader, marks.bars: 42/68, 0/20, 5/7; enemy.py 27/68, 5/20, 1/7)
  HELD-OUT, scored once                            found 23/59, false alarms 16/23 quiet, lit hits 4/10   -> DOES NOT HOLD
       (marks.bars 17/59, 2/23, 0/10; enemy.py 5/59, 12/23; enemy2 12/59, 15/23)
  What fools it there: things of MINE that move by themselves round me (a pet in a bubble, a mount's animation, the Starfury's
  falling stars), town residents walking, a campfire, a minecart; tuned on films with none of those. Kind ground/flying: 34 of 63
  said right. Cost: median 24 ms, p90 43 ms a 1280 x 720 film frame (bars every 3rd call), on a loaded machine."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
import enemy

REACH = 15.0        # tiles: farther things are not "near"
STEP_T = 3.5        # small pixels a tile on the motion grid (a 1280 film: every 3rd pixel; a 1920 picture: every 5th)
THR = 14.0          # a small pixel changed by itself: this much (0..255 after lifting the dark) beyond its block's own median change
BLOCK = 4           # tiles: the block whose median change is the light's own change (flicker), taken out first
FILL = .3           # share of a cell's small pixels changed
MIN_CELLS = 3       # a thing covers at least this many 1-tile cells ...
MAX_W, FLAT_H = 5, 1.5   # ... and is not a text line: wider than MAX_W tiles while at most FLAT_H tiles high (damage numbers, drops)
ME = (1.2, 1.8, 1.6)     # my body box: half width, tiles below, tiles above my middle (my own animation)
SWING = (3.2, 2.0, 3.2)  # my swing's box while use is held
TOP = .14           # the bar, hearts and buffs band (share of the height)
SEEN = 2            # reads in a row a motion thing must be seen before it is said
LONG = 4            # reads of a track before its kind is said
FLY_DY = .5         # tiles a read: mean |vertical step| over the track above this = flying (or in the air)
LIGHT_MIN = 4.0     # mean luminance (0-255) round me under which "none" is "unknown" (harm_test.py: see the knowledge store)
BAR_UP = 1.1        # tiles from a bar's middle (marks: from my feet) to the creature's middle from mine (tune: median 1.12, n=50)
BAR_EVERY = 3       # read bars every n-th call (cost: marks.bars about 15 ms a 1280 x 720 picture)
GATE = 2.5          # tiles a thing may move between two reads and stay the same track
PAIR = .1           # s between the pictures compared (a walker moves about .2 tile in .1 s: 2 px of a 1280 film)
RATE = 30.0         # calls a second assumed when no time is given


AREA = True         # small pixels are the MEAN of step x step film pixels (no aliasing of edges when the land slides by part of one)
TOL = 0             # small pixels: the land's slide is tried also this much off (a slide of part of a small pixel leaves edges)


def _lift(f, step):
    g = f[..., 1]                                                # green: the brightest channel at night
    if AREA and step > 1:
        H, W = g.shape[0] // step * step, g.shape[1] // step * step
        g = g[:H, :W].reshape(H // step, step, W // step, step).mean(axis=(1, 3), dtype=np.float32)
    else: g = g[::step, ::step].astype(np.float32)
    return np.sqrt(g) * 15.97


def _deflicker(d, bh, bw):
    """d minus each block's median (the light's own change over a block), as |.|"""
    h, w = d.shape; H, W = h // bh, w // bw
    if H == 0 or W == 0: return np.abs(d)
    core = d[:H * bh, :W * bw].reshape(H, bh, W, bw)
    med = np.median(core, axis=(1, 3))
    full = np.repeat(np.repeat(med, bh, 0), bw, 1)
    out = np.abs(d.copy()); out[:H * bh, :W * bw] = np.abs(d[:H * bh, :W * bw] - full)
    return out


def _moved(a, b, top, bh, bw):
    dx, dy = enemy.land_shift(a, b, top)
    cands = {(dx, dy), (0, 0), (int(round(dx / 2)), int(round(dy / 2))), (int(round(dx / 4)), int(round(dy / 4)))}
    if TOL and (dx or dy): cands |= {(dx + i, dy + j) for i in range(-TOL, TOL + 1) for j in range(-TOL, TOL + 1) if abs(i) + abs(j) == 1}
    r = None
    for sx, sy in cands:
        d = _deflicker(b - enemy._shift(a, sx, sy), bh, bw)
        r = d if r is None else np.minimum(r, d)
    return r, (dx, dy)


def motion(g, tile, swing=False):
    """things that moved by themselves on the newest of three lifted pictures (_lift, about PAIR s apart): [(dx, dy) tiles from the
    middle, cells], nearest first"""
    step = max(1, int(round(tile / STEP_T)))
    h, w = g[-1].shape; top = int(TOP * h); tp = tile / step
    bh = bw = max(2, int(round(BLOCK * tp)))
    r12, s12 = _moved(g[1], g[2], top, bh, bw); r01, _ = _moved(g[0], g[1], top, bh, bw)
    r01 = enemy._shift(r01, *s12)
    m12 = r12 > THR; near = np.zeros_like(m12)
    m01 = (r01 > THR).astype(np.uint8)
    for ddy in (-2, 0, 2):
        for ddx in (-2, 0, 2): near |= enemy._shift(m01, ddx, ddy) > 0
    m = m12 & near; m[:top] = False
    c = max(1, int(round(tp)))
    act = enemy._cells(m, c, c) >= FILL * c * c
    cy, cx = h / 2.0, w / 2.0; box = SWING if swing else ME; out = []
    for grp in enemy._blobs(act):
        if len(grp) < MIN_CELLS: continue
        rows = [r for r, _ in grp]; cols = [k for _, k in grp]
        wt, ht = (max(cols) - min(cols) + 1) * c / tp, (max(rows) - min(rows) + 1) * c / tp
        if wt > MAX_W and ht <= FLAT_H: continue                   # a line of text (damage numbers, a pickup line)
        pts = [(((k + .5) * c - cx) / tp, (cy - (r + .5) * c) / tp) for r, k in grp]
        pts = [p for p in pts if not (abs(p[0]) <= box[0] and -box[1] <= p[1] <= box[2])]
        if len(pts) < MIN_CELLS: continue
        mx = float(np.mean([p[0] for p in pts])); my = float(np.mean([p[1] for p in pts]))
        out.append((mx, my, len(pts)))
    out.sort(key=lambda p: p[0] ** 2 + p[1] ** 2)
    return [p for p in out if (p[0] ** 2 + p[1] ** 2) ** .5 <= REACH]


def light(f, tile):
    """mean luminance 0-255 of +-12 tiles round the middle"""
    H, W = f.shape[:2]; r = int(12 * tile); y, x = int(H * 358 / 720), W // 2
    b = f[max(0, y - r):y + r:4, max(0, x - r):x + r:4].astype(np.float32)
    return float((b[..., 0] * .299 + b[..., 1] * .587 + b[..., 2] * .114).mean())


def bars(f):
    """creature life bars as (dx, dy) tiles from my middle, my own body and held item left out"""
    import marks
    out = []
    for b in marks.bars(f):
        if abs(b['dx']) <= 1.5 and -0.3 <= b['dy'] <= 3.2: continue   # on my own body: my held torch's flame reads as a bar
        out.append((b['dx'], b['dy'] + BAR_UP))
    return out


class Reader:
    def __init__(self, tile=None, seen=SEEN):
        self.hist = []; self.tracks = []; self.n = 0; self.tile = tile; self.seen = seen; self.last_bars = []

    def feed(self, f, t=None, swing=False):
        tile = self.tile or f.shape[1] / 120.0
        self.n += 1; t = self.n / RATE if t is None else t
        step = max(1, int(round(tile / STEP_T)))
        self.hist = [h for h in self.hist if t - h[0] <= 3 * PAIR] + [(t, _lift(f, step))]
        g1 = min(self.hist, key=lambda h: abs(t - PAIR - h[0])); g0 = min(self.hist, key=lambda h: abs(t - 2 * PAIR - h[0]))
        lt = light(f, tile)
        if BAR_EVERY <= 1 or self.n % BAR_EVERY == 1: self.last_bars = bars(f)
        ok = g0[0] < g1[0] < t and t - g1[0] >= PAIR / 2
        mv = motion([g0[1], g1[1], self.hist[-1][1]], tile, swing) if ok else []
        # tracks: each motion thing joins the nearest track within GATE (nearest pairs first), else starts one
        pairs = sorted(((((m[0] - tr['x']) ** 2 + (m[1] - tr['y']) ** 2) ** .5, i, j) for i, m in enumerate(mv)
                        for j, tr in enumerate(self.tracks)))
        used, taken, new = set(), set(), []
        for d, i, j in pairs:
            if d > GATE or i in used or j in taken: continue
            used.add(i); taken.add(j); tr = self.tracks[j]
            tr['dys'].append(abs(mv[i][1] - tr['y'])); tr.update(x=mv[i][0], y=mv[i][1], n=tr['n'] + 1, miss=0)
            new.append(tr)
        for j, tr in enumerate(self.tracks):
            if j not in taken and tr['miss'] < 1: tr['miss'] += 1; new.append(tr)   # one missed read is forgiven
        for i, m in enumerate(mv):
            if i not in used: new.append(dict(x=m[0], y=m[1], n=1, miss=0, dys=[]))
        self.tracks = new
        cands = [(x, y, .9, 'bar', 'unknown') for x, y in self.last_bars if (x * x + y * y) ** .5 <= REACH]
        for tr in self.tracks:
            if tr['n'] >= self.seen and tr['miss'] == 0:
                kind = 'unknown'
                if len(tr['dys']) >= LONG - 1: kind = 'flying' if np.mean(tr['dys'][-(LONG - 1):]) > FLY_DY else 'ground'
                cands.append((tr['x'], tr['y'], min(.7, .3 + .1 * tr['n']), 'motion', kind))
        if not cands:
            if lt < LIGHT_MIN: return dict(side='unknown', dx=None, dy=None, tiles=None, kind='unknown', sure=0.0, cue=None, light=round(lt, 1),
                                           why='too dark to tell')
            return dict(side='none', dx=None, dy=None, tiles=None, kind='unknown', sure=.5, cue=None, light=round(lt, 1), why='nothing moved, no bar')
        x, y, s, cue, kind = min(cands, key=lambda c: c[0] ** 2 + c[1] ** 2)
        if cue == 'bar':                                         # a bar's thing: its kind from a motion track at its place, if any
            for tr in self.tracks:
                if abs(tr['x'] - x) < 2 and abs(tr['y'] - y) < 2.5 and len(tr['dys']) >= LONG - 1:
                    kind = 'flying' if np.mean(tr['dys'][-(LONG - 1):]) > FLY_DY else 'ground'
        d = (x * x + y * y) ** .5
        return dict(side='on me' if abs(x) < 1 and d < 2 else 'east' if x > 0 else 'west', dx=round(x, 1), dy=round(y, 1), tiles=round(d, 1),
                    kind=kind, sure=s, cue=cue, light=round(lt, 1), why=cue)


def line(v):
    if v is None or v['side'] == 'unknown': return 'harm: unknown' + (f" ({v['why']}, light {v['light']})" if v else '')
    if v['side'] == 'none': return 'harm: none near'
    return f"harm: {v['side']} {v['tiles']:.0f} tiles ({v['dy']:+.0f} up, {v['kind']}, sure {v['sure']:.1f}, by {v['cue']})"


def selftest():
    rng = np.random.default_rng(1)
    land = np.kron(rng.random((95, 165, 3)) * 120 + 40, np.ones((8, 8, 1))).astype(np.uint8)
    def pic(k, cx, gain=1.0):
        f = land[20:740, 20 + 3 * k:1300 + 3 * k].astype(np.float32) * gain
        f[330:362, cx:cx + 21] = 250; return np.clip(f, 0, 255).astype(np.uint8)
    r = Reader(); v = None
    for k in range(6): v = r.feed(pic(k, 760 - 12 * k, 1.0 if k % 2 else 1.15), k * .1)   # the light flickers 15 % every other picture
    assert v['side'] == 'east' and 6 < v['tiles'] < 13 and v['cue'] == 'motion', v
    r = Reader()
    for k in range(6): v = r.feed(np.clip(land[20:740, 20 + 3 * k:1300 + 3 * k].astype(np.float32) * (1.0 if k % 2 else 1.15), 0, 255).astype(np.uint8), k * .1)
    assert v['side'] == 'none', v
    r = Reader()
    for k in range(4): v = r.feed(np.zeros((720, 1280, 3), np.uint8))
    assert v['side'] == 'unknown', v
    print('harm selftest: ALL OK')


if __name__ == '__main__':
    selftest()
