"""Wake the player when the Traveling Merchant arrives:   merchant_alert.py            watch until he comes (Ctrl+C ends it)
                                                         merchant_alert.py --no-pause  alarm only, the game runs on
                                                         merchant_alert.py --again     after an arrival, watch on for the next
                                                         merchant_alert.py --resume    start a game again that I stopped
                                                         merchant_alert.py --test PICTURE [...]   say what it sees in screenshots

The game writes "<name> the Traveling Merchant has arrived!" in blue at the bottom left for about ten seconds. Twice a second
I copy that corner of the game's window, keep the pixels of that blue, and lay the words "Traveling Merchant has arrived",
drawn with the game's own font (knowledge/gametext/font_mouse_text.npz, built by core/gamefiles.py build), over them.
Seen twice in a row: the game is paused by putting the desktop in front (the "Pause When Unfocused" setting; no key goes to
the game, never Escape), a picture is saved as merchant_seen.png, and it beeps until a key is pressed here.

It looks at the game's place on the screen, so the line must not be covered by another window. With the game's "Pause When
Unfocused: On" it looks only while the game is in front; with it Off the game runs on behind other windows, I look all the
time, and on arrival I stop the game's process (it gets no processor time: a hard pause) and beep until the player clicks on
the game, which starts it again. If that ever fails: merchant_alert.py --resume. It cannot know of a merchant who came before
it started. Every word must fit on its own, so "the Merchant has arrived!" and "... has departed!" do not count.

Checked (27 Dec): 48 drawn lines (the right one in three wordings, three wrong ones, eight sizes and dimmings each) all told apart; in the player's
films, enlarged from 720 to the live size, "Gus the Merchant has arrived!" (player_08, 4083 s) and "Fikod the Demolitionist has
arrived!" (player_09, 331 s) fit their own words at .58-.65 and these words not at all. Live (27 Dec, the owner asleep in a bed
in the game): six real arrivals caught, fit .76 each, no false alarm.

Needs Windows, numpy, pillow and pywin32, and the font file, which is the game's own and so not in the repository: build it
once from the installed game with   python core/gamefiles.py build
"""
import os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "core"))

WORDS = "Traveling Merchant has arrived"   # no end mark: this game (1.4.6) also writes "has arrived, looking for a home!" and five like it
AREA = (0.0, 0.50, 0.60, 1.0)        # the part of the window the chat lines are in: left, top, right, bottom as shares
SCALES = [round(1 + .04 * k * g, 3) for k in range(8) for g in (1, -1) if k or g > 0][:13]   # text sizes tried, nearest 1 first
                                     # (0.76 .. 1.28). The game draws chat text at its interface scale whatever the window's size;
                                     # watch() reads that setting (core/machine.py) and tries it first
WORD = 0.50                          # each word alone: share of its letters that are blue minus share of its outline that is.
                                     # Words are placed one by one, so a size a little off the ones tried still fits
_T = {}


def blue(a):
    """the arrival colour (50, 125, 255) by its proportions, so a line dimmed by the sleeping screen still counts."""
    a = a.astype(np.int32); r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (b > 70) & (3 * r < b) & (100 * g > 36 * b) & (100 * g < 64 * b)


def template(s, text=None):
    """-> [(x of the word in the line, weights)] for each word of WORDS at text size s; weights = letters / their sum -
    outline / its sum, so a word's score lies in -1 .. 1."""
    text = text or WORDS
    if (s, text) in _T: return _T[s, text]
    from gametext import Font
    from PIL import Image
    f = Font(); pen = 0.0; parts = []; words = []; start = None
    for k, c in enumerate(text):
        i = f.idx[c if f.has(c) else "n"]; x, y, w, h = (int(v) for v in f.glyph[i]); kx, ky, kz = (float(v) for v in f.kern[i])
        if k == 0: kx = max(kx, 0.0)
        if c == " ":
            if start is not None: words.append((start, pen)); start = None
        else:
            if start is None: start = pen
            if w and h: parts.append((int(round(pen + kx + f.crop[i][0])), int(f.crop[i][1]), f.atlas[y:y + h, x:x + w]))
        pen += kx + ky + kz
    words.append((start, pen))
    pad = 4; H = max(p[1] + p[2].shape[0] for p in parts) + 2 * pad; W = int(pen) + 2 * pad
    A = np.zeros((H, W), np.float32)
    for x0, y0, g in parts:
        v = A[y0 + pad:y0 + pad + g.shape[0], x0 + pad:x0 + pad + g.shape[1]]; np.maximum(v, g[:v.shape[0], :v.shape[1]], out=v)
    P = np.asarray(Image.fromarray((A * 255).astype(np.uint8)).resize((max(1, int(round(W * s))), max(1, int(round(H * s)))), Image.BILINEAR)) >= 128
    b = max(1, int(round(2 * s))); D = P.copy()
    for dy in range(-b, b + 1):
        for dx in range(-b, b + 1): D |= np.roll(np.roll(P, dy, 0), dx, 1)
    R = D & ~P; out = []
    for a, z in words:
        a, z = max(0, int((a + pad) * s) - 1), int((z + pad) * s) + 1
        out.append((a, P[:, a:z] / max(P[:, a:z].sum(), 1) - R[:, a:z] / max(R[:, a:z].sum(), 1)))
    _T[s, text] = out
    return out


