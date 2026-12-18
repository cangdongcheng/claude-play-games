"""Exams in the practice world.   exam.py land N [SEED]      N worlds, "look for hearts" for ten minutes each
                                  exam.py moves N            one skill at a time on small courses
Worlds are made up by chance, or (with "true") pieces of the real land, mirrored, with my own hearts in them, and without telling me where
they come from: I must not learn from this where the real hearts are.
"""
import sys, os, time
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]; os.environ["LIMBS"] = "practice"
import os
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from world import *
from body import Body, Book
import skills


class Practice:
    """io for the body: the practice world, with its clock."""
    late = .14, .045                                                # seconds: my eyes, my keys; in the game both will be measured

    def __init__(self, world, film=None):
        self.w = world; self.film = film
        if MELEE: self.roles = {WHIP, PICK, TORCH, PLANK} if os.environ.get("KIT") in ("fresh", "norope") else {WHIP, PICK, TORCH, STRAND, PLANK}            # Claude 3, a fresh character: a sword, no bow, no mirror (19 Dec: the mirror made me stand still while bitten)

    def sense(self): return self.w.sense()
    def act(self, i): self.w.act(i)
    def potion(self): return self.w.potion()

    def wait(self, seconds):
        for _ in range(int(round(seconds * 60 * self.w.rnd.uniform(.8, 1.4)))):
            self.w.step()
        if self.film is not None:
            self.film(self.w)


