"""core/shapes_test.py   Scores shapes.Reader (known creature pictures) against the by-eye truth, beside the old harm.Reader. Sends no input.

    shapes_test.py              tuning moments: nearest_harm.json, all 178 (its old held-out half was scored twice: tuning now)
    shapes_test.py --held2      ALSO the new held-out set (split 'held2' of nearest_harm.json, 96 moments, 23 Dec): score it ONCE, never tune on it
    shapes_test.py --live       ms a call on live 1920 x 1080 pictures (runs/*_look.png)
    shapes_test.py --sheets     the creature sheets as cut into frames (frame counts read from the pictures), to look at

Each moment: the film frames of the 0.45 s before it; harm.Reader is fed all of them (`use` from the key log as swing), shapes
reads the last one only, with the context the mind would give (surface; Christmas season by the film's date; no time of day,
no event: the films' sun clock is not read here). "shapes+bars" adds the life bars of the same frame (harm.bars).
Marks (as harm_test.py): found = side right (contact: within 2.5 tiles) and distance within 1.5 tiles of the nearest hurting
creature within 15 tiles, of the lit moments; FA = a hurting thing said on a quiet moment; named = the found thing's game name
(shown) is the truth's; hurts = of the things said that lie within 1.5 tiles of a labelled thing (hurting or harmless), the share
whose hurts flag is right; kind = ground/flying right on found moments; light floor = found share by light on the creature.
All films were made in the game's COLOR lighting mode: these marks are "Color lighting"."""
import os, sys, json, time, bisect, glob
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
import harm, shapes
from harm_test import frames, keys, VIDEOS
TRUTH = os.path.join(HERE, '..', 'knowledge', 'creatures', 'truth')
LOG = os.path.join(HERE, '..', 'knowledge', 'creatures', 'shapes_score.json')


def season(film):
    """the game's Christmas season is 15-31 December (wiki: Christmas): from the film's own start time; films without one were
    all made 15-23 Dec 2026"""
    p = os.path.join(VIDEOS, film + '.json')
    try:
        b = json.load(open(p))['begin']; t = time.localtime(b)
        return 'christmas' if t.tm_mon == 12 and t.tm_mday >= 15 else None
    except (OSError, KeyError, ValueError):
        return 'christmas'


def moments(held2):
    M = [m for m in json.load(open(os.path.join(TRUTH, 'nearest_harm.json')))['moments'] if m['split'] != 'held2']
    N = {(m['film'], m['t']): m for m in json.load(open(os.path.join(TRUTH, 'names_existing.json')))['moments']}
    out = []
    for m in M:
        n = N.get((m['film'], m['t']), {'things': [], 'harmless': []})
        th = [dict(t, name=next((x.get('shown') or x['name'] for x in n['things'] if x['i'] == i), '?'), hurts=True) for i, t in enumerate(m['things'])]
        near = m['nearest'] and dict(m['nearest'], name=next((t['name'] for t in th if t['dx'] == m['nearest']['dx'] and t['dy'] == m['nearest']['dy']), '?'))
        out.append(dict(m, things=th, nearest=near, harmless=n.get('harmless', []), set='tune'))
    if held2:
        for m in json.load(open(os.path.join(TRUTH, 'nearest_harm.json')))['moments']:
            if m['split'] == 'held2': out.append(dict(m, set='held2'))
    return out


def classify(m, h):
    """h: the reader's nearest hurting thing (dx, dy from MY BODY already) or None"""
    n = m['nearest']
    if n is None: return 'dark' if m['dark'] else 'FA' if h else 'quiet'
    if m['dark']: return 'dark'
    if not h: return 'miss'
    d = (h[0] ** 2 + h[1] ** 2) ** .5
    side = d <= 2.5 if m['side'] == 'contact' else (h[0] > 0) == (n['dx'] > 0)
    return 'found' if side and abs(d - n['dist']) <= 1.5 else 'wrong-side' if not side else 'wrong-dist'


def same_name(a, b):
    a, b = (a or '').lower(), (b or '').lower()
    return bool(a == b or (a and b and (a.startswith(b) or b.startswith(a))))


def run(held2=False):
    M = moments(held2); r = shapes.Reader()
    if not r.ok: print('creature pictures not built: run gamefiles.py build'); return
    rows = []; ms = {'harm': [], 'shapes': [], 'bars': []}
    for film in sorted({m['film'] for m in M}):
        kt, ku = keys(film); mm = [m for m in M if m['film'] == film]
        fr = frames(film, sorted({m['t'] for m in mm})); ctx = dict(layer='surface', season=season(film)); names = shapes.expect(ctx)
        for m in mm:
            buf = fr[m['t']]; hr = harm.Reader(); v = None
            for i, (t, f) in enumerate(buf):
                k = bisect.bisect_right(kt, t) - 1; t0 = time.perf_counter()
                v = hr.feed(f, t, swing=bool(ku[k]) if k >= 0 else False)
                if i >= 2: ms['harm'].append((time.perf_counter() - t0) * 1000)
            f = buf[-1][1]; b = m['body']
            s1 = r.find(f, names); ms['shapes'].append(s1['ms'])
            t0 = time.perf_counter(); bl = harm.bars(f); bms = (time.perf_counter() - t0) * 1000
            s2 = r.find(f, names, bars=bl); ms['bars'].append(s2['ms'] + bms)
            out = {}
            hh = None if v['side'] in ('none', 'unknown') else dict(dx=v['dx'], dy=v['dy'], kind=v['kind'], shown=None, hurts=True)
            for name, h, things in (('harm', hh, [hh] if hh else []), ('shapes', s1['harm'], s1['things']), ('shapes+bars', s2['harm'], s2['things'])):
                rel = None if not h else (h['dx'] - b[0], h['dy'] - b[1])
                c = classify(m, rel)
                labelled = [(t['dx'], t['dy'], True) for t in m['things']] + [(x['dx'], x['dy'], False) for x in m.get('harmless', [])]
                hurts = []
                for t in things:
                    near = [l for l in labelled if abs(t['dx'] - b[0] - l[0]) <= 1.5 and abs(t['dy'] - b[1] - l[1]) <= 1.5]
                    if near: hurts.append(t['hurts'] == near[0][2])
                out[name] = dict(cls=c, named=(same_name(h.get('shown'), m['nearest'].get('name')) if c == 'found' and h.get('shown') else None),
                                 kind=(h['kind'] == m['nearest']['kind'] if c == 'found' else None), hurts=hurts,
                                 said=[(t.get('name'), round(t['dx'] - b[0], 1), round(t['dy'] - b[1], 1), t['hurts'], t.get('sure')) for t in things[:4]])
            out['shapes_state'] = s1['state']; out['light'] = s1['light']
            rows.append((m, out))
    if os.environ.get('SHAPES_ROWS'):
        import pickle; pickle.dump((rows, ms), open(os.environ['SHAPES_ROWS'], 'wb'))
    report(rows, ms)
    return rows, ms


