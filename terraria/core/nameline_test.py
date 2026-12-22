"""core/nameline_test.py   scores nameline.py (the hover name line reader) on labelled pointer stops. Offline only: reads films,
saved sheets and pictures; sends nothing to the game; never opens player_04.

    nameline_test.py build      cut the labelled stops once into runs/nameline/fixture.pkl (decodes claude_65 / player_09 / _12;
                                a few minutes, 1 process)
    nameline_test.py learn      fill the store (knowledge/named/words.json) from the LEARNING side only, from scratch
    nameline_test.py [test]     the scores per source, learning side and held-out side apart (under 2 minutes)
    nameline_test.py teach      held-out names the store never learned: teach each ONE label from the learning side (if any) and
                                score again (printed apart)

SPLIT (fixed before any tuning, 22 Dec):
    learning: the flight's stops (claude_65, runs/names.jsonl) with wall time before 12:07:00, both as film frames and as sweep
              cells; knowledge/named/hover_labels.json
    held out: the flight's stops at or after 12:07:00 (night and day, film and cells); knowledge/named/eye_test.json; the three
              player sample sets (goblin_hover_p12, eye_hover_09, eye_hover_12)
SOURCES: 'film' = claude_65 frame at the stop (1280x720), 'cell' = the same stop's sweep sheet cell (runs/sweep_*.jpg, 2 px per
reference px, pointer at (80, 80)), 'text' = harvest's stored hover box (knowledge/named/text), 'player' = player film frames.
"""
import json, os, pickle, sys, time, glob, re
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
ROOT = os.path.normpath(os.path.join(HERE, '..'))
OUT = os.path.join(HERE, 'runs', 'nameline')
FIX = os.path.join(OUT, 'fixture.pkl')
SAMPLES = os.path.join(ROOT, 'knowledge', 'samples')
NAMED = os.path.join(ROOT, 'knowledge', 'named')
FILM0 = 1797911288.2316 + 0.1          # claude_65: film time = names.jsonl t - FILM0 (hover_names_c65_*.json 'by')
SPLIT_WALL = (12, 7, 0)                # local wall clock: stops before it learn, at or after it are held out
NAME_RE = re.compile(r'^(.+?):\s*(\d+)/(\d+)$')
CELL_S = 2 * 1456 / 1920.0             # sweep cell px per 1920-scale px (live.name_sweep: cut 320x90 ref px -> 640x180)


def _truth(entries):
    """[name, x, y, life, max] list -> (kind, name, life, max); kind in name / grave / other / empty."""
    if not entries: return 'empty', None, None, None
    e = entries[0]
    if str(e[0]).startswith('(tombstone)'): return 'grave', None, None, None
    return 'name', e[0], e[3], e[4]


def _cut(a, px, py, s):
    """the window round the pointer kept in the fixture: 8 px left .. 470 px right, 0 .. 80 px down at 1920 scale."""
    H, W = a.shape[:2]; x0, y0 = int(px - 8 * s), int(py)
    x1, y1 = int(px + 470 * s), int(py + 80 * s)
    c = np.zeros((y1 - y0, x1 - x0, 3), np.uint8)
    sx0, sy0, sx1, sy1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if sx1 > sx0 and sy1 > sy0: c[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0] = a[sy0:sy1, sx0:sx1, :3]
    return c, (px - x0, py - y0)