def cave(seed, w=240, h=200):
    """Halls, tunnels, shafts, ponds, ledges."""
    g = np.random.default_rng(seed); a = g.random((w, h)) < .47
    for _ in range(5):
        p = np.pad(a, 1, constant_values=True).astype(int); n = sum(np.roll(p, (i, j), (0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1))[1:-1, 1:-1]; a = n > 4
    for _ in range(9):                                              # winding tunnels
        x, y, d = g.uniform(20, w - 20), g.uniform(15, h - 15), g.uniform(-.5, .5) + (np.pi if g.random() < .5 else 0)
        for _ in range(int(g.integers(40, 130))):
            d += g.normal(0, .25); d = d if abs(np.sin(d)) < .75 else d - .2 * np.sign(np.sin(d) * np.cos(d)); x += np.cos(d); y += np.sin(d); r = g.uniform(1.8, 3.2)
            c0, r0 = int(x), int(y); a[max(0, int(x - r)):int(x + r) + 1, max(0, int(y - r)):int(y + r) + 1] = False
            if not (8 < x < w - 8 and 8 < y < h - 8):
                break
    for _ in range(4):                                              # shafts
        x, y, n = int(g.integers(15, w - 15)), int(g.integers(10, h - 70)), int(g.integers(18, 55)); a[x:x + int(g.integers(3, 6)), y:y + n] = False
    a[:4] = a[-4:] = True; a[:, :4] = a[:, -4:] = True; k = np.where(a, SOLID, EMPTY).astype(np.int8)
    for _ in range(12):                                             # ponds: fill a hollow
        x, y = int(g.integers(8, w - 8)), int(g.integers(h // 4, h - 8))
        while y < h - 5 and k[x, y] == EMPTY: y += 1
        for r in range(y - 1, y - 1 - int(g.integers(2, 5)), -1):
            if k[x, r] != EMPTY: break
            l = x
            while k[l - 1, r] == EMPTY: l -= 1
            q = x
            while k[q + 1, r] == EMPTY: q += 1
            if q - l > 24 or any(k[l:q + 1, r + 1] == EMPTY): break
            k[l:q + 1, r] = WATER
    return k, g.random((w, h)) < .43


def true_land(seed):
    z = np.load("E:/Claude Play Games/final/final_land.npz" if os.environ.get("FINAL") else "E:/Claude Play Games/ground/practice_land.npz"); g = np.random.default_rng(seed); k, wall = z["k"], z["wall"]      # FINAL: the locked test, docs/test_sets.md
    while True:
        x, y = int(g.integers(60, k.shape[0] - 300)), int(g.integers(0, k.shape[1] - 200)); a, b = k[x:x + 240, y:y + 200].copy(), wall[x:x + 240, y:y + 200].copy()
        if g.random() < .5: a, b = a[::-1].copy(), b[::-1].copy()
        a[:4] = a[-4:] = SOLID; a[:, :4] = a[:, -4:] = SOLID
        if (a == EMPTY).mean() > .18 and (a == WATER).mean() < .08: return a, b


def rooms(k):
    """Places where I can stand, and which of them belong together (by air two wide, three high)."""
    solid = k != EMPTY; fit = np.zeros(k.shape, bool); fit[1:, 3:] = ~np.logical_or.reduce([solid[a:k.shape[0] - 1 + a, b:k.shape[1] - 3 + b] for a in (0, 1) for b in (0, 1, 2)]); part = np.zeros(k.shape, int); n = 0; sizes = [0]
    for s in zip(*np.nonzero(fit)):
        if part[s]: continue
        n += 1; part[s] = n; todo = [s]; c = 0
        while todo:
            x, y = todo.pop(); c += 1
            for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if fit[q] and not part[q]: part[q] = n; todo.append(q)
        sizes.append(c)
    stand = fit & (np.pad(k, ((1, 0), (0, 0)))[:-1] == SOLID) & (k == SOLID) if False else np.zeros(k.shape, bool); stand[1:] = fit[1:] & ((k[1:] == SOLID) | (k[:-1] == SOLID)); return stand, part, np.array(sizes)


def world(seed, kind="made", foes=2.0, noise=None, many=4):
    if kind.startswith("deep"):                                   # deep:STYLE (deep.py): 400 x 560, Terraria-like, five styles; "deep" alone picks by seed
        import deep as dp; style = kind.split(":")[1] if ":" in kind else dp.STYLES[seed % 5]; k, wall = dp.deep(seed, style); start, put = dp.place(k, seed)
        return World(k, wall, start, seed, foes, noise), put
    thin = kind.endswith(" thin"); kind = kind.split()[0]; many = 2 if thin else many             # thin: about as many hearts as the game makes (1 per 35 000 tiles), anywhere, also behind walls
    k, wall = (true_land if kind == "true" else cave)(seed); g = np.random.default_rng(seed + 9); stand, part, sizes = rooms(k); big = int(sizes.argmax()); x, y = np.nonzero(stand & (part == big)); top = np.argsort(y)[:max(1, len(y) // 3)]; i = int(g.choice(top)); start = int(x[i]), int(y[i]); put = 0; x, y = np.nonzero(stand)
    for j in g.permutation(len(x)):
        a, b = int(x[j]), int(y[j])
        if put < many and (thin or part[a, b] == big) and abs(a - start[0]) + abs(b - start[1]) > 25 and (k[a - 1:a + 1, b] == SOLID).all() and (k[a - 1:a + 1, b - 2:b] == EMPTY).all():
            k[a - 1:a + 1, b - 2:b] = HEART; put += 1
    return World(k, wall, start, seed, foes, noise), put


def one(job):
    seed, kind, foes, noise, seconds = job; w, put = world(seed, kind, foes, noise); book = Book(); t = time.time(); b = Body(Practice(w), book)
    try:
        end = b.run(skills.hearts(b, seconds, want=min(2, put)), seconds + 30)
    except Exception as e:
        import traceback; end = "CRASH " + traceback.format_exc()[-400:]
    return dict(seed=seed, end=end, got=w.got, put=put, dead=w.dead, home=w.home, life=round(w.life), t=round(w.tick / 60), hurt=[h[1] for h in w.hurt], ropes=160 - w.ropes, torches=100 - w.torches, rows=book.rows, real=round(time.time() - t), seen=int((b.atlas.lit > 0).sum()), brakes=b.brakes, met=len([h for h in b.hearts if h[2] > 2]), deep=round(w.y / 16))


def land(n, first=0, kind="made", foes=2.0, noise=None, seconds=600, quiet=False):
    with ProcessPoolExecutor(12) as e:
        v = list(e.map(one, [(first + i, kind, foes, noise, seconds) for i in range(n)]))
    if not quiet:
        for q in v:
            print(f"{q['seed']:4} got {q['got']} of {q['put']}  {q['t']:4} s  {'DEAD ' + q['dead'] if q['dead'] else 'home' if q['home'] else 'alive':12} life {q['life']:4}  ropes {q['ropes']:3} torches {q['torches']:2}  seen {q['seen']:6}  real {q['real']:3} s  {q['end'][-300:]}")
    b = Book(); b.rows = [r for q in v for r in q["rows"]]; m = sum(q["t"] for q in v) / 60
    print(f"hearts seen {sum(q['met'] for q in v)}, smashed {sum(q['got'] for q in v)}")
    print(f"new land seen per minute: {sum(q['seen'] for q in v) / m:.0f} tiles")
    print(f"{kind} n {n}: a heart in {np.mean([q['got'] > 0 for q in v]):.0%}, hearts per 10 minutes {10 * sum(q['got'] for q in v) / m:.2f}, died {np.mean([q['dead'] is not None for q in v]):.0%}, fled home {np.mean([q['home'] for q in v]):.0%}, stuck {np.mean([q['end'].startswith('blocked: n') for q in v]):.0%}, crashed {sum(q['end'].startswith('CRASH') for q in v)}")
    if not quiet:
        for k, (a, ok, s, lost, why) in sorted(b.table().items(), key=lambda q: -q[1][0]):
            print(f"  {k:9} {a:5} tries {ok / a:4.0%} done  {s / a:5.1f} s  life lost {lost:5}   {dict(sorted(why.items(), key=lambda q: -q[1])[:5])}")
    return v


if __name__ == "__main__":
    a = sys.argv[1:]; land(int(a[1]), int(a[2]) if len(a) > 2 and a[2].isdigit() else 0, ("true" if "true" in a else "made") + " thin" * ("thin" in a), 0 if "calm" in a else 2.0)
