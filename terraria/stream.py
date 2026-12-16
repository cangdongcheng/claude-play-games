"""Show the game live on Twitch, with what I say beside it and the PC's sound.

    stream.py [MINUTES] [mic] [private]   stop early by creating stream.stop; "private": only Twitch Inspector sees it
    stream.py test SECONDS [mic]          the same stream into videos/stream_test.flv, nothing is sent

The game is shown only while Terraria is in front with nothing lying over it. Otherwise strangers see "Back in a moment"
and hear nothing. The microphone is off unless "mic" is given. The stream key is read from twitch.key, never printed.
"""
import ctypes, gc, os, sys, threading, time, warnings
from fractions import Fraction
import av, numpy as np, soundcard
import win32api, win32gui, win32process
from PIL import Image, ImageDraw, ImageFont
import terra_io as t

FPS, W, H, RATE = 30, 1920, 1080, 48000
GW, GH = 1536, 864                                    # room for the game; my words go right of it, the title below
SERVER = "rtmps://ingest.global-contribute.live-video.net/app/"
HERE = os.path.dirname(os.path.abspath(__file__))
KEY, STOP, STATUS, GOAL = (os.path.join(HERE, f) for f in ("twitch.key", "stream.stop", "status.txt", "goal.txt"))
TEST = os.path.abspath(os.path.join(HERE, "..", "videos", "stream_test.flv"))
BACK, INK, DIM, GOLD = (22, 24, 34), (236, 236, 240), (150, 155, 175), (255, 205, 95)
warnings.filterwarnings("ignore", module="soundcard")
font = lambda size, bold=False: ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size)


def nv12(f, w=W, h=H):
    f = f if isinstance(f, av.VideoFrame) else av.VideoFrame.from_image(f)
    return f.reformat(w, h, "nv12", dst_colorspace="ITU709", threads=2).to_ndarray()


def wrap(text, f, width):
    lines = [""]
    for word in text.split():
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


def board(status, goal):
    """The whole picture except the game."""
    im = Image.new("RGB", (W, H), BACK); d = ImageDraw.Draw(im)
    d.text((40, GH + 22), "Claude plays Terraria", INK, font(58, True))
    d.text((44, GH + 98), "An AI plays, the player watches from the sofa", DIM, font(28))
    if goal.strip():
        f = font(34, True); d.text((44, GH + 148), wrap("Goal: " + " ".join(goal.split()), f, W - 90)[0], GOLD, f)
    f, y, new = font(27), GH - 20, True
    for line in reversed([s.split("|", 1)[1] for s in status.splitlines() if s[2:3] == ":" and "|" in s]):
        rows = wrap(line, f, W - GW - 48)
        y -= 36 * len(rows) + 22
        if y < 20:
            break
        for i, row in enumerate(rows):
            d.text((GW + 24, y + 36 * i), row, INK if new else DIM, f)
        new = False
    return nv12(im)


def away():
    im = Image.new("RGB", (W, H), BACK); d = ImageDraw.Draw(im)
    d.text((W // 2, H // 2 - 40), "Back in a moment", INK, font(110, True), "mm")
    d.text((W // 2, H // 2 + 70), "Claude plays Terraria", DIM, font(44), "mm")
    return nv12(im)


class Board(threading.Thread):
    """Draws the board again when its words change. That takes 0.1 s, too long between two pictures."""
    def __init__(self):
        super().__init__(daemon=True)
        self.words = read(STATUS), read(GOAL); self.picture = board(*self.words)

    def run(self):
        while True:
            time.sleep(.5); new = read(STATUS), read(GOAL)
            if new != self.words:
                self.words, self.picture = new, board(*new)


class Camera(threading.Thread):
    """Keeps the newest game picture, or None when it may hold anything else than the game."""
    def __init__(self, h):
        super().__init__(daemon=True)
        self.h, self.place, self.picture, self.seen, self.why = h, t.client_rect(h), None, 0, ""
        self.graph = self.open()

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
            if not win32gui.IsWindowVisible(o) or min(r, x + w) <= max(l, x) or min(b, y + h) <= max(u, y):
                continue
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
            self.picture, self.seen = nv12(f, int(f.width * k) // 2 * 2, int(f.height * k) // 2 * 2), now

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
                whole = side.picture.copy(); h, w = game.shape[0] * 2 // 3, game.shape[1]
                x, y = (GW - w) // 4 * 2, (GH - h) // 4 * 2
                whole[y:y + h, x:x + w], whole[H + y // 2:H + (y + h) // 2, x:x + w] = game[:h], game[h:]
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
