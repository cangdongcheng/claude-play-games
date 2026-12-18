"""deep.py  Big, deep caves in five different styles, built the way Terraria builds its underground (18 Dec, the player:
"your caves are complex enough but not realistic; I worry more about bigger and deeper caves"; "all 5 maps are quite similar").

Terraria carves its caves with a "tile runner": a point that wanders with a slowly turning velocity and clears a disc that
shrinks as it goes. Many small runners make tunnels, a few huge ones make caverns, long downward ones make chasms.

    k, wall, start, hearts = deep(seed, style)      style: chasm, cavern, worm, flooded, layers
    python deep.py SEED STYLE                        prints a small picture of the cave
"""
import sys
import numpy as np
from world import EMPTY, SOLID, WATER, HEART, PLATFORM

W, H = 400, 560
STYLES = ("chasm", "cavern", "worm", "flooded", "layers")
NAMES = dict(chasm="The long chasm", cavern="The great cavern", worm="Worm tunnels", flooded="Flooded depths", layers="Dirt over rock")


def runner(air, g, x, y, strength, steps, vx=None, vy=None, bias=(0., 0.), turn=.5, keep=False):
    """One Terraria-like tile runner: wander and clear a shrinking disc. bias pulls the velocity (e.g. down for chasms)."""
    vx = g.uniform(-1, 1) if vx is None else vx; vy = g.uniform(-1, 1) if vy is None else vy
    for i in range(steps):
        r = strength * (1 - i / steps * (0 if keep else .7)) / 2
        if r < .6: break
        a, b, c, d = int(x - r), int(x + r) + 1, int(y - r), int(y + r) + 1
        a0, c0 = max(a, 2), max(c, 2); b0, d0 = min(b, W - 2), min(d, H - 2)
        if a0 < b0 and c0 < d0:
            xs, ys = np.ogrid[a0:b0, c0:d0]; m = (xs - x) ** 2 + (ys - y) ** 2 <= r * r * g.uniform(.8, 1.1)
            air[a0:b0, c0:d0] |= m
        x += vx; y += vy
        vx = np.clip(vx + g.uniform(-turn, turn) + bias[0], -1, 1); vy = np.clip(vy + g.uniform(-turn, turn) + bias[1], -1, 1)
        if not (3 < x < W - 3 and 3 < y < H - 3): break
    return x, y


def chasm(air, g, x, y, length):
    """A long drop: narrow, winding a little, with a few ledges sticking out of its walls."""
    for _ in range(length):
        w = g.uniform(2.5, 5.5); air[int(x - w / 2):int(x + w / 2) + 1, int(y)] = True
        y += 1; x = np.clip(x + g.normal(0, .45), 8, W - 8)
        if y > H - 8: break
    return x, y


def parts(air):
    """Connected air (4 ways): label array and sizes."""
    from collections import deque
    lab = np.zeros(air.shape, np.int32); sizes = [0]; n = 0
    for s in zip(*np.nonzero(air)):
        if lab[s]: continue
        n += 1; lab[s] = n; q = deque([s]); c = 0
        while q:
            x, y = q.popleft(); c += 1
            for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if air[a, b] and not lab[a, b]: lab[a, b] = n; q.append((a, b))
        sizes.append(c)
    return lab, np.array(sizes)


def link(air, g, least=40):
    """Join every space of some size to the biggest by a winding tunnel, as the game's caves almost always join up."""
    lab, sizes = parts(air); main = int(sizes.argmax()); mx, my = np.nonzero(lab == main)
    for j in np.argsort(-sizes):
        if j == 0 or j == main or sizes[j] < least: continue
        xs, ys = np.nonzero(lab == j); i = int(g.integers(len(xs))); x, y = float(xs[i]), float(ys[i])
        pick = g.integers(0, len(mx), min(3000, len(mx))); d = (mx[pick] - x) ** 2 + (my[pick] - y) ** 2; t = int(pick[d.argmin()]); tx, ty = mx[t], my[t]
        w = g.uniform(1.6, 2.6)
        for _ in range(2000):
            dx, dy = tx - x, ty - y; L = np.hypot(dx, dy)
            if L < 1.5: break
            x += dx / L + g.normal(0, .5); y += dy / L + g.normal(0, .5); x, y = np.clip(x, 4, W - 5), np.clip(y, 4, H - 5)
            air[int(x - w / 2):int(x + w / 2) + 1, int(y - w / 2):int(y + w / 2) + 1] = True


