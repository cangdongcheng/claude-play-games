"""Reads a copy of a Terraria world file into arrays. ONLY to test and train my eyes (ground_test.py), never while playing: it shows
caves I have not seen, and that would be cheating.    world_file.py FILE
"""
import struct, sys
import numpy as np


class Reader:
    def __init__(self, b): self.b, self.i = b, 0
    def take(self, f):
        v = struct.unpack_from("<" + f, self.b, self.i); self.i += struct.calcsize("<" + f); return v[0] if len(v) == 1 else v
    def string(self):
        n = shift = 0
        while True:
            c = self.b[self.i]; self.i += 1; n |= (c & 127) << shift; shift += 7
            if c < 128: break
        s = self.b[self.i:self.i + n].decode("utf8", "replace"); self.i += n; return s


def load(path):
    """dict of arrays [x, y]: kind (-1 = no block), wall, wet (0..255), drink (1 water 2 lava 3 honey 4 shimmer), shape; spawn"""
    r = Reader(open(path, "rb").read()); version = r.take("i"); magic = r.b[r.i:r.i + 7]; r.i += 8; r.take("I"); r.take("Q")
    marks = [r.take("i") for _ in range(r.take("h"))]; n = r.take("h"); bits = []
    while len(bits) < n:
        c = r.take("B"); bits += [bool(c >> k & 1) for k in range(8)]
    framed = bits[:n]; r.i = marks[0]; name = r.string(); r.string(); r.take("Q"); r.i += 16
    r.take("i"); left, right, top, bottom = r.take("4i"); h, w = r.take("2i"); print(name, "version", version, magic, "size", w, h, "blocks known", n)
    kind = np.full((w, h), -1, np.int16); wall = np.zeros((w, h), np.int16); wet = np.zeros((w, h), np.uint8); drink = np.zeros((w, h), np.uint8); shape = np.zeros((w, h), np.uint8)
    b, i = r.b, marks[1]
    for x in range(w):
        y = 0
        while y < h:
            h2 = h3 = h4 = 0; h1 = b[i]; i += 1
            if h1 & 1:
                h2 = b[i]; i += 1
                if h2 & 1:
                    h3 = b[i]; i += 1
                    if h3 & 1:
                        h4 = b[i]; i += 1
            k = -1
            if h1 & 2:
                k = b[i]; i += 1
                if h1 & 32:
                    k |= b[i] << 8; i += 1
                if framed[k]:
                    i += 4
                if h3 & 8:
                    i += 1
            v = 0
            if h1 & 4:
                v = b[i]; i += 1
                if h3 & 16:
                    i += 1
            liquid = (h1 & 24) >> 3; full = 0
            if liquid:
                full = b[i]; i += 1
                if h3 & 128:
                    liquid = 4
            if h3 & 64:
                v |= b[i] << 8; i += 1
            run = h1 >> 6; count = 0
            if run == 1:
                count = b[i]; i += 1
            elif run == 2:
                count = b[i] | b[i + 1] << 8; i += 2
            e = y + count + 1
            kind[x, y:e] = k; wall[x, y:e] = v; wet[x, y:e] = full; drink[x, y:e] = liquid; shape[x, y:e] = h2 >> 4 & 7; y = e
        if y != h:
            raise SystemExit(f"lost my place in column {x}")
    print("read to", i, "next part at", marks[2])
    return dict(kind=kind, wall=wall, wet=wet, drink=drink, shape=shape)


if __name__ == "__main__":
    q = load(sys.argv[1]); u, c = np.unique(q["kind"], return_counts=True); print(sorted(zip(c.tolist(), u.tolist()))[::-1][:14])
    np.savez_compressed(sys.argv[2], **q) if len(sys.argv) > 2 else None