def see(a):
    """a: RGB picture of the chat corner -> (score, x, y, text size); score = the weakest word, >= WORD is the line."""
    m = blue(a).astype(np.float32); best = (-1.0, 0, 0, 0.0)
    if m.sum() < 150: return best
    H, W = m.shape; F = np.fft.rfft2(m)
    for k in sorted(SCALES, key=lambda k: k != _T.get("fits")):          # the size that fitted last time first
        s = k; words = template(s)
        fit = lambda K: np.fft.irfft2(F * np.conj(np.fft.rfft2(K.astype(np.float32), (H, W))), (H, W))
        first = fit(words[0][1]); first[H - words[0][1].shape[0] + 1:] = -1; maps = None
        for _ in range(4):                                               # the best places of the first word
            y, x = np.unravel_index(int(first.argmax()), first.shape); v = float(first[y, x])
            if v < WORD: break
            maps = maps or [fit(K) for _, K in words[1:]]                # the other words only where "Traveling" was found
            for (off, K), mp in zip(words[1:], maps):                    # each later word near where the line puts it
                tol = 2 + int(.03 * off); x0 = x + off - words[0][0]
                z = mp[max(0, y - 2):y + 3, max(0, x0 - tol):max(0, x0 + tol + 1)]
                v = min(v, float(z.max()) if z.size and x0 + K.shape[1] <= W + tol else -1.0)
            if v > best[0]: best = (v, int(x), int(y), s)
            first[max(0, y - 6):y + 7, max(0, x - 30):x + 31] = -1
        if is_line(best): _T["fits"] = k; break
    return best


def is_line(v): return v[0] >= WORD


def corner(pic):
    H, W = pic.shape[:2]
    return pic[int(AREA[1] * H):int(AREA[3] * H), int(AREA[0] * W):int(AREA[2] * W)]


def alarm(seconds, until=None):
    """beep for so long, or until a key is pressed here, or until until() says so; with until, then wait for it in silence."""
    import winsound, msvcrt
    end = time.time() + seconds
    while time.time() < end or until:
        if time.time() < end:
            for hz in (1400, 1000, 1400):
                winsound.Beep(hz, 250)
                if until and until(): return
        for _ in range(12):
            time.sleep(0.05)
            if until and until(): return
        if msvcrt.kbhit(): msvcrt.getch(); return


FROZEN = os.path.join(HERE, "merchant_frozen.txt")       # the process I stopped, so "--resume" finds it whatever happened to me


def stop_process(pid, stop):
    """stop (True) or start again (False) every thread of a process: the one pause left when the game runs on unfocused.
    Nothing of the game is read or changed; it simply gets no processor time until it is started again."""
    import ctypes
    k = ctypes.windll.kernel32; k.OpenProcess.restype = ctypes.c_void_p; k.CloseHandle.argtypes = [ctypes.c_void_p]
    f = ctypes.windll.ntdll.NtSuspendProcess if stop else ctypes.windll.ntdll.NtResumeProcess; f.argtypes = [ctypes.c_void_p]
    hp = k.OpenProcess(0x0800, False, int(pid))
    if not hp: return False
    try: ok = f(hp) == 0
    finally: k.CloseHandle(hp)
    if ok and stop: open(FROZEN, "w").write(str(pid))
    if ok and not stop and os.path.exists(FROZEN): os.remove(FROZEN)
    return ok


def resume():
    """start a game again that I stopped (merchant_alert.py --resume). Only the process I stopped myself."""
    if not os.path.exists(FROZEN): print("nothing of mine is stopped"); return 0
    ok = stop_process(open(FROZEN).read().strip(), False); print("the game runs again" if ok else "could NOT start the game again"); return 0 if ok else 1


