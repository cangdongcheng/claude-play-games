"""core/replay.py   What would I have believed? A general replay judge: real pictures in, at the loop's cadence, to one named sense;
what it said per moment; with a truth file, hits, misses and false alarms, and the worst moments as a contact sheet. Sends no input.

    replay.py SENSE SOURCE [T0 T1] [--truth FILE] [--every S] [--expect A,B] [--hold-out NAME,..] [--store PATH] [--quiet]
              [--no-save] [--sheet OUT]
    SENSE   creatures   creatures.Finder (candidates + names from the store of known looks)
            gametext    gametext.Events (damage numbers, pickups, hover names)
            marks       marks.Marks (the game's health bars under hurt creatures; scored by marks_test.py)
            water       what replay_water.py does: view.water_ahead per read (--way E|W, default E) + water.under_water
    SOURCE  a folder of crops (runs/cam/w03: file name = tenths of a second), a film (.mkv/.mp4: whole screens), or a picture glob
    --crop  whole screens are cut to the kill camera's crop (512 x 192 at 1080 scale) before the sense sees them
    --every the cadence in seconds (default: the loop's, .33 s = kill_cam's 3 a second; water .3 as replay_water)
    --truth a JSON file {"frames": {"T": [[name, x, y], ...]}} in SOURCE's pixels (the creatures truth of
            knowledge/creatures/truth/); only those moments are scored, every picture is still fed (the sense keeps its memory)

Scoring (creatures): a truth thing within NEAR tiles of my feet is FOUND when a candidate's box, widened by HIT_PAD tiles, holds
its middle. A candidate that holds no truth thing (at any distance) is a FALSE alarm. A found thing of a kind the store knows is
NAMED RIGHT when the candidate's name is its kind; a kind held out (or not in the store) should be found with name None.
    NEAR = 12 tiles     the pass mark's 'within 12 tiles of me'
    HIT_PAD = 0.75 tile my labels are a middle by eye (+-0.5 tile), a candidate's box can be part of the body (a moving edge)
"""
import glob, json, os, sys, time
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
OUT = os.path.join(HERE, 'runs', 'creatures')
NEAR = 12.0
HIT_PAD = 0.75


# ---------------------------------------------------------------- sources
def cam_crop(a):
    """the kill camera's crop (kill_cam.BOX: 16 tiles each side, 8 up, 4 down) cut from a whole screen and scaled to 512 x 192."""
    H, W = a.shape[:2]; s = W / 1920.0
    box = tuple(int(round(v * s)) for v in (960 - 256, 534 - 128, 960 + 256, 534 + 64))
    return np.asarray(Image.fromarray(a).crop(box).resize((512, 192), Image.BILINEAR))


def frames(source, t0=0.0, t1=1e9, every=.33, crop=False):
    """(t, picture) at about `every` s apart from a folder of crops, a film, or a glob. crop: whole screens are cut to the kill
    camera's crop (cam_crop), as the loop's camera sees."""
    for t, a in _frames(source, t0, t1, every):
        yield t, (cam_crop(a) if crop and a.shape[1] >= 1000 else a)


def _frames(source, t0, t1, every):
    src = source if os.path.isabs(source) or os.path.exists(source) else os.path.join(HERE, source)
    if os.path.isdir(src):
        fs = sorted(glob.glob(os.path.join(src, '*.jpg')) + glob.glob(os.path.join(src, '*.png'))); last = -9.0
        for f in fs:
            t = int(os.path.basename(f)[:5]) / 10
            if t0 <= t <= t1 and t - last >= every - .05:
                last = t; yield t, np.asarray(Image.open(f).convert('RGB'))
    elif src.lower().endswith(('.mkv', '.mp4', '.flv', '.avi')):
        import av
        c = av.open(src); st = c.streams.video[0]
        if t0 > 3: c.seek(int((t0 - 3) / st.time_base), stream=st)
        nxt = t0
        for fr in c.decode(st):
            t = float(fr.pts * st.time_base)
            if t < nxt: continue
            if t > t1: break
            nxt = t + every; yield t, fr.to_ndarray(format='rgb24')
    else:
        for i, f in enumerate(sorted(glob.glob(src))):
            yield float(i), np.asarray(Image.open(f).convert('RGB'))


# ---------------------------------------------------------------- senses
class CreaturesSense:
    every = .33

    def __init__(self, opt):
        import creatures
        st = creatures.Store(opt.get('store') or creatures.STORE, exclude=opt.get('hold_out', ()))
        self.f = creatures.Finder(store=st, save_unknown=not opt.get('no_save'), tag=opt.get('tag', ''))
        self.expect = opt.get('expect'); self.known = set(st.names())

    def feed(self, a, t): return self.f.feed(a, t, expect=self.expect)

    def show(self, out):
        return '; '.join(f"{c['name'] or '?' + c.get('id', '')} {c['dx']:+.0f},{c['dy']:+.0f}" for c in out) or '-'

    def cost(self): return self.f.ms


