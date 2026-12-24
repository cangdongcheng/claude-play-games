"""core/gamefiles.py   Files the pickup reader (gametext.py, FONT section) takes from the installed game. They are the game's own
data, so they are rebuilt on each machine and never committed (terraria/knowledge/gametext/ keeps them locally).

    gamefiles.py build [TERRARIA_DIR] [--out DIR]   rebuild the three files (default DIR: terraria/knowledge/gametext)
    gamefiles.py check [--out DIR]                  which of the three exist, and their sizes

The game folder: the argument, else the environment variable TERRARIA_DIR, else Steam's libraryfolders.vdf (every library
listed there is searched for steamapps/common/Terraria). The folder used is printed.

What is read, and how:
    font_mouse_text.npz   Content/Fonts/Mouse_Text.xnb: an XNB file compressed with LZX (decoder below, as in libmspack /
                          MonoGame's LzxDecoder: window 2^16, 16-bit little-endian words read most significant bit first).
                          Inside is ReLogic's DynamicSpriteFont; page 0 (DXT3 texture 256x256, 212 characters) is kept: atlas
                          (alpha), chars, glyph boxes, crop, kerning (x, y, z), line spacing. Pickup popups are drawn with it.
    item_names_en.json    Terraria.exe: the English text is embedded in the executable as JSON resources. The first block
    prefix_names_en.json  '"ItemName": {...}' in the file's bytes is the English item names (the English resource comes first;
                          checked: CopperCoin is 'Copper Coin'), the first '"Prefix": {...}' the English prefixes. Each block is
                          cut at its matching brace, decoded as UTF-8, trailing commas (and for items // comments) removed,
                          parsed and written as it is (internal name -> shown name)."""
import sys, os, re, json, struct, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'knowledge', 'gametext')
FILES = ('font_mouse_text.npz', 'item_names_en.json', 'prefix_names_en.json', 'creature_pictures.npz', 'npc_names_en.json')


# ---------------------------------------------------------------- where the game is
def steam_libraries():
    """library folders listed in Steam's libraryfolders.vdf (Windows registry path, then the usual install places)."""
    roots = []
    try:
        import winreg
        for hive, key in ((winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam'), (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\WOW6432Node\Valve\Steam')):
            try:
                with winreg.OpenKey(hive, key) as k:
                    for name in ('SteamPath', 'InstallPath'):
                        try: roots.append(winreg.QueryValueEx(k, name)[0])
                        except OSError: pass
            except OSError: pass
    except ImportError: pass
    roots += [os.path.expandvars(r'%ProgramFiles(x86)%\Steam'), os.path.expanduser('~/.steam/steam'),
              os.path.expanduser('~/.local/share/Steam'), os.path.expanduser('~/Library/Application Support/Steam')]
    libs = []
    for r in roots:
        vdf = os.path.join(r, 'steamapps', 'libraryfolders.vdf')
        if not os.path.exists(vdf): continue
        libs.append(r)
        with open(vdf, encoding='utf-8', errors='replace') as f:
            libs += [p.replace('\\\\', '\\') for p in re.findall(r'"path"\s+"([^"]+)"', f.read())]
    return list(dict.fromkeys(os.path.normpath(l) for l in libs))


def game_dir(arg=None):
    """-> (folder, how it was found); raises if none."""
    if arg: return arg, 'argument'
    if os.environ.get('TERRARIA_DIR'): return os.environ['TERRARIA_DIR'], 'TERRARIA_DIR'
    for lib in steam_libraries():
        d = os.path.join(lib, 'steamapps', 'common', 'Terraria')
        if os.path.exists(os.path.join(d, 'Terraria.exe')): return d, "Steam's libraryfolders.vdf"
    raise SystemExit('Terraria not found: give its folder as an argument or set TERRARIA_DIR')


# ---------------------------------------------------------------- LZX (XNB compression)
class Bits:
    def __init__(self, data):
        self.d = data; self.p = 0; self.buf = 0; self.n = 0
    def ensure(self, k):
        while self.n < k:
            lo = self.d[self.p] if self.p < len(self.d) else 0
            hi = self.d[self.p + 1] if self.p + 1 < len(self.d) else 0
            self.p += 2; self.buf = (self.buf << 16) | (hi << 8) | lo; self.n += 16
    def peek(self, k):
        self.ensure(k); return (self.buf >> (self.n - k)) & ((1 << k) - 1)
    def drop(self, k):
        self.n -= k; self.buf &= (1 << self.n) - 1
    def read(self, k):
        if k == 0: return 0
        v = self.peek(k); self.drop(k); return v


