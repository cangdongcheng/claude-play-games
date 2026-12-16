"""Where is the boss, and where is the ground? Read from the minimap, which shows both at all times.

The boss has an icon on the minimap, even off the screen or behind its own fireworks. Everything that is not sky
and touches neither the terrain nor the unexplored black is an icon: ours always sits in the same place.

Test on a filmed fight:  radar.py FOLDER     -> radar.png
"""
import glob, os, sys
import numpy as np

BOX = (1242, 74, 1410, 238)            # the minimap on a 1456 wide screen
WIDE = 222                             # its width in pixels of the real window
US = (106.5, 103.5)                    # our icon's centre
HALF = (8.5, 9)                        # half the size of an icon
STEP = 11.6                            # screen units (1456 wide) per minimap pixel
SHIFT = (-26, -80)                     # her icon points at her skirt; her middle is up and left of that
FEET = 1.9                             # feet per minimap pixel


def pieces(mask):
    """Connected groups as arrays of (row, column)."""
    seen = ~mask
    H, W = mask.shape
    for y, x in zip(*np.nonzero(mask)):
        if seen[y, x]:
            continue
        seen[y, x] = True
        todo, part = [(y, x)], []
        while todo:
            cy, cx = todo.pop(); part.append((cy, cx))
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < H and 0 <= nx < W and not seen[ny, nx]:
                    seen[ny, nx] = True; todo.append((ny, nx))
        yield np.array(part)


def sky(m):
    m = m.astype(int)
    return (m[:, :, 2] > 140) & (m[:, :, 2] > m[:, :, 0] + 35) & (m[:, :, 2] > m[:, :, 1] + 25)


def boss(m, last=None):
    """Offset of the boss from us in screen units (right, down), or None when its icon is hidden behind ours or the ground.

    LAST is where it was a moment ago: town residents and pylons have icons too, so the nearest one to it is taken."""
    s = m.shape[1] / WIDE                                   # 1 for the live window, 0.5 for filmed pictures
    H, W = m.shape[:2]
    best = None
    for part in pieces(~sky(m)):
        ys, xs = part.T / s
        if xs.min() < 3 or ys.min() < 3 or xs.max() > (W - 3) / s or ys.max() > (H - 3) / s:
            continue                                         # the terrain or the unexplored part
        if len(part) < 40 * s * s or np.ptp(xs) > 45 or np.ptp(ys) > 45:
            continue
        away = []
        for v, us, half in ((xs, US[0], HALF[0]), (ys, US[1], HALF[1])):
            low, high = us - half - v.min(), v.max() - us - half
            away.append(high if high > max(low, 1.5) else -low if low > 1.5 else 0)
        if not any(away) or away[1] * STEP > 480:            # she never goes that far below us, residents do
            continue
        x, y = away[0] * STEP, away[1] * STEP
        size = -abs(x - last[0] + SHIFT[0]) - abs(y - last[1] + SHIFT[1]) if last else abs(x) + abs(y)
        if best is None or size > best[0]:
            best = (size, x, y)
    return best and (best[1] + SHIFT[0], best[2] + SHIFT[1])


def ground(m):
    """Feet from us down to the surface, for every minimap column, with shafts bridged over.

    A shaft is a run of columns much deeper than both sides. Trees are thin, so the deepest of five
    neighbouring columns is taken first."""
    s = m.shape[1] / WIDE
    solid = ~sky(m)
    H, W = solid.shape
    top = np.full(W, np.nan)
    for x in range(W):
        rows = np.nonzero(solid[int((US[1] + HALF[1] + 1) * s):, x])[0]
        run = 0
        for i, r in enumerate(rows):                         # the first solid stretch of at least 5 pixels
            run = run + 1 if i and r == rows[i - 1] + 1 else 1
            if run >= 5 * s:
                top[x] = r - run + 1
                break
    top = (top / s + HALF[1] + 1) * FEET
    wide = max(1, int(2 * s))
    bare = np.array([np.nanmax(top[max(0, x - wide):x + wide + 1]) if np.isfinite(top[max(0, x - wide):x + wide + 1]).any()
                     else np.nan for x in range(W)])
    reach, out = int(16 * s), bare.copy()
    for x in range(W):                                       # a hole: the ground on BOTH sides is much higher
        left, right = bare[max(0, x - reach):x], bare[x + 1:x + reach + 1]
        if np.isfinite(left).any() and np.isfinite(right).any():
            rim = max(np.nanmin(left), np.nanmin(right))
            if not bare[x] < rim + 12:
                out[x] = rim
    return out


def surface(m, feet=0):
    """Feet down to the (bridged) surface at FEET to the right of us, or None."""
    line = ground(m)
    x = int((US[0] + feet / FEET) * m.shape[1] / WIDE)
    return float(line[x]) if 0 <= x < len(line) and np.isfinite(line[x]) else None


def underground(m):
    """No sky just above our icon: the ground line means nothing here."""
    s = m.shape[1] / WIDE
    x, y = int(US[0] * s), int((US[1] - HALF[1] - 5) * s)
    return not sky(m)[y - 2:y + 1, x - 1:x + 2].any()


STRIP = (900, 210, 1220, 590)          # the part of the screen in which lines() looks, 1456 wide


def lines(img):
    """Heights of her horizontal warning lines relative to us (screen units, down is positive).

    IMG is the STRIP part. A line crosses the whole screen, so in most columns it differs from the rows just
    above and below; a sword, a lantern or a treetop does that only in a few."""
    k = img.shape[0] / (STRIP[3] - STRIP[1])
    a = img[:, ::max(1, img.shape[1] // 60)].astype(int)
    gap = max(3, round(5 * k))
    core, up, down = a[gap:-gap], a[:-2 * gap], a[2 * gap:]
    differs = np.abs(core - up).max(2) + np.abs(core - down).max(2)
    score = np.percentile(differs, 35, axis=1)               # 65 of 100 columns differ at least this much
    out, rows = [], np.nonzero(score > 26)[0]
    for group in np.split(rows, np.nonzero(np.diff(rows) > 2 * gap)[0] + 1) if len(rows) else []:
        y = group[np.argmax(score[group])] + gap
        out.append(float(y / k + STRIP[1] - 400))
    return out


def live(hwnd):
    import terra_io as t
    return t.grab(hwnd, BOX)


if __name__ == "__main__":
    from PIL import Image, ImageDraw
    files = sorted(glob.glob(os.path.join(sys.argv[1], "*.jpg")))
    found, tiles = 0, []
    for i, f in enumerate(files):
        im = Image.open(f)
        k = im.width / 1456
        hit = boss(np.array(im.crop([round(v * k) for v in BOX])))
        found += hit is not None
        if i % (len(files) // 20) == 0 and len(tiles) < 20:
            d = ImageDraw.Draw(im)
            if hit:
                x, y = (728 + hit[0]) * k, (400 + hit[1]) * k
                d.ellipse([x - 25, y - 25, x + 25, y + 25], outline="lime", width=4)
            d.text((400, 5), os.path.basename(f) + " " + str(hit and [round(v) for v in hit]), fill="white")
            tiles.append(im.resize((480, 270)))
    sheet = Image.new("RGB", (1920, 1350))
    for i, im in enumerate(tiles):
        sheet.paste(im, (i % 4 * 480, i // 4 * 270))
    sheet.save("radar.png")
    print(f"boss placed on {found} of {len(files)} pictures")
