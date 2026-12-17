"""One skill at a time on a small course.   moves.py [TRIES] [NAME] [trace]      the limb must pass here before it may go into a cave"""
import sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from world import *
from exam import Practice
from body import Body, Book
import skills


def room(w=90, h=90, floor=60):
    k = np.full((w, h), SOLID, np.int8); k[5:w - 5, 10:floor] = EMPTY; return k, np.zeros((w, h), bool)


def course(name, g):
    """(land, start, the way I am asked to go, the goal)"""
    k, wall = room(); x, y = 45, 60; s = int(g.choice((-1, 1))); edge = x if s > 0 else x - 1
    def fill(a, b, r0, r1, what):                                # columns from a tiles beside me on side s
        for i in range(a, b):
            k[x + i if s > 0 else x - 1 - i, r0:r1] = what
    if name == "walk":
        n = int(g.integers(6, 25)); up = 0
        for i in range(3, n): up += int(g.random() < .25) * int(g.choice((-1, 1))); fill(i, i + 1, 10, 60 + up, EMPTY); fill(i, i + 1, 60 + up, 88, SOLID)
        fill(n, n + 6, 10, 60 + up, EMPTY); fill(n, n + 6, 60 + up, 88, SOLID); return k, wall, (x, y), (x + s * (n + 2), 60 + up, 0)
    if name == "jump":
        n, d = int(g.integers(2, 7)), int(g.integers(1, 3)); fill(d, d + 8, 60 - n, 60, SOLID); return k, wall, (x, y), (x + s * (d + 1), 60 - n, 0)
    if name == "drop":
        n = int(g.integers(3, 20)); fill(1, 12, 60, 60 + n, EMPTY); return k, wall, (x, y), (x + s * 3, 60 + n, 0)
    if name == "leap":
        n = int(g.integers(2, 4)); fill(1, 1 + n, 60, 85, EMPTY); return k, wall, (x, y), (x + s * (n + 3), 60, 0)
    if name == "ropedown":
        n = int(g.integers(22, 27)); fill(1, int(g.integers(3, 9)), 60, 60 + n, EMPTY); return k, wall, (x, y), (x + s * 2, 60 + n, 0)
    if name == "gap":                                                # a hole 5 to 13 wide, too wide to leap
        n = int(g.integers(5, 14)); fill(1, 1 + n, 60, 80, EMPTY); return k, wall, (x, y), (x + s * (n + 3), 60, 0)
    if name == "rise":                                               # a wall of 8 to 20, I stand at its foot
        n = int(g.integers(8, 21)); fill(2, 12, 60 - n, 60, SOLID); k[:, 5:12] = EMPTY; return k, wall, (x, y), (x + s * 4, 60 - n, 0)
    if name == "lip":                                                # the player's drawing: one tile sticks out of the wall right above my head
        n = int(g.integers(7, 13)); fill(1, 12, 60 - n, 60, SOLID); fill(0, 1, 56, 57, SOLID); return k, wall, (x, y), (x + s * 4, 60 - n, 0)
    if name == "lump":                                               # a lump hangs into the tunnel: two tiles of room
        n = int(g.integers(2, 6)); fill(4, 4 + n, 10, 58, SOLID); return k, wall, (x, y), (x + s * (n + 7), 60, 0)
    if name in ("ropeup", "hookup"):
        n = int(g.integers(8, 30 if name == "ropeup" else 20)); fill(2, 12, 60 - n, 60, SOLID); return k, wall, (x, y), (x + s * 4, 60 - n, 0)
    if name == "dig":
        n = int(g.integers(1, 4)); fill(3, 3 + n, 10, 60, SOLID); return k, wall, (x, y), (x + s * (n + 6), 60, 0)
    if name == "smash":
        n = int(g.integers(5, 14)); fill(n, n + 2, 58, 60, HEART); return k, wall, (x, y), (x + s * (n + 1), 60, 1)
    raise SystemExit(name)


def one(job):
    name, seed, trace = job; g = np.random.default_rng(seed); k, wall, start, goal = course(name, g); w = World(k, wall, start, seed, 0); w.lamps = []
    for c in range(8, 85, 9):
        for r in range(14, 88, 9):
            if k[c, r] == EMPTY: w.lit((c, r))
    for c in (start[0] - 2, start[0] + 1):                         # the hole beside me is lit too: here I test the limb, not the light
        for r in range(60, 88, 9):
            if k[c, r] == EMPTY: w.lit((c, r))
    b = Body(Practice(w), Book()); b.run(skills.wait(.8)); lines = []
    if trace:
        b.say = print; act = w.act
        def spy(i): lines.append(f"{w.tick / 60:6.2f} true {w.x / 16:6.2f} {w.y / 16:6.2f} v {w.vx * 3.75:5.1f} {w.vy * 3.75:5.1f} seen {b.s.x:6.2f} {b.s.y:6.2f} {'floor' if b.s.ground else '     '} {'ROPE' if w.rope else ''} {i}"); act(i)
        w.act = spy
    if name == "smash":
        end = b.run(skills.smash(b, (goal[0] + .0, goal[1])), 40); ok = w.got == 1
    else:
        end = b.run(skills.go(b, {(goal[0] + i, goal[1] + j, 0) for i in (-1, 0, 1) for j in (-1, 0, 1)}, 40, dig_=name == "dig"), 45); b.run(skills.wait(1)); ok = abs(w.x / 16 - goal[0]) < 1.9 and abs(w.y / 16 - goal[1]) < 1.1
    used = [(r["skill"], r["end"]) for r in b.book.rows]
    if trace: print("\n".join(lines[:int(trace)])); print(goal, end, used)
    return ok and not w.dead, end, used, w.tick / 60, w.life < w.full


def moves(n, only=None):
    good = True
    for name in [only] if only else ["walk", "jump", "drop", "leap", "gap", "rise", "lip", "lump", "hookup", "ropedown", "ropeup", "dig", "smash"]:
        with ProcessPoolExecutor(12) as e: v = list(e.map(one, [(name, i, 0) for i in range(n)], chunksize=4))
        ok = np.mean([q[0] for q in v]); good &= ok >= .9; clean = np.mean([q[0] and all(u[1] == "done" for u in q[2]) for q in v])
        print(f"{name:9} reached {ok:4.0%}   at the first try {clean:4.0%}   {np.median([q[3] for q in v]):5.1f} s   hurt {np.mean([q[4] for q in v]):4.0%}   failed: {[i for i, q in enumerate(v) if not q[0]][:6]} {[q[1] for q in v if not q[0]][:3]}")
    return good


if __name__ == "__main__":
    a = sys.argv[1:]
    if "trace" in a: one((a[1], int(a[0]), int(a[3]) if len(a) > 3 else 200))
    else: print("all limbs pass" if moves(int(a[0]) if a else 60, a[1] if len(a) > 1 else None) else "NOT GOOD ENOUGH")
