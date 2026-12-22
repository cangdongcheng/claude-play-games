"""core/marks_test.py   Scores marks.py (the game's health bars under hurt creatures) against labels made by eye. Sends no input.

    marks_test.py              bars on the held-out labelled frames (w03, claude_38, claude_59 night), kills on w02 + w03, cost
    marks_test.py --screens    also whole 720p screens of claude_64 (every 5 s): bars found, for a by-eye false-alarm check

Truth: terraria/knowledge/marks/truth.json (labelled before marks.py was run on those frames). Pass marks (fixed 22 Dec, not moved):
  a visible bar found in >= 9 of 10 frames; <= 1 false bar in 20 frames; place within 1.5 tiles; creature_gone after a low bar
  matches the 5 ledger kills within 1 s with <= 1 false kill over w02 + w03; the same at night.
Failing pictures: runs/marks/fail_SET.jpg (yellow circle = my label, cyan box = a bar found, red box = a false bar)."""
import os, sys, json, time
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
import marks, replay
TRUTH = os.path.join(HERE, '..', 'knowledge', 'marks', 'truth.json')
OUT = os.path.join(HERE, 'runs', 'marks')
NEAR = 1.5          # tiles: the pass mark's place tolerance (16 px a tile in the crop)


def labelled(st):
    """(t, picture, labels) for every labelled frame of a set, made the way the label sheets were made."""
    fr = st['frames']
    if 'blocks' not in st:
        for t, a in replay.frames(st['source'], 0, 1e9, .05, crop=st['crop']):
            if '%.1f' % t in fr: yield t, a, fr['%.1f' % t]
        return
    seen = set()
    for t0, t1, ev in st['blocks']:
        for t, a in replay.frames(st['source'], t0, t1, ev, crop=st['crop']):
            k = '%.1f' % t
            if k in fr and k not in seen: seen.add(k); yield t, a, fr[k]


def score_set(name, st):
    r = dict(frames=0, vis_frames=0, vis_found=0, bars=0, found=0, false=0, place_err=[], ms=[]); bad = []
    for t, a, lab in labelled(st):
        t0 = time.perf_counter(); bs = marks.bars(a); r['ms'].append((time.perf_counter() - t0) * 1000)
        r['frames'] += 1; used = set(); miss = []
        scored = [l for l in lab if len(l) == 2]
        for l in lab:
            best = None
            for i, b in enumerate(bs):
                d = ((b['cx'] - l[0]) ** 2 + (b['cy'] - l[1]) ** 2) ** .5 / 16.0
                if d <= NEAR and i not in used and (best is None or d < best[0]): best = (d, i)
            if best: used.add(best[1])
            if len(l) != 2: continue
            r['bars'] += 1
            if best: r['found'] += 1; r['place_err'].append(best[0])
            else: miss.append(l)
        fa = [b for i, b in enumerate(bs) if i not in used]
        r['false'] += len(fa)
        if scored:
            r['vis_frames'] += 1; r['vis_found'] += not miss
        if miss or fa: bad.append((t, a, lab, bs, fa))
    if bad: _sheet(bad[:12], os.path.join(OUT, 'fail_%s.jpg' % name))
    r['place_err_max'] = round(max(r['place_err']), 2) if r['place_err'] else None
    r['place_err_med'] = round(float(np.median(r['place_err'])), 2) if r['place_err'] else None
    r['ms_med'] = round(float(np.median(r['ms'])), 1); del r['place_err'], r['ms']
    r['fail_frames'] = [round(b[0], 1) for b in bad]
    return r


def _sheet(bad, out, cols=2):
    ims = []
    for t, a, lab, bs, fa in bad:
        im = Image.fromarray(a).convert('RGB').resize((a.shape[1] * 2, a.shape[0] * 2), Image.NEAREST); d = ImageDraw.Draw(im)
        for l in lab: d.ellipse([l[0] * 2 - 8, l[1] * 2 - 8, l[0] * 2 + 8, l[1] * 2 + 8], outline=(255, 255, 0), width=2)
        for b in bs:
            col = (255, 60, 60) if b in fa else (0, 255, 255)
            d.rectangle([v * 2 for v in b['box']], outline=col, width=2)
        d.text((4, 4), '%.1f  labels %d, bars %d, false %d' % (t, len(lab), len(bs), len(fa)), fill=(255, 255, 0)); ims.append(im)
    W, H = ims[0].size; S = Image.new('RGB', (cols * W, ((len(ims) + cols - 1) // cols) * H))
    for i, im in enumerate(ims): S.paste(im, ((i % cols) * W, (i // cols) * H))
    S.save(out, quality=88)


def kills(source, ledger, crop=False):
    """the tracker over every picture of a window (3 a second) -> (kills said, matched, false, gone-not-kill events)."""
    M = marks.Marks(); said = []; gone = []
    for t, a in replay.frames(source, 0, 1e9, .3, crop=crop):
        for e in M.feed(a, t):
            if e['kind'] == 'creature_gone':
                (said if e['kill'] else gone).append((round(e['t'], 1), round(e['last_seen'], 1), e['fill'], e['why']))
    left = list(ledger); matched = []; false = []
    for s in said:
        m = [k for k in left if abs(s[0] - k) <= 1.0]
        if m: left.remove(m[0]); matched.append((m[0], s[0]))
        else: false.append(s)
    return dict(ledger=ledger, said=said, matched=matched, missed=left, false=false, gone_not_kill=gone, ms_med=round(float(np.median(M.ms)), 1))


def screens(every=5.0):
    """whole 720p screens of claude_64: every bar found (for a by-eye check) and the cost of a whole screen."""
    ms = []; found = []
    for t, a in replay.frames('E:/Claude Play Games/videos/claude_64.mkv', 0, 1e9, every):
        t0 = time.perf_counter(); bs = marks.bars(a); ms.append((time.perf_counter() - t0) * 1000)
        for b in bs: found.append((round(t), b['box'], b['fill'], b['dx'], b['dy']))
    return dict(pictures=len(ms), bars=len(found), ms_med=round(float(np.median(ms)), 1), found=found)


if __name__ == '__main__':
    T = json.load(open(TRUTH, encoding='utf8'))
    res = {}
    for name, st in T['sets'].items():
        res[name] = score_set(name, st); print(name, json.dumps(res[name]))
    k2 = kills(os.path.join(HERE, 'runs', 'cam', 'w02'), T['kills_w02']); print('kills w02', json.dumps(k2))
    k3 = kills(os.path.join(HERE, 'runs', 'cam', 'w03'), T['sets']['w03']['kills']); print('kills w03', json.dumps(k3))
    print('\nPASS MARKS (held-out: w03, c38, night)')
    for name, r in res.items():
        rate = r['vis_found'] / max(1, r['vis_frames']); fpr = r['false'] / max(1, r['frames']) * 20
        print(f"  {name:10s} visible bar found in {r['vis_found']}/{r['vis_frames']} frames ({rate:.0%}, need >= 90%): "
              f"{'PASS' if rate >= .9 else 'FAIL'};  false bars {r['false']} in {r['frames']} frames = {fpr:.1f} per 20 (need <= 1): "
              f"{'PASS' if fpr <= 1 else 'FAIL'};  place worst {r['place_err_max']} tiles (need <= 1.5)")
    m = len(k2['matched']) + len(k3['matched']); f = len(k2['false']) + len(k3['false'])
    print(f"  kills: {m}/5 matched within 1 s, {f} false (need 5 and <= 1): {'PASS' if m == 5 and f <= 1 else 'FAIL'}")
    if '--screens' in sys.argv:
        s = screens(); print('screens', json.dumps(s))
