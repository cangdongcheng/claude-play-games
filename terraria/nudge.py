"""Walk exactly that far:  nudge.py TILES      (+1.3 right, -0.8 left; up to about six tiles, on flat ground)

Looks at the ground after every little push instead of guessing seconds. Why: at the rope (death 28) and under the shaft on
17 Dec I needed ten tries with "D0.2 ... D0.3" while the chat wrote "stuck". Prints how far I really went.
"""
import sys, time
import autoplay as a, little_hands as l, probe_hunter as p, terra_io as t
from go import TILE, ground, key, slide

if __name__ == "__main__":
    want = float(sys.argv[1]) * TILE; l.busy(); a.front(); time.sleep(.1); hand = p.Controls(a.h, False)
    last = ground()[0]; x = y = 0; end = time.time() + 6
    def look():
        global last, x, y
        new = ground()[0]; dx, dy = slide(last, new); last = new; x += dx; y += dy
    while abs(want - x) > 2 and time.time() < end and abs(y) < 14 and t.is_foreground(a.h) and not hand.user_moved():
        rest = want - x; vk = ord("D" if rest > 0 else "A"); key(vk, True)
        if abs(rest) > 40:                                 # far: keep running, stop early enough to slide in
            while abs(want - x) > 30 and time.time() < end and (want - x) * rest > 0:
                look()
        else:
            time.sleep(.05 + min(.16, abs(rest) / 160))
        key(vk, False); time.sleep(.17); look()
    print(f"wanted {want / TILE:.1f}, went {x / TILE:.1f} tiles ({y / TILE:.1f} down)")
