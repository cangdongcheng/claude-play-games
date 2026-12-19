"""The Empress of Light: find her butterfly over the Hallow, then dodge, record and fight her.

    empress.py go                    travel to the Hallow
    empress.py butterfly SECONDS     patrol and clear enemies; sword down and game frozen once a rare creature shows
    empress.py move AS 0.6           fly left and down with the net in hand, then freeze and save butterfly.png
    empress.py net X Y               step towards the butterfly at X, Y on butterfly.png (1456 wide), net swinging
    empress.py duel TOTAL [summon]   fight with the radar; "summon" first releases the butterfly in slot 5 and cuts it
    empress.py fight STUDY TOTAL     the first, blind version: dodge without attacking for STUDY seconds, then attack; stop after TOTAL

The fight is recorded in log/empress_TIME/ (small pictures named by the millisecond, and moves.csv), so her
attacks can be studied afterwards. Built for this world: the Hallow lies 3000 to 3450 feet west.
"""
import csv, math, os, subprocess, sys, time
import win32api, win32con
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
        time.sleep(max(0, .2 - (time.time() - start)))


class Glance(c.View):
    """The top right corner in one grab: hearts, the information lines and the position together."""
    RH = 385

    def __init__(self):
        self.hwnd = h
        self.right = t.grab(h, (self.RX, self.RY, self.RX + self.RW, self.RY + self.RH)).astype(int)

    def rare_width(self):
        """How long the rare creature's name is: 'Rainbow Slime' may be attacked, 'Prismatic Lacewing' is longer."""
        text = self.r(t.LINES["rare"])
        cols = ((text.min(2) > 150) & (text.max(2) - text.min(2) < 40)).any(0).nonzero()[0]
        if not len(cols):
            return 0
        scale = 167 / text.shape[1]
        end = cols[0]
        for c_ in cols:                                      # a star behind the text once made "Mimic" look longer
            if (c_ - end) * scale > 14:
                break
            end = c_
        return (end - cols[0]) * scale

    def place(self):
        _, _, w, tall = t.client_rect(h)
        x0, y0, x1, y1 = position.BOX
        sx, sy, ox = w / t.REF_W, tall / t.REF_H, int(self.RX / t.REF_W * w)
        return position.numbers(self.right[int(y0 * sy):int(y1 * sy), int(x0 * sx) - ox:int(x1 * sx) - ox])


class Sight(Glance):
    """Everything a fight needs from a single grab, because each grab waits for the next screen refresh."""
    BOX = (900, 0, 1456, 590)

    def __init__(self):
        self.hwnd = h
        self.all = t.grab(h, self.BOX)
        self.right = self.part((self.RX, self.RY, self.RX + self.RW, self.RY + self.RH)).astype(int)

    def part(self, box):
        _, _, w, tall = t.client_rect(h)
        sx, sy = w / t.REF_W, tall / t.REF_H
        ox = int(self.BOX[0] * sx)
        return self.all[int(box[1] * sy):int(box[3] * sy), int(box[0] * sx) - ox:int(box[2] * sx) - ox]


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

    def look(self, kind=Glance):
        v = kind()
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


def out_of_the_house():
    """The pylon stands under a house on stilts, above a pond: go west, down out of the house, up out of the pond."""
    f, end, best, moved, lift = Flyer(), time.time() + 14, 0, time.time(), ""
    f.hand.aim(728, 200)
    try:
        while time.time() < end:
            f.look()
            if f.x is not None and f.x > 2790:
                return
            now = time.time()
            if f.x is not None and f.x > best + 1:
                best, moved = f.x, now
            elif now - moved > .6:                           # blocked: try the other way around it
                lift, moved = "W" if lift == "S" else "S", now
            f.steer("A" + lift)
            time.sleep(.02)
    finally:
        f.let_go()
    raise a.Over(f"stuck at the pylon house, at {f.x} W")


def mount():
    """Climb, let go and see whether we hang in the air. Only the saucer does that: on wings we drop."""
    for _ in range(4):
        a.key("W", 1.0); time.sleep(.5)
        one = a.height(); time.sleep(.5); two = a.height()
        if one is not None and two is not None and abs(one - two) <= 3 and two > 330:
            return
        a.key("R"); time.sleep(.2)
    raise a.Over("I could not get onto the saucer")


