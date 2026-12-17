"""judge.py    who decides well when the body is stuck or hurt? Practice caves only (made up by chance, not from my world).

    judge.py make N SEED FILE   N caves: freeze the moment the body would call, then play every option out, 4 times each  (hurt: also moments of low life)
    judge_ask.py                asks the models and scores their choices

Worth of an option = new land seen until that trip ends - (what an average trip would have shown in the same time), so "leave now" is 0.
New land stands for hearts: they are too rare to count (about one in 35 000 tiles). Dying costs two more minutes.
"""
import copy, json, os, sys, time
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import numpy as np
from concurrent.futures import ProcessPoolExecutor
import exam, skills
from atlas import MID
from body import Body, Book
from world import DARK, EMPTY, SOLID, WATER, Intent, PICK, TORCH
HERE = os.path.dirname(os.path.abspath(__file__)); FILE = os.path.join(HERE, sys.argv[4] if len(sys.argv) > 4 else "judge.json"); WAY, TIMES, LONG = 120, 4, 240
STUCK = {"A": "leave now: mirror home, then another cave", "B": "tunnel left, up to 25 tiles, then look on", "C": "tunnel right, up to 25 tiles, then look on", "D": "shaft straight down, up to 25 tiles, then look on", "F": "look at the known cave once more"}
HURT = {"A": "leave now: mirror home (heals), then another cave", "B": "go on looking at once", "C": "stand still for 60 s to heal a little, then go on"}


def seen(b): return int((b.atlas.lit > 0).sum())


