"""Pick up everything in the arena: fly along the ground and each platform, end to end.

Items are only picked up within a few tiles, so hovering in the middle leaves the rest lying there.
Positions are in feet, from position.py, and belong to this world's arena.

Usage: collect.py            (the game in front, the co-pilot paused)
"""
import time
import win32api
import position, probe_hunter as p, terra_io as t

WEST, EAST = 300, 60                     # ends of the sweep, feet west of the centre
LEGS = (                                 # (height to fly at, where to); None is the ground, or straight up
    (None, EAST), (None, WEST),
    (290, None), (290, EAST),
    (304, None), (304, WEST),
    (337, None), (337, 238), (320, None), (320, 185), (337, None), (337, EAST),   # under the tower at 213
)


class Pilot:
    def __init__(self, hwnd):
        self.h, self.c, self.held = hwnd, p.Controls(hwnd, False), {}
        self.x = self.up = None
        self.moved, self.mark, self.hop = time.time(), None, 0

    def steer(self, keys):
        for k in "WASD":
            if self.held.get(k, False) != (k in keys):
                win32api.keybd_event(ord(k), 0, 0 if k in keys else 2, 0)
                self.held[k] = k in keys

    def look(self):
        """Update the position. False when the sweep must end."""
        if not t.is_foreground(self.h) or self.c.user_moved() or not p.heart_full(self.h, 10):
            return False
        x, up = position.read(self.h)
        ok = lambda new, old: new is not None and (old is None or abs(new - old) < 90)   # drop misreadings
        self.x = x if ok(x, self.x) else self.x
        self.up = up if ok(up, self.up) else self.up
        if self.x is not None and (self.mark is None or abs(self.x - self.mark) > 2):
            self.mark, self.moved = self.x, time.time()
        return True

    def go(self, x, up=None, seconds=12):
        """Fly to x. Without a height, hug the ground and hop over steps."""
        end, self.moved = time.time() + seconds, time.time()
        while time.time() < end:
            if not self.look():
                return False
            if self.x is None or self.up is None:
                time.sleep(.03); continue
            side = "" if abs(self.x - x) < 8 else ("A" if self.x < x else "D")
            level = up is None or abs(self.up - up) < 4
            if not side and level:
                return True
            now = time.time()
            if side and now - self.moved > .5:
                self.hop, self.moved = now + .35, now
            if up is None:
                lift = "W" if now < self.hop else "S"
            else:
                lift = "" if level else ("W" if self.up < up else "S")
            self.steer(side + lift)
            time.sleep(.01)
        return True                      # took too long: carry on with the next leg


def sweep(hwnd):
    a = Pilot(hwnd)
    try:
        for level, x in LEGS:
            if not a.go(a.x if x is None else x, level, 3 if x is None else 12):
                return False
        return True
    finally:
        a.steer("")


if __name__ == "__main__":
    start = time.time()
    print("swept" if sweep(t.find_terraria()) else "cut short", f"{time.time() - start:.0f}s")
