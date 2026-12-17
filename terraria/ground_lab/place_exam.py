"""Builds the memory of ../place.py from film pictures and tests it on others.

    place_exam.py exam              memory from some films, questions from LATER films and from the live pictures of the next day (the other way
                                    round is unfair: the game never forgets a place, so an old minimap that lacks one is a contradiction)
    place_exam.py build OUT.npz     the memory for playing, from all films and all live pictures

The stitching never sees the truth: one picture taken just after waking up is called 0, 0, every other one must find its own place or
stays out. The truth (fine.json, live_exam.py's grids against a copy of the world file) is only the answer sheet afterwards.
"""
import os, sys; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import glob, json, tempfile, time
import numpy as np
from PIL import Image
import place as P

D = "E:/Claude Play Games/ground/"; BED = 2161.5, 305.3     # the bed stands at 2159..2162, 305 in the world; 14 times the films show me waking up here, to the tenth of a tile
CAVE, SURE = 25, 60                                        # so many tiles below the bed begins "cave"; what the sheet needs to count as truth
KEPT = os.path.join(tempfile.gettempdir(), "place_sheet.json")       # the sheet needs half a second per picture: done once
WOKE = "08_1344.jpg"                                        # the mirror has just brought me home
fine = {n: (v[0] + 60 - BED[0], v[1] + 33.4 - BED[1]) for n, v in json.load(open(D + "fine.json")).items()}
film = lambda n: n.rsplit("_", 1)[0]
picture = lambda n: np.asarray(Image.open(D + ("live/" if n.endswith("png") else "frames/") + n).convert("RGB"))


def films(*names):
    """All pictures of these films, also those whose place nobody knows"""
    return [n for n in sorted(os.listdir(D + "frames")) if film(n) in names]


class Sheet:
    """The answer sheet: my minimap laid over the world file, coloured with what the pictures show. fine.json alone is not good enough: it fits
    edges, and in a shaft it slid up to 8 tiles along the wall (seen by drawing the true tiles over the pictures). It only teaches the colours here."""
    X, Y, W, H = 1500, 130, 1160, 670

    def __init__(self):
        self.known = json.load(open(KEPT)) if os.path.exists(KEPT) else {}; self.F = None

    def paint(self):
        w = np.load(D + "world.npz"); X, Y, W, H = self.X, self.Y, self.W, self.H; k, wall, wet, drink = (w[n][X:X + W, Y:Y + H].T.astype(int) for n in ("kind", "wall", "wet", "drink"))
        code = np.where(k >= 0, k + 1000, np.where(wet > 100, 3000 + drink, np.where(wall > 0, wall + 5000, np.where(np.arange(Y, Y + H)[:, None] < 360, 9000, 9001))))
        u, inv = np.unique(code, return_inverse=True); inv = inv.reshape(code.shape); total = np.zeros((len(u), len(P.COLOURS))); n = np.zeros(len(u))
        for name in sorted(fine)[::9]:
            m = P.cut(picture(name))
            if m is not None:
                x, y = (round(v + b) - o - c for v, b, o, c in zip(fine[name], BED, (X, Y), P.ME)); see = (m.astype(int).sum(2) > P.DIM) & ~P.HIDDEN; c = inv[y:y + m.shape[0], x:x + m.shape[1]]
                np.add.at(total, c[see], P.kinds(m, see)[:, see].T); np.add.at(n, c[see], 1)
        u = (total / np.maximum(n, 1)[:, None])[inv].transpose(2, 0, 1).astype(np.float32); u -= u.mean((1, 2), keepdims=True); self.shape = 896, 1400; self.F = np.fft.rfft2(u, self.shape)

    def where(self, name):
        """(x, y, lead) from the place where I wake up, or None: no land to see, or the sheet itself is not sure (its wrong places led by 31 at most)"""
        if name not in self.known:
            self.known[name] = self.find(picture(name)); json.dump(self.known, open(KEPT, "w"))
        if WOKE not in self.known:
            self.known[WOKE] = self.find(picture(WOKE))
        q, zero = self.known[name], self.known[WOKE]; return (q[0] - zero[0], q[1] - zero[1], q[2]) if q and q[2] > SURE else None

    def find(self, p):
        m = P.cut(p)
        if m is None:
            return None
        if self.F is None:
            self.paint()
        see = (m.astype(int).sum(2) > P.DIM) & ~P.HIDDEN; s = np.fft.irfft2((np.conj(np.fft.rfft2(P.kinds(m, see), self.shape)) * self.F).sum(0), self.shape)[:self.H - m.shape[0], :self.W - m.shape[1]]
        j, i = np.unravel_index(int(s.argmax()), s.shape); best = s[j, i]; s[max(0, j - 6):j + 7, max(0, i - 6):i + 7] = -1e9
        return float(i + self.X + P.ME[0] - BED[0]), float(j + self.Y + P.ME[1] - BED[1]), float(best - s.max())


