"""Choosing a hotbar slot, reading the hearts."""
import atexit, os, sys, time
import numpy as np
import pywintypes, win32api, win32con, win32process
import gamepad, terra_io as t


def lit():
    """The selected hotbar slot, 1-10: its square is yellow."""
    for n in range(10):
        r, g, b = t.grab(gamepad.hwnd(), (19 + 32.3 * n, 18, 27 + 32.3 * n, 23)).reshape(-1, 3).mean(0)
        if r > 170 and g > 140 and b < 130:
            return n + 1


def slot(n):
    """By the mouse wheel: some number keys are bound to other things in this game. The wheel reaches only the window
    under the pointer, and the player may have left it on the other screen."""
    l, u, w, h = t.client_rect(gamepad.hwnd()); x, y = win32api.GetCursorPos()
    if not (l < x < l + w and u < y < u + h):
        win32api.SetCursorPos((l + w // 2 + 60, u + h // 2)); time.sleep(.15)
    for _ in range(30):
        now = lit()
        if now == n:
            return
        back = now is None or (now - n) % 10 <= 5
        win32api.mouse_event(win32con.MOUSEEVENTF_WHEEL, 0, 0, 120 if back else -120); time.sleep(.11)
    raise SystemExit(f"slot {n} not reached, at {lit()}")


def red():
    """How much heart red shows at the top right; a lost heart turns dark.
    Green stays under 68, for a pink evening sky shines through beside the hearts."""
    g = t.grab(gamepad.hwnd(), (1225, 8, 1425, 54)).astype(int)
    return int(((g[:, :, 0] > 170) & (g[:, :, 1] < 68) & (g[:, :, 2] < 120)).sum())


HEARTS = (1225, 8, 1425, 54)


def hearts(g=None):
    """[(lit, area)] of each heart slot shown, left to right and row by row (lit = the slot's fill x area); [] = no hearts shown
    or not readable (menu, map, something over them). Read by shape (heart_reader.py, 21 Dec): the old boxes of red pixels
    counted crimson tiles and cave walls as hearts and cut the second row short (player_10-12: 121 of 220 moments wrong)."""
    q = _read(g)
    return [(int(round(f * 100)), 100) for f in q["fills"]] if q else []


def life(g=None):
    """(life, max) in points from the hearts, 20 a heart; None = no hearts shown, or not readable (unknown, never a guess).
    max = hearts shown x 20; a partly filled heart is drawn smaller: its fill is from its size (heart_reader.py)."""
    q = _read(g)
    return (q["life"], q["max"]) if q else None


def _read(g):
    import heart_reader
    return heart_reader.read(np.asarray(g if g is not None else t.grab(gamepad.hwnd(), HEARTS)))


BUSY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hands.busy")
DIARY = os.path.join(os.path.dirname(BUSY), "hands.log")


REFLEXES = ()   # off for Claude Two (18 Dec): the old ("guard.py", "taxi") and ("parachute.py",) were made for the first character; they grabbed slot 7 and switched slots at random. The body (limbs) has its own reflexes.


def bodyguard(wanted):
    """My reflexes on duty whenever a script has the hands; off when player.py or limbs/play.py plays, which have their own.
    Death 27: I had sent the guard away for the fighter and forgot it; a skeleton needed 15 s in the dark.
    Death 28: I fell past my own rope; the parachute was written, but nobody started it."""
    import signal, subprocess
    here = os.path.dirname(BUSY)
    for words in REFLEXES:
        name = words[0][:-3]; note = os.path.join(here, name + ".pid")
        try:
            pid = int(open(note).read()); h = win32api.OpenProcess(0x1000, False, pid); alive = win32process.GetExitCodeProcess(h) == 259; win32api.CloseHandle(h)
        except (OSError, ValueError, pywintypes.error):
            alive = False
        if alive and not wanted:
            os.kill(pid, signal.SIGTERM)
        elif wanted and not alive:
            env = {k: v for k, v in os.environ.items() if k != "HANDS"}
            subprocess.Popen([sys.executable, "-u", *words], cwd=here, env=env, stdout=open(os.path.join(here, name + ".log"), "a"), stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, creationflags=0x08000200)


def busy():
    """Take the hands, and tell the bodyguard (guard.py) so, until this script ends. Only one script may have them:
    the next one waits in the queue (two at once pulled left and right, and I stood still). A script started by the
    one that has the hands may use them too."""
    end = time.time() + 90
    while is_busy() and holder() not in (os.getpid(), os.getppid(), int(os.environ.get("HANDS", 0))):
        if time.time() > end:
            raise SystemExit("the hands are busy")
        time.sleep(.1)
    if os.environ.get("HANDS") and is_busy():
        return
    os.environ["HANDS"] = str(os.getpid())
    with open(BUSY, "w") as f:
        f.write(f"{os.getpid()} {os.path.basename(sys.argv[0])}")
    begin, health = time.time(), red(); bodyguard(os.path.basename(sys.argv[0]) not in ("player.py", "play.py"))

    def done():
        if holder() == os.getpid():
            try:
                os.remove(BUSY)
            except OSError:
                pass
        with open(DIARY, "a", encoding="utf8") as f:      # for score.py: when the hands worked, and what it cost
            f.write(f"{begin:.1f} {time.time():.1f} {health} {red()} {' '.join(sys.argv)[:80]}\n")
    atexit.register(done)


def holder():
    try:
        return int(open(BUSY).read().split()[0])
    except (OSError, ValueError, IndexError):
        return 0


def job():
    """Name of the script that has the hands, or ""."""
    try:
        return open(BUSY).read().split()[1] if is_busy() else ""
    except (OSError, IndexError):
        return ""


def snatch():
    """Emergency: end the script that has the hands, whatever it is doing, and let go of every key and button."""
    import signal
    try:
        os.kill(holder(), signal.SIGTERM)
    except (OSError, ValueError):
        pass
    for vk in (0x41, 0x44, 0x53, 0x57, 0x20):
        win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), win32con.KEYEVENTF_KEYUP, 0)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0)