def to_hallow():
    """Ocean house, desert pylon, out from under its house, then up over the Hallow."""
    a.home_then_pylon(946, 411)                              # the map opens centred on the ocean house
    time.sleep(.8)
    a.key(p.SAFE_SLOT)
    out_of_the_house()
    mount()
    f = collect.Pilot(h, (2500, 3700), heights=(200, 620))
    try:
        while f.look() and f.blind() > .7 and len(f.trace) < 30:
            time.sleep(.05)
        if not f.go((WEST + EAST) / 2, 410, 25) or f.late:
            raise a.Over("I did not reach the Hallow: " + (f.why or f.late[0]))
    finally:
        f.steer("")


def flee():
    """Shellphone home. She gives up when we are that far away."""
    a.key("1")
    hand = p.Controls(h, False)
    hand.aim(728, 420); hand.press(); time.sleep(.12); hand.release()
    p.tell("Too dangerous, I teleported away.")


def butterfly(seconds):
    """Patrol low over the Hallow. Enemies are cleared, because they take the butterfly's place."""
    f, way, end = Flyer(), "A", time.time() + seconds
    odd, healed, picked, glimpses = 0, 0, 0, []
    f.hand.aim(728, 480)
    try:
        while time.time() < end:
            v, now = f.look(), time.time()
            rare = v.line("rare")
            wide = v.rare_width()
            slime = rare == "lit" and not 111 <= wide <= 117     # Mimic 36, slimes 70-100, the butterfly 114
            odd = odd + 1 if rare != "dim" and not slime else 0
            if rare != "dim":
                glimpses.append((time.strftime("%H:%M:%S"), rare, round(wide), f.x))
            if odd:
                f.hand.release()                             # never swing while unsure
            if odd >= 4 and rare == "lit" or odd >= 25:
                f.let_go()
                print(rare, round(wide), odd)
                p.tell("A rare creature is close! Sword down, freezing to look.")
                f.steer("DA"[way == "D"]); time.sleep(.45)   # brake, or we drift out of its range
                f.steer("")
                picture(); windows.park()
                print("at", f.x, f.up, "flying", way)
                return True
            hp = v.hearts()
            if hp < 13 and now - healed > 3:                 # the key does nothing while the last potion wears off
                a.key("H"); healed = now
            if hp < 7:
                f.let_go(); flee()
                return False
            if f.x is not None:
                way = "D" if f.x > 3350 else "A" if f.x < 3040 else way           # the water candle burns at 3200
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
        print(len(glimpses), "glimpses", glimpses[:3], glimpses[-3:])


def net_in_hand():
    r, g, b = t.grab(h, (273, 22, 279, 46)).reshape(-1, 3).mean(0)
    return r > 180 and g > 150 and b < 110


def take_net():
    if net_in_hand():                                        # changing hands takes a second, and we drift meanwhile
        return
    a.key("8"); win32api.mouse_event(win32con.MOUSEEVENTF_WHEEL, 0, 0, -120, 0); time.sleep(.3)     # key 9 does nothing
    if not net_in_hand():
        raise a.Over("the net is not selected")


def picture():
    """butterfly.png, brightened, because it is dark out there."""
    raw = t.grab(h, (0, 0, t.REF_W, t.REF_H)).astype(float)
    with open(os.path.join(c.HERE, "butterfly.pos"), "w") as out:              # where we were, because we drift on
        out.write("%s %s" % Glance().place())
    Image.fromarray((raw * 2).clip(0, 255).astype("uint8")).resize((1456, 819)).save(os.path.join(c.HERE, "butterfly.png"))


def picture_place():
    return [int(n) for n in open(os.path.join(c.HERE, "butterfly.pos")).read().split()]


def move(keys, seconds, swing=None):
    """Fly a moment with the net in hand, swinging it at SWING if given, then freeze and take a picture."""
    f, seen = Flyer(), []
    take_net()
    f.hand.aim(*(swing or (728, 600)))
    end = time.time() + seconds
    try:
        while time.time() < end:
            v = f.look()
            seen.append(v.line("rare") == "lit" and v.rare_width() > 100)
            f.steer(keys)
            if swing:
                f.hand.press(); time.sleep(.1); f.hand.release(); time.sleep(.04)
    finally:
        f.let_go()
        picture()
        windows.park()
    return f"butterfly near: {seen[0]} -> {seen[-1]}, at {f.x} W, {f.up}"