def clicked_on_game(rect=None):
    """the player clicks inside the game's place on the screen (rect), or while the game (or the grey 'not responding' copy
    Windows shows of a stopped one) is in front. 27 Dec, first real arrival: a stopped window did not come to the front at
    the player's click, so the front-window test alone left the game stopped until '--resume'."""
    import win32api, win32gui
    if not win32api.GetAsyncKeyState(0x01) & 0x8000: return False
    x, y = win32api.GetCursorPos()
    return bool(rect and rect[0] <= x < rect[2] and rect[1] <= y < rect[3]) or win32gui.GetWindowText(win32gui.GetForegroundWindow()).startswith("Terraria")


def plays_unfocused():
    """the game's "Pause When Unfocused: Off" (it runs on while another window is in front), read from its settings."""
    try:
        import machine
        return bool(machine.settings()[0].get("PlayWhenUnfocused"))
    except Exception: return False


def watch(pause=True, beep=600.0, again=False):
    import terra_io as t, windows
    from PIL import Image
    box = (AREA[0] * t.REF_W, AREA[1] * t.REF_H, AREA[2] * t.REF_W, AREA[3] * t.REF_H)
    print(time.strftime("%H:%M:%S"), "watching for the Traveling Merchant. Ctrl+C ends it.", flush=True)
    try:
        import machine
        ui = round(float(machine.settings()[0].get("UIScale", 1.0)), 3)
        if ui not in SCALES: SCALES.insert(0, ui)
        _T["fits"] = ui
    except Exception as e: print(f"settings not read ({type(e).__name__}): trying every text size", flush=True)
    row = 0; told = 0.0; said = None; runs_on = False; asked = 0.0
    while True:
        if time.time() - asked > 15: runs_on = plays_unfocused(); asked = time.time()      # the player may change it while I watch
        h = t.find_terraria(); front = bool(h) and t.is_foreground(h)
        # Pause When Unfocused On: a game not in front stands still, nothing to see. Off: it runs on, so I look at its place on
        # the screen (terra_io puts a minimised game back, unfocused); a window over its bottom left corner hides the line from me
        state = "no game" if not h else "looking" if front else "looking (game in the background is fine; just keep its bottom left corner uncovered)" if runs_on else "game not in front and paused: not looking"
        if state != said or time.time() - told > 600: print(time.strftime("%H:%M:%S"), state, flush=True); said = state; told = time.time()
        if not h or not (front or runs_on): row = 0; time.sleep(1.0); continue
        v = see(t.screen_grab(h, box, own=True)); row = row + 1 if is_line(v) else 0
        if row >= 2:
            full = t.screen_grab(h, (0, 0, t.REF_W, t.REF_H), own=True)
            Image.fromarray(full).save(os.path.join(HERE, "merchant_seen.png"))
            if not pause: frozen = stopped = False
            elif runs_on:                                                     # focus does not pause it: stop its process until the player clicks on it
                import win32process
                import win32gui
                pid = win32process.GetWindowThreadProcessId(h)[1]; rect = win32gui.GetWindowRect(h); frozen = stopped = stop_process(pid, True)
            else: frozen = windows.park(); stopped = False
            print(time.strftime("%H:%M:%S"), f"THE TRAVELING MERCHANT HAS ARRIVED (fit {v[0]:.2f}).",
                  "Game stopped: click on it to go on." if stopped else "Game paused: click it to go on." if frozen else "Game NOT paused: it runs on.", flush=True)
            try: alarm(beep, until=(lambda: time.time() - t0 > 2 and clicked_on_game(rect)) if stopped else None) if (t0 := time.time()) else None
            finally:
                if stopped: print(time.strftime("%H:%M:%S"), "the game runs again" if stop_process(pid, False) else "could NOT start the game again: merchant_alert.py --resume", flush=True)
            if not again: return 0
            row = 0; said = None; time.sleep(30)                              # --again: watch on for his next visit, once this line has gone
        time.sleep(0.4)


if __name__ == "__main__":
    if "--test" in sys.argv:
        from PIL import Image
        for p in sys.argv[sys.argv.index("--test") + 1:]:
            v = see(corner(np.asarray(Image.open(p).convert("RGB"))))
            print(f"{'ARRIVED' if is_line(v) else 'no     '}  fit {v[0]:.2f}  at {v[1]},{v[2]}  size {v[3]}  {os.path.basename(p)}")
    elif "--resume" in sys.argv: sys.exit(resume())
    else:
        try: sys.exit(watch(pause="--no-pause" not in sys.argv, again="--again" in sys.argv, beep=float(sys.argv[sys.argv.index("--beep") + 1]) if "--beep" in sys.argv else 600.0))
        except KeyboardInterrupt: print("ended")