def is_busy():
    try:
        pid = holder()
        if not pid:
            return False
        h = win32api.OpenProcess(0x1000, False, pid)
        alive = win32process.GetExitCodeProcess(h) == 259; win32api.CloseHandle(h)
        return alive
    except (OSError, ValueError, pywintypes.error):
        return False


def foe_side():
    """Where something moves near us while we stand: 1 right, -1 left, 0 nothing. Our own swing is left out."""
    box = (560, 290, 896, 470)
    one = t.grab(gamepad.hwnd(), box).astype(int).sum(2); time.sleep(.05); two = t.grab(gamepad.hwnd(), box).astype(int).sum(2)
    move = np.abs(one - two) > 45; w = move.shape[1]
    left, right = int(move[:, :int(w * .33)].sum()), int(move[:, int(w * .67):].sum())
    return 0 if max(left, right) < 12 else 1 if right > left else -1


BUBBLE = None


def air(picture=None):
    """The number of full air bubbles over my head, or None when there are none (dry, or the air is all gone).
    Knows the shape of a full bubble (bubble.npy, from my dashcam); empty ones cannot be seen against bright water."""
    global BUBBLE
    import os
    import gamepad, numpy as np, terra_io as t
    from PIL import Image
    if BUBBLE is None:
        BUBBLE = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "bubble.npy")); BUBBLE = BUBBLE - BUBBLE.mean()
    g = picture if picture is not None else np.asarray(Image.fromarray(t.grab(gamepad.hwnd(), (618, 334, 848, 369))).resize((184, 28))).astype(float).sum(2)
    full = []
    for n in range(10):
        x, y = round((641 + 19.7 * n - 618) * .8), 13; best = 0
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                c = g[y + dy - 7:y + dy + 8, x + dx - 7:x + dx + 8]
                if c.shape == BUBBLE.shape and c.std() > 15:
                    c = c - c.mean(); best = max(best, (c * BUBBLE).sum() / np.sqrt((c * c).sum() * (BUBBLE * BUBBLE).sum()))
        full.append(best >= .75)
    n = max((i + 1 for i in range(10) if full[i]), default=0)     # they go out from the right: a full one proves all left of it
    if sum(full) < n * .5:
        n = full.index(False)                                     # a lonely round thing somewhere in the row is no proof
    return n or None


class Lungs:
    """How much air is left, by what is possible: one bubble lasts 2.3 s, so a sudden 9 -> 3 is only loot text over the bubbles."""

    def __init__(self):
        self.full = self.when = 0; self.odd = []

    def left(self, seen, now=None):
        now = now or time.time()
        if seen is not None and seen < 8 and not self.full:      # nobody dives with one bubble: a splash looked like one
            self.odd = [w for w in self.odd if now - w < 1.5] + [now]
            if self.odd[-1] - self.odd[0] < .8 or len(self.odd) < 5:
                return 10
        if seen is not None:
            self.full = max(self.full, now - (10 - seen) * 2.3); self.when = now
        rest = 10 - (now - self.full) / 2.3
        if seen is None:
            if now - self.when > (12 if rest <= 2 else 1):    # dry again
                self.full = 0
            return 0 if self.full and rest <= 2 else 10
        return max(rest, seen)