def report(rows, ms):
    res = {}
    for st in sorted({m['set'] for m, _ in rows}):
        rs = [(m, o) for m, o in rows if m['set'] == st]
        print(f"== {st} ({len(rs)} moments; Color lighting)")
        for name in ('harm', 'shapes', 'shapes+bars'):
            en = [o[name] for m, o in rs if m['nearest'] and not m['dark']]
            q = [o[name] for m, o in rs if o[name]['cls'] in ('FA', 'quiet')]
            fo = [e for e in en if e['cls'] == 'found']
            hits = [o[name] for m, o in rs if m.get('hit') and m['note'].split()[1] == '-1' and m['nearest'] and not m['dark']]
            ap = [o[name] for m, o in rs if m['note'].startswith('APPROACH') and m['nearest'] and not m['dark']]
            hu = [x for m, o in rs for x in o[name]['hurts']]
            nm = [e['named'] for e in fo if e['named'] is not None]
            line = (f"  {name:12s} found {len(fo)}/{len(en)}, wrong side {sum(e['cls'] == 'wrong-side' for e in en)}, miss "
                    f"{sum(e['cls'] == 'miss' for e in en)}, FA {sum(x['cls'] == 'FA' for x in q)}/{len(q)} quiet, named {sum(nm)}/{len(fo)}, "
                    f"hurts right {sum(hu)}/{len(hu)}, kind right {sum(e['kind'] for e in fo)}/{len(fo)}"
                    + (f", lit hits at -1 s {sum(h['cls'] == 'found' for h in hits)}/{len(hits)}" if hits else '')
                    + (f", unhurt approach {sum(a['cls'] == 'found' for a in ap)}/{len(ap)}" if ap else ''))
            print(line); res[f'{st} {name}'] = line.strip()
        # light floor: found by shapes against the light on the nearest creature
        L = [(m['nearest'].get('light_at'), o['shapes']['cls'] == 'found') for m, o in rs if m['nearest'] and m['nearest'].get('light_at') is not None]
        for lo, hi in ((0, 1.3), (1.3, 3), (3, 6), (6, 12), (12, 25), (25, 999)):
            b = [f for l, f in L if lo <= l < hi]
            if b: print(f"    light on the creature {lo:5.1f}-{hi:<5}: shapes found {sum(b)}/{len(b)}")
    for k, v in ms.items():
        if v: print(f"ms a call on 1280 x 720 film frames, {k}: median {np.median(v):.1f}, p90 {np.percentile(v, 90):.1f}")
    return res


def live():
    r = shapes.Reader(); names = shapes.expect(dict(layer='surface', season='christmas', time='night')); ms = []
    from PIL import Image
    for p in sorted(glob.glob(os.path.join(HERE, 'runs', '*_look.png')))[:30]:
        f = np.asarray(Image.open(p).convert('RGB'))
        if f.shape[:2] != (1080, 1920): continue
        v = r.find(f, names); ms.append(v['ms'])
    print(f"live 1920 x 1080 ({len(ms)} pictures): ms median {np.median(ms[1:]):.1f}, p90 {np.percentile(ms[1:], 90):.1f}")


def sheets():
    from PIL import Image
    pics = shapes.pictures(); out = os.path.join(HERE, 'runs', 'shapes_sheets.png')
    W = sum(v.shape[2] + 4 for v in pics.values()); H = max(v.shape[0] * (v.shape[1] + 2) for v in pics.values())
    img = Image.new('RGBA', (W, H), (40, 40, 40, 255)); x = 0
    for k, v in pics.items():
        for i, fr in enumerate(v): img.paste(Image.fromarray(fr), (x, i * (v.shape[1] + 2)))
        x += v.shape[2] + 4
    img.save(out); print('sheets ->', out, '(not tracked: *.png)')


if __name__ == '__main__':
    shapes.selftest()
    if '--sheets' in sys.argv: sheets()
    if '--live' in sys.argv: live()
    if '--held2' in sys.argv:
        prev = json.load(open(LOG)) if os.path.exists(LOG) else {}
        if prev.get('held2_scored'): print('NOTE: held2 was scored before (%s): these numbers are not held-out any more' % prev['held2_scored'])
    rows, ms = run(held2='--held2' in sys.argv)
    if '--held2' in sys.argv:
        prev = json.load(open(LOG)) if os.path.exists(LOG) else {}
        prev.setdefault('held2_scored', time.strftime('%Y-%m-%d %H:%M')); json.dump(prev, open(LOG, 'w'), indent=1)
