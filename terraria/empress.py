"""The Empress of Light: find her butterfly over the Hallow, then dodge, record and fight her.

    empress.py butterfly SECONDS     patrol and clear enemies; sword down and game frozen once a rare creature shows
    empress.py fight STUDY TOTAL     dodge without attacking for STUDY seconds, then attack; stop after TOTAL

The fight is recorded in log/empress_TIME/ (small pictures named by the millisecond, and moves.csv), so her
attacks can be studied afterwards. Built for this world: the Hallow lies 3000 to 3450 feet west.
"""
import csv, math, os, subprocess, sys, time
import win32api
from PIL import Image
import autoplay as a, collect, copilot as c, position, probe_hunter as p, terra_io as t, windows

WEST, EAST = 3450, 3000                    # feet west of the centre
LOW, HIGH = 385, 470                       # the ground is at about 355
h = a.h


def film(folder, begun):
    """Runs as its own process, because filming inside the fight loop halved its speed."""
    while True:
        start = time.time()
        picture = t.grab(h, (0, 0, t.REF_W, t.REF_H))[::2, ::2]
        Image.fromarray(picture).save(os.path.join(folder, f"{int((start - begun) * 1000):06d}.jpg"), quality=80)
        time.sleep(max(0, .1 - (time.time() - start)))


class Glance(c.View):
    """The top right corner in one grab: hearts, the information lines and the position together."""
    RH = 385

    def __init__(self):
        self.hwnd = h
        self.right = t.grab(h, (self.RX, self.RY, self.RX + self.RW, self.RY + self.RH)).astype(int)

    def place(self):
        _, _, w, tall = t.client_rect(h)
        x0, y0, x1, y1 = position.BOX
        sx, sy, ox = w / t.REF_W, tall / t.REF_H, int(self.RX / t.REF_W * w)
        return position.numbers(self.right[int(y0 * sy):int(y1 * sy), int(x0 * sx) - ox:int(x1 * sx) - ox])


def sword_in_hand():
    a_ = t.grab(h, (16, 16, 54, 54)).astype(int)
    return ((a_[:, :, 0] > 190) & (a_[:, :, 1] > 160) & (a_[:, :, 2] < 110)).mean() > .25


class Flyer:
    """Holds direction keys, knows the position, and notices when the player takes over."""
    def __init__(self):
        self.hand, self.held = p.Controls(h, False), {}
        self.x = self.up = None

    def steer(self, keys):
        for k in "WASD":
            on = k in keys
            if self.held.get(k, False) != on:
                win32api.keybd_event(ord(k), win32api.MapVirtualKey(ord(k), 0), 0 if on else 2, 0)
                self.held[k] = on

    def look(self):
        v = Glance()
        x, up = v.place()
        if x is not None and (self.x is None or abs(x - self.x) < 60):
            self.x = x
        if up is not None and (self.up is None or abs(up - self.up) < 40):
            self.up = up
        if not t.is_foreground(h):
            raise a.Over("another window came in front")
        if self.hand.user_moved():
            raise a.Over("the player took over")
        return v

    def fence(self, keys):
        """Turn back at the edges of the arena."""
        if self.x is not None:
            if self.x > WEST:
                keys = keys.replace("A", "").replace("D", "") + "D"
            elif self.x < EAST:
                keys = keys.replace("A", "").replace("D", "") + "A"
        if self.up is not None:
            if self.up < LOW:
                keys = keys.replace("S", "").replace("W", "") + "W"
            elif self.up > HIGH:
                keys = keys.replace("S", "").replace("W", "") + "S"
        return keys

    def let_go(self):
        self.hand.release()
        self.steer("")


def flee():
    """Shellphone home. She gives up when we are that far away."""
    a.key("1")
    hand = p.Controls(h, False)
    hand.aim(728, 420); hand.press(); time.sleep(.12); hand.release()
    p.tell("Too dangerous, I teleported away.")


