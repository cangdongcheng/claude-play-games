"""Let a rope down into a shaft:  rope.py X,Y SECONDS [SLOT]     X,Y = screen place of its upper end (1456 wide), in reach

A rope placed on a rope grows at its lower end, so one held click lets it down to the floor: about 8 tiles a second.
Needs a wall behind the first piece. Tells how many ropes are gone by a picture: bag number in now.png. Stay still meanwhile.
Why: deaths 25 and 26, 97 tiles down the same shaft; the hook finds no wall in an open hall.
"""
import sys, time
import gamepad, little_hands as l, probe_hunter as p, shot_small

x, y = map(float, sys.argv[1].split(",")); hand = p.Controls(gamepad.hwnd(), False); l.busy(); gamepad.front(); l.slot(int(sys.argv[3]) if len(sys.argv) > 3 else 5); start = l.red()
try:
    hand.aim(x, y); time.sleep(.15); hand.press(); end = time.time() + float(sys.argv[2])
    while time.time() < end and l.red() > start - 250:
        time.sleep(.1)
finally:
    hand.release()
print("hearts", l.red(), "of", start); time.sleep(.2); shot_small.save()
