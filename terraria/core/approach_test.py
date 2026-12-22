"""core/approach_test.py   approach.py against the pass marks (fixed 22 Dec before results; not moved), old finder (creatures.py) beside it.

    approach_test.py            every stretch, one table (old and new), worst pictures runs/approach/worst_*.jpg
    approach_test.py c44        one stretch only (c44 | c38 | w03 | w02_bunny | h39 h63 h54 h54c h14 | g65n g65d)
    approach_test.py held       the held-out g sets once, new sense only, with the D marks (22 Dec late); seen sets apart: `seen`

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


ANSWERS_ONLY = os.environ.get('ANSWERS_ONLY', '1') == '1'   # new sense starts with no silhouettes: names come from asks
ASK_S = .3        # s of pointer time per ask (the pointer moves to the candidate, the game prints the name): an assumption
ORACLE_GATE = .4  # s: an ask is answered from the truth picture nearest its time within this; else it stays unanswered
BODY = {  # stretch: (key log film, its time minus the stretch's time); w02/w03: the crops' first file time minus claude_64 'begin'
    'c44': ('claude_44', 0.0), 'c44_noslime': ('claude_44', 0.0), 'c38': ('claude_38', 0.0),
    'w03': ('claude_64', 469.07), 'w02_bunny': ('claude_64', 274.15),
    'h39': ('claude_39', 0.0), 'h63': ('claude_63', 0.0), 'h54': ('claude_54', 0.0), 'h54c': ('claude_54', 0.0), 'h14': ('claude_14', 0.0),
    'g65n': ('claude_65', 0.0), 'g65d': ('claude_65', 0.0)}
HELD = {  # labelled by eye 22 Dec evening BEFORE any sense ran on these films. The h sets were held out for the ask rework and are
          # SEEN since (22 Dec late: tuning data for the reach rules); the g sets are the new held-out (labelled 22 Dec late before any
          # run, never tuned on): g65n the night swarm at the beach base, 850-940 s (20 events by eye, many reach me while I swing),
          # g65d the day forest walk with falling leaves, 452-478 s (no creature)
    'h39': ('day', False), 'h63': ('day', False), 'h54': ('night', True), 'h54c': ('night', False), 'h14': ('night', False),
    'g65n': ('night', True), 'g65d': ('day', True)}
for _h in HELD:
    _D = json.load(open(os.path.join(TR, _h + '.json'), encoding='utf8'))
    STRETCH[_h] = (_D['source'], _D['t0'], _D['t1'], _h + '.json', True, (), _h.startswith('g'))


def truth_at(T, k, tl):
    """labelled creatures at time k: the labelled picture itself, else each creature linked between the labelled pictures before
    and after (same kind, nearest within 6 tiles, gap <= 1.2 s: the truth_events rule) at its place moved on in a straight line."""
    if k in T: return T[k]
    a = max([x for x in T if x < k], default=None); b = min([x for x in T if x > k], default=None)
    if a is None or b is None or b - a > 1.2: return T.get(a, []) if a is not None and k - a <= ORACLE_GATE else []
    out = []; f = (k - a) / (b - a)
    for th in T[a]:
        nb = [u for u in T[b] if approach.family(u[0]) == approach.family(th[0]) and np.hypot(u[1] - th[1], u[2] - th[2]) <= 6 * tl]
        if not nb: out.append(th); continue
        u = min(nb, key=lambda u: np.hypot(u[1] - th[1], u[2] - th[2]))
        out.append([th[0], th[1] + f * (u[1] - th[1]), th[2] + f * (u[2] - th[2])] + th[3:])
    return out


def oracle(T, k, ask, tl):
    """OFFLINE STAND-IN FOR THE GAME (an assumption to prove live): the pointer at the ask's point names the labelled creature
    whose middle is within the asked box (padded by PAD tiles) at the ask's time (truth_at); nothing there -> None.
    Unlabelled stretches of a film (no labelled picture within 1.2 s) leave the ask unanswered."""
    a = max([x for x in T if x <= k], default=None); b = min([x for x in T if x >= k], default=None)
    if (a is None or k - a > 1.2) and (b is None or b - k > ORACLE_GATE): return 'unanswered'
    bx = ask['box']; pad = PAD * tl
    hit = [th for th in truth_at(T, k, tl) if bx[0] - pad <= th[1] <= bx[2] + pad and bx[1] - pad <= th[2] <= bx[3] + pad]
    if not hit: return None
    return min(hit, key=lambda th: np.hypot(th[1] - ask['point'][0], th[2] - ask['point'][1]))[0]


def score(name, sense='new'):
    """sense: 'new' (asks + body), 'old' (approach.py as it was before 22 Dec evening: ask off, no body), 'finder' (creatures.py)."""
    src, t0, t1, tf, crop, out_of_store, held = STRETCH[name]
    src = src if os.path.isabs(src) or ':' in src else os.path.join(HERE, src)
    D = json.load(open(os.path.join(TR, tf), encoding='utf8')); T = {round(float(k), 1): v for k, v in D['frames'].items()}
    B = None
    if sense == 'finder':
        st = creatures.Store(creatures.STORE, exclude=('Bunny',) + tuple(out_of_store)); f = creatures.Finder(store=st, save_unknown=False, tag='old_' + name)
        feed = lambda a, t: f.feed(a, t); S = f; known = {approach.family(n) for n in st.names()} - {creatures.NOTCREATURE}
    else:
        lab = approach.Shapes(exclude=out_of_store)              # the labelled store (also sets MATCH from its leave-one-out)
        if sense == 'new' and ANSWERS_ONLY: lab = approach.Shapes(path='-none-')   # new: only the game's answers of this stretch
        S = approach.Approach(shapes=lab, tag='test_' + name, save_unknown=False, ask=sense == 'new')
        known = {n for n, _, _ in S.shapes.items}
        if sense == 'new':
            B = approach.Body.from_film(BODY[name][0], BODY[name][1]); feed = lambda a, t: S.feed(a, t, B.at(t))
        else: feed = S.feed
    rows = {}; props = {}; pics = {}; shape = None; walking = set(); place = {}; asks = []; pending = []; t_moved = None; confirmed_at = {}
    for t, a in replay.frames(src, t0, t1, .33, crop=crop):
        shape = a.shape; tl = creatures.geom(shape)['tile']
        for ask in pending:                                  # answered before this picture: >= .33 s after the ask >= ASK_S
            ans = oracle(T, ask['t'], ask, tl); ask['answer'] = ans
            if ans != 'unanswered':
                S.confirm(ask['id'], ans)
                if ans: confirmed_at.setdefault(approach.family(ans), ask['t'])
        pending = []
        out = feed(a, t); k = round(t, 1)
        bd = B.at(t) if B else None
        moving = getattr(S, 'last_land', (0, 0)) != (0, 0) or bool(bd and (bd['move'] or bd['use']))
        if t_moved is None or moving: t_moved = t
        if moving: walking.add(k)
        place[k] = 'walk' if moving else ('still2' if t - t_moved >= 60 else 'still1')
        if sense == 'new':
            for ask in S.asks: ask['k'] = k; ask['place'] = place[k]; asks.append(ask); pending.append(ask)
        if k in T:
            fam = lambda r: dict(r, name=approach.family(r['name']) if r['name'] else None)
            rows[k] = [fam(r) for r in out]; props[k] = [fam(r) for r in (S.proposed if sense == 'new' else out)]; pics[k] = a
    g, (fx, fy), tl = _feet(shape); pad = PAD * tl
    holds = lambda r, x, y: r['box'][0] - pad <= x <= r['box'][2] + pad and r['box'][1] - pad <= y <= r['box'][3] + pad
    n = len(rows); false = side_ok = side_n = nm_ok = nm_n = un_n = un_none = 0; worst = []; false_walk = 0; false_cre = 0
    first = {}
    for k, reps in rows.items():
        bad = 0
        for r in reps:
            if not any(holds(r, th[1], th[2]) for th in T[k]):
                false += 1; bad += 1; false_walk += k in walking; false_cre += r.get('state', 'creature') == 'creature' and r['name'] is not None
        for r in props[k]:
            hit = [th for th in T[k] if holds(r, th[1], th[2])]
            if hit and r['id'] not in first: first[r['id']] = (k, approach.family(hit[0][0]))
        for th in T[k]:
            kind, x, y = approach.family(th[0]), th[1], th[2]
            if len(th) > 3: continue
            dx = (x - fx) / tl
            if np.hypot(dx, (fy - y) / tl) > NEAR: continue
            for r in props[k]:
                if not holds(r, x, y): continue
                if abs(dx) >= 1: side_n += 1; side_ok += (r['dx'] > 0) == (dx > 0)
                break
            for r in reps:
                if not holds(r, x, y): continue
                if r['name'] is None: un_n += kind not in known; un_none += kind not in known; break
                if kind in known or kind in confirmed_at: nm_n += 1; nm_ok += r['name'] == kind; bad += r['name'] != kind
                else: un_n += 1
                break
        if bad: worst.append((bad, k))
    ev = truth_events(T, shape, D.get('events')); ev_ok = 0; ev_rows = []
    for (te, x, y, kind) in ev:
        hit = None
        for k in sorted(props):
            if te - .05 <= k <= te + 1.05:
                tk = [th for th in T[k] if approach.family(th[0]) == approach.family(kind)]
                if not tk: continue
                th = min(tk, key=lambda th: np.hypot(th[1] - x, th[2] - y)); x, y = th[1], th[2]
                if any(holds(r, x, y) for r in props[k]): hit = k; break
        ev_ok += hit is not None; ev_rows.append((te, kind, hit))
    asked = {a['id'] for a in asks}
    again = [(tid, k, kind) for tid, (k, kind) in first.items() if kind in known or (kind in confirmed_at and confirmed_at[kind] < k - .05)]
    again_ok = sum(tid not in asked for tid, _, _ in again)
    pl = {p: sum(1 for k in rows if place[k] == p) for p in ('walk', 'still1', 'still2')}
    waste = {p: sum(1 for a in asks if a.get('answer', 'x') is None and a['place'] == p) for p in pl}
    curve = {}
    for a in asks:
        if a.get('answer', 'x') is None: b = int((a['t'] - t0) // 30) * 30; curve[b] = curve.get(b, 0) + 1
    ms = S.ms if sense != 'finder' else f.ms
    res = dict(name=name, sense=sense, n=n, ev=len(ev), ev_ok=ev_ok, ev_rows=ev_rows, false=false, false_walk=false_walk,
               n_walk=len(walking & set(rows)), side_n=side_n, side_ok=side_ok, nm_n=nm_n, nm_ok=nm_ok, un_n=un_n, un_none=un_none,
               ms=float(np.median(ms)), ms90=float(np.percentile(ms, 90)), ms_all=list(ms), held=held, false_cre=false_cre, asks=len(asks),
               answered=sum(1 for a in asks if a.get('answer', 'unanswered') != 'unanswered'), named_asks=sum(1 for a in asks if a.get('answer') not in (None, 'unanswered')),
               waste=waste, pl=pl, curve=curve, again=len(again), again_ok=again_ok, asks_list=asks)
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


def line2(r):
    """the ask columns (new only)."""
    w, p = r['waste'], r['pl']; per = lambda a, b: f'{20 * a / b:4.1f}/20' if b else '  -- '
    return (f"    asks {r['asks']} (answered {r['answered']}, named {r['named_asks']}, pointer time {r['asks'] * ASK_S:.1f} s) | wasted: walking "
            f"{w['walk']}/{p['walk']} pic = {per(w['walk'], p['walk'])}, still <60 s {w['still1']}/{p['still1']} = {per(w['still1'], p['still1'])}, "
            f"still >=60 s {w['still2']}/{p['still2']} = {per(w['still2'], p['still2'])} | curve (30 s bins) {dict(sorted(r['curve'].items()))} | "
            f"false creatures {r['false_cre']} = {per(r['false_cre'], r['n'])} | met again named without ask {r['again_ok']}/{r['again']}")


MARKS_D = dict(event=.9, false_cre=1 / 20, waste_walk=3 / 20, waste_still2=1 / 20, side=.9, ms=60.0)   # fixed 22 Dec late, before
                                                                                                       # the g sets were run
SEEN = ['h39', 'h63', 'h54', 'h54c', 'h14', 'w03', 'c38', 'c44']


def marks_d(names):
    """the D marks over a group of stretches (summed): events within 1 s, false creatures after confirmation, wasted asks moving and
    after a minute in place, side, median cost a picture."""
    R = [score(nm, 'new') for nm in names]; S = lambda k: sum(r[k] for r in R)
    for r in R:
        print(line(r)); print(line2(r))
        print('    events (onset, kind, first proposal):', ' '.join(f"{te:.1f}->{h if h is None else f'{h:.1f}'}" for te, _, h in r['ev_rows']), '| sheet', r.get('sheet'), flush=True)
    ev, evn, n = S('ev_ok'), S('ev'), S('n'); fc = S('false_cre')
    ww = sum(r['waste']['walk'] for r in R); pw = sum(r['pl']['walk'] for r in R); ws = sum(r['waste']['still2'] for r in R); ps = sum(r['pl']['still2'] for r in R)
    so, sn = S('side_ok'), S('side_n'); ms = float(np.median(np.concatenate([np.asarray(r['ms_all']) for r in R])))
    chk = lambda ok: 'PASS' if ok else 'FAIL'
    print(f"D marks over {'+'.join(names)} ({n} pictures):")
    print(f"  events proposed within 1 s  {ev}/{evn} = {ev / max(evn, 1):.0%}  {chk(evn and ev / evn >= MARKS_D['event'])}")
    print(f"  false creatures             {fc} = {20 * fc / max(n, 1):.2f}/20  {chk(fc / max(n, 1) <= MARKS_D['false_cre'])}")
    print(f"  wasted asks moving          {ww}/{pw} pic = {20 * ww / max(pw, 1):.2f}/20  {chk(ww / max(pw, 1) <= MARKS_D['waste_walk'])}")
    print(f"  wasted asks still >= 60 s   {ws}/{ps} pic = " + (f"{20 * ws / ps:.2f}/20  {chk(ws / ps <= MARKS_D['waste_still2'])}" if ps else '-- (no such pictures)'))
    print(f"  side right                  {so}/{sn} = {so / max(sn, 1):.0%}  {chk(sn and so / sn >= MARKS_D['side'])}")
    print(f"  median cost a picture       {ms:.0f} ms (512 x 192 crop cut from the 1280 x 720 film)  {chk(ms <= MARKS_D['ms'])}")
    return R


def main(argv):
    if argv[:1] == ['held']: return marks_d(['g65n', 'g65d'])
    if argv[:1] == ['seen']: return marks_d(SEEN)
    names = argv or ['c44', 'c44_noslime', 'w03', 'c38', 'w02_bunny']
    for nm in names:
        for sense in ('old', 'new'):
            r = score(nm, sense); print(line(r), flush=True)
            if sense == 'new':
                print(line2(r), flush=True)
                print('    events (onset, kind, first proposal):', ' '.join(f"{te:.1f}->{h if h is None else f'{h:.1f}'}" for te, _, h in r['ev_rows']), '| sheet', r.get('sheet'), flush=True)
                json.dump({k: v for k, v in r.items() if k != 'asks_list'} | {'asks': [dict(a, k=a['k']) for a in r['asks_list']]},
                          open(os.path.join(OUT, f'result_{nm}.json'), 'w'), indent=0, default=str)


if __name__ == '__main__':
    main(sys.argv[1:])