def stitch(names, sure=1.5, rounds=3):
    """The memory out of these pictures, without any truth. Returns it and the places it chose."""
    q = P.Place(None); q.learn(picture(WOKE), 0, 0); chose = {}; left = list(names)
    for r in range(rounds):
        before = len(chose)
        for k in range(0, len(left), 12):
            found = [(n, p, q.look(p)) for n, p in ((n, picture(n)) for n in left[k:k + 12])]
            for n, p, a in found:
                if a is not None and a[2] >= sure and a[4] >= P.FITS:
                    q.learn(p, a[0], a[1]); chose[n] = a[:2]
        left = [n for n in left if n not in chose]; print("round", r, "pictures that found their place", len(chose), "left", len(left), "memory", *(int(a - b) for a, b in zip(q.box(), (P.WEST, P.UP) * 2)), flush=True)
        if len(chose) == before:
            break
    return q, chose


def wrongs(chose, true):
    """How good was the stitching?"""
    d = np.array([(chose[n][0] - true[n][0], chose[n][1] - true[n][1]) for n in chose if true.get(n)]); far = np.abs(d).max(1)
    return f"{len(d)} pictures stitched, middle error {np.median(d, 0).round(2)}, within 2 tiles {(far <= 2).sum()}, wrong by {sorted(far[far > 2].round(1).tolist())}"


def answers(q, names, true, title):
    """Asks for every picture; the sheet knows the place or (None) shows no land"""
    rows = {"surface": [], "cave": [], "no truth": []}; spent = []
    for n in names:
        p = picture(n); t = time.perf_counter(); a = q.where(p); spent.append(time.perf_counter() - t); b = true.get(n)
        rows["no truth" if not b else "cave" if b[1] > CAVE else "surface"].append((n, a, max(abs(a[0] - b[0]), abs(a[1] - b[1])) if a and b else None))
    for place, r in rows.items():
        far = [x[2] for x in r if x[2] is not None]; bad = [(x[0], x[1][:2], round(x[2], 1)) for x in r if x[2] is not None and x[2] > 2]; said = sum(x[1] is not None for x in r)
        if r:
            print(f"{title}, {place}: {len(r)} pictures, answers {said} ({100 * said / len(r):.1f} %)" + (f", within 2 tiles {len(far) - len(bad)}, wrong {bad}" if place != "no truth" else f": {[(x[0], x[1][:2], x[1][2]) for x in r if x[1]]}"))
    print(f"{title}: {np.median(spent):.3f} s per picture, worst {max(spent):.3f}", flush=True)


def strangers(q, names, true):
    """The hard question: everything I see here is cut out of the memory first, so every answer is wrong."""
    rgb, votes, leads = q.rgb.copy(), q.votes.copy(), []
    for n in names:
        if true.get(n):
            x, y = P.WEST + round(true[n][0]), P.UP + round(true[n][1]); cut = slice(max(0, y - P.ME[1] - 8), y + P.ME[1] + 9), slice(max(0, x - P.ME[0] - 8), x + P.ME[0] + 9)
            q.votes[cut] = 0; q.rgb[cut] = 0; q.ready = None; a = q.look(picture(n)) if q.votes.any() else None; q.votes[cut] = votes[cut]; q.rgb[cut] = rgb[cut]; q.ready = None
            if a:
                leads.append((a[2], round(a[3]), round(a[4], 2), round(a[5]), n))
    leads.sort(reverse=True); print(f"strange places: {len(leads)} pictures, answers (all wrong) {sum(a[0] >= 1 and a[2] >= P.FITS for a in leads)}; highest sure, lead, share that fits, points:", leads[:12], flush=True)


if __name__ == "__main__":
    live = [os.path.basename(f) for f in sorted(glob.glob(D + "live/*.png"))]; sheet = Sheet()
    if sys.argv[1] == "build":
        names = films("07", "08", "09", "10", "fast_01", "fast_02") + live; q, chose = stitch(names); print(wrongs(chose, {n: sheet.where(n) for n in list(chose)[::5]})); q.save(sys.argv[2]); print(os.path.getsize(sys.argv[2]), "bytes")
    else:
        for known, asked in ((("07",), ("08",)), (("07", "08"), ("09", "10", "fast_01", "fast_02")), (("07", "08", "09", "10"), ("fast_01", "fast_02"))):
            test = films(*asked); true = {n: sheet.where(n) for n in test + live}
            q, chose = stitch(films(*known)); print("\nmemory from", known, "|", wrongs(chose, {n: sheet.where(n) for n in list(chose)[::5]}))
            for title, names in ((" ".join(asked), test), ("live, next day", live)):
                answers(q, names, true, title)
            strangers(q, test[::7], true)
