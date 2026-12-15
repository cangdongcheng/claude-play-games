"""Terraria co-pilot: plays short modes, obeys voice and hotkeys, pauses when unsure.

Voice: go up / go down / go left / go right / heal / pause / resume / stop
Keys:  F8 stop, F9 go up, F10 heal   (captured here, so the game never sees them)

Every way out (mouse moved, Alt or Win pressed, error, time up) opens the inventory,
which freezes a singleplayer game while Terraria's Autopause setting is on.
Other programs can append commands to commands.txt, e.g. "fight 60".
"""
import argparse, ctypes, math, os, queue, subprocess, threading, time
from ctypes import wintypes

import numpy as np
import pythoncom
import win32api, win32con, win32gui
import win32com.client
from PIL import Image

import terra_io as t

HERE = os.path.dirname(os.path.abspath(__file__))
CMD_FILE = os.path.join(HERE, "commands.txt")
MIN_CONFIDENCE = 0.60
VOICE = {"go up": "up", "fly up": "up", "go down": "down", "go left": "left", "go right": "right",
         "heal": "heal", "heal now": "heal", "stop": "stop", "stop playing": "stop",
         "pause": "pause", "pause game": "pause", "resume": "resume", "keep going": "resume"}
HOTKEYS = {1: (0x77, "stop"), 2: (0x78, "up"), 3: (0x79, "heal")}
T0 = time.time()


def log(*parts):
    line = f"[{time.time() - T0:7.1f}s] " + " ".join(str(p) for p in parts)
    print(line, flush=True)
    with open(os.path.join(HERE, "copilot.log"), "a", encoding="utf-8") as f:
        f.write(line + "\n")


class Interrupted(Exception):
    """Leave the current mode; the game is (or should be) paused."""


class Stop(Exception):
    """Leave the program."""


# ---------- talking and listening ----------
class Speaker(threading.Thread):
    def __init__(self, enabled):
        super().__init__(daemon=True)
        self.q, self.enabled, self.quiet_until = queue.Queue(), enabled, 0.0

    def say(self, text):
        log("SAY:", text)
        if self.enabled:
            self.q.put(text)

    def run(self):
        pythoncom.CoInitialize()
        voice = win32com.client.Dispatch("SAPI.SpVoice")
        while True:
            text = self.q.get()
            self.quiet_until = time.time() + 30
            try:
                voice.Speak(text)
            finally:
                self.quiet_until = time.time() + 0.4   # ignore our own echo


class Ears:
    """Puts (command, source) pairs on one queue, from voice, hotkeys and file."""

    def __init__(self, speaker, mic):
        self.q, self.speaker, self.proc, self.ready = queue.Queue(), speaker, None, False
        open(CMD_FILE, "w").close()
        threading.Thread(target=self._keys, daemon=True).start()
        threading.Thread(target=self._file, daemon=True).start()
        if mic:
            self.proc = subprocess.Popen(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                 os.path.join(HERE, "listener.ps1"), "-ParentPid", str(os.getpid())],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                creationflags=subprocess.CREATE_NO_WINDOW)
            threading.Thread(target=self._voice, daemon=True).start()

    def _voice(self):
        for line in self.proc.stdout:
            conf, _, text = line.strip().partition("|")
            if text == "ready":
                self.ready = True
                log("microphone listening")
            elif text in VOICE:
                ok = float(conf) >= MIN_CONFIDENCE and time.time() > self.speaker.quiet_until
                log("heard", repr(text), conf, "" if ok else "(ignored)")
                if ok:
                    self.q.put((VOICE[text], "voice"))
            elif line.strip():
                log("listener:", line.strip())

    def _keys(self):
        for i, (vk, name) in HOTKEYS.items():
            if not ctypes.windll.user32.RegisterHotKey(None, i, 0x4000, vk):
                log("hotkey for", name, "is taken by another program")
        msg = wintypes.MSG()
        while ctypes.windll.user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == 0x0312 and msg.wParam in HOTKEYS:
                log("hotkey", HOTKEYS[msg.wParam][1])
                self.q.put((HOTKEYS[msg.wParam][1], "key"))

    def _file(self):
        pos = 0
        while True:
            time.sleep(0.15)
            try:
                with open(CMD_FILE, encoding="utf-8") as f:
                    f.seek(pos)
                    lines = f.readlines()
                    pos = f.tell()
            except OSError:
                continue
            for line in lines:
                if line.strip():
                    log("command", line.strip())
                    self.q.put((line.strip().lower(), "file"))

    def close(self):
        if self.proc:
            self.proc.terminate()


