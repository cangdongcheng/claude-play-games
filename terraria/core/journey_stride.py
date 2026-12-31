"""Short, supervised surface runs on foot. Invoke via live.py."""
import argparse
import json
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


def wide_water(strip, way="east"):
    """A long blue band ahead on the 1080p Journey minimap. May also be a lake."""
    if way == "west":
        strip = strip[:, ::-1]
    r,g,b = strip.astype(np.int16).transpose(2,0,1)
    wet = (r < 45) & (b > 65) & (b > 2*g)
    return bool(((wet.sum(axis=1) >= 76) & wet[:, :20].any(axis=1)).sum() >= 3)


def dirt_ahead(view, way):
    """Count continuous half tiles of dirt at foot height in the 1080p crop."""
    x = view.shape[1] // 2
    row = view[81:86, x:x+68] if way == "east" else view[81:86, x-68:x][:, ::-1]
    r,g,b = row.astype(float).reshape(5,17,4,3).mean(axis=(0,2)).T
    dirt = (r > g+9) & (g > b+4) & (r > 45)
    return int(np.logical_and.accumulate(dirt[1:]).sum())


def walk_action(stalled, dirt, behind=0, walk_only=False):
    if dirt < 12 and (dirt >= 2 or behind >= 8):
        return "edge"
    if stalled >= 2:
        return "blocked"
    return "jump" if not walk_only and .45 <= stalled < .95 else "walk"


class Footwork:
    """Distances are signed towards the goal. Only new ground counts as progress."""
    def __init__(self, target=None):
        self.target = target
        self.best = self.anchor = self.since = 0.
        self.retry = None
        self.turn = None
        self.settle = None

    def tick(self, now, pos, speed, front, rear, hop=False, walk_only=False, runup=0):
        if front < 12 and (front >= 2 or rear >= 8):
            return "edge"
        if self.target is not None:
            left = self.target - pos
            if left <= .4:
                return "target"
            # Allow one sample of latency and coasting after key release.
            if left <= .4 + max(0, speed)*.24:
                self.settle = now
                return "release"
            if self.settle is not None and now-self.settle < .22:
                return "release"
        if pos >= self.best + .375:
            self.best, self.since, self.retry = pos, now, None
        stalled = now-self.since
        if walk_only:
            return "blocked" if stalled >= 2 else "walk"
        if stalled < 1.15 and self.retry is None:
            if hop:
                return "jump" if now >= runup and (now-runup) % .85 < .52 else "walk"
            return walk_action(stalled, front, rear)
        if self.retry is None:
            self.retry, self.anchor = now, pos
            self.turn = None
        if self.turn is None:
            if 0 < rear < 6:
                return "blocked"
            if self.anchor-pos < .75 and now-self.retry < .33:
                return "back"
            self.turn = now
        age = now-self.turn
        if age < .14:
            return "release"
        if age < .32:
            return "lift"
        if age < .68:
            return "jump"
        return "walk" if age < 1.25 else "blocked"


