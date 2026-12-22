"""minimap.py - read the game's own minimap (top right) as a terrain sense.

The minimap is drawn by the game from its tile data and shows only tiles already seen,
so it is "what is known".  read(a) takes the full RGB game picture (numpy HxWx3).

Constants and where they came from (see minimap_test.py for the numbers):
  FRAME gold test       - the frame's own colours at 1920x1080 (84,72,30) (140,111,42) (213,189,125);
                          the frame is the longest vertical/horizontal gold run in the top-right corner.
  DARKLINE = 2 px@1080  - measured: gold band ends 1629, dark line 1630-1631, first map pixel 1632; right side
                          map ends 1863, dark 1864-1865, gold from 1866 (looks of 22 Dec).
  size check            - inner box must be square, 0.18-0.25 of the picture height (232/1080 = 0.215), else None
                          (menus, full map, other screens).
  SCALE                 - screen px per tile, measured by evidence (film motion: minimap shift / main-view
                          shift), not assumed.  Value in SCALE_1080, spread in minimap_test.py check 1.
  ME_DY                 - my head icon is drawn at the player's centre; feet are 1.5 tiles below centre
                          (body 3 tiles), so the first tile under my feet is centre + 2 tiles.
  Colour classes        - hue ratios, not brightness, because the map stores the light a tile had when seen:
     sky   : B >= 150 and R < 0.75 B and G < 0.85 B and R > 0.3 B   (sky (124,153,255) is drawn unlit)
     water : B > R + 12 and B > G and R < 0.3 B                       (water (0,5,17)..(1,12,40)..brighter)
     dark  : R+G+B < 24  (unexplored is exactly 0,0,0 - but so is a seen tile that had no light)
     ground: everything else.  Thin one-tile things with sky on both sides (tree trunks, torches,
             grave stones, small rocks) are 'other', not ground.
  Background walls: a wall pixel means open air in front of a wall, but its colour is the same family as
  the block (dirt wall vs dirt) only darker, and darkness also comes from light.  They cannot be told apart
  from ground by colour, so walls count as GROUND.  Underground open space is therefore not readable here.
"""
import numpy as np

SKY, WATER, DARK, GROUND, OTHER, DECO = 0, 1, 2, 3, 4, 5   # OTHER = icon (hides terrain), DECO = thin things
NAMES = "sky water dark ground icon deco".split()

SCALE_1080 = 1.0          # screen px per tile at 1080 lines (measured, see the docstring)
FEET_ROWS = 2             # first tile under my feet = centre row + 2 (centre at the top of row nu; feet 1.3 tiles lower)
DROP = 6                  # a drop deeper than this many tiles is listed (the task's definition)
ICON_MIN = 8
ME_BOX = (16, 15, 5)         # px at 1080: my head icon hidden region, half width, above, below the centre
BUTTONS = (95, 14)          # px at 1080 from the bottom-right inner corner covered by the zoom buttons (look 081728)
ICON_MARGIN = 2            # px at 1080 round the icon outline box (hair tips stick out 1-2 px, look 081728)
DARKLINE_1080 = 2
_cache = {}


def _gold(c):
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    return (r > 60) & (r - b > 40) & (g - b > 30) & (b < 0.65 * r) & (g < r) & (g > 0.7 * r)


