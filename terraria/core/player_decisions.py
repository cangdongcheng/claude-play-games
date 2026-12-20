"""The human player's decisions (data set to test my own decisions against).

A reason is only the player's own words, with the file and place it is quoted from.
`python player_decisions.py selftest` checks the file and, where the source file is
readable, that each quoted reason really stands in it.
"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(HERE, 'player_decisions.json')
MEMORY = os.path.join(os.path.expanduser('~'), '.claude', 'projects',
                      'C--Users-CANG-DONGCHENG-project', 'memory')
FIELDS = ('id', 'run', 'minute', 'situation', 'options', 'chose', 'reason',
          'reason_source', 'level', 'checked')
RUNS = ('2026-12-19', '2026-12-21', 'feedback')
LEVELS = ('body', 'tool', 'enemy', 'scenario', 'decision')
CHECKED = ("player's words", 'seen on film by a reader', 'my note, unverified')


def load():
    with open(DATA, encoding='utf-8') as f:
        return json.load(f)


def source_path(src):
    """'docs/x.md, place' -> repo path; 'memory/x.md, place' -> memory folder path."""
    name = src.split(',')[0].strip()
    if name.startswith('memory/'):
        return os.path.join(MEMORY, name[len('memory/'):])
    return os.path.join(REPO, name)


def selftest():
    ds = load()
    bad = []
    ids = [d.get('id') for d in ds]
    if len(ids) != len(set(ids)):
        bad.append('ids not unique')
    unverified = 0
    for d in ds:
        for k in FIELDS:
            if k not in d:
                bad.append(f"{d.get('id')}: no field {k}")
        if d.get('run') not in RUNS:
            bad.append(f"{d['id']}: run {d.get('run')}")
        if d.get('level') not in LEVELS:
            bad.append(f"{d['id']}: level {d.get('level')}")
        if d.get('checked') not in CHECKED:
            bad.append(f"{d['id']}: checked {d.get('checked')}")
        if not isinstance(d.get('options'), list) or not d['options']:
            bad.append(f"{d['id']}: options empty")
        if d.get('reason') is not None:
            if not d.get('reason_source'):
                bad.append(f"{d['id']}: reason without source")
                continue
            p = source_path(d['reason_source'])
            if os.path.exists(p):
                with open(p, encoding='utf-8') as f:
                    # quotes may run over a line break in the source
                    if ' '.join(d['reason'].split()) not in ' '.join(f.read().split()):
                        bad.append(f"{d['id']}: quote not found in {p}")
            else:
                unverified += 1
        elif d.get('reason_source') is not None:
            bad.append(f"{d['id']}: source without reason")
    print(len(ds), 'decisions')
    for key in ('run', 'level', 'checked'):
        print(key, dict(Counter(d[key] for d in ds)))
    print('with a quoted reason:', sum(d['reason'] is not None for d in ds),
          '| quotes whose source file was not readable:', unverified)
    if not 30 <= len(ds) <= 50:
        bad.append(f'{len(ds)} decisions, want 30-50')
    for b in bad:
        print('FAIL', b)
    print('selftest', 'FAILED' if bad else 'ok')
    return not bad


if __name__ == '__main__':
    if sys.argv[1:] == ['selftest']:
        sys.exit(0 if selftest() else 1)
    for d in load():
        print(d['id'], d['level'], '-', d['chose'])
