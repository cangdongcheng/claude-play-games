"""Clear Harpies in Terraria, but stop attacking the instant a rare creature shows.

Reads only pixels of the Terraria window and sends ordinary key/mouse input.
Attacking is allowed ONLY while the Lifeform Analyzer line positively reads as
the dim "No rare creatures nearby" text. Anything else releases the button.

Stops on: rare creature seen, F8, the user moving the mouse, low health, or
the time limit. Pauses (button up) whenever Terraria is not the front window.

Usage: probe_hunter.py [--seconds N] [--dry] [--selftest]
"""
import argparse
import math
import os
import time

import numpy as np
import win32api
import win32con
from PIL import Image

import terra_io as t
import windows

HERE = os.path.dirname(os.path.abspath(__file__))
VK_F8 = 0x77
SAFE_SLOT = "8"    # fishing rod: a stray click cannot hurt a probe
XBUTTON2 = 2       # Mouse5: the user's binding for hotbar slot 1 (Zenith)
t0 = time.time()


def log(*parts):
    line = f"[{time.time() - t0:6.1f}s] " + " ".join(str(p) for p in parts)
    print(line, flush=True)
    with open(os.path.join(HERE, "hunter.log"), "a", encoding="utf-8") as f:
        f.write(line + "\n")


def tell(text):
    """News for the player, spoken by whoever is doing the talking (see talk.py)."""
    with open(os.path.join(HERE, "status.txt"), "a", encoding="utf-8") as f:
        f.write(time.strftime("%H:%M:%S") + "|" + text + "\n")
    remember(text)


def remember(text):
    """Keep a small picture with each piece of news in log/DATE/, to look up later what went wrong."""
    try:
        hwnd = t.find_terraria()
        if t.is_foreground(hwnd):
            folder = os.path.join(HERE, "log", time.strftime("%Y-%m-%d"))
            os.makedirs(folder, exist_ok=True)
            name = time.strftime("%H%M%S_") + "".join(ch if ch.isalnum() else "_" for ch in text[:40]) + ".jpg"
            picture = Image.fromarray(t.grab(hwnd, (0, 0, t.REF_W, t.REF_H)))
            picture.resize((960, 540)).save(os.path.join(folder, name), quality=70)
    except Exception as e:                              # a lost picture must never stop the game loop
        print("no picture:", e)


def text_state(img):
    """'dim' = inactive line, 'lit' = active line, 'unknown' = cannot tell."""
    a = img.astype(int)
    lo, hi = a.min(2), a.max(2)
    grey = (hi - lo) < 22
    bright = int((grey & (lo > 180)).sum())
    mid = int((grey & (lo > 60) & (lo <= 150)).sum())
    black = int((hi < 30).sum())
    if black < 200:
        return "unknown"
    if bright > 120:
        return "lit"
    if bright < 60 and mid > 350:
        return "dim"
    return "unknown"


def heart_full(hwnd, index):
    """Heart 0-19; 25 HP each. A full heart is gold, an empty one is dark."""
    x = 1242 + (index % 10) * 18.3
    y = 20 if index < 10 else 42
    r, g, _ = t.grab(hwnd, (x - 4, y - 4, x + 4, y + 4)).reshape(-1, 3).mean(0)
    return r > 150 and g > 95


def weapon_selected(hwnd):
    """True only when hotbar slot 1 has the yellow 'selected' background."""
    a = t.grab(hwnd, (16, 16, 54, 54)).astype(int)
    yellow = (a[:, :, 0] > 190) & (a[:, :, 1] > 160) & (a[:, :, 2] < 110)
    return yellow.mean() > 0.25


def snapshot(hwnd, name):
    Image.fromarray(t.grab(hwnd, (0, 0, t.REF_W, t.REF_H))).resize((960, 540)).save(
        os.path.join(HERE, name))


