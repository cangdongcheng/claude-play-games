"""core/play_labels.py   Labels nobody had to draw: the player's own keys and pointer, read from their films' key logs. Offline only.

    play_labels.py                 count the moments of every film (player_05..09) -> play_labels.json
    play_labels.py sheet KIND N    contact sheets of N moments of KIND spread over the films (for checking by eye) -> scratch folder

A moment: {film, t, kind: attack|turn|flee|quiet, side: east|west|None, cursor: [east, up] tiles from the body, keys, ...}
The log (checked 20 Dec): rows {t, keys, mouse} at about 66 a second; keys are the game's action names (use, use2, left, right, jump,
smart = Smart Select (Shift), cursor = Smart Cursor (Ctrl), side1/side2 = hotbar 1/2 on the mouse's side buttons, heal, map, ...);
mouse is a share of the game picture from its middle (x right, y DOWN): film pixels (640 + 1280 mx, 360 + 720 my) on the
1280 x 720 film squeezed from 1920 x 1200, so tiles from the middle = (120 mx east, -75 my up). The camera keeps the body in the middle.

Kinds (general: what the hands did, never what the picture shows):
- attack: `use` pressed after at least .4 s of rest, Smart Select NOT held (Shift + use is the auto-picked tool on the world), the pointer
  within REACH tiles. Its side is the pointer's side. t = the press. NOT every attack is at a creature: see the check by eye in
  docs (trees, ore, walls, placing a block or torch are `use` too). `world` is a guess from the hands only: the pointer held still on one
  spot for the whole hold (digging and chopping) or the hold long and the pointer close below.
- turn: the walking direction reversed after at least 1 s one way. flee: a turn whose new direction is then held 2 s or more.
- quiet: 10 s with no use, no use2, no heal (standing or walking); its middle is the moment. Checked by eye: no creature on screen.
Hits taken are not in the log; quiet moments are kept only when the hearts' red does not fall over the 10 s (hearts_red on the film)."""
import json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = "E:/Claude Play Games/videos"
FILMS = ["player_05", "player_06", "player_07", "player_08", "player_09"]     # never player_04
HELD_OUT = "player_09"                                                        # never tuned on
TX, TY = 120.0, 75.0                     # tiles per unit of the log's mouse, across and down (1920 / 16, 1200 / 16)
REACH = 12.0                             # an attack's pointer farther than this is aiming a shot, not a swing (kept, flagged far)
OUT = os.path.join(HERE, "play_labels.json")
SCRATCH = "C:/Users/CANG_DONGCHENG/AppData/Local/Temp/claude/s/458659044268/scratchpad/enemy2"


def log(film):
    rows = [json.loads(l) for l in open(os.path.join(DIR, film + ".jsonl"), encoding="utf-8")]
    t = np.array([r["t"] for r in rows]); m = np.array([r["mouse"] or [0, 0] for r in rows], float)
    return t, [set(r["keys"]) for r in rows], m


def tiles(m): return [round(float(m[0] * TX), 1), round(float(-m[1] * TY), 1)]


def _runs(t, on):
    """(start index, end index) of each run where on[i] is true."""
    out = []; s = None
    for i, v in enumerate(on):
        if v and s is None: s = i
        if not v and s is not None: out.append((s, i - 1)); s = None
    if s is not None: out.append((s, len(on) - 1))
    return out


def moments(film):
    t, K, M = log(film); out = []
    use = [("use" in k) for k in K]; runs = _runs(t, use)
    last_end = -1e9
    for s, e in runs:
        if t[s] - last_end >= .4 and "smart" not in K[s]:
            j = min(e, s + 7)                                                     # the pointer about .1 s into the swing
            c = tiles(M[j]); d = math.hypot(*c); seg = M[s:e + 1] * [TX, TY]
            still = float(np.abs(seg - seg[0]).max()) < .6 if e > s else True
            out.append(dict(film=film, t=round(float(t[s]), 2), kind="attack", side="east" if c[0] >= 0 else "west", cursor=c,
                            dist=round(d, 1), hold=round(float(t[e] - t[s]), 2), far=d > REACH, still=still,
                            world=bool(still and t[e] - t[s] > .8), keys=sorted(K[s])))
        last_end = t[e]
    # turns and flees: the walking direction (the last of left/right held)
    dirs = np.array([("right" in k) - ("left" in k) for k in K]); cur = 0; since = 0.0
    for i in range(1, len(t)):
        d = dirs[i]
        if d == 0 or d == cur: continue
        if cur != 0 and t[i] - since >= 1.0 and dirs[i - 1] != d:
            k = i
            while k + 1 < len(t) and dirs[k + 1] == d: k += 1
            held = t[k] - t[i]
            out.append(dict(film=film, t=round(float(t[i]), 2), kind="flee" if held >= 2.0 else "turn", side="east" if d < 0 else "west",
                            cursor=tiles(M[i]), held=round(float(held), 2), keys=sorted(K[i])))   # side: the way they turned FROM (what they left)
        if d != cur: cur, since = d, t[i]
    # quiet: 10 s windows with no use, use2, heal
    busy = np.array([bool(k & {"use", "use2", "heal"}) for k in K]); s0 = None
    for i in range(len(t)):
        if busy[i]: s0 = None; continue
        if s0 is None: s0 = t[i]
        if t[i] - s0 >= 10.0:
            mid = s0 + 5.0; j = int(np.searchsorted(t, mid))
            out.append(dict(film=film, t=round(float(mid), 2), kind="quiet", side=None, cursor=tiles(M[j]), start=round(float(s0), 2),
                            keys=sorted(K[j]), walking=bool(dirs[j] != 0)))
            s0 = None                                                             # windows do not overlap
    out.sort(key=lambda m: m["t"]); return out


