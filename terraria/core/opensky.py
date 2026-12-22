"""core/opensky.py   Am I under the open sky? For a body on a surface task (23 Dec 2026: a walk east followed a cave mouth into a hill).

    r = read(a)            a: full RGB picture -> dict(state, over, least, back, why)
        state   "open" | "under" | "unknown"
        over    tiles of rock (or a cave's back wall: the map does not tell them apart) over my head before the sky; None = no sky over me on the map
        least   True: `over` is a lower bound (part of it lies under my own map icon, or no sky is seen above)
        back    {"west": n, "east": n}  tiles to the nearest open sky at my own height, None = none on the map
        why     what it rests on
    w = Walk(); w.read(v, way, x)      v: the view (v["sky"] = read(picture), v["t"], v["x"] in points), x: my place now in tiles
        -> None, or dict(over, back, say) when a walk that BEGAN under the open sky has been under a roof for two readings running
    from_world(solid, sky, a, b, ft)   the same dict from a simulated world
    opensky.py score tune|held         opensky.py time          (truth: ../knowledge/opensky_truth.json)

Rests on the MINIMAP (groundline._map: tile data, sky drawn blue by day and by night alike), so the hour does not matter; the main view
is asked only about the ~10 tiles over my head that my own map icon hides (black there = rock; not asked when all is black).
A living tree: rock-like over me, but the sky comes down to my height within FEW tiles beside me: still the surface.
Unknown: no minimap (menu, black screen). Blind: the map's default zoom only; the first ~10 tiles into a hill when the
rock over me is lit; a cave above the surface level with no back wall would be drawn as sky (not met in the pictures)."""
import json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
import groundline as G, minimap as M

FEW = 4                          # tiles: an overhang, a trunk, a canopy's edge up to this is still the surface
SKY_RUN = 3                      # rows of sky in a row that count as the sky (a gap in leaves is less)
BLACK = 3                        # brightest channel: no light at all (the night's backdrop is 12-34 on the looks of 23 Dec)
HEAD = 24 / 1080.0               # my head's top above the picture's centre
ICON = 10                        # rows over my head that my map icon can hide


def _black_over(a):
    """Tiles of black in a row over my head within the icon's ICON rows, or None when the whole picture is too black to tell."""
    H, W = a.shape[:2]; t = W / 120.0
    if np.percentile(a[int(.1 * H):int(.5 * H):8, int(.05 * W):int(.8 * W):8].max(2), 90) < 4 * BLACK: return None
    best = run = 0
    for i in range(ICON + 4):
        y1 = int((.5 - HEAD) * H - i * t); b = a[max(0, int(y1 - t)):y1, int(W / 2 - 1.5 * t):int(W / 2 + 1.5 * t)].max(2)
        run = run + 1 if b.size and np.median(b) <= BLACK else 0; best = max(best, run)
    return best


def _beside(sky, hid, row, c0, s):
    """Tiles from my column to the nearest open sky at my height on one side, and how many of them the map really shows as not sky."""
    W = sky.shape[1]; solid = 0; c = c0 + s
    while 0 <= c < W:
        if sky[row - 3:row + 1, c].sum() >= 2: return abs(c - c0), solid
        solid += not hid[row - 3:row + 1, c].all(); c += s
    return None, solid


def read(a):
    m = G._map(a) if a is not None else None
    if m is None: return dict(state="unknown", over=None, least=True, back={"west": None, "east": None}, why="no minimap on the picture")
    cols, nu, g, _, _ = m; sky = g == M.SKY; hid = g == M.OTHER; c0 = G.SPAN; head = nu - 2
    overs = []
    for c in (c0 - 1, c0, c0 + 1):
        n = 0; r = head; got = None
        while r >= SKY_RUN:
            if sky[r - SKY_RUN + 1:r + 1, c].all(): got = n; break
            n += not hid[r, c]; r -= 1
        overs.append((got, n))
    sure = [n for n, _ in overs if n is not None]; none = not sure
    over = min(sure) if sure else min(n for _, n in overs)
    black = _black_over(a); by = {w: _beside(sky, hid, nu, c0, s) for w, s in (("west", -1), ("east", 1))}
    back = {w: d for w, (d, _) in by.items()}
    rock = [n for d, n in by.values() if d is not None]; shut = min(rock) if rock else 99
    out = dict(over=over, least=True, back=back)
    if black is not None and black > FEW: out["over"] = max(over, black) if over <= FEW else over + black
    if out["over"] <= FEW: return dict(out, state="open", why=f"the map's sky over my head, {'nothing' if not out['over'] else str(out['over']) + ' tiles'} seen between")
    if shut > FEW or (black or 0) > FEW:
        return dict(out, state="under", why=("no sky over me on the map" if none else f"{out['over']}+ tiles between my head and the map's sky")
                    + (f", {black} black tiles over my head" if (black or 0) > FEW else "") + ", no sky at my height within " + (f"{min(d for d in back.values() if d is not None)} tiles" if rock else "the map"))
    return dict(out, state="open", why=f"{out['over']} tiles of something over me, but the sky comes down to my height beside me (a tree, an edge)")