class Huff:
    MAXB = 16
    def __init__(self, lengths):
        self.lens = list(lengths); L = self.MAXB
        self.table = {}                       # (len, code) -> symbol
        code = 0; self.maxlen = max(self.lens) if any(self.lens) else 0
        for b in range(1, L + 1):
            for s, l in enumerate(self.lens):
                if l == b: self.table[(b, code)] = s; code += 1
            code <<= 1
        self.F = 10; self.fast = [None] * (1 << self.F)     # fast table for codes up to 10 bits
        for (b, c), s in self.table.items():
            if b <= self.F:
                for k in range(1 << (self.F - b)): self.fast[(c << (self.F - b)) | k] = (s, b)
    def sym(self, bits):
        if not self.table: raise ValueError('empty tree')
        e = self.fast[bits.peek(self.F)]
        if e is not None: bits.drop(e[1]); return e[0]
        for b in range(self.F + 1, self.MAXB + 1):
            c = bits.peek(b)
            if (b, c) in self.table: bits.drop(b); return self.table[(b, c)]
        raise ValueError('bad huffman code')


class Lzx:
    def __init__(self, window_bits=16):
        self.wsize = 1 << window_bits; self.win = bytearray(self.wsize); self.wpos = 0
        self.R = [1, 1, 1]
        posn_slots = {15: 30, 16: 32, 17: 34, 18: 36, 19: 38, 20: 42, 21: 50}[window_bits]
        self.main_n = 256 + posn_slots * 8
        self.main_len = [0] * self.main_n; self.len_len = [0] * 249
        self.extra = []; j = 0
        for i in range(0, 51, 2):
            self.extra += [j, j]
            if i != 0 and j < 17: j += 1
        self.extra = self.extra[:51]
        self.base = [0]
        for i in range(50): self.base.append(self.base[-1] + (1 << self.extra[i]))
        self.header_read = False; self.block_rem = 0; self.block_type = 0; self.carry = b''

    def _lengths(self, bits, lens, a, b):
        pre = Huff([bits.read(4) for _ in range(20)])
        x = a
        while x < b:
            z = pre.sym(bits)
            if z == 17:
                for _ in range(bits.read(4) + 4): lens[x] = 0; x += 1
            elif z == 18:
                for _ in range(bits.read(5) + 20): lens[x] = 0; x += 1
            elif z == 19:
                n = bits.read(1) + 4; z = pre.sym(bits); z = (lens[x] - z + 17) % 17
                for _ in range(n): lens[x] = z; x += 1
            else:
                lens[x] = (lens[x] - z + 17) % 17; x += 1

    def frame(self, data, out_len):
        bits = Bits(data); out = bytearray(self.carry); self.carry = b''
        if not self.header_read:
            if bits.read(1): bits.read(16); bits.read(16)
            self.header_read = True
        todo = out_len - len(out)
        while todo > 0:
            if self.block_rem == 0:
                self.block_type = bits.read(3)
                hi = bits.read(16); lo = bits.read(8); self.block_rem = (hi << 8) | lo
                if self.block_type == 2:
                    self.aligned = Huff([bits.read(3) for _ in range(8)])
                if self.block_type in (1, 2):
                    self._lengths(bits, self.main_len, 0, 256)
                    self._lengths(bits, self.main_len, 256, self.main_n)
                    self.main = Huff(self.main_len)
                    self._lengths(bits, self.len_len, 0, 249)
                    self.lent = Huff(self.len_len) if any(self.len_len) else None
                elif self.block_type == 3:
                    raise NotImplementedError('uncompressed LZX block')
                else:
                    raise ValueError('bad block type %d' % self.block_type)
            run = min(self.block_rem, todo); todo -= run; self.block_rem -= run
            while run > 0:
                m = self.main.sym(bits)
                if m < 256:
                    self.win[self.wpos] = m; self.wpos = (self.wpos + 1) & (self.wsize - 1); out.append(m); run -= 1; continue
                m -= 256; ml = m & 7
                if ml == 7: ml += self.lent.sym(bits)
                ml += 2; mo = m >> 3
                if mo > 2:
                    ex = self.extra[mo]; off = self.base[mo] - 2
                    if self.block_type == 2:
                        if ex > 3: off += bits.read(ex - 3) << 3; off += self.aligned.sym(bits)
                        elif ex == 3: off += self.aligned.sym(bits)
                        elif ex > 0: off += bits.read(ex)
                        else: off = 1
                    else:
                        off += bits.read(ex)
                    self.R = [off, self.R[0], self.R[1]]
                elif mo == 0: off = self.R[0]
                elif mo == 1: off = self.R[1]; self.R[1] = self.R[0]; self.R[0] = off
                else: off = self.R[2]; self.R[2] = self.R[0]; self.R[0] = off
                for _ in range(ml):
                    c = self.win[(self.wpos - off) & (self.wsize - 1)]
                    self.win[self.wpos] = c; self.wpos = (self.wpos + 1) & (self.wsize - 1); out.append(c)
                run -= ml
            if run < 0: self.block_rem -= -run          # a match ran into the next frame
        self.carry = bytes(out[out_len:])
        return bytes(out[:out_len])


