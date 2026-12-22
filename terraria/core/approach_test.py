"""core/approach_test.py   approach.py against the pass marks (fixed 22 Dec before results; not moved), old finder (creatures.py) beside it.

    approach_test.py            every stretch, one table (old and new), worst pictures runs/approach/worst_*.jpg
    approach_test.py c44        one stretch only (c44 | c38 | w03 | w02_bunny | night)

Pass marks, on the HELD-OUT stretch c44 (claude_44.mkv 27-79 s, 83 pictures labelled by eye before any finder ran on it):
  event   a creature that travels within 15 tiles of me is reported within 1 s of becoming visible, >= 9 of 10
  false   at most 1 false approach per 20 pictures while I walk (a report that holds no creature, labelled or partly out)
  side    left or right of me right in >= 9 of 10 (reports that hold a creature more than a tile to my side)
  named   a known kind named right in >= 8 of 10 (reports that hold a creature of a kind in the store; names are families)
  unknown a kind kept out of the store still reported, with name None (c44: Slime kept out; w02_bunny: the Bunny is never in it)
Events (every stretch, the same rule, fixed before c44 was run): a truth creature counts from the first picture it is in view
within 15 tiles, if within the next 1.5 s its place relative to me changes by more than 1.5 tiles (an approximation: my own
walking counts as its travel there). Truth tracks are linked by the nearest of the same kind within 6 tiles, gaps <= 1.2 s.
DEV (I tuned on these): w03 (runs/cam/w03), c38 (claude_38 113.5-222.5 s; reported on before, no longer unseen).
Sends no input."""
import json, os, sys, time
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
import approach, creatures, replay

TR = os.path.join(HERE, '..', 'knowledge', 'creatures', 'truth')
OUT = approach.RUNS
V = 'E:/Claude Play Games/videos/'
NEAR = 15.0
PAD = replay.HIT_PAD
STRETCH = {  # name: (source, t0, t1, truth, crop, kinds kept out of the store, held out?)
    'c44': (V + 'claude_44.mkv', 27.0, 79.0, 'c44.json', True, (), True),
    'c44_noslime': (V + 'claude_44.mkv', 27.0, 79.0, 'c44.json', True, ('Slime',), True),
    'c38': (V + 'claude_38.mkv', 113.5, 222.5, 'c38.json', True, (), False),
    'w03': ('runs/cam/w03', 0, 1e9, 'w03.json', False, (), False),
    'w02_bunny': ('runs/cam/w02', 0, 6, 'w02_bunny.json', False, ('Bunny',), False),
}
MARKS = dict(event=.9, false=1 / 20, side=.9, named=.8)


def _feet(shape):
    g = creatures.geom(shape); return g, g['feet'], g['tile']


def truth_events(T, shape, by_eye=None):
    """[(onset t, x, y, kind)]: by eye if given, else each truth creature's first in-view picture within NEAR if it then moves
    relative to me by > 1.5 tiles within 1.5 s (tracks linked by the nearest of the same kind within 6 tiles, gaps <= 1.2 s)."""
    if by_eye is not None: return [(e['t'], e['x'], e['y'], e['kind']) for e in by_eye]
    g, (fx, fy), tl = _feet(shape); ts = sorted(T); tracks = []
    for t in ts:
        for th in T[t]:
            name, x, y = th[:3]; part = len(th) > 3
            best = None
            for tr in tracks:
                lt, lx, ly, ln, _ = tr[-1]
                if ln == name and 0 < t - lt <= 1.2 and np.hypot(x - lx, y - ly) <= 6 * tl and (best is None or np.hypot(x - lx, y - ly) < best[0]):
                    best = (np.hypot(x - lx, y - ly), tr)
            (best[1] if best else tracks.append([]) or tracks[-1]).append((t, x, y, name, part))
    ev = []
    for tr in tracks:
        for i, (t, x, y, name, part) in enumerate(tr):
            if part or np.hypot((x - fx) / tl, (fy - y) / tl) > NEAR: continue
            later = [(t2, x2, y2) for t2, x2, y2, _, p2 in tr[i + 1:] if t2 - t <= 1.5]
            if any(np.hypot(x2 - x, y2 - y) / tl > 1.5 for _, x2, y2 in later): ev.append((t, x, y, name))
            break
    return ev