# ---------------------------------------------------------------- the film's pictures
def frames_at(film, times, before=(.2, .1, 0.0)):
    """{t: [pictures at t - b for b in before]} (RGB 1280 x 720), decoded once in time order (one seek a moment)."""
    import av
    c = av.open(os.path.join(DIR, film + ".mkv")); s = c.streams.video[0]; out = {}
    for T in sorted(times):
        want = [T - b for b in before]; got = []; k = 0
        c.seek(int(max(0, want[0] - 1.5) / s.time_base), stream=s, backward=True)
        prev = None
        for fr in c.decode(s):
            ft = float(fr.pts * s.time_base)
            while k < len(want) and ft >= want[k] - .017:
                got.append(fr.to_ndarray(format="rgb24")); k += 1
            if k >= len(want): break
        out[T] = got
    c.close(); return out


def hearts_red(a):
    """Red of the life hearts (top right of the squeezed film): the sum of strongly red pixels; falls when a hit is taken."""
    h = a[8:45, 1000:1270].astype(int); return int(((h[..., 0] > 150) & (h[..., 1] < 90) & (h[..., 2] < 90)).sum())


def mark(a, c, col=(0, 255, 0)):
    """A copy with a cross at the pointer (tiles east, up) and a ring 6 tiles round the body."""
    from PIL import Image, ImageDraw
    im = Image.fromarray(a); d = ImageDraw.Draw(im)
    x, y = 640 + c[0] * 1280 / TX, 360 - c[1] * 720 / TY
    d.line([x - 9, y, x + 9, y], fill=col, width=2); d.line([x, y - 9, x, y + 9], fill=col, width=2)
    rx, ry = 6 * 1280 / TX, 6 * 720 / TY; d.ellipse([640 - rx, 360 - ry, 640 + rx, 360 + ry], outline=(255, 255, 0))
    return im


def sheet(picks, name, crop=(256, 120, 1024, 600), lift=True):
    """2 x 2 crops with the pointer marked, numbered, saved as SCRATCH/name_k.png."""
    from PIL import Image, ImageDraw
    os.makedirs(SCRATCH, exist_ok=True); by = {}
    for i, m in enumerate(picks): by.setdefault(m["film"], []).append((i, m))
    pics = {}
    for film, ms in by.items():
        fr = frames_at(film, [m["t"] for _, m in ms], before=(0.0,))
        for i, m in ms: pics[i] = fr[m["t"]][0]
    paths = []
    for k in range(0, len(picks), 4):
        W, H = crop[2] - crop[0], crop[3] - crop[1]; S = Image.new("RGB", (2 * W, 2 * H))
        for j, i in enumerate(range(k, min(k + 4, len(picks)))):
            a = pics[i].astype(np.float32)
            if lift: a = np.sqrt(a / 255) * 255
            im = mark(a.astype(np.uint8), picks[i]["cursor"]).crop(crop); dr = ImageDraw.Draw(im)
            dr.text((4, 4), f"#{i} {picks[i]['film'][-2:]} t={picks[i]['t']}", fill=(255, 0, 255))
            S.paste(im, ((j % 2) * W, (j // 2) * H))
        p = os.path.join(SCRATCH, f"{name}_{k // 4:02d}.png"); S.save(p); paths.append(p)
    return paths


def spread(ms, n, seed=0):
    rng = np.random.default_rng(seed); out = []
    per = {f: [m for m in ms if m["film"] == f] for f in FILMS}; per = {f: v for f, v in per.items() if v}
    k = n // len(per); extra = n - k * len(per)
    for i, (f, v) in enumerate(per.items()):
        want = min(len(v), k + (i < extra)); idx = sorted(rng.choice(len(v), want, replace=False)); out += [v[j] for j in idx]
    return out


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "sheet":
        kind, n = sys.argv[2], int(sys.argv[3]); allm = json.load(open(OUT))["moments"]
        picks = spread([m for m in allm if m["kind"] == kind and not m.get("far")], n)
        json.dump(picks, open(os.path.join(SCRATCH, f"picks_{kind}.json"), "w"), indent=0)
        print("\n".join(sheet(picks, kind)))
    else:
        allm = []
        for f in FILMS:
            ms = moments(f); allm += ms
            c = {k: sum(m["kind"] == k for m in ms) for k in ("attack", "turn", "flee", "quiet")}
            print(f, c, "attacks near:", sum(1 for m in ms if m["kind"] == "attack" and not m["far"]))
        json.dump(dict(how=__doc__.split("\n")[0], moments=allm), open(OUT, "w"))