class GametextSense:
    every = .33

    def __init__(self, opt):
        import gametext
        self.e = gametext.Events(reader=gametext.Reader(save_unknown=not opt.get('no_save')))

    def feed(self, a, t): return self.e.feed(a, t)

    def show(self, out):
        return '; '.join(f"{e['kind']} {e.get('value', e.get('text', ''))}" + (f" x{e['count']}" if 'count' in e else '') for e in out) or '-'

    def cost(self): return self.e.ms


class WaterSense:
    every = .3

    def __init__(self, opt):
        self.way = opt.get('way', 'E'); self.ms = []

    def feed(self, a0, t):
        import view, minimap, water
        t0 = time.perf_counter()
        a = np.asarray(Image.fromarray(a0).resize((1920, 1080))) if a0.shape[1] != 1920 else a0
        v = view.from_picture(a, t, 0)
        try: m = minimap.read(a0); v['mm'] = {'W': list(m['W']), 'E': list(m['E'])} if (m and v) else None
        except Exception:
            if v: v['mm'] = None
        w = view.water_ahead(v, self.way) if v else None
        try: u, b = water.under_water(a)
        except Exception: u, b = None, None
        self.ms.append((time.perf_counter() - t0) * 1000)
        return dict(ahead=w, under=u, bubbles=b)

    def show(self, out):
        w = out['ahead']; s = f"{w[0]} {w[1]:.1f} tiles" if w else 'no water ahead'
        return s + (f"; UNDER water, bubbles {out['bubbles']}" if out['under'] else '')

    def cost(self): return self.ms


class MarksSense:
    """marks.Marks: the game's health bars under hurt creatures (where from me, how full, gone = kill or out of view)."""
    every = .33

    def __init__(self, opt):
        import marks
        self.m = marks.Marks()

    def feed(self, a, t): return self.m.feed(a, t)

    def show(self, out):
        s = []
        for e in out:
            if e['kind'] == 'creature_at': s.append('bars ' + ' '.join(f"{b['dx']:+.0f},{b['dy']:+.0f}@{b['fill']:.2f}" for b in e['bars']))
            elif e['kind'] == 'creature_gone': s.append(f"GONE {'KILL' if e['kill'] else '(' + e['why'] + ')'}")
            elif e['kind'] == 'creature_hurt': s.append(f"hurt {e['dx']:+.0f},{e['dy']:+.0f}")
        return '; '.join(s) or '-'

    def cost(self): return self.m.ms


SENSES = {'creatures': CreaturesSense, 'gametext': GametextSense, 'water': WaterSense, 'marks': MarksSense}


# ---------------------------------------------------------------- scoring (creatures)
def score_creatures(cands, truth, shape, known, hold_out):
    """-> dict(near, found, named_ok, named_n, unknown_kind_found_none, false, rows) for one moment."""
    import creatures
    g = creatures.geom(shape); tl = g['tile']; pad = HIT_PAD * tl
    used = set(); r = dict(near=0, found=0, named_ok=0, named_n=0, heldout_n=0, heldout_none=0, false=0, miss=[], fa=[], hits=[])
    for th in truth:
        name, x, y = th[:3]; unsure = len(th) > 3 and th[3] == '?'
        dx, dy = (x - g['feet'][0]) / tl, (g['feet'][1] - y) / tl
        near = (dx * dx + dy * dy) ** .5 <= NEAR
        hit = None
        for i, c in enumerate(cands):
            b = c['box']
            if b[0] - pad <= x <= b[2] + pad and b[1] - pad <= y <= b[3] + pad:
                hit = i; used.add(i)
                if c['name'] == name: break
        if not near or unsure: continue                         # far away or partly out of the picture: neither a miss nor a false alarm
        r['near'] += 1
        if hit is None: r['miss'].append((name, x, y)); continue
        r['found'] += 1; c = cands[hit]; r['hits'].append((name, c['name']))
        if name in known and name not in hold_out:
            r['named_n'] += 1; r['named_ok'] += c['name'] == name
        else:
            r['heldout_n'] += 1; r['heldout_none'] += c['name'] is None
    for i, c in enumerate(cands):
        if i not in used: r['false'] += 1; r['fa'].append(c)
    return r


