"""core/gametext_test.py   Does gametext read what the game wrote? Real frames only (runs/cam/w02, w03; one full look; film 64;
the pickup truth of 22 Dec in runs/gametext/truth: c65 night, player_08, player_12, live stills).

    ../../.venv/Scripts/python.exe -X utf8 gametext_test.py            pickups, damage, hover, unread, ms (about 1 min)
    ../../.venv/Scripts/python.exe -X utf8 gametext_test.py --film     also the 720p film claude_64.mkv 250-330 s (no truth: a sheet)

Two stores are tested for each window:
    seen      the store learned from ALL labels (labels were made on these same frames: an upper bound, not proof)
    held out  a store rebuilt from the labels of OTHER pictures only (w02 is read with what was learned on w03 + the full
              look, and the reverse): this is the honest number for a window never labelled.
Truth (read by eye by the pilot, see the task of 22 Dec): popups and the counts they show; times are tenths of seconds.
Coins: in w03 the popup reads '2 Copper' at 35.0 s and '38 Copper' at 37.0 s in the SAME popup, so a coin popup shows the sum
picked up during its life (not a running total of the purse): '2 -> 38' is +36. w02's 26, 33, 52 are three popups 10-20 s apart.
Sheets: runs/gametext/test_damage_<w>.png, test_unread.png, test_film.png.
"""
import json, os, sys, time
import numpy as np
from PIL import Image, ImageDraw
import gametext as gt

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'runs', 'gametext')
CAM = os.path.join(HERE, 'runs', 'cam')
REGION = (0, 0, 512, 125)        # crops: my body's middle is y 128; popups and numbers over me are above y 125
FULL = os.path.join(HERE, 'runs', '20261222_085005_look.png')
FILM = 'E:/Claude Play Games/videos/claude_64.mkv'

TRUTH = {   # (item, gained, from s, to s)
    'w02': [('Gel', 2, 25.1, 27.4), ('Copper Coin', 26, 25.1, 27.4), ('Gel', 2, 35.4, 37.7), ('Copper Coin', 33, 35.4, 37.7),
            ('Gel', 1, 56.2, 58.5), ('Copper Coin', 52, 56.2, 58.5)],
    'w03': [('Gel', 1, 35.0, 36.9), ('Copper Coin', 2, 35.0, 36.9), ('Gel', 2, 37.0, 38.7), ('Copper Coin', 36, 37.0, 38.7)],
}
HELD_AFTER = {'w02': 45.0, 'w03': 0.0}   # held out: w03 whole (store: w02 + full look); w02 after 45 s (store: w02 before 45 s
                                         # + w03): w03 alone has too few labels (22 glyphs) to read w02, so it is not shown
SLACK = 0.7     # s: an event counts for a truth popup seen from `from - SLACK` to `to + SLACK`


def store_without(prefix, after=0.0):
    """a store rebuilt in memory without the labels made on window `prefix` at or after `after` s."""
    full = gt._load()
    st = {'glyphs': [], 'lines': [], 'space': None, 'gapstat': {'space': [], 'none': []}, 'labels': {}}
    for uid, text in full['labels'].items():
        with open(os.path.join(gt.UNKNOWN, uid + '.json')) as f: tag = json.load(f)['tag']
        if prefix and tag.startswith(prefix) and int(tag.split('/')[1][:5]) / 10.0 >= after: continue
        gt.label(uid, text, st)
    return st


def frames(w):
    fs = sorted(f for f in os.listdir(os.path.join(CAM, w)) if f.endswith('.jpg'))
    return [(int(f[:5]) / 10.0, os.path.join(CAM, w, f)) for f in fs]


def run_window(w, store):
    r = gt.Reader(save_unknown=False, store=store)
    ev = gt.Events(r, region=REGION, tag=w)
    out, unread, pics = [], [], {}
    for t, p in frames(w):
        a = np.asarray(Image.open(p).convert('RGB'))
        pics[t] = a
        e = ev.feed(a, t)
        out += e
        # what stayed unread in the region (for the sheet): lines read as None
        for ln in gt.lines(a[REGION[1]:REGION[3], REGION[0]:REGION[2]]):
            if r.read(ln) is None: unread.append((t, ln.box))
    return out, unread, pics, ev.ms