def butterfly(seconds):
    """Patrol low over the Hallow. Enemies are cleared, because they take the butterfly's place."""
    f, way, end = Flyer(), "A", time.time() + seconds
    odd, healed, picked = 0, 0, 0
    f.hand.aim(728, 480)
    try:
        while time.time() < end:
            v, now = f.look(), time.time()
            rare = v.line("rare")
            odd = odd + 1 if rare != "dim" else 0
            if odd:
                f.hand.release()                             # never swing while unsure
            if odd >= 4 and rare == "lit" or odd >= 25:
                f.let_go()
                p.tell("A rare creature is close! Sword down, freezing to look.")
                p.snapshot(h, "butterfly.png")
                return True
            hp = v.hearts()
            if hp < 13 and now - healed > 61:
                a.key("H"); healed = now
            if hp < 7:
                f.let_go(); flee()
                return False
            if f.x is not None:
                way = "D" if f.x > WEST - 10 else "A" if f.x < EAST + 10 else way
            lift = "" if f.up is None else "W" if f.up < 382 else "S" if f.up > 398 else ""
            f.steer(way + lift)
            if now - picked > .6:
                picked = now
                if not sword_in_hand():
                    f.hand.release(); f.hand.select_weapon()
            f.hand.aim(728 + 330 * math.cos(now * 4), 470 + 150 * math.sin(now * 6.3))
            if not odd and v.line("enemies") == "lit":
                f.hand.press()
            else:
                f.hand.release()
        return False
    finally:
        f.let_go()


def fight(study, total):
    folder = os.path.join(c.HERE, "log", time.strftime("empress_%m%d_%H%M%S"))
    begun = time.time()
    os.makedirs(folder)
    camera, f = subprocess.Popen([sys.executable, __file__, "film", folder, str(begun)]), Flyer()
    rows, healed, picked, attack = [], 0, 0, False
    f.hand.aim(728, 300)
    try:
        while (now := time.time()) - begun < total:
            v, s = f.look(), now - begun
            hp = v.hearts()
            if hp < 13 and now - healed > 61:
                f.hand.release(); a.key("H"); healed = now
            if hp < 9 and not attack:
                attack = True
                p.tell("She hits hard. Enough studying, fighting back now.")
            if hp < 5:
                f.let_go(); flee()
                return "fled"
            if s > study:
                attack = True
            turn = s * 2 * math.pi / 4.5                      # wide loops: never still, never reversing sharply
            keys = ("D" if math.cos(turn) > .3 else "A" if math.cos(turn) < -.3 else "")
            keys += ("W" if math.sin(turn) > .3 else "S" if math.sin(turn) < -.3 else "")
            keys = f.fence(keys)
            f.steer(keys)
            if attack:
                if now - picked > .6:
                    picked = now
                    if not sword_in_hand():
                        f.hand.release(); f.hand.select_weapon()
                f.hand.aim(728 + 330 * math.cos(now * 4), 400 + 230 * math.sin(now * 6.3))
                f.hand.press()
            rows.append((int(s * 1000), f.x, f.up, hp, keys, int(attack)))
        return "time is up"
    finally:
        f.let_go()
        camera.terminate()
        with open(os.path.join(folder, "moves.csv"), "w", newline="") as out:
            csv.writer(out).writerows([("ms", "west", "height", "hearts", "keys", "attack")] + rows)
        print(folder, len(rows), "steps,", len(os.listdir(folder)) - 1, "pictures", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "film":
        film(sys.argv[2], float(sys.argv[3]))
    a.front()
    try:
        if sys.argv[1] == "butterfly":
            print("found" if butterfly(float(sys.argv[2])) else "nothing")
        else:
            print(fight(float(sys.argv[2]), float(sys.argv[3])))
    except a.Over as e:
        print("OVER", e)
    finally:
        if t.is_foreground(h):
            windows.park()
