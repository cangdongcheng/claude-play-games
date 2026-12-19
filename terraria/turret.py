"""Stand still and shoot whatever moves:  turret.py [seconds] [sword] [low]     weapon.txt says which slot shoots; a sword in slot 1

Two pictures a moment apart show what moves. The biggest moving thing near enough is the target: far away the bow,
within arm's reach shurikens, or with the word "sword" the sword. My own fire arrows are orange and left out. Stops when the hearts get low.
Value judgement: what keeps wiggling at one place (sunflowers, torches: they once cost me ten shurikens) gets boring and
is worth nothing; a far thing is worth an arrow only when it was seen in two looks running.
"""
import sys, time
import numpy as np
import win32api
from PIL import Image
import gamepad, bars, probe_hunter as p, terra_io as t
from little_hands import busy, foe_side, lit, red, slot

LOW = "low" in sys.argv                                # standing high: the targets are below me
BOX = (428, 250, 1028, 660) if LOW else (428, 130, 1028, 440)     # what I watch; I stand at 728, 409
CELL = 10                                             # one square of the search, in reference pixels
end = time.time() + (float(sys.argv[1]) if len(sys.argv) > 1 else 30)
FAR = int(open("weapon.txt").read())                  # slot of the weapon that has ammunition now: the planner writes it
NEAR = 1 if "sword" in sys.argv else FAR
busy(); time.sleep(.4); hand = p.Controls(gamepad.hwnd(), False)
shots = 0; now = red(); side = 1; bored = None; last = (0, 0, 0); looks = 0


def take(n):
    """Change the slot with the button let go: held down, it used every item on the way (two potions and a stone)."""
    if lit() != n:
        hand.release(); time.sleep(.12); slot(n)


def look():
    g = t.grab(gamepad.hwnd(), BOX).astype(int)
    return g, (g[:, :, 0] > 190) & (g[:, :, 1] > 90) & (g[:, :, 2] < 110)


def target():
    """Place of the biggest moving thing that is not boring, or None."""
    global bored, last, looks
    one, fire1 = look(); time.sleep(.06); two, fire2 = look()
    move = (np.abs(one - two).sum(2) > 38) & ~fire1 & ~fire2
    k = CELL * move.shape[1] / (BOX[2] - BOX[0]); rows, cols = int(move.shape[0] / k), int(move.shape[1] / k)
    many = np.array(Image.fromarray((move * 255).astype(np.uint8)).resize((cols, rows), Image.BOX)).astype(float)
    s = np.pad(many, 1); s = sum(s[1 + y:rows + 1 + y, 1 + x:cols + 1 + x] for y in (-1, 0, 1) for x in (-1, 0, 1))
    x, y = np.meshgrid(BOX[0] + CELL * (np.arange(cols) + .5), BOX[1] + CELL * (np.arange(rows) + .5))
    far = np.hypot(x - 728, y - 405)
    s[((np.abs(x - 728) < 24) & (np.abs(y - 405) < 34)) | ((y > 432) & (not LOW))] = 0          # me and the ground
    worth = s if bored is None else s - 2.5 * bored
    bored = s * .5 if bored is None else bored * .97 + s * .03 * (1 + 4 * (s > 60))
    i = np.unravel_index(np.argmax(worth), s.shape); was, last = last, (x[i], y[i], time.time())
    looks += 1                                            # the first second only watches: what wiggles here anyway?
    if worth[i] < 90 or (looks < 8 and far[i] > 60) or (far[i] > 70 and np.hypot(x[i] - was[0], y[i] - was[1]) > 90):
        return None
    dt = last[2] - was[2]; fly = far[i] / 900 + .1        # an arrow needs that long: aim where the target will be then
    lead = [max(-40, min(40, (last[n] - was[n]) / dt * fly)) if dt < .6 and far[i] > 130 else 0 for n in (0, 1)]
    return x[i] + lead[0], y[i] + lead[1], far[i], worth[i]


vain = 0; tried = 0.0                                 # arrows since the last health bar; 17 Dec: 122 arrows at birds painted on the sky
seen = []
why = []                                              # what each arrow was for; printed at the end
spots = []                                            # [x, y, shots there]: 17 Dec, 87 arrows at something behind a block


def furniture(x, y):
    """True when seven arrows at this very spot changed nothing. I stand still, so a spot on the screen is a spot in the world."""
    for spot in spots:
        if abs(spot[0] - x) < 22 and abs(spot[1] - y) < 22:
            spot[2] += 1; return spot[2] > 7
    spots.append([x, y, 1]); return False


def press(vk, down):
    win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), 0 if down else 2, 0)


def dance():
    """Death 18: I stood still between a skeleton and a slime and swung on the spot. Who jumps away is bitten once."""
    global side, now, shots
    until = time.time() + 1.6; take(FAR)
    while time.time() < until and not hand.user_moved() and t.is_foreground(gamepad.hwnd()):
        side = foe_side() or side; away = 0x41 if side > 0 else 0x44
        hand.aim(728 + 90 * side, 415); hand.press()
        press(away, True); press(0x20, True)
        try:
            for _ in range(5):
                time.sleep(.1); hurt = bars.look()    # in the air: aim at its health bar
                if hurt:
                    hand.aim(*hurt[0])
        finally:
            press(0x20, False); press(away, False)
        shots += 2; bitten = red() < now - 20; now = red()
        if bitten:
            until = time.time() + 1.6
            if now < 260:
                break
            side = -side if foe_side() == 0 else side
    hand.release()


try:
    while time.time() < end:
        if not t.is_foreground(gamepad.hwnd()) or hand.user_moved():
            print("not in front, or the mouse was moved"); break
        was, now = now, red()
        if now < 260:
            print("low health"); break
        seen, before = [q for q in bars.look() if LOW or q[1] < 432], seen     # my star arrows light up the earth in red and green, like bars
        hurt = [q for q in seen if any(np.hypot(q[0] - b[0], q[1] - b[1]) < 45 for b in before)
                and not furniture(*q[:2])]   # a health bar, seen twice, is the surest sign of a monster
        if hurt and np.hypot(hurt[0][0] - 728, hurt[0][1] - 409) < 330:
            x, y = hurt[0]; far = np.hypot(x - 728, y - 409); take(FAR); vain = 0; why.append(f'bar {x:.0f},{y:.0f}')
            hand.aim(x, y - (far / 100) ** 2 * 3); hand.press(); time.sleep(.2); shots += 1; continue
        if now < was - 20:                            # bitten: dance! jump away from the biter and shoot back in the air
            dance(); continue
        q = target()
        if not q:
            hand.release(); continue
        x, y, far, size = q
        if far > 30 and (furniture(x, y) or vain > 8 and time.time() < tried + 2.5):
            hand.release(); continue
        vain += far > 30; tried = time.time(); why.append(f'moves {x:.0f},{y:.0f}')
        if far < 70:
            take(NEAR); hand.aim(x, y) if NEAR == FAR else hand.aim(728 + (45 if x > 728 else -45), y); hand.press(); time.sleep(.3)
        else:
            take(FAR); hand.aim(x, y - (far / 100) ** 2 * 3); hand.press(); time.sleep(.22); shots += 1
finally:
    hand.release(); print("aimed at:", "; ".join(why[-12:])) if why else None; print(f"{shots} shots, hearts {now}")
