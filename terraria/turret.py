"""Stand still and shoot whatever moves:  turret.py [seconds] [sword]     needs a bow in slot 4, shurikens in slot 3, a sword in slot 1

Two pictures a moment apart show what moves. The biggest moving thing near enough is the target: far away the bow,
within arm's reach shurikens, or with the word "sword" the sword. My own fire arrows are orange and left out. Stops when the hearts get low.
"""
import sys, time
import numpy as np
from PIL import Image
import autoplay as a, probe_hunter as p, terra_io as t
from little_hands import busy, foe_side, lit, red, slot

BOX = (428, 130, 1028, 440)                           # what I watch; I stand at 728, 409
CELL = 10                                             # one square of the search, in reference pixels
end = time.time() + (float(sys.argv[1]) if len(sys.argv) > 1 else 30)
NEAR = 1 if "sword" in sys.argv else 3                # the wooden sword does 1 to 4 damage, a shuriken 10 and flies fast
busy(); time.sleep(.4); hand = p.Controls(a.h, False)
shots = 0; now = red(); side = 1


def take(n):
    """Change the slot with the button let go: held down, it used every item on the way (two potions and a stone)."""
    if lit() != n:
        hand.release(); time.sleep(.12); slot(n)


def look():
    g = t.grab(a.h, BOX).astype(int)
    return g, (g[:, :, 0] > 190) & (g[:, :, 1] > 90) & (g[:, :, 2] < 110)


def target():
    """Place of the biggest moving thing, or None."""
    one, fire1 = look(); time.sleep(.06); two, fire2 = look()
    move = (np.abs(one - two).sum(2) > 38) & ~fire1 & ~fire2
    k = CELL * move.shape[1] / (BOX[2] - BOX[0]); rows, cols = int(move.shape[0] / k), int(move.shape[1] / k)
    many = np.array(Image.fromarray((move * 255).astype(np.uint8)).resize((cols, rows), Image.BOX)).astype(float)
    s = np.pad(many, 1); s = sum(s[1 + y:rows + 1 + y, 1 + x:cols + 1 + x] for y in (-1, 0, 1) for x in (-1, 0, 1))
    x, y = np.meshgrid(BOX[0] + CELL * (np.arange(cols) + .5), BOX[1] + CELL * (np.arange(rows) + .5))
    far = np.hypot(x - 728, y - 405)
    s[(far < 34) | ((y > 385) & (far < 60)) | (y > 432)] = 0          # me, my weapon, the grass
    i = np.unravel_index(np.argmax(s), s.shape)
    return (x[i], y[i], far[i], s[i]) if s[i] > 90 else None


try:
    while time.time() < end:
        if not t.is_foreground(a.h) or hand.user_moved():
            print("not in front, or the mouse was moved"); break
        was, now = now, red()
        if now < 260:
            print("low health"); break
        if now < was - 20:                            # bitten: the sword, to the side where it moves, until it stops
            take(NEAR); hand.press(); until = time.time() + 1.6
            while time.time() < until and not hand.user_moved():
                side = foe_side() or -side; hand.aim(728 + 45 * side, 398); time.sleep(.3)
                if red() < now - 20:
                    now = red(); until = time.time() + 1.6
            hand.release(); continue
        q = target()
        if not q:
            hand.release(); continue
        x, y, far, size = q
        if far < 70:
            take(NEAR); hand.aim(728 + (45 if x > 728 else -45), y); hand.press(); time.sleep(.3)
        else:
            take(4); hand.aim(x, y - (far / 100) ** 2 * 3); hand.press(); time.sleep(.22); shots += 1
finally:
    hand.release(); print(f"{shots} shots, hearts {now}")
