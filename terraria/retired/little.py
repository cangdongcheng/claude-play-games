"""Hands for a new character: no compass, no mount, 100 health. Runs small moves in order, then saves now.png.

    little.py D1.2              hold D for 1.2 s (A, S, W and _ for the jump key work alike; D_0.4 holds D and jump)
    little.py D1.2x             the same while swinging at the last aimed point
    little.py 3                 take hotbar slot 3 (0 or 10: the last one; to wait ten seconds write 10.0)
    little.py @800,420:1.5      aim there and hold the left button 1.5 s   (@800,420 only aims)
    little.py !800,420          right-click there
    little.py .5                wait half a second
    little.py N-1.3             walk exactly 1.3 tiles to the left (measured, nudge.py)
    little.py F4                fence 4 s: swing to the side where something moves, else to both sides in turns

Stops at once when a heart is lost, unless the first word is "brave".
"""
import os, re, sys, time
import numpy as np
import win32api, win32con
import gamepad, probe_hunter as p, shot_small, terra_io as t
from little_hands import busy, foe_side, red, slot

UP = win32con.KEYEVENTF_KEYUP
words = sys.argv[1:]
brave = words[:1] == ["brave"]
HERE = os.path.dirname(os.path.abspath(__file__)); homes = sum("going home" in x for x in open(HERE + "/guard.log")) if os.path.exists(HERE + "/guard.log") else 0
seen = int(open(HERE + "/homes.txt").read() or 0) if os.path.exists(HERE + "/homes.txt") else 0
open(HERE + "/homes.txt", "w").write(str(homes))
if homes > seen and words[1:2] != ["7"]:                                              # I once dug out my own bed, believing I was still in the cave
    sys.exit("STOP: the guard took me home meanwhile. Look first, then repeat.")
if "7" in words and os.path.exists(HERE + "/last_place.txt"):
    os.remove(HERE + "/last_place.txt")                                               # the mirror: the runner must not go on counting from far away
hand = p.Controls(gamepad.hwnd(), False)
held = set()


def hold(keys):
    for k in set(keys) - held:
        vk = 0x20 if k == "_" else ord(k); win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), 0, 0); held.add(k)
    for k in held - set(keys):
        vk = 0x20 if k == "_" else ord(k); win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), UP, 0); held.discard(k)


def spend(seconds):
    end = time.time() + seconds
    while time.time() < end:
        if not t.is_foreground(gamepad.hwnd()):
            raise SystemExit("another window came in front")
        if hand.user_moved():
            raise SystemExit("the player moved the mouse")
        if not brave and start > 60 and red() < start * .9:
            raise SystemExit(f"OUCH: hearts {red()} of {start}")
        time.sleep(.03)


busy(); gamepad.front(); time.sleep(.15); start = red()
try:
    for w in words[brave:]:
        if w[0] == "N":
            hold(""); from nudge import nudge; nudge(float(w[1:]), hand)
        elif m := re.fullmatch(r"([ADSWHB_]+)([\d.]+)(x?)", w):
            if m[3]:
                hand.press()
            hold(m[1]); spend(float(m[2])); hand.release()
            hold("")
        elif re.fullmatch(r"\d|10", w):
            slot(int(w) or 10)
        elif m := re.fullmatch(r"@([\d.]+),([\d.]+)(?::([\d.]+))?", w):
            hand.aim(float(m[1]), float(m[2])); time.sleep(.12)
            if m[3]:
                hand.press(); spend(float(m[3])); hand.release(); time.sleep(.08)
        elif m := re.fullmatch(r"!([\d.]+),([\d.]+)", w):
            hand.aim(float(m[1]), float(m[2])); time.sleep(.2)
            win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN, 0, 0); time.sleep(.15)
            win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP, 0, 0); time.sleep(.3)
        elif m := re.fullmatch(r"E([\d.]+),([\d.]+)(?::([\d.]+))?", w):      # grappling hook; let go with "_0.1"
            hand.aim(float(m[1]), float(m[2])); time.sleep(.12); hold("E"); time.sleep(.12); hold(""); spend(float(m[3] or 1))
        elif re.fullmatch(r"[\d.]+", w):
            spend(float(w))
        elif m := re.fullmatch(r"F([\d.]+)", w):
            hand.press(); end = time.time() + float(m[1]); side = 1
            while time.time() < end:
                side = foe_side() or -side; hand.aim(728 + 45 * side, 398); spend(.35)
            hand.release()
        else:
            raise SystemExit(f"what is {w}?")
finally:
    hold(""); hand.release(); time.sleep(.1)
    print("hearts", red(), "of", start); shot_small.save()
