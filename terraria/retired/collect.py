"""Pick up everything in the arena: fly along the ground and each platform, end to end.

Items are only picked up within a few tiles, so hovering in the middle leaves the rest lying there.
Positions are in feet, from position.py, and belong to this world's arena.

Usage: collect.py [town]     (the game in front, the co-pilot paused)
"""
import os
import sys
import time
import win32api
import position, probe_hunter as p, terra_io as t

WEST, EAST = 300, 60                     # ends of the sweep, feet west of the centre
LEGS = (                                 # (height to fly at, where to); None is the ground, or straight up
    (None, EAST), (None, WEST),
    (290, None), (290, EAST),
    (304, None), (304, WEST),
    (337, 225), (304, 258), (337, 225),                                            # the left staircase and back
    (337, 238), (320, None), (320, 185), (337, None),                              # under the tower at 213
    (337, 148), (328, 139), (319, 130), (310, 121), (301, 112), (292, 103), (None, 70),
)                                                                                  # ...down the right staircase


class Pilot:
    """Flies by the numbers, so it only moves while the numbers are fresh, and gives up outside the arena."""
    def __init__(self, hwnd, area=(EAST - 45, WEST + 110), east=False, heights=(235, 380)):
        (self.low, self.high), self.heights = area, heights
        self.out, self.back = ("D", "A") if east else ("A", "D")     # away from the centre, towards it
        self.h, self.c, self.held = hwnd, p.Controls(hwnd, False), {}
        self.x = self.up = None
        self.seen = {"x": 0, "up": 0}                 # when each was last read
        self.odd = {"x": [], "up": []}                # readings that did not fit, in a row
        self.moved, self.mark, self.hop = time.time(), None, 0
        self.dodge = "S"                              # which way to slip past something: alternates
        self.late, self.trace, self.noted, self.why = [], [], 0, ""

    def steer(self, keys):
        for k in "WASD":
            if self.held.get(k, False) != (k in keys):
                win32api.keybd_event(ord(k), 0, 0 if k in keys else 2, 0)
                self.held[k] = k in keys

    def take(self, name, new):
        """Accept a reading near the last one. A jump, or the very first, needs three that agree."""
        old, odd = getattr(self, name), self.odd[name]
        if new is None:
            return
        if old is None or abs(new - old) > 25:
            odd.append(new)
            if len(odd) < 3 or max(odd[-3:]) - min(odd[-3:]) > 12:
                return
        odd.clear()
        setattr(self, name, new); self.seen[name] = time.time()

    def look(self):
        """Update the position. False when the sweep must end."""
        x, up = position.read(self.h)
        self.take("x", x); self.take("up", up)
        now = time.time()
        if now - self.noted > .25:
            self.noted = now; self.trace.append((time.strftime("%H:%M:%S"), self.x, self.up, "read", x, up))
        if not t.is_foreground(self.h) or self.c.user_moved():
            self.why = "the player took over"
        elif not p.heart_full(self.h, 14):
            self.why = "health is getting low"
        elif self.x is not None and not self.low < self.x < self.high:
            self.why = f"outside the arena, at {self.x} W"
        elif self.up is not None and not self.heights[0] < self.up < self.heights[1]:
            self.why = f"outside the arena, at height {self.up}"
        if self.why:
            return False
        if self.x is not None and (self.mark is None or abs(self.x - self.mark) > 2):
            self.mark, self.moved = self.x, now
        return True

    def blind(self):
        return time.time() - min(self.seen.values())

    def go(self, x, up=None, seconds=12):
        """Fly to x. Without a height, hug the ground and hop over steps."""
        begun = self.moved = time.time()
        end = begun + seconds
        while time.time() < end:
            if not self.look():
                return False
            if self.blind() > .7:                # no fresh position: hold still
                self.steer("")
                if time.time() - max(begun, *self.seen.values()) > 6:
                    self.why = "I cannot read the position"
                    return False
                time.sleep(.03); continue
            side = "" if abs(self.x - x) < 8 else (self.out if self.x < x else self.back)
            level = up is None or abs(self.up - up) < 4
            if not side and level:
                return True
            now = time.time()
            if side and now - self.moved > .5:
                self.hop, self.moved = now + .35, now
                self.dodge = "S" if up is not None and self.dodge == "W" else "W"     # on the ground only up helps
            if side and now < self.hop:
                lift = self.dodge
            elif up is None:
                lift = "S"
            else:
                lift = "" if level else ("W" if self.up < up else "S")
            self.steer(side + lift)
            time.sleep(.01)
        self.late.append(f"to {x:.0f} W, height {up}: stopped at {self.x} W, {self.up}")
        return True                      # took too long: carry on with the next leg


TOWN_LEGS = ((None, 330), (None, 75))           # east of the town pylon, for fights that strayed there


def sweep(hwnd, town=False):
    """True when every stretch was flown. Otherwise the caller should go home."""
    a, legs = (Pilot(hwnd, (40, 370), True), TOWN_LEGS) if town else (Pilot(hwnd), LEGS)
    try:
        while a.look() and a.blind() > .7 and len(a.trace) < 30:     # up to 8 s to find out where we are
            time.sleep(.05)
        if a.why or a.blind() > .7:
            a.why = a.why or "I cannot read the position"
            return False
        for level, x in legs:
            if not a.go(a.x if x is None else x, level, 3 if x is None else 12):
                return False
        return True
    finally:
        a.steer("")
        with open(os.path.join(p.HERE, "collect.log"), "w", encoding="utf-8") as f:     # where it really went
            f.write("\n".join([a.why] + a.late + [" ".join(map(str, row)) for row in a.trace]))
        if a.why or a.late:
            p.tell("Loot sweep: " + (a.why or f"gave up on {len(a.late)} of {len(legs)} stretches, first {a.late[0]}"))


if __name__ == "__main__":
    start = time.time()
    print("swept" if sweep(t.find_terraria(), "town" in sys.argv) else "cut short", f"{time.time() - start:.0f}s")