# ---------- reading the screen ----------
class View:
    """One grab of the top-right corner and one of the top-left, sliced as needed."""
    RX, RY, RW, RH = 1230, 0, 226, 370
    LX, LY, LW, LH = 10, 0, 90, 60

    def __init__(self, hwnd):
        self.hwnd = hwnd
        self.right = t.grab(hwnd, (self.RX, self.RY, self.RX + self.RW, self.RY + self.RH)).astype(int)
        self.left = t.grab(hwnd, (self.LX, self.LY, self.LX + self.LW, self.LY + self.LH)).astype(int)

    def _cut(self, img, ox, oy, w, h, box):
        sx, sy = img.shape[1] / w, img.shape[0] / h
        return img[int((box[1] - oy) * sy):int((box[3] - oy) * sy),
                   int((box[0] - ox) * sx):int((box[2] - ox) * sx)]

    def r(self, box):
        return self._cut(self.right, self.RX, self.RY, self.RW, self.RH, box)

    def l(self, box):
        return self._cut(self.left, self.LX, self.LY, self.LW, self.LH, box)

    def line(self, name):
        """'dim' inactive, 'lit' active, 'unknown' when it cannot be read."""
        a = self.r(t.LINES[name])
        lo, hi = a.min(2), a.max(2)
        grey = (hi - lo) < 22
        bright, mid = int((grey & (lo > 180)).sum()), int((grey & (lo > 60) & (lo <= 150)).sum())
        if (hi < 30).sum() < 200:
            return "unknown"
        if bright > 120:
            return "lit"
        return "dim" if bright < 60 and mid > 350 else "unknown"

    def hearts(self):
        """Full hearts, 0-20 (25 health each)."""
        n = 0
        for i in range(20):
            x, y = 1242 + (i % 10) * 18.3, 20 if i < 10 else 42
            r, g, _ = self.r((x - 4, y - 4, x + 4, y + 4)).reshape(-1, 3).mean(0)
            n += bool(r > 150 and g > 95)
        return n

    def weapon_selected(self):
        a = self.l((16, 16, 54, 54))
        return ((a[:, :, 0] > 190) & (a[:, :, 1] > 160) & (a[:, :, 2] < 110)).mean() > 0.25

    def inventory_open(self):
        """The white 'Inventory' title only shows while the inventory is open."""
        a = self.l((28, 1, 88, 16))
        lo, hi = a.min(2), a.max(2)
        return bool(((hi - lo < 25) & (lo > 200)).mean() > 0.08 and (hi < 40).mean() > 0.10)

    def minimap(self):
        return self.r((1242, 74, 1410, 238))

    def ground_gap(self):
        """Minimap distance from the player down to solid ground, or None if not in view."""
        m = self.minimap()
        sky = (m[:, :, 2] > 150) & (m[:, :, 2] > m[:, :, 0] + 50)
        k = self.right.shape[0] / self.RH
        cx, cy, gaps = int(81 * k), int(79 * k), []
        for x in list(range(cx - int(45 * k), cx - int(14 * k), 3)) + list(range(cx + int(14 * k), cx + int(45 * k), 3)):
            col = ~sky[cy:, x]
            run = np.convolve(col, np.ones(int(9 * k)), "valid")
            hit = np.where(run >= int(9 * k) - 0.5)[0]
            if len(hit):
                gaps.append(hit[0] / k)
        return float(np.median(gaps)) if len(gaps) >= 8 else None


