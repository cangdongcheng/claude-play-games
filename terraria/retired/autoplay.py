"""Play whole Martian invasions without stopping: town, arena fight, loot, ocean, probe, repeat.

Each step runs an existing helper, so Claude only has to watch and talk. The fighting itself is done
by a running copilot.py. Stops, with the game frozen, on F8, on a moved mouse, or if a step fails.

Usage: autoplay.py START ROUNDS      START is "fight" (invasion is on), "here" (and already in town),
                                     "hunt", or "space" (hunt, already up there)
"""
import os, subprocess, sys, time
import numpy as np
import win32api, win32con, win32gui
import terra_io as t, copilot as c, probe_hunter as p, position, collect, windows

h = t.find_terraria()
BAR = (1292, 772, 1438, 804)      # the "Cleared N%" panel at the bottom right


class Over(Exception):
    pass


def invasion_on():
    """The panel is a flat, dark purple-blue box with a white outline for the bar."""
    a = t.grab(h, BAR).astype(int)
    box = (a[:, :, 2] > 80) & (a[:, :, 2] > a[:, :, 0] + 35) & (a[:, :, 2] > a[:, :, 1] + 35)
    return bool(box.mean() > 0.35)


ORDERS = os.path.join(c.HERE, "orders.txt")     # one word per line: unstuck or stop
read_so_far = os.path.getsize(ORDERS) if os.path.exists(ORDERS) else 0


def new_orders():
    """Words written to orders.txt since last time. This is how the talking agent cuts in."""
    global read_so_far
    if not os.path.exists(ORDERS):
        return []
    with open(ORDERS, encoding="utf-8") as f:
        f.seek(read_so_far)
        words, read_so_far = f.read().lower().split(), f.tell()
    if "stop" in words:
        raise Over("the player asked me to stop")
    return words


def run(script, *args):
    """Run a helper to its end, unless an order to stop comes in."""
    q = subprocess.Popen([sys.executable, os.path.join(c.HERE, script), *args], stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True)
    try:
        while q.poll() is None:
            new_orders()
            time.sleep(.2)
    finally:
        if q.poll() is None:
            q.kill()
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0)
            for k in "WASD":
                win32api.keybd_event(ord(k), 0, 2, 0)
    out = q.stdout.read()
    print(f"{time.strftime('%H:%M:%S')} {script} -> {out.strip()[-160:]}", flush=True)
    return out