def locate(a):
    """Inner rectangle (x0, y0, x1, y1) of the minimap, exclusive ends.  Cached per picture size,
    re-checked cheaply: the left frame column must still be gold."""
    h, w = a.shape[:2]
    k = (h, w)
    if k in _cache:
        x0, y0, x1, y1, gx = _cache[k]
        col = a[y0 + 10:y1 - 10, gx].astype(np.int16)
        if _gold(col).mean() > 0.5:
            return x0, y0, x1, y1
    X0, Y1 = int(0.70 * w), int(0.40 * h)
    c = a[:Y1, X0:].astype(np.int16)
    g = _gold(c)
    cols = g.sum(0)
    rows = g.sum(1)
    # the two frame sides: strongest columns, far apart
    half = cols.shape[0]
    order = np.argsort(cols)[::-1]
    left = order[0]
    right = next(i for i in order if abs(i - left) > 0.08 * w)
    left, right = min(left, right), max(left, right)
    ro = np.argsort(rows)[::-1]
    top = ro[0]
    bot = next(i for i in ro if abs(i - top) > 0.08 * h)
    top, bot = min(top, bot), max(top, bot)
    # walk inward from each gold side until the gold band ends
    mid_r = slice((top + bot) // 2 - 20, (top + bot) // 2 + 20)
    mid_c = slice((left + right) // 2 - 20, (left + right) // 2 + 20)
    pc = g[mid_r].mean(0)
    pr = g[:, mid_c].mean(1)
    # inner edge = end of the gold band + the frame's dark inner line (2 px at 1080: 1630-1631, 1864-1865)
    dl = max(1, int(round(DARKLINE_1080 * h / 1080)))
    l_in = left
    while l_in + 1 < pc.shape[0] and pc[l_in + 1] > 0.3:
        l_in += 1
    r_in = right
    while r_in - 1 >= 0 and pc[r_in - 1] > 0.3:
        r_in -= 1
    t_in = top
    while t_in + 1 < pr.shape[0] and pr[t_in + 1] > 0.3:
        t_in += 1
    b_in = bot
    while b_in - 1 >= 0 and pr[b_in - 1] > 0.3:
        b_in -= 1
    x0, x1 = X0 + l_in + 1 + dl, X0 + r_in - dl
    y0, y1 = t_in + 1 + dl, b_in - dl
    ok = 0.18 * h < x1 - x0 < 0.25 * h and 0.18 * h < y1 - y0 < 0.25 * h and abs((x1 - x0) - (y1 - y0)) < 0.02 * h
    if not ok:
        return None
    _cache[k] = (x0, y0, x1, y1, X0 + left)
    return x0, y0, x1, y1


def classify(m):
    """m: HxWx3 uint8 minimap pixels -> class codes."""
    m = m.astype(np.int16)
    r, g, b = m[..., 0], m[..., 1], m[..., 2]
    s = r + g + b
    out = np.full(r.shape, GROUND, np.uint8)
    out[s < 24] = DARK
    water = (b > r + 12) & (b >= g) & (r * 10 < 3 * b) & (b >= 30)
    # a body of water is at least 2 px tall; a 1 px blue line is the blur at a sky/black edge (720p film)
    pair = np.zeros_like(water)
    pair[:-1] |= water[:-1] & water[1:]
    pair[1:] |= water[1:] & water[:-1]
    out[pair] = WATER
    sky = (b >= 150) & (r * 4 < 3 * b) & (g * 20 < 17 * b) & (r * 10 > 3 * b)
    out[sky] = SKY
    return out


def _icons(m):
    """Map icons (my head, NPC heads, spawn marker) have a light grey/white outline.  Group outline
    pixels into blobs (gaps of 1 px bridged); a blob at least ICON_MIN tall or wide is an icon and its
    bounding box is OTHER (the outline is broken at the bottom of
    my head icon, so only the box is safe).  At minimap zoom 1 my head icon hides about 20 x 16 tiles round me.  ICON_MIN = 8 px at 1080: my head icon is 21 x 16 px, the Guide's 14 x 14
    (measured on look 081728); stones and grave markers on the surface are smaller."""
    m = m.astype(np.int16)
    mn = m.min(2)
    wh = (mn > 110) & (m.max(2) - mn < 45)     # light and grey; sky (124,153,255) has chroma 131
    out = np.zeros(wh.shape, bool)
    ys, xs = np.nonzero(wh)
    if ys.size == 0:
        return out
    left = set(zip(ys.tolist(), xs.tolist()))
    while left:
        st = [left.pop()]
        blob = list(st)
        while st:
            y, x = st.pop()
            for dy in (-2, -1, 0, 1, 2):
                for dx in (-2, -1, 0, 1, 2):
                    q = (y + dy, x + dx)
                    if q in left:
                        left.remove(q)
                        st.append(q)
                        blob.append(q)
        by = [p[0] for p in blob]
        bx = [p[1] for p in blob]
        if max(by) - min(by) + 1 >= ICON_MIN or max(bx) - min(bx) + 1 >= ICON_MIN:
            mg = ICON_MARGIN          # hair tips and dark outline pixels stick out of the white outline
            out[max(0, min(by) - mg):max(by) + 1 + mg, max(0, min(bx) - mg):max(bx) + 1 + mg] = True
    return out


def tile_grid(a, scale=None):
    """Sample the minimap at tile centres.  Returns (grid, (row_me, col_me), scale, rect) or None."""
    r = locate(a)
    if r is None:
        return None
    x0, y0, x1, y1 = r
    h = a.shape[0]
    if h < 1080:                       # the frame's edge is blurred into the first pixel when scaled down
        x0, y0, x1, y1 = x0 + 1, y0 + 1, x1 - 1, y1 - 1
    sc = scale or SCALE_1080 * h / 1080
    global ICON_MIN, ICON_MARGIN
    ICON_MARGIN = max(1, int(round(2 * h / 1080)))
    ICON_MIN = max(4, int(round(8 * h / 1080)))
    # my centre = centre of the minimap (the game centres the minimap on the player)
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    nl = int((cx - x0) / sc)
    nr = int((x1 - cx) / sc)
    nu = int((cy - y0) / sc)
    nd = int((y1 - cy) / sc)
    xs = np.clip(np.floor(cx + (np.arange(-nl, nr) + 0.5) * sc).astype(int), x0, x1 - 1)
    ys = np.clip(np.floor(cy + (np.arange(-nu, nd) + 0.5) * sc).astype(int), y0, y1 - 1)
    sub = a[y0:y1, x0:x1]
    grid_px = classify(sub)
    grid_px[_icons(sub)] = OTHER          # other icons (NPC heads, markers; at 720p also grey trunks): hidden
    # my own head icon: a fixed box round the centre.  Measured at 1080 on looks 081728/082337/085731: the
    # icon spans x -14..+6, y -13..+3 px from the centre facing one way and is mirrored facing the other;
    # detecting its outline failed at 720p (blurred into the sky, merged with grey trunks), so the union
    # of both facings plus the margin is hidden: x -16..+16, y -15..+5 px at 1080 (= tiles at zoom 1).
    k = h / 1080
    ccx, ccy = (x1 - x0) / 2.0, (y1 - y0) / 2.0
    grid_px[max(0, int(ccy - ME_BOX[1] * k)):int(np.ceil(ccy + ME_BOX[2] * k)),
            max(0, int(ccx - ME_BOX[0] * k)):int(np.ceil(ccx + ME_BOX[0] * k))] = OTHER
    # the three zoom buttons sit inside the map at the bottom right (1773-1845 x 313-324 at 1080)
    bh, bw = int(round(BUTTONS[1] * h / 1080)), int(round(BUTTONS[0] * h / 1080))
    grid_px[-bh:, -bw:] = OTHER
    grid = grid_px[(ys - y0)[:, None], (xs - x0)[None, :]]
    # thin things standing in the sky (trunks, torches, stones): non-sky with sky left and right
    ns = (grid == GROUND) | (grid == DARK)
    thin = np.zeros_like(ns)
    thin[:, 1:-1] = ns[:, 1:-1] & (grid[:, :-2] == SKY) & (grid[:, 2:] == SKY)
    grid[thin] = DECO
    # tile index of my centre: tiles are numbered so that tile nl spans [cx, cx+sc); my body (2 tiles
    # wide) covers tiles nl-1 and nl.  Rows likewise: my centre is at the top of row nu.
    return grid, (nu, nl), sc, (x0, y0, x1, y1)


SOLID = (GROUND, DARK)


def _column(col, g0):
    """Code for one tile column.  col: classes top->bottom, g0: row of the first tile under my feet."""
    n = col.shape[0]
    i = g0
    v = col[i]
    if v == OTHER:                       # hidden by an icon: look just below it
        while i < n and col[i] == OTHER:
            i += 1
        if i >= n:
            return "deep"
        if col[i] in SOLID:
            return "icon"                # ground somewhere at or below the feet row, height unseen
        v = col[i]
    if v == WATER:
        return "water"
    if v == DECO:
        v = SKY
    if v == SKY:
        while i < n and col[i] in (SKY, OTHER, DECO):
            i += 1
        if i >= n:
            return "deep"
        if col[i] == WATER:
            return "water"
        return -int(i - g0)
    # solid at the feet row: climb to the surface
    while i - 1 >= 0 and col[i - 1] in SOLID:
        i -= 1
    if i == 0:
        return "dark"                    # no known open space above: unexplored or underground
    if col[i - 1] == WATER:
        return "water"
    if col[i - 1] == OTHER:
        k = i - 1
        while k > 0 and col[k] == OTHER:
            k -= 1
        if col[k] in (SKY, WATER):
            return "icon"                # the surface is hidden under an icon
        return "dark"
    return int(g0 - i)


def read(a, scale=None):
    """Read the minimap.  None if no minimap is on the picture."""
    t = tile_grid(a, scale)
    if t is None:
        return None
    grid, (rm, cm), sc, rect = t
    g0 = rm + FEET_ROWS               # first tile under my feet
    out = {"scale": sc, "me": ((rect[0] + rect[2]) / 2.0, (rect[1] + rect[3]) / 2.0),
           "rect": rect, "grid": grid, "me_tile": (rm, cm), "g0": g0}
    for way, step, first in (("W", -1, cm - 2), ("E", 1, cm + 1)):
        codes = []
        c = first
        while 0 <= c < grid.shape[1] and len(codes) < 60:
            codes.append(_column(grid[:, c], g0))
            c += step
        out[way] = codes
    # under: my two body columns
    uc = [_column(grid[:, c], g0) for c in (cm - 1, cm)]
    out["under_codes"] = uc
    if any(isinstance(c, int) and c >= 0 for c in uc):
        out["under"] = "ground"
    elif all(c == "icon" for c in uc):
        out["under"] = "ground?"         # solid right below my icon; the 2 rows between are hidden
    elif any(c == "water" for c in uc):
        out["under"] = "water"
    elif all(c == "dark" for c in uc):
        out["under"] = "dark"
    else:
        depth = [(-c if isinstance(c, int) else 999) for c in uc if c != "icon"]
        out["under"] = "air" if depth and min(depth) >= 1 else "ground?"
    water, drops = [], []
    for way, step, first in (("W", -1, cm - 2), ("E", 1, cm + 1)):
        cs_ = out[way]
        i = 0
        while i < len(cs_):
            if cs_[i] == "water":
                j = i
                while j + 1 < len(cs_) and cs_[j + 1] == "water":
                    j += 1
                col = grid[:, first + step * i]
                k = np.where(col == WATER)[0]
                surf = int(g0 - k.min()) if k.size else 0
                water.append((step * (i + 1), step * (j + 1), surf))
                i = j + 1
                continue
            c = cs_[i]
            if c == "deep" or (isinstance(c, int) and c < -DROP):
                drops.append((step * (i + 1), "deep" if c == "deep" else -c))
            i += 1
    out["water"] = water
    out["drops"] = drops
    return out


def ahead(m, way, n=20):
    return m[way][:n]


def _kind(c):
    if isinstance(c, int):
        if abs(c) <= 1:
            return "flat"
        if c < -DROP:
            return "drop"
        return "down" if c < 0 else "up"
    return c


def summary(m, n=40):
    if m is None:
        return "minimap: not on screen"
    parts = []
    for way in ("W", "E"):
        at, bits = 1, []
        runs = []
        for c in m[way][:n]:
            k = _kind(c)
            if runs and runs[-1][0] == k:
                runs[-1][1].append(c)
            else:
                runs.append([k, [c]])
        for k, cs in runs:
            ln = len(cs)
            if k == "flat":
                bits.append(f"flat {ln}" + (f" at {at}" if at > 1 else ""))
            elif k in ("up", "down"):
                bits.append(f"{k} {max(abs(c) for c in cs)} ({ln}) at {at}")
            elif k == "drop":
                bits.append(f"drop {max(-c for c in cs)} {ln} wide at {at}")
            else:
                bits.append(f"{k} {ln} wide at {at}")
            at += ln
        parts.append(way + " " + ", ".join(bits[:6]))
    return "minimap: " + " | ".join(parts) + f" | under me: {m['under']}"


if __name__ == "__main__":
    import sys
    from PIL import Image
    for p in sys.argv[1:]:
        a = np.array(Image.open(p).convert("RGB"))
        print(p, summary(read(a)))
