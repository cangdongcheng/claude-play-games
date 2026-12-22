"""core/shapes.py   The reading "nearest harm" by KNOWN SHAPES: the game's own creature pictures, looked for near my body. Sends no input.

    r = shapes.Reader()                       pictures from terraria/knowledge/gametext/creature_pictures.npz (gamefiles.py build)
    names = shapes.expect(ctx)                which creatures are worth looking for, from knowledge/creatures/shapes.json and the
                                              mind's context ctx = {"time": "day"|"night", "layer": "surface"|"underground",
                                              "biome": ..., "season": "christmas"|None, "events": [...]}; None = everything known
    v = r.find(frame, names)                  one picture (a 1280 x 720 film frame or a 1920 x 1080 live picture) ->
        {"things": [{"name", "shown", "side", "dx", "dy", "tiles", "kind", "hurts", "sure", "light"}...] nearest first,
         "harm": the nearest thing that hurts or None, "state": "seen"|"empty"|"unknown", "light": {"east", "west"}, "ms"}
    shapes.line(v)                            one line for the layer that looks
    shapes.py selftest                        made pictures from the game's own sprites (needs the pictures; skips without)
    v = r.find(frame, names, mode=..., bars=harm.bars(frame))   the game's Lighting mode (thresholds from knowledge/lighting_modes.json)
    shapes.guard_view(v)                      what the guard needs: nearest harm (east, up, name, flying), seen/empty/unknown, light a side

WHAT IS MATCHED, and why:
  The game draws a creature as its sprite at 1:1 (zoom 100 %; checked on a live kill-cam crop: my body is ~45 px, under 3 tiles of
  16 px), multiplied by the light of the tiles it stands in (and a tint: slimes are one grey picture tinted), mirrored by facing,
  as one frame of its sheet. A film frame is that x 2/3 and codec-blurred. What survives: the light-and-dark PATTERN inside the
  sprite's own outline. So the match is a MASKED, ZERO-MEAN NORMALISED CORRELATION of luminance inside the sprite's alpha mask
  (the background is not part of it): a gain of the light or a tint only scales the pattern (score unchanged), an offset is
  removed by the zero mean, every frame is tried both ways round. Stage 1 finds at 4 px a tile with one picture per cluster of
  alike hurting pictures (FFT); stage 2 scores every listed picture (harmless ones too) at 8 px a tile around each place and
  keeps the one that STANDS OUT most from how well it fits the land of this picture anywhere (its 99th percentile): blobs (a
  slime, an eye, a bird) fit terrain edges at .6 everywhere, a zombie does not. The best picture names the thing, so a town
  resident is KNOWN, not taken for a zombie. Colour names a tinted family only (hue), it never finds.
NOT matched: turned sprites (a demon eye tilts in flight: 45-degree turns raised false alarms 6 -> 20 of 43 quiet; ROT_STEP off),
  my pets and mounts (not NPC pictures: a pet's bubble is taken for a slime), events the context does not name.
LIGHT: below about 1.3 mean luminance on the creature it is not found (as for the older readers). When nothing hurting is found
  and a side is under LIGHT_MIN the state is "unknown", never "empty". "empty" = no KNOWN shape, not no enemy.
MARKS (Color lighting; found = side right and distance within 1.5 tiles), core/shapes_test.py, 23 Dec:
  tuning (178)   shapes 77/127, FA 4/43 quiet, named 67/77, kind 71/77; +bars 95/127, FA 6/43   (harm.py 74/127, FA 19/43)
  HELD-OUT held2 (96, scored once)  shapes 24/63, FA 6/31, named 24/24, hurts right 58/60, kind 24/24, unhurt approach 8/21;
                 +bars 27/63           (harm.py 19/63, FA 19/31, approach 6/21)   -> FINDING DOES NOT HOLD; naming and quiet do.
COST: film frame median 125 ms, p90 196; live 1080 median 116, p90 139 (this machine, loaded): run it every 6th tick of a 30 Hz
  loop (5 a second) in a worker thread, or LAND_EVERY = 10 in a loop.
Truth: knowledge/creatures/truth/nearest_harm.json (splits tune, held, held2) + names_existing.json.
"""
import os, sys, json, time
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
KNOW = os.path.join(HERE, '..', 'knowledge', 'creatures', 'shapes.json')
MODES = os.path.join(HERE, '..', 'knowledge', 'lighting_modes.json')


