"""core/eye_film.py   What the user's Eye of Cthulhu fight (player_09, 19 Dec) shows, read from its pictures and its key log. Offline only.

    python -X utf8 eye_film.py              the film's numbers (fight length, firing share, hits, dash period, aim) -> printed, and eye_film.json
    (the finder was scored by eye on 28 frames: see eye_results.md)

The film was taken at 1920x1200 and squeezed to 1280x720: one game point is 2/3 of a film pixel across and 0.6 down. At zoom 1 a tile
is 16 game points, so 10.67 film pixels across and 9.6 down. The mouse in the key log is a share of the game picture seen from its middle
(watch_player.line), so in film pixels it is (640 + 1280 mx, 360 + 720 my). The camera keeps the player in the middle (game).
"""
import json, math, os, sys
import numpy as np
from PIL import Image

FILM = "E:/Claude Play Games/videos/player_09"
SX, SY = 1280 / 1920, 720 / 1200                 # film pixels per game point, across and down
TILE_X, TILE_Y = 16 * SX, 16 * SY                # film pixels per tile
MID = (640, 360)                                 # the player, in film pixels (the camera follows them; a jump moves it a little)
BAR = (490, 789, 686, 690)                       # the boss bar's fill in a 1280x720 frame: x from, x to, rows (measured on 3 frames: 2767, 1789, 512 of 2800)
HEARTS = (1085, 16.0, (17, 33))                  # first heart's x, pixels from one heart to the next, the two rows' y (measured)


def frames(t0, t1, step):
    """(t, RGB array) every `step` seconds of the film."""
    import av
    c = av.open(FILM + ".mkv"); s = c.streams.video[0]; c.seek(int(max(0, t0 - 1) / s.time_base), stream=s, backward=True); want = t0
    for fr in c.decode(s):
        t = float(fr.pts * s.time_base)
        if t >= want - 1e-3:
            yield t, fr.to_ndarray(format="rgb24"); want += step
        if t > t1: break
    c.close()


def boss_share(a):
    """Share of the Eye's life left, from the red of its bar; None when no bar is shown. The number in its middle hides
    x 615-668: an end there is read as the last red before the text (at worst 0.18 of the bar too little)."""
    x0, x1, y0, y1 = BAR; r = a[y0:y1, x0:x1 + 1].astype(int).mean(0)
    red = (r[:, 0] > 50) & (r[:, 1] < .45 * r[:, 0])
    if red[:20].mean() < .5 and red.sum() < 3: return None
    k = np.nonzero(red)[0]
    return float((k.max() + 1) / (x1 - x0 + 1)) if len(k) else 0.0


def hearts(a):
    """Full hearts lit, of 20 (each 20 life for this character, 400 in all): a heart counts when its middle is bright red."""
    x0, dx, rows = HEARTS; n = 0
    for y in rows:
        for i in range(10):
            p = a[y - 2:y + 3, int(x0 + i * dx + 6) - 2:int(x0 + i * dx + 6) + 3].reshape(-1, 3).astype(int).mean(0)
            n += p[0] > 170 and p[1] < 120
    return int(n)