def sheet(worst, out, cols=2, z=1.5):
    if not worst: return None
    ims = []
    for t, a, truth, cands, why in worst:
        im = Image.fromarray(a);
        if im.width > 1000: im = im.resize((im.width // 2, im.height // 2)); k = .5
        else: k = 1.0
        im = im.resize((int(im.width * z), int(im.height * z)), Image.NEAREST); d = ImageDraw.Draw(im); s = k * z
        for th in truth:
            name, x, y = th[:3]
            d.ellipse([x * s - 6, y * s - 6, x * s + 6, y * s + 6], outline=(255, 255, 0), width=2); d.text((x * s + 7, y * s - 6), name, fill=(255, 255, 0))
        for c in cands:
            b = [v * s for v in c['box']]; col = (60, 255, 60) if c['name'] else (255, 60, 60)
            d.rectangle(b, outline=col, width=2); d.text((b[0], b[3] + 1), c['name'] or ('?' + c.get('id', '')), fill=col)
        d.text((4, 4), f"t={t:.1f} {why}", fill=(0, 255, 255)); ims.append(im)
    W, H = max(i.width for i in ims), max(i.height for i in ims); rows = (len(ims) + cols - 1) // cols
    S = Image.new('RGB', (cols * W, rows * H))
    for i, im in enumerate(ims): S.paste(im, ((i % cols) * W, (i // cols) * H))
    S.save(out, quality=88); return out


def run(sense, source, t0=0.0, t1=1e9, truth=None, opt=None, quiet=False, sheet_out=None):
    opt = dict(opt or {}); opt.setdefault('tag', os.path.basename(source.rstrip('/\\')))
    S = SENSES[sense](opt); every = opt.get('every') or S.every
    T = None
    if truth:
        T = json.load(open(truth, encoding='utf8'))['frames']; T = {round(float(k), 1): v for k, v in T.items()}
    hold = set(opt.get('hold_out', ())); known = getattr(S, 'known', set())
    tot = dict(n=0, near=0, found=0, named_ok=0, named_n=0, heldout_n=0, heldout_none=0, false=0, frames_with_near=0, frames_all_found=0)
    worst = []; n = 0
    for t, a in frames(source, t0, t1, every, crop=opt.get('crop', False)):
        out = S.feed(a, t); n += 1
        line = f"{t:6.1f}  {S.show(out)}"
        key = round(t, 1)
        if T is not None and key in T and sense == 'creatures':
            r = score_creatures(out, T[key], a.shape, known, hold); tot['n'] += 1
            for k in ('near', 'found', 'named_ok', 'named_n', 'heldout_n', 'heldout_none', 'false'): tot[k] += r[k]
            if r['near']: tot['frames_with_near'] += 1; tot['frames_all_found'] += r['found'] == r['near']
            bad = len(r['miss']) + r['false'] + (r['named_n'] - r['named_ok'])
            line += f"   | truth {len(T[key])}: found {r['found']}/{r['near']}, false {r['false']}" + (f", missed {[m[0] for m in r['miss']]}" if r['miss'] else '')
            if bad: worst.append((bad, t, a, T[key], out, f"miss {len(r['miss'])} false {r['false']}"))
        if not quiet: print(line)
    ms = S.cost(); summ = dict(sense=sense, source=source, pictures=n, ms_median=round(float(np.median(ms)), 1) if ms else None,
                               ms_p90=round(float(np.percentile(ms, 90)), 1) if ms else None)
    if T is not None and sense == 'creatures':
        summ.update(tot)
        worst.sort(key=lambda w: -w[0])
        summ['sheet'] = sheet([w[1:] for w in worst[:8]], sheet_out or os.path.join(OUT, f"worst_{opt['tag']}.jpg"))
    return summ


def _args(argv):
    opt = {}; pos = []; i = 0
    while i < len(argv):
        a = argv[i]
        if a == '--truth': opt['truth'] = argv[i + 1]; i += 2
        elif a == '--every': opt['every'] = float(argv[i + 1]); i += 2
        elif a == '--expect': opt['expect'] = argv[i + 1].split(','); i += 2
        elif a == '--hold-out': opt['hold_out'] = tuple(argv[i + 1].split(',')); i += 2
        elif a == '--store': opt['store'] = argv[i + 1]; i += 2
        elif a == '--way': opt['way'] = argv[i + 1]; i += 2
        elif a == '--sheet': opt['sheet'] = argv[i + 1]; i += 2
        elif a == '--quiet': opt['quiet'] = True; i += 1
        elif a == '--no-save': opt['no_save'] = True; i += 1
        elif a == '--crop': opt['crop'] = True; i += 1
        else: pos.append(a); i += 1
    return pos, opt


if __name__ == '__main__':
    pos, opt = _args(sys.argv[1:])
    if len(pos) < 2: print(__doc__); sys.exit(0)
    t0 = float(pos[2]) if len(pos) > 2 else 0.0; t1 = float(pos[3]) if len(pos) > 3 else 1e9
    s = run(pos[0], pos[1], t0, t1, opt.get('truth'), opt, opt.get('quiet', False), opt.get('sheet'))
    print(json.dumps(s))