def net(x, y):
    """One careful step towards the butterfly seen at X, Y on the last picture, net swinging."""
    dx, dy = x - 728, y - 400
    keys = ("D" if dx > 25 else "A" if dx < -25 else "") + ("S" if dy > 25 else "W" if dy < -25 else "")
    at = (728 + (60 if dx > 0 else -60), 400 + max(-50, min(50, dy)))
    return move(keys, min(1.2, .25 + max(abs(dx), abs(dy)) / 500), at)


def slot_lit(n):
    x = 16 + (n - 1) * 31.9
    r, g, b = t.grab(h, (x + 2, 22, x + 8, 46)).reshape(-1, 3).mean(0)
    return r > 180 and g > 150 and b < 110


def summon():
    """Let the butterfly in slot 5 go beside us and cut it down, which calls the Empress."""
    f = Flyer()
    a.key("5"); time.sleep(.2)
    if not slot_lit(5):
        raise a.Over("the butterfly is not selected")
    for x, y in ((775, 400), (728, 340), (690, 400), (760, 440)):
        f.hand.aim(x, y); time.sleep(.2)
        f.hand.press(); time.sleep(.25); f.hand.release(); time.sleep(.5)
        if Glance().rare_width() > 100:
            break
    else:
        raise a.Over("the butterfly did not come out")
    p.tell("The butterfly is out... and here she comes!")
    end, picked = time.time() + 6, 0
    try:
        while time.time() < end and (v := f.look()).rare_width() > 100:
            if not sword_in_hand():
                if time.time() - picked > .6:
                    f.hand.select_weapon(); picked = time.time()
                continue
            f.hand.aim(x + 60 * math.cos(time.time() * 9), y + 60 * math.sin(time.time() * 7)); f.hand.press()
            time.sleep(.02)
    finally:
        f.let_go()


class Dancer:
    """Decides where to fly. Learned from the films: her bolts hit when we fly flat or turn around, her sun rays when we
    stay near her, and her dash when our height stands still. So we always fly diagonally, which is also 40% faster:
    one long run west, climbing and sinking in long legs. The first three seconds are flat, so that the first climb
    lasts as long as her first bolts do."""
    ENDS = (3840, 2960)                                      # a floating island starts at 3880 west, 580 feet up
    LOW, HIGH = 396, 580

    def __init__(self):
        self.way = self.lift = None
        self.turned = 0
        self.begun = None

    def keys(self, now, x, up, her):
        """X and UP are our feet west and height; HER is her offset in screen units (right, down) or None."""
        if x is None or up is None:
            return ""
        if self.way is None:                                 # run towards the longer side
            self.way = "A" if self.ENDS[0] - x > x - self.ENDS[1] else "D"
            self.begun = now
        if self.way == "A" and x > self.ENDS[0] or self.way == "D" and x < self.ENDS[1]:
            self.way, self.turned = "AD"[self.way == "A"], now
        if now - self.begun < 3 and up < self.LOW + 50:
            return self.way + ("W" if up < self.LOW else "")
        if self.lift is None:
            self.lift = "W" if up < (self.LOW + self.HIGH) / 2 else "S"
        if up > self.HIGH:
            self.lift = "S"
        elif up < self.LOW:
            self.lift = "W"
        return self.way + self.lift


class Walls:
    """Her walls of flying swords: warning lines appear every 19 feet, the swords follow about 1.7 seconds later.
    The second wave flies half a step higher or lower, so we sit in the gap of one wave, then move to the next."""
    STEP, PASS = 114, 1.85                                   # screen units between lines; seconds until a wave has passed

    def __init__(self):
        self.waves, self.track = [], []                      # waves: [first seen, last seen, phase]
        self.goal = None                                     # (wave, height of the gap we chose for it)

    def lift(self, now, up, seen):
        """W, S or "" to get into the gap, or None when there are no walls. SEEN: output of radar.lines()."""
        if up is None:
            return None
        self.track = [q for q in self.track if now - q[0] < .25] + [(now, up)]
        dt = now - self.track[0][0]
        speed = (up - self.track[0][1]) / dt * 6.07 if dt > .08 else 0              # upwards, screen units a second
        if len(seen) >= 3 and all(abs(b - a_ - self.STEP) < 10 for a_, b in zip(seen, seen[1:])):
            phase = (up * 6.07 - seen[0]) % self.STEP        # where the lines hang in the world
            for w in self.waves:
                off = (phase - w[2] + self.STEP / 2) % self.STEP - self.STEP / 2
                if abs(off) < 40:
                    w[1], w[2] = now, (w[2] + off * .4) % self.STEP
                    break
            else:
                self.waves.append([now, now, phase])
        self.waves = [w for w in self.waves if now - w[0] < self.PASS]
        if not self.waves:
            return None
        wave = self.waves[0]
        if self.goal is None or self.goal[0] is not wave:    # choose once, with our momentum, and stay with it
            ahead = up * 6.07 + speed * .35
            self.goal = [wave, ahead + (wave[2] + self.STEP / 2 - ahead + self.STEP / 2) % self.STEP - self.STEP / 2]
        near = self.goal[1]                                  # the lines are measured better and better: follow them
        self.goal[1] = near + (wave[2] + self.STEP / 2 - near + self.STEP / 2) % self.STEP - self.STEP / 2
        rise = self.goal[1] - up * 6.07 - speed * .35
        return "W" if rise > 12 else "S" if rise < -12 else ""


