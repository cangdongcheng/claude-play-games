"""core/worldfile.py   Real terrain for the simulator, read from the world files of my two TEST worlds (23 Dec, the user: "Yes, read
them"). Only the names in ALLOWED are opened: not Claude 6's world (I still play for a goal there), not the user's worlds, not the
exam worlds. The result is the game's own data: kept locally in terraria/knowledge/gametext/, never committed.

    worldfile.py build ["World Name" ...] [--dir WORLDS_DIR]   read each allowed world -> terrain_<name>.npz
    worldfile.py stats ["World Name" ...]                      what the surface is made of, per 1,000 tiles (to set generators by)
    worldfile.py route ["World Name" ...]                      what a traveller with platforms meets from spawn to each sea
    worldfile.py strip "World Name" X0 X1                      a text picture of the surface between two columns (a check by eye)

terrain_<name>.npz:  solid (W x H bool, [x, y], y down as in the game), plat, tree, liquid (0-255), lava (bool), kind (uint16 tile
type where a tile stands, else 65535), wall (bool), surface (the header's worldSurface row), spawn (x, y), size (W, H).
load(name) -> dict of those. A column cut for the stand-in world: column(T, x) = the first standable row from the sky down.

The file format (version 1.4.4, read as the game's WorldFile.LoadWorldTiles does): a header of section offsets and the bit table of
'frame important' tile types; the tiles column by column, each a flag byte (bit 0: a second flag byte follows, and so on to four),
then type (1 or 2 bytes), frame (2 x int16 when important), paint, wall, liquid amount, and a run length that repeats the tile down."""
import sys, os, struct, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "knowledge", "gametext")
ALLOWED = ("Claude Test 1", "The Region of Birthdays")
PLATFORM = {19, 427, 435, 436, 437, 438, 439}
TREE = {5, 72, 80, 323, 571, 583, 584, 585, 586, 587, 588, 589, 596, 616, 634}
# not 'frame important' yet not solid: cobweb, vines, thorns stay solid-free; beams, ropes, bubbles
SOFT = {51, 52, 62, 115, 205, 382, 528, 636, 638, 32, 69, 352, 124, 213, 214, 353, 365, 366, 379, 449, 450, 451, 541, 184}
SOLID_IMPORTANT = {10, 387, 388, 137, 235, 380, 443, 476, 484}      # frame important yet solid: closed door, trap doors, traps, bars
NAMES = {0: "dirt", 1: "stone", 2: "grass", 53: "sand", 23: "corrupt grass", 199: "crimson grass", 203: "crimstone", 25: "ebonstone",
         147: "snow", 161: "ice", 59: "mud", 60: "jungle grass", 40: "clay", 112: "ebonsand", 234: "crimsand", 189: "cloud", 396: "sandstone",
         397: "hardened sand", 30: "wood", 192: "leaf block", 191: "living wood", 57: "ash", 70: "mushroom grass", 367: "marble", 368: "granite"}


def worlds_dir():
    d = os.environ.get("TERRARIA_WORLDS")
    if d: return d
    import ctypes
    buf = ctypes.create_unicode_buffer(520); ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf)   # 5: My Documents
    return os.path.join(buf.value, "My Games", "Terraria", "Worlds")


def _slug(name): return name.replace(" ", "_")
def out_path(name): return os.path.join(OUT, f"terrain_{_slug(name)}.npz")


class _R:
    def __init__(self, b): self.b, self.i = b, 0
    def u8(self): v = self.b[self.i]; self.i += 1; return v
    def take(self, f, n): v = struct.unpack_from("<" + f, self.b, self.i); self.i += n; return v[0] if len(v) == 1 else v
    def i16(self): return self.take("h", 2)
    def i32(self): return self.take("i", 4)
    def f64(self): return self.take("d", 8)
    def text(self):
        n = sh = 0
        while True:
            c = self.u8(); n |= (c & 127) << sh; sh += 7
            if c < 128: break
        s = self.b[self.i:self.i + n].decode("utf-8", "replace"); self.i += n; return s


