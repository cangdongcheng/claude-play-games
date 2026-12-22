"""core/harvest_test.py   Quick checks of harvest.py (seconds; no film decoding). Run: python harvest_test.py

1. player_04 is never listed or scanned.
2. the learning labels and the held-out set never mix (by id and by stretch).
3. kinds from a reading: townsperson (250 max, one word), critter (max <= 5), creature, item in the bag / item or tile.
4. with a learned model: the stored lines of 5 learning labels read back as labelled (the reader works end to end).
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
import harvest


def main():
    bad = 0
    def check(ok, what):
        nonlocal bad
        print(('ok   ' if ok else 'FAIL ') + what); bad += not ok
    check(not any('player_04' in f for f in harvest.films()), 'player_04 not among the films')
    try:
        harvest.scan('player_04'); check(False, 'scan refuses player_04')
    except SystemExit: check(True, 'scan refuses player_04')
    L = json.load(open(harvest.LABELS, encoding='utf-8')) if os.path.exists(harvest.LABELS) else {}
    T = json.load(open(harvest.EYE_TEST, encoding='utf-8')) if os.path.exists(harvest.EYE_TEST) else {}
    ms = harvest.by_id()
    check(not set(L) & set(T), 'no line both learned and tested (%d learned, %d tested)' % (len(L), len(T)))
    check(not [k for k in L if k in ms and harvest.held_out(ms[k]['film'], ms[k]['t'])], 'no learning label from a held-out stretch')
    check(all(harvest.held_out(ms[k]['film'], ms[k]['t']) for k in T if k in ms), 'every test line from a held-out stretch')
    m = {'ptr': [900, 400], 'W': 1280, 'H': 720}
    r = lambda t, n, l, x, u=0: {'text': t, 'name': n, 'life': l, 'max': x, 'unknown': u}
    check(harvest.kind_of(r('Connor: 250/250', 'Connor', 250, 250), m) == 'townsperson', 'townsperson')
    check(harvest.kind_of(r('Bunny: 5/5', 'Bunny', 5, 5), m) == 'critter', 'critter')
    check(harvest.kind_of(r('Goblin Warrior: 87/110', 'Goblin Warrior', 87, 110), m) == 'creature', 'creature')
    check(harvest.kind_of(r('Wood (91)', 'Wood (91)', None, None), {'ptr': [100, 100], 'W': 1280, 'H': 720}) == 'item_in_bag', 'item in the bag')
    check(harvest.kind_of(r('S?ime', None, None, None, 1), m) == 'unread', 'a ? is unread')
    if os.path.exists(harvest.OCR):
        H = harvest.Hover(); ks = [k for k, v in sorted(L.items()) if v not in ('-', '~') and ':' in v][:5]
        got = [(L[k], (harvest.read_line(ms[k], H) or {}).get('text')) for k in ks]
        check(sum(a == b for a, b in got) >= 4, 'learned lines read back: %s' % got)
    print('failures:', bad); return bad


if __name__ == '__main__':
    sys.exit(1 if main() else 0)