def thresholds(mode='unknown'):
    """light-dependent thresholds for the game's Lighting mode (knowledge/lighting_modes.json; 'unknown' = the Color values, the mode
    every film was made in) -> {'LIGHT_MIN', 'SURE_MIN', 'verified'}"""
    try: t = json.load(open(MODES, encoding='utf-8'))['thresholds']
    except (OSError, ValueError, KeyError): return dict(LIGHT_MIN=LIGHT_MIN, SURE_MIN=SURE_MIN, verified=False)
    m = t.get(mode if mode in t else 'Color', {})
    return dict(LIGHT_MIN=m.get('shapes.LIGHT_MIN', {}).get('value', LIGHT_MIN), SURE_MIN=m.get('shapes.SURE_MIN', {}).get('value', SURE_MIN),
                verified=mode == 'Color')     # 'unknown' uses the Color values but is not verified for the mode in use

WORK = 8.0          # working pixels a tile (the game: 16 px a tile; so half the game's pixels)
REACH_X = 15.0      # tiles east and west of my body looked at
UP, DOWN = 15.0, 8.0    # tiles above and below my body looked at (the band on and above the ground I stand on)
SURE_MIN = .55      # correlation a thing must reach to be said (shapes_test.py: tuning)
ME = (0.3, 1.0, 1.0)    # my body box left out (half width, below, above): only a thing centred ON me -- my own sprite matched a
                        # slime there on player_11; a box of 1 x 1.6 tiles lost 8 contacts on the tuning set
LIGHT_MIN = 4.0     # mean luminance on a side below which "nothing found" is "unknown" (shapes_test.py: the floor)
COARSE = 4.0        # stage 1 (finding) works at 4 px a tile; stage 2 (naming, the score said) at WORK
PER_REP = 2         # best places of each representative taken to stage 2
LAND_EVERY = 1      # calls a picture's land level is reused (1 = measured on every picture; a loop may say 10: the land changes slowly)
STAGE2_TOP = 3      # pictures (best scores, one per creature) weighed by standing out at each place: a small picture fits part
                    # of a big creature better, but it fits the land better too
STAGE2_MAX = 10     # places (coarse local maxima, best first) named in stage 2 at most
STAND_COARSE = .15  # stage 1 keeps places standing out of the land's level at 4 px a tile by this much
COARSE_SURE = .8    # stage 1 keeps places whose coarse score reaches this share of SURE_MIN
STAGE2_STEP = 1     # stage 2 tries every working pixel (every 2nd lost half the finds on the tuning set: the peaks are sharp)
STAGE2_R = 5        # working pixels stage 2 may shift a found place (3 misnamed a demon eye found by a slime picture)
ROT_STEP = 360      # degrees between the turned pictures of a creature that is drawn turned ('rotates' in the knowledge)
CLUSTER = .6        # pictures of hurting creatures correlating over this share one representative in stage 1
SAME_FRAME = .9    # two frames of one creature correlating over this are one picture
MIN_PIX = 30        # working pixels of mask a picture must keep (tiny critters are not looked for)
STAND_MIN = .35     # a thing is said only where its picture matches this much better than it matches the land anywhere (QUANT)
QUANT = 99.0        # percentile of a creature's match over the whole band: the land's own level for that picture
BAR_NEAR = (1.5, 2.0)   # tiles (x, y) a bar may be from a shape to be its bar
TINT_HUE = {'red': 0, 'yellow': 60, 'green': 120, 'cyan': 180, 'blue': 240, 'purple': 280, 'pink': 320}   # hue of a colour word
NMS = 1.2           # tiles: two finds closer than this are one thing


def _lum(rgb):
    return rgb[..., 0] * .299 + rgb[..., 1] * .587 + rgb[..., 2] * .114


def knowledge(path=KNOW):
    return {k: v for k, v in json.load(open(path, encoding='utf-8')).items() if not k.startswith('_')}


def expect(ctx=None, know=None):
    """the creatures worth looking for in this context (all known ones when ctx is None). An event or season creature is looked
    for only when the context names it; a biome creature only when the biome is that one or unknown."""
    know = know or knowledge()
    if not ctx: return sorted(know)
    out = []
    for k, c in know.items():
        if ctx.get('time') and c.get('when', 'any') not in ('any', ctx['time']): continue
        if ctx.get('layer') and ctx['layer'] not in c.get('layer', [ctx['layer']]): continue
        if c.get('season') and c['season'] != ctx.get('season'): continue
        if c.get('event') and c['event'] not in (ctx.get('events') or []): continue
        b = c.get('biome', 'any')
        if b not in ('any', 'forest') and ctx.get('biome') and ctx['biome'] != b: continue
        if b not in ('any', 'forest') and not ctx.get('biome'): continue
        out.append(k)
    return sorted(out)