def score(name, sense='new'):
    src, t0, t1, tf, crop, out_of_store, held = STRETCH[name]
    D = json.load(open(os.path.join(TR, tf), encoding='utf8')); T = {round(float(k), 1): v for k, v in D['frames'].items()}
    if sense == 'new':
        S = approach.Approach(shapes=approach.Shapes(exclude=out_of_store), tag='test_' + name, save_unknown=False); feed = S.feed; known = {n for n, _, _ in S.shapes.items}
    else:
        st = creatures.Store(creatures.STORE, exclude=('Bunny',) + tuple(out_of_store)); f = creatures.Finder(store=st, save_unknown=False, tag='old_' + name)
        feed = lambda a, t: f.feed(a, t); S = f; known = {approach.family(n) for n in st.names()} - {creatures.NOTCREATURE}
    rows = {}; pics = {}; shape = None; walking = set()
    for t, a in replay.frames(src, t0, t1, .33, crop=crop):
        out = feed(a, t); k = round(t, 1); shape = a.shape
        if sense == 'new' and getattr(S, 'last_land', (0, 0)) != (0, 0): walking.add(k)
        if k in T: rows[k] = [dict(r, name=approach.family(r['name']) if r['name'] else None) for r in out]; pics[k] = a
    g, (fx, fy), tl = _feet(shape); pad = PAD * tl
    holds = lambda r, x, y: r['box'][0] - pad <= x <= r['box'][2] + pad and r['box'][1] - pad <= y <= r['box'][3] + pad
    n = len(rows); false = side_ok = side_n = nm_ok = nm_n = un_n = un_none = 0; worst = []; false_walk = 0
    for k, reps in rows.items():
        bad = 0
        for r in reps:
            if not any(holds(r, th[1], th[2]) for th in T[k]): false += 1; bad += 1; false_walk += k in walking
        for th in T[k]:
            kind, x, y = approach.family(th[0]), th[1], th[2]
            if len(th) > 3: continue
            dx = (x - fx) / tl
            if np.hypot(dx, (fy - y) / tl) > NEAR: continue
            for r in reps:
                if not holds(r, x, y): continue
                if abs(dx) >= 1: side_n += 1; side_ok += (r['dx'] > 0) == (dx > 0)
                if kind in known: nm_n += 1; nm_ok += r['name'] == kind; bad += r['name'] != kind
                else: un_n += 1; un_none += r['name'] is None
                break
        if bad: worst.append((bad, k))
    ev = truth_events(T, shape, D.get('events')); ev_ok = 0; ev_rows = []
    for (te, x, y, kind) in ev:
        hit = None
        for k in sorted(rows):
            if te - .05 <= k <= te + 1.05:
                tk = [th for th in T[k] if approach.family(th[0]) == approach.family(kind)]
                if not tk: continue
                th = min(tk, key=lambda th: np.hypot(th[1] - x, th[2] - y)); x, y = th[1], th[2]
                if any(holds(r, x, y) for r in rows[k]): hit = k; break
        ev_ok += hit is not None; ev_rows.append((te, kind, hit))
    ms = S.ms if sense == 'new' else f.ms
    res = dict(name=name, sense=sense, n=n, ev=len(ev), ev_ok=ev_ok, ev_rows=ev_rows, false=false, false_walk=false_walk,
               n_walk=len(walking & set(rows)), side_n=side_n, side_ok=side_ok, nm_n=nm_n, nm_ok=nm_ok, un_n=un_n, un_none=un_none,
               ms=float(np.median(ms)), ms90=float(np.percentile(ms, 90)), held=held)
    worst.sort(key=lambda w: -w[0])
    if sense == 'new': res['sheet'] = sheet(name, [(k, pics[k], T[k], rows[k]) for _, k in worst[:8]])
    return res


def sheet(name, items, z=1.5):
    if not items: return None
    ims = []
    for t, a, truth, reps in items:
        im = Image.fromarray(a).resize((int(a.shape[1] * z), int(a.shape[0] * z)), Image.NEAREST); d = ImageDraw.Draw(im)
        for th in truth:
            x, y = th[1] * z, th[2] * z; d.ellipse([x - 6, y - 6, x + 6, y + 6], outline=(255, 255, 0), width=2)
        for r in reps:
            b = [v * z for v in r['box']]; col = (60, 255, 60) if r['name'] else (255, 60, 60)
            d.rectangle(b, outline=col, width=2)
            d.text((b[0], b[3] + 1), f"{r['name'] or '?'} {r['side']} {r['speed']}{' C' if r['closing'] else ''}{'' if r['moving'] else ' still'}", fill=col)
        d.text((4, 4), f't={t:.1f}', fill=(0, 255, 255)); ims.append(im)
    W, H = ims[0].size; rows = (len(ims) + 1) // 2; S = Image.new('RGB', (2 * W, rows * H))
    for i, im in enumerate(ims): S.paste(im, ((i % 2) * W, (i // 2) * H))
    p = os.path.join(OUT, f'worst_{name}.jpg'); S.save(p, quality=88); return p


def line(r):
    f = lambda a, b: f'{a}/{b} {a / b:4.0%}' if b else f'{a}/{b}  -- '
    ok = lambda a, b, m: ('PASS' if b and a / b >= m else 'fail') if b else ' -- '
    fr = r['false'] / max(1, r['n'])
    return (f"{r['name']:11s} {r['sense']:3s} {r['n']:3d} pic | event {f(r['ev_ok'], r['ev']):11s} {ok(r['ev_ok'], r['ev'], MARKS['event'])} | "
            f"false {r['false']:3d} = {20 * fr:4.1f}/20 {'PASS' if fr <= MARKS['false'] else 'fail'} (walking {r['false_walk']}/{r['n_walk']}) | "
            f"side {f(r['side_ok'], r['side_n']):11s} {ok(r['side_ok'], r['side_n'], MARKS['side'])} | "
            f"named {f(r['nm_ok'], r['nm_n']):11s} {ok(r['nm_ok'], r['nm_n'], MARKS['named'])} | out-of-store as None {r['un_none']}/{r['un_n']} | "
            f"{r['ms']:.0f} ms (p90 {r['ms90']:.0f})")


def main(argv):
    names = argv or ['c44', 'c44_noslime', 'w03', 'c38', 'w02_bunny']
    for nm in names:
        for sense in ('old', 'new'):
            if sense == 'old' and nm == 'c44_noslime': continue
            r = score(nm, sense); print(line(r), flush=True)
            if sense == 'new': print('    events (onset, kind, first report):', ' '.join(f"{te:.1f}->{h if h is None else f'{h:.1f}'}" for te, _, h in r['ev_rows']), '| sheet', r.get('sheet'), flush=True)


if __name__ == '__main__':
    main(sys.argv[1:])
