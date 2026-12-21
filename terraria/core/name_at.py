"""core/name_at.py   What is the thing under my pointer called? The game prints it (21 Dec quiz: I wrote "zombie" for every attacker;
the player: "you took a slime as zombies"; the film shows "Connor: 250/250" when my pointer lay on the Guide, claude_61 563-566 s).

    name_at(picture, pointer=None) -> (text or None, crop or None)
        picture: H x W x 3 (any 16:9 size); pointer: (x, y) pixels of the pointer (live: where the body put it; films: the key log).
        text: None always for now (see READING); crop: the hover text enlarged x3 (PIL image) for me to READ, or None when no hover
        text is there. A crop means "the game is naming something here": I read it before I name the thing.
    creatures(a, b, n=3) -> [(crop x4, (dx, dy) tiles from me), ...]: up to n things that moved between two pictures ~.3 s apart near
        me, enlarged, so I look at the creature itself before naming it.
    name_at.py test       film frames of claude_61 with and without hover text (labelled by eye in name_at_truth.json); counts

What the game draws (claude_61 559-567 s, scaled from 1920 to 1280): hover text is white glyphs with a black outline 1-2 px thick,
just right of and below the pointer (about 10-30 px right, 15-45 px down at 1920), one line about 20 px high. A tombstone or sign shows
its text in a blue box at the same place (also counted: the game is naming the thing). A rule from the pictures: many pixels that are
near-white (min channel >= 170) each with a near-black pixel (max channel <= 70) within 2 px, laid out wider than tall.
READING: limbs/hotbar.py reads items by their ICONS (learned templates), not by letters, so it cannot read this text; no glyph reader
exists in the repo (grepped: hotbar, little_hands, deathwatch). The crop is for my eyes. A glyph reader would need the game font's
letters learned once from such crops (not done).
Weak: a white speech bubble (the Guide's) with its dark rim next to the pointer can pass; damage numbers are red or yellow and do not.

THE LIVE UNIT `name` (spec, not wired; nothing here sends a key or moves the pointer):
    name(thing_dx, thing_dy): 1. remember the pointer's place; 2. move the pointer onto the thing's centre (dx, dy tiles from my body,
    from `creatures` or the look); pointer moves are free of the dark guard (no key, no click: nothing in the world changes);
    3. wait 2 frames (~.05 s) for the game to draw the hover text; 4. grab and name_at(picture, pointer); 5. pointer back to where it
    was (the smart cursor and digging aim depend on it); 6. say "name: <crop path>" and, when the look reads it, `tell name "<text>"`.
    Outcome check: a crop came back (else: "nothing named there: the pointer missed or the thing moved", retry once at the thing's
    newest place). Never click while on it (a click on a townsperson talks; with the sword it strikes). Budget: .2 s.
"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WHITE, BLACK = 170, 70
BOX = (0, 10, 420, 70)                      # search box from the pointer at 1920 wide: dx0, dy0, dx1, dy1 (px)
MIN_PX = 150                                # outlined white pixels at 1920 for text (film, scaled: hover text 184-762 at 1280, sunlit rocks 33)
CURSOR = 34                                 # px at 1920 right of and below the pointer's tip that are the pointer, not text


def _scale(a): return a.shape[1] / 1920.0


def text_mask(region):
    """Near-white pixels with a near-black pixel within 2 px (outlined glyphs)."""
    r = region[..., :3].astype(np.int16); w = r.min(2) >= WHITE; k = r.max(2) <= BLACK
    near = np.zeros_like(k)
    for dy in (-2, -1, 0, 1, 2):
        for dx in (-2, -1, 0, 1, 2):
            near |= np.roll(np.roll(k, dy, 0), dx, 1)
    return w & near


def name_at(a, pointer=None):
    from PIL import Image
    a = np.asarray(a); H, W = a.shape[:2]; s = _scale(a)
    px, py = (W / 2.0, H / 2.0) if pointer is None else pointer
    x0, y0 = int(max(0, px + BOX[0] * s)), int(max(0, py + BOX[1] * s)); x1, y1 = int(min(W, px + BOX[2] * s)), int(min(H, py + BOX[3] * s))
    if x1 - x0 < 8 or y1 - y0 < 8: return None, None
    m = text_mask(a[y0:y1, x0:x1])
    cur = int(CURSOR * s); qx, qy = int(px) - x0, int(py) - y0                  # the pointer itself: a white arrow with a dark rim
    m[max(0, qy - 4):max(0, qy + cur), max(0, qx - 4):max(0, qx + cur)] = False
    reg = a[y0:y1, x0:x1].astype(int)
    blue = (reg[..., 2] >= 60) & (reg[..., 2] <= 170) & (reg[..., 0] < 50) & (reg[..., 1] < 60) & (reg[..., 2] > 2 * reg[..., 1])   # a sign's / tombstone's navy box (not the sky)
    if m.sum() < MIN_PX * s * s and (blue.mean() < .25 or m.sum() < MIN_PX * s * s / 3): return None, None   # a navy box counts only with white letters in it
    ys, xs = np.nonzero(m | blue) if m.sum() >= MIN_PX * s * s else np.nonzero(blue)
    w, h = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
    if w < 1.5 * h and blue.mean() < .25: return None, None             # text is wider than tall
    c = a[max(0, y0 + ys.min() - 4):y0 + ys.max() + 5, max(0, x0 + xs.min() - 4):x0 + xs.max() + 5]
    im = Image.fromarray(np.ascontiguousarray(c[..., :3])); im = im.resize((im.width * 3, im.height * 3), Image.NEAREST)
    return None, im


def creatures(a, b, n=3, reach=20):
    """Up to n things that changed between pictures a and b (~.3 s apart) within `reach` tiles of me, as x4 crops (brightened), nearest
    first. Uses enemy.py's land-shift matching (the land slides when I move) when it can; plain difference otherwise."""
    from PIL import Image
    a = np.asarray(a)[..., :3]; b = np.asarray(b)[..., :3]; H, W = a.shape[:2]; T = W / 120.0; cx, cy = W / 2.0, 425.0 / 819 * H - 1.5 * T
    ga, gb = a.astype(np.float32).mean(2), b.astype(np.float32).mean(2)
    try:
        import enemy
        dx, dy = enemy.land_shift(ga, gb, int(.14 * H))[:2]
        ga = enemy._shift(ga, dx, dy)
    except Exception: pass
    d = np.abs(gb - ga) > 25
    d[:int(.14 * H)] = False                                                   # bar, hearts, minimap band
    me = (slice(int(cy - 2.5 * T), int(cy + 2.5 * T)), slice(int(cx - 1.5 * T), int(cx + 1.5 * T))); d[me] = False
    g = int(T); hh, ww = H // g, W // g
    cell = d[:hh * g, :ww * g].reshape(hh, g, ww, g).mean((1, 3)) > .08
    seen = np.zeros_like(cell); out = []
    for r in range(hh):
        for c in range(ww):
            if not cell[r, c] or seen[r, c]: continue
            st = [(r, c)]; seen[r, c] = True; part = []
            while st:
                y, x = st.pop(); part.append((y, x))
                for y2, x2 in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1), (y + 1, x + 1), (y - 1, x - 1), (y + 1, x - 1), (y - 1, x + 1)):
                    if 0 <= y2 < hh and 0 <= x2 < ww and cell[y2, x2] and not seen[y2, x2]: seen[y2, x2] = True; st.append((y2, x2))
            if len(part) < 2 or len(part) > 40: continue                        # a speck, or the land itself
            ys, xs = [p[0] for p in part], [p[1] for p in part]
            mx, my = (min(xs) + max(xs) + 1) / 2 * g, (min(ys) + max(ys) + 1) / 2 * g
            tdx, tdy = (mx - cx) / T, (cy - my) / T
            if abs(tdx) > reach or abs(tdy) > reach: continue
            out.append(((tdx ** 2 + tdy ** 2) ** .5, (round(tdx, 1), round(tdy, 1)), (min(xs) * g, min(ys) * g, (max(xs) + 1) * g, (max(ys) + 1) * g)))
    out.sort()
    res = []
    for _, where, (x0, y0, x1, y1) in out[:n]:
        p = 2 * g; c = b[max(0, y0 - p):y1 + p, max(0, x0 - p):x1 + p].astype(np.float32) / 255
        c = (np.clip(c ** .45 * 1.1, 0, 1) * 255).astype(np.uint8)
        im = Image.fromarray(c); res.append((im.resize((im.width * 4, im.height * 4), Image.NEAREST), where))
    return res