def decompress_xnb(path):
    b = open(path, 'rb').read()
    assert b[:3] == b'XNB', b[:3]
    flags = b[5]; size = struct.unpack('<I', b[6:10])[0]
    if not flags & 0x80: return b[10:]
    dsize = struct.unpack('<I', b[10:14])[0]; p = 14; out = bytearray(); lz = Lzx(16)
    while len(out) < dsize and p < size:
        if b[p] == 0xFF:
            fsize = (b[p + 1] << 8) | b[p + 2]; bsize = (b[p + 3] << 8) | b[p + 4]; p += 5
        else:
            fsize = 0x8000; bsize = (b[p] << 8) | b[p + 1]; p += 2
        if bsize == 0 or fsize == 0: break
        out += lz.frame(b[p:p + bsize], min(fsize, dsize - len(out))); p += bsize
    return bytes(out)


# ---------------------------------------------------------------- DynamicSpriteFont
class R:
    def __init__(self, d): self.d = d; self.p = 0
    def u8(self): v = self.d[self.p]; self.p += 1; return v
    def i32(self): v = struct.unpack_from('<i', self.d, self.p)[0]; self.p += 4; return v
    def f32(self): v = struct.unpack_from('<f', self.d, self.p)[0]; self.p += 4; return v
    def v7(self):
        r = 0; s = 0
        while True:
            b = self.u8(); r |= (b & 0x7F) << s; s += 7
            if not b & 0x80: return r
    def s(self): n = self.v7(); v = self.d[self.p:self.p + n].decode('utf-8'); self.p += n; return v
    def ch(self):
        b = self.d[self.p]; n = 1 if b < 0x80 else 2 if b < 0xE0 else 3 if b < 0xF0 else 4
        v = self.d[self.p:self.p + n].decode('utf-8'); self.p += n; return v


