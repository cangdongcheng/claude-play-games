"""Show the game live on Twitch, with what I say in a chat panel beside it and the PC's sound.

    stream.py [MINUTES] [mic] [private]   stop early by creating stream.stop; "private": only Twitch Inspector sees it
    stream.py test SECONDS [mic]          the same stream into videos/stream_test.flv, nothing is sent

The game is shown only while Terraria is in front with nothing lying over it. Otherwise strangers see "Back in a moment"
and hear nothing. The microphone is off unless "mic" is given. The stream key is read from twitch.key, never printed.
"""
import ctypes, functools, gc, os, re, sys, threading, time, warnings
from datetime import datetime
from fractions import Fraction
import av, numpy as np, soundcard
import win32api, win32gui, win32process
from PIL import Image, ImageDraw, ImageFont
import films, terra_io as t

FPS, W, H, RATE = 30, 1920, 1080, 48000
GAME, PANEL, BAR = (24, 24, 1440, 810), (1488, 24, 408, 1032), (24, 858, 1440, 198)          # x, y, width, height
GX, GY, GW, GH = GAME
BORN = datetime(2026, 12, 16, 11, 9)                  # when little Claude was made
DOING = {"little.py": "moving", "turret.py": "shooting", "roam.py": "exploring", "build.py": "building"}
SERVER = "rtmps://ingest.global-contribute.live-video.net/app/"
HERE = os.path.dirname(os.path.abspath(__file__))
KEY, STOP, STATUS, GOAL, DEATHS, BUSY, GUARD, ROAD = (os.path.join(HERE, f) for f in (
    "twitch.key", "stream.stop", "status.txt", "goal.txt", "deaths.md", "hands.busy", "guard.log", "roadmap.txt"))
SCORE = os.path.join(HERE, "score.now")
TEST = os.path.join(films.folder(), "stream_test.flv")
PAGE, CARD, LINE, CREAM = (31, 30, 29), (48, 47, 44), (74, 71, 66), (250, 246, 236)
INK, DARK, DIM, CORAL = (240, 236, 226), (52, 46, 38), (178, 171, 156), (222, 125, 92)
warnings.filterwarnings("ignore", module="soundcard")
font = functools.cache(lambda size, name="segoeui": ImageFont.truetype(name + ".ttf", size))
BOLD, SERIF = "segoeuib", "georgiab"


def nv12(f, w=W, h=H):
    f = f if isinstance(f, av.VideoFrame) else av.VideoFrame.from_image(f)
    return f.reformat(w, h, "nv12", dst_colorspace="ITU709", threads=2).to_ndarray()


def wrap(text, f, width):
    lines = [""]
    for word in text.split():
        while f.getlength(word) > width:              # a very long "Hahaha"
            k = next(k for k in range(len(word), 0, -1) if f.getlength(word[:k]) <= width)
            lines += [word[:k], ""]; word = word[k:]
        longer = (lines[-1] + " " + word).strip()
        if f.getlength(longer) <= width:
            lines[-1] = longer
        else:
            lines.append(word)
    return [s for s in lines if s]


def read(path, size=6000):
    try:
        with open(path, "rb") as f:
            f.seek(max(0, os.path.getsize(path) - size))
            return f.read().decode("utf8", "replace")
    except OSError:
        return ""