def score(w, events, after=0.0):
    truth = [x for x in TRUTH[w] if x[2] >= after]; got = [0] * len(truth); false = []
    for e in events:
        if e['kind'] != 'pickup' or e['t'] < after - SLACK: continue
        best = None
        for i, (item, n, t0, t1) in enumerate(truth):
            if e['item'] == item and t0 - SLACK <= e['t'] <= t1 + SLACK: best = i
        if best is None: false.append(e)
        else: got[best] += e['count']
    hits = sum(1 for g, tr in zip(got, truth) if g == tr[1])
    rows = ['%-11s %3d at %5.1f-%5.1f s: found %3d %s' % (it, n, t0, t1, g, 'HIT' if g == n else ('MISS' if g == 0 else 'WRONG COUNT'))
            for g, (it, n, t0, t1) in zip(got, truth)]
    return hits, len(truth), false, rows


def sheet(items, path, cols=5, cw=150):
    if not items: return
    rh = max(i.height for _, i in items) + 14
    s = Image.new('RGB', (cols * cw, ((len(items) + cols - 1) // cols) * rh), (40, 40, 40)); d = ImageDraw.Draw(s)
    for k, (t, i) in enumerate(items):
        x, y = (k % cols) * cw, (k // cols) * rh
        d.text((x + 2, y), t, fill=(255, 255, 0)); s.paste(i.crop((0, 0, min(i.width, cw - 4), i.height)), (x, y + 12))
    s.save(path)


def crop2(a, box, p=3):
    x0, y0, x1, y1 = box; c = a[max(0, y0 - p):y1 + p, max(0, x0 - p):x1 + p]
    return Image.fromarray(np.ascontiguousarray(c)).resize((c.shape[1] * 2, c.shape[0] * 2), Image.NEAREST)


def main(film=False):
    os.makedirs(OUT, exist_ok=True)
    print('PICKUPS (truth from the pilot\'s eye; seen = store has labels from these frames, held out = it has not)')
    allms = []; unread_items = []
    for w in ('w02', 'w03'):
        cut = HELD_AFTER[w]
        for mode, st in (('seen', gt._load()), ('held out', store_without(w + '/', cut))):
            evs, unread, pics, ms = run_window(w, st)
            allms += ms
            after = 0.0 if mode == 'seen' else cut
            if mode != 'seen' and cut: mode = 'held>%gs' % cut
            hits, n, false, rows = score(w, evs, after)
            evs = [e for e in evs if e['t'] >= after]; unread = [u for u in unread if u[0] >= after]
            dealt = [e for e in evs if e['kind'] == 'damage_dealt']; taken = [e for e in evs if e['kind'] == 'damage_taken']
            print('%s %-8s pickups %d/%d hit, %d false | dealt %d taken %d | unread lines %d | store %d glyphs' %
                  (w, mode, hits, n, len(false), len(dealt), len(taken), len(unread), len(st['glyphs'])))
            for r in rows: print('    ' + r)
            for e in false: print('    FALSE %.1f s %s +%d (%r)' % (e['t'], e['item'], e['count'], e['text']))
            if mode != 'seen':
                items = [('%.1f d %d' % (e['t'], e['value']), crop2(pics[e['t']], e['box'])) for e in dealt[:10]]
                items += [('%.1f t %d' % (e['t'], e['value']), crop2(pics[e['t']], e['box'])) for e in taken[:10]]
                sheet(items, os.path.join(OUT, 'test_damage_%s.png' % w))
                print('    damage values dealt:', [e['value'] for e in dealt], 'taken:', [e['value'] for e in taken])
                unread_items += [('%s %.1f' % (w, t), crop2(pics[t], b)) for t, b in unread[:20]]
    sheet(unread_items, os.path.join(OUT, 'test_unread.png'), cols=4, cw=200)

    print('\nFULL PICTURE 1920x1080 (%s; not labelled: the hover line joins the pointer and the bunny)' % os.path.basename(FULL))
    a = np.asarray(Image.open(FULL).convert('RGB')); r = gt.Reader(save_unknown=False)
    t0 = time.perf_counter(); L = gt.lines(a); t_full = (time.perf_counter() - t0) * 1000
    for ln in L:
        txt = r.read(ln)
        if txt not in (None, '~') and len(ln.glyphs) > 2: print('    %-28r at %s %s' % (txt, ln.box[:2], ln.colour))
    hover = [ln for ln in L if 1100 < ln.box[2] and ln.box[0] < 1260 and 530 <= ln.box[1] <= 575 and ln.colour == 'white']
    print('    hover line found by lines():', [(ln.box, len(ln.glyphs), ln.text) for ln in hover])
    ev = gt.Events(r)
    for i in range(5): e = ev.feed(a, i, pointer=(1132, 535))       # pointer tip read by eye from the picture
    print('    Events with the pointer at (1132, 535): first call', ev.ms[0] and '', [x for x in e])

    print('\nUNREAD: %d lines saved under runs/gametext/unknown and not labelled; sheet test_unread.png' %
          len([f for f in os.listdir(gt.UNKNOWN) if f.endswith('.json') and f[:-5] not in gt._load()['labels']]))
    print('\nMS PER PICTURE: crop 512x192 (Events) median %.0f, p90 %.0f | full 1920x1080: lines() on all %.0f, '
          'Events (popup region 512x125 + hover 440x60) median %.0f' % (np.median(allms), np.percentile(allms, 90), t_full, np.median(ev.ms)))

    print('\nCLAUDE_65 NIGHT (held out: labels only from film 1190-1231 s)')
    ok, rows = c65()
    for r in rows: print('    ' + r)
    print('    ' + ('PASS' if ok else 'FAIL') + ' (no fragment or false pickup)')

    print('\nPICKUP TRUTH (runs/gametext/truth/truth.json, 200 lines by eye; split by film before tuning: tuned = c65 1190-1230 s,')
    print('player_08, stills to 21 Dec; held = c65 1232-1272 s, player_12, stills of 22 Dec). Marks on held, per source:')
    print('found >= 9/10, wrong item 0, wrong count <= 1 in 20, false 0, no popup counted twice)')
    truth_check()

    print('\nCLAUDE_66 TUNING FILM (every frame round its nine kills, the loop\'s crop; runs/gametext/c66_rate.py; 22 Dec night:')
    print('11 of 19 lines read at least once before the upgrade, 14 after; marks: >= 14, no wrong item or count)')
    ok, rows = c66()
    for r in rows: print('    ' + r)
    print('    ' + ('PASS' if ok else 'FAIL'))

    print('\nLIVE CROP RING 20261222_213621 (the kill hook\'s own 1080 crops; by eye: no pickup line in 00111, a tail \'1 Copper\' cut')
    print('by the crop\'s edge in 00315, \'55 Copper\' + \'Present\' in 00166, \'Fallen Star\' in 00339)')
    ok, rows = ring_check()
    for r in rows: print('    ' + r)
    print('    ' + ('PASS' if ok else 'FAIL'))

    print('\nWITHOUT THE GAME FILES (a fresh clone: gamefiles.py build not run)')
    ok, rows = missing_files_check()
    for r in rows: print('    ' + r)
    print('    ' + ('PASS' if ok else 'FAIL'))

    if film: film_check()


def c66():
    """the per-line read rate on claude_66 (frames cached by runs/gametext/c66_frames.py; skipped when the cache is not there)"""
    import io, contextlib
    if not os.path.exists(os.path.join(OUT, 'c66', 'frames.npz')): return True, ['frame cache missing: run runs/gametext/c66_frames.py (skipped)']
    sys.path.insert(0, OUT); import c66_rate
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): c66_rate.main('test')
    last = buf.getvalue().strip().splitlines()[-1]
    import re
    n = int(re.search(r'at least once (\d+) of', last).group(1)); bad = [int(x) for x in re.findall(r'wrong (?:item|count) (\d+)', last)]
    return n >= 14 and not any(bad), [last]


RING = os.path.join(HERE, 'runs', 'kills_cam', '20261222_213621')
RING_TRUTH = {'00111': [], '00315': [], '00166': ['55 Copper', 'Present'], '00339': ['Fallen Star']}


def ring_check():
    """read_pickups on four live crops of the quiz's crop ring: exactly the lines seen by eye ('Cloud' was read from the
    interface's 'Claude' in 00111 before END_MIN; '1 Copper', a tail at the crop's edge, in 00315 before EDGE_L)"""
    if not os.path.isdir(RING): return True, ['ring folder missing (skipped)']
    rows = []; ok = True
    for k, want in RING_TRUTH.items():
        got = sorted(x[0] for x in gt.read_pickups(np.asarray(Image.open(os.path.join(RING, k + '.jpg')).convert('RGB'))))
        rows.append('%s: read %s, by eye %s' % (k, got, sorted(want))); ok &= got == sorted(want)
    return ok, rows


def missing_files_check():
    """the three game files pointed at a missing folder: no crash, no pickup, the note said exactly once, damage numbers
    still read (window w02 with the full store)."""
    import io, contextlib
    keep = gt.FONT, gt.NAMES, gt.PREFIXES, gt._FR, gt._FR_MISSING
    gone = os.path.join(OUT, 'no_such_folder')
    gt.FONT, gt.NAMES, gt.PREFIXES = (os.path.join(gone, os.path.basename(p)) for p in keep[:3])
    gt._FR, gt._FR_MISSING = None, False
    err = io.StringIO(); crash = None; evs = []
    try:
        with contextlib.redirect_stderr(err):
            evs, _, _, _ = run_window('w02', gt._load())
    except Exception as e: crash = repr(e)
    finally:
        gt.FONT, gt.NAMES, gt.PREFIXES, gt._FR, gt._FR_MISSING = keep
    notes = err.getvalue().count('game font not built: run gamefiles.py build')
    picks = [e for e in evs if e['kind'] == 'pickup']; dmg = [e for e in evs if e['kind'].startswith('damage')]
    rows = ['crash: %s' % crash, 'pickups: %d (must be 0)' % len(picks), 'note "game font not built: run gamefiles.py build": %d time(s) (must be 1)' % notes,
            'damage numbers read: %d (must be > 0)' % len(dmg)]
    return crash is None and not picks and notes == 1 and len(dmg) > 0, rows


def truth_check():
    sys.path.insert(0, os.path.join(OUT))
    import eval_truth as E
    for split in ('tuned', 'held'):
        res = E.run(split)
        if split == 'held':
            for (src, sp), k in sorted(res.items()):
                f = k['found'] / max(1, k['lines'])
                print('   %-5s %s: found %.0f%% %s, wrong item %d, wrong count %d %s' % (
                    src, 'PASS' if f >= .9 and k['false'] == 0 and k['wrong_count'] <= k['found'] / 20 else 'FAIL', 100 * f,
                    'ok' if f >= .9 else 'LOW', k['false'], k['wrong_count'], ''))
    rows, false = E.popups()
    more = [r for r in rows if r[4] > r[1]]
    print('   c65 popups 1232-1264 s: %d of %d added up right, %d counted more than shown (double), false %d' % (
        sum(r[4] == r[1] for r in rows), len(rows), len(more), len(false)))


def film_check(t_from=250.0, t_to=330.0):
    import av
    c = av.open(FILM); s = c.streams.video[0]
    c.seek(int(t_from / s.time_base), stream=s)
    ev = gt.Events(gt.Reader(save_unknown=False))
    items, last, evs = [], -9, []
    for f in c.decode(s):
        t = float(f.pts * s.time_base)
        if t < t_from or t - last < 0.33: continue
        if t > t_to: break
        last = t
        a = f.to_ndarray(format='rgb24')
        e = ev.feed(a, t); evs += e
        for x in e:
            if 'box' in x: items.append(('%.1f %s %d' % (t, x['kind'][7:], x['value']), crop2(a, x['box'])))
    print('\nFILM claude_64 %d-%d s at 1280x720 (store from 1080 crops; no truth):' % (t_from, t_to))
    for x in evs:
        if x['kind'] != 'damage_dealt' and x['kind'] != 'damage_taken': print('    %.1f %s' % (x['t'], x))
    print('    damage dealt %d, taken %d; sheet test_film.png; median ms %.0f' % (
        sum(x['kind'] == 'damage_dealt' for x in evs), sum(x['kind'] == 'damage_taken' for x in evs), np.median(ev.ms)))
    sheet(items[:40], os.path.join(OUT, 'test_film.png'))


# ---------------------------------------------------------------- claude_65 night (22 Dec): held-out cases
# The live loop counted fragments as items there ('pper', 'ppe', 'Gel_(', 'Gel_)', 'Copper') and missed Shackle, Torch, coins.
# Store labels for that night were made ONLY from film 1190-1231 s (u00471-u00552); these cases are outside it:
C65_FILM = 'E:/Claude Play Games/videos/claude_65.mkv'
C65_STILL = os.path.join(HERE, 'runs', '20261222_120913_look.png')   # the live window itself (1920x1080): the true sensor
C65_STILL_TRUTH = ['Copper Coin', 'Gel', 'Shackle', 'Torch']          # by eye: '9 Silver 23 Copper', 'Gel', 'Shackle', 'Torch (16)'
C65_FILM_WIN = (1238.0, 1272.0)                                       # 720p film cut as the kill camera (replay.cam_crop)
C65_FILM_TRUTH = ['Lens', 'Torch', 'Copper Coin', 'Gel', 'Shackle']   # by eye, runs at 2 s: Lens 1242-45, Torch 1252-63, coin
                                                                      # lines throughout, Gel and Shackle 1260-63
C65_FRAGMENTS = ['pper', 'ppe', 'Gel (', 'Gel )', 'Copper', 'Gel 2)', 'G (2)']   # reads the loop or the film gave: never items
C65_WHOLE = {'Torch (16)': ('Torch', 16), 'Arcane Shackle': ('Arcane Shackle', 1), '9 Silver 23 Copper': ('Copper Coin', 923)}


def c65():
    """-> (ok, lines): fragments never parse as items; no pickup outside the truth (false) on the live still and the held-out
    film window; items found are reported, not required (the reader is not good enough on 720p film or crowded stills yet)."""
    import replay
    out = []; ok = True
    bad = [f for f in C65_FRAGMENTS if gt.parse(f, 'white', gt.Reader(save_unknown=False).vocab) is not None]
    out.append('fragments parsed as items: %d of %d %s' % (len(bad), len(C65_FRAGMENTS), bad)); ok &= not bad
    wrong = {k: gt.parse(k, 'white', ()) for k, v in C65_WHOLE.items() if gt.parse(k, 'white', ())[1:3] != v}
    out.append('whole lines parsed wrong: %s' % wrong); ok &= not wrong
    a = np.asarray(Image.open(C65_STILL).convert('RGB'))
    ev = [e for e in gt.Events(gt.Reader(save_unknown=False)).feed(a, 0.0) if e['kind'] == 'pickup']
    false = [e['item'] for e in ev if e['item'] not in C65_STILL_TRUTH]; found = sorted({e['item'] for e in ev} & set(C65_STILL_TRUTH))
    out.append('live still 12:09:13: found %d/%d %s, false %d %s' % (len(found), len(C65_STILL_TRUTH), found, len(false), false)); ok &= not false
    E = gt.Events(gt.Reader(save_unknown=False)); ev = []
    for t, a in replay.frames(C65_FILM, C65_FILM_WIN[0], C65_FILM_WIN[1], .33, crop=True):
        ev += [e for e in E.feed(a, t) if e['kind'] == 'pickup']
    false = [(round(e['t'], 1), e['item']) for e in ev if e['item'] not in C65_FILM_TRUTH]; found = sorted({e['item'] for e in ev} & set(C65_FILM_TRUTH))
    out.append('film %g-%g s: found %d/%d %s, false %d %s' % (C65_FILM_WIN + (len(found), len(C65_FILM_TRUTH), found, len(false), false))); ok &= not false
    return ok, out


if __name__ == '__main__':
    main(film='--film' in sys.argv)