def run(args, runs):
    import gamepad as gp
    import bodies
    import win32api
    from PIL import Image
    p = argparse.ArgumentParser()
    p.add_argument("way", choices=["east", "west", "up"])
    p.add_argument("seconds", type=float)
    p.add_argument("--hold", type=float, default=1.15, help="jump duration for upward mining only")
    p.add_argument("--rest", type=float, default=.32)
    p.add_argument("--runup", type=float, default=0)
    p.add_argument("--bridge", action="store_true", help="select dirt first and start on level ground")
    p.add_argument("--walk-only", action="store_true", help="stop at obstacles without pressing jump")
    p.add_argument("--hop", action="store_true", help="jump immediately and repeat on ground")
    p.add_argument("--dig", action="store_true", help="select pickaxe and aim horizontally with smart cursor")
    p.add_argument("--tiles", type=float, help="stop near this distance, measured from terrain motion")
    o = p.parse_args(args)
    if o.tiles is not None and (not 0 < o.tiles <= 1000 or o.way=="up" or o.bridge or o.dig):
        p.error("--tiles requires horizontal travel, 0 to 1000 tiles")
    if o.dig and (o.seconds > 15 or o.way=="up" or o.bridge or o.hop or o.walk_only): p.error("horizontal digging only, up to 15 seconds")
    if o.hop and (o.walk_only or o.bridge or o.way=="up"): p.error("hop needs horizontal travel")
    if o.walk_only and (o.bridge or o.way == "up"):
        p.error("walk only requires horizontal movement without building")
    if o.bridge and o.way == "up":
        p.error("bridge requires horizontal movement")
    if not .1 <= o.seconds <= 60:
        p.error("duration must be between 0.1 and 60 seconds")
    if not (.2 <= o.hold <= 3 and .15 <= o.rest <= 2 and 0 <= o.runup <= o.seconds):
        p.error("invalid jump timing")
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
    if o.way == "up" or o.dig:
        # The current item acts at the pointer. Keep it out of menus and hotbar.
        left, top, _, _ = gp.t.client_rect(hwnd)
        if not (640 <= cursor[0]-left <= 1280 and 100 <= cursor[1]-top <= 980):
            p.error("aim at terrain near the player first")
    # Player marker at x=1323 in the reference frame.
    band = (1240,153,1319,187) if o.way == "west" else (1327,153,1406,187)
    import record
    film = record.require_recording()
    held = gp.Held()
    wall_start = time.time()
    start = last = progress = time.monotonic()
    old = None
    dt = []
    distance = 0
    reason = "time"
    slow = valid = 0
    checked_cycle = -1
    foot = Footwork(o.tiles)
    reverse = keys["Left" if o.way == "east" else "Right"]
    sign = 1 if o.way == "east" else -1
    trace = []
    events = []
    dx = 0.
    try:
        while time.monotonic() - start < o.seconds:
            t = time.monotonic()
            if not record.recording_ok(film):
                reason = "recording lost"
                break
            if not gp.playing() or cursor != win32api.GetCursorPos():
                reason = "focus or mouse"
                break
            if o.way != "up" and wide_water(gp.t.grab(hwnd, band), o.way):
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
            speed = sign*(dx or 0)/max(.001,t-last)
            old, last = frame, t
            if not gp.playing():
                reason = "focus"
                break
            if o.bridge:
                # Sweep along the floor, then take a short step.
                phase = (t-start) % 1.9
                direction = 1 if o.way == "east" else -1
                cycle = int((t-start)/1.9)
                if phase < 1.1:
                    cursor = gp.point(728 + direction * min(60, 10 + int(phase/.2)*10), 432)
                    held.hold(["mouse"])
                elif phase < 1.3:
                    held.free()
                    cursor = gp.point(728, 380)
                elif phase < 1.7:
                    if checked_cycle != cycle:
                        if dirt_ahead(a[::2,::2], o.way) < 8:
                            reason = "unconfirmed dirt span"
                            break
                        checked_cycle = cycle
                    held.hold([move])
                else:
                    held.free()
            elif o.dig:
                held.hold([move, "mouse"])
            elif o.way == "up":
                jumping = t-start >= o.runup and (t-start-o.runup) % (o.hold+o.rest) < o.hold
                held.hold([jump,"mouse"] if jumping else ["mouse"])
            else:
                view = a[::2,::2]
                if dx is None and (o.tiles is not None or t-start-foot.since >= 1.15):
                    reason = "tracking lost"
                    break
                front = dirt_ahead(view, o.way)
                rear = dirt_ahead(view, "west" if sign == 1 else "east")
                action = foot.tick(t-start, sign*distance, speed, front, rear,
                                   o.hop, o.walk_only, o.runup)
                commands = {"release": [], "lift": [jump], "back": [reverse],
                            "walk": [move], "jump": [move,jump]}
                if action not in commands:
                    reason = action
                    break
                held.hold(commands[action])
            events.extend(held.log)
            held.log.clear()
            trace.append([round(time.monotonic()-start,4), distance, list(map(str,held.down))])
            time.sleep(max(0,.1-(time.monotonic()-t)))
    finally:
        try:
            held.free()
        finally:
            gp._release_all()
        elapsed = time.monotonic()-start
        name = time.strftime("%Y%m%d_%H%M%S_stride.jpg")
        Path(runs, name.replace(".jpg",".json")).write_text(json.dumps(
            dict(args=list(args), film=film, started=wall_start, elapsed=elapsed, reason=reason, samples=trace,
                 sent_events=events+held.log, event_columns=["unix_seconds","key","down"],
                 columns=["seconds","east_tiles","requested_keys"])))
        print(name, reason, round(elapsed,2), round(distance,1), valid, len(dt),
              "median,p95,max ms", np.round(np.percentile(dt or [0],[50,95,100])*1000))
        if gp.playing():
            Image.fromarray(gp.t.grab(hwnd,(0,0,1456,819))).resize((960,540)).save(Path(runs)/name, quality=90)