def land_of(seed, w=440, h=400):
    """A big piece of earth with many caves; I start in a closed one near the middle. (In the small exam worlds the edge was too near: digging there could win nothing.)"""
    g = np.random.default_rng(seed)
    while True:
        k = np.full((w, h), SOLID, np.int8); wall = np.zeros((w, h), bool)
        for i in range(2):
            for j in range(2):
                a, b = exam.cave(int(g.integers(1 << 30)), w // 2 + 8, h // 2 + 8); x, y = i * (w // 2 - 4), j * (h // 2 - 4); p, q = min(w, x + a.shape[0]) - x, min(h, y + a.shape[1]) - y
                m = a[4:p - 4, 4:q - 4]; k[x + 4:x + p - 4, y + 4:y + q - 4] = m; wall[x + 4:x + p - 4, y + 4:y + q - 4] = b[4:p - 4, 4:q - 4]
        stand, part, sizes = exam.rooms(k); x, y = np.nonzero(stand); fine = (sizes[part[x, y]] > 300) & (sizes[part[x, y]] < 9000) & (abs(x - w / 2) < w / 4) & (abs(y - h / 2) < h / 4)
        if fine.any():
            i = int(g.choice(np.nonzero(fine)[0])); return exam.World(k, wall, (int(x[i]), int(y[i])), seed, 2.0)


def true_land_of(seed, w=440, h=400):
    """The same with the shape of real caves (practice_land.npz, see real_land.py). Only averages may come out of this: no map, no place."""
    z = np.load("E:/Claude Play Games/ground/practice_land.npz"); g = np.random.default_rng(seed); K, W = z["k"], z["wall"]
    while True:
        x, y = int(g.integers(60, K.shape[0] - w - 60)), int(g.integers(0, K.shape[1] - h)); k, wall = K[x:x + w, y:y + h].copy(), W[x:x + w, y:y + h].copy()
        if g.random() < .5: k, wall = k[::-1].copy(), wall[::-1].copy()
        k[:4] = k[-4:] = SOLID; k[:, :4] = k[:, -4:] = SOLID
        stand, part, sizes = exam.rooms(k); a, b = np.nonzero(stand); fine = (sizes[part[a, b]] > 300) & (sizes[part[a, b]] < 9000) & (abs(a - w / 2) < w / 4) & (abs(b - h / 2) < h / 4)
        if fine.any():
            i = int(g.choice(np.nonzero(fine)[0])); return exam.World(k, wall, (int(a[i]), int(b[i])), seed, 2.0)


def ground(b):
    """Digging needs a floor: first off the rope."""
    if b.rope or not b.s.ground:
        yield from skills.go(b, lambda found: min((q for q in found if not q[2]), key=lambda q: found[q][0], default=None), 15, far=45)


def tunnel(b, side, n=25):
    """Straight on through the earth. Ends when much new land shows, or when digging fails."""
    yield from ground(b); was = seen(b); x0 = b.s.x; end = b.s.t + 90; bad = 0; lamp = b.s.x
    while abs(b.s.x - x0) < n and b.s.t < end and bad < 4:
        ok = yield from skills.dig(b, (round(b.s.x), round(b.s.y), 0), side, 2); bad = 0 if ok == "done" else bad + 1
        if abs(b.s.x - lamp) > 7:
            lamp = b.s.x; yield from skills.torch(b)
        if seen(b) > was + 500 or len([h for h in b.hearts if h[2] > 2]):
            break


def shaft(b, n=25):
    yield from ground(b); was = seen(b); y0 = b.s.y; end = b.s.t + 90; k = 0; lamp = b.s.y; b.free = False
    while b.s.y - y0 < n and b.s.t < end and seen(b) < was + 500:
        k += 1; yield Intent(slot=PICK, aim=((-.6, 0, .6)[k // 12 % 3], .5), use=b.s.slot == PICK)
        if b.s.y - lamp > 7 and b.s.ground:
            lamp = b.s.y; yield from skills.torch(b); b.free = False
    b.free = True


def play(b, kind, pick):
    if kind == "stuck":
        if pick in "BC": yield from tunnel(b, -1 if pick == "B" else 1)
        if pick == "D": yield from shaft(b)
        b.atlas.dull[:] = False
    elif pick == "C":
        yield from skills.wait(60)
    yield from skills.hearts(b, LONG, 9)


def drive(b, skill, seconds, stop=lambda b: False):
    b.begun = False; b.end = None; end = b.s.t + seconds
    while b.tick(skill):
        if b.s.t > end: b.end = "time"; break
        if b.s.life <= 0 or b.io.w.dead: b.end = "dead"; break
        if b.s.moved: b.end = "home"; break
        if stop(b): b.end = "stop"; break
        b.io.wait(.04)
    skill.close(); return b.end


def picture(b, wide=40, high=24):
    """What the body knows, 2 x 2 tiles per sign."""
    c, r = int(b.s.x) + MID[0], int(b.s.y) + MID[1]; k = b.atlas.kind; rows = []
    for j in range(-high, high):
        row = ""
        for i in range(-wide, wide):
            q = k[c + 2 * i:c + 2 * i + 2, r + 2 * j:r + 2 * j + 2]; n = [(q == v).sum() for v in (EMPTY, SOLID, WATER)]
            row += "@" if i == 0 and j == -1 else "?" if (q == DARK).sum() > 2 else " #~"[int(np.argmax(n))]
        rows.append(row.rstrip("?") or "?")
    return "\n".join(rows)


def moment(seed):
    w = (true_land_of if "true" in sys.argv else land_of)(seed); air = float((w.k == EMPTY).mean()); b = Body(exam.Practice(w), Book()); hurt = seed % 3 == 0 and "hurt" in sys.argv
    end = drive(b, skills.hearts(b, 600, 9), 600, (lambda b: b.s.life < .5 * b.s.full and b.s.ground) if hurt else (lambda b: False)); t, land = b.s.t, seen(b); kind = "hurt" if end == "stop" else "stuck" if str(end).startswith("blocked: n") else None
    out = dict(seed=seed, air=air, end=end, t=round(t), land=land, kind=kind)
    if kind is None:
        return out
    s = b.s; k = b.atlas.kind; c, r = int(s.x) + MID[0], int(s.y) + MID[1]; bad = {}
    for q in b.book.rows:
        if q["end"] != "done" and q["skill"] != "go": bad[q["skill"]] = bad.get(q["skill"], 0) + 1
    out["facts"] = f"Life {s.life:.0f} of 180, potion {'ready' if s.t > b.potion and w.potions else 'not ready for %d s' % max(0, b.potion - s.t)} ({w.potions} left), rope {s.ropes}, torches {s.torches}, creatures in sight {len(s.foes)}. In this cave for {t:.0f} s, {land} tiles seen. I am {s.y - min(0, s.y) if False else 0:.0f}".rsplit(" I am", 1)[0] + f" Failed steps so far: {bad or 'none'}."
    out["map"] = "" if "true" in sys.argv else picture(b); out["options"] = STUCK if kind == "stuck" else HURT; out["tries"] = {}
    for pick in out["options"]:
        if pick == "A": continue
        rows = []
        for n in range(TIMES):
            c = copy.deepcopy(b); c.io.w.rnd = np.random.default_rng(1000 * seed + n); e = drive(c, play(c, kind, pick), LONG); rows.append((seen(c) - land, round(c.s.t - t), e))
        out["tries"][pick] = rows
    return out


def make(n, first):
    with ProcessPoolExecutor(13) as e:
        v = list(e.map(moment, range(first, first + n)))
    rate = sum(q["land"] for q in v) / sum(q["t"] + WAY for q in v)                         # tiles per second of an average trip, the way there counted
    for q in v:
        if q["kind"]:
            q["worth"] = {"A": 0, **{p: [round(l - rate * (t + (120 if e == "dead" else 0))) for l, t, e in rows] for p, rows in q["tries"].items()}}
    v = [q for q in v if q["kind"]]; json.dump(dict(rate=rate, moments=v), open(FILE, "w"))
    print(f"air {np.mean([q['air'] for q in v]):.0%}; rate {rate * 60:.0f} tiles a minute; {len(v)} moments: {sum(q['kind'] == 'stuck' for q in v)} stuck, {sum(q['kind'] == 'hurt' for q in v)} hurt")
    for q in [] if "true" in sys.argv else v:
        print(q["seed"], q["kind"], {p: (round(np.mean(w)), round(np.std(w) / TIMES ** .5)) if p != "A" else 0 for p, w in q["worth"].items()}, {p: "".join(str(e)[0] for _, _, e in r) for p, r in q["tries"].items()})
    for kind in ("stuck", "hurt"):
        u = [q for q in v if q["kind"] == kind]
        if u: print(kind, "mean", {p: round(np.mean([np.mean(q["worth"][p]) for q in u])) for p in u[0]["worth"]}, "best is", {p: sum(max(q["worth"], key=lambda z: np.mean(q["worth"][z])) == p for q in u) for p in u[0]["worth"]})


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["make"]: t = time.time(); make(int(a[1]), int(a[2]) if len(a) > 2 else 2000); print(f"{time.time() - t:.0f} s")
    else: print(__doc__)
