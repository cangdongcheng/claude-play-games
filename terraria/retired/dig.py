"""The mole:  dig.py up|down|left|right SECONDS     pickaxe in slot 2, torches in slot 8

Digs a shaft two wide or a tunnel three high. Every 16 s a torch goes to the shaft wall, because only that shows me
where I am. Stops when wounded, when we fall more than a few tiles (a cave!), or when the player takes the mouse.
"""
import sys, time
import numpy as np
import win32api, win32con
import gamepad, little_hands as l, probe_hunter as p, shot_small, terra_io as t

UP = win32con.KEYEVENTF_KEYUP
where, end = sys.argv[1], time.time() + float(sys.argv[2])
side = {"left": -1, "right": 1}.get(where, 0); walk = {-1: 0x41, 1: 0x44}.get(side)
PLACES = [(728 + 90 * side, 409)] if side else [(728, 290)] if where == "up" else [(724, 520)] * 2 + [(742, 520)] * 2   # both columns by turns, or I hack the left tile and stand on the right one; far away: the smart cursor (Ctrl) picks the tiles
key = lambda vk, up=0: win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), UP * up, 0)


def picture():
    return t.grab(gamepad.hwnd(), (628, 340, 828, 480)).astype(int).sum(2)


def smart(on):
    """Switch the smart cursor. Looks for its yellow square: blind toggling ended inverted after an interrupted dig."""
    for _ in range(3):
        g = t.grab(gamepad.hwnd(), (638, 319, 818, 499)).astype(int); r, gr, b = g[:, :, 0], g[:, :, 1], g[:, :, 2]
        yellow = np.pad(((r > b + 60) & (gr > b + 60) & (abs(r - gr) < 40)).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        full = (yellow[13:, 13:] - yellow[:-13, 13:] - yellow[13:, :-13] + yellow[:-13, :-13]).max() / 169     # a torch is no square
        if (full > .8) == on:
            return
        key(0x11); time.sleep(.1); key(0x11, 1); time.sleep(.35)


l.busy(); gamepad.front(); time.sleep(.2); l.slot(2); hand = p.Controls(gamepad.hwnd(), False); hand.aim(*PLACES[0]); time.sleep(.3); smart(True)
start = l.red(); light = time.time() + 5; why = "time is up"; turn = falls = 0
try:
    hand.aim(*PLACES[0]); hand.press()
    if walk:
        key(walk)
    while time.time() < end:
        l.busy()
        if not t.is_foreground(gamepad.hwnd()) or hand.user_moved():
            why = "the player took over"; break
        if l.red() < start - 45:
            why = "wounded"; break
        hand.aim(*PLACES[turn % len(PLACES)]); turn += 1
        one = picture(); time.sleep(.12); two = picture(); time.sleep(.28)
        falls = falls + 1 if where == "down" and (np.abs(one - two) > 90).mean() > .3 else 0
        if falls >= 2:
            why = "falling: a cave"; break
        if time.time() > light:
            hand.release(); time.sleep(.35); l.slot(8); hand.aim(728 - 6 * (side or 1), 392); hand.press(); time.sleep(.15)
            hand.release(); time.sleep(.2); l.slot(2); hand.aim(*PLACES[0]); hand.press(); light = time.time() + 16
finally:
    if walk:
        key(walk, 1)
    hand.release(); l.slot(2); time.sleep(.3); smart(False); print(why, l.red()); shot_small.save()