def read(name, folder=None):
    """-> the terrain dict of one ALLOWED world. Any other name is refused before a byte is read."""
    if name not in ALLOWED: raise SystemExit(f"worldfile: '{name}' is not one of my test worlds {ALLOWED}: not opened")
    p = os.path.join(folder or worlds_dir(), _slug(name) + ".wld")
    r = _R(open(p, "rb").read())
    ver = r.i32(); magic = r.b[r.i:r.i + 7]; r.i += 7; ftype = r.u8(); r.i += 12
    if magic != b"relogic" or ftype != 2: raise SystemExit(f"worldfile: {p} is not a world file ({magic!r}, type {ftype})")
    pos = [r.i32() for _ in range(r.i16())]
    n = r.i16(); bits = r.b[r.i:r.i + (n + 7) // 8]; r.i += (n + 7) // 8
    important = [bool(bits[k >> 3] >> (k & 7) & 1) for k in range(n)]
    title = r.text(); seed = r.text(); r.i += 8 + 16; r.i32()                 # generator version, guid, world id
    r.i += 16; H = r.i32(); W = r.i32()                                       # left, right, top, bottom (pixels); tiles high, wide
    if title != name: raise SystemExit(f"worldfile: the file says '{title}', asked '{name}': not read")
    spawn, surface = _spawn_surface(r, ver, W, H)
    r.i = pos[1]
    solid = np.zeros((W, H), bool); plat = np.zeros((W, H), bool); tree = np.zeros((W, H), bool); wall = np.zeros((W, H), bool)
    liquid = np.zeros((W, H), np.uint8); lava = np.zeros((W, H), bool); kind = np.full((W, H), 65535, np.uint16)
    b = r.b; i = r.i; i16 = struct.Struct("<h").unpack_from
    for x in range(W):
        y = 0
        while y < H:
            f1 = b[i]; i += 1; f2 = f3 = f4 = 0
            if f1 & 1:
                f2 = b[i]; i += 1
                if f2 & 1:
                    f3 = b[i]; i += 1
                    if f3 & 1: f4 = b[i]; i += 1
            t = -1
            if f1 & 2:
                if f1 & 32: t = b[i] | b[i + 1] << 8; i += 2
                else: t = b[i]; i += 1
                if important[t]: i += 4
                if f3 & 8: i += 1
            w = False
            if f1 & 4:
                w = True; i += 1
                if f3 & 16: i += 1
            lq = 0; lv = False
            k = (f1 & 24) >> 3
            if k: lq = b[i]; i += 1; lv = k == 2 and not f3 & 128
            if f3 & 64: i += 1
            k = f1 >> 6
            if k == 1: run = b[i]; i += 1
            elif k == 2: run = i16(b, i)[0]; i += 2
            else: run = 0
            y2 = y + run + 1
            if t >= 0:
                kind[x, y:y2] = t
                if t in PLATFORM: plat[x, y:y2] = True
                elif t in TREE: tree[x, y:y2] = True
                elif not f3 & 4 and t not in SOFT and (not important[t] or t in SOLID_IMPORTANT): solid[x, y:y2] = True
            if w: wall[x, y:y2] = True
            if lq: liquid[x, y:y2] = lq; lava[x, y:y2] = lv
            y = y2
    if i != pos[2]: raise SystemExit(f"worldfile: the tiles ended at byte {i}, the file says {pos[2]}: the format is not read right")
    return dict(solid=solid, plat=plat, tree=tree, liquid=liquid, lava=lava, kind=kind, wall=wall, surface=np.float64(surface),
                spawn=np.array(spawn), size=np.array((W, H)), version=np.int32(ver))


def _spawn_surface(r, ver, W, H):
    """The header's spawn tile and surface row. The fields before them changed with versions, so they are FOUND, not counted:
    two int32 (a tile inside the world, x in its middle third) followed by two doubles, the surface row then the rock row below it."""
    b, i0 = r.b, r.i
    for i in range(i0, i0 + 400):
        sx, sy = struct.unpack_from("<ii", b, i); ws, rl = struct.unpack_from("<dd", b, i + 8)
        if W / 3 < sx < 2 * W / 3 and 50 < sy < H / 2 and 50 < ws < H / 2 and ws < rl < H and ws == int(ws) and abs(sy - ws) < 400: return (sx, sy), ws
    raise SystemExit("worldfile: spawn and surface not found in the header")


def load(name):
    if name not in ALLOWED: raise SystemExit(f"worldfile: '{name}' is not one of my test worlds {ALLOWED}")
    return dict(np.load(out_path(name)))


def ground(T):
    """Per column: the first row, from the sky down, where something can be stood on (solid or platform) -> int array (H where none).
    Sky islands count: `walk()` follows the ground from spawn instead."""
    s = T["solid"] | T["plat"]; return np.where(s.any(1), s.argmax(1), s.shape[1])


def walk(T, x, y, way, n):
    """The floor a walker meets going `way` (+1 east, -1 west) for n columns from the standing row y (feet on row y - 1): per column
    the floor row nearest to the last one (up to 60 either way), as a body follows it by walking, falling or climbing. -> rows."""
    s = T["solid"]; W, H = s.shape; out = []
    for k in range(n):
        x += way
        if not 2 <= x < W - 2: break
        col = s[x]; best = None
        for d in range(0, 61):
            for yy in (y - d, y + d):
                if 1 <= yy < H and col[yy] and not col[yy - 1] and not col[max(0, yy - 3):yy].any(): best = yy; break
            if best is not None: break
        if best is None: best = y
        out.append(best); y = best
    return np.array(out)


def stats(name, say=print):
    """What the surface from spawn to each world edge is made of, per 1,000 tiles: the numbers a generator should be set by."""
    T = load(name); W, H = (int(v) for v in T["size"]); sx, sy = (int(v) for v in T["spawn"]); liq = T["liquid"]; s = T["solid"]; res = {}
    for way, word in ((-1, "west"), (1, "east")):
        fl = walk(T, sx, sy, way, W); n = len(fl); xs = sx + way * (np.arange(n) + 1); d = np.diff(fl.astype(int))
        wet = np.array([liq[x, max(0, y - 3):y].max() > 0 for x, y in zip(xs, fl)])
        roof = np.array([s[x, max(0, y - 30):max(0, y - 3)].any() for x, y in zip(xs, fl)])
        tree = np.array([T["tree"][x, max(0, y - 2):y].any() for x, y in zip(xs, fl)])
        def runs(m):
            out = []; a = None
            for k, v in enumerate(m):
                if v and a is None: a = k
                if not v and a is not None: out.append((a, k - a)); a = None
            if a is not None: out.append((a, len(m) - a))
            return out
        ponds = [(a, w) for a, w in runs(wet) if w >= 3]; sea = ponds[-1] if ponds and ponds[-1][0] + ponds[-1][1] >= n - 45 else None
        if sea: ponds = ponds[:-1]
        roofs = [(a, w) for a, w in runs(roof) if w >= 4]
        k = 1000.0 / n
        top = {}
        for x, y in zip(xs, fl): t = int(T["kind"][x, y]); top[t] = top.get(t, 0) + 1
        res[word] = dict(tiles=n, sea_at=(sea[0] if sea else None), sea_w=(sea[1] if sea else None),
                         ponds_per_k=round(len(ponds) * k, 1), pond_w=sorted(w for _, w in ponds),
                         pond_d=sorted(int(_depth(T, sx + way * (a + w // 2 + 1), fl[a + w // 2])) for a, w in ponds),
                         steps_up_per_k={h: round(int(((d <= -h) & (d > -2 * h)).sum()) * k, 1) for h in (2, 4, 8, 16)},
                         steps_down_per_k={h: round(int(((d >= h) & (d < 2 * h)).sum()) * k, 1) for h in (2, 4, 8, 16)},
                         drops_32_per_k=round(int((d >= 32).sum()) * k, 1), rises_32_per_k=round(int((d <= -32).sum()) * k, 1),
                         flat_share=round(float((np.abs(d) <= 1).mean()), 3), roofed_per_k=round(len(roofs) * k, 1),
                         roofed_w=sorted(w for _, w in roofs)[-12:], tree_share=round(float(tree.mean()), 3),
                         ground={NAMES.get(t, str(t)): round(c / n, 3) for t, c in sorted(top.items(), key=lambda kv: -kv[1])[:6]})
        say(f"{name}, {word} of spawn ({sx},{sy}): {res[word]}")
    return res


def route(name, way, say=print, jump=5, drop=6):
    """What a traveller with platforms meets from spawn to the sea going `way` (+1 east, -1 west), in order: steps taken on foot (a
    rise up to `jump`, a fall up to `drop` onto dry ground), else a WALKWAY kept level over water or a deeper drop (the user's habit),
    a LADDER up a face, a DESCENT down one (no far side at my level within 25 tiles), a TUNNEL where rock stands in the way with no floor above in reach. -> (events, totals). An estimate of what
    the way needs (platforms, climbs), not a play: nothing moves, nothing bites."""
    T = load(name); s = T["solid"]; liq = T["liquid"]; W, H = s.shape; x, y = (int(v) for v in T["spawn"]); ev = []; cur = None; n = 0
    while not s[x, y]: y += 1
    def floors(c, lo, hi): return [yy for yy in range(max(4, lo), min(H - 1, hi)) if s[c, yy] and not s[c, yy - 3:yy].any()]
    def close(kind=None):
        nonlocal cur
        if cur and cur["kind"] != kind: ev.append(cur); cur = None
    while 45 < x + way < W - 45:
        x += way; n += 1
        if min(x, W - x) < 330 and liq[x, y - 1:y + 12].max() > 0 and all(liq[x + way * k, y - 1:y + 30].max() > 0 for k in (10, 20, 30)): close(); ev.append(dict(kind="SEA", at=n)); break
        if s[x, y - 3:y].any():                                                 # something stands at my level
            up = floors(x, y - 60, y)
            if up and y - up[-1] <= jump: close(); y = up[-1]; continue
            if up:
                close(); h = y - up[-1]; ev.append(dict(kind="LADDER", at=n, up=h)); y = up[-1]; continue
            if not cur or cur["kind"] != "TUNNEL": close(); cur = dict(kind="TUNNEL", at=n, w=0)
            cur["w"] += 1; continue
        if s[x, y]: close(); continue                                           # level floor
        down = floors(x, y + 1, y + 200); d = (down[0] - y) if down else 200; wet = bool(down) and liq[x, down[0] - 1] > 0 or liq[x, y] > 0
        if not wet and d > drop and down and not any(abs(f - y) <= drop for k in range(1, 26) if 45 < x + way * k < W - 45 for f in floors(x + way * k, y - drop, y + drop + 1)):
            close(); ev.append(dict(kind="DESCENT", at=n, down=d)); y = down[0]; continue    # no far side at my level within 25: go down (rope, steps)
        if cur and cur["kind"] == "WALKWAY" or d > drop or wet:
            if not cur or cur["kind"] != "WALKWAY": close(); cur = dict(kind="WALKWAY", at=n, w=0, deep=0, water=False)
            if d <= drop and not wet: close(); y = down[0]; continue           # dry ground in stepping reach below: the walkway ends
            cur["w"] += 1; cur["deep"] = max(cur["deep"], d); cur["water"] |= bool(wet); continue
        close(); y = down[0]
    close()
    tot = dict(tiles=n, sea=bool(ev and ev[-1]["kind"] == "SEA"), walkways=sum(e["kind"] == "WALKWAY" for e in ev), platforms=sum(e.get("w", 0) for e in ev if e["kind"] == "WALKWAY"),
               over_water=sum(e["kind"] == "WALKWAY" and e["water"] for e in ev), ladders=sum(e["kind"] == "LADDER" for e in ev), ladder_rows=sum(e.get("up", 0) for e in ev if e["kind"] == "LADDER"),
               descents=sum(e["kind"] == "DESCENT" for e in ev), descent_rows=sum(e.get("down", 0) for e in ev if e["kind"] == "DESCENT"), deepest=sorted((e["down"] for e in ev if e["kind"] == "DESCENT"), reverse=True)[:4],
               tunnels=sum(e["kind"] == "TUNNEL" for e in ev), tunnel_tiles=sum(e.get("w", 0) for e in ev if e["kind"] == "TUNNEL"))
    gaps = [b["at"] - a["at"] - a.get("w", 0) for a, b in zip(ev, ev[1:])]
    tot["stops_per_k"] = round(1000.0 * (len(ev) - 1) / max(1, n), 1); tot["median_gap"] = int(np.median(gaps)) if gaps else None
    tot["widest"] = sorted((e["w"] for e in ev if e["kind"] == "WALKWAY"), reverse=True)[:5]; tot["highest"] = sorted((e["up"] for e in ev if e["kind"] == "LADDER"), reverse=True)[:5]
    say(f"{name}, {'east' if way > 0 else 'west'}: {tot}")
    return ev, tot


def _depth(T, x, y):
    liq = T["liquid"][x]; d = 0
    while y - 1 - d >= 0 and liq[y - 1 - d] > 0: d += 1
    return d


def strip(name, x0, x1, say=print):
    T = load(name); sx, sy = (int(v) for v in T["spawn"]); g = ground(T); a, b = sorted((sx + x0, sx + x1)); y0 = max(0, int(g[a:b].min()) - 6); y1 = min(int(T["size"][1]), int(g[a:b].max()) + 30)
    step = max(1, (b - a) // 150)
    for y in range(y0, y1, max(1, step // 2) or 1):
        say("".join("T" if T["tree"][x, y] else "=" if T["plat"][x, y] else "#" if T["solid"][x, y] else "~" if T["liquid"][x, y] else ":" if T["wall"][x, y] else " " for x in range(a, b, step)))
    say(f"columns {x0}..{x1} from spawn, rows {y0}..{y1}, 1 char = {step} tile(s) wide")


if __name__ == "__main__":
    a = sys.argv[1:]; folder = None
    if "--dir" in a: k = a.index("--dir"); folder = a[k + 1]; del a[k:k + 2]
    cmd = a[0] if a else ""; names = a[1:] or list(ALLOWED)
    if cmd == "build":
        os.makedirs(OUT, exist_ok=True)
        for nm in names:
            T = read(nm, folder); np.savez_compressed(out_path(nm), **T)
            print(f"{nm}: {tuple(int(v) for v in T['size'])} tiles, version {int(T['version'])}, spawn {tuple(int(v) for v in T['spawn'])}, surface row {float(T['surface'])}, solid {float(T['solid'].mean()):.2f} -> terrain_{_slug(nm)}.npz")
    elif cmd == "stats":
        for nm in names: stats(nm)
    elif cmd == "route":
        for nm in names:
            for way in (-1, 1): route(nm, way)
    elif cmd == "strip": strip(a[1], int(a[2]), int(a[3]))
    else: print(__doc__)
