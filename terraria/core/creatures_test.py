"""core/creatures_test.py   The held-out evaluation of creatures.py against the pass marks set before any result was seen. Sends no input.

    creatures_test.py          runs every check below through replay.run and prints ONE table (about 3-4 minutes, one process)

Pass marks (set by the user, 22 Dec, before results; not moved):
  found      a creature within 12 tiles, plainly visible, is found in >= 9 of 10 frames
  false      <= 1 false creature per 20 frames
  named      a known kind is named right in >= 8 of 10 finds
  unknown    a kind held out of the store (the Bunny) still gives a candidate with name None

Material (truth by my eye, knowledge/creatures/truth/, labelled before the finder ran on it, except as said):
  HELD-OUT  c38          claude_38.mkv 113.5-222.5 s (20 Dec, another day, forest, blue/green present slimes), cut to the kill
                         camera's crop; 48 labelled frames. Store: w01 + w02 (>= 6.5 s) of 22 Dec + one label per new kind from w03 16-22.6 s
  HELD-OUT  w02_bunny    w02 0-6 s (the Bunny, a kind never put in the store) and a slime; 19 frames
  DEV       w03          w03 whole (84 frames): I tuned on it after its first run (CHANGE, SPECK, GROUP, the text mask, holds),
                         so it is NOT a held-out score. Store w01 + w02 only (store_w01w02.json)
  DEV       w03_1label   w03 outside 16-22.6 s with one label per new kind (leaf slime, Green Slime) taken from that block
  NIGHT     looks        runs/20261221_2*_look.png: single whole screens minutes apart; no truth (not labelled)
"""
import glob, json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
import creatures, replay

KN = os.path.join(HERE, '..', 'knowledge', 'creatures')
TR = os.path.join(KN, 'truth')
FILM38 = 'E:/Claude Play Games/videos/claude_38.mkv'
MARKS = dict(found=.9, false=1 / 20, named=.8)


def one(name, source, t0, t1, truth, store, crop=False, hold_out=('Bunny',)):
    s = replay.run('creatures', source, t0, t1, os.path.join(TR, truth),
                   dict(no_save=True, hold_out=hold_out, store=store, crop=crop, tag='test_' + name), quiet=True,
                   sheet_out=os.path.join(replay.OUT, f'worst_test_{name}.jpg'))
    s['name'] = name; return s


def night(store):
    """single whole screens: no earlier picture, so only the expect search can say anything (expect: the store's names)."""
    st = creatures.Store(store); n = c = 0; ms = []
    from PIL import Image
    for f in sorted(glob.glob(os.path.join(HERE, 'runs', '20261221_2*_look.png'))):
        a = np.asarray(Image.open(f).convert('RGB')); t = time.perf_counter()
        r = creatures.find(a, expect=[x for x in st.names() if x != creatures.NOTCREATURE], store=st, save_unknown=False)
        ms.append((time.perf_counter() - t) * 1000); n += 1; c += len(r)
    return n, c, (float(np.median(ms)) if ms else 0)


def row(s):
    f = s['found'] / max(1, s['near']); fa = s['false'] / max(1, s['n']); nm = s['named_ok'] / max(1, s['named_n'])
    ok = lambda b: 'PASS' if b else 'fail'
    return (f"{s['name']:12s} {s['n']:4d} fr | found {s['found']:3d}/{s['near']:<3d} {f:4.0%} {ok(f >= MARKS['found'])} | "
            f"false {s['false']:3d} = {fa:4.2f}/fr {ok(fa <= MARKS['false'])} | named {s['named_ok']:2d}/{s['named_n']:<2d} "
            f"{nm:4.0%} {ok(nm >= MARKS['named'])} | unknown kind found as None {s['heldout_none']}/{s['heldout_n']} | "
            f"{s['ms_median']:.0f} ms")


def main():
    final = creatures.STORE; base = os.path.join(KN, 'store_w01w02.json')
    rows = [one('c38', FILM38, 113.5, 222.5, 'c38.json', final, crop=True),
            one('w02_bunny', 'runs/cam/w02', 0, 6, 'w02_bunny.json', final),
            one('w03(dev)', 'runs/cam/w03', 0, 1e9, 'w03.json', base),
            one('w03_1label', 'runs/cam/w03', 0, 1e9, 'w03_after_block.json', final)]
    n, c, ms = night(final)
    print(f"pass marks: found >= {MARKS['found']:.0%}, false <= {MARKS['false']:.2f} a frame, named >= {MARKS['named']:.0%}, "
          f"held-out kind -> None")
    for s in rows: print(row(s))
    print(f"night/underground looks: {n} single pictures, {c} candidates (no earlier picture: motion cannot work; the expect search "
          f"knows only day slimes); not scored, no truth; {ms:.0f} ms a whole screen")
    print('worst moments:', ', '.join(s['sheet'] or '-' for s in rows))


if __name__ == '__main__':
    main()