# ---------------------------------------------------------------- test on films
FILMS = "E:/Claude Play Games/videos"
TRUTH = os.path.join(HERE, "name_at_truth.json")


def film_frames(film, times):
    import av
    c = av.open(os.path.join(FILMS, film + ".mkv")); s = c.streams.video[0]; out = []
    for t in sorted(times):
        c.seek(int(max(0, t - 2) / s.time_base), stream=s, backward=True)
        for f in c.decode(s):
            if float(f.time) >= t - .02: out.append((t, float(f.time), f.to_ndarray(format="rgb24"))); break
    c.close(); return out


def pointer_at(film, t, W, H):
    """The pointer from the film's key log: mouse = fraction of the window from its centre (checked on claude_61 559-567 s)."""
    best = None
    for l in open(os.path.join(FILMS, film + ".jsonl"), encoding="utf-8"):
        d = json.loads(l)
        if d["t"] > t: break
        best = d
    mx, my = best["mouse"] if best else (0, 0)
    return W / 2 + mx * W, H / 2 + my * H


def test(say=print, save=None):
    tr = json.load(open(TRUTH, encoding="utf-8")); tp = fn = fp = tn = 0; bad = []
    for film, marks in tr["films"].items():
        frames = film_frames(film, [float(t) for t in marks])
        for t, ft, a in frames:
            want = marks[f"{t:g}"] if f"{t:g}" in marks else marks[str(t)]
            p = pointer_at(film, ft, a.shape[1], a.shape[0])
            _, crop = name_at(a, p); got = crop is not None
            tp += got and want; fn += want and not got; fp += got and not want; tn += (not got) and (not want)
            if got != want: bad.append((film, t))
            if save and crop is not None: crop.save(os.path.join(save, f"{film}_{t:g}.png"))
    say(f"name_at: {tp + fn + fp + tn} film frames; with hover text {tp + fn} (found {tp}, missed {fn}); without {fp + tn} (false {fp}, right {tn}); wrong: {bad}")
    return fn + fp


if __name__ == "__main__":
    if sys.argv[1:2] == ["test"]: sys.exit(1 if test(save=sys.argv[2] if len(sys.argv) > 2 else None) else 0)
    print(__doc__)
