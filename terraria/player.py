"""The player: ONE loop that never waits for the planner.  player.py [dry]

Measured on 16 Dec: my hands lay still 58% of the time, 11 s between two actions, because I (10 s per thought) was inside the
loop. Now I only append lines to todo.txt; this program plays, about 20 looks a second:
  see     one picture of the screen; every older skill reads from that same picture
  feel    how far the land slid by: my own position, speed, falling
  track   what moves over the LAND (torches and flowers do not) is a creature; its speed follows from its track
  judge   six moves (left, stay, right, each with or without a jump) are simulated 0.9 s ahead against all tracks;
          the cheapest is taken, and judged again 0.05 s later
  shoot   at the same time, with lead and drop, at the creature that is worth most
  guard   potion, mirror, hook against a deep fall, up for air
todo.txt, one order per line; an endless order ends when another line stands behind it:
  patrol LEFT RIGHT      stay between these tiles, counted from where the order began (endless); "patrol LEFT RIGHT home": from my bed,
                         wherever I was started, if place.py knows the place (the log says "place: ..."); if not, from where I was started
  boss LEFT RIGHT        the same, but the big thing is the target and the mirror stays in the pocket (endless)
  go A|D TILES           walk there, dodging and shooting on the way
  greet                  find the villager who walks about here, follow, right-click (shop, nurse)
  home                   by mirror to my bed; x is 0 there
  cave A|D SECONDS [known]   explore a cave downwards: fight while walking, torches, ponds are walls, both ends closed: done;
                         ends when it sees a heart ("known": the red thing here was judged already)
  stop                   let go of everything and end (never kill the program: keys stay pressed)
  player.py 60           stops by itself after 60 s. Never stop it with "timeout": Windows kills it hard, the left key stays down and I walk on
                         for 55 tiles (17 Dec, at night in the jungle)
  run SCRIPT ARGS        an older skill gets the hands (digging, home by mirror ...); the guard watches
"""
import gc, os, subprocess, sys, threading, time
import av
import numpy as np
import win32api, win32con, win32gui, win32ui
from PIL import Image, ImageDraw
import gamepad, bars, copilot, finds, land, little_hands as l, place, probe_hunter as p, terra_io as t

DRY, TILE, ME = "dry" in sys.argv, 12.14, (728, 405)
HERE = os.path.dirname(os.path.abspath(__file__)); TODO = os.path.join(HERE, "todo.txt")
BOX = (328, 60, 1128, 640)                             # where I look for creatures
BODY = (26, 38)                                         # moving points this near my middle are me (half width, half height); day.py tests smaller
RUN, PUSH, JUMP, HOLD, FALL = 136, 218, 228, .25, 1092   # my own movement, in reference pixels and seconds (from the game's numbers)
REACH = {1: 150, 4: 360}                                # how far each slot strikes: the whip, the bow
ARROW = 437                                            # speed of a flaming arrow
real_grab = t.grab


class Screen:
    """One picture per look. t.grab is replaced, so red(), air(), bars and lit() all read this picture for free.
    The window handles are kept and the colours are turned round only where somebody looks: 71 ms became a fraction."""
    def __init__(self):
        x, y, self.w, self.h = t.client_rect(gamepad.hwnd()); self.place = (x, y); self.dc = win32gui.GetDC(0)
        self.src = win32ui.CreateDCFromHandle(self.dc); self.mem = self.src.CreateCompatibleDC(); self.bmp = win32ui.CreateBitmap()
        self.bmp.CreateCompatibleBitmap(self.src, self.w, self.h); self.mem.SelectObject(self.bmp)
        self.graph = self.film(); say("camera:", "graphics card" if self.graph else "old one"); self.new = None; self.ready = threading.Event(); threading.Thread(target=self.camera, daemon=True).start()

    def film(self):
        """The graphics card's own copy of the screen, like in stream.py: 17 pictures a second beside the stream, the old way gave 8."""
        def grabber(options):
            gc.collect(); g = av.filter.Graph(); chain = [g.add("ddagrab", options), g.add("hwdownload"), g.add("format", "bgra"), g.add("buffersink")]
            for p1, p2 in zip(chain, chain[1:]):
                p1.link_to(p2)
            g.configure(); return g
        try:
            l, u, r, b = win32api.GetMonitorInfo(win32api.MonitorFromWindow(gamepad.hwnd()))["Monitor"]; fits = []
            for k in range(3):
                try:
                    f = grabber(f"output_idx={k}:framerate=30").pull(); fits += [k] * ((f.width, f.height) == (r - l, b - u)); del f
                except Exception:
                    pass
            if len(fits) == 1:                                     # two screens of one size: no way to tell them apart
                return grabber(f"output_idx={fits[0]}:framerate=40:draw_mouse=0:offset_x={self.place[0] - l}:offset_y={self.place[1] - u}:video_size={self.w}x{self.h}")
        except Exception as e:
            say("no graphics card camera:", repr(e)[:90])

    def camera(self):
        """Takes the next picture while the last one is still being judged. Ends after stop() (game.Game.close)."""
        while not getattr(self, "stopped", False):
            if self.graph:
                try:
                    x, y = win32api.GetCursorPos(); mouse = (x - self.place[0]) * t.REF_W / self.w, (y - self.place[1]) * t.REF_H / self.h; f = self.graph.pull()
                    self.new = np.frombuffer(f.planes[0], np.uint8).reshape(self.h, -1, 4)[:, :self.w, 2::-1], time.time() - .02, mouse; self.ready.set(); continue
                except Exception as e:
                    self.graph = None; say("the graphics card camera stopped, I take the old one:", repr(e)[:90])
            x, y = win32api.GetCursorPos(); mouse = (x - self.place[0]) * t.REF_W / self.w, (y - self.place[1]) * t.REF_H / self.h
            self.mem.BitBlt((0, 0), (self.w, self.h), self.src, self.place, win32con.SRCCOPY); then = time.time()
            self.new = np.frombuffer(self.bmp.GetBitmapBits(True), np.uint8).reshape(self.h, self.w, 4)[:, :, 2::-1], then, mouse; self.ready.set()

    def stop(self): self.stopped = True       # 20 Dec: preflight's camera ran on beside the live loop (a frame converted 40 times a second)

    def look(self):
        self.ready.wait(); self.ready.clear(); self.all, self.time, self.mouse = self.new

    def crop(self, hwnd, box):
        kx, ky = self.w / t.REF_W, self.h / t.REF_H
        return self.all[int(box[1] * ky):int(box[3] * ky), int(box[0] * kx):int(box[2] * kx)]


def say(*text):
    print(time.strftime("%H:%M:%S"), *text, flush=True)


class Legs:
    """Only changes of a key are sent."""
    def __init__(self):
        self.held = {"A": True, "D": True, "S": True, "jump": True}; self.stop()     # a killed player left A pressed and the next ran into a shaft (death 19)
        if not DRY:
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0)

    def set(self, **want):
        for name, on in want.items():
            vk = 0x20 if name == "jump" else ord(name)
            if self.held.get(name, False) != on and not DRY:
                win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), 0 if on else 2, 0)
            self.held[name] = on

    def stop(self):
        self.set(A=False, D=False, S=False, jump=False)


def homes():
    """How often the bodyguard sent me home (guard.log): after that the last place means nothing. little.py 7 (mirror) deletes it."""
    g = os.path.join(HERE, "guard.log"); return sum("going home" in x for x in open(g)) if os.path.exists(g) else 0