def build():
    import av
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    out = []
    # ---- the flight: names.jsonl stops, labels from hover_names_c65_*.json
    lab = {}
    for f in ('night', 'day'):
        d = json.load(open(os.path.join(SAMPLES, 'hover_names_c65_%s.json' % f), encoding='utf-8'))
        for k, v in d['frames'].items(): lab[round(float(k), 2)] = v
    L = [json.loads(l) for l in open(os.path.join(HERE, 'runs', 'names.jsonl'))]
    groups = []
    for i, l in enumerate(L):
        if not groups or l['sweep'] != groups[-1][-1]['sweep'] or l['t'] - L[i - 1]['t'] > 3: groups.append([])
        groups[-1].append(l)
    sheets = sorted(glob.glob(os.path.join(HERE, 'runs', 'sweep_1*.jpg')))
    assert len(sheets) == len(groups), (len(sheets), len(groups))
    split = None
    c = av.open('E:/Claude Play Games/videos/claude_65.mkv'); st = c.streams.video[0]
    for g, sp in zip(groups, sheets):
        sh = np.asarray(Image.open(sp).convert('RGB'))
        assert sh.shape[0] // 180 * 3 >= len(g) > sh.shape[0] // 180 * 3 - 3, sp
        times = []
        for i, l in enumerate(g):
            ft = round(l['t'] - FILM0, 2)
            key = next((k for k in (ft, round(ft - .01, 2), round(ft + .01, 2)) if k in lab), None)
            if key is None: continue
            lt = time.localtime(l['t']); side = 'learn' if (lt.tm_hour, lt.tm_min, lt.tm_sec) < SPLIT_WALL else 'held'
            kind, name, life, mx = _truth(lab[key])
            cell = sh[(i // 3) * 180:(i // 3) * 180 + 180, (i % 3) * 640:(i % 3) * 640 + 640].copy()
            cell[:, 638:] = cell[:, 636:638]; cell[178:] = cell[176:178]        # the sheet's cell frame is not the picture
            cut, p = _cut(cell, 80, 80, CELL_S)
            base = dict(stop='%.2f' % l['t'], side=side, kind=kind, name=name, life=life, max=mx)
            out.append(dict(base, src='cell', crop=cut, ptr=p, s=CELL_S, id='cell@%.2f' % l['t']))
            times.append((key, l, base, lab[key]))
        # film frames of this group: one seek, then decode forward. The film's frame times are wall-based with gaps and lag the
        # stop by up to one stop at times (learning lines showed the previous stop's line, pointer 2 tiles left): of the frames
        # within SYNC s of the stop, keep the one whose window looks most like the stop's own sweep cell (the same instant, grabbed
        # live). This syncs the two pictures of one instant; the reader is not involved.
        cells = {e['stop']: e['crop'] for e in out[-len(times):]}
        c.seek(int((times[0][0] - 2.5) / st.time_base), stream=st, backward=True); best = {}
        for fr in c.decode(st):
            if fr.pts is None: continue
            t = float(fr.pts * st.time_base)
            if t > times[-1][0] + SYNC: break
            near = [k for k in times if abs(t - k[0]) <= SYNC]
            if not near: continue
            a = fr.to_ndarray(format='rgb24'); s = a.shape[1] / 1920.0
            for key, l, base, ent in near:
                if ent: px, py = ent[0][1], ent[0][2]
                else: px, py = _flight_ptr(l, a.shape[1], a.shape[0])
                cut, p = _cut(a, px, py, s)
                d = _like(cut, s, cells[base['stop']], CELL_S)
                if base['stop'] not in best or d < best[base['stop']][0]:
                    best[base['stop']] = (d, dict(base, src='film', crop=cut, ptr=p, s=s, id='film@' + base['stop'], dt=round(t - key, 3)))
        for key, l, base, ent in times:
            if base['stop'] in best: out.append(best[base['stop']][1])
        print('flight group %s: %d stops' % (os.path.basename(sp), len(times)), flush=True)
    c.close()
    # ---- harvest's stored hover boxes: hover_labels (learning) and eye_test (held out)
    import harvest
    ms = harvest.by_id()
    for fn, side in (('hover_labels.json', 'learn'), ('eye_test.json', 'held')):
        for k, v in json.load(open(os.path.join(NAMED, fn), encoding='utf-8')).items():
            if v in ('-', '~'): continue
            m = ms[k]; a = harvest.text_picture(m); bx0, by0 = m['text_at']
            mm = NAME_RE.match(v)
            kind, name, life, mx = ('name', mm.group(1).strip(), int(mm.group(2)), int(mm.group(3))) if mm else ('other', None, None, None)
            cut, p = _cut(a, m['ptr'][0] - bx0, m['ptr'][1] - by0, m['scale'])
            out.append(dict(src='text', set=fn[:-5], side=side, kind=kind, name=name, life=life, max=mx, crop=cut, ptr=p, s=m['scale'],
                            id=k, text=v))
    # ---- the player's fights (held out)
    import dig
    for fn, film in (('goblin_hover_p12', 'player_12'), ('eye_hover_09', 'player_09'), ('eye_hover_12', 'player_12')):
        d = json.load(open(os.path.join(SAMPLES, fn + '.json'), encoding='utf-8'))
        want = {float(t): ('name', v) for t, v in d['frames'].items() if v}
        nc = d.get('not_creatures') or {}
        for t, v in (nc.get('items_at_pointer') or {}).items(): want[float(t)] = ('other', [v])
        rows = dig.keylog(film)
        for t in nc.get('no_text_name_at_false') or []: want[float(t)] = ('empty', None)
        pics = dig.grab(film, sorted(want))
        for t, a in pics.items():
            kind, v = want[t]; s = a.shape[1] / 1920.0
            if v: px, py = v[0][1], v[0][2]
            else: px, py = dig.pointer_px(rows, t, a.shape[1], a.shape[0])
            cut, p = _cut(a, px, py, s)
            e = dict(src='player', set=fn, side='held', kind=kind, name=None, life=None, max=None, crop=cut, ptr=p, s=s, id='%s@%.1f' % (film, t))
            if kind == 'name': e.update(name=v[0][0], life=v[0][3], max=v[0][4])
            out.append(e)
        print(fn, len(pics), flush=True)
    pickle.dump(out, open(FIX, 'wb'))
    from collections import Counter
    print('fixture:', len(out), Counter((e['src'], e['side'], e['kind']) for e in out))


SYNC = .35


def _like(a, sa, b, sb):
    """mean grey difference of two windows brought to half the 1920 scale (the pointer at the same place in both)."""
    from PIL import Image
    def norm(x, sx):
        g = Image.fromarray(x).convert('L'); f = .5 / sx
        return np.asarray(g.resize((max(1, int(g.width * f)), max(1, int(g.height * f))), Image.BOX), np.float32)
    A, B = norm(a, sa), norm(b, sb); h, w = min(A.shape[0], B.shape[0], 30), min(A.shape[1], B.shape[1], 160)
    return float(np.abs(A[:h, :w] - B[:h, :w]).mean())


def _flight_ptr(l, W, H):
    """an empty stop has no label x,y: the stop's place from live.name_sweep (units.ME/FEET/TILE in reference px)."""
    import units
    dx, dy = l['at']; k = W / 1456.0
    return (units.ME[0] + (dx + .5) * units.TILE) * k, (units.FEET - (dy + .5) * units.TILE) * k


def load():
    return pickle.load(open(FIX, 'rb'))


# ---------------------------------------------------------------- scoring
def source_of(e):
    if e['src'] in ('film', 'cell'): return 'flight_' + e['src']
    return e.get('set', e['src'])


def score(fix, store=None, side='held', say=print, fails=None):
    import nameline
    from collections import defaultdict
    known = set(nameline.Store(store).names()) if store is None or isinstance(store, str) else set(store.names())
    S = defaultdict(lambda: defaultdict(int)); ms = []
    for e in fix:
        if e['side'] != side: continue
        t0 = time.perf_counter(); r = nameline.read_crop(e['crop'], e['ptr'], e['s'], store=store); ms.append(time.perf_counter() - t0)
        c = S[source_of(e)]; k = e['kind']
        c['n'] += 1
        if k == 'empty':
            c['empty'] += 1; c['empty_ok'] += r is None or r.get('kind') == 'other'
            if r is not None and r.get('kind') != 'other' and fails is not None: fails.append(('read_on_empty', e, r))
        elif k in ('grave', 'other'):
            c[k] += 1; c[k + '_ok'] += r is None or r.get('name') is None
            if r is not None and r.get('name') is not None and fails is not None: fails.append((k + '_named', e, r))
        else:
            c['line'] += 1; c['detected'] += r is not None and r.get('kind') != 'other'
            if (r is None or r.get('kind') == 'other') and fails is not None: fails.append(('line_missed', e, r))
            got = r and r.get('name')
            if e['name'] in known:
                c['known'] += 1; c['known_ok'] += got == e['name']
                if got == e['name'] and e['life'] is not None and e['max'] is not None:
                    c['lm'] += 1; c['lm_ok'] += (r['life'], r['max']) == (e['life'], e['max'])
                    if (r['life'], r['max']) != (e['life'], e['max']) and fails is not None: fails.append(('life', e, r))
                elif got != e['name'] and r is not None and r.get('kind') == 'name' and fails is not None: fails.append(('known_missed', e, r))
            else:
                c['unknown'] += 1; c['unknown_ok'] += got is None
            if got is not None and got != e['name']:
                c['wrong'] += 1
                if fails is not None: fails.append(('WRONG', e, r))
        if got_name(r): c['named_reads'] += 1
    lines = []
    for src in sorted(S):
        c = S[src]
        part = ['%-17s n %4d' % (src, c['n'])]
        if c['line']: part.append('lines %d detected %d' % (c['line'], c['detected']))
        if c['known']: part.append('known %d right %d' % (c['known'], c['known_ok']))
        if c['unknown']: part.append('unknown %d not guessed %d' % (c['unknown'], c['unknown_ok']))
        part.append('WRONG %d of %d named reads' % (c['wrong'], c['named_reads']))
        if c['lm']: part.append('life+max exact %d/%d' % (c['lm_ok'], c['lm']))
        if c['empty']: part.append('empty %d quiet %d' % (c['empty'], c['empty_ok']))
        if c['grave']: part.append('grave %d not named %d' % (c['grave'], c['grave_ok']))
        if c['other']: part.append('other text %d not named %d' % (c['other'], c['other_ok']))
        lines.append(', '.join(part))
    ms = np.array(ms) * 1000
    lines.append('%s side: %d reads, median %.1f ms, 95th %.1f ms' % (side, len(ms), np.median(ms), np.percentile(ms, 95)))
    for l in lines: say(l)
    return S


def got_name(r): return bool(r and r.get('name'))


def save_fails(fails, n=2):
    """counts per kind of failure; n example crops of each (x2) under runs/nameline/fail_KIND_i.png."""
    from PIL import Image
    from collections import defaultdict
    os.makedirs(OUT, exist_ok=True); by = defaultdict(list)
    for why, e, r in fails: by[why].append((e, r))
    for why, v in sorted(by.items()):
        print('  %s: %d' % (why, len(v)))
        for i, (e, r) in enumerate(v[:n]):
            im = Image.fromarray(e['crop']); im = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
            p = os.path.join(OUT, 'fail_%s_%d.png' % (why, i)); im.save(p)
            print('    %s want %r %s/%s got %r -> %s' % (e['id'], e['name'] or e['kind'], e['life'], e['max'],
                  r and {k: r.get(k) for k in ('kind', 'why', 'name', 'life', 'max', 'dist', 'tail', 'glyph')}, p))


def main(argv):
    cmd = argv[1] if len(argv) > 1 else 'test'
    if cmd == 'build': return build()
    import nameline
    if cmd == 'learn': return nameline.learn_store(load())
    fix = load(); t0 = time.time()
    if cmd in ('test', 'teach'):
        st = nameline.Store()
        if cmd == 'teach':
            st = nameline.teach_unseen(fix, st)
        print('store: %d labels, %d names' % (len(st.items), len(st.names())))
        print('--- learning side (tuned on)'); score(fix, st, 'learn')
        print('--- HELD OUT'); f = []; score(fix, st, 'held', fails=f); save_fails(f)
        print('test took %.0f s' % (time.time() - t0))


if __name__ == '__main__':
    main(sys.argv)
