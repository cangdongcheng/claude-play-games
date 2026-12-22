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
FILES = ('font_mouse_text.npz', 'item_names_en.json', 'prefix_names_en.json')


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
        check(out)
    elif cmd == 'check':
        print('game files in %s:' % out); sys.exit(0 if check(out) else 1)
    else:
        print(__doc__); sys.exit(2)