def find_eye(a, last=None):
    """Where the Eye of Cthulhu is in a 1280x720 frame (film pixels), or None. Its sclera is a big blob of pale beige
    (R > G > B, R 130-235, R - B 20-90): brighter than the night, redder than rain and text; when burning, orange. Torches,
    sparks and the campfire are orange too but small: the blob must fill 350 pixels of a 60x60 block.
    Counted on 12-pixel cells; the densest 5x5 block of cells wins if it holds enough. The bottom bar, hearts, map and hotbar are masked."""
    r, g, b = (a[..., i].astype(int) for i in range(3))
    m = (r > 130) & (r < 240) & (g > .70 * r) & (g < .97 * r) & (b > .55 * r) & (b < g) & (r - b > 20) & (r - b < 95)
    m |= (r > 170) & (g > .35 * r) & (g < .75 * r) & (b < .45 * r)              # burning (On Fire! from Flaming Arrows) it turns orange
    m[:70] = False; m[675:] = False; m[:200, 1050:] = False
    s = 12; h, w = m.shape; cells = m[:h // s * s, :w // s * s].reshape(h // s, s, w // s, s).sum((1, 3))
    p = np.pad(cells, 2); blk = sum(p[2 + j:p.shape[0] - 2 + j, 2 + i:p.shape[1] - 2 + i] for j in range(-2, 3) for i in range(-2, 3))
    y, x = np.unravel_index(int(blk.argmax()), blk.shape)
    if blk[y, x] < 350: return None
    ys, xs = np.nonzero(m[max(0, (y - 2) * s):(y + 3) * s, max(0, (x - 2) * s):(x + 3) * s])
    return float(xs.mean() + max(0, (x - 2) * s)), float(ys.mean() + max(0, (y - 2) * s)), int(blk[y, x])


def keylog():
    return [json.loads(l) for l in open(FILM + ".jsonl", encoding="utf-8")]


ICON = (678, 700, 468, 492)                      # the head at the bar's left end: an eye in phase 1, a mouth in phase 2


def read(t0=560.0, t1=676.0, step=1 / 6):
    """One pass over the fight: boss share, hearts, the Eye's place, and its phase (the bar's icon against a phase 1 and a phase 2 picture
    taken from this film at 590 s and 660 s, which I looked at), 6 times a second."""
    y0, y1, x0, x1 = ICON; ref = [next(frames(t, t + 1, 1))[1][y0:y1, x0:x1].astype(int) for t in (590.0, 660.0)]
    out = []
    for t, a in frames(t0, t1, step):
        ic = a[y0:y1, x0:x1].astype(int); ph = 1 + int(np.abs(ic - ref[1]).mean() < np.abs(ic - ref[0]).mean())
        out.append(dict(t=round(t, 3), boss=boss_share(a), hearts=hearts(a), eye=find_eye(a), phase=ph))
    return out


def summary(rows, keys):
    on = [r for r in rows if r["boss"] is not None]
    t0, t1 = on[0]["t"], on[-1]["t"]
    p2 = next((r["t"] for r in on if r.get("phase") == 2), None)          # the bar's share cannot say: 0.42-0.60 lies under its number
    k = [l for l in keys if t0 <= l["t"] <= t1]; n = len(k)
    share = lambda key: sum(key in l["keys"] for l in k) / n
    jumps = sum(1 for a, b in zip(k, k[1:]) if "jump" in b["keys"] and "jump" not in a["keys"])
    turns = 0; side = 0
    for l in k:
        s = ("right" in l["keys"]) - ("left" in l["keys"])
        if s and s != side: turns += side != 0; side = s
    hs = [r["hearts"] for r in on]; drops = [(r["t"], a - r["hearts"]) for a, r in zip(hs, on[1:]) if r["hearts"] < a]
    # the Eye's distance from me (the screen's middle), tiles; its dashes cannot be told from my own running on the film (the camera follows
    # me at up to 11 tiles a second and I do not know my speed from pixels), so only its close passes are counted: under 5 tiles, 0.6 s apart
    tr = [(r["t"], math.hypot((r["eye"][0] - MID[0]) / TILE_X, (r["eye"][1] - MID[1]) / TILE_Y), (r["eye"][1] - MID[1]) / TILE_Y) for r in on if r["eye"]]
    dashes = []
    for a, b, c in zip(tr, tr[1:], tr[2:]):
        if b[1] < 5 and b[1] <= a[1] and b[1] <= c[1] and (not dashes or b[0] - dashes[-1] > .6): dashes.append(b[0])
    return dict(start=t0, end=t1, seconds=round(t1 - t0, 1), phase2_at=p2 and round(p2 - t0, 1), phase2_seconds=p2 and round(t1 - p2, 1),
                fire_share=round(share("use"), 3), left=round(share("left"), 3), right=round(share("right"), 3), jumps=jumps, jump_every=round((t1 - t0) / max(1, jumps), 1),
                turns=turns, down=round(share("down"), 3), heal_presses=sum(1 for a, b in zip(k, k[1:]) if "heal" in b["keys"] and "heal" not in a["keys"]),
                hearts_start=hs[0], hearts_low=min(hs), hearts_end=hs[-1], heart_drops=len(drops), hearts_lost=sum(d for _, d in drops),
                eye_seen=round(len(tr) / len(on), 3), eye_dist_median=round(float(np.median([q[1] for q in tr])), 1), eye_above_median=round(-float(np.median([q[2] for q in tr])), 1),
                close_passes=[round(t - t0, 1) for t in dashes])


def aim(rows, keys):
    """Angle between the mouse (from the player) and the Eye (from the player), in game space, at frames where the bow is in use and the Eye is seen;
    and how far ahead of the Eye the pointer was along the Eye's motion (tiles)."""
    out = []; ks = [l["t"] for l in keys]
    for r in rows:
        if not r["eye"] or r["boss"] is None: continue
        i = min(len(keys) - 1, int(np.searchsorted(ks, r["t"]))); l = keys[i]
        if "use" not in l["keys"]: continue
        mx, my = l["mouse"][0] * 1920 / 16, l["mouse"][1] * 1200 / 16                   # tiles from the middle
        ex, ey = (r["eye"][0] - MID[0]) / TILE_X, (r["eye"][1] - MID[1]) / TILE_Y
        d = math.degrees(math.atan2(my, mx) - math.atan2(ey, ex)); d = (d + 180) % 360 - 180
        out.append(dict(t=r["t"], ang=d, eye_dist=math.hypot(ex, ey), mouse_dist=math.hypot(mx, my), miss=math.hypot(mx - ex, my - ey)))
    return out


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__)); keys = keylog()
    cache = os.path.join(here, "eye_film.json")
    if not os.path.exists(cache):
        rows = read()
        with open(cache, "w") as f: json.dump(rows, f)
    rows = json.load(open(cache))
    s = summary(rows, keys); print(json.dumps(s, indent=1))
    a = aim(rows, keys)
    if a:
        ang = np.abs([q["ang"] for q in a]); miss = [q["miss"] for q in a]
        print("aim frames", len(a), "angle |mouse-eye| median %.1f deg, 80%% under %.1f; pointer-to-eye median %.1f tiles; eye distance median %.1f tiles"
              % (np.median(ang), np.percentile(ang, 80), np.median(miss), np.median([q["eye_dist"] for q in a])))