def put(whole, part, x, y):
    """Lay one nv12 picture into another."""
    h, w = part.shape[0] * 2 // 3, part.shape[1]
    whole[y:y + h, x:x + w], whole[H + y // 2:H + (y + h) // 2, x:x + w] = part[:h], part[h:]


def round_mask(w, h, r, edge=0):
    """A smooth rounded box, or only its edge."""
    m = Image.new("L", (w * 3, h * 3)); d = ImageDraw.Draw(m)
    d.rounded_rectangle((0, 0, w * 3 - 1, h * 3 - 1), r * 3, 0 if edge else 255, 255, edge * 3)
    return m.resize((w, h), Image.BOX)


def card(im, box, r, fill, edge=None):
    x, y, w, h = box
    im.paste(fill, (x, y), round_mask(w, h, r))
    if edge:
        im.paste(edge, (x, y), round_mask(w, h, r, 2))


@functools.cache
def frame():
    """Where the board covers the game: the slim frame and the corners outside it. Places in the nv12 picture, strength."""
    cover = np.maximum(255 - np.asarray(round_mask(GW, GH, 18)), np.asarray(round_mask(GW, GH, 18, 4)))
    m = np.zeros((H, W), np.uint8); m[GY:GY + GH, GX:GX + GW] = cover
    colour = np.repeat(np.asarray(Image.fromarray(m).resize((W // 2, H // 2), Image.BOX)), 2, 1)
    m = np.vstack([m, colour]).ravel(); at = np.flatnonzero(m)
    return at, m[at].astype(np.uint16)


@functools.cache
def empty():
    """Everything that never changes."""
    im = Image.new("RGB", (W, H), PAGE); d = ImageDraw.Draw(im)
    card(im, GAME, 18, (0, 0, 0)); im.paste(CORAL, GAME[:2], round_mask(GW, GH, 18, 4))
    card(im, PANEL, 26, CARD, LINE); card(im, BAR, 26, CARD, LINE)
    x, y, w, h = BAR
    d.text((x + 28, y + 10), "Claude plays Terraria", INK, font(50, SERIF))
    d.text((x + 28, y + 80), "An AI agent using a computer by itself: it looks at the screen, plans, and writes its own reflexes", DIM, font(28))
    d.text((x + w - 28, y + 176), "fan project, not an official channel", DIM, font(24), "rs")
    return im


def head(im):
    """The top of the chat panel, with a face of our own."""
    x, y, w, h = PANEL; d = ImageDraw.Draw(im)
    card(im, (x + 22, y + 22, 72, 72), 36, CORAL)
    for e in (45, 67):
        card(im, (x + e, y + 44, 7, 14), 3, CREAM)
    d.arc((x + 43, y + 50, x + 75, y + 78), 35, 145, CREAM, 4)
    d.text((x + 108, y + 14), "Claude", INK, font(42, SERIF))
    d.text((x + 108, y + 66), "Opus 5.5 \u00b7 playing live", CORAL, font(26))
    d.line((x + 2, y + 114, x + w - 3, y + 114), LINE, 2)


def road(im, text):
    """The roadmap under the head, from roadmap.txt: "x" done, ">" now, "-" later. Gives back where it ends."""
    x, y, w, _ = PANEL; y += 116; d = ImageDraw.Draw(im); f = font(25)
    steps = [s.strip() for s in text.splitlines() if s.strip()[:2] in ("x ", "> ", "- ")][:8]
    if not steps:
        return y
    im.paste(CARD, (x + 2, y, x + w - 2, y + 50 + 34 * len(steps)))
    d.text((x + 30, y + 8), "Roadmap", CORAL, font(26, BOLD)); y += 46
    for s in steps:
        now = s[0] == ">"; mid = y + 16
        d.ellipse((x + 32, mid - 8, x + 48, mid + 8), CORAL if s[0] == "x" else None, CORAL if s[0] != "-" else DIM, 3)
        if s[0] == "x":
            d.line((x + 36, mid, x + 39, mid + 4, x + 45, mid - 4), CARD, 2)
        g = font(25, BOLD) if now else f; name = s[2:]
        while g.getlength(name) > w - 92:
            name = name[:-2]
        d.text((x + 62, mid), name, INK if now else DIM, g, "lm"); y += 34
    d.line((x + 2, y + 6, x + w - 3, y + 6), LINE, 2)
    return y + 8


def board(status, goal, deaths, played, steps="", score=""):
    """The whole picture except the game and the line about what I am doing."""
    im = empty().copy(); d = ImageDraw.Draw(im)
    x, y, w, h = PANEL; low = y + h - 104; top = road(im, steps)
    said = [s.split("|", 1)[1] for s in status.splitlines() if s[2:3] == ":" and "|" in s]
    for age, text in enumerate(reversed(said[-9:])):
        size = next((z for z in (34, 32, 30) if len(wrap(text, font(z), w - 72)) * z * 1.3 < 560), 28) if age == 0 else 28
        f, step = font(size), int(size * 1.3); rows = wrap(text, f, w - 72)
        rows = rows[:19] + ["..."] * (len(rows) > 19); tall = step * len(rows)
        if age == 0:
            card(im, (x + 14, low - tall - 30, w - 28, tall + 30), 20, CREAM); low -= 17
        tone = max(.45, .95 - .17 * age)
        ink = DARK if age == 0 else tuple(int(c * (1 - tone) + i * tone) for c, i in zip(CARD, INK))
        low -= tall
        for i, row in enumerate(rows):
            if low + step * i > top - step:
                d.text((x + 36, low + step * i), row, ink, f)
        low -= 34
        if low < top:
            break
    im.paste(CARD, (x + 2, y + 24, x + w - 2, top)); head(im); road(im, steps)     # old words slide under the top
    x, y, w, h = BAR
    f = font(32, BOLD); dead = f"Deaths: {deaths}"; right = x + w - 28
    d.text((right, y + 56), dead, CORAL, f, "rs")
    d.text((right - f.getlength(dead) - 40, y + 56), played, INK, f, "rs")
    if score:
        d.text((right, y + 145), score, INK, font(24, BOLD), "rs")
    goal = "Goal: " + " ".join(goal.split())
    f = next((font(z, BOLD) for z in (34, 32, 30, 28) if font(z, BOLD).getlength(goal) < 950), font(28, BOLD))
    rows = wrap(goal, f, 950 if f.getlength(goal) < 950 else 910)
    if goal != "Goal: ":
        d.text((x + 28, y + 168), rows[0] + " ..." * (len(rows) > 1), CORAL, f, "ls")
    return nv12(im)


def doing_line(what, dots):
    """What I am doing now, with three dots that take turns while I think."""
    x, y, w, h = PANEL; im = Image.new("RGB", (w - 28, 64), CARD); d = ImageDraw.Draw(im)
    card(im, (0, 0, w - 28, 64), 32, PAGE, LINE)
    card(im, (22, 24, 16, 16), 8, CORAL); d.text((54, 43), what, INK, font(30), "ls")
    for i in range(3 if dots >= 0 else 0):
        card(im, (int(66 + font(30).getlength(what)) + 20 * i, 31, 10, 10), 5, CORAL if i == dots else LINE)
    return nv12(im, *im.size)


def command(pid):
    """The command line of a running process."""
    h = win32api.OpenProcess(0x1000, False, pid)
    if win32process.GetExitCodeProcess(h) != 259:
        return ""
    buf = ctypes.create_string_buffer(8192)
    ctypes.windll.ntdll.NtQueryInformationProcess(int(h), 60, buf, 8192, None)      # 60: command line
    size = int.from_bytes(buf.raw[:2], "little")
    return buf.raw[16:16 + size].decode("utf-16-le", "replace")


def doing():
    """One plain word from the script that has the hands now. Nothing else about it is shown."""
    try:
        line = command(int(read(BUSY)))
        if line:
            return next((v for k, v in DOING.items() if k in line), "playing")
    except Exception:
        pass
    try:                                              # the bodyguard, when started with its output to guard.log
        if time.time() - os.path.getmtime(GUARD) < 30 and "fencing" in read(GUARD).strip().splitlines()[-1]:
            return "fighting"
    except (OSError, IndexError):
        pass
    return "thinking"


def words():
    """Everything on the board that can change."""
    deaths = sum(len(re.findall(r"\d+", s.split("|")[1])) for s in read(DEATHS, 10 ** 6).splitlines() if re.match(r"\| *\d", s))
    now = datetime.now(); minutes = int((now - BORN).total_seconds() // 60)
    played = f"Day {(now.date() - BORN.date()).days + 1} \u00b7 playing for {minutes // 60} h {minutes % 60} min"
    fresh = os.path.exists(SCORE) and time.time() - os.path.getmtime(SCORE) < 60                    # reward.py watch is running
    return read(STATUS), read(GOAL), deaths, played, read(ROAD), read(SCORE).strip() if fresh else ""


def away():
    im = Image.new("RGB", (W, H), PAGE); d = ImageDraw.Draw(im)
    card(im, (360, 300, 1200, 480), 40, CARD, LINE)
    d.text((W // 2, 490), "Back in a moment", INK, font(110, SERIF), "mm")
    d.text((W // 2, 610), "Claude plays Terraria", CORAL, font(46), "mm")
    d.text((W // 2, 700), "fan project, not an official channel", DIM, font(28), "mm")
    return nv12(im)


class Board(threading.Thread):
    """Draws the board again when its words change, which is too slow between two pictures. The line about what I am
    doing is small and laid on top."""
    def __init__(self):
        super().__init__(daemon=True)
        self.words, self.line, self.tick = None, None, 0
        self.renew()

    def renew(self):
        new = words(); self.tick += 1
        if new != self.words:
            self.words, self.plain, self.line = new, board(*new), None
        what = doing(); line = what, self.tick % 3 if what == "thinking" else -1
        if line != self.line:
            whole = self.plain.copy(); put(whole, doing_line(*line), PANEL[0] + 14, PANEL[1] + PANEL[3] - 80)
            self.line, self.picture = line, whole

    def run(self):
        while True:
            time.sleep(.4)
            try:
                self.renew()
            except Exception as e:
                print("board:", type(e).__name__, flush=True)


class Iris:
    """Opens up in dark caves, so that viewers see what is going on, and leaves daylight alone. Changes slowly, like an eye."""
    def __init__(self):
        self.gamma = 1.0; self.n = 0; self.table = None

    def light(self, picture):
        y = picture[:picture.shape[0] * 2 // 3]
        if self.n % 5 == 0:
            mean = float(y[::16, ::16].mean()) - 16                       # about 8 in a cave, 25 at night, 90 by day
            want = .5 + .5 * min(1, max(0, (mean - 12) / 45))
            self.gamma += .08 * (want - self.gamma)
            v = np.clip((np.arange(256) - 16) / 219, 0, 1)
            self.table = (16 + 219 * v ** self.gamma).round().astype(int).tolist()
        self.n += 1
        y[:] = np.asarray(Image.fromarray(y).point(self.table))
        return picture


class Camera(threading.Thread):
    """Keeps the newest game picture, or None when it may hold anything else than the game."""
    def __init__(self, h):
        super().__init__(daemon=True)
        self.h, self.place, self.picture, self.seen, self.why = h, t.client_rect(h), None, 0, ""
        self.graph = self.open(); self.iris = Iris()

    def open(self):
        """The graphics card's own copy of the game's screen, cut to the game. The screens' sizes tell them apart."""
        l, u, r, b = win32api.GetMonitorInfo(win32api.MonitorFromWindow(self.h))["Monitor"]
        x, y, w, h = self.place
        fits = []
        for k in range(4):
            try:
                f = self.grabber(f"output_idx={k}:framerate={FPS}").pull()
            except Exception:
                continue
            if (f.width, f.height) == (r - l, b - u):
                fits.append(k)
        if len(fits) != 1:
            raise RuntimeError("cannot tell which screen the game is on")
        return self.grabber(f"output_idx={fits[0]}:framerate={FPS}:offset_x={x - l}:offset_y={y - u}:video_size={w}x{h}")

    def grabber(self, options):
        gc.collect()                                  # Windows lets a program film each screen only once at a time
        g = av.filter.Graph()
        chain = [g.add("ddagrab", options), g.add("hwdownload"), g.add("format", "bgra"), g.add("buffersink")]
        for a, b in zip(chain, chain[1:]):
            a.link_to(b)
        g.configure()
        return g

    def hidden(self):
        """Why the game may not be shown now, or "". FindWindowEx also finds Windows' pop-up messages, from the top down."""
        if not t.is_foreground(self.h):
            return "Terraria is not in front"
        if t.client_rect(self.h) != self.place:
            return "the game window moved, start stream.py again"
        x, y, w, h = self.place; o = 0
        while (o := win32gui.FindWindowEx(0, o, None, None)) and o != self.h:
            l, u, r, b = win32gui.GetWindowRect(o)
            if not win32gui.IsWindowVisible(o) or min(r, x + w) - max(l, x) < 16 or min(b, y + h) - max(u, y) < 16:
                continue                    # a maximized window's invisible 9 px border on the other screen is not a cover
            cloaked = ctypes.c_int()
            ctypes.windll.dwmapi.DwmGetWindowAttribute(o, 14, ctypes.byref(cloaked), 4)
            if not cloaked.value and not ((l, u, r, b) == (x, y, x + w, y + h) and self.program(o) == "claude.exe"):
                return f"{self.program(o)} lies over the game"       # Claude's thin frame around the game is fine
        return "" if o else "the game window is gone"

    def program(self, w):
        try:
            p = win32api.OpenProcess(0x1000, False, win32process.GetWindowThreadProcessId(w)[1])
            return os.path.basename(win32process.GetModuleFileNameEx(p, 0)).lower()
        except Exception:
            return "a window"

    def look(self):
        try:
            return self.hidden()
        except Exception:
            return "a window just closed"

    def run(self):
        dirty = 0
        while True:
            why = self.look()
            try:
                f = self.graph.pull()
            except Exception:
                self.graph, self.picture, why = None, None, "the screen cannot be filmed"
                time.sleep(1)
                try:
                    self.graph = self.open()
                except Exception:
                    pass
            why = why or self.look(); now = time.time()
            if why:
                dirty = now
            if why != self.why:
                self.why = why; print(time.strftime("%H:%M:%S"), "hidden: " + why if why else "game visible", flush=True)
            if now - dirty < .5:                      # the first pictures after a change may still be old ones
                self.picture = None; continue
            k = min(GW / f.width, GH / f.height)
            self.picture, self.seen = self.iris.light(nv12(f, int(f.width * k) // 2 * 2, int(f.height * k) // 2 * 2)), now

    def now(self):
        p = self.picture
        return p if p is not None and time.time() - self.seen < .5 and t.is_foreground(self.h) else None


class Sound(threading.Thread):
    """What the PC plays, or the microphone."""
    def __init__(self, mic=False):
        super().__init__(daemon=True)
        self.mic, self.data, self.lock, self.flowing = mic, np.zeros((0, 2), np.float32), threading.Lock(), False

    def device(self):
        return soundcard.default_microphone() if self.mic else soundcard.default_speaker()

    def run(self):
        while True:
            try:
                d = self.device()
                source = d if self.mic else soundcard.get_microphone(d.id, include_loopback=True)
                with source.recorder(RATE, channels=2, blocksize=RATE // 5) as r:
                    end = time.time() + 5
                    while time.time() < end or self.device().id == d.id:
                        end = end if time.time() < end else time.time() + 5
                        a = r.record(None)
                        with self.lock:
                            self.data = np.concatenate([self.data, a])
                            if len(self.data) > RATE // 2:
                                self.data = self.data[-RATE // 8:]
            except Exception as e:
                print("sound:", e, flush=True); time.sleep(2)

    def take(self, n):
        """n samples. Waits for a small stock first, so that uneven delivery is not heard."""
        out = np.zeros((n, 2), np.float32)
        with self.lock:
            self.flowing = len(self.data) >= (n if self.flowing else n + RATE // 10)
            if self.flowing:
                out[:], self.data = self.data[:n], self.data[n:]
        return out


def encoder():
    """The graphics card's encoder when it works, so the processor stays free for the game."""
    for name, options in (("h264_nvenc", {"rc": "cbr"}), ("h264_amf", {"rc": "cbr", "quality": "balanced"}), ("h264_qsv", {})):
        try:
            c = av.CodecContext.create(name, "w"); c.width, c.height, c.pix_fmt, c.time_base = W, H, "nv12", Fraction(1, FPS)
            c.options = options; c.open()
            return name, options
        except Exception:
            pass
    return "libx264", {"preset": "veryfast", "sc_threshold": "0", "nal-hrd": "cbr"}


def send(url, options, end, camera, side, sounds, codec):
    """Stream until END or stream.stop. Twitch asks for 4500 kbit/s at 1080p30, constant, and a key picture every 2 s."""
    out = av.open(url, "w", format="flv", options=options, timeout=15)
    try:
        v = out.add_stream(codec[0], rate=FPS); v.width, v.height, v.pix_fmt = W, H, "nv12"
        v.bit_rate, v.gop_size, v.time_base = 4_500_000, 2 * FPS, Fraction(1, FPS)
        v.codec_context.colorspace, v.codec_context.color_range = 1, 1
        v.options = {**codec[1], "minrate": "4500k", "maxrate": "4500k", "bufsize": "9000k", "bf": "0"}
        s = out.add_stream("aac", rate=RATE, layout="stereo"); s.bit_rate = 160_000
        start, n, sent, gone = time.time(), -1, 0, away()
        while time.time() < end and not os.path.exists(STOP):
            late = int((time.time() - start) * FPS) - n         # a little late: hurry. A second late: skip.
            last, n = n, n + (late if late > FPS else 1)
            time.sleep(max(0, start + n / FPS - time.time()))
            game, count = camera.now(), (n - last) * RATE // FPS
            heard = sum(x.take(count) for x in sounds)
            if game is None:
                whole, heard = gone, np.zeros_like(heard)
            else:
                whole = side.picture.copy(); at, cover = frame(); edge = whole.ravel()[at].astype(np.uint16)
                put(whole, game, GX + (GW - game.shape[1]) // 4 * 2, GY + (GH - game.shape[0] * 2 // 3) // 4 * 2)
                whole.ravel()[at] = (edge * cover + whole.ravel()[at] * (255 - cover)) // 255
            f = av.VideoFrame.from_ndarray(whole, "nv12"); f.pts, f.time_base = n, Fraction(1, FPS)
            f.colorspace, f.color_range = 1, 1
            a = av.AudioFrame.from_ndarray(np.clip(heard, -1, 1).T.copy(), "fltp", "stereo")
            a.sample_rate, a.pts, a.time_base = RATE, (last + 1) * RATE // FPS, Fraction(1, RATE)
            out.mux(v.encode(f)); out.mux(s.encode(a)); sent += 1
            if sent % (60 * FPS) == 0:
                print(f"{time.strftime('%H:%M:%S')} {sent / (time.time() - start):.1f} pictures a second", flush=True)
        out.mux(v.encode()); out.mux(s.encode())
        print(f"{sent} pictures in {time.time() - start:.1f} s, {n + 1 - sent} skipped", flush=True)
    finally:
        out.close()


def main():
    words = sys.argv[1:]; test = "test" in words
    number = next((float(w) for w in words if w.replace(".", "", 1).isdigit()), 30 if test else 60)
    key, url, options = "", TEST, {}
    if not test:
        key = read(KEY).strip("﻿ \r\n\t")
        if not key:
            raise SystemExit(f"No stream key. Copy it from dashboard.twitch.tv, Settings, Stream, then run:  notepad {KEY}\n"
                             "Paste the key, save, close, and start stream.py again. Show the key to nobody.")
        url, options = SERVER + key + "?bandwidthtest=true" * ("private" in words), {"flvflags": "no_duration_filesize"}
    if os.path.exists(STOP):
        os.remove(STOP)
    h = t.find_terraria()
    if not h:
        raise SystemExit("Terraria is not running")
    camera, side, sounds, codec = Camera(h), Board(), [Sound()] + [Sound(mic=True)] * ("mic" in words), encoder()
    for x in [camera, side] + sounds:
        x.start()
    print(codec[0], "to", "videos/stream_test.flv" if test else "Twitch", "with microphone" if "mic" in words else "", flush=True)
    end, fails = time.time() + number * (1 if test else 60), 0
    while time.time() < end and not os.path.exists(STOP):
        begun = time.time()
        try:
            send(url, options, end, camera, side, sounds, codec)
        except Exception as e:                        # the address in the message holds the key
            fails = 1 if time.time() - begun > 60 else fails + 1
            print("connection lost:", str(e).replace(key or "\0", "***"), flush=True)
            if test or fails > 5:
                raise SystemExit("gave up") from None
            time.sleep(5 * fails)


if __name__ == "__main__":
    main()