def from_world(solid, sky, a, b, ft, x0=-10 ** 9, x1=10 ** 9):
    """read()'s dict from a simulated world: solid(c, r), sky(c, r) = nothing solid from r up; my columns a..b, ft the row above my floor."""
    head = ft + 3; n = 0
    if not any(sky(c, head) for c in (a, b)):
        n = min(sum(bool(solid(c, r)) for r in range(head, head + 60)) for c in (a, b))
    back = {}
    for w, c0, s in (("west", a, -1), ("east", b, 1)):
        back[w] = next((d for d in range(1, G.SPAN) if x0 <= c0 + s * d < x1 and sky(c0 + s * d, ft + 1)), None)
    near = min([d for d in back.values() if d is not None], default=99)
    return dict(state="under" if n > FEW and near > FEW else "open", over=n, least=False, back=back, why="the world's tiles")


class Walk:
    """What holds.Go asks: has this walk left the surface? Armed by its first open reading; two readings running decide."""
    def __init__(self): self.t = self.last = self.open_x = self.said = None; self.n = 0; self.why = ""

    def read(self, v, way, x):
        r = (v or {}).get("sky")
        if not r or v.get("t") == self.t: return self.said
        self.t = v.get("t"); at = v.get("x", x * G.POINTS) / G.POINTS; s = 1 if way == "east" else -1
        if r["state"] == "open": self.open_x, self.n, self.said = at, 0, None
        elif r["state"] == "under" and self.open_x is not None:
            self.n += 1
            if self.n >= 2:
                b = r["back"].get("west" if s > 0 else "east"); gone = max(0, round((x - self.open_x) * s))
                b = max(gone, round(b + (x - at) * s)) if b is not None else gone
                self.said = dict(over=r["over"], back=b, gone=gone, say=f"{r['why']}; two readings running")
        return self.said                                          # unknown: nothing changes


def _pic(k):
    import glob
    from PIL import Image
    p = os.path.join(HERE, "runs", k + "_look.png") if len(k) > 8 else glob.glob(os.path.join(HERE, "runs", "groundline", f"claude78_{k}_*.png"))[0]
    return np.asarray(Image.open(p).convert("RGB"))


def score(split, say=print):
    T = json.load(open(os.path.join(HERE, "..", "knowledge", "opensky_truth.json"), encoding="utf-8"))[split]; tot = {}
    for k, lab in T.items():
        r = read(_pic(k)); want = lab.split()[0]; g = want + (" night" if "night" in lab else "")
        res = r["state"] if want == "shaft" else "right" if r["state"] == {"none": "unknown"}.get(want, want) else "unknown" if r["state"] == "unknown" else "WRONG"
        tot.setdefault(g, {}).setdefault(res, 0); tot[g][res] += 1
        say(f"{res:8s}{k:18s}{lab:34s}{r['state']:8s} over {r['over']} back {r['back']['west']}/{r['back']['east']}  {r['why']}")
    say(split, json.dumps(tot)); return tot


def cost(say=print):
    a = _pic("20261223_022835"); b = _pic("20261223_020725"); read(a); t = time.perf_counter()
    for _ in range(10): read(a); read(b)
    say(f"{(time.perf_counter() - t) / 20 * 1000:.1f} ms a picture, by itself")


if __name__ == "__main__":
    import ctypes
    if os.name == "nt": ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    if sys.argv[1:2] == ["score"]: score(sys.argv[2])
    if sys.argv[1:2] == ["time"]: cost()
