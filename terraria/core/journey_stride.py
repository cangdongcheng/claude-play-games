"""Short, supervised surface runs with Journey wings. Invoke via live.py."""
import argparse
import time
from pathlib import Path
import numpy as np


def shift(old, new):
    # Track world texture below the player, excluding the moving sprite.
    a,b = [f[96:216,12:268].astype(float) for f in (old,new)]
    if a.std() < 5:
        return None
    cross = np.fft.rfft2(a) * np.fft.rfft2(b).conj()
    corr = np.fft.irfft2(cross / (abs(cross)+1e-6), s=a.shape, axes=(0,1))
    y,x = np.unravel_index(corr.argmax(),corr.shape)
    return float((int(x)+128)%256-128)/8 if corr[y,x] > .10 else None


def wide_water(strip):
    """A long blue band ahead on the 1080p Journey minimap. May also be a lake."""
    r,g,b = strip.astype(np.int16).transpose(2,0,1)
    wet = (r < 45) & (b > 65) & (b > 2*g)
    return bool(((wet.sum(axis=1) >= 76) & wet[:, :20].any(axis=1)).sum() >= 3)


def run(args, runs):
    import gamepad as gp
    import bodies
    import win32api
    from PIL import Image
    p = argparse.ArgumentParser()
    p.add_argument("way", choices=["east", "west", "up"])
    p.add_argument("seconds", type=int, choices=range(1, 61))
    p.add_argument("--hold", type=float, default=1.15)
    p.add_argument("--rest", type=float, default=.32)
    p.add_argument("--runup", type=float, default=0)
    o = p.parse_args(args)
    if not (.2 <= o.hold <= 3 and .15 <= o.rest <= 2 and 0 <= o.runup <= o.seconds):
        p.error("invalid wing timing")
    keys = bodies.bindings()
    move = keys["Right" if o.way == "east" else "Left"]
    jump = keys["Jump"]
    if o.way == "up" and o.seconds > 5:
        p.error("upward mining is limited to five seconds")
    gp.front()
    hwnd = gp.hwnd()
    cursor = win32api.GetCursorPos()
    if not gp.playing() or gp.t.client_rect(hwnd)[2:] != (1920,1080):
        raise RuntimeError("need foreground 1920x1080 game")
    if o.way == "up":
        # The current item acts at the pointer. Keep it out of menus and hotbar.
        left, top, _, _ = gp.t.client_rect(hwnd)
        if not (640 <= cursor[0]-left <= 1280 and 100 <= cursor[1]-top <= 980):
            p.error("aim at terrain near the player first")
    held = gp.Held()
    start = last = progress = time.monotonic()
    old = None
    dt = []
    distance = 0
    reason = "time"
    slow = valid = 0
    try:
        while time.monotonic() - start < o.seconds:
            t = time.monotonic()
            if not gp.playing() or cursor != win32api.GetCursorPos():
                reason = "focus or mouse"
                break
            if o.way == "east" and wide_water(gp.t.grab(hwnd,(1327,153,1406,187))):
                reason = "wide water ahead"
                break
            a = gp.t.grab(hwnd, (515,305,941,640))
            frame = a[::2,::2,1].copy()
            if old is not None:
                dx = shift(old, frame)
                if dx is not None:
                    valid += 1
                    distance += dx
                    if dx * (1 if o.way == "east" else -1) >= .35:
                        progress = t
                dt.append(t-last)
                slow = slow+1 if t-last > .30 else 0
            if slow >= 5 or t-last > .6 or t-progress > 5:
                reason = "slow" if slow or t-last > .6 else "no measured progress"
                break
            old, last = frame, t
            if not gp.playing():
                reason = "focus"
                break
            fly = t-start >= o.runup and (t-start-o.runup) % (o.hold+o.rest) < o.hold
            if o.way == "up":
                held.hold([jump,"mouse"] if fly else ["mouse"])
            else:
                held.hold([move,jump] if fly else [move])
            time.sleep(max(0,.1-(time.monotonic()-t)))
    finally:
        try:
            held.free()
        finally:
            gp._release_all()
        elapsed = time.monotonic()-start
        name = time.strftime("%Y%m%d_%H%M%S_stride.jpg")
        print(name, reason, round(elapsed,2), round(distance,1), valid, len(dt),
              "median,p95,max ms", np.round(np.percentile(dt or [0],[50,95,100])*1000))
        if gp.playing():
            Image.fromarray(gp.t.grab(hwnd,(0,0,1456,819))).resize((960,540)).save(Path(runs)/name, quality=90)