def fill_water(k, g, share):
    """Lakes: from a floor point, water rises some rows; it stays only if the basin holds it (does not spill far)."""
    from collections import deque
    for _ in range(int(200 * share)):
        x, y = int(g.integers(8, W - 8)), int(g.integers(H // 5, H - 8))
        if k[x, y] != EMPTY: continue
        while y < H - 5 and k[x, y + 1] == EMPTY: y += 1
        level = y - int(g.integers(3, 14)); seen = {(x, y)}; q = deque([(x, y)])
        while q and len(seen) < 2500:
            c, r = q.popleft()
            for n in ((c + 1, r), (c - 1, r), (c, r + 1), (c, r - 1)):
                if n not in seen and n[1] >= level and k[n] == EMPTY: seen.add(n); q.append(n)
        if not q:                                            # closed basin: fill it
            for t in seen: k[t] = WATER


def deep(seed, style):
    g = np.random.default_rng(seed); air = np.zeros((W, H), bool)
    if style == "chasm":                                     # 3 drops of 150-400 tiles, linked by short tunnels; small rooms on the way
        for _ in range(3):
            x, y = g.uniform(60, W - 60), g.uniform(20, 60); chasm(air, g, x, y, int(g.integers(150, 420)))
        for _ in range(90): runner(air, g, g.uniform(20, W - 20), g.uniform(20, H - 20), g.uniform(4, 9), int(g.integers(60, 200)), vy=g.uniform(-.3, .3), turn=.3)
        for _ in range(22): runner(air, g, g.uniform(20, W - 20), g.uniform(40, H - 30), g.uniform(12, 22), int(g.integers(25, 60)))
    elif style == "cavern":                                  # a few huge open caverns stacked down the map, joined by slopes
        for j in range(5):
            runner(air, g, g.uniform(80, W - 80), 70 + j * 95 + g.uniform(-15, 15), g.uniform(45, 65), int(g.integers(70, 120)), vy=g.uniform(-.2, .2), turn=.25, keep=True)
        for _ in range(70): runner(air, g, g.uniform(20, W - 20), g.uniform(20, H - 20), g.uniform(4, 9), int(g.integers(60, 220)), bias=(0, .02))
        for _ in range(60):                                  # stalactites and rock pillars left standing in the open
            x, y = int(g.integers(10, W - 10)), int(g.integers(10, H - 10))
            if air[x, y]:
                n = int(g.integers(3, 14)); w = int(g.integers(1, 4)); air[x:x + w, y:y + n] = False
    elif style == "worm":                                    # many narrow wandering tunnels: a maze with dead ends and few rooms
        for _ in range(170): runner(air, g, g.uniform(10, W - 10), g.uniform(10, H - 10), g.uniform(3.2, 4.4), int(g.integers(80, 300)), turn=.35, keep=True)
        for _ in range(8): runner(air, g, g.uniform(20, W - 20), g.uniform(20, H - 20), g.uniform(8, 13), int(g.integers(15, 30)))
    elif style == "flooded":                                 # middling caves whose bottoms are full of water
        for _ in range(110): runner(air, g, g.uniform(20, W - 20), g.uniform(20, H - 20), g.uniform(7, 18), int(g.integers(50, 180)))
        for _ in range(4): chasm(air, g, g.uniform(40, W - 40), g.uniform(20, H - 200), int(g.integers(40, 120)))
    elif style == "layers":                                  # Terraria's top two layers: small holes in dirt, then big rock caves
        for _ in range(160): runner(air, g, g.uniform(10, W - 10), g.uniform(10, 150), g.uniform(3, 6), int(g.integers(20, 70)))
        for _ in range(90): runner(air, g, g.uniform(15, W - 15), g.uniform(150, H - 15), g.uniform(8, 24), int(g.integers(50, 200)))
        for _ in range(2): chasm(air, g, g.uniform(60, W - 60), g.uniform(30, 120), int(g.integers(120, 260)))
    else:
        raise ValueError(style)
    air[:3] = air[-3:] = False; air[:, :3] = air[:, -3:] = False; link(air, g); air[:3] = air[-3:] = False; air[:, :3] = air[:, -3:] = False
    k = np.where(air, EMPTY, SOLID).astype(np.int8)
    fill_water(k, g, {"flooded": 2.5, "cavern": .5, "layers": .4}.get(style, .15))
    near = np.zeros_like(air)                                # walls behind: in tunnels and near rock, rarely in the middle of a big cavern
    for dx in range(-4, 5):
        for dy in range(-4, 5): near |= np.roll(np.roll(~air, dx, 0), dy, 1)
    wall = (near & (g.random((W, H)) < .8)) | (g.random((W, H)) < .15)
    return k, wall


def place(k, seed, many=4):
    """Start near the top of the biggest connected space; crystals on floors in it, one per depth band below the start."""
    from exam import rooms
    g = np.random.default_rng(seed + 9); stand, part, sizes = rooms(k); big = int(sizes.argmax()); x, y = np.nonzero(stand & (part == big))
    top = np.argsort(y)[:max(1, len(y) // 8)]; i = int(g.choice(top)); start = int(x[i]), int(y[i])
    x, y = np.nonzero(stand & (part == big)); put = 0; lo = start[1] + 30; band = (H - 10 - lo) / many
    for j in range(many):
        ok = [q for q in g.permutation(len(x)) if lo + j * band <= y[q] < lo + (j + 1) * band]
        for q in ok:
            a, b = int(x[q]), int(y[q])
            if (k[a - 1:a + 1, b] == SOLID).all() and (k[a - 1:a + 1, b - 2:b] == EMPTY).all():
                k[a - 1:a + 1, b - 2:b] = HEART; put += 1; break
    return start, put


if __name__ == "__main__":
    seed, style = int(sys.argv[1]), sys.argv[2]; k, wall = deep(seed, style); start, put = place(k, seed)
    print(style, "air", round(float((k == EMPTY).mean()), 2), "water", round(float((k == WATER).mean()), 3), "start", start, "crystals", put)
    ch = {EMPTY: " ", SOLID: "#", WATER: "~", HEART: "H"}
    for r in range(0, H, 8):
        print("".join(ch.get(int(k[c, r]), "?") if not (abs(c - start[0]) < 2 and abs(r - start[1]) < 4) else "@" for c in range(0, W, 4)))
