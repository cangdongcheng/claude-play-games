"""One grabber for the film and for my loop (20 Dec 2026: the recorder and my loop each copied the screen, and together they
slowed the game to 0.55-0.91; this laptop has ONE graphics chip for the game, the copy and the film).

The recorder (watch_player.watch, light=True) already holds every picture of the game it films. While somebody asks for them
it puts the newest one, whole and unshrunk (the game's own picture, bgra), into a named piece of shared memory; my loop's
grab (terra_io.grab) takes it from there and falls back to its own screen copy when there is none, or when it is not FRESH.
Only the game's picture, only while the game is in front: exactly what the film holds, nothing more.

    Writer(w, h).publish(bgra_rows)      the recorder; publishes only while a reader asked within the last WANT seconds
    read(box_px, size)                   the loop: an RGB array of the box (pixels of the game's picture), or None

Never stale: a picture older than MAX_AGE is not given (the live loop once saw one old picture for 60 s and felt neither hit
nor death). Never torn: a counter is odd while the writer writes; a reader that saw it move reads again.
    shared_frame.py selftest
"""
import struct, sys, time

NAME, HEAD = "claude_play_games_frame_v1", 64
FMT = "<QdIId"                      # counter, stamp (time.time() when published), width, height, wanted (time.time() of the last ask)
MAX_W, MAX_H = 1920, 1200
MAX_AGE, WANT = 0.15, 2.0


def _open(create, name):
    from multiprocessing import shared_memory
    if create:
        try: return shared_memory.SharedMemory(name=name, create=True, size=HEAD + MAX_W * MAX_H * 4)
        except FileExistsError: return shared_memory.SharedMemory(name=name)           # a reader still holds the last one: write into it
    return shared_memory.SharedMemory(name=name)


class Writer:
    def __init__(self, name=NAME, clock=time.time):
        import numpy as np
        self.np, self.clock = np, clock; self.m = _open(True, name); self.seq = 0; self.sent = 0
        struct.pack_into(FMT, self.m.buf, 0, 0, 0.0, 0, 0, 0.0)

    def wanted(self):
        return self.clock() - struct.unpack_from(FMT, self.m.buf, 0)[4] < WANT

    def publish(self, rows):
        """rows: (h, w, 4) bgra, any strides. Copied once (about 2 ms for 1920 x 1080). Returns True when published."""
        if not self.wanted(): return False
        h, w = rows.shape[:2]
        if w > MAX_W or h > MAX_H: return False
        self.seq += 1; struct.pack_into("<Q", self.m.buf, 0, self.seq)                   # odd: being written
        dst = self.np.frombuffer(self.m.buf, self.np.uint8, count=h * w * 4, offset=HEAD).reshape(h, w, 4); self.np.copyto(dst, rows[:, :, :4]); del dst
        struct.pack_into("<dII", self.m.buf, 8, self.clock(), w, h)
        self.seq += 1; struct.pack_into("<Q", self.m.buf, 0, self.seq); self.sent += 1; return True

    def close(self):
        try: struct.pack_into("<d", self.m.buf, 8, 0.0); self.m.close()
        except Exception: pass


_r = {"m": None, "tried": 0.0, "name": None, "given": 0, "asked": 0}


def read(box_px, size, name=NAME, max_age=MAX_AGE, clock=time.time):
    """The box (x0, y0, x1, y1 in pixels of the game's picture) as RGB, or None: no recorder, picture older than max_age,
    not the size the game has now (size = (w, h)), or torn three times. Every call says "wanted", so the recorder starts."""
    import numpy as np
    now = clock(); _r["asked"] += 1
    if _r["m"] is None or _r["name"] != name:
        if now - _r["tried"] < 1.0 and _r["name"] == name: return None
        _r["tried"], _r["name"] = now, name
        try: _r["m"] = _open(False, name)
        except Exception: _r["m"] = None; return None
    buf = _r["m"].buf
    struct.pack_into("<d", buf, 24, now)                                                 # wanted
    for _ in range(3):
        s1, stamp, w, h, _w = struct.unpack_from(FMT, buf, 0)
        if s1 % 2: time.sleep(.001); continue
        if now - stamp > max_age:
            if now - stamp > 5.0 and now - _r["tried"] > 1.0:                            # the recorder may have been started anew: look for its new memory
                try: _r["m"].close()
                except Exception: pass
                _r["m"] = None
            return None
        if (w, h) != tuple(size): return None
        x0, y0, x1, y1 = box_px
        if not (0 <= x0 < x1 <= w and 0 <= y0 < y1 <= h): return None
        a = np.frombuffer(buf, np.uint8, count=h * w * 4, offset=HEAD).reshape(h, w, 4)[y0:y1, x0:x1, 2::-1].copy()
        if struct.unpack_from("<Q", buf, 0)[0] == s1: _r["given"] += 1; return a
    return None


def selftest():
    import numpy as np
    ok = True
    def check(c, what):
        nonlocal ok; ok &= bool(c); print("ok  " if c else "BAD ", what)
    name = f"cpg_frame_test_{int(time.time() * 1000) % 100000}"; T = [1000.0]; clock = lambda: T[0]
    check(read((0, 0, 4, 4), (8, 6), name=name, clock=clock) is None, "no recorder: None (the caller copies the screen itself)")
    w = Writer(name=name, clock=clock); pic = np.arange(6 * 8 * 4, dtype=np.uint8).reshape(6, 8, 4)
    check(w.publish(pic) is False, "nobody asked: nothing is published")
    T[0] += 1.1; check(read((0, 0, 4, 4), (8, 6), name=name, clock=clock) is None and w.wanted(), "the first ask gets None and switches publishing on")
    check(w.publish(pic) is True, "asked: published")
    a = read((1, 2, 5, 4), (8, 6), name=name, clock=clock); check(a is not None and a.shape == (2, 4, 3) and (a == pic[2:4, 1:5, 2::-1]).all(), "the box comes back as RGB, pixel for pixel")
    check(read((1, 2, 5, 4), (9, 6), name=name, clock=clock) is None, "the game's picture has another size now: None")
    check(read((1, 2, 9, 4), (8, 6), name=name, clock=clock) is None, "a box outside the picture: None")
    T[0] += MAX_AGE + .01; check(read((1, 2, 5, 4), (8, 6), name=name, clock=clock) is None, f"a picture older than {MAX_AGE} s: None, never a stale one")
    w.publish(pic); struct.pack_into("<Q", w.m.buf, 0, w.seq + 1); check(read((1, 2, 5, 4), (8, 6), name=name, clock=clock) is None, "the writer is in the middle of a picture (odd counter): None, never a torn one")
    struct.pack_into("<Q", w.m.buf, 0, w.seq); T[0] += WANT + .1; check(w.publish(pic) is False, f"no ask for {WANT} s: publishing stops by itself")
    strided = np.zeros((6, 20, 4), np.uint8); strided[:, 3:11] = pic; read((0, 0, 1, 1), (8, 6), name=name, clock=clock)
    check(w.publish(strided[:, 3:11]) and (read((0, 0, 8, 6), (8, 6), name=name, clock=clock) == pic[:, :, 2::-1]).all(), "a cropped (strided) picture is published whole")
    w.close(); _r["m"].close(); _r["m"] = None
    print("shared_frame selftest:", "ALL OK" if ok else "FAILED"); return ok


if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]: sys.exit(0 if selftest() else 1)
    raise SystemExit(__doc__)