# ---------- playing ----------
class Pilot:
    def __init__(self, hwnd, speaker, ears):
        self.hwnd, self.speaker, self.ears = hwnd, speaker, ears
        self.held, self.down, self.pos = {}, False, None
        self.last_heal = self.last_select = -99.0
        self.stay_high_until = 0.0
        self.history = []
        self.stuck_ref = None

    # -- input --
    def front(self):
        return t.is_foreground(self.hwnd)

    def key(self, ch, on):
        if self.held.get(ch, False) == on or (on and not self.front()):
            return
        vk = win32con.VK_ESCAPE if ch == "ESC" else ord(ch)
        win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), 0 if on else win32con.KEYEVENTF_KEYUP, 0)
        self.held[ch] = on

    def tap(self, ch, s=0.08):
        self.key(ch, True)
        time.sleep(s)
        self.key(ch, False)

    def press(self, on):
        if on != self.down:
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN if on else win32con.MOUSEEVENTF_LEFTUP, 0, 0)
            self.down = on

    def release_all(self):
        self.press(False)
        for k in list(self.held):
            self.key(k, False)

    def aim(self, rx, ry):
        x, y, w, h = t.client_rect(self.hwnd)
        self.pos = (int(x + rx / t.REF_W * w), int(y + ry / t.REF_H * h))
        win32api.SetCursorPos(self.pos)

    # -- pausing --
    def pause(self, why):
        """Freeze the game by opening the inventory, and confirm that it opened."""
        self.release_all()
        ok = False
        for _ in range(3):
            if View(self.hwnd).inventory_open():
                ok = True
                break
            if not self.front():
                break
            self.tap("ESC")
            time.sleep(0.15)
        ok = ok or View(self.hwnd).inventory_open()
        self.pos = None
        self.speaker.say(f"{why}. " + ("Game paused." if ok else "Warning. I could not freeze the game."))
        return ok

    def unpause(self):
        if not self.front():
            # Windows lets a program raise a window right after an Alt tap.
            win32api.keybd_event(win32con.VK_MENU, 0, 0, 0)
            win32api.keybd_event(win32con.VK_MENU, 0, win32con.KEYEVENTF_KEYUP, 0)
            try:
                win32gui.SetForegroundWindow(self.hwnd)
            except Exception as e:
                log("could not raise the game:", e)
            time.sleep(0.4)
        if not self.front():
            self.speaker.say("Please click the game window first.")
            return False
        self.aim(728, 300)
        if View(self.hwnd).inventory_open():
            self.tap("ESC")
            time.sleep(0.2)
        win32api.GetAsyncKeyState(win32con.VK_MENU)
        return not View(self.hwnd).inventory_open()

    # -- safety, run many times a second in every mode --
    def check(self):
        if self.pos:
            x, y = win32api.GetCursorPos()
            if math.hypot(x - self.pos[0], y - self.pos[1]) > 60:
                self.pause("You moved the mouse")
                raise Interrupted
        if any(win32api.GetAsyncKeyState(k) & 0x8000 for k in (win32con.VK_MENU, win32con.VK_LWIN)):
            self.pause("You are switching windows")
            raise Interrupted
        if not self.front():
            self.pause("Terraria is not in front")
            raise Interrupted

    def hold(self, ch, seconds):
        self.key(ch, True)
        end = time.time() + seconds
        try:
            while time.time() < end:
                self.check()
                time.sleep(0.02)
        finally:
            self.key(ch, False)

    def heal(self):
        if time.time() - self.last_heal > 5:
            self.press(False)
            self.tap("H")
            self.last_heal = time.time()

    def obey(self):
        """Handle waiting commands. Runs between frames, so delay is well under a second."""
        while True:
            try:
                cmd, _ = self.ears.q.get_nowait()
            except queue.Empty:
                return
            if cmd == "stop":
                self.pause("Stopping")
                raise Stop
            if cmd == "pause":
                self.pause("OK")
                raise Interrupted
            if cmd == "heal":
                self.heal()
            elif cmd in ("up", "down", "left", "right"):
                self.release_all()
                if cmd == "up":
                    self.hold("W", 1.4)
                    self.stay_high_until = time.time() + 10
                elif cmd == "down":
                    self.stay_high_until = 0
                    self.hold("S", 0.6)
                else:
                    self.hold("W", 0.3)
                    self.hold("A" if cmd == "left" else "D", 1.0)
                self.stuck_ref = None
            elif cmd != "resume":
                log("ignored while playing:", cmd)

    def frame(self):
        """Safety checks, commands and automatic healing; returns the current view."""
        self.check()
        self.obey()
        v = View(self.hwnd)
        hp, now = v.hearts(), time.time()
        self.history = [(a, b) for a, b in self.history if now - a < 3] + [(now, hp)]
        falling = max(b for _, b in self.history) - hp
        if hp < 14 and now - self.last_heal > 15:
            self.heal()
        if hp < 9 or (falling >= 6 and hp < 14):
            self.release_all()
            self.speaker.say(f"Health {hp * 25}. Retreating.")
            self.hold("W", 1.8)
            end = time.time() + 45
            while time.time() < end and View(self.hwnd).hearts() < 17:
                self.check()
                self.obey()
                if time.time() - self.last_heal > 15:
                    self.heal()
                time.sleep(0.2)
            self.history, self.stuck_ref = [], None
            if View(self.hwnd).hearts() < 14:
                self.pause("Health is not recovering")
                raise Interrupted
            v = View(self.hwnd)
        return v

    def unstick(self, v, moving):
        """If the ground is in view but the minimap has not moved in a second, fly up."""
        m = v.minimap()
        if not moving or v.ground_gap() is None:
            self.stuck_ref = None
        elif self.stuck_ref is None or self.stuck_ref[2] != moving:
            self.stuck_ref = (time.time(), m, moving)
        elif time.time() - self.stuck_ref[0] > 0.8:
            if np.abs(m - self.stuck_ref[1]).mean() < 1.5:
                self.release_all()
                self.speaker.say("I am stuck. Flying up.")
                self.hold("W", 0.8)
            self.stuck_ref = None

    def fight(self, seconds):
        end = time.time() + seconds
        self.aim(728, 500)
        while time.time() < end:
            v, now = self.frame(), time.time()
            if not v.weapon_selected():
                self.press(False)
                if now - self.last_select > 0.6:
                    win32api.mouse_event(0x0080, 0, 0, 2)   # Mouse5 = hotbar slot 1 here
                    time.sleep(0.08)
                    win32api.mouse_event(0x0100, 0, 0, 2)
                    self.last_select = now
                continue
            moving = "A" if int(now / 1.1) % 2 == 0 else "D"
            self.key("D" if moving == "A" else "A", False)
            self.key(moving, True)
            gap = v.ground_gap()                            # keep a steady height
            high = now < self.stay_high_until
            self.key("W", not high and gap is not None and gap < 17)
            self.key("S", not high and (gap is None or gap > 32))
            self.unstick(v, moving)
            self.aim(728 + 400 * math.cos(now * 3), 470 + 170 * math.sin(now * 5.1))
            self.press(True)
        self.release_all()
        self.hold("W", 1.2)
        self.pause("Round finished")

    def hover(self, seconds):
        """Fly nowhere and never attack; used for testing commands."""
        end = time.time() + seconds
        self.aim(728, 300)
        while time.time() < end:
            self.frame()
            time.sleep(0.03)
        self.pause("Time is up")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=float, default=10)
    ap.add_argument("--no-mic", action="store_true")
    ap.add_argument("--mute", action="store_true")
    a = ap.parse_args()
    hwnd = t.find_terraria()
    if not hwnd:
        raise SystemExit("Terraria window not found")
    speaker = Speaker(not a.mute)
    speaker.start()
    ears = Ears(speaker, not a.no_mic)
    p = Pilot(hwnd, speaker, ears)
    mode, end = None, time.time() + a.minutes * 60
    log("ready; waiting for a command")
    try:
        while time.time() < end:
            try:
                cmd, src = ears.q.get(timeout=0.2)
            except queue.Empty:
                continue
            word, *rest = cmd.split()
            try:
                if word == "stop":
                    speaker.say("Stopping.")
                    break
                if word == "pause":
                    if not View(hwnd).inventory_open():
                        p.pause("OK")
                    continue
                if word in ("fight", "hover"):
                    mode = (word, float(rest[0]) if rest else 30.0)
                elif word not in ("resume", "up", "down", "left", "right", "heal"):
                    log("unknown command:", cmd)
                    continue
                if mode is None:
                    speaker.say("Nothing to resume yet.")
                    continue
                if not p.unpause():
                    continue
                if word in ("up", "down", "left", "right", "heal"):
                    ears.q.put((word, src))
                getattr(p, mode[0])(mode[1])
            except Interrupted:
                log("interrupted; waiting for a command")
            except Stop:
                break
            except Exception as e:
                log("ERROR", repr(e))
                p.pause("Something went wrong")
    finally:
        p.release_all()
        ears.close()
        log("microphone off; finished")
        time.sleep(3 if speaker.enabled else 0)


if __name__ == "__main__":
    main()