class Controls:
    def __init__(self, hwnd, dry):
        self.hwnd, self.dry, self.down, self.pos = hwnd, dry, False, None

    def key(self, ch):
        if self.dry or not t.is_foreground(self.hwnd):
            return
        vk = ord(ch.upper())
        scan = win32api.MapVirtualKey(vk, 0)
        win32api.keybd_event(vk, scan, 0, 0)
        time.sleep(0.08)
        win32api.keybd_event(vk, scan, win32con.KEYEVENTF_KEYUP, 0)

    def select_weapon(self):
        if self.dry or not t.is_foreground(self.hwnd):
            return
        win32api.mouse_event(0x0080, 0, 0, XBUTTON2)  # XDOWN
        time.sleep(0.08)
        win32api.mouse_event(0x0100, 0, 0, XBUTTON2)  # XUP

    def aim(self, rx, ry):
        x, y, w, h = t.client_rect(self.hwnd)
        self.pos = (int(x + rx / t.REF_W * w), int(y + ry / t.REF_H * h))
        if not self.dry:
            win32api.SetCursorPos(self.pos)

    def user_moved(self):
        if self.dry or self.pos is None:
            return False
        cx, cy = win32api.GetCursorPos()
        return math.hypot(cx - self.pos[0], cy - self.pos[1]) > 60

    def press(self):
        if not self.down and not self.dry:
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0)
        self.down = True

    def release(self):
        if self.down and not self.dry:
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0)
        self.down = False


def event_message(hwnd):
    """True while purple event text such as "Martians are invading!" shows at the bottom left."""
    a = t.grab(hwnd, (50, 735, 330, 800)).astype(int)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    return int(((b > 170) & (r > 100) & (r < b - 30) & (g < r - 50)).sum()) > 60


def selftest(hwnd):
    """The live panel has known dim and lit lines; check both are classified."""
    got = {k: text_state(t.grab(hwnd, b)) for k, b in t.LINES.items()}
    print("lines:", got)
    blank = np.full((20, 220, 3), (110, 160, 255), np.uint8)
    print("plain sky:", text_state(blank), "| white cloud:", text_state(np.full_like(blank, 250)))
    print("hearts full:", [int(heart_full(hwnd, i)) for i in range(20)])
    print("weapon selected:", weapon_selected(hwnd))
    ok = got["altitude"] == "lit" and got["treasure"] == "dim" and text_state(blank) == "unknown"
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def green_light(img):
    """Centre (x, y) of the probe's green cone in reference pixels, or None. img starts at y=95."""
    a = img[::4, ::4].astype(int)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    m = (g > 70) & (g > 1.9 * r) & (g > 1.6 * b)
    ys, xs = np.where(m)
    if len(xs) < 60:
        return None
    mx, my = np.median(xs), np.median(ys)
    near = (abs(xs - mx) < 35) & (abs(ys - my) < 35)
    if near.sum() < 60:
        return None
    return float(xs[near].mean() * t.REF_W / a.shape[1]), float(95 + ys[near].mean() * 705 / a.shape[0])


BACK = {"W": "S", "S": "W", "A": "D", "D": "A"}


def sweep():
    """(key, seconds) to look for a probe that is sensed but not on screen. The sensor reaches
    farther than the screen, above all up and down, so sweep that way first."""
    while True:
        yield from (("S", 1.5), ("W", 3.0), ("S", 1.5), ("D", 1.6), ("A", 3.2), ("D", 1.6))


def chase(c, seconds=40):
    """Fly into the probe's green light without attacking, until the invasion message shows."""
    hwnd, held, last, speed, gone = c.hwnd, {}, None, (0, 0), time.time()
    start, shots = time.time(), 0
    looks, look, until, sensed = sweep(), None, 0, True

    def steer(**want):
        for k in "WASD":
            on = bool(want.get(k))
            if held.get(k, False) != on:
                win32api.keybd_event(ord(k), 0, 0 if on else 2, 0)
                held[k] = on

    try:
        while time.time() - start < seconds:
            now = time.time()
            if not t.is_foreground(hwnd) or c.user_moved():
                return "the player took over"
            if event_message(hwnd):
                tell("Martians are invading! The probe spotted us.")
                return "INVADING"
            if not heart_full(hwnd, 6):
                return "health low"
            if now - start > shots:
                snapshot(hwnd, f"probe_{shots:02d}.png")
                shots += 1
            state = text_state(t.grab(hwnd, t.LINES["rare"]))
            faded, sensed = sensed and state == "dim", (state == "lit") or (sensed and state != "dim")
            if state == "lit":
                gone = now
            elif now - gone > 7:                        # leave time for the message to appear
                return "it left"
            spot = green_light(t.grab(hwnd, (0, 95, 1456, 800)))
            if spot:
                if last and 0 < now - last[2] < 0.3:
                    dt = now - last[2]
                    speed = tuple(0.7 * v + 0.3 * (n - o) / dt for v, n, o in zip(speed, spot, last))
                last = (*spot, now)
                dx = spot[0] + 0.25 * speed[0] - 728
                dy = spot[1] + 0.25 * speed[1] - 398
                steer(D=dx > 30, A=dx < -30, S=dy > 25, W=dy < -25)
            elif last and now - last[2] < 2.5:          # off screen: keep going where it went
                dx, dy = last[0] - 728, last[1] - 398
                steer(D=dx > 60, A=dx < -60, S=dy > 60, W=dy < -60)
            else:                                       # not seen yet: look around
                if faded and look:                      # wrong way: turn back
                    look, until = BACK[look], now + 2.5
                elif now > until:
                    look, length = next(looks)
                    until = now + length
                steer(**{look: True})
            time.sleep(0.01)
        return "time limit in chase"
    finally:
        steer()