class Templates:
    """the pictures at the working scale. items: one per creature, frame and facing (frames of one creature that correlate over
    SAME_FRAME are kept once). Stage 1 (finding) correlates only one REPRESENTATIVE per cluster of alike pictures of creatures
    that hurt (a cluster: same size within 1 working pixel, correlation over CLUSTER: the zombie variants' bodies, one demon
    eye for all eyes); stage 2 (naming) scores every picture of every listed creature, harmless ones too, at each place found."""
    def __init__(self, pics, know):
        self.know = know; self.items = []        # dict(key, frame, flip, t (H, W) zero-mean in mask, m bool, C colour, n, tt)
        for k, c in know.items():
            sheet = pics.get(c.get('picture', k))
            if sheet is None: continue
            a = sheet[..., 3].max(0) > 127
            ys, xs = np.nonzero(a)
            if len(ys) == 0: continue
            sh = sheet[:, ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            h, w = sh.shape[1:3]; H, W = max(1, int(round(h * WORK / 16))), max(1, int(round(w * WORK / 16)))
            Hc_, Wc_ = max(1, int(round(h * COARSE / 16))), max(1, int(round(w * COARSE / 16)))
            kept = []
            for fi, fr in enumerate(sh):
                m, C, t0 = _picture(fr, H, W)
                if m.sum() < MIN_PIX: continue
                if any(_ncc_t(t0, u) > SAME_FRAME and (m == um).mean() > .9 for _, u, um, _, _ in kept): continue
                kept.append((fi, t0, m, C, _picture(fr, Hc_, Wc_)))
            for fi, t0, m, C, (mc, _, tc) in kept:
                if c.get('rotates'):                       # drawn turned toward where it flies: the frame at ROT_STEP degrees apart
                    mine = []
                    for ang in [(a_, f_) for f_ in (False, True) for a_ in range(0, 360, ROT_STEP)]:
                        src = sh[fi][:, ::-1] if ang[1] else sh[fi]
                        fr = np.asarray(Image.fromarray(np.ascontiguousarray(src)).rotate(ang[0], Image.BICUBIC, expand=True))
                        ys, xs = np.nonzero(fr[..., 3] > 127)
                        if len(ys) == 0: continue
                        fr = fr[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; hh, ww = fr.shape[:2]
                        m_, C_, t_ = _picture(fr, max(1, int(round(hh * WORK / 16))), max(1, int(round(ww * WORK / 16))))
                        mc_, _, tc_ = _picture(fr, max(1, int(round(hh * COARSE / 16))), max(1, int(round(ww * COARSE / 16))))
                        if m_.sum() < MIN_PIX: continue
                        if any(u.shape == t_.shape and _ncc_t(u, t_) > SAME_FRAME for u in mine): continue   # a turn like one kept
                        mine.append(t_)
                        self.items.append(dict(key=k, frame=fi, flip=ang[0] * (-1 if ang[1] else 1), t=t_, m=m_, C=C_, n=float(m_.sum()), tt=float((t_ * t_).sum()),
                                               t4=tc_, m4=mc_, n4=float(max(1, mc_.sum())), tt4=float(max(1e-6, (tc_ * tc_).sum())),
                                               hurts=bool(c.get('hurts', True))))
                    continue
                for flip in (False, True):
                    fl = (lambda x: np.ascontiguousarray(x[:, ::-1])) if flip else (lambda x: x)
                    t = fl(t0); t4 = fl(tc)
                    self.items.append(dict(key=k, frame=fi, flip=flip, t=t, m=fl(m), C=fl(C), n=float(m.sum()), tt=float((t * t).sum()),
                                           t4=t4, m4=fl(mc), n4=float(max(1, mc.sum())), tt4=float(max(1e-6, (t4 * t4).sum())),
                                           hurts=bool(c.get('hurts', True))))
        # clusters of alike pictures of creatures that hurt: the first of a cluster represents it in stage 1
        self.rep = list(range(len(self.items)))
        for i, a in enumerate(self.items):
            if not a['hurts']: continue
            for j in range(i):
                b = self.items[j]
                if self.rep[j] == j and b['hurts'] and b['flip'] == a['flip'] and abs(b['t'].shape[0] - a['t'].shape[0]) <= 1 \
                        and abs(b['t'].shape[1] - a['t'].shape[1]) <= 1 and _ncc_t(a['t'], b['t']) > CLUSTER:
                    self.rep[i] = j; break
        self.cache = {}

    def prepared(self, keys, shape):
        """stage 1 FFTs (representatives of the listed hurting creatures) and stage 2 stacks (all listed pictures, by size)"""
        ck = (tuple(sorted(keys)), shape)
        if ck in self.cache: return self.cache[ck]
        ks = set(keys); listed = [i for i, it in enumerate(self.items) if it['key'] in ks]
        reps = sorted({self.rep[i] for i in listed if self.items[i]['hurts']})
        if not reps: self.cache[ck] = None; return None
        T = np.zeros((len(reps),) + shape, np.float32); Mk = np.zeros((len(reps),) + shape, np.float32)
        for r, i in enumerate(reps):
            it = self.items[i]; H, W = it['t4'].shape; T[r, :H, :W] = it['t4']; Mk[r, :H, :W] = it['m4']
        FT = np.conj(np.fft.rfft2(T)); FM = np.conj(np.fft.rfft2(Mk))
        stacks = {}
        for i in listed:
            stacks.setdefault(self.items[i]['t'].shape, []).append(i)
        st = {sz: (ii, np.stack([self.items[i]['t'].ravel() for i in ii], 1), np.stack([self.items[i]['m'].ravel() for i in ii], 1).astype(np.float32),
                   np.array([self.items[i]['n'] for i in ii], np.float32), np.array([self.items[i]['tt'] for i in ii], np.float32))
              for sz, ii in stacks.items()}
        self.cache[ck] = (FT, FM, reps, st); return self.cache[ck]


def _picture(fr, H, W):
    """one frame (h, w, 4 premultiplied) at H x W -> (mask, colour, luminance zero-mean inside the mask)"""
    al = fr[..., 3].astype(np.float32) / 255.0; rgb = fr[..., :3].astype(np.float32)
    C = np.stack([np.asarray(Image.fromarray(np.ascontiguousarray(rgb[..., i])).resize((W, H), Image.BOX), np.float32) for i in range(3)], -1)
    A = np.asarray(Image.fromarray(al).resize((W, H), Image.BOX), np.float32)
    m = A > .5
    C = np.where(m[..., None], C / np.maximum(A, 1e-3)[..., None], 0); L = _lum(C)
    t0 = np.where(m, L - (L[m].mean() if m.any() else 0), 0).astype(np.float32)
    return m, C, t0


def _ncc_t(a, b):
    """correlation of two zero-mean pictures of about one size (cut to the common size)"""
    h, w = min(a.shape[0], b.shape[0]), min(a.shape[1], b.shape[1]); a = a[:h, :w]; b = b[:h, :w]
    d = float(np.sqrt((a * a).sum() * (b * b).sum()))
    return float((a * b).sum() / d) if d > 0 else 0.0


_PICS = None
def pictures():
    global _PICS
    if _PICS is None:
        import gamefiles
        _PICS = gamefiles.creature_pictures() or {}
    return _PICS


class Reader:
    def __init__(self, pics=None, know=None):
        self.know = know or knowledge()
        pics = pictures() if pics is None else pics
        self.ok = bool(pics)
        if not self.ok: print('shapes: creature pictures not built: run gamefiles.py build (the reader answers unknown)', file=sys.stderr)
        self.T = Templates(pics, self.know) if self.ok else None
        self.land = {}                             # picture -> (its land level, call it was measured at)

    def band(self, f, body=None):
        H0, W0 = f.shape[:2]; tile = W0 / 120.0                      # 1280 film: 10.67 px a tile; 1920 live: 16
        bx, by = body or (W0 / 2.0, H0 * 358 / 720)
        x0, x1 = int(max(0, bx - (REACH_X + 2) * tile)), int(min(W0, bx + (REACH_X + 2) * tile))
        y0, y1 = int(max(0, by - (UP + 2) * tile)), int(min(H0, by + (DOWN + 2) * tile))
        s = WORK / tile; Wc, Hc = max(8, int(round((x1 - x0) * s))), max(8, int(round((y1 - y0) * s)))
        rgbw = np.stack([np.asarray(Image.fromarray(np.ascontiguousarray(f[y0:y1, x0:x1, i])).resize((Wc, Hc), Image.BOX), np.float32)
                         for i in range(3)], -1)
        return _lum(rgbw), rgbw, (x0, y0, s, tile, bx, by)

    def stage1(self, I, prep):
        """masked zero-mean normalised correlation of each representative over the band (FFT) -> (R, Hc, Wc)"""
        FT, FM, reps, _ = prep; Hc, Wc = I.shape; shape = FT.shape[1], (FT.shape[2] - 1) * 2
        P = np.zeros(shape, np.float32); P[:Hc, :Wc] = I
        FI = np.fft.rfft2(P); FI2 = np.fft.rfft2(P * P)
        num = np.fft.irfft2(FI[None] * FT, s=shape)[:, :Hc, :Wc]
        s1 = np.fft.irfft2(FI[None] * FM, s=shape)[:, :Hc, :Wc]
        s2 = np.fft.irfft2(FI2[None] * FM, s=shape)[:, :Hc, :Wc]
        n = np.array([self.T.items[i]['n4'] for i in reps])[:, None, None]; tt = np.array([self.T.items[i]['tt4'] for i in reps])[:, None, None]
        var = np.maximum(s2 - s1 * s1 / n, 0)
        sc = (num / np.sqrt(np.maximum(var * tt, 1e-6))).astype(np.float32)
        sc[var < n * 4.0] = 0                                      # a flat patch (std under 2 levels) matches nothing
        return sc

    def stage2(self, I, yy, xx, h, w, prep, r=2):
        """every listed picture scored at the place (yy, xx) of a found picture of size (h, w), shifted up to r working pixels and
        aligned by its own size -> the best few [(item index, score, y, x)], best first, one per creature"""
        _, _, _, st = prep; out = []; cy, cx = yy + h / 2.0, xx + w / 2.0
        r0 = r
        for (H, W), (ii, Ts, Ms, n, tt) in st.items():
            r = r0 + int(np.ceil(max(0, (H - h) / 2.0, (W - w) / 2.0)))     # a bigger picture slides over all the found one covers
            y0 = int(round(cy - H / 2.0)) - r; x0 = int(round(cx - W / 2.0)) - r
            if y0 < 0 or x0 < 0 or y0 + H + 2 * r > I.shape[0] or x0 + W + 2 * r > I.shape[1]: continue
            D = 2 * r + 1; g = STAGE2_STEP; Dg = (D + g - 1) // g
            win = np.lib.stride_tricks.sliding_window_view(I[y0:y0 + H + 2 * r, x0:x0 + W + 2 * r], (H, W))[::g, ::g].reshape(Dg * Dg, H * W)
            num = win @ Ts; s1 = win @ Ms; s2 = (win * win) @ Ms                       # (places, pictures): one matrix product each
            var = np.maximum(s2 - s1 * s1 / n, 0)
            sc = num / np.sqrt(np.maximum(var * tt, 1e-6)); sc[var < n * 4.0] = 0
            pk = sc.argmax(0)
            out += [(ii[k], float(sc[pk[k], k]), y0 + g * (pk[k] // Dg), x0 + g * (pk[k] % Dg)) for k in range(len(ii))]
        out.sort(key=lambda o: -o[1]); res, seen = [], set()
        for o in out:
            key = self.T.items[o[0]]['key']
            if key not in seen: seen.add(key); res.append(o)
            if len(res) >= STAGE2_TOP: break
        return res

    def by_tint(self, rgbw, y, x, it, names):
        """a tinted family (one picture, several creatures by colour): the listed member whose tint's hue is nearest the hue of the
        pixels under the mask (hue of the mean colour minus the grey part)"""
        pic = self.know[it['key']].get('picture', it['key']); h, w = it['m'].shape
        P = rgbw[y:y + h, x:x + w]
        if P.shape[:2] != (h, w): return it, self.know[it['key']]
        rgb = P[it['m']].mean(0); rgb = rgb - rgb.min()
        hue = (np.degrees(np.arctan2(np.sqrt(3) * (rgb[1] - rgb[2]), 2 * rgb[0] - rgb[1] - rgb[2])) + 360) % 360
        fam = [k for k in names if self.know[k].get('tint') and self.know[k].get('picture', k) == pic]
        if not fam: return it, self.know[it['key']]
        best = min(fam, key=lambda k: min(abs(hue - TINT_HUE.get(self.know[k]['tint'], 0)), 360 - abs(hue - TINT_HUE.get(self.know[k]['tint'], 0))))
        return dict(it, key=best), self.know[best]

    def land_level(self, I, i, step=3):
        """how well picture i matches the land of this band anywhere: the QUANT percentile of its score on a grid of places"""
        it = self.T.items[i]; H, W = it['t'].shape
        if I.shape[0] < H or I.shape[1] < W: return 1.0
        win = np.lib.stride_tricks.sliding_window_view(I, (H, W))[::step, ::step]
        m = it['m'].astype(np.float32)
        num = np.einsum('abhw,hw->ab', win, it['t']); s1 = np.einsum('abhw,hw->ab', win, m); s2 = np.einsum('abhw,hw->ab', win * win, m)
        var = np.maximum(s2 - s1 * s1 / it['n'], 0); sc = num / np.sqrt(np.maximum(var * it['tt'], 1e-6)); sc[var < it['n'] * 4.0] = 0
        return float(np.percentile(sc, QUANT))

    def find(self, f, names=None, body=None, light_min=None, sure_min=None, stand_min=None, mode='unknown', bars=None):
        """bars: the life bars of the picture as (dx, dy) tiles from my middle to the creature (harm.bars(f)), or None: a bar on a
        found shape makes it sure (.95); a bar with no shape is a hurt thing of unknown name (sure .6)"""
        th = thresholds(mode)
        light_min = th['LIGHT_MIN'] if light_min is None else light_min; sure_min = th['SURE_MIN'] if sure_min is None else sure_min
        stand_min = STAND_MIN if stand_min is None else stand_min
        t0 = time.perf_counter()
        H0, W0 = f.shape[:2]; tile = W0 / 120.0
        bx, by = body or (W0 / 2.0, H0 * 358 / 720)
        lt = side_light(f, bx, by, tile)
        if not self.ok:
            return dict(things=[], harm=None, state='unknown', why='creature pictures not built: run gamefiles.py build', light=lt,
                        dark_sides=[], ms=round((time.perf_counter() - t0) * 1000, 1))
        names = names if names is not None else sorted(self.know)
        I, rgbw, (x0, y0, s, tile, bx, by) = self.band(f, (bx, by))
        k = int(round(WORK / COARSE)); Hq, Wq = I.shape[0] // k, I.shape[1] // k
        I4 = I[:Hq * k, :Wq * k].reshape(Hq, k, Wq, k).mean(axis=(1, 3))
        shape = ((Hq + 24) // 8 * 8, (Wq + 24) // 8 * 8)
        prep = self.T.prepared(names, shape); things = []
        if prep is not None:
            sc = self.stage1(I4, prep); reps = prep[2]
            # the land's own level for each representative in THIS picture: a thing must stand out of it by stand_min
            q = np.array([np.percentile(m[::2, ::2], QUANT) for m in sc], np.float32)
            so = sc - q[:, None, None]
            pk = np.pad(so, ((0, 0), (1, 1), (1, 1)), constant_values=-9); lm = np.ones(so.shape, bool)
            for ddy in (-1, 0, 1):
                for ddx in (-1, 0, 1):
                    if ddy or ddx: lm &= so >= pk[:, 1 + ddy:1 + ddy + so.shape[1], 1 + ddx:1 + ddx + so.shape[2]]
            lm &= (so >= STAND_COARSE) & (sc >= sure_min * COARSE_SURE)
            cands = []                             # each representative's own best places: a blob's many peaks do not crowd out a zombie
            for ri in range(len(reps)):
                ys, xs = np.nonzero(lm[ri])
                if len(ys): o = np.argsort(-so[ri, ys, xs])[:PER_REP]; cands += [(float(so[ri, ys[j], xs[j]]), ri, ys[j], xs[j]) for j in o]
            cands.sort(key=lambda c: -c[0]); picked = []
            for c in cands:
                if all(abs(c[2] - p[2]) > COARSE or abs(c[3] - p[3]) > COARSE for p in picked): picked.append(c)
            self.n_calls = getattr(self, 'n_calls', 0) + 1; land = self.land
            for val, ri, yq, xq in picked[:STAGE2_MAX]:
                it = self.T.items[reps[ri]]; h, w = it['t'].shape; raw_v = float(sc[ri, yq, xq])
                hq, wq = it['t4'].shape; yy = int(round((yq + hq / 2.0) * k - h / 2.0)); xx = int(round((xq + wq / 2.0) * k - w / 2.0))
                cx = (xx + w / 2.0) / s + x0; cy = (yy + h / 2.0) / s + y0
                dx = (cx - bx) / tile; dy = (by - cy) / tile
                if abs(dx) > REACH_X or dy > UP or -dy > DOWN: continue
                if abs(dx) <= ME[0] and -ME[1] <= dy <= ME[2]: continue
                if any(abs(dx - t['dx']) < NMS * 1.5 and abs(dy - t['dy']) < NMS * 2 for t in things): continue
                pick = None                      # of the best-scoring pictures here, the one standing out most from the land
                for k2, s2, ny, nx in self.stage2(I, yy, xx, h, w, prep, r=STAGE2_R):
                    if s2 < sure_min: break
                    if k2 not in land or self.n_calls - land[k2][1] >= LAND_EVERY: land[k2] = (self.land_level(I, k2), self.n_calls)
                    if s2 - land[k2][0] >= stand_min and (pick is None or s2 - land[k2][0] > pick[1] - land[pick[0]][0]): pick = (k2, s2, ny, nx)
                if pick is None: continue
                k2, s2, ny, nx = pick
                nm = self.T.items[k2]; H2, W2 = nm['t'].shape
                cx = (nx + W2 / 2.0) / s + x0; cy = (ny + H2 / 2.0) / s + y0; dx = (cx - bx) / tile; dy = (by - cy) / tile
                if abs(dx) <= ME[0] and -ME[1] <= dy <= ME[2]: continue
                c = self.know[nm['key']]
                if c.get('tint'): nm, c = self.by_tint(rgbw, ny, nx, nm, names)
                col = colour_score(rgbw, ny, nx, nm['m'], nm['C'])
                things.append(dict(name=nm['key'], shown=c.get('shown', nm['key']), dx=round(float(dx), 1), dy=round(float(dy), 1),
                                   tiles=round(float((dx * dx + dy * dy) ** .5), 1), side='east' if dx > 0 else 'west',
                                   kind=c.get('kind', 'unknown'), hurts=bool(c.get('hurts', True)),
                                   sure=round(s2, 2), stand=round(s2 - land[k2][0], 2), coarse=round(raw_v, 2),
                                   colour=round(col, 2), frame=int(nm['frame']), flip=nm['flip'] if isinstance(nm['flip'], bool) else int(nm['flip'])))
                if len(things) >= 12: break
        for bx_, by_ in (bars or []):
            near = [t for t in things if abs(t['dx'] - bx_) <= BAR_NEAR[0] and abs(t['dy'] - by_) <= BAR_NEAR[1]]
            if near:
                for t in near: t['bar'] = True; t['sure'] = max(t['sure'], .95)
            elif abs(bx_) <= REACH_X and -DOWN <= by_ <= UP:
                things.append(dict(name='?', shown='unknown (life bar)', dx=round(bx_, 1), dy=round(by_, 1), tiles=round((bx_ * bx_ + by_ * by_) ** .5, 1),
                                   side='east' if bx_ > 0 else 'west', kind='unknown', hurts=True, sure=.6, bar=True))
        things.sort(key=lambda t: t['tiles'])
        harm = next((t for t in things if t['hurts']), None)
        dark = [sd for sd in ('east', 'west') if lt[sd] < light_min]
        if harm: state = 'seen'
        elif dark: state = 'unknown'
        else: state = 'empty'
        return dict(things=things, harm=harm, state=state, dark_sides=dark, light=lt, mode=mode, verified=th['verified'],
                    ms=round((time.perf_counter() - t0) * 1000, 1), why='too dark on ' + '+'.join(dark) if (dark and not harm) else '')


def colour_score(rgbw, yy, xx, m, C):
    """the colour pattern inside the mask at one place: correlation of the three channels together (each channel's mean taken
    out, ONE gain for all three): a gain of the light does not change it, a change of the colours' ratios does"""
    h, w = m.shape; P = rgbw[yy:yy + h, xx:xx + w]
    if P.shape[:2] != (h, w): return 0.0
    a = P[m]; b = C[m]; a = a - a.mean(0); b = b - b.mean(0)
    d = float(np.sqrt((a * a).sum() * (b * b).sum()))
    return float((a * b).sum() / d) if d > 1e-6 else 0.0


def side_light(f, bx, by, tile):
    """mean luminance 0-255 of each side of me: 1..15 tiles east / west, 8 below .. 15 above my middle"""
    H0, W0 = f.shape[:2]; out = {}
    y0, y1 = int(max(0, by - UP * tile)), int(min(H0, by + DOWN * tile))
    for sd, a, b in (('east', bx + tile, bx + REACH_X * tile), ('west', bx - REACH_X * tile, bx - tile)):
        a, b = int(max(0, a)), int(min(W0, b))
        p = f[y0:y1:4, a:b:4].astype(np.float32)
        out[sd] = round(float(_lum(p).mean()), 1) if p.size else 0.0
    return out


def season_now(t=None):
    """'christmas' from 15 to 31 December by the machine's date (the game's own Christmas season follows the system date: wiki
    Christmas page, not reread tonight), else None"""
    lt = time.localtime(t); return 'christmas' if lt.tm_mon == 12 and lt.tm_mday >= 15 else None


def guard_view(v):
    """what the guard asked for: the nearest harm first (signed east tiles, up tiles, name, flying), 'seen' / 'empty' (known
    empty: lit enough and nothing known found) / 'unknown' (too dark on a side, or no pictures), and the mean luminance a side"""
    h = v.get('harm')
    return dict(state=v['state'], harm=None if not h else dict(east=h['dx'], up=h['dy'], name=h['shown'], flying=h['kind'] == 'flying',
                                                            sure=h['sure'], bar=bool(h.get('bar'))),
                others=[dict(east=t['dx'], up=t['dy'], name=t['shown'], hurts=t['hurts']) for t in v['things'] if t is not h][:5],
                light=v['light'], dark_sides=v.get('dark_sides', []), why=v.get('why', ''), mode=v.get('mode', 'unknown'),
                verified=v.get('verified', False))


def line(v):
    """one line: nearest harm first (signed east tiles, up, name, flying), known-empty apart from unknown, light a side"""
    lt = v['light']; L = f"light E {lt['east']:.0f} W {lt['west']:.0f}"
    h = v.get('harm')
    if h: return (f"harm: {h['shown']} {h['dx']:+.0f} east {h['dy']:+.0f} up ({'flying' if h['kind'] == 'flying' else 'ground'}, "
                  f"sure {h['sure']:.2f}); {L}")
    if v['state'] == 'unknown': return f"harm: unknown ({v.get('why')}); {L}"
    return f"harm: none known near; {L}"


def selftest():
    pics = pictures()
    r = Reader(pics={}); v = r.find(np.full((720, 1280, 3), 90, np.uint8))           # a fresh clone: no pictures
    assert v['state'] == 'unknown' and 'not built' in v['why'] and v['harm'] is None, v
    if not pics:
        print('shapes selftest: pictures not built (run gamefiles.py build); the reader says unknown: OK'); return
    r = Reader(); rng = np.random.default_rng(3)
    yy, xx = np.mgrid[0:1080, 0:1920]
    for key, gain, tint, flip in (('Zombie', .35, (1, 1, 1), False), ('DemonEye', 1.0, (1, 1, 1), True), ('Guide', .6, (1, 1, 1), False),
                                  ('GreenSlime', .8, (.3, 1.0, .3), False)):
        c = r.know[key]; sheet = pics.get(c.get('picture', key))
        if sheet is None: continue
        f = np.stack([40 + 25 * np.sin(xx / 97.0 + k) + 20 * np.cos(yy / 61.0 + 2 * k) for k in range(3)], -1)   # smooth land
        f += rng.normal(0, 3, f.shape)
        fr = sheet[0].astype(np.float32)[:, ::-1] if flip else sheet[0].astype(np.float32); a = fr[..., 3:] / 255.0
        y, x = 537 - 5 * 16, 960 + 7 * 16; h, w = a.shape[:2]
        f[y:y + h, x:x + w] = f[y:y + h, x:x + w] * (1 - a) + fr[..., :3] * np.array(tint) * gain     # premultiplied, lit, tinted
        v = r.find(np.clip(f, 0, 255).astype(np.uint8), [key, 'Zombie', 'DemonEye', 'Guide', 'BlueSlime', 'GreenSlime'])
        got = v['things'][0] if v['things'] else None
        assert got and got['name'] == key and got['side'] == 'east' and 6 < got['dx'] < 9, (key, v['things'][:3])
    v = r.find(np.zeros((720, 1280, 3), np.uint8))
    assert v['state'] == 'unknown' and v['harm'] is None, v
    v = r.find(np.full((720, 1280, 3), 90, np.uint8))
    assert v['state'] == 'empty', v
    print('shapes selftest: ALL OK')


if __name__ == '__main__':
    selftest()
