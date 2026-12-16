"""Film the game, with the Claude window beside it, to videos/NAME_01.mkv, _02 ... and my commentary as .srt subtitles.

    record.py NAME [MINUTES]      stop early by creating record.stop

Films only while Terraria is in front, so other windows on its screen stay out of the film. The Claude window is
copied by itself, whatever covers it. No sound, no microphone. One part is at most an hour.
"""
import ctypes, os, sys, time
from fractions import Fraction
import av, numpy as np
import win32api, win32con, win32gui, win32process, win32ui
from PIL import Image
import terra_io as t, copilot as c

FPS, W, H, SIDE = 30, 1280, 720, 530                  # game size and width of the Claude panel
PART = 3600
name, minutes = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 60
folder = os.path.abspath(os.path.join(c.HERE, "..", "videos")); os.makedirs(folder, exist_ok=True)
STOP, STATUS = os.path.join(c.HERE, "record.stop"), os.path.join(c.HERE, "status.txt")
if os.path.exists(STOP):
    os.remove(STOP)
def codec():
    """The graphics card's encoder when it works: the processor one made the whole game slow while streaming."""
    try:
        x = av.CodecContext.create("h264_amf", "w"); x.width, x.height, x.pix_fmt, x.time_base = W, H, "yuv420p", Fraction(1, FPS)
        x.open(); return "h264_amf"
    except Exception:
        return "libx264"


CODEC = codec()
clock = lambda s: time.strftime("%H:%M:%S", time.gmtime(s)) + f",{int(s % 1 * 1000):03d}"
h = t.find_terraria()


def game_camera():
    """The graphics card's own copy of the game's screen. My two screens differ in height, which tells them apart."""
    box = win32api.GetMonitorInfo(win32api.MonitorFromWindow(h))["Monitor"]
    for k in range(4):
        g = av.filter.Graph()
        chain = [g.add("ddagrab", f"output_idx={k}:framerate={FPS}:draw_mouse=1"), g.add("hwdownload"),
                 g.add("format", "bgra"), g.add("buffersink")]
        for a, b in zip(chain, chain[1:]):
            a.link_to(b)
        g.configure()
        if abs(g.pull().height - (box[3] - box[1])) < 9:
            return g
    raise SystemExit("no camera for the game's screen")


def claude_window():
    """The Claude app's main window: not the thin frame it draws around the game."""
    best, game = None, win32gui.GetWindowRect(h)

    def see(w, _):
        nonlocal best
        if not win32gui.IsWindowVisible(w) or win32gui.IsIconic(w) or win32gui.GetWindowRect(w) == game:
            return
        r = win32gui.GetWindowRect(w)
        if r[2] - r[0] < 300 or r[3] - r[1] < 300:
            return
        try:
            p = win32api.OpenProcess(0x1000, False, win32process.GetWindowThreadProcessId(w)[1])
            if win32process.GetModuleFileNameEx(p, 0).lower().endswith("claude.exe"):
                best = best or w
        except Exception:
            pass
    win32gui.EnumWindows(see, None)
    return best


def copy_window(w):
    """Only this window's own picture, even when something lies over it."""
    l, u, r, b = win32gui.GetWindowRect(w); cw, ch = r - l, b - u
    dc = win32gui.GetWindowDC(w); src = win32ui.CreateDCFromHandle(dc); mem = src.CreateCompatibleDC()
    bmp = win32ui.CreateBitmap(); bmp.CreateCompatibleBitmap(src, cw, ch); mem.SelectObject(bmp)
    ctypes.windll.user32.PrintWindow(w, mem.GetSafeHdc(), 2)
    a = np.frombuffer(bmp.GetBitmapBits(True), np.uint8).reshape(ch, cw, 4)[:, :, 2::-1].copy()
    win32gui.DeleteObject(bmp.GetHandle()); mem.DeleteDC(); src.DeleteDC(); win32gui.ReleaseDC(w, dc)
    return a


def panel():
    side = Image.new("RGB", (SIDE, H), (24, 24, 24))
    w = claude_window()
    if w:
        im = Image.fromarray(copy_window(w)); k = min(SIDE / im.width, H / im.height)
        im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
        side.paste(im, ((SIDE - im.width) // 2, (H - im.height) // 2))
    return planes(av.VideoFrame.from_image(side).reformat(format="yuv420p"))


def planes(f):
    return [np.frombuffer(p, np.uint8).reshape(p.height, p.line_size)[:, :p.width] for p in f.planes]


camera = game_camera()
said = open(STATUS, encoding="utf8", errors="replace"); said.seek(0, 2)
end = time.time() + 60 * minutes; part = 0
while time.time() < end and not os.path.exists(STOP):
    part += 1
    path = os.path.join(folder, f"{name}_{part:02d}")
    while os.path.exists(path + ".mkv"):
        part += 1; path = os.path.join(folder, f"{name}_{part:02d}")
    out = av.open(path + ".mkv", "w")
    v = out.add_stream(CODEC, rate=FPS); v.width, v.height, v.pix_fmt = W + SIDE, H, "yuv420p"
    v.time_base = Fraction(1, FPS); v.options = {"preset": "veryfast", "crf": "26"} if CODEC == "libx264" else {"rc": "vbr_peak", "quality": "speed"}
    v.bit_rate = 0 if CODEC == "libx264" else 3_000_000
    subs = open(path + ".srt", "w", encoding="utf8")
    n, k, film, last, side, seen = -1, 0, 0., time.time(), None, 0          # film = seconds filmed in this part
    try:
        while time.time() < end and film < PART and not os.path.exists(STOP):
            f = camera.pull(); now = time.time()
            line = said.readline()
            if "|" in line:
                k += 1; text = line.split("|", 1)[1].strip()
                subs.write(f"{k}\n{clock(film)} --> {clock(film + max(3, len(text) / 15))}\n{text}\n\n"); subs.flush()
            if not t.is_foreground(h):
                last = now; continue
            film += min(now - last, .5); last = now; n = max(n + 1, round(film * FPS))
            if side is None or now - seen > .7:
                side, seen = panel(), now
            whole = av.VideoFrame(W + SIDE, H, "yuv420p")
            for q, g, s in zip(whole.planes, planes(f.reformat(W, H, "yuv420p")), side):
                q.update(np.pad(np.hstack([g, s]), ((0, 0), (0, q.line_size - g.shape[1] - s.shape[1]))).tobytes())
            whole.pts, whole.time_base = n, Fraction(1, FPS)
            for p in v.encode(whole):
                out.mux(p)
    finally:
        for p in v.encode():
            out.mux(p)
        out.close(); subs.close()
        print(f"{film:.0f} s of video, {os.path.getsize(path + '.mkv') / 1e6:.1f} MB {path}.mkv", flush=True)
