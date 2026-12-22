"""core/harm_test.py   Scores harm.Reader (the reading "nearest harm") against the by-eye truth. Sends no input.

    harm_test.py            tuning moments only (the held-out set was scored ONCE, 22 Dec night: numbers in harm.py's header)
    harm_test.py --held     also the held-out moments (do not tune on them)

Truth: terraria/knowledge/creatures/truth/nearest_harm.json (178 moments of claude_67, player_10, player_11, player_12; by eye on
enlarged frames; split by film stretch before any reader was run). Each moment: the reader is fed every film frame of the 0.45 s
before it (the film's own rate, 15 or 30 a second), `use` from the film's key log as `swing`.
Marks: found = side right (contact: within 2.5 tiles) and distance within 1.5 tiles of the nearest enemy within 15 tiles, of the
moments that were lit (seen, faint or bar by eye); hits = the hit moments at -1 s that were lit; FA = a thing said on a moment with
no enemy within 15 tiles; ms = per call after the first two."""
import os, sys, json, time, bisect
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
import harm
VIDEOS = "E:/Claude Play Games/videos"
TRUTH = os.path.join(HERE, '..', 'knowledge', 'creatures', 'truth', 'nearest_harm.json')


def frames(film, ts, before=.45):
    import av
    c = av.open(os.path.join(VIDEOS, film + '.mkv')); st = c.streams.video[0]; out = {}
    for t in sorted(ts):
        c.seek(int(max(0, t - 2) / st.time_base), stream=st); buf = []
        for fr in c.decode(st):
            tt = float(fr.pts * st.time_base)
            if tt < t - before: continue
            buf.append((tt, fr.to_ndarray(format='rgb24')))
            if tt >= t - .017: break
        out[t] = buf
    c.close(); return out


def keys(film):
    L = [json.loads(l) for l in open(os.path.join(VIDEOS, film + '.jsonl'))]
    return [r['t'] for r in L], ['use' in r['keys'] for r in L]


def score(held=False):
    M = json.load(open(TRUTH))['moments']
    M = [m for m in M if (held and m['split'] == 'held') or m['split'] == 'tune']     # 'held2' is shapes_test.py's held-out set
    rows, ms = [], []
    for film in sorted({m['film'] for m in M}):
        kt, ku = keys(film); mm = [m for m in M if m['film'] == film]
        fr = frames(film, [m['t'] for m in mm])
        for m in mm:
            r = harm.Reader(); v = None
            for i, (t, f) in enumerate(fr[m['t']]):
                k = bisect.bisect_right(kt, t) - 1; t0 = time.perf_counter()
                v = r.feed(f, t, swing=bool(ku[k]) if k >= 0 else False)
                if i >= 2: ms.append((time.perf_counter() - t0) * 1000)
            got = None if v['side'] in ('none', 'unknown') else (v['dx'] - m['body'][0], v['dy'] - m['body'][1])
            n = m['nearest']
            if n is None: cls = 'dark' if m['dark'] else 'FA' if got else 'quiet'
            elif m['dark']: cls = 'dark'
            elif not got: cls = 'miss'
            else:
                d = (got[0] ** 2 + got[1] ** 2) ** .5
                side = d <= 2.5 if m['side'] == 'contact' else (got[0] > 0) == (n['dx'] > 0)
                cls = 'found' if side and abs(d - n['dist']) <= 1.5 else 'wrong-side' if not side else 'wrong-dist'
            rows.append((m, cls))
    for sp in (('tune', 'held') if held else ('tune',)):
        rs = [(m, c) for m, c in rows if m['split'] == sp]
        en = [c for m, c in rs if m['nearest'] and not m['dark']]; q = [c for m, c in rs if c in ('FA', 'quiet')]
        h = [c for m, c in rs if m['hit'] and m['note'].split()[1] == '-1' and m['nearest'] and not m['dark']]
        print(f"{sp}: found {en.count('found')}/{len(en)}, side right {en.count('found') + en.count('wrong-dist')}, miss {en.count('miss')}, "
              f"wrong side {en.count('wrong-side')}, false alarms {q.count('FA')}/{len(q)} quiet moments, hits found at -1 s "
              f"{h.count('found')}/{len(h)}")
    print(f"ms a call: median {np.median(ms):.1f}, p90 {np.percentile(ms, 90):.1f}")


if __name__ == '__main__':
    harm.selftest()
    score(held='--held' in sys.argv)
