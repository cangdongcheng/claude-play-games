"""Decisions of the boss order without the game: check.py. Every case is a picture I can judge by hand."""
import sim
from sim import R, TILE


class Feel:
    def __init__(self, x=0, y=0, vx=0, vy=0):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy


def foe(x, y, vx, vy, size=400):
    q = R["Track"](x, y, size, 0); q.vx, q.vy = vx, vy; return q


def ask(f, foes, want, left=-1e9, right=1e9):
    return R["dodge"](f, foes, want, -480, 480, 0, abs(f.vy) < 25, False, 0, left, right)[1:]


CASES = [
    ("nothing there: runs on", ask(Feel(vx=136), [], 1), lambda a: a == (1, 0)),
    ("hangs over me: no jump into it", ask(Feel(vx=136), [foe(0, -91, 136, 0)], 1), lambda a: a[1] == 0),
    ("charge from behind, level, close: keeps running (it overtakes too slowly to be jumped)", ask(Feel(vx=136), [foe(-190, 0, 300, 0)], 1), lambda a: a == (1, 0)),
    ("low charge from ahead: jump over it", ask(Feel(vx=136), [foe(260, 30, -300, 0)], 1), lambda a: a[1] == 1),
    ("charge passes high above: no jump", ask(Feel(vx=136), [foe(-200, -150, 300, 0)], 1), lambda a: a[1] == 0),
    ("end of the line: turns", ask(Feel(x=470, vx=136), [], -1), lambda a: a[0] == -1),
    ("deep hole on the right: not into it", ask(Feel(x=0, vx=100), [], 1, right=30), lambda a: a[0] == -1),
    ("boss and five servants", ask(Feel(vx=-136), [foe(50, -150, -100, 50)] + [foe(90 + 30 * i, -60, -150, 40, 40) for i in range(5)], -1), lambda a: a[0] in (-1, 1)),
]
bad = 0
for name, answer, right in CASES:
    bad += not right(answer); print("ok " if right(answer) else "BAD", name, answer)
raise SystemExit(bad)