def order(*lines):
    with open(c.CMD_FILE, "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def front():
    """Bring the game forward and hide the co-pilot's pause label."""
    windows.bring_to_front(h)
    label = win32gui.FindWindow("Static", "Paused by Claude")
    if label:
        win32gui.ShowWindow(label, win32con.SW_HIDE)
    time.sleep(.3)


def key(k, s=.1):
    win32api.keybd_event(ord(k), 0, 0, 0); time.sleep(s); win32api.keybd_event(ord(k), 0, 2, 0); time.sleep(.2)


def invasion_shows(seconds=6):
    """The panel only shows near the town, and takes a moment after arriving."""
    end = time.time() + seconds
    while time.time() < end:
        if invasion_on():
            return True
        time.sleep(.3)
    return False


def home_then_pylon(x, y):
    """Shellphone to the ocean house, then click a pylon on the fully zoomed-out map."""
    front()
    hand = p.Controls(h, False)
    hand.aim(728, 420)
    key("1"); hand.press(); time.sleep(.12); hand.release(); time.sleep(2)
    key(p.SAFE_SLOT); key("M"); time.sleep(.8)
    for _ in range(14):
        win32api.mouse_event(win32con.MOUSEEVENTF_WHEEL, 0, 0, -120, 0); time.sleep(.05)
    time.sleep(.5)
    hand.aim(x, y); time.sleep(.5)
    hand.press(); time.sleep(.12); hand.release(); time.sleep(1.5)


def to_town():
    home_then_pylon(1136, 415)
    key("W", .15); key("A", 1.6)                     # out from under the town house, then left
    saucer()
    key("A", 1.2)


def saucer():
    """Get on the mount, and do not go on before we have seen ourselves climb.
    Something overhead also stops a climb, so move left a little between tries."""
    for _ in range(4):
        before = height()
        key("W", .7); time.sleep(.6)                 # on foot this is at most a hop that has ended by now
        after = height()
        if before is not None and after is not None and after - before >= 10:
            return
        key("A", .5); key("R"); time.sleep(.5)
    raise Over("I could not get into the air")


def height():
    got = []
    end = time.time() + 2
    while len(got) < 3 and time.time() < end:
        up = position.read(h)[1]
        got += [up] if up is not None else []
        time.sleep(.05)
    return sorted(got)[len(got) // 2] if got else None


def to_space():
    """The ocean pylon stands outside the house, so there is no door to get stuck in."""
    home_then_pylon(726, 408)
    for _ in range(2):
        key("W", 2.5)
        if c.View(h).ground_gap() is None or c.View(h).ground_gap() > 40:
            break
        key("R"); time.sleep(.3)                     # still on the ground: the saucer was off
    key("W", 4)


def copilot_is_playing():
    return t.is_foreground(h)


def escape():
    """Stuck: teleporting out and back takes about 12 seconds and always works."""
    p.tell("I was stuck, so I am teleporting out.")
    order("pause"); time.sleep(1)
    to_town()
    order("fight 60"); time.sleep(1.5)


def fight():
    p.tell("In town, heading for the arena.")
    order("fight 60")                                # it steers to the arena by itself
    time.sleep(8)
    gone, last, start, near = 0, time.time(), time.time(), time.time()
    trail = []                                       # (time, feet from the centre): are we moving?
    while gone < 12:                                 # the panel must be missing for about 6 s
        if not copilot_is_playing():
            raise Over("the co-pilot froze the game")
        if time.time() - start > 420:
            raise Over("the invasion is taking too long")
        off = c.View(h).arena()
        if off is not None and abs(off) < 60:
            near = time.time()
        feet = position.read(h)[0]
        if feet is not None:
            trail = [(a, b) for a, b in trail if time.time() - a < 6] + [(time.time(), feet)]
        still = len(trail) >= 6 and trail[-1][0] - trail[0][0] > 4.5 and max(b for _, b in trail) - min(b for _, b in trail) <= 3
        if "unstuck" in new_orders() or still or time.time() - near > 12:
            escape()
            near, last, trail = time.time(), time.time(), []
        on = invasion_on()
        gone = 0 if on else gone + 1
        if time.time() - last > 30:
            order("fight 60"); last = time.time()
        time.sleep(.5)
    p.tell("The invasion is cleared! Sweeping the whole arena for loot.")
    order("fight 8"); time.sleep(6)                  # the last stragglers
    order("pause")
    end = time.time() + 4                            # let the co-pilot finish pausing before taking the window back
    while c.t.is_foreground(h) and time.time() < end:
        time.sleep(.1)
    time.sleep(.5)
    front()
    key(p.SAFE_SLOT)
    saucer()
    swept = collect.sweep(h)
    p.tell("The loot sweep is done." if swept else "The loot sweep was cut short. Going home.")
    if not swept:
        home_then_pylon(1136, 415)                   # never stay where the sweep lost its way


def hunt(travel=True, minutes=25):
    front()
    if travel:
        to_space()
    if c.View(h).ground_gap() is not None:
        raise Over("I am not up in space; probably stuck at the house")
    end = time.time() + 60 * minutes
    while time.time() < end:
        key("B")                                     # Battle Potion, when the last one has run out: more spawns
        out = run("probe_hunter.py", "--seconds", "240")
        if "INVADING" in out:
            return
        if "took over" in out or "moved the mouse" in out:
            raise Over("somebody used the mouse or another window")
        if "RARE" in out:                            # the message can be missed, so look in town
            p.tell("That probe left. Checking in town whether it noticed us.")
            return
        elif "time limit" not in out:
            raise Over(out.strip()[-80:])
        front()
    raise Over(f"no probe after {minutes} minutes")


def main():
    start, rounds = sys.argv[1], int(sys.argv[2])
    try:
        for i in range(rounds):
            travel = bool(i) or start == "hunt"
            if i or start in ("hunt", "space"):
                hunt(travel)
            if i or start != "here":
                to_town()
            while not invasion_shows():
                p.tell("No invasion after all, back to hunting.")
                hunt(); to_town()
            fight()
        p.tell("All planned rounds are done. Ask the player what is next.")
    except Over as e:
        order("pause")
        p.tell(f"I stopped: {e}.")
        print("OVER", e, flush=True)
    finally:
        if t.is_foreground(h):
            windows.park()


if __name__ == "__main__":
    main()