def aim_at(her, now):
    """On her, with a small circle because the radar is a bit coarse; the mouse must stay inside the window."""
    if her is None:
        her = (0, -60)
    x, y = 728 + her[0] + 35 * math.cos(now * 15), 400 + her[1] + 35 * math.sin(now * 15)
    return max(40, min(1200, x)), max(70, min(760, y))


def duel(total):
    """Fight with the radar: aim at her all the time and dodge what is coming."""
    import radar
    folder = os.path.join(c.HERE, "log", time.strftime("empress_%m%d_%H%M%S"))
    begun = time.time()
    os.makedirs(folder)
    camera, f = subprocess.Popen([sys.executable, __file__, "film", folder, str(begun)]), Flyer()
    dance, walls, rows, healed, picked, seen, her = Dancer(), Walls(), [], 0, 0, time.time(), None
    try:
        while (now := time.time()) - begun < total:
            v = f.look(Sight)
            found = radar.boss(v.part(radar.BOX)[::2, ::2], her)
            if found:
                her, seen = found, now
            elif now - seen > 1:
                her = None
            if now - seen > 6:
                return "she is gone"
            hp = v.hearts()
            if hp < 13 and now - healed > 3:
                f.hand.release(); a.key("H"); healed = now
            if hp < 4:
                f.let_go(); flee()
                return "fled"
            keys = dance.keys(now, f.x, f.up, her)
            gap = walls.lift(now, f.up, radar.lines(v.part(radar.STRIP)[::2, ::2]))
            if gap is not None:
                keys = keys.replace("W", "").replace("S", "") + gap
            f.steer(keys)
            if now - picked > .6:
                picked = now
                if not sword_in_hand():
                    f.hand.release(); f.hand.select_weapon()
            f.hand.aim(*aim_at(her, now))
            f.hand.press()
            rows.append((int((now - begun) * 1000), f.x, f.up, hp, keys, her and round(her[0]), her and round(her[1]), gap))
        return "time is up"
    finally:
        f.let_go()
        camera.terminate()
        with open(os.path.join(folder, "moves.csv"), "w", newline="") as out:
            csv.writer(out).writerows([("ms", "west", "height", "hearts", "keys", "right", "down", "gap")] + rows)
        print(folder, len(rows), "steps,", len(os.listdir(folder)) - 1, "pictures", flush=True)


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
            if hp < 13 and now - healed > 3:                 # the key does nothing while the last potion wears off
                f.hand.release(); a.key("H"); healed = now
            if hp < 9 and not attack:
                attack = True
                p.tell("She hits hard. Enough studying, fighting back now.")
            if hp < 3:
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
    if sys.argv[1] == "film":                                # the second process started by fight()
        film(sys.argv[2], float(sys.argv[3]))
    a.front()
    try:
        if sys.argv[1] == "go":
            to_hallow()
        elif sys.argv[1] == "butterfly":
            print("found" if butterfly(float(sys.argv[2])) else "nothing")
        elif sys.argv[1] == "move":
            print(move(sys.argv[2].strip("-"), float(sys.argv[3])))
        elif sys.argv[1] == "net":
            print(net(float(sys.argv[2]), float(sys.argv[3])))
        elif sys.argv[1] == "duel":
            if len(sys.argv) > 3:
                summon()
            print(duel(float(sys.argv[2])))
        else:
            print(fight(float(sys.argv[2]), float(sys.argv[3])))
    except a.Over as e:
        print("OVER", e)
        sys.exitcode = 1
    finally:
        if t.is_foreground(h):
            windows.park()
    sys.exit(getattr(sys, "exitcode", 0))
