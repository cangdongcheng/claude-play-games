"""Walk exactly that far:  nudge.py TILES      (+1.3 right, -0.8 left; up to about twelve tiles, on flat ground)

Looks at the ground after every little push instead of guessing seconds. Why: at the rope (death 28) and under the shaft on
17 Dec I needed ten tries with "D0.2 ... D0.3" while the chat wrote "stuck". Prints how far I really went.
In little.py it is the word N1.3, so tricks.txt can use it too.
"""
import sys, time
import gamepad, little_hands as l, probe_hunter as p, terra_io as t
from go import TILE, ground, key, slide


def nudge(tiles, hand):
    want = tiles * TILE; last = ground()[0]; x = y = 0; end = time.time() + 6

    def look():
        nonlocal last, x, y
        new = ground()[0]; dx, dy = slide(last, new); last = new; x += dx; y += dy

    while abs(want - x) > 2 and time.time() < end and abs(y) < 14 and t.is_foreground(gamepad.hwnd()) and not hand.user_moved():
        rest = want - x; vk = ord("D" if rest > 0 else "A"); key(vk, True)
        try:
            if abs(rest) > 40:                             # far: keep running, stop early enough to slide in
                while abs(want - x) > 30 and time.time() < end and (want - x) * rest > 0:
                    look()
            else:
                time.sleep(.05 + min(.16, abs(rest) / 160))
        finally:
            key(vk, False)
        time.sleep(.17); look()
    return x / TILE, y / TILE


if __name__ == "__main__":
    l.busy(); gamepad.front(); time.sleep(.1)
    print("wanted %.1f, went %.1f tiles (%.1f down)" % (float(sys.argv[1]), *nudge(float(sys.argv[1]), p.Controls(gamepad.hwnd(), False))))