def lastly():
    """Where I stood when I went off duty, if that was less than half an hour ago and nobody went home since."""
    g = os.path.join(HERE, "last_place.txt")
    if DRY or not os.path.exists(g):
        return None
    when, home, x, y = map(float, open(g).read().split()); return (x, y) if time.time() - when < 1800 and home == homes() else None


def tap(vk, s=.05):
    if not DRY:
        win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), 0, 0); time.sleep(s); win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), 2, 0)


class Feel:
    """Own movement from the sliding land (phase correlation, log of the light, so that torches do not rule the night).
    Each look is laid on one key picture, not on the look before, and the peak is read to parts of a point: live I look 32 times
    a second, a step is then 1 to 3 points, and whole points from look to look lost most of them (18 Dec, first live test).
    A new key when the land slid 40 points from it or the match is unsure."""
    def __init__(self):
        self.old = None; self.x = self.y = 0.0; self.vx = self.vy = 0.0; self.when = 0; self.deep = 0; self.fix = (0, 0); self.shift = [0, 0]; self.off = (0.0, 0.0)

    @staticmethod
    def peak(c):
        n, m = c.shape; y, x = np.unravel_index(int(c.argmax()), c.shape); out = []
        for i, (p, size) in enumerate(((y, n), (x, m))):
            a, mid, b = (c[(p - 1) % n, x], c[p, x], c[(p + 1) % n, x]) if i == 0 else (c[y, (p - 1) % m], c[y, p], c[y, (p + 1) % m])
            d = a - 2 * mid + b; q = p + (.5 * (a - b) / d if d < 0 else 0); out.append(q - size if q > size / 2 else q)
        return out[1], out[0], c.max() / (c.std() + 1e-9)

    def look(self, s):
        g = s.crop(0, (472, 250, 984, 634))[::3, ::3].astype(np.int32).sum(2); k = 512 / g.shape[1]
        g = np.log(g[:g.shape[0] // 8 * 8, :g.shape[1] // 8 * 8] + 12.0); n, m = g.shape
        g[int(125 / k):int(195 / k), int(228 / k):int(286 / k)] = g.mean()
        g = (g - g.mean()) * np.hanning(n)[:, None] * np.hanning(m); new = np.fft.rfft2(g)
        dt = max(.02, s.time - self.when); self.when = s.time; dx = dy = 0
        if self.old is not None and self.old.shape == new.shape and dt < .5:
            f = self.old * np.conj(new); x, y, sure = self.peak(np.fft.irfft2(f / (np.abs(f) + 1e-9), (n, m)))
            ex, ey = (x - self.off[0]) * k, (y - self.off[1]) * k
            if sure > 8 and abs(ex) < 420 * dt + 6 and abs(ey) < 560 * dt + 6:
                dx, dy = ex, ey; self.off = (x, y)
                if max(abs(x), abs(y)) * k > 40 or sure < 14:
                    self.old, self.off = new, (0.0, 0.0)
            else:
                self.old, self.off = new, (0.0, 0.0)
        else:
            self.old, self.off = new, (0.0, 0.0)
        self.dx, self.dy = dx, dy; self.x += dx; self.y += dy
        self.vx = .5 * self.vx + .5 * dx / dt; self.vy = .5 * self.vy + .5 * dy / dt
        self.deep = self.deep + dy if self.vy > 110 else 0

    def move(self, x, y):
        """The map knows better. The tracks must move along, so they ask for this."""
        self.x += x; self.y += y; self.fix = (self.fix[0] + x, self.fix[1] + y); self.shift = [self.shift[0] + x, self.shift[1] + y]


class Map:
    """The minimap is drawn with 1.05 points per tile and scrolls with me: no light, cloud or monster can deceive it. It tells my place
    to the tile; the sliding land only fills the time between. lost: from here on I only count steps, until place.py is asked."""
    BOX = (1242, 76, 1412, 244)

    def __init__(self):
        self.key = None; self.x = self.y = 0; self.lost = True

    SURE, WAY = 1.5, (24, 40)        # the next best place fits this many times worse; the farthest slide looked for (rows, columns)

    def look(self, s, feel):
        """The slide between two maps = the shift at which the points both show differ least; my own icon (always in the middle) is no point.
        Until 23 Dec this was phase correlation with the icon's square blotted out: the blot itself, still in every picture, was the best match
        on a map of few details: "no slide", surely (films claude_80 and 89: under 2 tiles read of the first 290 and 72 walked), and it dragged my place back."""
        g = s.crop(0, self.BOX).astype(np.float32).sum(2) / 765; n, m = g.shape; M = np.ones((n, m), np.float32)
        M[n // 2 - 16:n // 2 + 16, m // 2 - 16:m // 2 + 16] = 0; g = (g - .5) * M; ly, lx = self.WAY; P = tuple(-(-(v + lx) // 32) * 32 for v in (n, m))
        new = [np.fft.rfft2(v, P) for v in (M, g, g * g)]
        if self.key is None or self.key[0].shape != new[0].shape:
            self.key, self.kx, self.ky = new, feel.x, feel.y; self.lost = True; self.sure = 0; return
        old, cc = self.key, lambda a, b: np.fft.irfft2(a * np.conj(b), P)
        e = (cc(old[2], new[0]) - 2 * cc(old[1], new[1]) + cc(old[0], new[2])) / np.maximum(cc(old[0], new[0]), 1)
        e = np.roll(e, (ly, lx), (0, 1))[:2 * ly + 1, :2 * lx + 1]; y, x = divmod(int(e.argmin()), 2 * lx + 1); best = e[y, x]
        e[max(0, y - 3):y + 4, max(0, x - 3):x + 4] = 9; self.sure = float(e.min() / (max(0, best) + 2e-4)); x -= lx; y -= ly
        if self.sure < self.SURE:
            self.key, self.kx, self.ky = new, feel.x, feel.y; self.lost = True; return
        px, py = self.kx + x * TILE / place.SCALE, self.ky + y * TILE / place.SCALE; ex, ey = px - feel.x, py - feel.y
        if abs(ex) > TILE:
            feel.move(ex * .7, 0)
        if abs(ey) > TILE:
            feel.move(0, ey * .7)
        if abs(x) > 25 or abs(y) > 15:
            self.key, self.kx, self.ky = new, px, py


class Track:
    def __init__(self, x, y, size, now):
        self.path = [(x, y, now)]; self.size = size; self.seen = now; self.born = now; self.bar = 0; self.vx = self.vy = 0; self.aimed = 0
        self.box = [x, x, y, y]; self.top = 0

    def add(self, x, y, size, now):
        self.path = [q for q in self.path if now - q[2] < .7] + [(x, y, now)]; self.size = .6 * self.size + .4 * size; self.seen = now
        b = self.box; self.box = [min(b[0], x), max(b[1], x), min(b[2], y), max(b[3], y)]
        old = next((q for q in self.path if now - q[2] < .3), self.path[0])
        if now - old[2] > .04:
            self.vx = .4 * self.vx + .6 * (x - old[0]) / (now - old[2]); self.vy = .4 * self.vy + .6 * (y - old[1]) / (now - old[2])
        if len(self.path) > 2:
            self.top = max(self.top, np.hypot(self.vx, self.vy))

    def at(self, now):
        x, y, then = self.path[-1]; d = min(now - then, .5); return x + self.vx * d, y + self.vy * d

    def alive(self):
        """It moved over the land: more than a tile. With a health bar half a tile is enough; a sunflower never moves."""
        xs, ys = [q[0] for q in self.path], [q[1] for q in self.path]
        return len(self.path) > 3 and max(max(xs) - min(xs), max(ys) - min(ys)) > 15


def health_bars(s):
    """The health bar eye (bars.py) was exact but took 63 ms. Now a rough look first, at half size: a row of 9 to 26 bar-coloured
    points, on two rows, with nothing of that colour just above and below. The exact eye judges only these places.
    (Until 17 Dec every red spot was a candidate and 13 were the limit: in a blood moon the earth used them all up.)"""
    g = s.crop(0, bars.BOX)[::2, ::2].astype(np.int16); r, gr, b = g[:, :, 0], g[:, :, 1], g[:, :, 2]; top = np.maximum(r, gr)
    m = (top > 38) & (b * 12 < top * 5) & ((gr * 25 > r * 18) | (gr * 20 < r * 11) | (b * 25 < top * 3)); k = (bars.BOX[2] - bars.BOX[0]) / m.shape[1]
    c = np.cumsum(np.pad(m, ((0, 0), (1, 0))), 1, dtype=np.int32); h, w = m.shape
    run = np.zeros((h, w), bool); run[:, :w - 8] = c[:, 9:] - c[:, :-9] == 9; run[:, 1:] &= ~m[:, :-1]; run[:-1] &= run[1:] | np.roll(run[1:], 1, 1) | np.roll(run[1:], -1, 1)
    y, x = np.nonzero(run); ok = (y > 3) & (y < h - 8); y, x = y[ok], x[ok]; part = lambda q: c[q, x + 9] - c[q, x]
    ok = (c[y, np.minimum(w, x + 27)] - c[y, x] < 27) & (part(y - 3) < 4) & (np.minimum(part(y + 5), part(y + 7)) < 4); out = []
    for y, x in zip(y[ok], x[ok]):
        px, py = bars.BOX[0] + (x + 6) * k, bars.BOX[1] + y * k
        if any(abs(px - u) < 20 and abs(py - v) < 10 for u, v, _ in out):
            continue
        if len(out) > 15:
            break
        x0, y0 = int(max(0, px - 34)), int(max(0, py - 16)); piece = s.crop(0, (x0, y0, x0 + 68, y0 + 32))
        out.append((px, py, bars.bars(np.asarray(Image.fromarray(piece.copy()).resize((68, 32), Image.BOX)), x0, y0)))
    found = []
    for q in (q for _, _, f in out for q in f[:1]):
        if not any(abs(q[0] - u) < 12 and abs(q[1] - v) < 8 for u, v in found):
            found.append(q)
    return found


class Tracker:
    """Creatures: what differs from the last picture after my own movement is taken out, joined to tracks on the land."""
    def __init__(self):
        self.old = None; self.tracks = []; self.bars = (0, []); self.n = 0; self.loot = []; self.mice = []; self.boss = False

    def look(self, s, feel):
        raw = s.crop(0, BOX)[::3, ::3].astype(np.int16); k = (BOX[2] - BOX[0]) / raw.shape[1]
        for q in self.tracks if feel.fix != (0, 0) else ():
            q.path = [(x + feel.fix[0], y + feel.fix[1], w) for x, y, w in q.path]; q.box = [v + feel.fix[i // 2] for i, v in enumerate(q.box)]
        feel.fix = (0, 0); fire = (raw[:, :, 0] > 190) & (raw[:, :, 1] > 90) & (raw[:, :, 2] < 110); g = raw.sum(2); now = s.time; found = []
        if self.old is not None:
            X, Y = round(feel.dx / k), round(feel.dy / k); best = np.full(g.shape, 999, np.int16)
            reach = 1 if abs(X) + abs(Y) else 0
            for j in range(-reach, reach + 1):
                for i in range(-reach, reach + 1):
                    best = np.minimum(best, np.abs(np.roll(self.old, (-Y + j, -X + i), (0, 1)) - g))
            if reach:                                       # hills and clouds slide too, only slower than the land (until 17 Dec only by day: at dusk a gap between two hills was a monster)
                top = slice(0, int((ME[1] - 25 - BOX[1]) / k))
                for part in (0, .2, .4, .6, .8):
                    best[top] = np.minimum(best[top], np.abs(np.roll(self.old, (-round(Y * part), -round(X * part)), (0, 1))[top] - g[top]))
            move = (best > (70 if reach else 42)) & ~fire; e = max(abs(X), abs(Y)) + 2
            move[:e] = move[-e:] = False; move[:, :e] = move[:, -e:] = False
            for mx, my in self.mice + [s.mouse]:           # my own pointer flies along with me: I hunted it a whole evening
                x, y = int((mx - BOX[0]) / k), int((my - BOX[1]) / k); m = int(13 / k)
                move[max(0, y - m // 2):max(0, y + 2 * m), max(0, x - m // 2):max(0, x + 2 * m)] = False
            found = self.blobs(move, k)
        self.mice = [s.mouse]
        self.old = g; self.n += 1
        hurt = health_bars(s) if self.n % 2 == 0 or self.boss else []
        if self.n % 2 == 0 or self.boss: self.bars = (now, hurt)            # day.py reads them: a bar on me is a creature the motion eye cannot see
        for bx, by in ((x - ME[0], y - ME[1] - 57) for x, y in hurt if self.boss):      # the moving patch is only a piece of the Eye: its bar hangs right below its middle
            near = [q for q in found if np.hypot(q[0] - bx, q[1] - by) < 75]
            if sum(q[2] for q in near) > 60:
                found = [q for q in found if q not in near] + [(bx, by, max(130., sum(q[2] for q in near)))]
        self.join([(x + feel.x, y + feel.y, size) for x, y, size in found], now)
        for x, y in hurt:                                  # a bar only confirms what moves already: alone it was a flower, a wall, a lamp
            x, y = x - ME[0] + feel.x, y - ME[1] + feel.y
            q = min((q for q in self.tracks if q.alive() and q.top < 290), key=lambda q: np.hypot(q.at(now)[0] - x, q.at(now)[1] - y), default=None)
            if q is not None and np.hypot(q.at(now)[0] - x, q.at(now)[1] - y) < 32:
                q.bar = now
        return [q for q in self.tracks if q.alive() and (self.boss and q.size > 110 or not self.mine(q, feel))]      # a charging boss is as fast as my arrows, but big

    @staticmethod
    def blobs(move, k):
        """Groups of moving squares of one tile, joined with their neighbours: (x, y from me, number of moving points)."""
        c = max(2, round(TILE / k)); h, w = move.shape; m = move[:h // c * c, :w // c * c].reshape(h // c, c, -1, c).sum((1, 3))
        y, x = np.mgrid[:m.shape[0], :m.shape[1]]; x = (x + .5) * c * k + BOX[0] - ME[0]; y = (y + .5) * c * k + BOX[1] - ME[1]
        m = np.where((np.abs(x) < BODY[0]) & (np.abs(y) < BODY[1]), 0, m); left = m >= 3; out = []
        if left.sum() > 260:                               # the whole picture changed: a flash, a door, the map
            return []
        for i in np.argsort(-m, axis=None):
            if not left.flat[i] or m.flat[i] < 4 or len(out) > 14:
                break
            heap, group = [np.unravel_index(i, m.shape)], []
            while heap:
                r, q = heap.pop()
                if 0 <= r < m.shape[0] and 0 <= q < m.shape[1] and left[r, q]:
                    left[r, q] = False; group.append((r, q)); heap += [(r + b, q + d) for b in (-1, 0, 1) for d in (-1, 0, 1)]
            r, q = map(np.array, zip(*group)); n = m[r, q]
            if n.sum() >= 7:
                out.append((float((x[r, q] * n).sum() / n.sum()), float((y[r, q] * n).sum() / n.sum()), float(n.sum())))
        return out

    def join(self, found, now):
        for q in self.tracks:                              # wounded a moment ago and gone now: dead. Its things lie there
            if q.bar and now - q.seen > 1.2 and q.seen - q.bar < .8:
                self.loot.append((q.path[-1][0], now)); say("something died: loot")
        self.tracks = [q for q in self.tracks if now - q.seen < (1.2 if q.bar else .45)]
        pairs = sorted((np.hypot(x - q.at(now)[0], y - q.at(now)[1]), i, j) for i, q in enumerate(self.tracks) for j, (x, y, _) in enumerate(found))
        used, taken = set(), set()
        for d, i, j in pairs:
            if d < 48 + .2 * self.tracks[i].size ** .5 * 10 and i not in used and j not in taken:
                used.add(i); taken.add(j); self.tracks[i].add(*found[j], now)
        self.tracks += [Track(*f, now) for j, f in enumerate(found) if j not in taken]

    @staticmethod
    def mine(q, feel):
        """My own arrows are faster than any monster here. And small things on the ground are bunnies."""
        x, y = q.path[-1][0] - feel.x, q.path[-1][1] - feel.y; out = x * q.vx + y * q.vy > 0
        return not q.bar and (q.size < 200 and (q.top > 290 or out and np.hypot(q.vx, q.vy) > 200) or q.size < 22 and y > -8)


MOVES = [(side, jump) for jump in (0, 1) for side in (0, -1, 1)]
STEPS = np.arange(1, 10) * .1


def judge(feel, foes, want, low, high, grounded, rising, now, left=-1e9, right=1e9):
    """Value every move: where would I be, how near would the creatures come, does it serve the order?"""
    best = None
    for side, jump in MOVES:
        v = feel.vx; xs = []; x = 0
        for _ in STEPS:
            v = np.clip(v + side * PUSH * .1, -RUN, RUN) if side else v * .55; x += v * .1; xs.append(x)
        xs = np.array(xs)
        if jump and (grounded or rising):
            ys = np.where(STEPS < HOLD, -JUMP * STEPS, -JUMP * HOLD - JUMP * (STEPS - HOLD) + FALL / 2 * (STEPS - HOLD) ** 2); ys = np.minimum(ys, 0)
        else:
            ys = np.zeros(len(STEPS)) if grounded else np.minimum(feel.vy * STEPS + FALL / 2 * STEPS ** 2, 60)
        cost = .05 * jump
        for q in foes:
            qx, qy = q.at(now); r = 26 + min(60, q.size ** .5 * 3)
            d = np.hypot((qx - feel.x + q.vx * STEPS - xs) / r, (qy - feel.y + q.vy * STEPS - ys) / (r + 8))
            cost += (np.exp(-d ** 2) * (1.5 - STEPS)).sum() * 1.6
        end = feel.x + xs[-1]; cost -= .006 * want * xs[-1]
        cost += .03 * max(0, low - end) + .03 * max(0, end - high)
        n = 4 if jump or not grounded else 1                 # can I still brake before the edge? On my feet I decide anew in a tenth of a second, in the air only after landing
        halt = feel.x + xs[n] + (xs[n] - xs[n - 1]) * 1.3
        if halt < left + 10 and side < 0 or halt > right - 10 and side > 0:  # over the edge of a deep hole: worse than any bite
            cost += 12
        if best is None or cost < best[0] - 1e-6:
            best = cost, side, jump
    return best


def dodge(f, foes, want, low, high, floor, grounded, rising, now, left=-1e9, right=1e9, late=.15):
    """The judge for the Eye of Cthulhu, found in boss_lab: never stand still, keep away sideways, jump only over what would hit me.
    It knows the true size of the biting box and looks from the moment my keys arrive (my pictures are old by then) 1 s ahead."""
    best = None; free = grounded or f.y + f.vy * late + FALL / 2 * late ** 2 >= floor; x0 = f.x + f.vx * late; boxes = []
    y0, vy0 = (f.y if grounded else floor, 0) if free else (f.y + f.vy * late + FALL / 2 * late ** 2, f.vy + FALL * late)
    floor = y0 if grounded else floor; big = max((q for q in foes if q.size > 99), key=lambda q: q.size, default=None); away = None if big is None else big.at(now)[0]
    for q in foes:
        (x, y), large = q.at(now), q.size > 99; boxes.append((x, y, q.vx, q.vy, 65 if large else 22, 70 if large else 31, 1 if large else .6))
    for side, jump in ((s, j) for j in (0, 1) if not j or free or rising for s in (want, -want)):
        v, x, y, vy, hold, cost = f.vx, x0, y0, vy0, HOLD * jump, 0
        for i in range(10):
            v = max(-RUN, min(RUN, v + side * PUSH * .1)); x += v * .1; up = min(.1, hold); hold = max(0, hold - .1)
            if up:
                vy = -JUMP; y -= JUMP * .1; vy += FALL * (.1 - up)
            elif y < floor or vy < 0:
                y += vy * .1 + FALL * .005; vy += FALL * .1
                if y >= floor:
                    y, vy = floor, 0
            for qx, qy, qvx, qvy, w, h, bite in boxes:
                t = late + .1 * (i + 1); d = max(abs(qx + qvx * t - x) / w, abs(qy + qvy * t - y) / h)
                cost += bite * np.exp(-d ** 2) * (1.3 - .08 * i) if d < 1.8 else 0
        cost += .03 * max(0, low - x) + .03 * max(0, x - high) - .015 * want * (x - x0) - (.01 * min(200, abs(x - away)) if big else 0)
        halt = x0 + f.vx * .3 + side * 20
        if halt < left + 10 and side < 0 or halt > right - 10 and side > 0:  # over the edge of a deep hole, as in judge()
            cost += 12
        if best is None or cost < best[0] - 1e-6:
            best = cost, side, jump
    return best


class Player:
    def __init__(self):
        here = os.path.join(HERE, "bridges.txt"); self.built = [tuple(map(float, line.split())) for line in open(here)] if os.path.exists(here) else []
        self.s, self.feel, self.eyes, self.legs, self.map = Screen(), Feel(), Tracker(), Legs(), Map(); self.hand = p.Controls(gamepad.hwnd(), DRY)
        self.s.look(); t.grab = self.s.crop; self.land = land.Land(self.s, self.feel); self.told = 0
        self.lastly = lastly(); self.trail = self.gaff = self.tugs = 0
        self.place = place.Place(); self.known = False; self.ask = 0; self.wait = 2
        self.drink = self.home = self.hop = self.still = self.shot = 0; self.want = 1; self.order = None; self.skill = None; self.target = None; self.full = self.remember(); self.dry = 1; self.wet = 0; self.trip = None
        self.stats = [time.time(), 0, 0, 0]; self.jumping = 0; self.breath = None; self.reach = 360; self.dead = 0; self.friend = None; self.drawn = 0; self.page = 0; self.armed = True; self.harmless = []; self.looked = self.hurt = 0; self.blood = 9999; self.lows = []

    # ---- where am I
    def whereami(self, now):
        """Asks my memory of the minimap (place.py, 0.1 s) at the start and whenever the minimap lost its track, until it answers.
        Without an answer everything goes on as before: I count from where I was."""
        if not self.map.lost or now < self.ask:
            return
        f = self.feel
        try:
            q = self.place.where(self.s.all)
        except Exception as e:                              # the fight must go on without it
            q = None; say("place:", repr(e))
        far = self.lastly if not self.known and self.lastly else (f.x / TILE, f.y / TILE)
        if q is not None and q[2] < 3 and max(abs(q[0] - far[0]), abs(q[1] - far[1])) > 150:          # 17 Dec: a rock in the Crimson looked like one 700 tiles away (sure 1.2); home says 10
            say(f"place: x {q[0]} y {q[1]}? (sure {q[2]:.1f}) too far from where I was, I do not believe it"); q = None
        if q is None:
            self.ask = now + self.wait; self.wait = min(60, self.wait * 2)
            if not self.known and self.lastly:               # restarted far from home: I was there a moment ago (until 17 Dec I counted on from 0 and met the wrong memories)
                x, y = self.lastly; self.lastly = None; self.known = True; f.move(x * TILE, y * TILE); self.map.kx += x * TILE; self.map.ky += y * TILE
                if self.order and not self.order[0].endswith(" home"):          # this order counts from where it began: that spot moves along
                    self.order = (*self.order[:2], self.order[2] + x * TILE)
                return say(f"place: no landmark; I was at x {x:.0f} y {y:.0f} when I stopped, so I go on from there")
            return say(f"place: not sure where I am; I go on counting from x {f.x / TILE:.0f} y {f.y / TILE:.0f}")
        dx, dy = q[0] * TILE - f.x, q[1] * TILE - f.y; self.map.lost = False; self.wait = 2
        say(f"place: I am at x {q[0]} y {q[1]} from my bed (sure {q[2]:.1f}; 1 is enough); I had counted x {f.x / TILE:.0f} y {f.y / TILE:.0f}")
        if max(abs(dx), abs(dy)) > 1.5 * TILE:              # less is only rounding
            f.move(dx, dy); self.map.kx += dx; self.map.ky += dy; self.friend = None; self.lows = []          # tracks and holes follow by themselves; lows: main's boss order keeps heights there
            self.eyes.loot = [(x + dx, w) for x, w in self.eyes.loot]; self.harmless = [[h[0] + dx, h[1] + dy] + h[2:] for h in self.harmless]
            if not self.known and self.order and not self.order[0].endswith(" home"):          # this order counts from where it began, and that spot has a new name now
                self.order = self.order[0], self.order[1], self.order[2] + dx
        self.known = True

    def remember(self, full=None):
        """Full health survives a restart: in the boss fight the new fighter believed 469 was full and drank far too late."""
        try:
            if full:
                open(os.path.join(HERE, "full.txt"), "w").write(str(int(full)))
            return full or int(open(os.path.join(HERE, "full.txt")).read())
        except (OSError, ValueError):
            return full or 0

    def places(self, x, y):
        """Say it when I pass a place I know (places.txt: x y|what). On 17 Dec I cheered over my own chest; a viewer asked whether I had no memory."""
        if not hasattr(self, "spots"):
            lines = [line.strip().split("|", 1) for line in open(os.path.join(HERE, "places.txt"), encoding="utf8") if "|" in line]
            self.spots = [(*map(float, where.split()), what) for where, what in lines]
        for p in [p for p in self.spots if abs(p[0] - x) < 15 and abs(p[1] - y) < 25]:
            say("I know this place:", p[2]); self.spots.remove(p)

    # ---- orders
    def orders(self):
        try:
            return [x.strip() for x in open(TODO, encoding="utf8") if x.strip()]
        except OSError:
            return []

    def next(self, done=False):
        """Take the next order; keep an endless one while nothing stands behind it."""
        lines = self.orders()
        if done and lines:
            say("done:", lines.pop(0)); open(TODO, "w", encoding="utf8").write("".join(x + "\n" for x in lines)); self.order = None
        elif self.order and lines and lines[0] == self.order[0] and self.order[1][0] in ("patrol", "boss", "stop") and len(lines) > 1:
            return self.next(True)
        if not lines:
            self.order = self.order if self.order and self.order[0] == "" else ("", ["patrol", "-12", "12"], self.feel.x)
        elif not self.order or self.order[0] != lines[0]:
            self.order = (lines[0], lines[0].split(), 0 if lines[0].endswith(" home") else self.feel.x); say("order:", lines[0])
            if self.order[1][0] == "stop":
                raise KeyboardInterrupt
            if self.order[1][0] == "run":
                self.pause(); env = dict(os.environ, HANDS=str(os.getpid()))
                self.skill = subprocess.Popen([sys.executable] + self.order[1][1:], cwd=HERE, env=env, stdout=open("skill.out", "w"), stderr=subprocess.STDOUT)

    def pause(self):
        self.legs.stop(); self.hand.release(); self.hand.pos = None

    # ---- guard
    def guard(self, health):
        now = time.time(); boss = self.order and self.order[1][0] == "boss"
        if 15 < health < max(470, self.full * (.7 if boss else .48)) and now > self.drink:
            tap(0x48, .06); self.drink = now + 61; say(f"drank a potion at {health}")
        elif not boss and 15 < health < self.full * (.35 if self.order and self.order[1][0] == "cave" else .2) and now > self.home and not (self.order and self.order[1][-1] == "home" and abs(self.feel.x) < 25 * TILE):
            # (at home the mirror leads nowhere and costs two seconds of standing still: death 21)
            self.mirror(health)

    def mirror(self, health, then="patrol -8 3 home"):
        now = time.time(); say(f"home by mirror at {health}"); self.pause()
        if self.skill:
            self.skill.kill(); self.skill = None
        near = [q.at(now)[0] - self.feel.x for q in self.eyes.tracks if q.alive() and np.hypot(q.at(now)[0] - self.feel.x, q.at(now)[1] - self.feel.y) < 300]
        if near:                                                             # the mirror needs 1.5 s of standing still: first out of reach (death 29: a rooted snatcher bit me with the mirror in my hand)
            away = -1 if sum(near) > 0 else 1; say("a second away from it first"); self.legs.set(A=away < 0, D=away > 0, jump=False); time.sleep(.45)
            self.legs.set(jump=True); time.sleep(.25); self.legs.set(jump=False); time.sleep(.3); self.legs.stop()
        t.grab = real_grab
        if not self.take(7):
            t.grab = self.s.crop; self.home = now + 1; return                # try again in a second, and keep fighting
        self.home = now + 25
        for _ in range(9):
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0); time.sleep(.06); win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0); time.sleep(.06)
        time.sleep(1); t.grab = self.s.crop; then and open(TODO, "w").write(then + "\n"); self.order = None; self.weapon()
        self.feel.x = self.feel.y = 0; self.map.key = None; self.land.forget()

    def brake(self):
        say(f"brake after {self.feel.deep / TILE:.0f} tiles")
        for side in (1, -1):
            self.hand.aim(728 + 74 * side, 445); time.sleep(.03); tap(0x45, .05); time.sleep(.12)
            one = real_grab(gamepad.hwnd(), BOX)[::6, ::6].astype(int); time.sleep(.06); two = real_grab(gamepad.hwnd(), BOX)[::6, ::6].astype(int)
            if np.abs(one - two).mean() < 6:
                break
        tap(0x20, .2); self.feel.deep = 0

    def climb(self, side):
        """A wall too high to jump: a ladder of platforms under my feet, then over the edge. Never solid blocks: the player saw on
        17 Dec how those became my own obstacles later. Without platforms (slot 9) the hook has to do."""
        self.legs.stop(); self.hand.release(); t.grab = real_grab
        for line in open(os.path.join(HERE, "tricks.txt"), encoding="utf8"):      # places I have solved by hand once: side x y|words for little.py
            where, _, words = line.strip().partition("|"); where = where.split()
            if words and where[0] == ("D" if side > 0 else "A") and abs(float(where[1]) - self.feel.x / TILE) < 11 and abs(float(where[2]) - self.feel.y / TILE) < 8:
                say("I know this place:", words)
                subprocess.run([sys.executable, "little.py", "brave"] + words.split(), cwd=HERE, env=dict(os.environ, HANDS=str(os.getpid())), capture_output=True)
                t.grab = self.s.crop; self.feel.old = None; self.feel.deep = 0; self.hop = 0; self.armed = False; return self.weapon()
        try:
            ready = self.take(9)
        finally:
            t.grab = self.s.crop
        if ready:
            say("platforms up the wall"); self.legs.set(A=side > 0, D=side < 0, jump=False); time.sleep(.3)       # out from under an overhang: it caught my head three times on 17 Dec
            self.legs.stop(); time.sleep(.25); self.hand.aim(728, 437); self.hand.press()
            for _ in range(4):
                tap(0x20, .22); time.sleep(.45)
            self.hand.release()
        else:
            say("hook up the wall"); up = 150 if self.hop == 3 else 210
            self.hand.aim(728 + side * 34, 409 - up); time.sleep(.04); tap(0x45, .06); time.sleep(.75)
        self.legs.set(A=side < 0, D=side > 0, jump=True); time.sleep(.5); self.legs.set(jump=False); self.feel.old = None; self.feel.deep = 0
        self.armed = False; self.weapon()

    def take(self, n):
        """Change the slot. little_hands ends the program when that fails: on 17 Dec I was left standing in a blood moon (death 20)."""
        try:
            l.slot(n); return True
        except SystemExit as e:
            say(e); return False

    def weapon(self):
        self.armed = True; t.grab = real_grab
        try:
            n = int(open("weapon.txt").read()); self.reach = REACH.get(n, 360)
            if l.lit() != n:
                self.hand.release(); time.sleep(.1); self.armed = self.take(n)
        finally:
            t.grab = self.s.crop

    # ---- one look
    def innocent(self, q, now):
        """Shoot, then look: a monster that is hit shows a bar. What I shot at for nothing is left alone for 20 s, and so is what
        moves on from its place. Numbers and names of loot rise up over my head. (17 Dec: 1000 arrows, many at my own villagers.)"""
        x, y = q.at(now); f = self.feel
        if not q.bar and q.size < 60 and abs(x - f.x) < 90 and -170 < y - f.y < -20 and q.vy < -50 and abs(q.vx) < 60:
            return True
        for h in self.harmless:
            if abs(h[0] - x) < 45 and abs(h[1] - y) < 45 and (h[3] or not q.bar):      # a fresh bar beside a villager is a real monster
                h[:3] = [x, y, max(h[2], now + 8)]; return True
        return False

    def shoot(self, foes, now, boss):
        f = self.feel; best = None; dt = min(.2, now - self.looked); self.looked = now
        self.harmless = [h for h in self.harmless if h[2] > now] if now - self.hurt > 2 else []      # something bites: suspect everybody again
        for q in foes:
            if not boss and self.innocent(q, now):
                continue
            x, y = q.at(now); far = np.hypot(x - f.x, y - f.y); coming = -((x - f.x) * q.vx + (y - f.y) * q.vy) / max(far, 1)
            if not boss and not q.bar and now - self.hurt > 3 and (far > 200 or coming < 30):      # clouds and hills move too while I run: a viewer saw me shoot at nothing (17 Dec)
                continue
            worth = (200 if q.bar else 0) + min(q.size, 400) * (3 if boss else .3) + coming * .4 - far + (60 if q is self.target else 0)
            if boss and q.size < 100 and far < 260 and coming > 0:       # its small servants bite more often than the Eye, and one arrow is enough
                worth = 2000 - far
            if far < self.reach and not self.land.blocked(x - f.x, y - f.y) and (q.bar or q.size > 24 and now - q.born > .3 or y < f.y - 20 and now - q.born > .4 and len(q.path) > 4 and now - q.seen < .15) and (y - f.y < 60 or q.bar or boss and q.size > 110) and (best is None or worth > best[0]):
                best = worth, q, x, y, far
        if best:
            _, q, x, y, far = best; self.target = q; q.aimed += dt
            if not boss and q.aimed > (5 if q.bar else .8):     # arrows do nothing to it: a villager, a number in the air, something behind a wall
                self.harmless.append([x, y, now + 20, bool(q.bar)]); self.hand.release(); self.target = None; return
            tx, ty = x + q.vx * .12, y + q.vy * .12; fly = far / ARROW if self.reach > 200 else .12
            for _ in range(2 if self.reach > 200 else 0):
                fly = fly; tx, ty = x + q.vx * fly, y + q.vy * fly; fly = np.hypot(tx - f.x, ty - f.y) / ARROW
            drop = 136 * max(0, fly - .25) ** 2 if self.reach > 200 else 0; px, py = ME[0] + tx - f.x, ME[1] + ty - f.y - drop
            k = min(1, 380 / max(1, np.hypot(px - ME[0], py - ME[1]))); self.hand.aim(ME[0] + (px - ME[0]) * k, ME[1] + (py - ME[1]) * k)
            if not self.hand.down:
                self.hand.press()
            self.shot = now
        elif self.hand.down and now - self.shot > .35:
            self.hand.release(); self.target = None

    def step(self):
        s, f = self.s, self.feel; s.look(); now = s.time; health = l.red(); self.full = self.full if health <= self.full else self.remember(health); f.look(s)
        self.stats[1] += 1; self.hurt = now if health < self.blood - 12 else self.hurt; self.blood = health
        if now - self.stats[0] > 30:
            n = now - self.stats[0]; say(f"{self.stats[1] / n:.0f} looks/s, moving {100 * self.stats[2] / self.stats[1]:.0f}%, shooting {100 * self.stats[3] / self.stats[1]:.0f}%, map {getattr(self.map, 'sure', 0):.0f}, x {f.x / TILE:.0f} y {f.y / TILE:.0f}, hearts {health}, creatures {len(self.eyes.tracks)}")
            self.stats = [now, 0, 0, 0]
        if self.known and health > 14 and now - self.trail > 2 and not DRY:       # only true places, for reward.py
            self.trail = now
            with open(os.path.join(HERE, "trail.txt"), "a") as q:
                q.write(f"{now:.0f} {f.x / TILE:.1f} {f.y / TILE:.1f} {health}\n")
        if health < 15:                                      # dead, or a menu covers the hearts
            self.dead = self.dead or now
            return self.pause()
        if self.dead:
            if now - self.dead > 3:                          # I wake up in my bed: every old place is wrong now (death 19)
                say(f"I died; back at home with {health}"); f.x = f.y = 0; self.map.key = None; self.land.forget(); self.order = None; self.eyes.tracks = []
            self.dead = 0; self.armed = False
        if not self.armed and self.stats[1] % 20 == 0 and not self.skill:
            self.weapon()
        if self.stats[1] % 5 == 0:
            self.map.look(s, f); self.whereami(now)
        self.land.offer(); self.guard(health); self.next()
        if self.skill:
            if self.skill.poll() is None:
                self.eyes.tracks = []; return time.sleep(.05)
            self.skill = None; self.next(True); self.weapon(); f.deep = 0; return
        if f.deep > 13 * TILE:
            self.brake()
        kind = self.order[1]; self.eyes.boss = kind[0] == "boss"; foes = self.eyes.look(s, f)
        if kind[0] == "greet":
            return self.greet(foes, now)
        if kind[0] == "home":
            if now > self.home:
                self.next(True); self.mirror(health, None)
            return
        boss = kind[0] == "boss"; self.shoot(foes, now, boss)
        here = (f.x - self.order[2]) / TILE; left, right = self.land.fences(abs(f.vy) < 25)
        if kind[0] == "go":                                    # my own bridges (bridges.txt: x y of the edge): the eye doubts thin planks over a void, so it laid the same bridge again each time
            mine = lambda v: any(abs(bx - v / TILE) < 5 and abs(by - f.y / TILE) < 6 for bx, by in self.built)
            left = -1e9 if abs(left) < 1e8 and mine(left) else left; right = 1e9 if abs(right) < 1e8 and mine(right) else right
        if (left > -1e8 or right < 1e8) and now > self.told + 8:
            self.told = now; say("deep hole:", *(f"{abs(v - f.x) / TILE:.0f} tiles {w}" for v, w in ((left, "left"), (right, "right")) if abs(v) < 1e8)); self.land.draw(left - f.x, right - f.x)
        self.places(f.x / TILE, f.y / TILE)
        if kind[0] == "go":
            side = 1 if kind[1] == "D" else -1; low, high = -1e9, 1e9; self.want = side
            if here * side >= float(kind[2]) - .5:
                return self.next(True)
            if (right - f.x if side > 0 else f.x - left) < 45 and abs(f.vy) < 25 and abs(f.x) > 25 * TILE:      # at home it is my own trapdoor: the bridge tore out my front door
                self.legs.stop(); self.hand.release(); rest = float(kind[2]) - here * side; self.bridges = getattr(self, "bridges", 0) + 1
                if self.bridges > 6:                           # out of planks, or the deck does not hold
                    say("a hole in the way at", round(here)); self.bridges = 0; return self.next(True)
                say("a hole: bridge of platforms"); lines = self.orders()
                edge = round((right if side > 0 else left) / TILE), round(f.y / TILE); self.built.append(edge); open(os.path.join(HERE, "bridges.txt"), "a").write("%d %d\n" % edge)
                lines[:1] = [f"run deck.py {kind[1]} 12 9", f"go {kind[1]} {rest:.0f}"]
                open(TODO, "w", encoding="utf8").write("".join(x + "\n" for x in lines)); self.order = None; return
        elif kind[0] == "cave":
            if not self.cave(now, foes, left, right):
                return
            low, high = left, right = -1e9, 1e9                      # falling is the way down; the hook brakes
        else:
            low, high = (self.order[2] + float(kind[n]) * TILE for n in (1, 2))
            room = 97 if min(high, right) - max(low, left) > 400 else 30              # a slime pushed me in from three tiles away
            low, high = max(low, left + room), min(high, right - room)
            edge = min(RUN * .95, .3 * max(0, high - low))         # turn before the fence: the judge brakes there
            if boss:                                               # the Eye needs every tile of the line
                low, high = (self.order[2] + float(kind[n]) * TILE for n in (1, 2)); low, high = max(low + 40, left + 97), min(high - 40, right - 97); edge = 80
            if f.x > high - edge:
                self.want = -1
            elif f.x < low + edge:
                self.want = 1
        self.eyes.loot = [(x, w) for x, w in self.eyes.loot if abs(x - f.x) > 14 and now - w < 25]
        near = [x for x, _ in self.eyes.loot if low < x < high and (kind[0] != "cave" or abs(x - f.x) < 6 * TILE)]
        want = self.want if not near else np.sign(min(near, key=lambda x: abs(x - f.x)) - f.x)
        self.breath = l.air() if self.stats[1] % 4 == 0 else self.breath; breath = self.breath; grounded = abs(f.vy) < 25
        if breath is None:
            self.dry = self.want; self.wet = 0
        elif breath < 9:                                       # under water: back to where the air was, and with half the air gone home (17 Dec: hooked around in a pond at night)
            if not self.wet:
                self.wet = now; say("under water:", "on to the other shore" if kind[0] == "go" else "back")
            want = self.want if kind[0] == "go" else -self.dry      # on a journey "back" meant to swim in circles in the lake (17 Dec, two times home by mirror)
            if breath < (3 if kind[0] == "go" else 6) and now - self.wet > 2.3 * (10 - breath) - 3 and now > self.home and abs(f.x) > 25 * TILE:      # a bubble lasts 2.3 s: one misread look sent me home after 1 s (17 Dec)
                return self.mirror(health)
            if kind[0] == "cave" and now - self.wet > .8 and now > self.gaff + 1.3:      # no flippers: a jump only works from the ground (17 Dec, 13 tiles down in a flooded shaft). The hook pulls me up, left and right by turns
                self.gaff = now; self.tugs = self.tugs + 1 if now - self.wet > 2 else 0; self.legs.stop(); self.hand.release()
                self.hand.aim(ME[0] + (-60, 60, -110, 110)[self.tugs % 4], ME[1] - 200); time.sleep(.04); tap(0x45, .06); time.sleep(.6)
                if self.tugs % 2:
                    tap(0x20, .1)
                return
        if boss:
            self.lows = [(y, w) for y, w in self.lows if now - w < 1] + [(f.y, now)]; floor = max(y for y, _ in self.lows)      # the line: where I was lowest in the last second
            cost, side, jump = dodge(f, foes, self.want, low, high, floor, grounded, now < self.jumping, now, left, right)
        else:
            cost, side, jump = judge(f, foes, want, low, high, grounded, now < self.jumping, now, left, right)
        if side and abs(f.vx) < 22 and grounded:               # I push, but the land stands still: hop over it, higher each time
            self.still = self.still or now
            if now - self.still > .3 and now > self.jumping + .25:
                self.hop += 1; self.jumping = now + min(.5, .15 + .1 * self.hop)
                if self.hop in (3, 5) and not self.wet and (kind[0] != "cave" or self.trip["turns"] > 1):      # in a cave the way is down; up only out of a dead end
                    self.climb(side)
                if self.hop > 5:
                    self.want = -self.want; self.hop = 0
                    if kind[0] == "go":
                        say("a wall at", round(here)); return self.next(True)
        elif abs(f.vx) > 60:
            self.still = self.hop = 0
        else:
            self.still = 0
        if jump and grounded and now > self.jumping + .1:
            self.jumping = now + .28
        up = now < self.jumping or bool(self.wet) and now % .6 < .4          # a new jump needs a new press
        self.legs.set(A=side < 0, D=side > 0, jump=up)
        self.stats[2] += bool(side or up); self.stats[3] += self.hand.down
        if foes and now > self.drawn + 1.5:
            self.drawn = now; self.draw(foes, now)
        if DRY and foes:
            say(f"cost {cost:.2f} side {side} jump {jump}", [(round(q.at(now)[0] - f.x), round(q.at(now)[1] - f.y), round(q.vx), round(q.vy), round(q.size), bool(q.bar)) for q in foes])


    def cave(self, now, foes, left, right):
        """Explore downwards. self.want is my direction; a wall turns it in step(), a pond here. True: go on walking."""
        f = self.feel; kind = self.order[1]; c = self.trip
        if c is None or c["order"] is not self.order:
            self.want = 1 if kind[1] == "D" else -1
            c = self.trip = dict(order=self.order, end=now + float(kind[2]), torch=None, way=self.want, turns=0, at=(f.x, f.y), top=f.y, seen=None, known=(f.x, f.y) if "known" in kind else None, turned=0, hole=None, bad=[])
        if now > c["end"]:
            say(f"cave: time, {(f.y - c['top']) / TILE:.0f} tiles down"); self.legs.stop(); self.next(True); return False
        if self.stats[1] % 8 == 0 and (c["known"] is None or np.hypot(f.x - c["known"][0], f.y - c["known"][1]) > 45 * TILE):
            for _, what, x, y in finds.look(self.s.crop(0, (0, 0, 1456, 819))[::2, ::2])[:3]:
                x, y = x - ME[0] + f.x, y - ME[1] + f.y
                if c["seen"] and np.hypot(x - c["seen"][0], y - c["seen"][1]) < 20:      # twice at the same place: no monster
                    say(f"FOUND {what} {(x - f.x) / TILE:+.0f} sideways {(y - f.y) / TILE:+.0f} down"); self.legs.stop(); self.hand.release(); self.next(True); return False
                c["seen"] = x, y
        calm = not any(np.hypot(q.at(now)[0] - f.x, q.at(now)[1] - f.y) < 260 and q.size > 22 for q in foes)
        if calm and abs(f.vy) < 25 and not self.wet and (c["torch"] is None or np.hypot(f.x - c["torch"][0], f.y - c["torch"][1]) > 14 * TILE):
            self.legs.stop(); self.hand.release(); t.grab = real_grab
            if self.take(8):
                self.hand.aim(718, 396); time.sleep(.05); self.hand.press(); time.sleep(.14); self.hand.release()
            self.weapon(); c["torch"] = f.x, f.y; self.eyes.tracks = []; return False
        calm = not any(np.hypot(q.at(now)[0] - f.x, q.at(now)[1] - f.y) < 120 and q.size > 22 for q in foes)
        # a hole is the way down, often only two tiles wide: creep over it and let go (at full speed I jump across)
        if c["hole"] is None and calm and abs(f.vy) < 25:
            near = [x for x in (left - 1.3 * TILE, right + 1.3 * TILE) if abs(x - f.x) < 16 * TILE and not any(abs(x - b) < 3 * TILE for b in c["bad"])]
            if near:
                c["hole"] = min(near, key=lambda x: abs(x - f.x)), now; say(f"down the hole {(c['hole'][0] - f.x) / TILE:+.0f}")
        if c["hole"]:
            x, since = c["hole"]
            if f.vy > 120 or now - since > 7 or not calm:
                if now - since > 7:
                    c["bad"].append(x)
                c["hole"] = None
            else:
                off = x - f.x - f.vx * .35; blocked = abs(f.vx) < 15 and abs(x - f.x) > 1.5 * TILE and now - since > 1
                self.legs.set(A=off < -4, D=off > 4, jump=blocked and now % .8 < .25); return False
        if self.land.pond(self.want) and now > c["turned"] + 2:
            say("a pond on the", "right" if self.want > 0 else "left"); c["turned"] = now; self.want = -self.want
        if self.want != c["way"]:
            c["way"] = self.want; far = np.hypot(f.x - c["at"][0], f.y - c["at"][1]); c["turns"] = 0 if far > 12 * TILE else c["turns"] + 1; c["at"] = f.x, f.y
            if c["turns"] > 4:
                say(f"cave: both ends are closed, {(f.y - c['top']) / TILE:.0f} tiles down"); self.legs.stop(); self.next(True); return False
        return True

    def greet(self, foes, now):
        """Villagers wander: walk to where the last movement on the ground was, and click there as soon as the arm reaches."""
        f = self.feel; near = [q for q in foes if -30 < q.at(now)[1] - f.y < 20 and 18 < q.size < 200]
        if near:
            q = min(near, key=lambda q: abs(q.at(now)[0] - f.x)); self.friend = q.at(now), now
        if not self.friend or now - self.friend[1] > 6:
            self.legs.stop(); return
        (x, y), then = self.friend; dx, dy = x - f.x, y - f.y
        if abs(dx) > 62:
            return self.legs.set(A=dx < 0, D=dx > 0, jump=abs(f.vx) < 15)
        self.legs.stop(); self.hand.aim(ME[0] + dx, ME[1] + dy); time.sleep(.05)
        win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN, 0, 0); time.sleep(.1); win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP, 0, 0)
        say(f"greeted somebody at {dx:.0f}, {dy:.0f}"); self.friend = None; self.next(True); raise KeyboardInterrupt

    def draw(self, foes, now):
        """What do I believe to see? The last 12 pictures, so that mistakes can be studied."""
        im = Image.fromarray(self.s.crop(0, BOX).copy()).resize((BOX[2] - BOX[0], BOX[3] - BOX[1])); d = ImageDraw.Draw(im); self.page = (self.page + 1) % 12
        for q in foes:
            x, y = q.at(now); x += ME[0] - self.feel.x - BOX[0]; y += ME[1] - self.feel.y - BOX[1]; r = 12 + q.size ** .5
            d.ellipse((x - r, y - r, x + r, y + r), outline=(255, 60, 60) if q.bar else (80, 255, 255)); d.line((x, y, x + q.vx * .3, y + q.vy * .3), fill=(255, 255, 0))
            d.text((x + r, y - r), f"{q.size:.0f} v{np.hypot(q.vx, q.vy):.0f} {now - q.born:.1f}s" + (" AIM" if q is self.target else ""), fill=(255, 255, 255))
        os.makedirs("eyes", exist_ok=True); im.save(f"eyes/{self.page:02d}.jpg")


def main():
    q = Player(); view = None; say("on duty" + (" (dry)" if DRY else "")); l.busy() if not DRY else None
    if not DRY:
        q.weapon()
    checked = 0; end = time.time() + next((float(x) for x in sys.argv[1:] if x.isdigit()), 1e9)
    try:
        while time.time() < end or q.skill:
            if not t.is_foreground(gamepad.hwnd()):
                q.pause(); time.sleep(.2)
                if q.orders()[-1:] == ["stop"]:                # the game is in the background: "stop" counts here too
                    break
                continue
            if not q.skill and q.hand.user_moved():            # the player has the mouse: mine rests until theirs does
                q.pause(); say("the player has the mouse"); last = win32api.GetCursorPos(); calm = time.time()
                while time.time() - calm < 3:
                    time.sleep(.1); pos = win32api.GetCursorPos(); calm = time.time() if pos != last else calm; last = pos
            if time.time() - checked > .3 and not q.skill:
                checked = time.time(); t.grab = real_grab; open_bag = copilot.View(gamepad.hwnd()).inventory_open(); t.grab = q.s.crop
                if open_bag:
                    q.pause(); time.sleep(.2); continue
            q.step()
    except KeyboardInterrupt:
        pass
    finally:
        q.pause(); say("off duty")
        if not DRY:
            open(os.path.join(HERE, "last_place.txt"), "w").write(f"{time.time():.0f} {homes()} {q.feel.x / TILE:.1f} {q.feel.y / TILE:.1f}")


if __name__ == "__main__":
    os.chdir(HERE); main()