def dxt3(data, w, h):
    """DXT3 -> alpha (h, w) uint8 (the font is white with alpha)."""
    a = np.zeros((h, w), np.uint8); p = 0
    for by in range(0, h, 4):
        for bx in range(0, w, 4):
            al = int.from_bytes(data[p:p + 8], 'little'); p += 16
            for i in range(16): a[by + i // 4, bx + i % 4] = ((al >> (4 * i)) & 15) * 17
    return a


def font(d):
    """page 0 of the DynamicSpriteFont -> dict(atlas, chars, glyph, crop, kern, line_spacing)."""
    r = R(d); n = r.v7(); [(r.s(), r.i32()) for _ in range(n)]; r.v7(); r.v7()
    spacing = r.f32(); ls = r.i32(); r.ch(); pages = r.i32()
    out = dict(chars=[], glyph=[], crop=[], kern=[], line_spacing=ls, spacing=spacing, atlas=[])
    for pg in range(pages):
        r.v7(); fmt = r.i32(); w, h, mips = struct.unpack_from('<3I', d, r.p); r.p += 12
        sz = struct.unpack_from('<I', d, r.p)[0]; tex = d[r.p + 4:r.p + 4 + sz]; r.p += 4 + sz
        for _ in range(mips - 1): sz = struct.unpack_from('<I', d, r.p)[0]; r.p += 4 + sz
        r.v7(); c = r.i32(); gl = [struct.unpack_from('<4i', d, r.p + 16 * i) for i in range(c)]; r.p += 16 * c
        r.v7(); c = r.i32(); cr = [struct.unpack_from('<4i', d, r.p + 16 * i) for i in range(c)]; r.p += 16 * c
        r.v7(); c = r.i32(); ch = [r.ch() for _ in range(c)]
        r.v7(); c = r.i32(); ke = [struct.unpack_from('<3f', d, r.p + 12 * i) for i in range(c)]; r.p += 12 * c
        if pg == 0:
            assert fmt == 5, fmt
            out['atlas'] = dxt3(tex, w, h); out['chars'] = ch; out['glyph'] = gl; out['crop'] = cr; out['kern'] = ke
            break
    return out


def build_font(game, out):
    f = font(decompress_xnb(os.path.join(game, 'Content', 'Fonts', 'Mouse_Text.xnb')))
    np.savez_compressed(os.path.join(out, FILES[0]), atlas=f['atlas'], chars=np.array([ord(c) for c in f['chars']]),
                        glyph=np.array(f['glyph']), crop=np.array(f['crop']), kern=np.array(f['kern'], np.float32),
                        line_spacing=f['line_spacing'])
    return len(f['chars'])


# ---------------------------------------------------------------- names from Terraria.exe
def json_block(b, key, comments=False):
    """the first '"key": {...}' in the bytes b, cut at its matching brace -> dict."""
    m = re.search(rb'"' + key.encode() + rb'"\s*:\s*\{', b)
    if m is None: raise SystemExit('no "%s" block in Terraria.exe' % key)
    j = m.end() - 1; depth = 0; k = j
    while True:
        if b[k] == 0x7b: depth += 1
        elif b[k] == 0x7d:
            depth -= 1
            if depth == 0: break
        k += 1
    s = b[j:k + 1].decode('utf-8-sig'); s = re.sub(r',\s*([}\]])', r'\1', s)
    if comments: s = re.sub(r'//[^\n]*', '', s)
    return json.loads(s)


def build_names(game, out):
    b = open(os.path.join(game, 'Terraria.exe'), 'rb').read()
    items = json_block(b, 'ItemName', comments=True); prefixes = json_block(b, 'Prefix')
    assert items.get('CopperCoin') == 'Copper Coin', 'the first ItemName block is not English'
    for name, d in ((FILES[1], items), (FILES[2], prefixes)):
        with open(os.path.join(out, name), 'w', encoding='utf-8') as f: json.dump(d, f, ensure_ascii=False, indent=0)
    return len(items), len(prefixes)


# ---------------------------------------------------------------- creature pictures (23 Dec: "Yes, use them")
CREATURES = os.path.join(HERE, '..', 'knowledge', 'creatures', 'shapes.json')     # which creatures: knowledge, not code
PICS = 'creature_pictures.npz'; NPC_TABLE = 'npc_names_en.json'
def id_constants(exe_bytes, cls, ns='Terraria.ID'):
    """the integer constants of class ns.cls in a .NET executable (ECMA-335 metadata: TypeDef -> its Field rows -> Constant rows)
    -> {field name: value}. Terraria.ID.NPCID gives internal name -> npc id (the texture is Images/NPC_<id>.xnb)."""
    b = exe_bytes
    pe = struct.unpack_from('<I', b, 0x3c)[0]; assert b[pe:pe+4] == b'PE\0\0'
    nsec = struct.unpack_from('<H', b, pe + 6)[0]; optsz = struct.unpack_from('<H', b, pe + 20)[0]; opt = pe + 24
    magic = struct.unpack_from('<H', b, opt)[0]; dd = opt + (96 if magic == 0x10b else 112)
    cli_rva = struct.unpack_from('<I', b, dd + 14 * 8)[0]
    secs = [struct.unpack_from('<8sIIII', b, opt + optsz + 40 * i) for i in range(nsec)]
    def off(rva):
        for _, vs, va, rs, rp in secs:
            if va <= rva < va + max(vs, rs): return rva - va + rp
        raise ValueError(rva)
    c = off(cli_rva); md = off(struct.unpack_from('<I', b, c + 8)[0])
    assert struct.unpack_from('<I', b, md)[0] == 0x424A5342
    vl = struct.unpack_from('<I', b, md + 12)[0]; p = md + 16 + vl + 2; ns_ = struct.unpack_from('<H', b, p)[0]; p += 2
    streams = {}
    for _ in range(ns_):
        o, s = struct.unpack_from('<II', b, p); p += 8; e = b.index(b'\0', p); name = b[p:e].decode(); p = (e + 4) & ~3
        streams[name] = (md + o, s)
    t = streams['#~'][0]; hs = b[t + 6]; valid = struct.unpack_from('<Q', b, t + 8)[0]; p = t + 24
    rows = {}
    for i in range(64):
        if valid >> i & 1: rows[i] = struct.unpack_from('<I', b, p)[0]; p += 4
    S = 4 if hs & 1 else 2; Gd = 4 if hs & 2 else 2; B = 4 if hs & 4 else 2
    R = lambda i: 4 if rows.get(i, 0) >= 65536 else 2
    def coded(tabs, bits): return 4 if max(rows.get(i, 0) for i in tabs) >= (1 << (16 - bits)) else 2
    TDR = coded((2, 1, 0x1B), 2); RS = coded((0, 0x1A, 0x23, 1), 2); MRP = coded((2, 1, 0x1A, 6, 0x1B), 3); HC = coded((4, 8, 0x17), 2)
    sizes = {0: 2 + S + 3 * Gd, 1: RS + 2 * S, 2: 4 + 2 * S + TDR + R(4) + R(6), 3: R(4), 4: 2 + S + B, 5: R(6),
             6: 4 + 2 + 2 + S + B + R(8), 7: R(8), 8: 4 + S, 9: R(2) + TDR, 10: MRP + S + B, 11: 2 + HC + B}
    base = {}
    for i in range(12): base[i] = p; p += rows.get(i, 0) * sizes[i]
    strs = streams['#Strings'][0]; blob = streams['#Blob'][0]
    def rd(o, n): return struct.unpack_from('<H' if n == 2 else '<I', b, o)[0]
    def st(i): e = b.index(b'\0', strs + i); return b[strs + i:e].decode()
    tds = []
    for k in range(rows[2]):
        o = base[2] + k * sizes[2]; name = st(rd(o + 4, S)); nsp = st(rd(o + 4 + S, S)); fl = rd(o + 4 + 2 * S + TDR, R(4))
        tds.append((name, nsp, fl))
    k = [i for i, (n, s, _) in enumerate(tds) if n == cls and s == ns]
    assert k, cls
    k = k[0]; f0 = tds[k][2]; f1 = tds[k + 1][2] if k + 1 < len(tds) else rows[4] + 1
    names = {}
    for fi in range(f0, f1):
        o = base[4] + (fi - 1) * sizes[4]; names[fi] = st(rd(o + 2, S))
    out = {}
    for r_ in range(rows.get(11, 0)):
        o = base[11] + r_ * sizes[11]; typ = b[o]; par = rd(o + 2, HC); tag, idx = par & 3, par >> 2
        if tag != 0 or idx not in names: continue
        bo = blob + rd(o + 2 + HC, B); n = b[bo]; v = b[bo + 1:bo + 1 + n]
        fmt = {0x04: '<b', 0x05: '<B', 0x06: '<h', 0x07: '<H', 0x08: '<i', 0x09: '<I'}.get(typ)
        if fmt: out[names[idx]] = struct.unpack_from(fmt, v)[0]
    return out


def json_blocks(b, key, test):
    """the first '"key": {...}' block in b for which test(block) is true (the exe holds one per language)"""
    for m in re.finditer(rb'"' + key.encode() + rb'"\s*:\s*\{', b):
        d = json_block(b[m.start():], key, comments=True)
        if test(d): return d
    raise SystemExit('no English "%s" block in Terraria.exe' % key)


def texture(path):
    """an XNB Texture2D (SurfaceFormat.Color) -> (h, w, 4) uint8 RGBA (premultiplied alpha, as the XNA pipeline writes it)"""
    d = decompress_xnb(path); r = R(d); n = r.v7()
    for _ in range(n): r.s(); r.i32()
    r.v7(); r.v7(); fmt = r.i32(); w, h, mips = struct.unpack_from('<3I', d, r.p); r.p += 12
    assert fmt == 0, 'texture format %d (only Color)' % fmt
    sz = struct.unpack_from('<I', d, r.p)[0]
    return np.frombuffer(d[r.p + 4:r.p + 4 + sz], np.uint8).reshape(h, w, 4).copy()


def frame_count(a):
    """animation frames stacked in a sheet: the most frames n (h % n == 0) for which every frame has some picture and no run of
    picture rows crosses a frame's border (the frames are drawn apart: zombie 3 x 48 rows with 2 empty under each, Eye of
    Cthulhu 6 x 166). Read from the picture itself; checked by eye on the sheets used (shapes_test.py --sheets draws them)."""
    h = a.shape[0]; rows = (a[..., 3] > 0).any(1); best = 1
    for n in range(2, h // 8 + 1):
        if h % n: continue
        fh = h // n
        if all(rows[k * fh:k * fh + fh].any() for k in range(n)) and not any(rows[k * fh - 1] and rows[k * fh] for k in range(1, n)):
            best = n
    return best


def build_creatures(game, out, creatures=CREATURES):
    """the creatures named in the knowledge file (by the game's internal name, key "npc" or "picture") -> creature_pictures.npz:
    per internal name its sheet cut into frames; and npc_names_en.json (every internal name -> id, English name)."""
    b = open(os.path.join(game, 'Terraria.exe'), 'rb').read()
    ids = id_constants(b, 'NPCID'); en = json_blocks(b, 'NPCName', lambda d: d.get('BlueSlime') == 'Blue Slime')
    table = {k: dict(id=v, name=en.get(k)) for k, v in sorted(ids.items(), key=lambda kv: kv[1])}
    with open(os.path.join(out, NPC_TABLE), 'w', encoding='utf-8') as f: json.dump(table, f, ensure_ascii=False, indent=0)
    know = json.load(open(creatures, encoding='utf-8'))
    want = sorted({c.get('picture', k) for k, c in know.items() if not k.startswith('_')})
    arrs, missing = {}, []
    for k in want:
        if k not in ids or ids[k] < 0: missing.append(k); continue
        p = os.path.join(game, 'Content', 'Images', 'NPC_%d.xnb' % ids[k])
        if not os.path.exists(p): missing.append(k); continue
        a = texture(p); n = frame_count(a); fh = a.shape[0] // n
        arrs[k] = a[:n * fh].reshape(n, fh, a.shape[1], 4)
    np.savez_compressed(os.path.join(out, PICS), **arrs)
    return len(arrs), len(table), missing


def creature_pictures(out=None):
    """-> {internal name: (frames, h, w, 4) uint8} or None when not built (a fresh clone)"""
    p = os.path.join(out or OUT, PICS)
    if not os.path.exists(p): return None
    z = np.load(p); return {k: z[k] for k in z.files}


TILES = 'tile_sheets.npz'


def tile_sheet(tile, out=None, game=None):
    """the installed game's picture sheet of one tile id -> (h, w, 4) uint8 RGBA, premultiplied. Cached in TILES (never in git) at the
    first use, so a new entry in knowledge/known_things.json needs no build step."""
    p = os.path.join(out or OUT, TILES); key = str(int(tile)); have = {}
    if os.path.exists(p):
        z = np.load(p)
        if key in z.files: return z[key]
        have = {k: z[k] for k in z.files}
    have[key] = texture(os.path.join(game or game_dir()[0], 'Content', 'Images', 'Tiles_%s.xnb' % key))
    os.makedirs(os.path.dirname(p), exist_ok=True); np.savez_compressed(p, **have)
    return have[key]


def check(out):
    ok = True
    for f in FILES:
        p = os.path.join(out, f)
        print('   %-22s %s' % (f, '%d bytes' % os.path.getsize(p) if os.path.exists(p) else 'MISSING'))
        ok &= os.path.exists(p)
    return ok


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = os.path.abspath(sys.argv[sys.argv.index('--out') + 1]) if '--out' in sys.argv else os.path.abspath(OUT)
    if '--out' in sys.argv: args.remove(sys.argv[sys.argv.index('--out') + 1])
    cmd = args[0] if args else 'check'
    if cmd == 'build':
        game, how = game_dir(args[1] if len(args) > 1 else None)
        print('game folder: %s (from %s)' % (game, how)); print('writing to: %s' % out)
        os.makedirs(out, exist_ok=True)
        print('   font: %d characters' % build_font(game, out))
        print('   names: %d items, %d prefixes' % build_names(game, out))
        n, t, miss = build_creatures(game, out)
        print('   creatures: %d pictures (from %s), %d npc names%s' % (n, os.path.relpath(CREATURES), t, '; not found: ' + ', '.join(miss) if miss else ''))
        check(out)
    elif cmd == 'check':
        print('game files in %s:' % out); sys.exit(0 if check(out) else 1)
    else:
        print(__doc__); sys.exit(2)
