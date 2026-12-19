"""trek.py west|east MINUTES: walk one way, plainly, to find a big cave (the player, 20 Dec: "keep walking towards either end
until you find a very big cave. Then just go inside and start exploring. Instead of just fidgeting").

The sword is in hand once and stays there. The walk key is held; when the view stops sliding I jump (a full jump), and a wall
three jumps cannot pass ends the walk: it comes to me, nothing is dug. A fall of more than 8 tiles ends the walk too (I may be in
a hole or a cave: I look). While sentinel.py fights (sentinel.flag) my keys are up. Ends at trek.stop, at the time, or when the
game is not in front (the player has it). Counts every key change, so the noise can be measured."""
import os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE); sys.path.insert(0, UP)
import gamepad, terra_io as t

A, D, SPACE, ONE = 0x41, 0x44, 0x20, 0x31
FLAG, STOP = os.path.join(UP, "sentinel.flag"), os.path.join(HERE, "trek.stop")
BAND = (180, 150, 1276, 560)                       # the world round me, under the bar and the minimap
TILE = 4.0                                         # one tile (16 screen pixels) in the frame, which keeps every 4th pixel


def frame():
    g = t.grab(gamepad.hwnd(), BAND).astype(np.float32).mean(2)
    return g[::4, ::4]


def slide(a, b, m=10):
    """How far the world moved between two frames, in frame pixels (dx, dy): the best match of b shifted against a."""
    best = (1e18, 0, 0); h, w = a.shape
    for dy in range(-m, m + 1):
        for dx in range(-m, m + 1):
            p = a[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)]
            q = b[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
            e = np.abs(p - q).mean()
            if e < best[0]: best = (e, dx, dy)
    return best[1], best[2]


def main(side, minutes):
    go = A if side == "west" else D; end = time.time() + minutes * 60; changes = 0; fell = 0.0; jumps = 0
    if os.path.exists(STOP): os.remove(STOP)
    gamepad.front(); time.sleep(.3)
    import day; h = day.Hands(); h.slot(1); h.c.aim(day.ME[0], day.ME[1] - 60); changes += 2   # the sword, once, by a click on its slot (key 1 lit slot 10)
    held = False; last = frame(); still = 0.0; t0 = time.time(); walked = 0.0; looked = 0.0
    class Eye:
        def crop(self, _, box): return t.grab(gamepad.hwnd(), box)
    eye = Eye()
    try:
        while time.time() < end and not os.path.exists(STOP):
            if not gamepad.playing(): print("the player has the game: I let go"); break
            if os.path.exists(FLAG):                               # the sentinel fights: my keys up
                if held: gamepad.key(go, False); held = False; changes += 1
                time.sleep(.1); last = frame(); continue
            if time.time() - looked > 1:                            # life once a second (death 68: I walked on at 3 %)
                looked = time.time(); L = day.life(eye)
                if L is not None and L < .4:
                    print(f"life {L:.0%}: I stop and think"); break
            if not held: gamepad.key(go, True); held = True; changes += 1
            time.sleep(.1); now = frame(); dx, dy = slide(last, now); last = now
            walked += abs(dx) / TILE
            if dy > 1 and dy > 1.5 * abs(dx): fell += dy / TILE      # the world slides up faster than any slope I walk (b is a moved up) = I fall
            else: fell = 0.0
            if fell > 8:
                print(f"fell {fell:.0f} tiles: a hole or a cave, I look"); break
            still = still + .1 if abs(dx) < 1 else 0.0
            if still > .3:
                if jumps >= 3:
                    print("a wall three jumps cannot pass: I stop and think (no digging)"); break
                gamepad.key(SPACE, True); time.sleep(.45); gamepad.key(SPACE, False); changes += 2; jumps += 1; still = 0.0
            elif abs(dx) >= 1:
                jumps = 0
    finally:
        if held: gamepad.key(go, False); changes += 1
        gamepad.key(SPACE, False)
        m = (time.time() - t0) / 60
        print(f"trek {side}: {time.time() - t0:.0f} s, about {walked:.0f} tiles, key changes {changes} ({changes / max(m, .01):.0f} a minute)")


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 3)
