"""The one thing that annoys the player most: "getting stuck over some tiles, its clumsy".   rough.py [TRIES] [trace SEED]

A long cave floor, 70 tiles, full of small things: steps of 1 to 4, single blocks, pillars, holes 1 to 4 wide, low ceilings, single platforms, rubble in the air.
The old walk test had single steps only and said 100 %. Here I count what a watcher sees: how fast I get along, and every time I stand still for more than 0.7 s.
"""
import sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from world import *
from gear import NOW
from exam import Practice
from atlas import Atlas, MID, ways
from body import Body, Book
import skills

LONG = 70


def course(seed):
    g = np.random.default_rng(seed); k = np.full((LONG + 40, 90), SOLID, np.int8); y = 50; x = 12; k[6:x + 4, y - 12:y] = EMPTY; x += 4
    while x < LONG + 24:
        what = g.choice(["flat", "step", "block", "pillar", "hole", "low", "plank", "rubble"], p=[.2, .28, .12, .08, .12, .08, .06, .06]); n = int(g.integers(2, 6)); roof = int(g.integers(6, 13))
        if what == "step":
            y = int(np.clip(y + g.choice([-4, -3, -2, -1, -1, 1, 1, 2, 3, 4]), 30, 70))
        k[x:x + n, y - roof:y] = EMPTY
        if what == "block": k[x + 1, y - 1] = SOLID
        if what == "pillar": k[x + 1:x + 1 + int(g.integers(1, 3)), y - int(g.integers(2, 4)):y] = SOLID
        if what == "hole": k[x + 1:x + 1 + int(g.integers(1, 5)), y - 5:y + int(g.integers(1, 5))] = EMPTY; n += 2; k[x + n - 2:x + n, y - roof:y] = EMPTY
        if what == "low": k[x:x + n, y - 14:y - int(g.integers(3, 5))] = SOLID
        if what == "plank": k[x:x + n, y - int(g.integers(3, 6))] = PLATFORM
        if what == "rubble": k[x + 1, y - int(g.integers(4, 6))] = SOLID
        x += n
    k[x:x + 8, y - 8:y] = EMPTY; return k, (12, 50), (x + 3, y, 0)


def possible(k, start, goal):
    """With perfect eyes, is there a way at all?"""
    a = Atlas(); w, h = k.shape; a.kind[MID[0]:MID[0] + w, MID[1]:MID[1] + h] = k; g = ways(a, *start, far=250, big=True, limit=20000)
    while True:
        try: next(g)
        except StopIteration as e: return any(abs(q[0] - goal[0]) < 2 and abs(q[1] - goal[1]) < 3 for q in e.value[0])


def one(job):
    seed, trace = job
    while True:
        k, start, goal = course(seed)
        if possible(k, start, goal): break
        seed += 1000
    g = np.random.default_rng(seed + 9); w = World(k, g.random(k.shape) < .43, start, seed, 0); w.lamps = []
    for c in range(8, LONG + 38, 7):                                    # lit: here I test legs and head, not torches
        air = np.nonzero(k[c] == EMPTY)[0]
        if len(air): w.lit((c, int(air[-1])))
    b = Body(Practice(w), Book()); b.run(skills.wait(.8)); path = []; act = w.act
    def spy(i): path.append((w.tick / 60, w.x / 16, w.y / 16, i.side, b.s.x, b.s.y, str(i))); act(i)
    w.act = spy; t0 = w.tick / 60
    def along():
        """To the right, as far as I see; look again where nothing more is known; after three looks allow digging."""
        dry = 0
        while b.s.x < goal[0] - 2 and b.s.t < 125 and dry < 6:
            x = b.s.x
            def pick(found):
                near = [q for q in found if abs(q[0] - goal[0]) < 2]
                return min(near, key=lambda q: found[q][0]) if near else max(found, key=lambda q: (q[0] - found[q][0] * .5 if not q[2] else -99))
            yield from skills.go(b, pick, 30, far=120, dig_=dry > 2, until=lambda: b.s.x > goal[0] - 2)
            if b.s.x < x + 1: dry += 1; yield from skills.wait(.4)
            else: dry = 0
        return "done" if b.s.x > goal[0] - 2.5 else "stuck"
    end = b.run(along(), 130)
    p = np.array([q[:3] for q in path]); far = w.x / 16 - start[0]; still = []; a = 0
    for i in range(1, len(p)):
        if abs(p[i, 1:] - p[a, 1:]).max() > .5: 
            if p[i, 0] - p[a, 0] > .7: still.append((round(p[a, 0], 1), round(p[i, 0] - p[a, 0], 1), round(p[a, 1], 1), round(p[a, 2], 1)))
            a = i
    used = [(r["skill"] + (str(r.get("how")) if "how" in sys.argv and r["skill"] in ("jump", "hookup") else ""), r["end"], r["s"]) for r in b.book.rows]
    if trace:
        for c0 in (0, 55):
            for r in range(int(min(p[:, 2])) - 8, int(max(p[:, 2])) + 4): print("".join("#" if v == SOLID else "=" if v == PLATFORM else "." for v in k[c0:c0 + 60, r]), r)
        print(goal, "end", end, "still", still); print([u for u in used])
    return end == 'done', w.tick / 60 - t0, far, still, used, w.dead


def rough(n):
    with ProcessPoolExecutor(10) as e: v = list(e.map(one, [(i, 0) for i in range(n)], chunksize=2))
    fails = {}
    for q in v:
        for s, end, sec in q[4]:
            if s != "go": f = fails.setdefault(s, [0, {}, 0]); f[0] += 1; f[2] += sec; f[1][end] = f[1].get(end, 0) + (end.startswith("blocked"))
    print(f"gear {NOW.names} | through {np.mean([q[0] for q in v]):.0%} | {np.sum([q[2] for q in v]) / np.sum([q[1] for q in v]):.1f} tiles/s | standing still {sum(len(q[3]) for q in v) / np.sum([q[2] for q in v]) * 100:.1f} times per 100 tiles, {sum(s[1] for q in v for s in q[3]) / sum(q[1] for q in v):.0%} of the time")
    print("not through:", [i for i, q in enumerate(v) if not q[0]], "| most stops:", sorted(range(n), key=lambda i: -len(v[i][3]))[:6])
    for s, (c, d, sec) in fails.items(): print(f"  {s:9} {c:5} {sec / c:5.1f} s each {sec / sum(q[1] for q in v):4.0%} of all time  failed {sum(d.values()) / c:4.0%}  {[(k, m) for k, m in sorted(d.items(), key=lambda q: -q[1]) if m][:4]}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if "trace" in a: one((int(a[1]), 1))
    else: rough(int(a[0]) if a else 60)