def hunt(hwnd, seconds, dry):
    c = Controls(hwnd, dry)
    result, lit, paused, last_heal, n = "time limit", 0, False, -99.0, 0
    attack_s = 0.0
    last_select = time.time()
    prev = time.time()
    try:
        win32api.GetAsyncKeyState(VK_F8)
        c.aim(t.REF_W / 2, 250)
        c.select_weapon()
        while time.time() - t0 < seconds:
            n += 1
            now = time.time()
            if win32api.GetAsyncKeyState(VK_F8) & 0x8000:
                result = "F8 pressed"
                break
            if not dry and not t.is_foreground(hwnd):
                c.release()
                if not paused:
                    log("paused: Terraria is not in front")
                paused, prev = True, now
                c.pos = None
                time.sleep(0.2)
                continue
            if paused:
                log("resumed")
                paused = False
            if c.user_moved():
                log("cursor", win32api.GetCursorPos(), "expected", c.pos)
                result = "user moved the mouse"
                break

            rare = text_state(t.grab(hwnd, t.LINES["rare"]))
            if rare != "dim":
                c.release()
                lit = lit + 1 if rare == "lit" else 0
                if lit >= 3:
                    result = "RARE CREATURE"
                    break
                prev = now
                continue
            lit = 0

            if n % 12 == 0:
                if not heart_full(hwnd, 4):
                    result = "health very low"
                    break
                if not heart_full(hwnd, 13) and now - last_heal > 20:
                    log("healing")
                    c.release()
                    c.key("H")
                    last_heal = now

            # Never click unless the Zenith is visibly selected: the same click
            # with the Shellphone would teleport the player home.
            if not dry and not weapon_selected(hwnd):
                c.release()
                if now - last_select > 0.6:
                    c.select_weapon()
                    last_select = now
                prev = now
                continue

            # Attack only when something is there, in short bursts around us.
            if text_state(t.grab(hwnd, t.LINES["enemies"])) == "lit" and (now % 1.6) < 1.0:
                ang = now * 4.0
                c.aim(t.REF_W / 2 + 230 * math.cos(ang), 400 + 190 * math.sin(ang))
                c.press()
                attack_s += now - prev
            else:
                c.release()
            prev = now
    finally:
        c.release()
        c.key(SAFE_SLOT)
    log("STOP:", result, f"| loops={n} attack={attack_s:.1f}s")
    if result == "RARE CREATURE":
        tell("Found something rare! Sword down, chasing its green light so it spots us.")
        result += " " + chase(c)
        log("CHASE:", result)
    else:
        snapshot(hwnd, "last.png")
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=float, default=90)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--climb", type=float, default=0, help="seconds to fly up first")
    args = ap.parse_args()
    window = t.find_terraria()
    if not window:
        raise SystemExit("Terraria window not found")
    if args.selftest:
        raise SystemExit(0 if selftest(window) else 1)
    tell("Up in space now, clearing Harpies and waiting for a Martian Probe.")
    windows.bring_to_front(window)
    if args.climb:
        win32api.keybd_event(ord("W"), 0, 0, 0)
        time.sleep(args.climb)
        win32api.keybd_event(ord("W"), 0, 2, 0)
    why = hunt(window, args.seconds, args.dry)
    if t.is_foreground(window):              # leave it alone if the player is doing something else
        windows.park()
    tell({"RARE CREATURE INVADING": "It worked! Next stop: town.",
          "RARE CREATURE it left": "It flew off without noticing us. Looking for another.",
          "time limit": "No probe yet this round.",
          "user moved the mouse": "The mouse moved, so I let go and froze the game."}.get(why, f"Stopped: {why}."))
