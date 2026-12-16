"""Climb down a cave by feel:  down.py A D A ...      for each letter: walk that way until we fall, then wait for the landing

It measures its own movement like go.py. A wall, a wound or a fall of more than 22 tiles (it hurts from 25) ends it.
An S behind a letter (DS) holds "down" as well: through trapdoors and platforms, and down ropes.
Two letters (AD): walk left until we fall, then steer right until we land. Small rims are hopped over.
A digit in front of a letter (3D) walks at most that many tiles. Ends with the list of what happened and now.png.
"""
import sys, time
import autoplay as a, little_hands as l, probe_hunter as p, shot_small
from go import TILE, ground, key, slide


def leg(way, most, duck=False, steer=None):
    side = 1 if way == "D" else -1; vk = ord(way); last = ground()[0]; x = y = 0; start = l.red()
    fell = still = hops = look = 0; end = time.time() + 5; hold = True; key(vk, True)
    if duck:
        key(0x53, True)
    try:
        while time.time() < end and not hand.user_moved():
            time.sleep(.05); new = ground()[0]; dx, dy = slide(last, new); last = new
            if abs(dx) > 90 or abs(dy) > 130:
                continue
            x += dx; y += dy
            look += 1
            if look % 3 == 0 and l.red() < start - 70:
                return x, y, "wounded"
            if dy > 5:
                fell += dy; still = 0
                if fell > (.8 if steer else 1.5) * TILE and hold:
                    key(vk, False); hold = False
                    if steer:
                        key(ord(steer), True)
            elif abs(dy) < 2:
                still += 1
                if fell > 1.5 * TILE and still > 2:
                    return x, y, "landed"
                fell = fell if not hold else 0
                if hold and side * x > most * TILE:
                    return x, y, "walked"
                if hold and abs(dx) < 1.5 and still > 5:
                    if hops == 2:
                        return x, y, "wall"
                    hops += 1; still = 0; key(0x20, True); time.sleep(.12 + .1 * hops); key(0x20, False); last = ground()[0]
        return x, y, "time"
    finally:
        key(vk, False); key(0x53, False); key(0x20, False)
        if steer:
            key(ord(steer), False)


hand = p.Controls(a.h, False)
if __name__ == "__main__":
    l.busy(); a.front(); time.sleep(.15)
    for word in sys.argv[1:]:
        duck = word.endswith("S"); way = word.rstrip("S")
        steer = way[-1] if len(way) > 1 and way[-2] in "AD" else None; way = way[:-1] if steer else way
        x, y, why = leg(way[-1], float(way[:-1] or 99), duck, steer)
        print(f"{word}: {why}, {x / TILE:.0f} sideways, {y / TILE:.0f} down, hearts {l.red()}", flush=True)
        if why in ("wounded", "time"):
            break
    time.sleep(.2); shot_small.save()
